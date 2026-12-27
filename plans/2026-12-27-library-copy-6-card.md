# Library copy, piece 6: a folder written `card:ROMs`. Implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task by task.

**Goal:** `folders.roms: card:ROMs` is the folder `ROMs` on the SD card of whichever device the run is for.

**Architecture:** the value is checked per tier by the settings list (`"card": true` on the two folders that take it). After the tiers merge,
`put_on_card` asks the device for its card and writes the path into the config itself, so every step and both copy-tool checks see a plain path.
`Resolved.on_card` keeps what you wrote, for `config show`, the notes in `plan` and `by-hand`, and the copy tool's problem line.

**Spec:** the `card:` bullet and row 6 of `plans/2026-12-25-library-copy-design.md`; `docs/topics/settings.md#a-folder-on-the-sd-card` (written
first; the code follows it); `tasks/2026-12-27-library-copy-6-card.md` for the choices the design leaves open.

## Global constraints

- Python 3.11 and 3.13. No new dependency. Imports only from a lower layer (`tests/test_architecture.py`).
- Tests use simulated devices only: one card, none, two. No golden or expected-output files.
- A config without `card:` sends the device the same commands and prints the same text as before, but for the line that tells you where to put a
  folder your copy tool has on the card: the design has it say `card:ROMs`.
- Only `folders.roms` and `folders.system_files` take it, under `settings` or `apps.<app>.settings`.
- Commits: subject line only, no body, no trailers. Never push, merge or rebase.
- Not in this piece: `library.artwork`, sets, the space lines (piece 5).

## Review focus

- No card, or two volumes: no guess, nothing applied, both keys named (`test_no_one_card_is_a_problem_that_names_who_asked_and_what_else_to_do`).
- One device of several without a card, under `--all`: the others go on (`test_one_config_for_every_device_…`).
- A card in the slot that Android hasn't mounted: the problem says so, not "no card".
- A profile that takes the folders off the card for one device: that device isn't asked for a card.
- `card:` in another case, with a slash after it, or with nothing after it.

## How to read the code blocks

Each task's code is one diff against the branch as the task before left it, tests included. `git apply` takes a block as it is.

### Task 1: the value, and where it can be written

**Files:** `tests/test_appdata.py`, `tests/test_validate.py`, `src/reap/appdata/common.py`, `src/reap/appdata/settings.py`, `src/reap/appdata/__init__.py`, `src/reap/data/settings.json`, `src/reap/config/validate.py`, `src/reap/config/paths.py`

**Produces:** `on_the_card(value) -> str | None`, `CARD`, `CARD_REFUSED` in `reap.appdata`; `Setting.card`; `absolute` refuses an unresolved `card:`

- [ ] **Step 1:** apply the block's `tests/` files. Run `uv run --isolated --python 3.13 pytest -q tests/test_appdata.py tests/test_validate.py`: the new tests fail, and nothing else does.
- [ ] **Step 2:** apply the rest. The same command passes.
- [ ] **Step 3:** both suites pass, then commit: `A folder of your library can be written card:ROMs in the config`

`````diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 655e632..97f16e0 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -18,7 +18,7 @@ Import from `reap.appdata`: every name the rest of reap uses is here. A new publ
 from __future__ import annotations
 
 from reap.appdata.apps import Apps
-from reap.appdata.common import BUTTONS, SLOTS, Probed, data_dir, no_folder, text
+from reap.appdata.common import BUTTONS, CARD, SLOTS, Probed, data_dir, no_folder, on_the_card, text
 from reap.appdata.controller import (
     ARRANGEMENTS,
     LABELS,
@@ -140,7 +140,7 @@ from reap.appdata.presets import (
     preset_text,
 )
 from reap.appdata.screen import Screen, ScreenFacts, screen_from, screen_json, stored_rate
-from reap.appdata.settings import NO_SHADER, RULES, SETTING_TYPES, Setting, load_settings, shader_name
+from reap.appdata.settings import CARD_REFUSED, NO_SHADER, RULES, SETTING_TYPES, Setting, load_settings, shader_name
 from reap.appdata.shaders import (
     PASS_LINES,
     PRESET_EXT,
diff --git a/src/reap/appdata/common.py b/src/reap/appdata/common.py
index 9ed1c3f..1d2bc6a 100644
--- a/src/reap/appdata/common.py
+++ b/src/reap/appdata/common.py
@@ -17,6 +17,8 @@ from typing import Any
 BUTTONS = ("north", "south", "east", "west", "l1", "r1", "l2", "r2", "l3", "r3", "up", "down", "left", "right", "select", "start")
 SLOTS = BUTTONS + ("left_stick_up", "left_stick_down", "left_stick_left", "left_stick_right", "right_stick_up", "right_stick_down", "right_stick_left", "right_stick_right")
 
+CARD = "card:"  # what starts a folder on the device's SD card
+
 
 def _check(name: str, value: Any, allowed: tuple[str, ...]) -> None:
     if value not in allowed:
@@ -93,6 +95,14 @@ def no_folder(value: Any) -> bool:
     return isinstance(value, str) and value.casefold() == "none"
 
 
+def on_the_card(value: Any) -> str | None:
+    """The folder on the device's SD card that a value written with `card:` names (docs/topics/settings.md#a-folder-on-the-sd-card),
+    without slashes around it: `ROMs` for `card:ROMs`, in any case, and nothing for the card itself. None for any other value."""
+    if not isinstance(value, str) or value[: len(CARD)].casefold() != CARD:
+        return None
+    return value[len(CARD) :].strip(" /")
+
+
 # Added to a refusal of a value YAML retyped (config/user.py keeps YAML 1.1's bools and ints), which would
 # otherwise contradict what the user typed: `frameskip_mode: off` arrives as False.
 _QUOTE_IT = "; YAML reads an unquoted off/on/yes/no as true/false (and 0x1F, 808080 or 4:3 as a number), so quote it"
diff --git a/src/reap/appdata/settings.py b/src/reap/appdata/settings.py
index 8fc805e..6c09092 100644
--- a/src/reap/appdata/settings.py
+++ b/src/reap/appdata/settings.py
@@ -8,20 +8,23 @@ from dataclasses import dataclass
 from pathlib import Path
 from typing import Any
 
-from reap.appdata.common import BUTTONS, _QUOTE_IT, _check, data_dir, no_folder, text
+from reap.appdata.common import BUTTONS, _QUOTE_IT, _check, data_dir, no_folder, on_the_card, text
 from reap.errors import ConfigError
 
 SETTING_TYPES = ("button", "enum", "path", "folder", "absolute_path", "bool", "number", "shader")
 NO_SHADER = "none"  # a shader setting's value for no shader at that level
 _SHADER_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
 
+CARD_REFUSED = ("`card:` is for folders.roms and folders.system_files: apps write to this one, and Android may not let them write to a card."
+                " The card's whole path works here, /storage/ and its id")
+
 
 def shader_name(value: Any) -> bool:
     """Whether a value has a shader name's form, lower-case words joined by `-`: a name in the table of shader names, or
     `none` (docs/topics/settings.md#shaders). Whether the table has the name is the merged config's to check."""
     return isinstance(value, str) and _SHADER_NAME.fullmatch(value) is not None
 RULES = ("integer_fit", "resolution_fit")  # what works a derived value out; each has its handler in reap.settings.rules
-_FIELDS = ("values", "min", "max", "whole", "derived", "input")  # what an entry may hold beside its type
+_FIELDS = ("values", "min", "max", "whole", "derived", "input", "card")  # what an entry may hold beside its type
 
 
 @dataclass(frozen=True)
@@ -29,7 +32,8 @@ class Setting:
     """One of reap's settings: its name, group.name; its value type; for an enum, its values as text; and for a number, the
     `min` and `max` it is between, and whether it's `whole`. `derived` names the rule that works a value out for one app or
     one system on one device, by the value as text: a bool's own `true` or `false`, or a word a number takes beside its
-    numbers. `input` names the rule that reads the setting: such a number reaches no app."""
+    numbers. `input` names the rule that reads the setting: such a number reaches no app. `card` is for a folder that `card:` may put
+    on the device's SD card."""
 
     name: str
     type: str
@@ -39,6 +43,7 @@ class Setting:
     whole: bool = False
     derived: tuple[tuple[str, str], ...] = ()
     input: str | None = None
+    card: bool = False
 
     def __post_init__(self) -> None:
         _check("type", self.type, SETTING_TYPES)
@@ -54,6 +59,8 @@ class Setting:
             raise ValueError("only a number has min, max or whole")
         if not isinstance(self.whole, bool):
             raise ValueError(f"whole is true or false, not {self.whole!r}")
+        if self.card and (self.card is not True or self.type not in ("path", "folder")):
+            raise ValueError("card is true, and only for a path or a folder")
         self._check_rules()
         parts = self.name.split(".") if isinstance(self.name, str) else []
         if len(parts) != 2 or not all(parts):
@@ -117,6 +124,8 @@ class Setting:
                 return None
             kind = "a whole number" if self.whole else "a number"
             return f"expected {kind} from {self.min} to {self.max}{''.join(f', or {word}' for word in words)}, not {value!r}"
+        if self.type in ("path", "folder", "absolute_path") and (folder := on_the_card(value)) is not None:
+            return self._check_card(folder)
         if self.type == "absolute_path":
             if isinstance(value, str) and value.startswith("/"):
                 return None
@@ -127,6 +136,15 @@ class Setting:
             return None
         return f"expected a path on the device, as text{', or none' if self.type == 'folder' else ''}"
 
+    def _check_card(self, folder: str) -> str | None:
+        """What is wrong with `card:` and a folder as this setting's value, or None when it fits."""
+        if self.type == "absolute_path":
+            return ("`card:` would take every folder to the card, your saves with them; write it in folders.roms and folders.system_files,"
+                    " or give the card's whole path here")
+        if not self.card:
+            return CARD_REFUSED
+        return None if folder else "expected a folder on the SD card after `card:`, such as card:ROMs"
+
 
 def _is_number(value: Any, whole: bool = False) -> bool:
     """Whether a value is a number, and with `whole` one written with no decimal point. A bool isn't one."""
diff --git a/src/reap/config/paths.py b/src/reap/config/paths.py
index ca983e6..1475535 100644
--- a/src/reap/config/paths.py
+++ b/src/reap/config/paths.py
@@ -6,7 +6,7 @@ from __future__ import annotations
 import re
 from typing import Any
 
-from reap.appdata import no_folder, text
+from reap.appdata import no_folder, on_the_card, text
 
 PRIMARY = "/storage/emulated/0"  # the primary volume, internal storage
 _PRIMARY_ROOTS = (PRIMARY, "/sdcard")
@@ -14,7 +14,10 @@ _PRIMARY_ROOTS = (PRIMARY, "/sdcard")
 
 def absolute(storage: str, folder: str) -> str:
     """A path of yours on the device: relative to `device.storage` unless it starts with `/`, without trailing slashes (the
-    folder's or the storage's), so it compares equal to the same folder found on the device."""
+    folder's or the storage's), so it compares equal to the same folder found on the device. One still written with `card:` is a
+    mistake in reap: it would be taken for a folder of that name."""
+    if on_the_card(folder) is not None:
+        raise ValueError(f"{folder}: reap.config.card.put_on_card hasn't been given this config")
     folder = folder.rstrip("/") or folder
     return folder if folder.startswith("/") else f"{storage.rstrip('/')}/{folder}"
 
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index 8d1bc1c..ccc12b8 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -9,6 +9,7 @@ from typing import Any, Callable, Collection, Iterable
 
 from reap.appdata import (
     NO_SHADER,
+    CARD_REFUSED,
     Apps,
     CoreOption,
     Setting,
@@ -21,6 +22,7 @@ from reap.appdata import (
     find_key,
     load_settings,
     no_folder,
+    on_the_card,
     raw_files,
     raw_refusal,
     resolve_preset,
@@ -494,6 +496,9 @@ def _check_data_folder(value, here, app, problems, apps) -> None:
     if no_folder(value):  # what leaves a `folders.*` place alone would be a folder's name here
         problems.add(f"{path}: expected a path on the device, not none; leave data_folder out to keep the app's data where it is")
         return
+    if on_the_card(value) is not None:
+        problems.add(f"{path}: {CARD_REFUSED}")
+        return
     stored = apps.stored(app)
     if stored is None:
         problems.add(f"{path}: `{app}` has no stored scan")
diff --git a/src/reap/data/settings.json b/src/reap/data/settings.json
index 5763ae4..8112bd3 100644
--- a/src/reap/data/settings.json
+++ b/src/reap/data/settings.json
@@ -10,8 +10,8 @@
   "hotkeys.show_fps": {"type": "button"},
   "controls.layout": {"type": "enum", "values": ["xbox", "nintendo"]},
   "controls.on_screen": {"type": "enum", "values": ["shown", "hidden"]},
-  "folders.roms": {"type": "folder"},
-  "folders.system_files": {"type": "path"},
+  "folders.roms": {"type": "folder", "card": true},
+  "folders.system_files": {"type": "path", "card": true},
   "folders.saves": {"type": "folder"},
   "folders.states": {"type": "folder"},
   "display.aspect": {"type": "enum", "values": ["original", "4:3", "16:9", "stretch"]},
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index a6f4c46..c35af26 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -751,7 +751,9 @@ def test_a_derived_value_names_its_rule_and_a_plain_one_none():
     ({"type": "bool", "derived": ["true"]}, "derived maps a value to the rule"),
     ({"type": "number", "min": 0, "max": 1, "input": "share"}, "input must be one of integer_fit, resolution_fit"),
     ({"type": "bool", "input": "integer_fit"}, "a rule's input is a number with no derived value"),
-    ({"type": "button", "default": "north"}, "a setting holds only type, values, min, max, whole, derived, input, not default"),
+    ({"type": "button", "card": True}, "card is true, and only for a path or a folder"),
+    ({"type": "folder", "card": "yes"}, "card is true, and only for a path or a folder"),
+    ({"type": "button", "default": "north"}, "a setting holds only type, values, min, max, whole, derived, input, card, not default"),
 ])
 def test_a_setting_that_mixes_what_its_type_takes_is_refused(tmp_path, fields, message):
     path = tmp_path / "settings.json"
diff --git a/tests/test_validate.py b/tests/test_validate.py
index 3182d67..4a86cec 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -7,6 +7,7 @@ from reap.appdata import (
 )
 from reap.config.builtin import load_builtin
 from reap.config.library import library_of
+from reap.config.paths import absolute
 from reap.config.resolve import resolve
 from reap.config.user import load_user
 from reap.config.validate import check_chipsets, check_system_sets, is_package_name, validate_layer, validate_resolved
@@ -257,6 +258,24 @@ def test_device_inside_settings_says_where_it_goes():
     )
 
 
+def test_only_the_folders_your_library_fills_can_be_on_the_card():
+    validate_layer({"settings": {"folders": {"roms": "card:ROMs", "system_files": "card:BIOS"}},
+                    "apps": {"ppsspp": {"settings": {"folders": {"roms": "card:PSP"}}}}}, "config.yaml", user=True, system_ids=IDS)
+    message = problems({"device": {"storage": "card:"}, "apps": {"ppsspp": {"data_folder": "card:PPSSPP"}},
+                        "settings": {"folders": {"saves": "card:Saves", "states": "CARD:States", "roms": "card:", "system_files": "card:/"}}})
+    lines = {line.strip().split(": ")[0]: line for line in message.splitlines()[1:]}
+    for key in ("settings.folders.saves", "settings.folders.states", "apps.ppsspp.data_folder"):
+        assert "is for folders.roms and folders.system_files: apps write to this one" in lines[key]
+    assert "would take every folder to the card, your saves with them" in lines["device.storage"]
+    for key in ("settings.folders.roms", "settings.folders.system_files"):
+        assert "expected a folder on the SD card after `card:`, such as card:ROMs" in lines[key]
+
+
+def test_a_config_nobody_gave_a_card_is_never_taken_for_a_folder_of_that_name():
+    with pytest.raises(ValueError, match="put_on_card"):
+        absolute("/storage/emulated/0", "card:ROMs")
+
+
 def test_the_old_name_of_the_system_files_folder_is_refused_with_the_new_one():
     for data in ({"settings": {"folders": {"bios": "BIOS"}}}, {"apps": {"retroarch": {"settings": {"folders": {"bios": "BIOS"}}}}}):
         assert "settings.folders: unknown key `bios` (did you mean `system_files`?)" in problems(data)
`````

### Task 2: the path on this device's card

**Files:** `tests/test_card.py`, `src/reap/device/facts.py`, `src/reap/config/resolve.py`, `src/reap/config/card.py`, `src/reap/config/show.py`, `src/reap/pipeline.py`, `src/reap/commands/config.py`

**Produces:** `put_on_card(resolved, device) -> Resolved`, `card_notes(resolved) -> list[str]`, `Resolved.on_card`, `removable_volumes(dev) -> tuple[Volume, ...]`

- [ ] **Step 1:** apply the block's `tests/` files. Run `uv run --isolated --python 3.13 pytest -q tests/test_card.py`: the new tests fail, and nothing else does.
- [ ] **Step 2:** apply the rest. The same command passes.
- [ ] **Step 3:** both suites pass, then commit: `card:ROMs is the folder on the card of the device the run is for, in plan, apply, by-hand and config show`

`````diff
diff --git a/src/reap/commands/config.py b/src/reap/commands/config.py
index b0f28c4..82a7ad1 100644
--- a/src/reap/commands/config.py
+++ b/src/reap/commands/config.py
@@ -4,6 +4,7 @@ from __future__ import annotations
 
 from reap.appdata import Apps
 from reap.commands.common import add_device_options, load_configs, select
+from reap.config.card import put_on_card
 from reap.config.options import listing, options_of, unused_options
 from reap.config.resolve import resolve
 from reap.config.settings import secret_paths
@@ -38,7 +39,7 @@ def _options(ctx, core: str) -> int:
 def _show(ctx, args) -> int:
     builtin, user = load_configs(ctx)
     (chosen,) = select(ctx, builtin, user, args.device, False)
-    resolved = resolve(builtin, user, chosen.facts)
+    resolved = put_on_card(resolve(builtin, user, chosen.facts), chosen.device)
     if resolved.family is None:
         print(
             f"warning: {chosen.facts.soc_model or 'empty ro.soc.model'} is in no chipset family; "
diff --git a/src/reap/config/card.py b/src/reap/config/card.py
new file mode 100644
index 0000000..461a2fc
--- /dev/null
+++ b/src/reap/config/card.py
@@ -0,0 +1,61 @@
+"""Folders written with `card:`, on the device's SD card (docs/topics/settings.md#a-folder-on-the-sd-card)."""
+
+from __future__ import annotations
+
+from dataclasses import replace
+
+from reap.appdata import on_the_card
+from reap.config.resolve import Resolved
+from reap.device.adb import DeviceLike
+from reap.device.facts import Volume, removable_volumes
+from reap.errors import ConfigError
+
+
+def put_on_card(resolved: Resolved, device: DeviceLike) -> Resolved:
+    """The config with each folder written with `card:` as its path on the device's SD card, so nothing after this has to know of
+    `card:`. The device is asked for its card only when there is such a folder. ConfigError, naming the keys, where it has no one card."""
+    written = _written(resolved.values)
+    if not written:
+        return resolved
+    card = _card(resolved, removable_volumes(device), written)
+    for path, value in written.items():
+        holder = resolved.values
+        for key in path[:-1]:
+            holder = holder[key]
+        holder[path[-1]] = f"{card}/{on_the_card(value)}"
+    return replace(resolved, on_card=written)
+
+
+def card_notes(resolved: Resolved) -> list[str]:
+    """What `plan` and `by-hand` say of each folder `card:` put on the card."""
+    return [f"{'.'.join(path)} is {_at(resolved.values, path)}, from {value}" for path, value in resolved.on_card.items()]
+
+
+def _at(values: dict, path: tuple[str, ...]) -> str:
+    for key in path:
+        values = values[key]
+    return values
+
+
+def _written(values: dict) -> dict[tuple[str, ...], str]:
+    """Each `folders.*` value of the merged config written with `card:`, the device's and each app's, by its path."""
+    levels = [((), values), *((("apps", app), spec) for app, spec in (values.get("apps") or {}).items())]
+    return {
+        (*level, "settings", "folders", leaf): value
+        for level, spec in levels for leaf, value in ((spec.get("settings") or {}).get("folders") or {}).items()
+        if on_the_card(value) is not None
+    }
+
+
+def _card(resolved: Resolved, volumes: tuple[Volume, ...], written: dict[tuple[str, ...], str]) -> str:
+    """The folder of the one removable volume that is mounted."""
+    mounted = [volume.path for volume in volumes if volume.path is not None]
+    if len(mounted) == 1:
+        return mounted[0]
+    keys = ", ".join(f"{'.'.join(path)} ({value})" for path, value in written.items())
+    if mounted:
+        raise ConfigError(f"{keys}: this device has {len(mounted)} removable volumes, {' and '.join(mounted)}, and reap doesn't guess"
+                          " which is the card: take one out, or write the folder's whole path")
+    states = ", ".join(dict.fromkeys(volume.state for volume in volumes))
+    why = f"Android has this device's SD card as {states}, not mounted" if states else "this device has no SD card"
+    raise ConfigError(f"{keys}: {why}. Put a card in, or give the folder a path on internal storage in a profile for this device")
diff --git a/src/reap/config/resolve.py b/src/reap/config/resolve.py
index cdfdd30..e9fdff4 100644
--- a/src/reap/config/resolve.py
+++ b/src/reap/config/resolve.py
@@ -3,7 +3,7 @@ pick (docs/topics/configuration.md#system-sets)."""
 
 from __future__ import annotations
 
-from dataclasses import dataclass
+from dataclasses import dataclass, field
 from typing import Any
 
 from reap.config.builtin import Builtin
@@ -29,13 +29,15 @@ _YOURS = 4  # the lowest tier of yours: config.yaml's top level
 @dataclass(frozen=True)
 class Resolved:
     """One device's config: its merged `values`, the layer that set each (`sources`, by path), and the paths of those that
-    one of your own tiers set (`yours`)."""
+    one of your own tiers set (`yours`). `on_card` is what you wrote for each folder that `card:` put on the device's SD card, by path
+    (reap.config.card.put_on_card): `values` has where that is."""
 
     values: dict[str, Any]
     sources: dict[tuple[str, ...], str]
     family: str | None
     layers: tuple[str, ...]
     yours: frozenset[tuple[str, ...]] = frozenset()
+    on_card: dict[tuple[str, ...], str] = field(default_factory=dict)
 
 
 def merged_chipsets(builtin: Builtin, user: dict) -> dict:
diff --git a/src/reap/config/show.py b/src/reap/config/show.py
index 561643a..b5f4a03 100644
--- a/src/reap/config/show.py
+++ b/src/reap/config/show.py
@@ -82,6 +82,7 @@ def render(
         else:
             text = _text(value) + (" (unused)" if path in unused or _unused(path, resolved) else "")
             text += f" ({answers[path]})" if path in answers else ""
+            text += f" ({resolved.on_card[path]})" if path in resolved.on_card else ""
         rows.append((".".join(path), text, resolved.sources.get(path, "")))
     key_width = max((len(r[0]) for r in rows if len(r[0]) <= KEY_WIDTH_MAX), default=0)
     value_width = max((len(r[1]) for r in rows if len(r[1]) <= VALUE_WIDTH_MAX), default=0)
diff --git a/src/reap/device/facts.py b/src/reap/device/facts.py
index ca0caa7..8b2fd70 100644
--- a/src/reap/device/facts.py
+++ b/src/reap/device/facts.py
@@ -145,6 +145,30 @@ def package_info(dev: DeviceLike, package: str) -> PackageInfo | None:
     return parse_dumpsys_package(dev.shell(f"dumpsys package {package}"))
 
 
+@dataclass(frozen=True)
+class Volume:
+    """A removable volume, such as an SD card: its state in Android's words, and its folder, None where it isn't mounted."""
+
+    state: str
+    path: str | None
+
+
+def parse_volumes(output: str) -> tuple[Volume, ...]:
+    volumes = []
+    for line in output.splitlines():
+        words = line.split()
+        if len(words) == 3 and words[0].startswith("public:"):
+            _id, state, name = words
+            there = state in ("mounted", "mounted_ro") and name != "null"
+            volumes.append(Volume(state, f"/storage/{name}" if there else None))
+    return tuple(volumes)
+
+
+def removable_volumes(dev: DeviceLike) -> tuple[Volume, ...]:
+    """The SD cards and USB sticks Android knows (docs/topics/settings.md#a-folder-on-the-sd-card)."""
+    return parse_volumes(dev.shell("sm list-volumes public"))
+
+
 def uri_to_path(uri: str) -> str | None:
     """A folder-picker grant's folder on the device: a tree URI of the external storage provider, on the primary
     volume or an SD card, its path decoded. Any other URI, or any other volume, is None: reap never guesses a path
diff --git a/src/reap/pipeline.py b/src/reap/pipeline.py
index e1e2d0b..c0c931e 100644
--- a/src/reap/pipeline.py
+++ b/src/reap/pipeline.py
@@ -7,6 +7,7 @@ from collections.abc import Callable
 from dataclasses import dataclass
 from pathlib import Path
 
+from reap.config.card import card_notes, put_on_card
 from reap.config.resolve import resolve
 from reap.cores.step import CoresStep
 from reap.device.facts import DeviceFacts, installed_packages
@@ -71,7 +72,7 @@ def _load_state(path: Path) -> DeviceState:
 def plan_device(ctx, device, facts: DeviceFacts, builtin, user, steps: list[Step]) -> DevicePlan:
     """A ReapError, before the steps or in one, stops planning this device only (install.md#order-of-an-apply)."""
     try:
-        resolved = resolve(builtin, user, facts)
+        resolved = put_on_card(resolve(builtin, user, facts), device)
         values = resolved.values
         pack = fetch_pack(ctx.http, ctx.workspace.cache / "packs", values["pack"]["version"])
         state = _load_state(ctx.workspace.device_dir(facts.serial) / "state.json")
@@ -131,6 +132,8 @@ def render_plan(plan: DevicePlan) -> str:
     lines = [header + (f": pack {plan.run.pack.tag}" if plan.run else "")]
     for step_plan in plan.steps.values():
         lines += step_plan.lines
+    if plan.run:
+        lines += [f"  {'note':<16} {note}" for note in card_notes(plan.run.resolved)]
     for step_plan in plan.steps.values():
         lines += [f"  {'note':<16} {note}" for note in step_plan.notes]
         lines += [f"  {'problem':<16} {problem}" for problem in step_plan.problems]
@@ -165,6 +168,8 @@ def render_by_hand(plan: DevicePlan) -> str:
         lines.append("something failed in this device's plan, so an app may be missing here: `reap plan` says what")
     if any(step.changes and not step.waiting for step in plan.steps.values()):
         lines.append("`reap apply` still has changes of its own to make")
+    if plan.run:
+        lines += card_notes(plan.run.resolved)
     for app in dict.fromkeys(each.app for each in asked):
         lines += ["", app]
         theirs = sorted((each for each in asked if each.app == app), key=lambda each: each.unseen)
diff --git a/tests/test_card.py b/tests/test_card.py
new file mode 100644
index 0000000..a098a04
--- /dev/null
+++ b/tests/test_card.py
@@ -0,0 +1,121 @@
+"""A folder on the device's SD card, `card:ROMs` (docs/topics/settings.md#a-folder-on-the-sd-card), on simulated devices with one
+card, with none and with two. A FakeDevice fails any command nobody gave it an answer for, so `asked` is every question about cards."""
+
+import pytest
+
+from reap.config.builtin import load_builtin
+from reap.config.card import put_on_card
+from reap.config.resolve import resolve
+from reap.device.facts import read_facts
+from reap.errors import ConfigError
+from tests.fakelibrary import CARD
+from tests.fakes import FakeDevice, InstallingDevice, device_props
+from tests.test_plan_apply_commands import run, web
+
+ONE = "public:179,1 mounted 1234-ABCD\n"
+TWO = ONE + "public:8,1 mounted 5678-EF01\n"
+ASK = "sm list-volumes public"
+ON_CARD = {"settings": {"folders": {"roms": "card:ROMs", "system_files": "card:BIOS"}}}
+PSP = "sony_playstation_portable"
+CONFIG = f"""
+systems: {{{PSP}: {{enabled: true}}}}
+apps: {{obtainium: {{install: false}}}}
+obtainium: {{import: false}}
+"""
+FOLDERS = "settings: {folders: {roms: card:ROMs, system_files: card:BIOS}}\n"
+
+
+def carded(volumes=ONE, connection="FAKE1", serial="THOR0001", kind=InstallingDevice):
+    device = kind(connection, device_props(**{"ro.serialno": serial}))
+    device.on(ASK, lambda command: volumes)
+    return device
+
+
+def merged(user, volumes=ONE):
+    device = carded(volumes, kind=FakeDevice)
+    return put_on_card(resolve(load_builtin(), user, read_facts(device)), device), device
+
+
+def test_each_devices_own_card():
+    other, _device = merged(ON_CARD, "public:179,1 mounted 9ABC-0123\n")
+    assert other.values["settings"]["folders"] == {
+        "roms": "/storage/9ABC-0123/ROMs", "system_files": "/storage/9ABC-0123/BIOS", "saves": "Save Files", "states": "Save States"}
+    assert merged(ON_CARD)[0].values["settings"]["folders"]["roms"] == f"{CARD}/ROMs"
+
+
+def test_an_apps_own_folder_and_a_storage_of_your_own():
+    user = {"device": {"storage": "/storage/emulated/0/Emulation"},
+            "apps": {"ppsspp": {"settings": {"folders": {"roms": "Card:/Games/PSP/"}}}}}
+    got = merged(user)[0]
+    assert got.values["apps"]["ppsspp"]["settings"]["folders"]["roms"] == f"{CARD}/Games/PSP"
+    assert got.values["settings"]["folders"]["roms"] == "ROMs"  # the others stay under device.storage
+    assert got.values["device"]["storage"] == "/storage/emulated/0/Emulation"
+
+
+def test_the_card_is_asked_for_once_and_only_when_a_folder_is_on_it():
+    assert merged(ON_CARD)[1].commands.count(ASK) == 1
+    plain, device = merged({"settings": {"folders": {"roms": f"{CARD}/ROMs"}}})
+    assert ASK not in device.commands and plain.on_card == {}
+
+
+@pytest.mark.parametrize("volumes, why", [
+    ("", "this device has no SD card"),
+    ("public:179,1 unmountable null\n", "Android has this device's SD card as unmountable, not mounted"),
+    ("public:179,1 ejecting 1234-ABCD\n", "Android has this device's SD card as ejecting, not mounted"),
+    (TWO, "this device has 2 removable volumes, /storage/1234-ABCD and /storage/5678-EF01, and reap doesn't guess"),
+])
+def test_no_one_card_is_a_problem_that_names_each_key(volumes, why):
+    with pytest.raises(ConfigError) as caught:
+        merged(ON_CARD, volumes)
+    assert f"settings.folders.roms (card:ROMs), settings.folders.system_files (card:BIOS): {why}" in str(caught.value)
+
+
+def test_a_reader_with_a_volume_not_mounted_beside_the_card_is_one_card():
+    assert merged(ON_CARD, ONE + "public:8,1 unmounted null\n")[0].values["settings"]["folders"]["roms"] == f"{CARD}/ROMs"
+
+
+def test_a_profile_for_the_device_without_a_card_takes_the_folders_off_it():
+    here = {"name": "no card", "match": {"serial": "THOR0001"}, "settings": {"folders": {"roms": "ROMs", "system_files": "BIOS"}}}
+    got, device = merged({**ON_CARD, "profiles": [here]}, "")
+    assert got.values["settings"]["folders"]["roms"] == "ROMs" and ASK not in device.commands
+
+
+def workspace(tmp_path, folders=FOLDERS):
+    (tmp_path / "config.yaml").write_text(CONFIG + folders, encoding="utf-8")
+    return tmp_path
+
+
+def test_config_show_has_the_path_and_what_you_wrote(tmp_path):
+    code, text = run(workspace(tmp_path), ["config", "show"], carded(), web())
+    [row] = [line for line in text.splitlines() if line.startswith("settings.folders.roms ")]
+    assert code == 0 and row.split(None, 1)[1] == f"{CARD}/ROMs (card:ROMs)  config.yaml top level"
+
+
+def test_plan_says_exactly_what_it_says_with_the_whole_path_and_where_it_is_from(tmp_path):
+    whole = FOLDERS.replace("card:", f"{CARD}/")
+    for command in ("plan", "by-hand"):
+        _, plain = run(workspace(tmp_path, whole), [command], carded(), web())
+        code, text = run(workspace(tmp_path), [command], carded(), web())
+        said = [line for line in text.splitlines() if "from card:" in line]
+        assert [line.strip().removeprefix("note").strip() for line in said] == [
+            f"settings.folders.roms is {CARD}/ROMs, from card:ROMs", f"settings.folders.system_files is {CARD}/BIOS, from card:BIOS"]
+        assert [line for line in text.splitlines() if line not in said] == plain.splitlines()
+        assert f"{CARD}/ROMs" in plain
+
+
+@pytest.mark.parametrize("volumes", ["", TWO])
+def test_without_one_card_nothing_is_applied(tmp_path, volumes):
+    device = carded(volumes)
+    code, text = run(workspace(tmp_path), ["plan"], device, web())
+    assert code == 1 and "problem" in text and "settings.folders.roms (card:ROMs)" in text and "planning stopped" in text
+    code, _text = run(tmp_path, ["apply", "--yes"], device, web())
+    assert code == 1 and device.installed == [] and not [each for each in device.commands if each.startswith("mkdir")]
+    assert run(tmp_path, ["config", "show"], device, web())[0] == 1
+
+
+def test_one_config_for_every_device_and_one_without_a_card_stops_alone(tmp_path):
+    others = [carded("public:179,1 mounted 9ABC-0123\n", "FAKE2", "THOR0002"), carded("", "FAKE3", "THOR0003")]
+    code, text = run(workspace(tmp_path), ["plan", "--all"], [carded(), *others], web())
+    first, second, third = text.split("THOR000")[1:]
+    assert code == 1 and f"pick {CARD}/ROMs/psp" in first and "pick /storage/9ABC-0123/ROMs/psp" in second
+    assert "this device has no SD card" in third and "pick" not in third
`````

### Task 3: the agreement with the copy tool

**Files:** `tests/test_library_step.py`, `tests/test_library_commands.py`, `src/reap/library/step.py`

**Produces:** the problem for two folders that differ names what you wrote, and tells you to write `card:`

- [ ] **Step 1:** apply the block's `tests/` files. Run `uv run --isolated --python 3.13 pytest -q tests/test_library_step.py tests/test_library_commands.py`: the new tests fail, and nothing else does.
- [ ] **Step 2:** apply the rest. The same command passes.
- [ ] **Step 3:** both suites pass, then commit: `When your copy tool uses the card and reap doesn't, plan tells you to write card:`

`````diff
diff --git a/src/reap/library/step.py b/src/reap/library/step.py
index ca7e25a..a1376ae 100644
--- a/src/reap/library/step.py
+++ b/src/reap/library/step.py
@@ -8,7 +8,7 @@ from collections.abc import Callable
 from dataclasses import dataclass, field
 from pathlib import Path
 
-from reap.appdata import Apps
+from reap.appdata import CARD, Apps
 from reap.config.library import Library, library_of
 from reap.config.paths import volume_of, your_folder
 from reap.errors import LibraryError
@@ -164,7 +164,7 @@ class _LibraryStep:
         plan.idle = False
 
     def _files_or_games(
-        self, plan: StepPlan, kind: str, root: str, setting: str, folders: dict[str, str], taken: dict[str, int]
+        self, run: DeviceRun, plan: StepPlan, kind: str, root: str, setting: str, folders: dict[str, str], taken: dict[str, int]
     ) -> bool:
         """System files or games: listed where the tools agree on the folder and there is room, else a problem. Whether
         nothing stands in their way."""
@@ -172,7 +172,10 @@ class _LibraryStep:
         if (differ := disagreement(report, kind, root, folders)) is not None:
             theirs, ours = differ
             if ours == root:
-                fix = f"your copy tool puts {what} in {theirs} and {setting} is {ours}: set {setting} to {theirs}"
+                yours = run.resolved.on_card.get(tuple(setting.split(".")))
+                written = f" ({yours})" if yours is not None else ""
+                to = _to_write(report, theirs)
+                fix = f"your copy tool puts {what} in {theirs} and {setting} is {ours}{written}: set {setting} to {to}"
             else:
                 fix = f"your copy tool puts {what} in {theirs}, and reap's folder for them is {ours}"
             plan.problems.append(f"library: {fix}. No {what} are copied until they agree")
@@ -260,6 +263,13 @@ class _LibraryStep:
         return {**{each.system: each.send_bytes for each in got.of(kind) if each.send_files}, **gone}, list(gone)
 
 
+def _to_write(report: Report, folder: str) -> str:
+    """A folder of the tool's as your config would name it: with `card:` where it is on the device's SD card."""
+    card = report.storages.get("card")
+    on_card = card is not None and folder.startswith(f"{card.root}/")
+    return CARD + folder.removeprefix(f"{card.root}/") if on_card else folder
+
+
 def _free(here: Room) -> str:
     return f"{size(max(here.free, 0))} free, keeping {here.keep / 10**9:g}"
 
@@ -273,7 +283,7 @@ class LibraryFilesStep(_LibraryStep):
             return plan
         root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["system_files"])
         folders = {system: system for system in _systems(run)}
-        self._files_or_games(plan, "system_files", root, "settings.folders.system_files", folders, {})
+        self._files_or_games(run, plan, "system_files", root, "settings.folders.system_files", folders, {})
         transfers = plan.data.report.of("system_files")
         if any(each.send_files for each in transfers) and disagreement(plan.data.report, "system_files", root, folders) is None:
             plan.data.system_files = root, {f"{each.system}/{name}": size for each in transfers for name, size in each.names.items()}
@@ -315,7 +325,7 @@ class LibraryGamesStep(_LibraryStep):
         going = True
         if "games" in kinds:
             root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["roms"])
-            going = self._files_or_games(plan, "games", root, "settings.folders.roms", table, taken)
+            going = self._files_or_games(run, plan, "games", root, "settings.folders.roms", table, taken)
         for storage, count in plan.data.taken.items():
             taken[storage] = taken.get(storage, 0) + count
         if artwork is not None:
diff --git a/tests/test_library_commands.py b/tests/test_library_commands.py
index beed43b..3ba53da 100644
--- a/tests/test_library_commands.py
+++ b/tests/test_library_commands.py
@@ -55,6 +55,20 @@ def test_plan_lists_the_copies_around_the_settings(ws):
     assert [call["serial"] for call in ws.calls] == ["FAKE1", "FAKE1"]
 
 
+def test_your_tool_and_a_folder_written_with_card_agree_by_its_path(ws):
+    config = ws.root / "config.yaml"
+    config.write_text(config.read_text(encoding="utf-8").replace(f"{CARD}/", "card:"), encoding="utf-8")
+    dev = device()
+    dev.on("sm list-volumes public", lambda command: "public:179,1 mounted 1234-ABCD\n")
+    _, text = run(ws.root, ["plan"], dev, web())
+    system_files, roms, _media = library_lines(text)
+    assert "until they agree" not in text and f"-> {CARD}/BIOS " in system_files and f"-> {CARD}/ROMs " in roms
+    config.write_text(config.read_text(encoding="utf-8").replace("card:ROMs", "card:Games"), encoding="utf-8")
+    _, text = run(ws.root, ["plan"], dev, web())
+    assert (f"library: your copy tool puts games in {CARD}/ROMs and settings.folders.roms is {CARD}/Games (card:Games): set"
+            " settings.folders.roms to card:ROMs.") in text
+
+
 def applied(text):
     """What `apply` printed after its plan."""
     return text.split("\nTHOR0001:\n")[1].splitlines()
diff --git a/tests/test_library_step.py b/tests/test_library_step.py
index 47e72be..98091f9 100644
--- a/tests/test_library_step.py
+++ b/tests/test_library_step.py
@@ -39,7 +39,8 @@ def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA):
     builtin, user = load_configs(ctx)
     device = FakeDevice()
     facts = read_facts(device)
-    run = SimpleNamespace(ctx=ctx, device=device, facts=facts, values=resolve(builtin, user, facts).values)
+    resolved = resolve(builtin, user, facts)
+    run = SimpleNamespace(ctx=ctx, device=device, facts=facts, resolved=resolved, values=resolved.values)
     first = LibraryFilesStep().plan(run, {})
     last = LibraryGamesStep(artwork=lambda run, earlier: (media, "no frontend")).plan(run, {"library files": first})
     assert not [command for command in device.commands if command != "getprop"]  # the tool asks the device, not reap
@@ -371,10 +372,10 @@ def test_folders_on_another_storage_name_the_line_to_write(tmp_path, tool):
     got = plans(tmp_path, tool, folders="")
     assert got.first.problems == [
         f"library: your copy tool puts system files in {CARD}/BIOS and settings.folders.system_files is {INTERNAL}/BIOS: set"
-        f" settings.folders.system_files to {CARD}/BIOS. No system files are copied until they agree"]
+        " settings.folders.system_files to card:BIOS. No system files are copied until they agree"]
     assert got.last.problems == [
         f"library: your copy tool puts games in {CARD}/ROMs and settings.folders.roms is {INTERNAL}/ROMs: set settings.folders.roms"
-        f" to {CARD}/ROMs. No games are copied until they agree"]
+        " to card:ROMs. No games are copied until they agree"]
     assert not got.first.changes and not got.last.changes
 
 
`````

### Task 4: one reader of the card, added while building

Piece 5's `library.artwork: card` needs the card's root too. `card_root(device, keys, instead) -> str` in `reap.config.card` takes the place of
Task 2's private `_card`: the root, or a ConfigError that starts with who asked (`keys`) and ends with what else they can write (`instead`). Built in `ff9db24`.

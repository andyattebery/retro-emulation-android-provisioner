# ES-DE's menus read, and `reap config keys` (piece 7). Implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task by task.

**Status:** built on 2026-12-31 as written, after a pre-flight whose findings are in the blocks. The review's fixes came after, in a commit of their own (`3a8dcd8`), so the blocks below are
not the last word on `esdemenus.py`, `esde.py`, `keys.py` and their tests (`tasks/2026-12-31-esde-menus-and-config-keys.md`).

**Goal:** each key an ES-DE menu sets is known by its name on screen, its menu and its choices, a wrong choice is refused when the config loads, and
`reap config keys <app> [word]` lists any scanned app's keys.

**Architecture:** a reader of its own, `reap.scan.apps.esdemenus`, goes through ES-DE's seven menu files word by word, as an Android build compiles them, and
ties each key to a control by the code that saves it. The stored scan's fields for it exist already, but for two: the type an app holds a choice in, which
`es_settings.xml` names each element by, and how many of a number's units make one of those the screen shows. The check at load needs no new code: a key with choices is an `enum`, and one is checked today. The command
reads the stored scans and mappings alone, as `reap config options` reads the cores' facts.

**Tech stack:** Python 3.11+, PyYAML, pytest. No new dependency.

**Spec:** `plans/2026-12-31-esde-settings-design.md` ("Everything else: ES-DE's own keys", "File shapes", row 7); `docs/topics/scanning.md#es-des-menus`,
`settings.md#finding-a-key` and `cli.md#commands`, written first; `tasks/2026-12-31-esde-menus-and-config-keys.md` for the choices the design leaves open.

## Global constraints

- Python 3.11 and 3.13 both. Python 3.11 takes no backslash and no repeated quote inside an f-string's braces.
- Imports only from a lower layer (`tests/test_architecture.py`): `reap.config` is layer 2, `reap.scan` layer 3.
- No test needs the network. No golden or expected-output files.
- No code outside the scanner names ES-DE. `reap config keys` works for every app with a stored scan.
- What the reader can't tie or read is a `ScanError` with the file and line, never a guess.
- `format` stays 5 in the stored scans, and no other app's stored scan changes.
- The theme's keys and the secret keys are refused or named as pieces 3 and 1 have them.
- Commits: subject line only, no body, no trailers. Never push, merge or rebase.
- Not in this piece: reading any other app's menus, a slider's range, splitting what `secret` means.

## Review focus

- A later ES-DE adds a menu in a new file, or a new kind of control: the scan stops (`test_a_menu_in_a_file_the_scanner_doesnt_parse_stops_the_scan`,
  `test_a_file_listed_as_no_menu_is_let_by_until_it_has_a_menus_parts`).
- A choice added in a way the reader doesn't see (a loop, a helper, another method): it stops, and never stores a list that is short of one
  (`test_what_the_reader_cant_be_sure_of_is_a_scanner_problem`, `test_a_choice_added_in_another_method_may_not_be_there`).
- `ScraperLanguage: no`, which YAML reads as false: refused, with the choices and a hint to quote it
  (`test_a_choice_an_esde_key_hasnt_got_is_refused_with_the_choices`), and the command shows it as `'no'`.
- `ScreenRotate: 90` in a file that lacks the key: added as `<int …>`, since ES-DE takes no number from `<string …>`
  (`test_a_choice_the_app_holds_as_a_number_is_added_in_a_numbers_element`).
- `ScreensaverTimer: 5` under a row that says minutes: the file holds milliseconds, and the command says 60000 make one
  (`test_a_line_gives_the_file_the_key_its_place_and_what_it_takes_with_the_default_marked`).
- A secret's default, ES-DE's passkey, in the command's output: never shown (`test_a_secret_and_a_key_raw_refuses_say_what_to_write_instead`).

## The backlog's lines on these files

The pre-flight's report is in `tasks/2026-12-31-esde-menus-and-config-keys.md`, with the lines of `tasks/backlog.md` that touch these files.

## How to read the code blocks

Each task's code is one diff against the branch as the task before left it, tests and docs included. `git apply` takes a block as it is: copy it from this
file with a script, not by hand.

### Task 1: a choice held as a whole number, a number shown in another unit, and a search under one folder

**Files:** modify `src/reap/appdata/scan.py`, `src/reap/scan/compare.py`, `src/reap/scan/tree.py`, `src/reap/settings/files.py`, `tests/test_appdata.py`,
`tests/test_scan_tree.py`

**Produces:** `Key.held_as: str | None`, one of `HELD_AS = ("int",)`, for an enum with `values`; `Key.scale: int | None`, for a number with a label; `Tree.lines_holding(texts, endings, prefix="")`

- [x] **Step 1:** apply the block's `tests/` files. `uv run --isolated --python 3.13 pytest -q tests/test_appdata.py tests/test_scan_tree.py` fails: `test_appdata.py`
  doesn't collect, for want of `held_as`.
- [x] **Step 2:** apply the rest. The same command passes.
- [x] **Step 3:** both suites pass, then commit: `A key with choices can be held as a whole number, and a source is searched under one folder`

`````diff
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index f03e73a..462a1d9 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -35,6 +35,7 @@ KEPT = ("key", "private", "grant")
 SCOPES = ("core", "content_folder", "game", "system")
 LAYERINGS = ("stack", "first")
 KEYS_FROM = ("own", "cores", "shaders", "carried")  # or the name of a file place
+HELD_AS = ("int",)  # the types, but for text, an app holds an enum's choice in
 WRITTEN = ("always", "key")  # when an app writes a settings copy
 MADE = ("on_save",)  # when an app makes a file its first run doesn't: as it first saves what is in it
 TAKES = ("all", "per_game")  # of a source's keys: every one, or those marked per_game
@@ -262,6 +263,8 @@ class Key:
     values: tuple[tuple[str, str | None], ...] | None = None
     values_from: str | None = None
     written_as: str | None = None
+    held_as: str | None = None
+    scale: int | None = None
     label: str | None = None
     menu_path: tuple[str, ...] | None = None
     secret: bool = False
@@ -283,6 +286,12 @@ class Key:
             object.__setattr__(self, "values", tuple((str(v), label) for v, label in self.values))
         if self.written_as is not None and (self.values is None or "{value}" not in self.written_as):
             raise ValueError("written_as is a template over {value} and {label} for an enum with values")
+        if self.held_as is not None:
+            _check("held_as", self.held_as, HELD_AS)
+            if self.values is None:
+                raise ValueError("held_as is the type an enum's values are held in, so only an enum with values has it")
+        if self.scale is not None and (self.type not in ("int", "float") or self.label is None or not isinstance(self.scale, int) or self.scale < 2):
+            raise ValueError("scale is how many of a number make one in the unit the app shows it in, for a number with a label")
         if self.menu_path is not None:
             titles = self.menu_path if isinstance(self.menu_path, (list, tuple)) else ()
             if not titles or not all(isinstance(title, str) and title for title in titles):
@@ -531,6 +540,8 @@ def key_json(k: Key) -> dict[str, Any]:
             ("values", [_drop_none([("value", v), ("label", label)]) for v, label in k.values] if k.values is not None else None),
             ("values_from", k.values_from),
             ("written_as", k.written_as),
+            ("held_as", k.held_as),
+            ("scale", k.scale),
             ("label", k.label),
             ("menu_path", list(k.menu_path) if k.menu_path is not None else None),
             ("secret", True if k.secret else None),
@@ -851,7 +862,8 @@ def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | No
         if isinstance(value, (str, int, float)) and text(value) in allowed:
             return None
         given = "" if key.secret else f", not {value!r}"
-        return f"expected one of {', '.join(allowed)}{given}" + (_QUOTE_IT if isinstance(value, bool) else "")
+        listed = ", ".join(repr(v) if "," in v or not v else v for v in allowed)
+        return f"expected one of {listed}{given}" + (_QUOTE_IT if isinstance(value, bool) else "")
     if key.type == "hex":
         if isinstance(value, str) and _HEX.fullmatch(value):
             return None
diff --git a/src/reap/scan/compare.py b/src/reap/scan/compare.py
index 8e6bc56..ea43b17 100644
--- a/src/reap/scan/compare.py
+++ b/src/reap/scan/compare.py
@@ -83,7 +83,7 @@ def _at(scan: Scan, item: str) -> str:
 
 def _key_diff(before: Key, after: Key) -> str:
     old, new = key_json(before), key_json(after)
-    fields = ("type", "default", "values", "values_from", "written_as", "label", "menu_path", "secret", "saved", "per_game", "list")
+    fields = ("type", "default", "values", "values_from", "written_as", "held_as", "scale", "label", "menu_path", "secret", "saved", "per_game", "list")
     return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))
 
 
diff --git a/src/reap/scan/tree.py b/src/reap/scan/tree.py
index dd305b3..9275686 100644
--- a/src/reap/scan/tree.py
+++ b/src/reap/scan/tree.py
@@ -27,8 +27,8 @@ class Tree:
     def fetch(self, paths: Iterable[str]) -> None:
         """Fetch these files in one go, before they're read. Nothing to do where they're already here."""
 
-    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...]) -> list[tuple[str, str]]:
-        """(path, line) for each line that holds one of `texts`, in the files whose name ends in one of
+    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...], prefix: str = "") -> list[tuple[str, str]]:
+        """(path, line) for each line that holds one of `texts`, in the files under `prefix` whose name ends in one of
         `endings`, in any case. Every such file is fetched, in one go."""
         raise NotImplementedError
 
@@ -52,11 +52,11 @@ class DictTree(Tree):
     def paths(self, prefix: str = "") -> list[str]:
         return sorted(path for path in self._files if path.startswith(prefix))
 
-    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...]) -> list[tuple[str, str]]:
+    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...], prefix: str = "") -> list[tuple[str, str]]:
         texts = tuple(texts)
         return [
             (path, line)
-            for path, held in sorted(self._files.items()) if path.lower().endswith(endings)
+            for path, held in sorted(self._files.items()) if path.startswith(prefix) and path.lower().endswith(endings)
             for line in held.split("\n") if any(text in line for text in texts)
         ]
 
@@ -84,7 +84,7 @@ class GitTree(Tree):
     def fetch(self, paths: Iterable[str]) -> None:
         self._cache.fetch_files(self._url, self._commit, paths)
 
-    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...]) -> list[tuple[str, str]]:
-        paths = [path for path in self.paths() if path.lower().endswith(endings)]
+    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...], prefix: str = "") -> list[tuple[str, str]]:
+        paths = [path for path in self.paths(prefix) if path.lower().endswith(endings)]
         self.fetch(paths)
         return self._cache.lines_holding(self._url, self._commit, texts, paths)
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 5be721a..effcc2d 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -321,7 +321,7 @@ def rewrite(
     if file.whole is None:
         for change in file.changes:  # a place that takes another file's keys has no stored keys of its own: no key_type
             stored = find_key(facts, file.place, change.key)
-            doc.set(change.key, change.value, key_type=stored.type if stored is not None else None)
+            doc.set(change.key, change.value, key_type=(stored.held_as or stored.type) if stored is not None else None)
     pushed = file.whole if file.whole is not None else doc.render()
     # Copied into the file, not moved over it: cp writes into the file that is there, which keeps the app's owner and
     # mode, where a file adb creates belongs to the shell user and the app can't write it back (devices.md, open
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 42cf11a..3b20d10 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -168,7 +168,7 @@ KEYS = (
     Key("gamelist.xml", ("alternativeEmulator", "label"), "enum", values_from="systems"),
     Key("controls.ini", ("ControlMapping", "Cross"), "binding"),
     Key("ppsspp.ini", ("General", "EnableCheats"), "bool", "False", per_game=True),
-    Key(CFG, ("video_driver",), "enum", "3", values=(("0", "gl"), ("3", "vulkan")), written_as="{value} ({label})"),
+    Key(CFG, ("video_driver",), "enum", "3", values=(("0", "gl"), ("3", "vulkan")), written_as="{value} ({label})", held_as="int"),
     Key(CFG, ("recent{n}",), "string", list_=ListRule(0, None)),
     Key(CFG, ("bios_dir",), "picker_uri", label="DS BIOS directory"),
 )
@@ -295,6 +295,20 @@ def test_written_as_needs_values_and_names_the_value():
     assert list(key_json(key)) == ["file", "key", "type", "values", "written_as"]
 
 
+def test_held_as_is_the_type_an_enums_values_are_held_in():
+    for wrong in ({"type": "int"}, {"type": "enum", "values": (("1", None),), "held_as": "string"}):
+        with pytest.raises(ValueError, match="held_as"):
+            Key(CFG, ("a",), **{"held_as": "int", **wrong})
+    assert key_json(Key(CFG, ("a",), "enum", values=(("1", None),), held_as="int"))["held_as"] == "int"
+
+
+def test_scale_is_for_a_number_the_app_shows_by_a_name():
+    for wrong in ({"type": "string"}, {"label": None}, {"scale": 1}):
+        with pytest.raises(ValueError, match="scale"):
+            Key(CFG, ("a",), **{"type": "int", "label": "Minutes", "scale": 60, **wrong})
+    assert key_json(Key(CFG, ("a",), "int", label="Minutes", scale=60))["scale"] == 60
+
+
 def test_a_menu_path_is_the_titles_above_a_key_with_a_label():
     for wrong in ("Settings", [], ["Settings", ""], ["Settings", 1]):
         with pytest.raises(ValueError, match="menu_path is a list of titles, not "):
diff --git a/tests/test_scan_tree.py b/tests/test_scan_tree.py
index 0703fe9..5a27efd 100644
--- a/tests/test_scan_tree.py
+++ b/tests/test_scan_tree.py
@@ -60,6 +60,10 @@ def test_a_git_tree_reads_each_file_once_and_names_a_missing_one():
 def test_the_lines_that_hold_a_text_are_found_in_the_files_of_a_kind_each_fetched_first():
     files = {**FILES, "D.KT": "val d\nclass D\nenum E"}
     assert DictTree(files).lines_holding(("class", "enum"), (".kt",)) == [("D.KT", "class D"), ("D.KT", "enum E"), ("app/src/main/A.kt", "class A")]
+    assert DictTree(files).lines_holding(("class",), (".kt",), "app/") == [("app/src/main/A.kt", "class A")]
+    under = CountingCache()
+    GitTree(under, URL, "abc").lines_holding(["class"], (".kt",), "common/")
+    assert under.fetched == [(URL, "abc", ["common/src/main/C.kt"])]  # and nothing outside the folder
     cache = CountingCache()
     assert GitTree(cache, URL, "abc").lines_holding(["class"], (".kt",)) == [("app/src/main/A.kt", "class A")]
     assert cache.fetched == [(URL, "abc", ["app/src/main/A.kt", "common/src/main/C.kt"])] and cache.reads == []
`````

### Task 2: ES-DE's scanner reads its menus

**Files:** create `src/reap/scan/apps/esdemenus.py`, `tests/esde_tree.py`, `tests/test_scan_esdemenus.py`; modify `src/reap/scan/apps/esde.py`,
`tests/test_scan_esde.py`, `docs/topics/scanning.md`

**Consumes:** `Key.held_as`, `Tree.lines_holding(…, prefix)`

**Produces:** `esdemenus.read(tree, condition, keys) -> dict[str, Shown]`, by key name, with `Shown(label, menu_path, values, scale, where)`; `MENUS`, `NO_MENU`, `AS_IT_RUNS`,
`ALONG`, `NO_KEY` and `PUT_BACK`, the lists a maintainer keeps

- [x] **Step 1:** apply the block's `tests/` files. `uv run --isolated --python 3.13 pytest -q tests/test_scan_esde.py tests/test_scan_esdemenus.py` fails to import `esdemenus`.
- [x] **Step 2:** apply the rest. The same command passes.
- [x] **Step 3:** both suites pass, then commit: `ES-DE's scanner reads its menus: each key's name, menu and choices, and a menu it doesn't know stops the scan`

`````diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index a52a987..211c1db 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -100,6 +100,8 @@ there ([install.md](install.md#storage-access)).
   the leading number. The encoder writes the template; `values` keep the number.
 - **`held_as`,** for an enum in a file that names each value's type, `es_settings_xml`: `int`, where the app holds the choice as a whole number,
   as ES-DE does its `ScreenRotate`. reap adds the key in that type's element. Left out for text.
+- **`scale`,** for a number the app's screen shows in another unit than its file holds: how many of the file's make one on the screen. `60000` for ES-DE's
+  `ScreensaverTimer`, set in minutes and kept in milliseconds. Only ES-DE's scanner gives it.
 - **`label`:** the app's own name for the key, where the source has one. Instructions use it.
 - **`menu_path`:** where in the app a key with a `label` is: the titles above it, from the settings' own down, such as
   `["All Settings", "Renderer", "Display & Resolution"]`. For ES-DE it's the entries you open from its main menu,
@@ -423,7 +425,7 @@ ES-DE's settings are in `Settings.cpp`, which has each key's type and default. W
 
 - **the control it is set from:** a list, a switch, a slider or a line of text. The code that saves the menu sets the key from the control, and that ties the two. A switch also has to
   start from the same key, as it is;
-- **its `label`:** the text of the control's row, as the source has it, which is what an English screen shows;
+- **its `label`:** the text of the control's row, as the source has it, which is what a screen in US English shows;
 - **its `values`,** for a list: each choice's value and name. The file keeps the chosen value, or, for `ScraperFilter`, its number in the list. The default has to be one of them. The
   sort orders are read from `FileSorts.cpp`, less the last two, which the menu leaves out;
 - **its `menu_path`:** the entries from the main menu down to the function that builds the control's menu.
@@ -431,12 +433,20 @@ ES-DE's settings are in `Settings.cpp`, which has each key's type and default. W
 A list ES-DE makes as it runs has no `values`. The scanner names those keys: the theme's seven, the automatic and custom collections, the start-up system and the system the importer
 imports to. A key no menu sets, such as `ScraperConnectionTimeout`, keeps its type and default alone.
 
-**What stops the scan:** a list with a choice the reader can't read, or one that is there only sometimes, unless the scanner names its key; a named list that has become one it can read;
-a key set from something it can't tie to a control; two controls for one key; a control with no row, or in a menu nothing opens; a default that isn't among the choices; and a key `Settings.cpp`
-doesn't have. So a release that changes how a menu is written is read right or stops, and never loses a choice unseen.
+**What stops the scan:**
+
+- a list with a choice the reader can't read, one that is there only sometimes, or a list used in a way that may add one, unless the scanner names its key; and a named list that has become one
+  it can read;
+- a saved value that may not be the choice itself, or a key with choices that the menus also set to something else;
+- a key set from something it can't tie to a control, two controls for one key, and a switch that starts from another key;
+- a control with no row, a row with a name that sets no key, a row in a menu nothing opens, or that two entries open;
+- a default that isn't among the choices, and a key `Settings.cpp` doesn't have;
+- code where the reader doesn't look: in a menu's header, outside its class's methods, in a macro or in a file included inside a method.
+
+What it can't see is another source file that changes a menu's control, or ES-DE's own controls doing something new with what they are given.
 
 **Its sweep:** every C++ file under `es-app/src` and `es-core/src` that calls `setBool`, `setInt`, `setFloat` or `setString`, the only way ES-DE sets a key, is one of the seven, or is
-listed in the scanner as no menu with the reason. A listed file that makes one of ES-DE's controls, or has a row or a save function, is a scanner problem all the same.
+listed in the scanner as no menu with the reason. `Settings.h` is checked for any other way. A listed file that makes one of ES-DE's controls, or has a row or a save function, is a scanner problem all the same.
 
 ### `<app>.yaml`: the mapping
 
@@ -952,7 +962,7 @@ For each app:
 4. **Compare:**
    - **Newest against stored:**
      - a key or a place is New or Gone;
-     - a key's type, default, values, `values_from`, `written_as`, `held_as`, label, `menu_path`, `secret`, `saved`,
+     - a key's type, default, values, `values_from`, `written_as`, `held_as`, `scale`, label, `menu_path`, `secret`, `saved`,
        `per_game` or `list` Changed;
      - a place's kind, format, purpose, `keeps_foreign`, `made`, `at`, `moved_by`, marker, `holds`, scope,
        `keys_from`, `takes`, layering, `carries` or `written` Changed;
diff --git a/src/reap/scan/apps/esde.py b/src/reap/scan/apps/esde.py
index 3762d3a..77ef620 100644
--- a/src/reap/scan/apps/esde.py
+++ b/src/reap/scan/apps/esde.py
@@ -17,7 +17,9 @@ At the release's commit it reads:
 - es-core/src/ThemeData.cpp, ThemeData.h and utils/FileSystemUtil.cpp, and es-app/src/guis/GuiThemeDownloader.cpp: the folders it
   looks for themes in and which of them wins, the theme it falls back to, the folder names it passes over, its own
   transitions, font sizes and aspect ratios, the words it reads in a theme's capabilities.xml, and its theme list's address;
-- themes/<name>/capabilities.xml: what each theme in its source declares.
+- themes/<name>/capabilities.xml: what each theme in its source declares;
+- its seven menus, for each key's name on screen, its choices and the menu it is in (reap.scan.apps.esdemenus), with a sweep of every other source
+  file that sets a key.
 
 Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
 (docs/topics/scanning.md#building-or-fixing-a-scanner).
@@ -27,12 +29,14 @@ from __future__ import annotations
 
 import re
 import xml.etree.ElementTree as ET
+from dataclasses import replace
 
 from reap.appdata import (
     Alternative, Build, Command, Facts, Input, Key, Mover, Place, Scan, System, Theme, Themes, ThemeWords, UnreadableTheme, key_item, place_item,
     read_capabilities, system_item, theme_item,
 )
 from reap.errors import ScanError
+from reap.scan.apps import esdemenus
 from reap.scan.apps.cpp import compiled_lines, find, method, strip_comment
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, highest_tag
@@ -60,10 +64,12 @@ FIND_RULES = "resources/systems/android/es_find_rules.xml"
 CFG = "es_settings.xml"
 GAMELIST = "gamelist.xml"
 
-# The macros an Android build defines, and every macro the #ifs of Settings.cpp and ThemeData.cpp may name; any other is a scanner problem.
-# USE_OPENGLES is inferred: CMake links OpenGL ES 3 only when GLES is on and ANDROID, so the closed Gradle build passes it.
-ANDROID_MACROS = frozenset({"__ANDROID__", "__linux__", "__unix__", "USE_OPENGLES"})
-KNOWN_MACROS = ANDROID_MACROS | {"__IOS__", "__APPLE__", "_WIN64", "__FreeBSD__", "STEAM_DECK", "RETRODECK", "VIDEO_HW_DECODING", "APPIMAGE_BUILD"}
+# The macros an Android build defines, and every macro the #ifs of the files read line by line may name; any other is a scanner problem.
+# USE_OPENGLES is inferred: CMake links OpenGL ES 3 only when GLES is on and ANDROID, so the closed Gradle build passes it. So is
+# APPLICATION_UPDATER: CMake's default, which it takes back for the builds it names, and _build checks that Android's isn't one.
+ANDROID_MACROS = frozenset({"__ANDROID__", "__linux__", "__unix__", "USE_OPENGLES", "APPLICATION_UPDATER"})
+KNOWN_MACROS = ANDROID_MACROS | {"__IOS__", "__APPLE__", "_WIN64", "__FreeBSD__", "STEAM_DECK", "RETRODECK", "VIDEO_HW_DECODING", "APPIMAGE_BUILD",
+                                 "__HAIKU__", "IS_PRERELEASE", "DEINIT_ON_LAUNCH", "GETTEXT_DUMMY_ENTRIES"}
 
 _TYPES = {"Bool": "bool", "Int": "int", "Float": "float", "String": "string"}
 _MAP = re.compile(r'^\s*m(Bool|Int|Float|String)Map\["([^"]+)"\]\s*=\s*\{(.*)$')
@@ -74,6 +80,7 @@ _STRING_DEFAULT = re.compile(r'^"((?:[^"\\]|\\.)*)"\s*,')
 _NUMBER = re.compile(r"^-?\d+(\.\d+)?f?$")
 _ARITHMETIC = re.compile(r"^(?!.*\*\*)[\d\s()*+\-]+$")  # digits and + - *, never **
 _PACKAGE = re.compile(r'ANDROID_APPLICATION_ID="([^"]+)"')
+_UPDATER_ON = 'option(APPLICATION_UPDATER "Set to OFF to build without the application updater" ON)'
 _VERSION = re.compile(r'#define PROGRAM_VERSION_STRING\s+"([^"]+)"')
 _EMULATOR = re.compile(r"%EMULATOR_([^%]+)%")  # ES-DE's own rule names: PLAY!, M64PLUS-FZ, MAME4DROID-2024
 _CORE = re.compile(r"/cores/([^/\s]+?)(?:_libretro_android|_libretro)\.so")  # mesen-s, bsnes-jg: a core may hold a hyphen
@@ -146,6 +153,7 @@ def scan(tree: Tree) -> Scan:
     _settings_file(settings, places, where)
     _gamelists(systemdata, read(GAMELIST_PARSER).splitlines(), places, keys, where)
     _folders(filedata, systemdata, {key.key[0] for key in keys if key.file == CFG}, places, where)
+    _menus(tree, keys, where)
     systems = _systems(read(SYSTEMS), read(FIND_RULES), where)
     build, where["build"] = _build(read(CMAKE).splitlines())
     version, where["version"] = _version(read(VERSION).splitlines())
@@ -248,6 +256,18 @@ def _keys(settings: list[str], skip: set[str], keys: list[Key], where: dict[str,
         raise ScanError(f"{SETTINGS}: no keys found in setDefaults")
 
 
+def _menus(tree: Tree, keys: list[Key], where: dict[str, str]) -> None:
+    """Each key a menu sets, with what the menu says of it. One with a list of choices becomes an enum, held as the type it has."""
+    shown = esdemenus.read(tree, _condition, {key.key[0]: key for key in keys})
+    for index, key in enumerate(keys):
+        if (menu := shown.get(key.key[0])) is None:
+            continue
+        keys[index] = replace(key, label=menu.label, menu_path=menu.menu_path, scale=menu.scale)
+        if menu.values is not None:
+            keys[index] = replace(keys[index], type="enum", values=menu.values, held_as="int" if key.type == "int" else None)
+        where[key_item(CFG, key.key)] += f", {menu.where}"
+
+
 # --- places ------------------------------------------------------------------------------------------
 
 
@@ -490,7 +510,11 @@ def _themes(tree: Tree, places: dict[str, Place], where: dict[str, str]) -> Them
 
 def _build(cmake: list[str]) -> tuple[Build, str]:
     """The package CMake compiles in. ES-DE's Android build files are closed, so there is no flavor and no
-    target SDK to read; the APK carries them."""
+    target SDK to read; the APK carries them. It builds with the updater, whose menu row ANDROID_MACROS counts on."""
+    find(cmake, _UPDATER_ON, CMAKE, "the updater's option")
+    for off in [number for number, line in enumerate(cmake, 1) if re.match(r"\s*(?:set|unset|option)\s*\(\s*APPLICATION_UPDATER\b", line) and _UPDATER_ON not in line]:
+        if "ANDROID" in cmake[off - 2] or not cmake[off - 2].startswith("if("):
+            raise ScanError(f"{CMAKE}:{off}: the updater is off in a build this scanner doesn't know, Android's perhaps")
     for number, line in enumerate(cmake, 1):
         match = _PACKAGE.search(line)
         if match:
diff --git a/src/reap/scan/apps/esdemenus.py b/src/reap/scan/apps/esdemenus.py
new file mode 100644
index 0000000..3c4283f
--- /dev/null
+++ b/src/reap/scan/apps/esdemenus.py
@@ -0,0 +1,842 @@
+"""ES-DE's menus, read from its C++ source (docs/topics/scanning.md#es-des-menus): for each key a menu sets, its name on
+screen, the menu it is in and its choices.
+
+The tie between a key and its row is the code that saves the menu: it sets the key from a control, and the control has a row
+with a name, and, for a list, the choices. The reader goes through a file's functions word by word, as an Android build
+compiles them. Whatever it can't tie or read is a ScanError with the file and line, never a guess, and so is a file that sets
+a key and is neither one of MENUS nor in NO_MENU."""
+
+from __future__ import annotations
+
+import math
+import re
+from collections.abc import Callable, Iterable, Iterator
+from dataclasses import dataclass, field
+
+from reap.appdata import Key
+from reap.errors import ScanError
+from reap.scan.apps.cpp import compiled_lines, strip_comment, without_comments
+from reap.scan.tree import Tree
+
+_GUIS = "es-app/src/guis/"
+MAIN_MENU = "GuiMenu"
+MENUS = tuple(
+    f"{_GUIS}{name}.cpp"
+    for name in (MAIN_MENU, "GuiScraperMenu", "GuiCollectionSystemsOptions", "GuiScreensaverOptions", "GuiMediaViewerOptions", "GuiSystemStatusOptions", "GuiGameImporter")
+)
+SETTINGS_HEADER = "es-core/src/Settings.h"
+SORTS = "es-app/src/FileSorts.cpp"
+SOURCES = ("es-app/src/", "es-core/src/")
+# Each other file that sets a key, and why it is no menu.
+NO_MENU = {
+    "es-app/src/ApplicationUpdater.cpp": "the day of the last check for an update",
+    "es-app/src/CollectionSystemsManager.cpp": "the theme it falls back to",
+    "es-app/src/FileData.cpp": "when a game was launched",
+    "es-app/src/UIModeController.cpp": "the mode left with the passkey",
+    "es-app/src/guis/GuiApplicationUpdater.cpp": "the folder the last update went to",
+    "es-app/src/main.cpp": "the command line, and the start-up",
+    "es-app/src/scrapers/Scraper.cpp": "a scraper that isn't there, put back to one that is",
+    "es-app/src/views/ViewController.cpp": "the ROM folder, which has no key on Android, and a start-up system that is gone",
+    "es-core/src/AudioManager.cpp": "a volume out of range",
+    "es-core/src/Settings.cpp": "the keys themselves",
+    SETTINGS_HEADER: "the keys themselves",
+    "es-core/src/ThemeData.cpp": "the theme it falls back to, and its transitions",
+    "es-core/src/Window.cpp": "the debug shortcuts",
+    "es-core/src/renderers/Renderer.cpp": "a display that isn't there",
+    "es-core/src/renderers/RendererOpenGL.cpp": "VSync where the driver has none",
+    "es-core/src/resources/TextureDataManager.cpp": "a VRAM limit out of range",
+    "es-core/src/utils/LocalizationUtil.cpp": "the language found",
+}
+# The keys whose choices ES-DE puts together as it runs: from a theme, or from the systems and collections there are.
+AS_IT_RUNS = frozenset({
+    "Theme", "ThemeVariant", "ThemeColorScheme", "ThemeFontSize", "ThemeAspectRatio", "ThemeTransitions", "ThemeLanguage",
+    "CollectionSystemsAuto", "CollectionSystemsCustom", "StartupSystem", "ImporterTargetSystem",
+})
+# What a menu sets along with another key, and shows no row for.
+ALONG = frozenset({"Debug", "ForceFull", "ForceKid", "ForceKiosk"})
+# The rows that set no key: the systems to scrape, which last as long as ES-DE runs.
+NO_KEY = frozenset({"SCRAPE THESE SYSTEMS"})
+# A key with choices that a menu also sets by itself: one that isn't a sort order is put back to its default.
+PUT_BACK = frozenset({"DefaultSortOrder"})
+
+_C_FILES = (".cpp", ".h", ".cc", ".cxx", ".hpp", ".inl")
+_SETTER = re.compile(r"(?<!\w)set(Bool|Int|Float|String)\s*\(")
+_SETTERS = {"setBool", "setInt", "setFloat", "setString"}
+_KEYED = _SETTERS | {f"get{default}{kind}" for default in ("", "Default") for kind in ("Bool", "Int", "Float", "String")}
+_DECLARED = re.compile(r"(?<!\w)(?:(set\w*)\s*[(<]|(\w+)\s*\(\s*const std::string&)")  # a setter, or anything else that takes a key's name
+_CONTROL = re.compile(r"(?<!\w)(OptionListComponent|SwitchComponent|SliderComponent|addSaveFunc|addWithLabel|addEditableTextComponent)(?!\w)")
+_TOKEN = re.compile(r'\s*(?:"((?:\\.|[^"\\])*)"|(\'(?:\\.|[^\'\\])+\')|([A-Za-z_]\w*)|(\d[\w.]*)|(->|::|<<|&&|\|\||[=!<>+\-*/|&^%]=|\+\+|--|\S))')
+_OPEN, _CLOSE = {"(": ")", "[": "]", "{": "}"}, {")": "(", "]": "[", "}": "{"}
+_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "'": "'", "\\": "\\"}
+_LIST, _SWITCH, _SLIDER, _TEXT = "OptionListComponent", "SwitchComponent", "SliderComponent", "TextComponent"
+_KINDS = (_LIST, _SWITCH, _SLIDER, _TEXT)
+_MENU_CODE = frozenset({_LIST, _SWITCH, _SLIDER, "add", "addSaveFunc", "addWithLabel", "addEditableTextComponent", "addEntry"})
+_GETTERS = ("getSelected", "getSelectedId", "getSelectedObjects", "getState", "getValue", "getHiddenValue")
+_TYPES = {"Bool": ("bool",), "Int": ("int",), "Float": ("float",), "String": ("string",)}
+# What a menu asks of a list, or does to it, that leaves its choices as they are.
+_HARMLESS = frozenset({
+    *_GETTERS, "getNumEntries", "getEnabled", "getParent", "getChildIndex", "selectEntry", "unselectEntry", "setEnabled", "setOpacity", "setCallback",
+    "add", "clearEntries",  # and these two are read
+})
+# How a list's choice reaches the file, `$` standing for the control: as the choice's value, as its place in the list, or as a sort order's words.
+_VALUE = ("$ -> getSelected ( )", "atoi ( $ -> getSelected ( ) . c_str ( ) )")
+_PLACE = "$ -> getSelectedId ( )"
+_SORT = "$ . get ( ) -> getSelected ( ) -> description"
+# What a menu does with the sort orders: it lists every one but the last two, each by its own words. Nothing else there may name their number.
+_SORTS_COUNTED = "unsigned int numSortTypes { static_cast < unsigned int > ( FileSorts :: SortTypes . size ( ) - 2 ) } ;"
+_SORT_NAME = "Utils :: String :: toUpper ( _ ( sort . description . c_str ( ) ) ) , & sort"
+_SORTS_LISTED = (
+    "for ( unsigned int i { 0 } ; i < numSortTypes ; ++ i ) { const FileData :: SortType & sort { FileSorts :: SortTypes [ i ] } ; if ( sort . description == sortOrder ) "
+    f"$ -> add ( {_SORT_NAME} , true ) ; else $ -> add ( {_SORT_NAME} , false ) ; }}"
+)
+_ALL_SORTS = "SortTypes { typesArr , typesArr + sizeof ( typesArr ) / sizeof ( typesArr [ 0 ] ) } ;"
+# How a slider's number reaches the file: as it is, or times a number, where the screen shows another unit than the file holds.
+_SLID = re.compile(r"static_cast < int > \( (?:\$ -> getValue \( \)|std :: round \( \$ -> getValue \( \) \)(?: \* \( (\d+(?: \* \d+)*) \))?) \)")
+
+
+@dataclass(frozen=True)
+class Shown:
+    """A key as a menu shows it: its name on screen, the entries that lead there, its choices (None for any but a list
+    written out in the source), how many of the file's units make one on the screen (None where they are the same), and the
+    file and line of its row."""
+
+    label: str
+    menu_path: tuple[str, ...]
+    values: tuple[tuple[str, str], ...] | None
+    scale: int | None
+    where: str
+
+
+@dataclass(frozen=True)
+class _Token:
+    kind: str  # text, name, number or mark
+    text: str
+    line: int
+
+
+@dataclass(eq=False)
+class _Control:
+    """A control of a menu. `made_in` is the method it was made in, and `block` the brace; `entries` a list's choices, each a value, or None for one that
+    isn't written out, its name and its line, in order; `unsure` is why they may not be all there is, with the line, and
+    `strange` the same for what no loop explains."""
+
+    kind: str
+    name: str
+    file: str
+    line: int
+    made_in: str
+    block: int
+    title: str | None
+    rows: list[_Row] = field(default_factory=list)
+    entries: list[tuple[str | None, str | None, int]] = field(default_factory=list)
+    unsure: str | None = None
+    strange: str | None = None
+    starts_from: set[str] = field(default_factory=set)  # the keys a switch starts from, each as it is
+
+
+@dataclass(eq=False)
+class _Function:
+    """A method of a menu's class, and where the entries in it lead: (the entry's name, or None for a menu it opens itself,
+    the class, the method)."""
+
+    file: str
+    cls: str
+    name: str
+    tokens: list[_Token]
+    leads: list[tuple[str | None, str, str]] = field(default_factory=list)
+    settings: list[tuple[str, int]] = field(default_factory=list)  # each GuiSettings made in it: its variable, and the brace it is made in
+
+
+_Row = tuple[str | None, str, _Function, int]  # a row's name, what it is added to, the method that adds it, and the line
+
+
+@dataclass(frozen=True)
+class _Tie:
+    control: _Control
+    shape: str
+    setter: str
+    line: int
+
+
+def read(tree: Tree, condition: Callable[[str, int, str], bool], keys: dict[str, Key]) -> dict[str, Shown]:
+    """Each key a menu sets, by its name. `condition(expression, line, file)` is whether an Android build takes a #if, and `keys`
+    the app's own keys by name, which each one a menu sets must be among."""
+    _sweep(tree)
+    reader = _Reader(tree, condition)
+    for file in MENUS:
+        reader.file(file)
+    return reader.shown(keys)
+
+
+def _sweep(tree: Tree) -> None:
+    """Every source file that sets a key is a menu parsed here, or one named in NO_MENU, which shows none of the controls."""
+    declared = {"".join(names) for line in tree.read(SETTINGS_HEADER).splitlines() for names in _DECLARED.findall(strip_comment(line))} - {"setDefaults"}
+    if not _SETTERS <= declared <= _KEYED:
+        found = ", ".join(sorted(declared - _KEYED)) or "one fewer"
+        raise ScanError(f"{SETTINGS_HEADER}: has {found} to set or ask for a key with, and this scanner knows {', '.join(sorted(_KEYED))}")
+    setting: dict[str, str] = {}
+    for prefix in SOURCES:
+        for path, line in tree.lines_holding(sorted(_SETTERS), _C_FILES, prefix):
+            if _SETTER.search(strip_comment(line)):
+                setting.setdefault(path, line.strip())
+    strange = [f"{path} (`{line}`)" for path, line in sorted(setting.items()) if path not in MENUS and path not in NO_MENU]
+    if strange:
+        raise ScanError(f"sets a key, and is neither a menu this scanner parses nor listed as none: {', '.join(strange)}")
+    for path in MENUS:  # a menu's header only declares: code there could change a control unseen
+        header = path.removesuffix(".cpp") + ".h"
+        for number, line in enumerate(without_comments(tree.read(header).splitlines(), header), 1):
+            if "->" in strip_comment(line):
+                raise ScanError(f"{header}:{number}: has code, which this reader doesn't read: find what it does to the menu")
+    for path in sorted(setting.keys() & NO_MENU.keys()):
+        lines = tree.read(path).splitlines()
+        for number, line in enumerate(without_comments(lines, path), 1):
+            if (found := _CONTROL.search(strip_comment(line))) and not line.lstrip().startswith("#"):
+                raise ScanError(f"{path}:{number}: has {found[1]}, and is listed as no menu: parse it, or fix why it is listed")
+
+
+# --- words ---------------------------------------------------------------------------------------------
+
+
+def _tokens(lines: list[tuple[int, str]], file: str) -> list[_Token]:
+    got: list[_Token] = []
+    for number, line in lines:
+        if line.lstrip().startswith("#"):
+            define = re.match(r"\s*#\s*define\s+\w+(\()?", line)
+            if define and (define[1] or line.rstrip().endswith("\\") or _SETTER.search(line) or _CONTROL.search(line)):
+                raise ScanError(f"{file}:{number}: a macro that may hold a menu's code, which this reader doesn't follow")
+            if re.match(r"\s*#\s*include\b", line):
+                got.append(_Token("include", "#include", number))
+            continue
+        text, at = line.rstrip(), 0
+        while at < len(text):
+            found = _TOKEN.match(text, at)
+            at = found.end()  # a mark is any character, so there is always a match
+            quoted, character, name, digits, mark = found.groups()
+            if quoted is not None:
+                if got and got[-1].kind == "name" and got[-1].text.endswith("R") and found.start() == found.start(1) - 1:
+                    raise ScanError(f"{file}:{number}: a raw text, which this reader doesn't follow")
+                if got and got[-1].kind == "text":  # two texts side by side are one
+                    got[-1] = _Token("text", got[-1].text + quoted, got[-1].line)
+                else:
+                    got.append(_Token("text", quoted, number))
+            elif name:
+                got.append(_Token("name", name, number))
+            elif digits or character:
+                got.append(_Token("number", digits or character, number))
+            else:
+                got.append(_Token("mark", mark, number))
+    return got
+
+
+def _pairs(tokens: list[_Token], file: str) -> dict[int, int]:
+    """Each opening bracket's index, with its closing one's."""
+    pairs: dict[int, int] = {}
+    stack: list[int] = []
+    for index, token in enumerate(tokens):
+        if token.kind != "mark":
+            continue
+        if token.text in _OPEN:
+            stack.append(index)
+        elif token.text in _CLOSE:
+            if not stack or tokens[stack[-1]].text != _CLOSE[token.text]:
+                raise ScanError(f"{file}:{token.line}: a {token.text} that closes nothing")
+            pairs[stack.pop()] = index
+    if stack:
+        raise ScanError(f"{file}:{tokens[stack[-1]].line}: a {tokens[stack[-1]].text} that is never closed")
+    return pairs
+
+
+def _plain(tokens: list[_Token]) -> str:
+    return " ".join(f'"{token.text}"' if token.kind == "text" else token.text for token in tokens)
+
+
+def _text(tokens: list[_Token], file: str) -> str | None:
+    """A text written out in the source, as it is or to be translated, `_("…")` and `_p("…", "…")`; None for anything else."""
+    words = list(tokens)
+    while len(words) > 2 and words[0].text == "(" and words[-1].text == ")" and words[0].kind == "mark":
+        words = words[1:-1]
+    if len(words) == 4 and words[0].text == "_" and words[1].text == "(":
+        words = words[2:3]
+    elif len(words) == 6 and words[0].text == "_p" and words[1].text == "(" and words[2].kind == "text" and words[3].text == ",":
+        words = words[4:5]
+    if len(words) != 1 or words[0].kind != "text":
+        return None
+
+    def character(found: re.Match[str]) -> str:
+        if found[1] not in _ESCAPES:
+            raise ScanError(f"{file}:{words[0].line}: can't read {found[0]} in a text")
+        return _ESCAPES[found[1]]
+
+    return re.sub(r"\\(.)", character, words[0].text)
+
+
+# --- a file's functions --------------------------------------------------------------------------------
+
+
+class _Reader:
+    def __init__(self, tree: Tree, condition: Callable[[str, int, str], bool]) -> None:
+        self.tree, self.condition = tree, condition
+        self.functions: dict[tuple[str, str], _Function] = {}
+        self.ties: dict[str, list[_Tie]] = {}
+        self.rows: list[_Row] = []
+        self.loose: dict[str, str] = {}  # a key set from something that is no control, or to a fixed value, and where
+
+    def compiled(self, file: str) -> list[_Token]:
+        lines = without_comments(self.tree.read(file).splitlines(), file)
+        taken = compiled_lines(lines, 0, len(lines) - 1, lambda expression, number: self.condition(expression, number, file), file)
+        return _tokens([(number, strip_comment(line)) for number, line in taken], file)
+
+    def file(self, file: str) -> None:
+        tokens = self.compiled(file)
+        pairs = _pairs(tokens, file)
+        members: dict[str, _Control] = {}
+        outside = list(tokens)
+        found: list[_Function] = []
+        for cls, name, start, end in self._methods(tokens, pairs, file):
+            function = _Function(file, cls, name, tokens[start + 1 : end])
+            if (cls, name) in self.functions:
+                raise ScanError(f"{file}:{tokens[start].line}: {cls}::{name} is there twice")
+            self.functions[cls, name] = function
+            found.append(function)
+            outside[start + 1 : end] = [None] * (end - start - 1)
+            if included := next((token for token in function.tokens if token.kind == "include"), None):
+                raise ScanError(f"{file}:{included.line}: a file included in the middle of {cls}::{name}, which this reader doesn't read")
+        for before, token in zip(outside, outside[1:]):
+            if token is not None and token.kind == "name" and (_sets(token) or token.text in _MENU_CODE) and (before is None or before.text != "::"):  # not a method's own name
+                raise ScanError(f"{file}:{token.line}: {token.text} outside the methods of its class, where this reader doesn't look")
+        own = {function.name for function in found}
+        for function in sorted(found, key=lambda one: one.name != one.cls):  # a constructor first: it makes the controls the others use
+            _Body(self, function, members, own).read()
+
+    def _methods(self, tokens: list[_Token], pairs: dict[int, int], file: str) -> Iterator[tuple[str, str, int, int]]:
+        """(class, method, its opening brace, its closing one) of each method the file defines."""
+        at = 0
+        while at < len(tokens):
+            if tokens[at].text == "::" and at and at + 2 < len(tokens):
+                name = at + 2 if tokens[at + 1].text == "~" else at + 1
+                if tokens[name].kind == "name" and name + 1 < len(tokens) and tokens[name + 1].text == "(":
+                    after = pairs[name + 1] + 1
+                    while after < len(tokens) and tokens[after].text in ("const", "override", "noexcept"):
+                        after += 1
+                    if after < len(tokens) and tokens[after].text == "->":  # a return type after the parameters
+                        while after < len(tokens) and tokens[after].text not in ("{", ";"):
+                            after += 1
+                    if after < len(tokens) and tokens[after].text == ":":  # what a constructor starts its members as
+                        after += 1
+                        while after < len(tokens) and not (tokens[after].text == "{" and tokens[after - 1].text in ("}", ")")):
+                            after = pairs[after] + 1 if tokens[after].text in _OPEN and tokens[after].kind == "mark" else after + 1
+                    if after < len(tokens) and tokens[after].text == "{":
+                        yield tokens[at - 1].text, ("~" if name == at + 2 else "") + tokens[name].text, after, pairs[after]
+                        at = pairs[after] + 1
+                        continue
+            at = pairs[at] + 1 if at in pairs else at + 1
+
+    # --- what the files say, together ---------------------------------------------------------------------
+
+    def paths(self) -> dict[tuple[str, str], list[tuple[str, ...]]]:
+        """The shortest ways to each method from the main menu, as the entries you open. A menu a method opens by itself is as near
+        as the method."""
+        start = (MAIN_MENU, MAIN_MENU)
+        if start not in self.functions:
+            raise ScanError(f"{MENUS[0]}: no {MAIN_MENU}::{MAIN_MENU}, which lists the main menu")
+        paths: dict[tuple[str, str], list[tuple[str, ...]]] = {start: [()]}
+        queue = [(start, ())]
+        while queue:
+            method, path = queue.pop(0)
+            for label, cls, name in self.functions[method].leads:
+                longer = path if label is None else (*path, label)
+                known = paths.setdefault((cls, name), [])
+                if (cls, name) in self.functions and longer not in known and (not known or len(longer) <= len(known[0])):
+                    if known and len(longer) < len(known[0]):
+                        known.clear()
+                    known.append(longer)
+                    queue.append(((cls, name), longer))
+        return paths
+
+    def shown(self, keys: dict[str, Key]) -> dict[str, Shown]:
+        paths = self.paths()
+        got: dict[str, Shown] = {}
+        for name, ties in sorted(self.ties.items()):
+            first = ties[0]
+            at = f"{first.control.file}:{first.line}"
+            controls = {tie.control for tie in ties}
+            if len(controls) > 1:
+                raise ScanError(f"{at}: {name} is set from two controls, {' and '.join(sorted(f'{one.name} (line {one.line})' for one in controls))}")
+            if name not in keys:
+                raise ScanError(f"{at}: a menu sets {name}, which Settings.cpp doesn't have in an Android build")
+            if keys[name].type not in _TYPES[first.setter]:
+                raise ScanError(f"{at}: set{first.setter} sets {name}, which is a {keys[name].type}")
+            label, path, line = self._row(name, first.control, paths)
+            values, scale = self._values(name, ties, keys[name]), self._scale(name, ties)
+            if values is not None and name in self.loose and name not in PUT_BACK:
+                raise ScanError(f"{self.loose[name]}: {name} is set to something else than the choice here too: find when, and teach the reader")
+            got[name] = Shown(label, path, values, scale, f"{first.control.file}:{line}")
+        for name, where in sorted(self.loose.items()):
+            if name not in self.ties and name not in ALONG:
+                raise ScanError(f"{where}: {name} is set here, and this reader can't tie it to a control")
+        self._rows_without(self.ties.values())
+        return got
+
+    def _rows_without(self, tied: Iterable[list[_Tie]]) -> None:
+        """Each row whose name is written out shows a key, or is a stand-in for one that does, switched off, by the same name."""
+        known = {(row[0], row[2].cls) for ties in tied for tie in ties for row in tie.control.rows}
+        for label, _receiver, function, line in self.rows:
+            if label is not None and (label, function.cls) not in known and label not in NO_KEY:
+                raise ScanError(f"{function.file}:{line}: the row {label!r} sets no key this reader sees")
+
+    def _row(self, name: str, control: _Control, paths: dict[tuple[str, str], list[tuple[str, ...]]]) -> tuple[str, tuple[str, ...], int]:
+        at = f"{control.file}:{control.line}"
+        if not control.rows:
+            raise ScanError(f"{at}: {control.name}, which {name} is set from, has no row in a menu")
+        label, receiver, function, line = control.rows[0]
+        at = f"{control.file}:{line}"
+        if label is None or any(row[0] != label for row in control.rows):
+            raise ScanError(f"{at}: can't read the one name {name} has on screen")
+        # the one menu the method makes, or its class's own where it makes none
+        made = [menu for menu, block in function.settings if block == -1 or menu == receiver]
+        if any(row[1] != receiver for row in control.rows) or made != ([] if receiver in ("", "mMenu") else [receiver]):
+            raise ScanError(f"{at}: {name}'s row may be in another menu than {function.cls}::{function.name}'s one, which this reader doesn't follow")
+        ways = [path for path in paths.get((function.cls, function.name), ()) if path]
+        if len(ways) != 1:
+            found = f"{len(ways)} entries" if ways else "no entry"
+            raise ScanError(f"{at}: {found} of a menu lead{'' if ways else 's'} to {function.cls}::{function.name}, where {name} is")
+        return label, ways[0], line
+
+    def _values(self, name: str, ties: list[_Tie], key: Key) -> tuple[tuple[str, str], ...] | None:
+        control, shape = ties[0].control, ties[0].shape
+        at = f"{control.file}:{ties[0].line}"
+        if any(tie.shape != shape for tie in ties):
+            raise ScanError(f"{at}: {name} is set from {control.name} in two ways")
+        if control.kind == _SWITCH:
+            if shape not in ("$ -> getState ( )", "") or control.starts_from != {name}:
+                raise ScanError(f"{at}: the switch {control.name} doesn't start from {name} and save it as it is")
+            return None
+        if control.kind != _LIST:
+            return None
+        choices, why = self._choices(control, shape)
+        if name in AS_IT_RUNS:
+            if choices is not None:
+                raise ScanError(f"{at}: every choice of {name} can be read now: take it out of the lists ES-DE makes as it runs")
+            return None
+        if choices is None:
+            raise ScanError(why)
+        values = [value for value, _label in choices]
+        if len(set(values)) != len(values):
+            raise ScanError(f"{at}: a choice of {name} is there twice")
+        if key.default not in values:
+            raise ScanError(f"{at}: {name} starts as {key.default!r}, which isn't among its choices: {', '.join(values)}")
+        return tuple(choices)
+
+    def _scale(self, name: str, ties: list[_Tie]) -> int | None:
+        control, shape = ties[0].control, ties[0].shape
+        if control.kind != _SLIDER:
+            return None
+        found = _SLID.fullmatch(shape)
+        if found is None:
+            raise ScanError(f"{control.file}:{ties[0].line}: {name}'s number reaches the file as `{shape}`, which this reader doesn't follow")
+        scale = math.prod(int(part) for part in found[1].split(" * ")) if found[1] else 1
+        return scale if scale != 1 else None
+
+    def _choices(self, control: _Control, shape: str) -> tuple[list[tuple[str, str]] | None, str]:
+        """A list's choices, each with its name, or None and why they can't be read."""
+        if control.strange is not None:
+            return None, control.strange
+        if shape == _SORT:
+            return self._sorts(control), ""
+        if shape not in (*_VALUE, _PLACE):
+            return None, f"{control.file}:{control.line}: {control.name}'s choice reaches the file as `{shape}`, which this reader doesn't follow"
+        if not control.entries:
+            return None, f"{control.file}:{control.line}: {control.name} has no choices this reader sees"
+        if control.unsure is not None:
+            return None, control.unsure
+        choices = []
+        for place, (value, label, line) in enumerate(control.entries):
+            if shape == _PLACE:
+                value = str(place)
+            if value is None or label is None:
+                return None, f"{control.file}:{line}: can't read this choice of {control.name}"
+            choices.append((value, label))
+        return choices, ""
+
+    def _sorts(self, control: _Control) -> list[tuple[str, str]]:
+        """The sort orders a list offers: FileSorts.cpp's, less the last two."""
+        function = control.rows[0][2]
+        body = _plain(function.tokens)
+        for wanted in (_SORTS_COUNTED, _SORTS_LISTED.replace("$", control.name)):
+            if wanted not in body:
+                raise ScanError(f"{control.file}:{control.line}: {function.cls}::{function.name} no longer lists the sort orders as this reader knows: `{wanted}`")
+        if len(control.entries) != 2 or sum(token.text == "numSortTypes" for token in function.tokens) != 3:  # the count, the loop that looks for yours, and this one
+            raise ScanError(f"{control.file}:{control.line}: {function.cls}::{function.name} does more with the sort orders than this reader knows")
+        tokens = self.compiled(SORTS)
+        pairs = _pairs(tokens, SORTS)
+        start = next((index for index in range(len(tokens)) if tokens[index].text == "typesArr" and [t.text for t in tokens[index + 1 : index + 4]] == ["[", "]", "{"]), None)
+        if start is None or _ALL_SORTS not in _plain(tokens):
+            raise ScanError(f"{SORTS}: no typesArr, the sort orders, or SortTypes isn't all of it")
+        names = []
+        for part in _split(tokens[start + 4 : pairs[start + 3]]):
+            if [token.text for token in part[:5]] != ["FileData", "::", "SortType", "(", "&"] or len(part) != 9 or part[7].kind != "text":
+                raise ScanError(f"{SORTS}:{part[0].line}: can't read this sort order")
+            names.append(_text(part[7:8], SORTS) or "")
+        if len(names) < 3 or not all(name.startswith("system, ") for name in names[-2:]):
+            raise ScanError(f"{SORTS}: the last two sort orders aren't the system's, which the menu leaves out")
+        return [(name, name.upper()) for name in names[:-2]]
+
+
+def _sets(token: _Token) -> bool:
+    return token.kind == "name" and token.text in _SETTERS
+
+
+def _split(tokens: list[_Token]) -> list[list[_Token]]:
+    """What is between the commas that stand outside every bracket."""
+    parts: list[list[_Token]] = [[]]
+    deep = 0
+    for token in tokens:
+        if token.kind == "mark":
+            deep += (token.text in _OPEN) - (token.text in _CLOSE)
+            if token.text == "," and deep == 0:
+                parts.append([])
+                continue
+        parts[-1].append(token)
+    return [part for part in parts if part]
+
+
+# --- one function --------------------------------------------------------------------------------------
+
+
+class _Body:
+    """One method's code, read in order: the controls it makes, their choices and rows, what saves them, and where its entries
+    lead. `members` are the class's own controls, shared by its methods."""
+
+    def __init__(self, reader: _Reader, function: _Function, members: dict[str, _Control], own: set[str]) -> None:
+        self.reader, self.function, self.members, self.own = reader, function, members, own
+        self.tokens, self.file = function.tokens, function.file
+        self.pairs = _pairs(self.tokens, self.file)
+        self.at = 0  # the word being read
+        self.controls: list[_Control] = []
+        self.labels: list[list] = []  # each row: its variable, the brace it is declared in, and its name so far, in a list of one
+        self.edits: dict[str, tuple[str, str, int]] = {}  # a function that saves what is typed: its key, the setter and the line
+        self.tied: set[int] = set()  # the calls that set a key, already accounted for
+        self.blocks: list[int] = []  # the brace each token stands in, -1 for the method's own
+        self.brackets: list[int] = []  # and the bracket of any kind, or -1
+        blocks, brackets = [-1], [-1]
+        for index, token in enumerate(self.tokens):
+            mark = token.text if token.kind == "mark" else ""
+            if mark in _CLOSE:
+                brackets.pop()
+            if mark == "}":
+                blocks.pop()
+            self.blocks.append(blocks[-1])
+            self.brackets.append(brackets[-1])
+            if mark in _OPEN:
+                brackets.append(index)
+            if mark == "{":
+                blocks.append(index)
+
+    def control(self, name: str) -> _Control | None:
+        """The control a name stands for at the word being read: the last one made under it whose brace is still open."""
+        return next((one for one in reversed(self.controls) if one.name == name and self._open(one.block)), None) or self.members.get(name)
+
+    def _row_named(self, name: str) -> list | None:
+        return next((row for row in reversed(self.labels) if row[0] == name and self._open(row[1])), None)
+
+    def _open(self, block: int) -> bool:
+        inside = self.blocks[self.at]
+        while inside != block and inside != -1:
+            inside = self.blocks[inside]
+        return inside == block
+
+    def arguments(self, index: int) -> list[list[_Token]]:
+        """The arguments of the call whose opening parenthesis is at an index."""
+        return _split(self.tokens[index + 1 : self.pairs[index]])
+
+    def read(self) -> None:
+        for index, token in enumerate(self.tokens):
+            if token.kind != "name" or index + 1 >= len(self.tokens):
+                continue
+            self.at = index
+            self._use(index)
+            following = self.tokens[index + 1].text
+            if token.text == "make_shared" and following == "<":
+                self._made(index)
+            elif token.text == "new" and self.tokens[index + 1].kind == "name":
+                self._new(index)
+            elif following == "(":
+                handler = {
+                    "add": self._add, "addWithLabel": self._label, "addEditableTextComponent": self._label, "addSaveFunc": self._save, "setState": self._state,
+                    "addEntry": self._entry, "addElement": self._element, "makeAcceptInputHandler": self._opens, "clearEntries": self._cleared,
+                    "setValue": self._reworded, "setText": self._reworded,
+                }.get(token.text)
+                if handler is not None:
+                    handler(index)
+                elif _sets(token):
+                    self._set(index)
+            elif token.text == "elements" and [t.text for t in self.tokens[index + 1 : index + 3]] == [".", "clear"]:
+                if (row := self._row_named(self.tokens[index - 2].text)) is not None:
+                    row[2:] = []
+            elif token.text == "ComponentListRow" and self.tokens[index + 1].kind == "name":
+                self.labels.append([self.tokens[index + 1].text, self.blocks[index]])
+            elif following == "=" and (row := self._row_named(token.text)) is not None:
+                row[2:] = []
+
+    def _receiver(self, index: int) -> str:
+        """What a call is made on: the name before its `->` or `.`, or nothing for the menu's own."""
+        if index and self.tokens[index - 1].text in ("->", "."):
+            return self.tokens[index - 2].text if index >= 2 and self.tokens[index - 2].kind == "name" else "?"
+        return ""
+
+    def _use(self, index: int) -> None:
+        """A list named any other way than this reader follows may get a choice there: handed to a function, or asked for something
+        this reader doesn't know."""
+        control = self.control(self.tokens[index].text)
+        owner = self.tokens[index - 2].text if index >= 2 and self.tokens[index - 1].text in ("->", ".", "::") else "this"
+        if control is None or control.kind != _LIST or owner != "this":
+            return
+        after = [token.text for token in self.tokens[index + 1 : index + 7]]
+        if after[:4] == [".", "get", "(", ")"]:
+            after = after[4:]
+        if after[0] == "->" and after[1] in _HARMLESS:
+            return
+        opening = self.brackets[index]
+        captured = opening >= 0 and self.tokens[opening].text == "[" and self.tokens[index - 1].text in ("[", ",", "&") and after[0] in (",", "]")
+        if captured or (opening >= 1 and self.tokens[opening - 1].text == "addWithLabel"):
+            return
+        control.strange = control.strange or f"{self.file}:{self.tokens[index].line}: `{control.name}` used in a way this reader doesn't follow, which may add a choice"
+
+    def _made(self, index: int) -> None:
+        """`auto x = std::make_shared<OptionListComponent<…>>(…)`, or a member's, or one a declared pointer starts as."""
+        kind = self.tokens[index + 2].text
+        if kind not in _KINDS:
+            return
+        opening = next(at for at in range(index, len(self.tokens)) if self.tokens[at].text == "(")
+        before = index - 3 if self.tokens[index - 1].text == "::" else index - 1
+        if before < 1 or self.tokens[before].text not in ("=", "{") or self.tokens[before - 1].kind != "name":
+            if kind == _TEXT:
+                return  # a row's own text, or an argument
+            raise ScanError(f"{self.file}:{self.tokens[index].line}: a {kind} with no name this reader sees")
+        name = self.tokens[before - 1].text
+        arguments = self.arguments(opening)
+        title = _text(arguments[0], self.file) if arguments and kind == _TEXT else None
+        control = _Control(kind, name, self.file, self.tokens[index].line, self.function.name, self.blocks[index], title)
+        declared = self.tokens[before].text == "{" or (before >= 2 and self.tokens[before - 2].kind == "name")
+        if kind == _LIST and [[token.text for token in one] for one in arguments[1:]] not in ([], [["false"]]):
+            control.strange = f"{self.file}:{control.line}: {name} is made as more than a list to choose one from, which this reader doesn't follow"
+        if declared:
+            self.controls.append(control)
+        else:
+            self.members[name] = control
+
+    def _new(self, index: int) -> None:
+        made = self.tokens[index + 1].text
+        if made == "GuiSettings":
+            before = self.tokens[index - 1].text
+            if index >= 2 and before in ("=", "{", "("):
+                self.function.settings.append((self.tokens[index - 2].text, self.blocks[index]))
+        elif made.startswith("Gui") and not self._inside_an_entry(index):
+            self.function.leads.append((None, made, made))
+
+    def _inside_an_entry(self, index: int) -> bool:
+        """Whether a token is in what an entry or a row of the menu does when it is opened."""
+        return any(
+            opening < index < closing and opening and self.tokens[opening - 1].text in ("addEntry", "makeAcceptInputHandler")
+            for opening, closing in self.pairs.items()
+        )
+
+    def _add(self, index: int) -> None:
+        name = self._receiver(index)
+        control = self.control(name)
+        line = self.tokens[index].line
+        if control is None or control.kind != _LIST:
+            raise ScanError(f"{self.file}:{line}: a choice added to `{name}`, which this reader knows as no list")
+        arguments = self.arguments(index + 1)
+        if len(arguments) < 3:
+            raise ScanError(f"{self.file}:{line}: can't read this choice of {name}")
+        label, value = _text(arguments[0], self.file), _text(arguments[1], self.file)
+        chosen = {token.text for token in arguments[2] if token.kind == "text"}  # it's the chosen one where the file has its value
+        if value is not None and chosen and value not in chosen:
+            raise ScanError(f"{self.file}:{line}: a choice of {name} whose value isn't the one it is chosen by")
+        control.entries.append((value, label, line))
+        if self.tokens[index - 3].text not in (";", "{", "}") or (self.function.name, self.blocks[index]) != (control.made_in, control.block):
+            control.unsure = control.unsure or f"{self.file}:{line}: a choice of {name} that is there only sometimes"
+
+    def _cleared(self, index: int) -> None:
+        control = self.control(self._receiver(index))
+        if control is not None:
+            control.strange = control.strange or f"{self.file}:{self.tokens[index].line}: the choices of {control.name} are taken out and put together again"
+
+    def _reworded(self, index: int) -> None:
+        if (control := self.control(self._receiver(index))) is not None and control.kind == _TEXT:
+            control.title = None
+
+    def _label(self, index: int) -> None:
+        arguments = self.arguments(index + 1)
+        control = self.control(arguments[1][0].text) if len(arguments) > 1 and len(arguments[1]) == 1 else None
+        if control is None:
+            raise ScanError(f"{self.file}:{self.tokens[index].line}: a row for a control this reader doesn't know")
+        control.rows.append((_text(arguments[0], self.file), self._receiver(index), self.function, self.tokens[index].line))
+        self.reader.rows.append(control.rows[-1])
+
+    def _state(self, index: int) -> None:
+        control = self.control(self._receiver(index))
+        given = self.tokens[index + 2 : self.pairs[index + 1]]
+        if control is not None and (key := _stored(given)) is not None:
+            control.starts_from.add(key)
+        elif control is not None and any(token.text in ("getBool", "getString", "getInt", "getFloat") for token in given):
+            control.starts_from.add(_plain(given))  # something worked out from a key: no key's name
+
+    # --- what saves a key ----------------------------------------------------------------------------------
+
+    def _getter(self, tokens: list[_Token]) -> dict[str, _Control]:
+        """The controls an expression asks for their value, by name."""
+        got = {}
+        for at, token in enumerate(tokens):
+            if token.kind == "name" and token.text in _GETTERS and at >= 2 and tokens[at - 1].text in ("->", "."):
+                back = at - 2
+                if tokens[back].text == ")" and back >= 3 and tokens[back - 2].text == "get":  # x.get()->
+                    back -= 4
+                if (control := self.control(tokens[back].text)) is not None:
+                    got[tokens[back].text] = control
+        return got
+
+    def _save(self, index: int) -> None:
+        """A function run when the menu is left: each key it sets from a control is that control's. One that sets a key only to
+        fixed values, as a switch's may, is tied by the key it compares the one control with."""
+        body = self.tokens[index + 2 : self.pairs[index + 1]]
+        offset = index + 2
+        local: dict[str, tuple[_Control, str]] = {}
+        sets: list[tuple[str, str, int]] = []
+        whole: set[int] = set()  # where a local is all a key is set to
+        tied = False
+        for at, token in enumerate(body):
+            where = offset + at
+            if token.kind == "name" and token.text in local and where not in whole and not self._only_looks(where):
+                control, shape = local[token.text]
+                local[token.text] = (control, f"{shape}, perhaps changed after")
+            elif token.text in ("{", "=") and at and body[at - 1].kind == "name":
+                end = self.pairs[where] - offset if token.text == "{" else next((i for i in range(at, len(body)) if body[i].text == ";"), len(body))
+                given = body[at + 1 : end]
+                if (asked := self._getter(given)) and len(asked) == 1 and not any(one.text in ("{", ";") for one in given):
+                    ((name, control),) = asked.items()
+                    local[body[at - 1].text] = (control, _shape(given, name))
+            if not _sets(token) or body[at + 1].text != "(":
+                continue
+            key, value = self._call(where)
+            self.tied.add(where)
+            sets.append((key, token.text[3:], token.line))
+            asked = self._getter(value)
+            named = [local[one.text] for one in value if one.text in local]
+            if len(asked) + len(named) > 1:
+                raise ScanError(f"{self.file}:{token.line}: {key} is set from two controls at once")
+            if asked:
+                ((name, control),) = asked.items()
+                found = (control, _shape(value, name))
+            elif named:
+                found = (named[0][0], named[0][1] if len(value) == 1 else _plain(value))
+                if len(value) == 1:
+                    whole.add(self.pairs[where + 1] - 1)
+            else:
+                self.reader.loose.setdefault(key, f"{self.file}:{token.line}")
+                continue
+            tied = True
+            self.reader.ties.setdefault(key, []).append(_Tie(found[0], found[1], token.text[3:], token.line))
+        if sets and not tied:
+            controls = self._getter(body)
+            compared = {key for at in range(len(body)) if (key := _stored(body[at : at + 10])) is not None} & {key for key, _setter, _line in sets}
+            if len(controls) == 1 and len(compared) == 1:
+                (control,), (key,) = controls.values(), compared
+                setter, line = next((setter, line) for name, setter, line in sets if name == key)
+                self.reader.ties.setdefault(key, []).append(_Tie(control, "", setter, line))
+
+    def _only_looks(self, index: int) -> bool:
+        """Whether a local is compared, logged or captured here, which leaves it as it is."""
+        before, after = self.tokens[index - 1].text, self.tokens[index + 1].text
+        captured = self.brackets[index] >= 0 and self.tokens[self.brackets[index]].text == "[" and before in ("[", ",") and after in (",", "]")
+        return captured or before in ("==", "!=", "<<") or after in ("==", "!=")
+
+    def _call(self, index: int) -> tuple[str, list[_Token]]:
+        """The key a call sets, and what to."""
+        arguments = self.arguments(index + 1)
+        key = _text(arguments[0], self.file) if arguments else None
+        if key is None or len(arguments) != 2:
+            raise ScanError(f"{self.file}:{self.tokens[index].line}: can't read which key this sets")
+        return key, arguments[1]
+
+    def _set(self, index: int) -> None:
+        """A key set anywhere but in a save function: to what was typed, where the function that does it has a name and one
+        parameter, which is all it sets the key to."""
+        if index in self.tied:
+            return
+        key, value = self._call(index)
+        line = self.tokens[index].line
+        opening = self.blocks[index]
+        if opening > 0:
+            head = self._lambda(opening)
+            if head is not None and len(value) == 1 and value[0].text == head[1]:
+                self.edits[head[0]] = (key, self.tokens[index].text[3:], line)
+                return
+        self.reader.loose.setdefault(key, f"{self.file}:{line}")
+
+    def _lambda(self, opening: int) -> tuple[str, str] | None:
+        """The name and the one parameter of `auto name = [..](const std::string& parameter) {`, by its brace."""
+        if self.tokens[opening - 1].text != ")":
+            return None
+        start = next((at for at, closing in self.pairs.items() if closing == opening - 1), 0)
+        capture = next((at for at, closing in self.pairs.items() if closing == start - 1), 0)
+        if capture < 2 or self.tokens[capture].text != "[" or self.tokens[capture - 1].text != "=" or _plain(self.tokens[start + 1 : opening - 2]) != "const std :: string &":
+            return None
+        return self.tokens[capture - 2].text, self.tokens[opening - 2].text
+
+    # --- where the entries lead ------------------------------------------------------------------------------
+
+    def _leads(self, tokens: list[_Token], label: str | None) -> None:
+        for at, token in enumerate(tokens):
+            if token.text == "new" and at + 1 < len(tokens) and tokens[at + 1].text.startswith("Gui"):
+                self.function.leads.append((label, tokens[at + 1].text, tokens[at + 1].text))
+            elif token.kind == "name" and token.text in self.own and (at == 0 or tokens[at - 1].text not in ("->", ".") or tokens[at - 2].text == "this"):
+                if at + 1 < len(tokens) and tokens[at + 1].text in ("(", ","):
+                    self.function.leads.append((label, self.function.cls, token.text))
+
+    def _entry(self, index: int) -> None:
+        arguments = self.arguments(index + 1)
+        if arguments and (label := _text(arguments[0], self.file)) is not None:
+            self._leads([token for part in arguments[1:] for token in part], label)
+
+    def _element(self, index: int) -> None:
+        """A row's first text is its name."""
+        row, arguments = self._row_named(self._receiver(index)), self.arguments(index + 1)
+        if row is None or len(row) > 2 or not arguments:
+            return
+        first = arguments[0]
+        if len(first) == 1:
+            control = self.control(first[0].text)
+            row.append(control.title if control is not None else None)
+        elif (made := next((at for at, token in enumerate(first) if token.text == _TEXT), None)) is not None:
+            inner = _split(first[made + 3 : -1])
+            row.append(_text(inner[0], self.file) if inner else None)
+
+    def _opens(self, index: int) -> None:
+        """What a row does when it is opened: another menu, or a text typed and saved."""
+        row = self._receiver(index)
+        known = self._row_named(row)
+        label = known[2] if known is not None and len(known) > 2 else None
+        given = self.tokens[index + 2 : self.pairs[index + 1]]
+        if label is not None:
+            self._leads(given, label)
+        for name, (key, setter, line) in self.edits.items():
+            if any(token.text == name for token in given):
+                control = _Control(_TEXT, row, self.file, self.tokens[index].line, self.function.name, self.blocks[index], label)
+                added = [at for at, token in enumerate(self.tokens) if token.text == "addRow" and self.tokens[at + 2].text == row and at > index]
+                if added:
+                    control.rows.append((label, self._receiver(added[0]), self.function, line))
+                self.reader.ties.setdefault(key, []).append(_Tie(control, "", setter, line))
+
+
+def _stored(tokens: list[_Token]) -> str | None:
+    """The key whose stored value an expression is, and nothing more: `Settings::getInstance()->getBool("…")`."""
+    words = [token.text for token in tokens]
+    if len(words) == 10 and words[:6] == ["Settings", "::", "getInstance", "(", ")", "->"] and words[6] in ("getBool", "getInt", "getFloat", "getString") and tokens[8].kind == "text":
+        return words[8]
+    return None
+
+
+def _shape(tokens: list[_Token], name: str) -> str:
+    return " ".join("$" if token.text == name and token.kind == "name" else token.text for token in tokens)
diff --git a/tests/esde_tree.py b/tests/esde_tree.py
new file mode 100644
index 0000000..76f73f0
--- /dev/null
+++ b/tests/esde_tree.py
@@ -0,0 +1,331 @@
+"""ES-DE's menus, made up in the shape of its seven menu files: a few rows of each kind, for the menu reader and the whole scanner."""
+
+from reap.scan.apps import esdemenus
+
+GUI_MENU = """\
+#include "guis/GuiMenu.h"
+
+GuiMenu::GuiMenu()
+    : mRenderer {Renderer::getInstance()}
+    , mMenu {_("MAIN MENU")}
+{
+    const bool isFullUI {UIModeController::getInstance()->isUIModeFull()};
+
+    if (isFullUI)
+        addEntry(_("SCRAPER"), mMenuColorPrimary, true, [this] { openScraperOptions(); });
+
+    addEntry(_("UI SETTINGS"), mMenuColorPrimary, true, [this] { openUIOptions(); });
+    addEntry(_("SOUND SETTINGS"), mMenuColorPrimary, true, [this] { openSoundOptions(); });
+}
+
+void GuiMenu::openScraperOptions()
+{
+    // Open the scraper menu.
+    mWindow->pushGui(new GuiScraperMenu(_("SCRAPER")));
+}
+
+void GuiMenu::openUIOptions()
+{
+    auto s = new GuiSettings(_("UI SETTINGS"));
+
+    // Start at the selected system.
+    auto startupSystem =
+        std::make_shared<OptionListComponent<std::string>>(_("SYSTEM ON STARTUP"), false);
+    startupSystem->add(_("DEFAULT"), "", Settings::getInstance()->getString("StartupSystem") == "");
+    for (auto it = SystemData::sSystemVector.cbegin(); // Line break.
+         it != SystemData::sSystemVector.cend(); ++it) {
+        startupSystem->add(Utils::String::toUpper((*it)->getFullName()), (*it)->getName(), false);
+    }
+    s->addWithLabel(_("SYSTEM ON STARTUP"), startupSystem);
+    s->addSaveFunc([startupSystem, s] {
+        if (startupSystem->getSelected() != Settings::getInstance()->getString("StartupSystem")) {
+            Settings::getInstance()->setString("StartupSystem", startupSystem->getSelected());
+            s->setNeedsSaving();
+        }
+    });
+
+    // Default gamelist sort order.
+    std::string sortOrder;
+    auto defaultSortOrder = std::make_shared<OptionListComponent<const FileData::SortType*>>(
+        _p("short", "GAMES DEFAULT SORT ORDER"), false);
+    // Exclude the System sort options.
+    unsigned int numSortTypes {static_cast<unsigned int>(FileSorts::SortTypes.size() - 2)};
+    for (unsigned int i {0}; i < numSortTypes; ++i) {
+        if (FileSorts::SortTypes[i].description ==
+            Settings::getInstance()->getString("DefaultSortOrder")) {
+            sortOrder = FileSorts::SortTypes[i].description;
+            break;
+        }
+    }
+    if (sortOrder == "") {
+        sortOrder = Settings::getInstance()->getDefaultString("DefaultSortOrder");
+        Settings::getInstance()->setString("DefaultSortOrder", sortOrder);
+    }
+    for (unsigned int i {0}; i < numSortTypes; ++i) {
+        const FileData::SortType& sort {FileSorts::SortTypes[i]};
+        if (sort.description == sortOrder)
+            defaultSortOrder->add(Utils::String::toUpper(_(sort.description.c_str())), &sort, true);
+        else
+            defaultSortOrder->add(Utils::String::toUpper(_(sort.description.c_str())), &sort,
+                                  false);
+    }
+    s->addWithLabel(_("GAMES DEFAULT SORT ORDER"), defaultSortOrder);
+    s->addSaveFunc([defaultSortOrder, sortOrder, s] {
+        std::string selectedSortOrder {defaultSortOrder.get()->getSelected()->description};
+        if (selectedSortOrder != sortOrder) {
+            Settings::getInstance()->setString("DefaultSortOrder", selectedSortOrder);
+            s->setNeedsSaving();
+        }
+    });
+
+    // Screensaver.
+    ComponentListRow screensaverRow;
+    screensaverRow.elements.clear();
+    screensaverRow.addElement(std::make_shared<TextComponent>(_("SCREENSAVER SETTINGS"),
+                                                              Font::get(FONT_SIZE_MEDIUM),
+                                                              mMenuColorPrimary),
+                              true);
+    screensaverRow.addElement(mMenu.makeArrow(), false);
+    screensaverRow.makeAcceptInputHandler(std::bind(&GuiMenu::openScreensaverOptions, this));
+    s->addRow(screensaverRow);
+
+    // Screen contents rotation.
+    auto screenRotate =
+        std::make_shared<OptionListComponent<std::string>>(_("ROTATE SCREEN"), false);
+    const std::string& selectedScreenRotate {
+        std::to_string(Settings::getInstance()->getInt("ScreenRotate"))};
+    screenRotate->add(_("DISABLED"), "0", selectedScreenRotate == "0");
+    screenRotate->add(_("90 DEGREES"), "90", selectedScreenRotate == "90");
+    if (screenRotate->getSelectedObjects().size() == 0)
+        screenRotate->selectEntry(0);
+    s->addWithLabel(_("ROTATE SCREEN (REQUIRES RESTART)"), screenRotate);
+    s->addSaveFunc([screenRotate, s] {
+        if (screenRotate->getSelected() !=
+            std::to_string(Settings::getInstance()->getInt("ScreenRotate"))) {
+            Settings::getInstance()->setInt("ScreenRotate",
+                                            atoi(screenRotate->getSelected().c_str()));
+            s->setNeedsSaving();
+        }
+    });
+
+    // Game media directory.
+    ComponentListRow rowMediaDir;
+    auto mediaDirectory = std::make_shared<TextComponent>(
+        _("GAME MEDIA DIRECTORY"), Font::get(FONT_SIZE_MEDIUM), mMenuColorPrimary);
+    rowMediaDir.addElement(mediaDirectory, true);
+    auto updateValMediaDir = [this](const std::string& newVal) {
+        Settings::getInstance()->setString("MediaDirectory", newVal);
+        Settings::getInstance()->saveFile();
+    };
+    rowMediaDir.makeAcceptInputHandler([this, s, updateValMediaDir] {
+        mWindow->pushGui(new GuiTextEditPopup(
+            _("ENTER GAME MEDIA DIRECTORY"), Settings::getInstance()->getString("MediaDirectory"),
+            updateValMediaDir, false, _("SAVE")));
+    });
+    s->addRow(rowMediaDir);
+
+    if (Settings::getInstance()->getBool("DebugFlag")) {
+        // If the --debug command line option was passed then create a dummy entry.
+        auto debugMode = std::make_shared<SwitchComponent>();
+        debugMode->setState(true);
+        s->addWithLabel(_("DEBUG MODE"), debugMode);
+    }
+    else {
+        // Debug mode.
+        auto debugMode = std::make_shared<SwitchComponent>();
+        debugMode->setState(Settings::getInstance()->getBool("DebugMode"));
+        s->addWithLabel(_("DEBUG MODE"), debugMode);
+        s->addSaveFunc([debugMode, s] {
+            if (debugMode->getState() != Settings::getInstance()->getBool("DebugMode")) {
+                if (!Settings::getInstance()->getBool("DebugMode")) {
+                    Settings::getInstance()->setBool("DebugMode", true);
+                    Settings::getInstance()->setBool("Debug", true);
+                }
+                else {
+                    Settings::getInstance()->setBool("DebugMode", false);
+                    Settings::getInstance()->setBool("Debug", false);
+                }
+                s->setNeedsSaving();
+            }
+        });
+    }
+
+    mWindow->pushGui(s);
+}
+
+void GuiMenu::openSoundOptions()
+{
+    auto s = new GuiSettings(_("SOUND SETTINGS"));
+
+#if defined(__ANDROID__)
+    // Audio driver.
+    auto audioDriver = std::make_shared<OptionListComponent<std::string>>(_("AUDIO DRIVER"), false);
+    std::string selectedDriver {Settings::getInstance()->getString("AudioDriver")};
+    audioDriver->add("OPENSL ES", "openslES", selectedDriver == "openslES");
+    audioDriver->add("AAUDIO", "AAudio", selectedDriver == "AAudio");
+#if defined(__IOS__)
+    audioDriver->add("COREAUDIO", "coreaudio", selectedDriver == "coreaudio");
+#endif
+    // audioDriver->add("OBOE", "oboe", selectedDriver == "oboe");
+    s->addWithLabel(_("AUDIO DRIVER (REQUIRES RESTART)"), audioDriver);
+    s->addSaveFunc([audioDriver, s] {
+        if (audioDriver->getSelected() != Settings::getInstance()->getString("AudioDriver")) {
+            Settings::getInstance()->setString("AudioDriver", audioDriver->getSelected());
+            s->setNeedsSaving();
+        }
+    });
+#endif
+
+    mWindow->pushGui(s);
+}
+
+void GuiMenu::openScreensaverOptions()
+{
+    mWindow->pushGui(new GuiScreensaverOptions(_p("short", "SCREENSAVER SETTINGS")));
+}
+"""
+
+GUI_SCRAPER = """\
+#include "guis/GuiScraperMenu.h"
+
+GuiScraperMenu::GuiScraperMenu(std::string title)
+    : mRenderer {Renderer::getInstance()}
+    , mMenu {title}
+{
+    // Scraper service.
+    mScraper = std::make_shared<OptionListComponent<std::string>>(_("SCRAPE FROM"), false);
+    mScraper->add(("SCREENSCRAPER"), "screenscraper", selectedScraper == "screenscraper");
+    mScraper->add(("THEGAMESDB"), "thegamesdb", selectedScraper == "thegamesdb");
+    mMenu.addWithLabel(_("SCRAPE FROM"), mScraper);
+
+    mFilters =
+        std::make_shared<OptionListComponent<GameFilterFunc>>(_("SCRAPE THESE GAMES"), false);
+    mFilters->add(
+        _("ALL GAMES"),
+        [](SystemData*, FileData*) -> bool {
+            return true;
+        },
+        false);
+    mFilters->add(
+        _("FAVORITE GAMES"),
+        [](SystemData*, FileData* g) -> bool { return g->getFavorite(); },
+        false);
+    mFilters->selectEntry(Settings::getInstance()->getInt("ScraperFilter"));
+    mMenu.addWithLabel(_("SCRAPE THESE GAMES"), mFilters);
+
+    mMenu.addSaveFunc([this] {
+        if (mScraper->getSelected() != Settings::getInstance()->getString("Scraper")) {
+            Settings::getInstance()->setString("Scraper", mScraper->getSelected());
+            mMenu.setNeedsSaving();
+        }
+        if (mFilters->getSelectedId() !=
+            static_cast<unsigned int>(Settings::getInstance()->getInt("ScraperFilter")))
+            Settings::getInstance()->setInt("ScraperFilter", mFilters->getSelectedId());
+    });
+
+    addEntry(_("ACCOUNT SETTINGS"), mMenuColorPrimary, true, [this] {
+        // Open the account options menu.
+        openAccountOptions();
+    });
+}
+
+void GuiScraperMenu::openAccountOptions()
+{
+    auto s = new GuiSettings(_("ACCOUNT SETTINGS"));
+
+    // ScreenScraper username.
+    auto scraperUsernameScreenScraper = std::make_shared<TextComponent>(
+        "", Font::get(FONT_SIZE_MEDIUM), mMenuColorPrimary, ALIGN_RIGHT);
+    s->addEditableTextComponent(_("SCREENSCRAPER USERNAME"), scraperUsernameScreenScraper,
+                                Settings::getInstance()->getString("ScraperUsernameScreenScraper"));
+    s->addSaveFunc([scraperUsernameScreenScraper, s] {
+        Settings::getInstance()->setString("ScraperUsernameScreenScraper",
+                                           scraperUsernameScreenScraper->getValue());
+    });
+
+    // Automatic retries on error.
+    auto retries = std::make_shared<SliderComponent>(0.0f, 10.0f, 1.0f);
+    retries->setValue(
+        static_cast<float>(Settings::getInstance()->getInt("ScraperRetryOnErrorCount")));
+    s->addWithLabel(_("AUTOMATIC RETRIES ON ERROR"), retries);
+    s->addSaveFunc([retries, s] {
+        Settings::getInstance()->setInt("ScraperRetryOnErrorCount",
+                                        static_cast<int>(retries->getValue()));
+    });
+
+    mWindow->pushGui(s);
+}
+"""
+
+GUI_SCREENSAVER = """\
+#include "guis/GuiScreensaverOptions.h"
+
+GuiScreensaverOptions::GuiScreensaverOptions(const std::string& title)
+    : GuiSettings {title}
+{
+    // Screensaver timer.
+    auto screensaverTimer = std::make_shared<SliderComponent>(0.0f, 30.0f, 1.0f, "m");
+    addWithLabel(_("START SCREENSAVER AFTER (MINUTES)"), screensaverTimer);
+    addSaveFunc([screensaverTimer, this] {
+        Settings::getInstance()->setInt(
+            "ScreensaverTimer",
+            static_cast<int>(std::round(screensaverTimer->getValue()) * (1000 * 60)));
+    });
+
+    // Use the account.
+    auto useAccount = std::make_shared<SwitchComponent>();
+    useAccount->setState(Settings::getInstance()->getBool("ScraperUseAccountScreenScraper"));
+    addWithLabel(_("USE THIS \\"ACCOUNT\\""), useAccount);
+    addSaveFunc([useAccount, this] {
+        if (useAccount->getState() !=
+            Settings::getInstance()->getBool("ScraperUseAccountScreenScraper")) {
+            Settings::getInstance()->setBool("ScraperUseAccountScreenScraper",
+                                             useAccount->getState());
+            setNeedsSaving();
+        }
+    });
+}
+"""
+
+SORTS = """\
+namespace FileSorts
+{
+    const FileData::SortType typesArr[] {
+        FileData::SortType(&compareName, "name, ascending"),
+        FileData::SortType(&compareNameDescending, "name, descending"),
+
+        FileData::SortType(&compareSystem, "system, ascending"),
+        FileData::SortType(&compareSystemDescending, "system, descending")};
+
+    const std::vector<FileData::SortType> SortTypes {typesArr, typesArr + sizeof(typesArr) /
+                                                                              sizeof(typesArr[0])};
+}
+"""
+
+SETTINGS_H = """\
+class Settings
+{
+public:
+    bool getBool(const std::string& name);
+
+    bool setBool(const std::string& name, bool value);
+    bool setInt(const std::string& name, int value);
+    bool setFloat(const std::string& name, float value);
+    bool setString(const std::string& name, const std::string& value);
+
+private:
+    //	Clear everything and load default values.
+    void setDefaults();
+};
+"""
+
+GUI_MENU_CPP, SCRAPER_CPP, _COLLECTIONS, SCREENSAVER_CPP = esdemenus.MENUS[:4]
+MENU_FILES = {
+    **{path: "// Nothing here.\n" for path in esdemenus.MENUS},
+    **{path.replace(".cpp", ".h"): "class Gui; // a menu's header only declares -> no code\n" for path in esdemenus.MENUS},
+    GUI_MENU_CPP: GUI_MENU,
+    SCRAPER_CPP: GUI_SCRAPER,
+    SCREENSAVER_CPP: GUI_SCREENSAVER,
+    esdemenus.SORTS: SORTS,
+    esdemenus.SETTINGS_HEADER: SETTINGS_H,
+}
diff --git a/tests/test_scan_esde.py b/tests/test_scan_esde.py
index 352403b..2cb188a 100644
--- a/tests/test_scan_esde.py
+++ b/tests/test_scan_esde.py
@@ -8,6 +8,7 @@ from reap.appdata import (
 from reap.errors import ScanError
 from reap.scan.apps import SCANNERS, esde
 from reap.scan.tree import DictTree
+from tests.esde_tree import GUI_MENU_CPP, MENU_FILES
 
 CFG = esde.CFG
 GAMELIST = esde.GAMELIST
@@ -53,6 +54,11 @@ void Settings::setDefaults()
     mIntMap["ScraperRetryOnErrorCount"] = {3, 3};
     mStringMap["DefaultSortOrder"] = {"name, ascending", "name, ascending"};
     mIntMap["ScreensaverTimer"] = {5 * 60 * 1000, 5 * 60 * 1000}; // 5 minutes.
+    mStringMap["StartupSystem"] = {"", ""};
+    mIntMap["ScreenRotate"] = {0, 0};
+    mIntMap["ScraperFilter"] = {0, 0};
+    mBoolMap["DebugMode"] = {false, false};
+    mBoolMap["Debug"] = {false, false};
     mIntMap["ScreenWidth"] = {0, 0};
     mStringMap["MediaDirectory"] = {"", ""};
     mStringMap["UIMode_passkey"] = {"uuddlrlrba", "uuddlrlrba"};
@@ -109,6 +115,10 @@ VERSION_H = """\
 """
 
 CMAKE = """\
+option(APPLICATION_UPDATER "Set to OFF to build without the application updater" ON)
+if(AUR_BUILD OR IOS OR CMAKE_SYSTEM_NAME MATCHES FreeBSD)
+    set(APPLICATION_UPDATER OFF)
+endif()
 if(ANDROID)
     add_compile_definitions(ANDROID_VERSION_CODE=${ANDROID_VERSION_CODE})
     add_compile_definitions(ANDROID_APPLICATION_ID="org.es_de.frontend")
@@ -424,6 +434,7 @@ FILES = {
     esde.DOWNLOADER: DOWNLOADER_CPP,
     "themes/linear-es-de/capabilities.xml": LINEAR,
     "themes/linear-es-de/theme.xml": "<theme/>",
+    **MENU_FILES,
 }
 
 
@@ -466,11 +477,29 @@ def test_newest_is_the_highest_vnnn_tag():
 
 def test_keys_come_with_types_and_plain_defaults():
     keys = keys_of(esde.scan(tree()))
-    assert keys["Scraper"] == Key(CFG, ("Scraper",), "string", "screenscraper")
-    assert keys["ScraperUseAccountScreenScraper"] == Key(CFG, ("ScraperUseAccountScreenScraper",), "bool", "true")
-    assert keys["ScraperRetryOnErrorCount"] == Key(CFG, ("ScraperRetryOnErrorCount",), "int", "3")
-    assert keys["DefaultSortOrder"].default == "name, ascending"
-    assert keys["MediaDirectory"] == Key(CFG, ("MediaDirectory",), "string", "")
+    assert keys["KeyboardQuitShortcut"] == Key(CFG, ("KeyboardQuitShortcut",), "string", "AltF4")  # no menu of the made-up ones has it
+    said = {name: (key.type, key.default) for name, key in keys.items()}
+    assert (said["ScraperUseAccountScreenScraper"], said["ScraperRetryOnErrorCount"], said["MediaDirectory"]) == (("bool", "true"), ("int", "3"), ("string", ""))
+
+
+def test_a_key_a_menu_sets_has_its_name_its_menu_and_its_choices_held_as_the_type_it_has():
+    scan = esde.scan(tree())
+    keys = keys_of(scan)
+    assert keys["ScreenRotate"] == Key(
+        CFG, ("ScreenRotate",), "enum", "0", values=(("0", "DISABLED"), ("90", "90 DEGREES")), held_as="int",
+        label="ROTATE SCREEN (REQUIRES RESTART)", menu_path=("UI SETTINGS",))
+    assert (keys["AudioDriver"].type, keys["AudioDriver"].held_as) == ("enum", None)
+    assert (keys["StartupSystem"].type, keys["StartupSystem"].values, keys["StartupSystem"].label) == ("string", None, "SYSTEM ON STARTUP")
+    assert (keys["ScreensaverTimer"].type, keys["ScreensaverTimer"].scale, keys["ScraperRetryOnErrorCount"].scale) == ("int", 60000, None)
+    assert keys["ScraperUsernameScreenScraper"].secret and keys["ScraperFilter"].label == "SCRAPE THESE GAMES"
+    assert re.fullmatch(rf"{re.escape(esde.SETTINGS)}:\d+, {re.escape(GUI_MENU_CPP)}:\d+", scan.where[key_item(CFG, ("ScreenRotate",))])
+
+
+def test_an_updater_switched_off_in_a_build_reap_doesnt_know_is_a_scanner_problem():  # its menu row is read as an Android build has it
+    with pytest.raises(ScanError, match=r"CMakeLists\.txt:3: the updater is off in a build"):
+        esde.scan(edit(esde.CMAKE, "if(AUR_BUILD OR", "if(ANDROID OR AUR_BUILD OR"))
+    with pytest.raises(ScanError, match=r"CMakeLists\.txt:6: the updater is off in a build"):
+        esde.scan(edit(esde.CMAKE, "    set(APPLICATION_UPDATER OFF)\nendif()\n", "    set(APPLICATION_UPDATER OFF)\nendif()\nif(ANDROID)\n    set(APPLICATION_UPDATER OFF)\nendif()\n"))
 
 
 def test_an_arithmetic_default_is_the_number_the_app_writes():
@@ -492,6 +521,11 @@ def test_only_the_android_build_s_keys_are_read():
         "ScraperRetryOnErrorCount",
         "DefaultSortOrder",
         "ScreensaverTimer",
+        "StartupSystem",
+        "ScreenRotate",
+        "ScraperFilter",
+        "DebugMode",
+        "Debug",
         "ScreenWidth",
         "MediaDirectory",
         "UIMode_passkey",
@@ -505,8 +539,8 @@ def test_only_the_android_build_s_keys_are_read():
 
 
 def test_an_unknown_macro_is_a_scanner_problem():
-    read = edit(esde.SETTINGS, "#if defined(__APPLE__)", "#if defined(__HAIKU__)")
-    with pytest.raises(ScanError, match=r"Settings\.cpp:\d+: #if names __HAIKU__"):
+    read = edit(esde.SETTINGS, "#if defined(__APPLE__)", "#if defined(__NEWOS__)")
+    with pytest.raises(ScanError, match=r"Settings\.cpp:\d+: #if names __NEWOS__"):
         esde.scan(read)
 
 
@@ -690,7 +724,7 @@ def test_build_version_and_input():
     assert scan.facts.build == Build("org.es_de.frontend", None, None)
     assert scan.facts.version == "3.5.0"
     assert scan.facts.input == Input("by_guid", None)
-    assert scan.where["build"] == f"{esde.CMAKE}:3"
+    assert scan.where["build"] == f"{esde.CMAKE}:7"
     assert scan.where["version"] == f"{esde.VERSION}:4"
     assert scan.where["input"].startswith(f"{esde.INPUT_MANAGER}:")
 
diff --git a/tests/test_scan_esdemenus.py b/tests/test_scan_esdemenus.py
new file mode 100644
index 0000000..cca7574
--- /dev/null
+++ b/tests/test_scan_esdemenus.py
@@ -0,0 +1,184 @@
+"""The reader of ES-DE's menus (docs/topics/scanning.md#es-des-menus), on made-up menus in the shape of its own."""
+
+import re
+
+import pytest
+
+from reap.appdata import Key
+from reap.errors import ScanError
+from reap.scan.apps import esde, esdemenus
+from reap.scan.tree import DictTree
+from tests.esde_tree import GUI_MENU_CPP, MENU_FILES, SCRAPER_CPP, SCREENSAVER_CPP
+
+KEYS = {
+    name: Key(esde.CFG, (name,), type_, default)
+    for name, type_, default in (
+        ("StartupSystem", "string", ""), ("DefaultSortOrder", "string", "name, ascending"), ("ScreenRotate", "int", "0"), ("MediaDirectory", "string", ""),
+        ("DebugMode", "bool", "false"), ("Debug", "bool", "false"), ("AudioDriver", "string", "openslES"), ("Scraper", "string", "screenscraper"),
+        ("ScraperFilter", "int", "0"), ("ScraperUsernameScreenScraper", "string", ""), ("ScraperRetryOnErrorCount", "int", "3"),
+        ("ScraperUseAccountScreenScraper", "bool", "true"), ("ScreensaverTimer", "int", "300000"), ("NewThing", "bool", "true"),
+    )
+}
+
+
+def read(files=MENU_FILES, keys=KEYS):
+    return esdemenus.read(DictTree(files), esde._condition, keys)
+
+
+def edited(path, old, new):
+    assert old in MENU_FILES[path], old
+    return {**MENU_FILES, path: MENU_FILES[path].replace(old, new, 1)}
+
+
+def test_each_key_a_menu_sets_has_its_name_its_menu_and_its_choices():
+    shown = read()
+    said = {name: (" > ".join(key.menu_path), key.label) for name, key in shown.items()}
+    assert said == {
+        "StartupSystem": ("UI SETTINGS", "SYSTEM ON STARTUP"),
+        "DefaultSortOrder": ("UI SETTINGS", "GAMES DEFAULT SORT ORDER"),
+        "ScreenRotate": ("UI SETTINGS", "ROTATE SCREEN (REQUIRES RESTART)"),  # the row's name, not the list's own title
+        "MediaDirectory": ("UI SETTINGS", "GAME MEDIA DIRECTORY"),
+        "DebugMode": ("UI SETTINGS", "DEBUG MODE"),  # a switch saved by fixed values
+        "AudioDriver": ("SOUND SETTINGS", "AUDIO DRIVER (REQUIRES RESTART)"),
+        "Scraper": ("SCRAPER", "SCRAPE FROM"),
+        "ScraperFilter": ("SCRAPER", "SCRAPE THESE GAMES"),
+        "ScraperUsernameScreenScraper": ("SCRAPER > ACCOUNT SETTINGS", "SCREENSCRAPER USERNAME"),
+        "ScraperRetryOnErrorCount": ("SCRAPER > ACCOUNT SETTINGS", "AUTOMATIC RETRIES ON ERROR"),
+        "ScraperUseAccountScreenScraper": ("UI SETTINGS > SCREENSAVER SETTINGS", 'USE THIS "ACCOUNT"'),
+        "ScreensaverTimer": ("UI SETTINGS > SCREENSAVER SETTINGS", "START SCREENSAVER AFTER (MINUTES)"),
+    }
+    assert {name: key.values for name, key in shown.items() if key.values is not None} == {
+        "DefaultSortOrder": (("name, ascending", "NAME, ASCENDING"), ("name, descending", "NAME, DESCENDING")),
+        "ScreenRotate": (("0", "DISABLED"), ("90", "90 DEGREES")),
+        "AudioDriver": (("openslES", "OPENSL ES"), ("AAudio", "AAUDIO")),  # not the one iOS has, nor the one commented out
+        "Scraper": (("screenscraper", "SCREENSCRAPER"), ("thegamesdb", "THEGAMESDB")),
+        "ScraperFilter": (("0", "ALL GAMES"), ("1", "FAVORITE GAMES")),  # saved as its place in the list
+    }
+    assert {name: key.scale for name, key in shown.items() if key.scale is not None} == {"ScreensaverTimer": 60000}  # minutes shown, milliseconds kept
+    row = MENU_FILES[GUI_MENU_CPP].splitlines()[int(shown["AudioDriver"].where.removeprefix(f"{GUI_MENU_CPP}:")) - 1]
+    assert '_("AUDIO DRIVER (REQUIRES RESTART)")' in row
+
+
+AAUDIO = '    audioDriver->add("AAUDIO", "AAudio", selectedDriver == "AAudio");\n'
+SAVE = 'Settings::getInstance()->setString("AudioDriver", audioDriver->getSelected());'
+ROW = 's->addWithLabel(_("AUDIO DRIVER (REQUIRES RESTART)"), audioDriver);'
+MADE = 'std::make_shared<OptionListComponent<std::string>>(_("AUDIO DRIVER"), false)'
+SORTS_ROW = '    s->addWithLabel(_("GAMES DEFAULT SORT ORDER"), defaultSortOrder);\n'
+
+
+@pytest.mark.parametrize("old, new", [
+    (AAUDIO, '    audioDriver\n        ->add(\n"AAUDIO",\n "AAudio", false);\n'),
+    (SAVE, 'const std::string driver {audioDriver->getSelected()};\n            Settings::getInstance()->setString("AudioDriver", driver);'),
+    (SAVE, 'auto& settings = *Settings::getInstance(); settings.setString("AudioDriver", audioDriver->getSelected());'),
+    (SAVE, 'const std::string driver {audioDriver->getSelected()};\n if (driver != "") LOG(LogDebug) << driver;\n Settings::getInstance()->setString("AudioDriver", driver);\n restart(driver);'),
+    # a row of the same variable, in a block of its own or declared again
+    ("    // Screensaver.\n", '    {\n ComponentListRow screensaverRow;\n screensaverRow.addElement(std::make_shared<TextComponent>(_("FIRST THING"), font), true);\n s->addRow(screensaverRow);\n }\n'),
+    ("    rowMediaDir.addElement(mediaDirectory, true);\n", '    rowMediaDir.addElement(std::make_shared<TextComponent>(_("SOMETHING"), font), true);\n rowMediaDir = ComponentListRow();\n rowMediaDir.addElement(mediaDirectory, true);\n'),
+])
+def test_the_same_menu_written_another_way_reads_the_same(old, new):
+    assert {name: (key.label, key.values) for name, key in read(edited(GUI_MENU_CPP, old, new)).items()} == {
+        name: (key.label, key.values) for name, key in read().items()}
+
+
+def test_a_choice_added_in_another_method_may_not_be_there():
+    with pytest.raises(ScanError, match="a choice of mScraper that is there only sometimes"):
+        read(edited(SCRAPER_CPP, '    auto s = new GuiSettings(_("ACCOUNT SETTINGS"));\n', '    auto s = new GuiSettings(_("ACCOUNT SETTINGS"));\n    mScraper->add("ARCADEDB", "arcadedb", false);\n'))
+
+
+@pytest.mark.parametrize("old, new, problem", [
+    # a choice the reader can't see, or can't be sure of
+    (AAUDIO, AAUDIO + "    for (auto& each : more) audioDriver->add(each.first, each.second, false);\n", "a choice of audioDriver that is there only sometimes"),
+    (AAUDIO, '    if (canAAudio)\n    ' + AAUDIO, "a choice of audioDriver that is there only sometimes"),
+    (AAUDIO, '    if (canAAudio) {\n    ' + AAUDIO + "    }\n", "a choice of audioDriver that is there only sometimes"),
+    (AAUDIO, '    audioDriver->add("AAUDIO", AAUDIO_NAME, false);\n', "can't read this choice of audioDriver"),
+    (AAUDIO, '    audioDriver->add(driverName(1), "AAudio", false);\n', "can't read this choice of audioDriver"),
+    (AAUDIO, AAUDIO + "    audioDriver->addEntries(moreDrivers);\n", "`audioDriver` used in a way this reader doesn't follow"),
+    (AAUDIO, AAUDIO + "    addDrivers(audioDriver);\n", "`audioDriver` used in a way this reader doesn't follow"),
+    (AAUDIO, AAUDIO + '    auto list = drivers();\n    list->add("OBOE", "oboe", false);\n', "a choice added to `list`, which this reader knows as no list"),
+    (AAUDIO, AAUDIO + "    audioDriver->clearEntries();\n", "the choices of audioDriver are taken out and put together again"),
+    ("void GuiMenu::openScreensaverOptions()\n{\n", 'void GuiMenu::openScreensaverOptions()\n{\n    mTheme->add("X", "x", false);\n', "a choice added to `mTheme`"),
+    (AAUDIO, AAUDIO + AAUDIO, "a choice of AudioDriver is there twice"),
+    ("#if defined(__IOS__)\n    audioDriver", "#if defined(__NEWOS__)\n    audioDriver", "#if names __NEWOS__"),
+    ('    audioDriver->add("OPENSL ES", "openslES", selectedDriver == "openslES");\n', "", "AudioDriver starts as 'openslES', which isn't among its choices: AAudio"),
+    ("FileSorts::SortTypes.size() - 2", "FileSorts::SortTypes.size()", "no longer lists the sort orders as this reader knows"),
+    ("        if (sort.description == sortOrder)\n", '        if (sort.description == "name, ascending")\n continue;\n if (sort.description == sortOrder)\n', "no longer lists the sort orders as this reader knows"),
+    (SORTS_ROW, '    defaultSortOrder->add(_("RANDOM"), &randomSort, false);\n' + SORTS_ROW, "does more with the sort orders than this reader knows"),
+    ("    if (sortOrder == \"\") {\n", "    if (!showAll)\n numSortTypes -= 2;\n    if (sortOrder == \"\") {\n", "does more with the sort orders than this reader knows"),
+    (SORTS_ROW, "    addExtraSorts(defaultSortOrder);\n" + SORTS_ROW, "`defaultSortOrder` used in a way this reader doesn't follow"),
+    (MADE, MADE.replace("false)", "false, moreDrivers())"), "audioDriver is made as more than a list to choose one from"),
+    (AAUDIO, AAUDIO + '#include "Drivers.inl"\n', "a file included in the middle of GuiMenu::openSoundOptions"),
+    (AAUDIO, '    audioDriver->add("aaudio.svg", "AAUDIO", selectedDriver == "AAudio");\n', "a choice of audioDriver whose value isn't the one it is chosen by"),
+    # a list that ES-DE no longer makes as it runs
+    ("startupSystem->add(Utils::String::toUpper((*it)->getFullName()), (*it)->getName(), false);", "", "every choice of StartupSystem can be read now"),
+    # what is saved isn't the choice
+    (SAVE, SAVE.replace("audioDriver->getSelected()", "Utils::String::toLower(audioDriver->getSelected())"), "reaches the file as `Utils :: String :: toLower ( $ -> getSelected ( ) )`"),
+    (SAVE, 'std::string driver {audioDriver->getSelected()};\n if (driver == "x") driver = "y";\n Settings::getInstance()->setString("AudioDriver", driver);', "changed after"),
+    (SAVE, 'std::string driver {audioDriver->getSelected()};\n normalize(driver);\n Settings::getInstance()->setString("AudioDriver", driver);', "changed after"),
+    (SAVE, SAVE + '\n if (audioDriver->getSelected() == "AAudio") Settings::getInstance()->setString("AudioDriver", "aa");', "AudioDriver is set to something else than the choice here too"),
+    # a key and its row that don't tie
+    (SAVE, 'save("AudioDriver", audioDriver->getSelected());', "the row 'AUDIO DRIVER (REQUIRES RESTART)' sets no key this reader sees"),
+    (SAVE, SAVE.replace('"AudioDriver"', "KEY_DRIVER"), "can't read which key this sets"),
+    (SAVE, SAVE.replace('"AudioDriver"', '"AudioOutput"'), "a menu sets AudioOutput, which Settings.cpp doesn't have in an Android build"),
+    (SAVE, SAVE.replace("setString", "setInt"), "setInt sets AudioDriver, which is a string"),
+    (SAVE, SAVE + ' Settings::getInstance()->setString("Scraper", audioDriver->getSelected());', "Scraper is set from two controls"),
+    (ROW, "", "audioDriver, which AudioDriver is set from, has no row in a menu"),
+    (ROW, "s->addWithLabel(driverLabel, audioDriver);", "can't read the one name AudioDriver has on screen"),
+    (ROW, "s->addWithLabel(_(\"AUDIO DRIVER\"), audioDriver); " + ROW, "can't read the one name AudioDriver has on screen"),
+    ('"MediaDirectory", newVal', '"MediaDirectory", Utils::String::trim(newVal)', "MediaDirectory is set here, and this reader can't tie it to a control"),
+    # a switch that isn't its key, as it is
+    ('debugMode->setState(Settings::getInstance()->getBool("DebugMode"));', 'debugMode->setState(!Settings::getInstance()->getBool("DebugMode"));', "the switch debugMode doesn't start from DebugMode"),
+    (ROW, 'auto more = new GuiSettings(_("MORE")); more->addWithLabel(_("AUDIO DRIVER (REQUIRES RESTART)"), audioDriver);', "AudioDriver's row may be in another menu than GuiMenu::openSoundOptions's one"),
+    # a menu nothing opens, or two entries do
+    ("[this] { openSoundOptions(); }", "nullptr", "no entry of a menu leads to GuiMenu::openSoundOptions"),
+    ('    addEntry(_("SOUND SETTINGS")', '    addEntry(_("AUDIO"), mMenuColorPrimary, true, [this] { openSoundOptions(); });\n    addEntry(_("SOUND SETTINGS")', "2 entries of a menu lead to GuiMenu::openSoundOptions"),
+    # code the reader doesn't look in
+    ("GuiMenu::GuiMenu()\n", 'namespace { void reset() { Settings::getInstance()->setBool("Debug", false); } }\nGuiMenu::GuiMenu()\n', "setBool outside the methods of its class"),
+    ("GuiMenu::GuiMenu()\n", "#define MUTE setBool(\"Debug\", true)\nGuiMenu::GuiMenu()\n", "a macro that may hold a menu's code"),
+    ("GuiMenu::GuiMenu()\n", "#define SWITCH(KEY, LABEL) addSwitch(KEY, LABEL)\nGuiMenu::GuiMenu()\n", "a macro that may hold a menu's code"),
+])
+def test_what_the_reader_cant_be_sure_of_is_a_scanner_problem(old, new, problem):
+    with pytest.raises(ScanError, match=re.escape(problem)):
+        read(edited(GUI_MENU_CPP, old, new))
+
+
+NEW_MENU = MENU_FILES[SCREENSAVER_CPP].replace("GuiScreensaverOptions", "GuiNewOptions").replace("ScraperUseAccountScreenScraper", "NewThing")
+
+
+@pytest.mark.parametrize("path", ["es-app/src/guis/GuiNewOptions.cpp", "es-core/src/guis/GuiNewOptions.cpp", "es-app/src/guis/GuiNewOptions.h"])
+def test_a_menu_in_a_file_the_scanner_doesnt_parse_stops_the_scan(path):
+    with pytest.raises(ScanError, match=re.escape(f"is neither a menu this scanner parses nor listed as none: {path} (`Settings::getInstance()->set")):
+        read({**MENU_FILES, path: NEW_MENU})
+
+
+def test_a_file_listed_as_no_menu_is_let_by_until_it_has_a_menus_parts():
+    path = "es-core/src/AudioManager.cpp"
+    sets = 'void AudioManager::init()\n{\n    Settings::getInstance()->setInt("SoundVolumeVideos", 100);\n}\n'
+    assert read({**MENU_FILES, path: sets}) == read()
+    with pytest.raises(ScanError, match=re.escape(f"{path}:5: has SwitchComponent, and is listed as no menu")):
+        read({**MENU_FILES, path: sets + "auto mute = std::make_shared<SwitchComponent>();\n"})
+
+
+@pytest.mark.parametrize("declared, name", [("template <typename T> bool set(const std::string& name, T value);", "set"), ("void toggle(const std::string& name);", "toggle")])
+def test_a_new_way_to_set_a_key_stops_the_scan(declared, name):
+    with pytest.raises(ScanError, match=f"has {name} to set or ask for a key with"):
+        read(edited(esdemenus.SETTINGS_HEADER, "    bool setBool(", f"    {declared}\n    bool setBool("))
+
+
+def test_a_sort_order_list_made_of_part_of_them_is_a_scanner_problem():
+    with pytest.raises(ScanError, match="SortTypes isn't all of it"):
+        read(edited(esdemenus.SORTS, "SortTypes {typesArr,", "SortTypes {typesArr + 2,"))
+
+
+def test_code_in_a_menus_header_is_a_scanner_problem():
+    with pytest.raises(ScanError, match=re.escape("GuiScraperMenu.h:1: has code")):
+        read({**MENU_FILES, SCRAPER_CPP.replace(".cpp", ".h"): '    void more() { mScraper->add("ARCADEDB", "arcadedb", false); }\n'})
+
+
+def test_a_sliders_number_kept_another_way_is_a_scanner_problem():
+    with pytest.raises(ScanError, match="ScreensaverTimer's number reaches the file as"):
+        read(edited(SCREENSAVER_CPP, "* (1000 * 60)", "* mFactor"))
+
+
+def test_a_menu_file_that_is_gone_is_a_scanner_problem():
+    with pytest.raises(ScanError, match=re.escape(f"{SCRAPER_CPP} isn't in the source")):
+        read({path: text for path, text in MENU_FILES.items() if path != SCRAPER_CPP})
`````

### Task 3: the stored scan

**Files:** regenerate `src/reap/data/apps/esde.scan.json`; modify `tests/test_settings_raw.py`

- [x] **Step 1:** apply the block. `uv run --isolated --python 3.13 pytest -q tests/test_settings_raw.py` passes: `ScreenRotate` is an `int` until step 2, and the test holds its element
  in place when it becomes an enum. With task 1's line in `settings/files.py` taken out, it fails after step 2.
- [x] **Step 2:** `uv run python -m reap.scan --workspace <a folder outside the repo, with the git cache> apps accept esde` says
  `accepted v3.5.0 (50e4b60): 204 keys in 8 places`. 161 keys have a `label` and a `menu_path`, 36 have `values`, two of them `held_as: int`, and three have a `scale`.
- [x] **Step 3:** `apps scan esde` says `No change.`, and `apps scan esde --reviewed` says it reproduces the stored scan.
- [x] **Step 4:** both suites pass, then commit: `ES-DE's keys have their names, menus and choices in its stored scan, so a wrong choice is refused`

`````diff
diff --git a/tests/test_settings_raw.py b/tests/test_settings_raw.py
index e6c7c11..6c27ab9 100644
--- a/tests/test_settings_raw.py
+++ b/tests/test_settings_raw.py
@@ -11,7 +11,7 @@ from reap.run import Outcome
 from reap.settings.formats import parse
 from tests.test_settings_flycast import on, pad_file
 from tests.test_settings_step import (
-    CFG, CFG_PATH, CORE_CFG, OVERRIDES_ON, PS2, PSP, RA_CONFIG, READ, RETROARCH, SNES, STORAGE, TREE, WRITE, bench, copied, install,
+    CFG, CFG_PATH, CORE_CFG, ES_SETTINGS, OVERRIDES_ON, PS2, PSP, RA_CONFIG, READ, RETROARCH, SNES, STORAGE, TREE, WRITE, bench, copied, esde_bench, install,
     key_of, melonds_bench, nova_bench, nova_device, planned, ppsspp_bench, rom_bench, set_lines,
 )
 
@@ -49,6 +49,13 @@ def test_a_raw_key_is_listed_written_read_back_and_quiet_once_the_app_saves_it_i
     assert set_lines(again) == [] and not again.changes
 
 
+def test_a_choice_the_app_holds_as_a_number_is_added_in_a_numbers_element(tmp_path):  # ES-DE takes no number from <string>
+    b = esde_bench(tmp_path, raw("esde", "es_settings.xml", {"ScreenRotate": 90, "StartupView": "gamelist"}))
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    written = b.dev.remote_files[ES_SETTINGS]
+    assert b'<int name="ScreenRotate" value="90" />' in written and b'<string name="StartupView" value="gamelist" />' in written
+
+
 def test_a_raw_key_beats_a_setting_and_plan_names_both(tmp_path):
     config = SNES + "settings: {display: {filter: nearest}}\n" + raw("retroarch", "retroarch.cfg", {"video_smooth": True})
     b = nova_bench(tmp_path, config=config)
`````

### Task 4: `reap config keys`

**Files:** create `src/reap/config/keys.py`, `tests/test_config_keys.py`; modify `src/reap/appdata/apps.py`, `src/reap/commands/config.py`, `docs/architecture.md`,
`docs/topics/settings.md`

**Consumes:** the stored scan of task 3, which two of the tests go by

**Produces:** `Apps.scanned() -> list[str]`; `no_keys(app, apps) -> str | None`; `listing(app, facts, mapping, word=None) -> str`

- [x] **Step 1:** apply the block's `tests/` file. `uv run --isolated --python 3.13 pytest -q tests/test_config_keys.py` fails to import `reap.config.keys`.
- [x] **Step 2:** apply the rest. The same command passes.
- [x] **Step 3:** run `uv run reap config keys esde region`, `uv run reap config keys retroarch rewind` and `uv run reap config keys armsx2 blend`: the first is as `settings.md` shows it, the
  second ends by saying the scan has no names, menus or choices, the third has the choices' names beside their numbers.
- [x] **Step 4:** both suites pass, then commit: `reap config keys lists an app's own keys, with their menus, choices and defaults`

`````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 5d9f981..b02eb39 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -80,7 +80,7 @@ pack release ──────fetch──────────────
 | `appdata/coremap.py` | the cores' mappings, `data/cores/<core>.yaml`: which of a core's options a setting sets (`CoreMapping`, a `MappedOption` for each setting), reading one (`load_core_mapping`), and what is wrong with one against the core's options and the settings list (`core_mapping_problems`); `scales`, the scale each choice of an option is, for the setting that multiplies a frame | [scanning.md](topics/scanning.md#a-cores-mapping) |
 | `appdata/shaders.py` | an app's shader facts, `data/shaders/<app>.json`: their closed schema (`ShaderFacts`, with `ShaderBuild`, `ShaderPreset`, `ShaderPass`, `ShaderTexture`, `ShaderValues`, `ShaderFile`, `ShaderParameter`; `declared`, a pass file's parameters through the files it reads), writing them deterministically (`dump_shaders`, `save_shaders`) and `load_shaders`, refusing a file edited by hand; `resolve_preset`, a preset as RetroArch loads it by itself (a `ResolvedPreset`: the root's passes and textures, each declared parameter and its value), or why reap can't use it (`UnusablePreset`; `OddPreset` for a chain RetroArch refuses in a way no preset of the pack shows); `shader_path`, a path written in one of the pack's files; `float32`, a number as RetroArch holds it, and `number`, a value's text as RetroArch reads one | [scanning.md](topics/scanning.md#the-shader-pack) |
 | `appdata/presets.py` | a shader preset file by what RetroArch would load from it: `parse_lines`, a preset's lines by the rules of RetroArch's parser, which `reap-scan shaders` reads the pack with too; `Loaded` (its passes, each line read, a missing one as RetroArch's default, its textures, and every declared parameter's value), from a look's presets with its numbers laid over (`loaded_look`; `loaded_pack` for one preset) or from a file's text on a device (`loaded_text`; `Unfollowed`, with why, for one reap can't follow); `look_text`, the file reap writes for a look: a `#reference` for one preset (`preset_text`), every pass listed for several; `chain_problems`, what RetroArch would refuse or drop of a look's presets loaded as one chain; `differences`, the numbers two differ in; `number_line` and `number_text`, a number as RetroArch writes it and as a message shows it | [writing.md](topics/writing.md#retroarchs-shader-presets) |
-| `appdata/apps.py` | `Apps`, the memoised lookup of the stored scans, the mappings, the settings list, the folder table, the cores' facts and mappings, and the shader facts (`stored`, `mapping`, `settings`, `core`, `core_mapping`, `cores`, `folders`, `shader_pack`) | |
+| `appdata/apps.py` | `Apps`, the memoised lookup of the stored scans, the mappings, the settings list, the folder table, the cores' facts and mappings, and the shader facts (`stored`, `scanned`, `mapping`, `settings`, `core`, `core_mapping`, `cores`, `folders`, `shader_pack`) | |
 | `appdata/common.py` | what they share: `BUTTONS` and `SLOTS`, the checks of one value, what a model's facts were read from (`Probed`), `text`, `no_folder` (whether a folder's value is `none`), `on_the_card` (the folder a value written with `card:` names), the JSON forms, the atomic write, `data_dir` | |
 | `device/adb.py` | `Adb`, `AdbDevice`, `DeviceLike`, `InstallResult`; a device file's bytes (`read`, through `exec-out cat` after a `[ -f ] && [ -r ]` check, `MissingFile` when it isn't there or can't be read) and whether a path exists (`exists`) | [writing.md](topics/writing.md#the-file-route) |
 | `device/staged.py` | `staged`, a file's new bytes on the device beside it as `<file>.reap-tmp` while a block runs, and on the computer only while they are pushed; both gone however it ends | [writing.md](topics/writing.md#secrets) |
@@ -95,6 +95,7 @@ pack release ──────fetch──────────────
 | `config/library.py` | the `library` block of a merged config, `library_of` (a `Library`: the command's words, the kinds, the GB kept free, with their defaults, the storage the artwork is to be on, and each system's set, `without_games` for `none`), and the words a config may use, `KINDS` and `STORAGES`; `ARTWORK_FOLDER`, a copy tool's folder for artwork on a storage; `command_words`, a command line split | [library.md](topics/library.md#what-you-write) |
 | `config/paths.py` | a path on a device: `absolute`, one of yours under `device.storage`; `your_folder`, a `folders.*` value there, or None for `none`; `plain`, a folder as reap writes it; `alike`, as reap compares it, equal for any of its names; `volume_of`; `PRIMARY` | [settings.md](topics/settings.md#folders) |
 | `config/card.py` | `put_on_card`, each folder of a merged config written with `card:` as its path on the device's one card, asked for only when there is such a folder; `card_root`, the device's one card, or a problem that names who asked; `card_notes`, what `plan` and `by-hand` say of them | [settings.md](topics/settings.md#a-folder-on-the-sd-card) |
+| `config/keys.py` | the text of `reap config keys`: `listing`, an app's own keys with their menus, choices and defaults, and what its scan hasn't got; `no_keys`, why reap can't list an app's | [settings.md](topics/settings.md#finding-a-key) |
 | `config/show.py` | the text of `reap config show`, given what the rules come to and the unused options | [configuration.md](topics/configuration.md#reap-config-show) |
 | `data/defaults.yaml`, `data/system_sets.yaml`, `data/profiles.yaml` | the built-in data | [defaults.md](topics/defaults.md) |
 | `data/settings.json` | the settings list: each setting's value type and allowed values | [settings.md](topics/settings.md#how-a-setting-is-defined) |
@@ -114,7 +115,7 @@ pack release ──────fetch──────────────
 | `access.py` | `Access` (an app's storage model, whether it's granted, and what it can read and write by path on each volume); `storage_model`, Android's rules; `predict`, from an APK and the planned grants; `read`, from the device (`dumpsys package`, `appops get`); `op_allowed`, an app op's state, which the grants step also reads | [install.md](topics/install.md#storage-access), [install.md](topics/install.md#by-volume) |
 | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, a branch's head (`branch`) and when a commit was made (`committed`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin`, `flycastoptions` and `retroarch` use, `compiled`, the same walk a line at a time, and `code_only`, a text without its comments and quoted texts, which the core options reader uses, `if_holds`, whether a `#if` holds by C's rules, which `retroarch` and that reader use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, `armsx2`, `dolphin` and `flycast` the sweep alone, and `armsx2settings` its constants; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
+| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `esdemenus` reads ES-DE's menus for `esde` (each key's name on screen, menu and choices) and sweeps its source for a file that sets a key, `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin`, `flycastoptions` and `retroarch` use, `compiled`, the same walk a line at a time, and `code_only`, a text without its comments and quoted texts, which the core options reader uses, `if_holds`, whether a `#if` holds by C's rules, which `retroarch` and that reader use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, `armsx2`, `dolphin` and `flycast` the sweep alone, and `armsx2settings` its constants; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
 | `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report (`Report`, which the cores' and the shader facts' reports extend) | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/coreoptions.py` | the reader of a core's own options: `read_options`, from the list RetroArch takes, as the core's Android arm64 build compiles it; the options its list has and the build leaves out; `Found`, which settles each option's choices and default for every reader; and what a `Spec` says for it (`Options`, `Set`, `Unset`, `Table`, `Open`, `Family`, and `Structs`, `Texts` and `Calls` for the next module's) | [scanning.md](topics/scanning.md#a-cores-options) |
 | `scan/assembled.py` | `read_assembled`, the options of a core that puts its list together as it runs, from the statements of the function that does: a struct for each option (FinalBurn Neo, MAME 2003-Plus) or one filled again for each (NeoCD) | [scanning.md](topics/scanning.md#a-core-that-puts-its-list-together) |
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 6c86a09..6a56118 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -478,22 +478,24 @@ Rules:
 
 ### Finding a key
 
-`reap config keys <app>` lists the keys of an app reap has a stored scan of, a line for each: its file, its key path with `/` between the parts, its menu and
+`reap config keys <app>` lists the keys of an app reap has a stored scan of, a line for each: its file, its key path with `/` between the parts (a part that holds one itself is in quotes: `GCPad1/'Buttons/A'`), its menu and
 name on screen, and what it takes. A word after the app keeps the keys whose file, path, menu or name holds it, in any case:
 
 ```
 $ reap config keys esde region
-esde: 2 of 204 keys have "region"; a key goes under apps.esde.raw.<file>
+esde: 2 of its 204 keys have 'region'; a key goes under apps.esde.raw.<file>
 
-es_settings.xml  ScraperRegion          SCRAPER > OTHER SETTINGS: REGION                                eu (EUROPE, default), jp (JAPAN), us (USA), …
+es_settings.xml  ScraperRegion          SCRAPER > OTHER SETTINGS: REGION                                 eu (EUROPE, default), jp (JAPAN), us (USA), …
 es_settings.xml  ScraperRegionFallback  SCRAPER > OTHER SETTINGS: ENABLE FALLBACK TO ADDITIONAL REGIONS  true (default), false
 ```
 
 - **A choice is shown as you'd type it,** with the app's name for it where that is another. `'no'` keeps its quotes, since YAML reads a bare `no` as false.
 - **A key with no choices shows the kind of value it takes:** text, a whole number, a path on the device. So does a list the app makes as it runs, such as ES-DE's start-up
-  system, and a slider, whose range isn't in the scan.
+  system, and a slider, whose range isn't in the scan. Where the app's screen shows another unit than its file holds, the line says so: ES-DE's `ScreensaverTimer` takes
+  60000 for each minute.
+- **A key the app reads and never saves says so:** what you write there may last only until the app next saves ([writing.md](writing.md#the-file-route)).
 - **A key `raw` refuses says so,** with what to set instead, and a secret says the forms it takes. A secret's default isn't shown.
-- **What the scan hasn't got is said in the last lines:** of how many keys reap knows the name on screen, the menu and the choices. Only ES-DE's, ARMSX2's and
+- **What the scan hasn't got is said in the last lines:** how many of the app's keys have a name on screen, a menu and choices there. Only ES-DE's, ARMSX2's and
   hakuX's scans have menus, and RetroArch's has neither names nor choices.
 
 ## A core's options
diff --git a/src/reap/appdata/apps.py b/src/reap/appdata/apps.py
index 1db422d..028e35a 100644
--- a/src/reap/appdata/apps.py
+++ b/src/reap/appdata/apps.py
@@ -45,6 +45,10 @@ class Apps:
             self._stored[app] = load_stored(self.apps_dir, app)
         return self._stored[app]
 
+    def scanned(self) -> list[str]:
+        """Every app reap has a stored scan of, by its key."""
+        return sorted(path.name.removesuffix(".scan.json") for path in self.apps_dir.glob("*.scan.json"))
+
     def mapping(self, app: str) -> Mapping | None:
         if app not in self._mappings:
             stored = self.stored(app)
diff --git a/src/reap/commands/config.py b/src/reap/commands/config.py
index 5fd5658..b452caa 100644
--- a/src/reap/commands/config.py
+++ b/src/reap/commands/config.py
@@ -1,10 +1,11 @@
-"""`reap config show` and `reap config options` (docs/topics/cli.md#commands)."""
+"""`reap config show`, `reap config options` and `reap config keys` (docs/topics/cli.md#commands)."""
 
 from __future__ import annotations
 
 from reap.appdata import Apps
 from reap.commands.common import add_device_options, load_configs, select
 from reap.config.card import put_on_card
+from reap.config.keys import listing as key_listing, no_keys
 from reap.config.options import listing, options_of, unused_options
 from reap.config.resolve import resolve
 from reap.config.show import render
@@ -14,16 +15,23 @@ from reap.settings.rules import answers
 
 
 def add_parser(sub) -> None:
-    config = sub.add_parser("config", help="inspect the merged config, or list a core's options")
+    config = sub.add_parser("config", help="inspect the merged config, or list a core's options or an app's keys")
     actions = config.add_subparsers(dest="config_command", required=True, metavar="ACTION")
     show = actions.add_parser("show", help="print a device's merged config and where each value came from")
     add_device_options(show, allow_all=False)
     options = actions.add_parser("options", help="list a RetroArch core's own options, their choices and their defaults")
     options.add_argument("core", metavar="CORE", help="a core's name, as under `cores`")
+    keys = actions.add_parser("keys", help="list an app's own keys, as `apps.<app>.raw` takes them, with their menus, choices and defaults")
+    keys.add_argument("app", metavar="APP", help="an app's key, as under `apps`")
+    keys.add_argument("word", metavar="WORD", nargs="?", help="only the keys whose file, name, menu or name on screen holds this, in any case")
 
 
 def run(ctx, args) -> int:
-    return _options(ctx, args.core) if args.config_command == "options" else _show(ctx, args)
+    if args.config_command == "options":
+        return _options(ctx, args.core)
+    if args.config_command == "keys":
+        return _keys(ctx, args.app, args.word)
+    return _show(ctx, args)
 
 
 def _options(ctx, core: str) -> int:
@@ -35,6 +43,15 @@ def _options(ctx, core: str) -> int:
     return 0
 
 
+def _keys(ctx, app: str, word: str | None) -> int:
+    """As _options: no device and no config.yaml is read."""
+    apps = Apps()
+    if (why := no_keys(app, apps)) is not None:
+        raise ConfigError(why)
+    print(key_listing(app, apps.stored(app).facts, apps.mapping(app), word), file=ctx.out)
+    return 0
+
+
 def _show(ctx, args) -> int:
     builtin, user = load_configs(ctx)
     (chosen,) = select(ctx, builtin, user, args.device, False)
diff --git a/src/reap/config/keys.py b/src/reap/config/keys.py
new file mode 100644
index 0000000..a794593
--- /dev/null
+++ b/src/reap/config/keys.py
@@ -0,0 +1,130 @@
+"""The text of `reap config keys` (docs/topics/settings.md#finding-a-key): an app's own keys, as `apps.<app>.raw` takes them, each with
+where the app shows it and what it takes, as far as the app's stored scan has them."""
+
+from __future__ import annotations
+
+import difflib
+
+import yaml
+
+from reap.appdata import Apps, Facts, Key, Mapping, bool_words, check_raw_value, raw_files, raw_refusal, spelled
+
+_SECRET = "a secret, by name: secret:<name>, env:<NAME>, command:<command line> or none"
+_TAKES = {  # what a key with no choices takes, by its type
+    "int": "a whole number",
+    "float": "a number",
+    "hex": "hexadecimal digits",
+    "string": "text",
+    "path": "a path on the device",
+    "string_set": "a list of text",
+    "keyboard_key": "a keyboard key, in the app's own form",
+    "button": "a button, in the app's own form",
+    "axis": "an axis and its way, in the app's own form",
+    "mouse_button": "a mouse button, in the app's own form",
+    "binding": "the app's own list of inputs",
+    "enum": "one of a list kept elsewhere",  # values_from: no file a raw key can name has one
+}
+
+
+def no_keys(app: str, apps: Apps) -> str | None:
+    """Why reap can't list an app's keys, or None when it can."""
+    scanned = apps.scanned()
+    if app in scanned:  # by the list, not by whether the file opens: where the file system ignores case, ESDE's would
+        return None
+    close = difflib.get_close_matches(app.lower(), scanned, n=1, cutoff=0.6)
+    hint = f"; did you mean `{close[0]}`?" if close else f" (the apps it has one of: {', '.join(scanned)})"
+    return f"reap has no stored scan of an app `{app}`, so it knows none of its keys{hint}"
+
+
+def _typed(key: Key, choice: str) -> str:
+    """A choice as you'd type it in config.yaml: quoted where YAML would read the bare word as something reap refuses for the key,
+    such as 'no', and where it holds a comma or a bracket, so that the list stays clear."""
+    quoted = yaml.safe_dump([choice], default_flow_style=True, allow_unicode=True, width=float("inf"), default_style="'" if "(" in choice else None).strip()[1:-1]
+    if quoted == choice or not choice.isdecimal():
+        return quoted
+    return choice if check_raw_value(key, yaml.safe_load(choice)) is None else quoted
+
+
+def _choices(key: Key) -> str:
+    listed, marked = [], False
+    for value, label in key.values:
+        typed = _typed(key, value)
+        said = [label] if label and label.casefold() not in (value.casefold(), typed.casefold()) else []
+        if key.default is not None and not marked and key.default in (value, spelled(key, value)):
+            said, marked = [*said, "default"], True
+        listed.append(f"{typed} ({', '.join(said)})" if said else typed)
+    return ", ".join(listed) + (f"; starts as {key.default!r}" if key.default is not None and not marked else "")
+
+
+def _takes(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str:
+    """What you'd write for a key, or why reap takes none, and that the app never saves one it only reads."""
+    return _written(app, mapping, facts, key) + ("" if key.saved else "; the app reads it and never saves it")
+
+
+def _written(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str:
+    if key.file not in raw_files(facts):
+        return f"not under raw: the app has a file of these for each {facts.places[key.file].scope.replace('_', ' ')}"
+    if (why := raw_refusal(app, mapping, facts, key)) is not None:
+        return f"not under raw: {why}"
+    if key.secret:
+        return _SECRET
+    if key.values is not None:
+        return _choices(key)
+    if key.type == "bool":
+        words = bool_words(key)
+        return ", ".join(word + (" (default)" if words and key.default == words[at] else "") for at, word in enumerate(("true", "false")))
+    unit = f", {key.scale} for each 1 on the screen" if key.scale is not None else ""
+    return _TAKES[key.type] + unit + (f" (default {key.default if key.type in ('int', 'float') else repr(key.default)})" if key.default is not None else "")
+
+
+def _path(key: Key) -> str:
+    """A key's path as `plan` prints it, but with a part that holds a `/` itself in quotes: you write it as one name."""
+    return "/".join(f"'{part}'" if "/" in part else part for part in key.key)
+
+
+def _place(key: Key) -> str:
+    return " > ".join(key.menu_path or ()) + (": " if key.menu_path else "") + (key.label or "")
+
+
+def _known(app: str, keys: tuple[Key, ...]) -> list[str]:
+    """What the app's scan has of its keys and what it hasn't, over all of them and not only those listed."""
+    counts = (
+        ("the name on screen", "name on screen", sum(key.label is not None for key in keys)),
+        ("the menu", "menu", sum(key.menu_path is not None for key in keys)),
+        ("the choices", "choices", sum(key.values is not None for key in keys)),
+    )
+    some = [f"{what} of {'all' if count == len(keys) else count}" for what, _short, count in counts if count]
+    none = [short for _what, short, count in counts if not count]
+    lines = []
+    if some:
+        lines.append(f"Of {app}'s {len(keys)} keys, reap's scan has {_and(some, 'and')}.")
+    if none:
+        lines.append(f"reap's scan of {app} has no key's {_and(none, 'or')}.")
+    return [*lines, "A key without choices shows the kind of value it takes."]
+
+
+def _and(words: list[str], last: str) -> str:
+    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} {last} {words[-1]}"
+
+
+def listing(app: str, facts: Facts, mapping: Mapping | None, word: str | None = None) -> str:
+    """The text of `reap config keys <app> [word]`: a line for each key, its file, key path, menu and name on screen, and what it
+    takes, then what the scan hasn't got."""
+    shown = []
+    for key in facts.keys:
+        place = _place(key)
+        if word is None or any(word.casefold() in text.casefold() for text in (key.file, "/".join(key.key), place)):
+            shown.append((key.file, _path(key), place, _takes(app, mapping, facts, key)))
+    total = f"{len(facts.keys)} key{'' if len(facts.keys) == 1 else 's'}"
+    if word is not None and not shown:
+        head = f"{app}: none of its {total} has {word!r} in its file, its name, its menu or its name on screen"
+    elif word is not None:
+        head = f"{app}: {len(shown)} of its {total} {'has' if len(shown) == 1 else 'have'} {word!r}; a key goes under apps.{app}.raw.<file>"
+    else:
+        head = f"{app}: {total}; a key goes under apps.{app}.raw.<file>"
+    widths = [max((len(row[at]) for row in shown), default=0) for at in range(3)]
+    rows = ["  ".join([*(row[at].ljust(widths[at]) for at in range(3) if widths[at]), row[3]]) for row in shown]
+    notes = _known(app, facts.keys)
+    if any("{n}" in row[1] for row in shown):
+        notes.insert(0, "{n} stands for a number: a key of a list names one entry.")
+    return "\n".join([head, *(["", *rows] if rows else []), "", *notes])
diff --git a/tests/test_config_keys.py b/tests/test_config_keys.py
new file mode 100644
index 0000000..4c4545c
--- /dev/null
+++ b/tests/test_config_keys.py
@@ -0,0 +1,106 @@
+"""`reap config keys` (docs/topics/settings.md#finding-a-key), and a choice an app's key hasn't got, refused as the config loads."""
+
+import io
+
+import pytest
+
+from reap import cli
+from reap.appdata import Alternative, Apps, Build, Facts, Key, ListRule, Place
+from reap.config.keys import listing
+from reap.config.validate import validate_layer
+from reap.errors import ConfigError
+from tests.fakes import FakeAdb
+
+INI, GAMES = "app.ini", "game.ini"
+
+
+def facts(*keys):
+    places = {
+        INI: Place("file", format="ini", keys_from="own", at=(Alternative("app_external", INI),)),
+        GAMES: Place("file", format="ini", keys_from="own", scope="game", layering="stack", at=(Alternative("app_external", "{game}.ini"),)),
+    }
+    return Facts(Build("org.example", None, None), "1", places, None, keys)
+
+
+def rows(text):
+    return [line for line in text.splitlines() if line.startswith((INI, GAMES))]
+
+
+def test_a_line_gives_the_file_the_key_its_place_and_what_it_takes_with_the_default_marked():
+    def one(type_, default=None, **more):
+        (row,) = rows(listing("app", facts(Key(INI, ("S", "k"), type_, default, **more)), None))
+        return row.removeprefix(f"{INI}  S/k  ")
+
+    region = (("eu", "EUROPE"), ("no", "NORWAY"), ("us", "us"))
+    assert one("enum", "no", values=region, label="Region", menu_path=("Scraper", "Other")) == "Scraper > Other: Region  eu (EUROPE), 'no' (NORWAY, default), us"
+    assert one("enum", "90", values=(("0", "Off"), ("90", "90"))) == "0 (Off), 90 (default)"
+    assert one("enum", "3 (GL)", values=(("3", "GL"), ("4", "VK")), written_as="{value} ({label})") == "3 (GL, default), 4 (VK)"
+    assert one("enum", "9", values=(("a, b", None), ("4:3", None))) == "'a, b', '4:3'; starts as '9'"
+    assert one("bool", "1", label="Sound") == "Sound  true (default), false"
+    assert one("bool") == "true, false"
+    assert one("int", "3") == "a whole number (default 3)"
+    assert one("string", "") == "text (default '')"
+    assert one("path") == "a path on the device"
+    assert one("int", "300000", label="After (minutes)", scale=60000) == "After (minutes)  a whole number, 60000 for each 1 on the screen (default 300000)"
+    assert one("int", "0", saved=False) == "a whole number (default 0); the app reads it and never saves it"
+
+
+def test_a_name_that_holds_a_slash_is_shown_as_the_one_name_it_is():
+    both = facts(Key(INI, ("Pad", "Buttons/A"), "string"), Key(INI, ("Pad", "Name"), "string"))
+    assert [row.split("  ")[1] for row in rows(listing("app", both, None))] == ["Pad/'Buttons/A'", "Pad/Name"]
+    assert len(rows(listing("app", both, None, "pad/buttons/a"))) == 1
+
+
+def test_a_secret_and_a_key_raw_refuses_say_what_to_write_instead():
+    text = listing("app", facts(
+        Key(INI, ("S", "picked"), "picker_uri"), Key(INI, ("S", "token"), "string", "hunter2", secret=True), Key(GAMES, ("S", "k"), "bool")), None)
+    picked, token = [row for row in rows(text) if row.startswith(INI)]
+    assert picked.endswith("not under raw: only a pick in the app grants what this key names, so writing it does nothing")
+    assert token.endswith("a secret, by name: secret:<name>, env:<NAME>, command:<command line> or none") and "hunter2" not in text
+    assert rows(text)[-1].endswith("not under raw: the app has a file of these for each game")
+
+
+def test_a_word_keeps_the_keys_whose_file_path_menu_or_name_holds_it_in_any_case():
+    both = facts(Key(INI, ("Video", "scale"), "int", label="Resolution", menu_path=("Graphics",)), Key(INI, ("Audio", "volume"), "int"))
+    for word in ("VIDEO", "scale", "resol", "graphics"):
+        text = listing("app", both, None, word)
+        assert len(rows(text)) == 1 and text.startswith(f"app: 1 of its 2 keys has {word!r}")
+    assert len(rows(listing("app", both, None, "app.ini"))) == 2
+    text = listing("app", both, None, "zzz")
+    assert rows(text) == [] and text.startswith("app: none of its 2 keys has 'zzz'")
+
+
+def test_what_the_scan_hasnt_got_is_said_in_words():
+    plain = listing("app", facts(Key(INI, ("S", "ISOPath{n}"), "string", list_=ListRule(0, None))), None)
+    assert "{n} stands for a number" in plain and "reap's scan of app has no key's name on screen, menu or choices." in plain
+    some = listing("app", facts(Key(INI, ("S", "a"), "int", label="A"), Key(INI, ("S", "b"), "int")), None)
+    assert "Of app's 2 keys, reap's scan has the name on screen of 1." in some and "has no key's menu or choices." in some
+
+
+def test_every_scanned_apps_keys_are_listed_with_no_device_and_no_good_config(tmp_path):
+    (tmp_path / "config.yaml").write_text("apps: {esde: {raw: {typo: {}}}}\n", encoding="utf-8")
+    apps = Apps()
+    for app in apps.scanned():
+        out, err = io.StringIO(), io.StringIO()
+        assert cli.main(["--workspace", str(tmp_path), "config", "keys", app], adb=FakeAdb([]), out=out, err=err) == 0, err.getvalue()
+        assert f"{app}: {len(apps.stored(app).facts.keys)} keys;" in out.getvalue()
+    for app, why in (("esd", "did you mean `esde`?"), ("duckstation", "reap has no stored scan of an app `duckstation`")):
+        out, err = io.StringIO(), io.StringIO()
+        assert cli.main(["--workspace", str(tmp_path), "config", "keys", app], adb=FakeAdb([]), out=out, err=err) == 1
+        assert why in err.getvalue()
+
+
+def es_settings(**keys):
+    validate_layer({"apps": {"esde": {"raw": {"es_settings.xml": keys}}}}, "config.yaml", user=True, system_ids=())
+
+
+def test_a_choice_an_esde_key_hasnt_got_is_refused_with_the_choices():
+    es_settings(ScraperRegion="us", ScreenRotate=90, ScraperConnectionTimeout=7, StartupSystem="snes")
+    for keys, problem in (
+        ({"ScraperRegion": "usa"}, r"ScraperRegion: expected one of eu, jp, us, .*, not 'usa'"),
+        ({"DefaultSortOrder": "name"}, "expected one of 'name, ascending', 'name, descending', "),
+        ({"ScreenRotate": 45}, "ScreenRotate: expected one of 0, 90, 180, 270, not 45"),
+        ({"ScraperLanguage": False}, "ScraperLanguage: expected one of .*quote it"),  # what YAML makes of an unquoted no
+    ):
+        with pytest.raises(ConfigError, match=problem):
+            es_settings(**keys)
`````


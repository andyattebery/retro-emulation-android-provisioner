# hakuX Scanner and Mapping Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:executing-plans to run this inline (recommended), or
> superpowers:subagent-driven-development with Opus 5.5 subagents. Steps use checkbox (`- [ ]`) syntax for tracking.
>
> - **The code blocks are tested.** They were run in a scratch copy of `main` at `77bbbd1`, pre-flighted by a subagent
>   that saw only this file and the source, corrected from its report, and run again. A `diff` block goes in with `git
>   apply` (save it to a file first); a whole file is written as it stands. Where a hunk no longer applies because
>   another thread's merge moved the text, make the same change by hand and say so in the task file.
> - **Built on 2026-12-22.** The code below differs from what is on the branch where the final review changed it: a file's
>   own constant is never read as another file's, DataStore counts in the two code files, naming the type alone doesn't,
>   and the by-hand text names hakuX's Test. The record is `tasks/2026-12-22-hakux-scanner-run.md`.
> - **Tasks 1 and 3 need the network:** `reap-scan` fetches from GitHub into this worktree's own `var/sources/`.
> - **Nothing here touches a device.**

**Goal:** reap knows hakuX: its 35 keys and 4 places, read from its source by a scanner that notices when a release
changes them, and a mapping that tells the person the one thing to set by hand and the one folder to pick.

**Architecture:** `reap.scan.apps.hakux` is a small module over the generic Android readers (`reap.scan.apps.android`):
it gives them its `Layout` and `Spec`, and adds hakuX's own build, places and input. The generic readers gain two things
hakuX needs: a getter's default named by a constant, and a `Layout` that leaves out preference screens. With the first
comes one stricter reading of constants for keys, file names and defaults alike. Everything after that is data: the
stored scan `reap-scan apps accept` writes, and the mapping.

**Tech stack:** Python 3.11 or later, pytest, `git` 2.45 or later (maintainers only).

**Spec:** `plans/2026-12-22-hakux-scanner-design.md`, approved on 2026-12-22 ("Approve as recommended"); the facts with
their sources are in `tasks/2026-12-22-hakux-research.md`; the mechanism is `docs/topics/scanning.md`.

**Baseline:** `main` at `77bbbd1` gives **1209 passed, 1 skipped** on both Pythons; call the passes B. If another thread
merged first, B is higher and every total below moves with it.

**Not in this plan:**
- which ROM folder `plan` names (the Dolphin step thread). Until that merges, `plan` prints `pick
  /storage/emulated/0/ROMs as hakux's roms folder`, which ES-DE's launches can't use. No test here depends on it: the
  step's tests set `apps.hakux.settings.folders.roms` themselves;
- a `bios` place, per-game overrides, labels, and lists of values for the settings with fixed choices (decisions 3, 4);
- writing `apps.<app>.raw` keys: see "Found while planning".

## Global Constraints

- **`format` stays 5.** If anything seems to need a schema change, stop and report.
- **Files that aren't this thread's:** `android.sweep`, `scan/tree.py`, `scan/gitcache.py` (ARMSX2's thread);
  `src/reap/settings/` (Dolphin's step thread); `data/defaults.yaml`; `docs/spec.md`'s Status and every sentence that
  counts apps. Wording for those sentences goes under "For the merge" in `tasks/2026-12-22-hakux-research.md`.
- **melonDS and WatermelonDS reproduce** after Task 1, unchanged: `scan --reviewed` says so for both. A difference is a
  bug in Task 1, never a reason to accept them again.
- **Nothing the scanner can see is misread silently:** a call it can't read, a second preferences file, a constant the
  source doesn't spell out, a flavor, or a line a place rests on that changed is a `ScanError` naming the file. What it
  can't see is listed under "What the scanner doesn't see".
- **Docs hold current facts only,** and are changed in the same commit as what they describe, before the code.
- **No network and no device in tests.** Scanner tests run on a made-up tree.
- **Both suites before any task is called done:** `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
  They are independent, so run them at the same time.
- **Commits:** on this branch, a subject line only, no trailers; files added by name. No merge into `main`, no push.

## Review Focus

The inputs most likely to bite someone, and the test that pins each:

1. **A default or a key named by something the source doesn't spell out:** a sum, a template, a commented-out constant,
   one name with two values, a constant in a file the scanner isn't told about. A default is then missing, never wrong,
   and a key is a scanner problem. `test_a_default_given_by_a_constant_is_its_value`,
   `test_a_key_named_by_a_constant_the_source_doesnt_spell_out_is_a_scanner_problem` (Task 1).
2. **A release opens a second preferences file in the settings class or the core's activity, by any call, or moves a
   folder and keeps the old path beside the new one.** `test_a_second_preferences_file_in_a_code_file_is_a_scanner_problem`
   (six ways, in both files), `test_a_line_a_fact_rests_on_that_changed_is_a_scanner_problem` (Task 2).
3. **A higher tag that the pack doesn't install** (a prerelease, or a tag pushed before its APK).
   `test_newest_is_the_release_the_pack_installs` (Task 2).
4. **hakuX is already set up.** `plan` must not ask for the pick again, and a game started from hakuX's library leaves a
   grant of its own that isn't a folder. `test_hakux_with_its_folder_picked_lists_no_pick` (Task 3).
5. **`controls.layout: nintendo`.** The text has to name the other four positions, not repeat the first four.
   `test_hakux_is_one_line_by_hand_and_one_pick`, its second case (Task 3).

## Files

| file | change | task |
|---|---|---|
| `src/reap/scan/apps/android.py` | `constants` reads only what the source spells out; `constant_values`; `literal` takes the constants' values and a trailing comma; `code_keys` passes them; `Layout` is keyword-only with defaults; `screens` refuses a `Layout` with no screens | 1 |
| `tests/test_scan_android.py` | four tests, six cases | 1 |
| `src/reap/scan/apps/hakux.py` | new: hakuX's scanner | 2 |
| `src/reap/scan/apps/__init__.py` | **shared:** one import, one entry | 2 |
| `tests/test_scan_hakux.py` | new: 42 cases on a made-up tree | 2 |
| `docs/topics/scanning.md` | **shared:** hakuX's row in Starting facts, its line among the cases under Places | 2 |
| `src/reap/data/apps/hakux.scan.json` | new, written by `accept` | 3 |
| `src/reap/data/apps/hakux.yaml` | new: the mapping | 3 |
| `tests/test_settings_step.py` | three tests, between melonDS's and DuckStation's | 3 |
| `docs/topics/devices.md` | **shared:** checks 40 to 45 | 3 |

---

### Task 0: The branch, before any code

- [ ] **Step 1: The user's word for the merge**

Merging `main` into this branch needs the user's own words (their git rule), not another thread's. Quote them in the
run's task file.

- [ ] **Step 2: Merge `main`, and settle `tasks/backlog.md`**

Run: `git merge main`
Expected: one conflict, in `tasks/backlog.md`, where both sides added lines. Keep both sides' new lines. Where `main`
removed a line, it stays removed.

- [ ] **Step 3: The run's task file**

`tasks/<date>-hakux-scanner-run.md`, with the shape the others have. Each task's commit adds it by name.

- [ ] **Step 4: Both suites**

Expected: B passed, 1 skipped, on each.

---

### Task 1: A default named by a constant, and a `Layout` with no preference screens

**Files:**
- Modify: `src/reap/scan/apps/android.py` (`Layout`, `screens`, `constants`, `literal`, `code_keys`)
- Test: `tests/test_scan_android.py`

**Interfaces:**
- Produces: `android.Layout(settings="…")`, every other field optional and keyword-only; `android.constant_values(text:
  str) -> dict[str, str]`; `android.literal(rest: str, values: Mapping[str, str] | None = None) -> str | None`.
- `android.constants(text)` keeps its signature, and now leaves out a constant that is commented out, built from others,
  or set to two values, and takes a typed one. A key or a file named by one it leaves out is a `ScanError`, as an
  unknown name already was.
- `android.code_keys` keeps its signature. A getter's default named by a bare constant is looked up in the code file,
  and one named `Class.CONSTANT` through `Spec.constants_from`, as keys already are.
- `melondsfamily.LAYOUT` already passes its fields by keyword, so it needs no change.

- [ ] **Step 1: Write the failing tests**

```diff
diff --git i/tests/test_scan_android.py w/tests/test_scan_android.py
index 665864d..0a27941 100644
--- i/tests/test_scan_android.py
+++ w/tests/test_scan_android.py
@@ -191,6 +191,90 @@ def test_a_long_literal_drops_its_suffix():
     assert android.literal("System.currentTimeMillis())") is None
 
 
+SETTINGS_KT = """\
+package me.magnum.melonds.impl
+
+class Settings(private val preferences: SharedPreferences) {
+    val theme get() = preferences.getString("theme", THEME_SYSTEM) ?: THEME_SYSTEM
+    val scale get() = preferences.getInt("scale", Core.DEFAULT_SCALE)
+    val offset get() = preferences.getLong("offset", OFFSET)
+    val shown get() = preferences.getBoolean("shown", SHOWN)
+    val mode get() = preferences.getString(
+        "mode",
+        MODE,
+    )
+    val filter get() = preferences.getString(
+        "filter",
+        "linear",
+    )
+    val folder get() = preferences.getString("folder", NONE)
+    val started get() = preferences.getLong("started", now())
+    val size get() = preferences.getInt("size", SIZE)
+    val title get() = preferences.getString("title", THEME_SYSTEM + "!")
+    val name get() = preferences.getString("name", NAME)
+    val network get() = preferences.getString("network", OFF)
+
+    companion object {
+        const val THEME_SYSTEM = "system" // as the phone's
+        // const val THEME_SYSTEM = "light"
+        private const val OFFSET: Long = -5L
+        const val SHOWN = true
+        const val MODE =
+            "auto"
+        val NONE = null
+        const val SIZE = 2 * 3
+        const val NAME = "$THEME_SYSTEM.name"
+        const val OFF = "off"
+    }
+    object Kai {
+        const val OFF = "disconnected"
+    }
+}
+"""
+CORE_KT = "package me.magnum.melonds.impl\n\nclass Core {\n    companion object {\n        const val DEFAULT_SCALE = 1\n        const val THEME_SYSTEM = \"core\"\n    }\n}\n"
+
+
+def test_a_default_given_by_a_constant_is_its_value():
+    settings, core = PKG + "impl/Settings.kt", PKG + "impl/Core.kt"
+    files = {settings: SETTINGS_KT, core: CORE_KT}
+    keys, _where = code_keys(files, (CodeFile(settings),), constants_from=((core, "Core"), (core, None)))
+    assert {key.key[0]: (key.type, key.default) for key in keys} == {
+        "theme": ("string", "system"),  # the file's own constant, not Core's of the same name, nor the commented-out one
+        "scale": ("int", "1"), "offset": ("int", "-5"), "shown": ("bool", "true"), "mode": ("string", "auto"), "filter": ("string", "linear"),
+        # none, never a wrong one: not a const val, a call, a sum, a sum with a constant, a template, two values for one name
+        "folder": ("string", None), "started": ("int", None), "size": ("int", None), "title": ("string", None), "name": ("string", None), "network": ("string", None),
+    }
+    keys, _where = code_keys(files, (CodeFile(settings),))  # a constant in a file this scanner wasn't told about
+    assert {key.key[0]: key.default for key in keys}["scale"] is None
+
+
+@pytest.mark.parametrize("named", ['"net_" + "peers"', '"${NET}_peers"', '"peers"\n        const val KEY = "other"'])
+def test_a_key_named_by_a_constant_the_source_doesnt_spell_out_is_a_scanner_problem(named):
+    settings = PKG + "impl/Settings.kt"
+    text = f'class Settings(private val preferences: SharedPreferences) {{\n    val peers get() = preferences.getString(KEY, "")\n    companion object {{\n        const val KEY = {named}\n    }}\n}}\n'
+    with pytest.raises(ScanError, match=r"Settings\.kt:2: the key is KEY, which isn't a string literal or constant this scanner reads"):
+        code_keys({settings: text}, (CodeFile(settings),))
+    keys, _where = code_keys({settings: text.replace(named, '"peers"  // the consoles\' addresses\n        // const val KEY = "old_peers"')}, (CodeFile(settings),))
+    assert keys == [Key(PREFS, ("peers",), "string", "")]
+
+
+def test_a_screen_key_with_no_default_takes_the_codes_constant():
+    settings = PKG + "impl/Settings.kt"
+    keys, where = [Key(PREFS, ("theme",), "string")], {}
+    android.code_keys(tree({settings: SETTINGS_KT}), spec((CodeFile(settings),)), {"default": PREFS}, [], {"theme": "string"}, keys, where)
+    assert keys[0] == Key(PREFS, ("theme",), "string", "system")
+
+
+def test_a_layout_names_only_what_its_app_has():
+    layout = android.Layout(settings="android/settings.gradle.kts")
+    assert (layout.java, layout.main_screen, layout.screen_dirs, layout.arrays, layout.strings, layout.values) == ("", "", (), "", "", ())
+    for unready in (layout, android.Layout(settings="s", main_screen="pref_main"), android.Layout(settings="s", screen_dirs=("res/xml/",))):
+        with pytest.raises(ScanError, match="this scanner's Layout names no main screen or no folder of preference screens"):
+            android.screens(tree({}), layout=unready)
+    with pytest.raises(TypeError):
+        android.Layout("android/settings.gradle.kts")  # by name only: two threads add layouts, and the fields are all text
+
+
 LIB = PKG + "impl/ShaderLibrary.kt"
 LIB_KT = """\
 package me.magnum.melonds.impl
```

- [ ] **Step 2: Watch them fail**

Run: `uv run pytest -q tests/test_scan_android.py`
Expected: 6 failed, 49 passed. The two about defaults fail on a missing default, the key ones because no `ScanError` is raised or
the wrong key is read, and the `Layout` one with `TypeError: Layout.__init__() missing 6 required positional
arguments`.

- [ ] **Step 3: Implement**

```diff
diff --git i/src/reap/scan/apps/android.py w/src/reap/scan/apps/android.py
index c1cbf7a..9f307f8 100644
--- i/src/reap/scan/apps/android.py
+++ w/src/reap/scan/apps/android.py
@@ -7,8 +7,8 @@ classes, and what the sweep reads). The readers find the preference screens from
 the R.xml reference of each fragment an element opens (android:fragment or app:fragment) and each
 ms_includedPrefScreen, a screen in an earlier screen folder replacing a later one's of the same name; type each
 element from its class (Android's own, the master-switch library's, or a custom class read for its persist call or
-for the class it extends); read the keys the code names, per getter or setter call, with their literal defaults;
-place the preferences files; and sweep the build's source files for one that touches the storage mechanism and that
+for the class it extends); read the keys the code names, per getter or setter call, with their defaults where a
+literal or a constant gives them; place the preferences files; and sweep the build's source files for one that touches the storage mechanism and that
 the scanner neither parses nor lists. A fragment that names no screen, opened from an element that stores its own
 key, is that key's editor and is read as a code file if it makes a getter or setter call. The melonDS family's
 layout, build and places are in reap.scan.apps.melondsfamily.
@@ -23,7 +23,7 @@ import re
 import xml.etree.ElementTree as ET
 from dataclasses import dataclass
 from functools import lru_cache
-from typing import Callable
+from typing import Callable, Mapping
 
 from reap.appdata import Alternative, Key, Place, key_item, place_item
 from reap.errors import ScanError
@@ -71,8 +71,9 @@ _FUN = re.compile(r"^\s*(?:[\w<>,]+\s+)*fun\s+(?:<[^>]*>\s+)?(\w+)\(([^)]*)\)")
 _KEY_PARAMETER = re.compile(r"\bkey: String\b")
 _EDIT_RECEIVER = re.compile(r"(\w+)\.edit\b")
 _FUN_START = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s+|[\w<>,]+\s+)*fun\b|\bfun\s+(?:<[^>]*>\s+)?[\w.]+\(|\binit\s*\{|\bconstructor\(")  # where a function, an init block or a constructor starts: its modifiers (annotations too) and fun, nothing after required; or fun <name>( anywhere on the line
-_STRING_CONST = re.compile(r'\bconst val (\w+) =\s*"([^"]*)"')
-_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)L?|null|emptySet\(\))\s*\)')  # a Kotlin long's L is not part of the number
+_CONST = re.compile(r'^[ \t]*(?:[\w@]+[ \t]+)*const val (\w+)(?:\s*:\s*\w+)?\s*=\s*(?:"([^"\\$]*)"|(true|false)|(-?\d+)L?)[ \t]*(?://.*)?$', re.MULTILINE)  # a const val whose value the source spells out: only modifiers before it, so never a commented-out one; no sum, and no string with an escape or a $template
+_NAMED = re.compile(r"^([A-Za-z_][\w.]*)\s*,?\s*\)")  # a call's last argument that is a name alone: a constant, or Class.CONSTANT
+_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)L?|null|emptySet\(\))\s*,?\s*\)')  # a Kotlin long's L is not part of the number; a comma may follow the last argument
 # A string set the code reads is a string_set unless a screen declares the key a pick, which compatible allows.
 _KINDS = {"String": "string", "Boolean": "bool", "Int": "int", "Long": "int", "StringSet": "string_set"}
 _PREFS_NAME = re.compile(r'getSharedPreferences\((?:"([^"]+)"|([A-Z_][A-Z0-9_]*)), Context\.MODE_PRIVATE\)')
@@ -119,17 +120,19 @@ class Unread:
     why: str
 
 
-@dataclass(frozen=True)
+@dataclass(frozen=True, kw_only=True)
 class Layout:
-    """Where an app's source keeps what the readers read, each a path from the repository's root."""
+    """Where an app's source keeps what the readers read, each a path from the repository's root. Only `settings` is
+    needed by every scanner: the rest are for the preference-screen readers, and an app with no such screens (hakuX,
+    whose screens are Compose) leaves them out."""
 
-    java: str  # the folder classes are read from, ending in /: a custom class or a fragment is <java><its dotted name as folders>.kt
-    main_screen: str  # the screen the walk starts from, by name
-    screen_dirs: tuple[str, ...]  # the folders a screen is looked for in, in order: the first that has it wins; the last is named when none does
-    arrays: str  # the values file named when a screen refers to an array no values file holds
-    strings: str  # the values file named when a screen refers to a string no values file holds
-    values: tuple[str, ...]  # every values file read, in order: a later file's string or array replaces an earlier one's
     settings: str  # the Gradle settings file; the modules it includes are folders beside it
+    java: str = ""  # the folder classes are read from, ending in /: a custom class or a fragment is <java><its dotted name as folders>.kt
+    main_screen: str = ""  # the screen the walk starts from, by name
+    screen_dirs: tuple[str, ...] = ()  # the folders a screen is looked for in, in order: the first that has it wins; the last is named when none does
+    arrays: str = ""  # the values file named when a screen refers to an array no values file holds
+    strings: str = ""  # the values file named when a screen refers to a string no values file holds
+    values: tuple[str, ...] = ()  # every values file read, in order: a later file's string or array replaces an earlier one's
 
 
 @dataclass(frozen=True, kw_only=True)
@@ -227,6 +230,8 @@ def screens(read: Reader, rows: tuple[str, ...] = (), *, layout: Layout) -> tupl
     a code file, if it makes at least one getter or setter call. Any other fragment that names no screen is a
     scanner problem, unless the element that names it also includes a screen (a master switch's fragment shows
     the included screen)."""
+    if not layout.main_screen or not layout.screen_dirs:
+        raise ScanError("this scanner's Layout names no main screen or no folder of preference screens")
     found: dict[str, tuple[str, str]] = {}
     editors: list[str] = []
     pending = [layout.main_screen]
@@ -354,7 +359,23 @@ def screen_keys(
 
 
 def constants(text: str) -> dict[str, str]:
-    return dict(_STRING_CONST.findall(text))
+    """The string constants of a file: what a key or a preferences file can be named by."""
+    return {name: value for name, (value, string) in _spelled_out(text).items() if string}
+
+
+def constant_values(text: str) -> dict[str, str]:
+    """The string, bool and number constants of a file, as text: what a getter's default can be named by."""
+    return {name: value for name, (value, _string) in _spelled_out(text).items()}
+
+
+def _spelled_out(text: str) -> dict[str, tuple[str, bool]]:
+    """Each const val whose value the source spells out, with whether it is a string. A name the file sets to two
+    values (in two objects) is left out, since this can't tell whose is meant: a key named by it is a scanner problem,
+    and a default named by it is none."""
+    found: dict[str, set[tuple[str, bool]]] = {}
+    for name, string, flag, number in _CONST.findall(text):
+        found.setdefault(name, set()).add((flag or number or string, not (flag or number)))
+    return {name: values.pop() for name, values in found.items() if len(values) == 1}
 
 
 def argument(line: str, start: int) -> str:
@@ -371,13 +392,14 @@ def argument(line: str, start: int) -> str:
     return line[start:].strip()
 
 
-def literal(rest: str) -> str | None:
-    """A getter's default where it is a literal; None for null, an empty set, or a computed value. `rest` runs
-    from the default to the end of the line, but only a literal closed by the call's own ) counts, so a later
-    call on the line never becomes this one's default."""
+def literal(rest: str, values: Mapping[str, str] | None = None) -> str | None:
+    """A getter's default where it is a literal, or a constant `values` holds; None for null, an empty set, or a
+    computed value. `rest` runs from the default to the end of the line, but only a default closed by the call's own )
+    counts, so a later call on the line never becomes this one's default."""
     match = _LITERAL.match(rest.strip())
     if match is None:
-        return None
+        named = _NAMED.match(rest.strip())
+        return (values or {}).get(named[1]) if named else None
     if match.group(1) is not None:
         return match.group(1).replace('\\"', '"')
     return match.group(2) or match.group(3)
@@ -390,8 +412,8 @@ def compatible(screen: str, code: str) -> bool:
 def code_keys(read: Reader, spec: Spec, files: dict[str, str], editors: list[str], screen_kinds: dict[str, str], keys: list[Key], where: dict[str, str]) -> None:
     """The keys the code reads or writes by name, in the Spec's code files and each key's editor fragment (which
     writes the default file). Those no screen declares join the keys, with their type from the getter or setter
-    and their first literal default; those a screen declares must agree with it in type. A screen key's default
-    comes from the screen, or from the code's literal where the screen gives none. Every getter or setter call is
+    and their first default that is a literal or a constant the Spec's files hold; those a screen declares must agree
+    with it in type. A screen key's default comes from the screen, or from the code's where the screen gives none. Every getter or setter call is
     read on its own, its arguments joined when they run over several lines; one whose key isn't a string literal
     or a constant, or one for a Float, is a scanner problem; a getString of a string resource (R.string.x) is not a
     preference read and is passed over. A function whose parameters take a key and whose body reads a preference
@@ -407,14 +429,17 @@ def code_keys(read: Reader, spec: Spec, files: dict[str, str], editors: list[str
     helpers = dict(spec.helpers)
     helper_call, any_helper_call = _helper_calls(tuple(helpers))
     shared: dict[str, str] = {}
+    shared_values: dict[str, str] = {}
     for path, qualifier in spec.constants_from:
-        for name, value in constants(read(path)).items():
-            shared[f"{qualifier}.{name}" if qualifier else name] = value
+        prefix, text = f"{qualifier}." if qualifier else "", read(path)
+        shared.update({prefix + name: value for name, value in constants(text).items()})
+        shared_values.update({prefix + name: value for name, value in constant_values(text).items()})
     found: dict[tuple[str, str], list] = {}  # (file, key) -> [kind, default, where]
     sources = tuple(spec.code_files) + tuple(CodeFile(editor) for editor in editors)
     for code in sources:
         text = read(code.path)
         names = {**shared, **constants(text)}
+        values = {**shared_values, **constant_values(text)}
         lines = text.splitlines()
         skipped: set[str] = set()
         defined: set[str] = set()  # the known helpers this file defines with their token
@@ -457,7 +482,7 @@ def code_keys(read: Reader, spec: Spec, files: dict[str, str], editors: list[str
                     raise ScanError(f"{code.path}:{number}: the key is {argument(line, call.end())}, which isn't a string literal or constant this scanner reads")
                 file = _route(code, files, lines, index, line, call.start(), call.group(0).startswith("."))
                 key = _resolve(names, match.group(2), match.group(3), code.path, number)
-                _record(found, keys, prefs, screen_kinds, code.path, number, file, _KINDS[match.group(1)], key, literal(match.group(4)) if match.re is _GETTER else None)
+                _record(found, keys, prefs, screen_kinds, code.path, number, file, _KINDS[match.group(1)], key, literal(match.group(4), values) if match.re is _GETTER else None)
             for call in any_helper_call.finditer(line):
                 match = helper_call.match(line, call.start())
                 if match is None:
@@ -597,7 +622,7 @@ def _record(found: dict, keys: list[Key], prefs: str, screen_kinds: dict[str, st
 
 
 def fill_default(keys: list[Key], prefs: str, name: str, default: str) -> None:
-    """A screen key with no android:defaultValue takes the code's literal (firmware_settings_colour's 0)."""
+    """A screen key with no android:defaultValue takes the code's default (firmware_settings_colour's 0)."""
     for index, key in enumerate(keys):
         if key.file == prefs and key.key == (name,) and key.default is None and key.type not in ("picker_uri", "string_set"):
             keys[index] = Key(key.file, key.key, key.type, default, values=key.values, label=key.label, secret=key.secret)
```

- [ ] **Step 4: Watch them pass, and both stored scans reproduce**

Run: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py`
Expected: 132 passed.

Run: `uv run reap-scan apps scan melonds --reviewed` and `uv run reap-scan apps scan watermelonds --reviewed`
Expected: `melonds 2.0.1: reproduces the stored scan` and `watermelonds 0.8.0.rc3: reproduces the stored scan`.

- [ ] **Step 5: Both suites, then commit**

Expected: B + 6 passed, 1 skipped, on each.

```bash
git add src/reap/scan/apps/android.py tests/test_scan_android.py
git commit -m "android readers: a default named by a constant, and a Layout with no preference screens"
```

---

### Task 2: hakuX's scanner

**Files:**
- Create: `src/reap/scan/apps/hakux.py`, `tests/test_scan_hakux.py`
- Modify: `src/reap/scan/apps/__init__.py`, `docs/topics/scanning.md`

**Interfaces:**
- Consumes: Task 1's `Layout(settings=…)`; `android.named_preferences_file`, `android.code_keys`, `android.sweep`,
  `android.constants`; `release.pack_release`; `cpp.find`.
- Produces: `hakux.SOURCE`, `hakux.PACK_ID`, `hakux.SPEC`, `hakux.BEYOND`, `hakux.newest(cache, http=None,
  pack_dir=None) -> Release`, `hakux.scan(tree) -> Scan`, registered as `SCANNERS["hakux"]`.

- [ ] **Step 1: The docs, first**

```diff
diff --git i/docs/topics/scanning.md w/docs/topics/scanning.md
index d9cdf65..6a48295 100644
--- i/docs/topics/scanning.md
+++ w/docs/topics/scanning.md
@@ -275,6 +275,9 @@ the app's own launcher passes.
 - melonDS keeps every key in private SharedPreferences, so its settings reach it by hand; its picks live in
   those keys as `picker_uri` and in the grant table;
 - Xemu has you pick its BIOS image, hard disk image and boot ROM, each a file place;
+- hakuX is a fork of Xemu's app with a core of its own, and needs no such file. Its games folders are picked in Android's
+  folder picker and kept in the grant table, one at its setup and more in its settings. Its saves and save states are
+  fixed in private storage (`base: private`), where reap can't see them;
 - RetroArch keeps core options in one file per core, unless its key `global_core_options` is on
   (`when: key`);
 - RetroArch's overrides sit in its config folder, in a folder named by the core's `library_name`: first
@@ -743,6 +746,7 @@ mapping wins, and the row is corrected from it. "Private" means adb can't write
 | NetherSX2 | private (Nova) | private | Transfer Data export and import, a candidate for the app-import route |
 | DuckStation | private: a `settings.ini` pushed to its folder was ignored (Nova, 2026-09-17) | private | |
 | Xemu (x1box) | SharedPreferences | private | |
+| hakuX | every app-wide setting in one private SharedPreferences file (`x1box_prefs.xml`), with one game's overrides in another; the button map is a private `controllers.json`; the games folders are picked in Android's folder picker, kept in the grant table and in a key | private | a fork of Xemu's app that replaced xemu's core at 1.0.0: no BIOS, boot ROM or disk image needed (three console dumps are optional, to bring in saves); no storage permission; saves and save states in private storage; no hotkeys: its menu opens on Back or a Guide button. Scanned 2026-12-22 |
 | Pico8 | `settings.cfg` in private storage | private | |
 | ARMSX1 (PS1) | SharedPreferences and `settings.toml`, both private | private | |
 
```

- [ ] **Step 2: Write the failing tests**

`tests/test_scan_hakux.py`. Its Gradle project is in a subfolder and its `Spec` has no key helpers, so it also gives the
generic readers the coverage the refactor's record says they lack. The unread files and the lines each place rests on
are spelled out in the test, not taken from the scanner, so dropping one fails.

```python
"""hakuX's scanner (reap.scan.apps.hakux) on a made-up tree in the shape of hakuX's source at v1.3.0. Its Gradle
project is in a subfolder and its Spec names no key helpers, so this also covers the generic readers for both."""

import json

import pytest

from reap.appdata import Alternative, Build, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import SCANNERS, hakux
from reap.scan.tree import DictTree
from tests.fakenet import FakeWeb

PREFS = "x1box_prefs.xml"
SETTINGS_KTS = 'pluginManagement {\n  repositories { google() }\n}\nrootProject.name = "hakuX"\ninclude(":app")\n'
GRADLE_KTS = """\
android {
  namespace = "com.rfandango.haku_x"

  defaultConfig {
    applicationId = "com.rfandango.haku_x"
    minSdk = 28
    targetSdk = 36

    versionCode = 9
    versionName = "1.3.0"
  }

  buildTypes {
    debug {
      applicationIdSuffix = ".debug"
    }
    release {
      isMinifyEnabled = true
    }
  }
}
"""
APP_PREFS_KT = """\
package com.rfandango.haku_x.data

class AppPrefs(context: Context) {
  private val sp = context.getSharedPreferences(NAME, Context.MODE_PRIVATE)

  var gamesFolders: List<Uri>
    get() {
      val list = sp.getString(KEY_GAMES_FOLDERS, null)
        ?: return emptyList()
      return list.lines().map(Uri::parse)
    }
    set(value) = sp.edit {
      putString(KEY_GAMES_FOLDERS, value.joinToString("\\n"))
    }

  var uncapped: Boolean
    get() = sp.getBoolean(NativeCoreActivity.PREF_UNCAP, false)
    set(value) = sp.edit { putBoolean(NativeCoreActivity.PREF_UNCAP, value) }

  var renderScale: Int
    get() = sp.getInt(NativeCoreActivity.PREF_SCALE, NativeCoreActivity.DEFAULT_SCALE)
    set(value) = sp.edit { putInt(NativeCoreActivity.PREF_SCALE, value) }

  var theme: String
    get() = sp.getString(KEY_THEME, THEME_SYSTEM) ?: THEME_SYSTEM
    set(value) = sp.edit { putString(KEY_THEME, value) }

  var clockOffset: Long?
    get() = if (sp.contains(KEY_CLOCK_OFFSET)) sp.getLong(KEY_CLOCK_OFFSET, 0L) else null
    set(value) = sp.edit { if (value == null) remove(KEY_CLOCK_OFFSET) else putLong(KEY_CLOCK_OFFSET, value) }

  fun rememberLaunch(title: String?) {
    sp.edit(commit = true) {
      putString("current_game_title", title)
    }
  }

  companion object {
    const val NAME = "x1box_prefs"
    private const val KEY_GAMES_FOLDERS = "gamesFolders"
    private const val KEY_THEME = "app_theme"
    const val THEME_SYSTEM = "system"
    private const val KEY_CLOCK_OFFSET = "console_clock_offset"
  }
}
"""
CORE_KT = """\
package com.rfandango.haku_x

class NativeCoreActivity : SDLActivity() {
  private fun hddDir() = File(filesDir, "native/hdd")

  override fun onResume() {
    val prefs = getSharedPreferences("x1box_prefs", Context.MODE_PRIVATE)
    fpsOn = prefs.getBoolean("show_fps", true)
    title = getString(R.string.overlay_menu_exit)
  }

  private fun lastTitle() =
    getSharedPreferences(AppPrefs.NAME, Context.MODE_PRIVATE).getString("current_game_title", null)

  companion object {
    const val PREF_UNCAP = "uncap_fps"
    const val PREF_SCALE = "render_scale"
    const val DEFAULT_SCALE = 1
  }
}
"""
SETUP_KT = """\
package com.rfandango.haku_x.ui.setup

fun SetupScreen(onDone: () -> Unit) {
  val pickFolder = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri: Uri? ->
    if (uri != null) {
      Storage.persistPermission(context, uri)
      prefs.gamesFolderUri = uri
    }
  }
}
"""
STORAGE_KT = "package com.rfandango.haku_x.data\n\nobject Storage {\n  fun persistPermission(context: Context, uri: Uri) {\n    context.contentResolver.takePersistableUriPermission(uri, flags)\n  }\n}\n"
HDD_STORE_KT = """\
package com.rfandango.haku_x.data.hdd

class HddStore(context: Context) {
  val native = File(context.filesDir, "native")
  val root = File(native, "hdd")

  fun saves(): List<Title> {
    val udata = child(XboxHdd.folder(root, 1), "UDATA") ?: return emptyList()
    return titles(udata)
  }
}
"""
XBOX_HDD_KT = 'package com.rfandango.haku_x.data.hdd\n\nobject XboxHdd {\n  fun folder(root: File, part: Int) = File(root, "Partition$part")\n}\n'
STATES_KT = 'package com.rfandango.haku_x.data\n\nclass SaveStateStore(context: Context) {\n  private val root = File(context.filesDir, "native/states")\n}\n'
CONTROLLERS_KT = "package com.rfandango.haku_x.data\n\nobject Controllers {\n  fun defaults() = mapOf(\n    XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),\n    XInput.B to key(KeyEvent.KEYCODE_BUTTON_B),\n  )\n}\n"
MARKED = "package com.rfandango.haku_x.data\n\nclass Marked(context: Context, game: String) {\n  private val sp = context.getSharedPreferences(NAME, Context.MODE_PRIVATE)\n  fun get(key: Key) = sp.getString(\"$game/${key.name}\", null)\n}\n"
PLAIN = "package com.rfandango.haku_x.ui\n\nclass Plain\n"
# Spelled out here, not taken from the scanner, so a file or a line it drops fails a test.
UNREAD = [
    "android/app/src/main/java/com/rfandango/haku_x/data/GameSettings.kt",
    "android/app/src/main/java/com/rfandango/haku_x/data/PreviousVersion.kt",
    "android/app/src/main/java/com/rfandango/haku_x/data/Mods.kt",
    "android/app/src/main/java/org/libsdl/app/HIDDeviceManager.java",
]
FILES = {
    "android/settings.gradle.kts": SETTINGS_KTS,
    hakux.GRADLE: GRADLE_KTS,
    hakux.PREFS: APP_PREFS_KT,
    hakux.CORE: CORE_KT,
    hakux.SETUP: SETUP_KT,
    hakux.STORAGE: STORAGE_KT,
    hakux.HDD_STORE: HDD_STORE_KT,
    hakux.XBOX_HDD: XBOX_HDD_KT,
    hakux.STATES: STATES_KT,
    hakux.CONTROLLERS: CONTROLLERS_KT,
    **{path: MARKED for path in UNREAD},
    hakux.PKG + "ui/Plain.kt": PLAIN,
    "android/app/src/debug/java/com/rfandango/haku_x/Tool.kt": MARKED,
    "android/app/src/test/java/com/rfandango/haku_x/PrefsTest.kt": MARKED,
    "native/core/core.c": "/* sharedpreferences: not the app's code */\n",
}


def scan(changes=None):
    return hakux.scan(DictTree({**FILES, **(changes or {})}))


def replaced(path, old, new):
    """The tree with one text of one file changed."""
    assert old in FILES[path], old
    return {path: FILES[path].replace(old, new)}


# --- the release ---------------------------------------------------------------------------------------

PACK_FILE = "https://example.invalid/obtainium-emulation-pack.json"


class Tags:
    def tags(self, url):
        assert url == hakux.SOURCE
        return {name: f"{name}-commit" for name in ("1.1.3", "v1.2.0", "v1.3.0", "v1.4.0")}


def release(tag, date, assets=True, prerelease=False):
    apk = [{"name": f"hakuX-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}]
    return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": apk if assets else []}


def test_the_scanner_is_registered():
    assert SCANNERS["hakux"] is hakux
    assert (hakux.SOURCE, hakux.PACK_ID) == ("https://github.com/rfandango/hakuX.git", "com.rfandango.haku_x")


def test_newest_is_the_release_the_pack_installs(tmp_path):
    entry = {"id": hakux.PACK_ID, "name": "hakuX", "url": "https://github.com/rfandango/hakuX", "overrideSource": "GitHub", "additionalSettings": "{}"}
    pages = {
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": PACK_FILE}]}),
        PACK_FILE: json.dumps({"apps": [entry]}),
        "https://api.github.com/repos/rfandango/hakuX/releases?per_page=100": json.dumps(
            [release("v1.4.0", "2026-12-20T00:00:00Z", prerelease=True), release("v1.3.0", "2026-10-31T12:43:13Z"), release("1.1.3", "2026-03-04T08:55:50Z")]
        ),
    }
    got = hakux.newest(Tags(), Http(transport=FakeWeb(pages)), tmp_path)
    assert (got.name, got.ref, got.commit) == ("v1.3.0", "refs/tags/v1.3.0", "v1.3.0-commit")  # v1.4.0 is the higher tag, and a prerelease


# --- the scan ------------------------------------------------------------------------------------------


def test_the_places():
    assert scan().facts.places == {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)),
        "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)),
        "saves": Place("folder", purpose="saves", at=(Alternative("private", "files/native/hdd/Partition1/UDATA"),)),
        "states": Place("folder", purpose="states", at=(Alternative("private", "files/native/states"),)),
    }


def test_the_keys_with_their_types_and_defaults():
    assert scan().facts.keys == (
        Key(PREFS, ("app_theme",), "string", "system"),
        Key(PREFS, ("console_clock_offset",), "int", "0"),
        Key(PREFS, ("current_game_title",), "string"),
        Key(PREFS, ("gamesFolders",), "string"),
        Key(PREFS, ("render_scale",), "int", "1"),
        Key(PREFS, ("show_fps",), "bool", "true"),  # read only by the core's activity
        Key(PREFS, ("uncap_fps",), "bool", "false"),
    )


def test_the_build_the_version_and_the_input():
    facts = scan().facts
    assert facts.build == Build("com.rfandango.haku_x", None, 36)
    assert (facts.version, facts.input, facts.systems) == ("1.3.0", Input("by_keycode", None), None)


def test_where_covers_every_fact():
    got = scan()
    expected = {"build", "version", "input"} | {place_item(name) for name in got.facts.places} | {key_item(k.file, k.key) for k in got.facts.keys}
    assert set(got.where) == expected
    assert got.where[place_item("saves")] == f"{hakux.HDD_STORE}:8"
    assert got.where["build"] == f"{hakux.GRADLE}:5" and got.where["version"] == f"{hakux.GRADLE}:10"


# --- what a release may change -------------------------------------------------------------------------


@pytest.mark.parametrize("path, old, new", [
    (hakux.SETUP, "OpenDocumentTree()", "OpenDocument()"),
    (hakux.SETUP, "Storage.persistPermission(context, uri)", "Storage.remember(context, uri)"),
    (hakux.STORAGE, "takePersistableUriPermission(uri, flags)", "grantUriPermission(name, uri, flags)"),
    (hakux.HDD_STORE, 'child(XboxHdd.folder(root, 1), "UDATA")', 'child(XboxHdd.folder(root, 2), "UDATA")'),
    (hakux.HDD_STORE, 'File(context.filesDir, "native")', 'File(context.getExternalFilesDir(null), "native")'),
    (hakux.HDD_STORE, 'File(context.filesDir, "native")', 'File(context.filesDir, "native").takeIf { it.isDirectory } ?: moved(context)'),
    (hakux.HDD_STORE, 'File(native, "hdd")', 'prefs.hddFolder ?: File(native, "hdd")'),
    (hakux.XBOX_HDD, '"Partition$part"', '"P$part"'),
    (hakux.CORE, 'File(filesDir, "native/hdd")', 'AppPrefs(this).hddFolder ?: File(filesDir, "native/hdd")'),
    (hakux.STATES, "private val root = File(context.filesDir, \"native/states\")",
     'private val root = File(context.getExternalFilesDir(null), "states")\n  init { adopt(File(context.filesDir, "native/states")) }'),
    (hakux.CONTROLLERS, "XInput.A to key(KeyEvent.KEYCODE_BUTTON_A)", "XInput.A to key(KeyEvent.KEYCODE_BUTTON_B)"),
])
def test_a_line_a_fact_rests_on_that_changed_is_a_scanner_problem(path, old, new):
    with pytest.raises(ScanError, match=f"^{path}: .* no longer has the line "):  # a fallback added beside the old path too
        scan(replaced(path, old, new))


def test_the_unread_files_are_these_four_each_with_a_reason():
    scan()  # quiet with all four there, each marked
    assert [entry.path for entry in hakux.SPEC.unread] == UNREAD and all(entry.why for entry in hakux.SPEC.unread)


@pytest.mark.parametrize("text, marker", [
    (MARKED, "sharedpreferences"), ('package x\n\nclass Net\nval Context.net by preferencesDataStore(name = "network")\n', "datastore"),
])
def test_a_new_file_touching_preferences_is_a_scanner_problem(text, marker):
    path = hakux.PKG + "data/NewStore.kt"
    with pytest.raises(ScanError, match=f"^{path}:4 touches {marker}, and the scanner neither parses it nor lists it as unread$"):
        scan({path: text})


def test_a_new_module_or_source_set_is_a_scanner_problem():
    with pytest.raises(ScanError, match="^android/app/src/play is a source set this scanner names neither as built nor as unbuilt$"):
        scan({"android/app/src/play/java/com/rfandango/haku_x/P.kt": PLAIN})
    with pytest.raises(ScanError, match="^android/core/src/ has no source set at this commit$"):  # a module beside the settings file, not at the root
        scan({"android/settings.gradle.kts": SETTINGS_KTS + 'include(":core")\n', "core/src/main/java/C.kt": PLAIN})


@pytest.mark.parametrize(
    "old, new, problem",
    [
        ("  buildTypes {", '  productFlavors {\n  }\n  buildTypes {', ":13: product flavors, which this scanner doesn't read"),
        ("      isMinifyEnabled = true", '      applicationIdSuffix = ".beta"', ":18: an applicationIdSuffix other than the debug build's"),
        ("      isMinifyEnabled = true", '      versionNameSuffix = "-beta"', ":18: a versionNameSuffix, so versionName isn't the version the app shows"),
        ('    versionName = "1.3.0"', "    versionName = libs.versions.app.get()", ": 0 lines set versionName to a literal, not one"),
        ("    targetSdk = 36", "    targetSdk = compileSdk", ": 0 lines set targetSdk to a literal, not one"),
        ("    minSdk = 28", '    applicationId = "com.rfandango.haku_x2"', ": 2 lines set applicationId to a literal, not one"),
    ],
)
def test_a_build_this_scanner_cant_read_is_a_scanner_problem(old, new, problem):
    with pytest.raises(ScanError) as caught:
        scan(replaced(hakux.GRADLE, old, new))
    assert str(caught.value) == f"{hakux.GRADLE}{problem}"


OPENS = r"opens the preferences file .*, not x1box_prefs\.xml"
OTHERWISE = r"\w+ opens preferences in a way this scanner doesn't read"


@pytest.mark.parametrize("path, after, line", [(hakux.PREFS, "  var uncapped: Boolean\n", 17), (hakux.CORE, "  override fun onResume() {\n", 7)])
@pytest.mark.parametrize("opened, problem", [
    ('getSharedPreferences("other_prefs", Context.MODE_PRIVATE)', OPENS),
    ("getSharedPreferences(AppPrefs.OTHER, Context.MODE_PRIVATE)", OPENS),
    ('getSharedPreferences(\n      "other_prefs", Context.MODE_PRIVATE)', OPENS),
    ("PreferenceManager.getDefaultSharedPreferences(context)", OTHERWISE),
    ("getPreferences(Context.MODE_PRIVATE)", OTHERWISE),
    ('EncryptedSharedPreferences.create(context, "secure", key)', OTHERWISE),
])
def test_a_second_preferences_file_in_a_code_file_is_a_scanner_problem(path, after, line, opened, problem):
    with pytest.raises(ScanError, match=rf"^{path}:{line}: {problem}"):
        scan(replaced(path, after, f"{after}    val other = {opened}\n"))


def test_an_import_of_the_type_is_not_a_second_file():
    changes = replaced(hakux.CORE, "class NativeCoreActivity", "import android.content.SharedPreferences\n\nclass NativeCoreActivity")
    assert len(scan(changes).facts.keys) == 7


def test_a_preferences_file_whose_name_isnt_spelled_out_is_a_scanner_problem():
    with pytest.raises(ScanError, match=rf"^{hakux.PREFS}:4: the preferences file is named by NAME, which isn't a string constant this scanner reads$"):
        scan(replaced(hakux.PREFS, 'NAME = "x1box_prefs"', 'NAME = "x1box_prefs" + "_v2"'))


def test_a_renamed_preferences_file_takes_its_keys_with_it():
    changes = {hakux.PREFS: APP_PREFS_KT.replace('NAME = "x1box_prefs"', 'NAME = "hakux_prefs"'), hakux.CORE: CORE_KT.replace('"x1box_prefs"', '"hakux_prefs"')}
    facts = scan(changes).facts
    assert "hakux_prefs.xml" in facts.places and {key.file for key in facts.keys} == {"hakux_prefs.xml"}
```

- [ ] **Step 3: Watch them fail**

Run: `uv run pytest -q tests/test_scan_hakux.py`
Expected: one collection error, `ImportError: cannot import name 'hakux' from 'reap.scan.apps'`.

- [ ] **Step 4: Implement `src/reap/scan/apps/hakux.py`, and register it**

```python
"""hakuX's scanner: its keys and places, read from hakuX's source with the generic Android readers
(reap.scan.apps.android).

hakuX is a fork of X1 BOX, xemu's Android port, that replaced xemu's core at v1.0.0. It keeps every setting in private
storage, its screens are Compose, not preference XML, and it needs no BIOS, so nothing known of Xemu's storage holds for
it. At the release's commit this reads the settings class and the core's activity for the keys, the setup screen and the
storage helper for the picked games folder, the hard disk and savestate classes for saves and states, the controllers'
default binds, and the Gradle file for the build and the version. The lines below are the facts the places rest on: one
that has gone or changed is a ScanError (docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
from pathlib import Path

from reap.appdata import Alternative, Build, Facts, Input, Key, Mover, Place, Scan, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import android
from reap.scan.apps.android import CodeFile, Layout, Spec, Unread
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/rfandango/hakuX.git"
PACK_ID = "com.rfandango.haku_x"

APP = "android/app/"
GRADLE = APP + "build.gradle.kts"
JAVA = APP + "src/main/java/"
PKG = JAVA + "com/rfandango/haku_x/"
PREFS = PKG + "data/AppPrefs.kt"
CORE = PKG + "NativeCoreActivity.kt"
SETUP = PKG + "ui/setup/SetupScreen.kt"
STORAGE = PKG + "data/Storage.kt"
HDD_STORE = PKG + "data/hdd/HddStore.kt"
XBOX_HDD = PKG + "data/hdd/XboxHdd.kt"
STATES = PKG + "data/SaveStateStore.kt"
CONTROLLERS = PKG + "data/Controllers.kt"

LAYOUT = Layout(settings="android/settings.gradle.kts")
SPEC = Spec(
    code_files=(CodeFile(PREFS), CodeFile(CORE)),
    constants_from=((CORE, "NativeCoreActivity"),),
    secrets=frozenset(),
    built=("main",),
    unbuilt=("debug", "test"),
    markers=("sharedpreferences", "datastore"),  # the two ways an Android app keeps preferences
    unread=(
        Unread(PKG + "data/GameSettings.kt", "per_game_settings: one game's overrides, each key built from the game's ID"),
        Unread(PKG + "data/PreviousVersion.kt", "reads the paths the xemu-based 0.3.x kept in x1box_prefs, to find the disk it left"),
        Unread(PKG + "data/Mods.kt", "reads the old per_game_mods file whole, until mod_choices.json exists"),
        Unread(JAVA + "org/libsdl/app/HIDDeviceManager.java", "hidapi: SDL's own counter of device IDs, keyed by device"),
    ),
    beyond=(
        "controllers.json, the button map of each controller and who plays as whom",
        "overlay_layout.json, the on-screen controls",
        "mod_choices.json, each game's mods and cheats",
        "per_game_settings, one game's overrides",
    ),
)
BEYOND = SPEC.beyond

# Each place's facts: (file, line, what it shows). Each is a whole line of the source, not a part of one, so a line that
# gains a condition or a fallback (`folder ?: File(filesDir, …)`) is a scanner problem. A place's `where` is its first.
ROMS_LINES = (
    (SETUP, "val pickFolder = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri: Uri? ->", "the games folder's picker"),
    (SETUP, "Storage.persistPermission(context, uri)", "the games folder's grant"),
    (STORAGE, "context.contentResolver.takePersistableUriPermission(uri, flags)", "the persisted grant"),
)
SAVES_LINES = (
    (HDD_STORE, 'val udata = child(XboxHdd.folder(root, 1), "UDATA") ?: return emptyList()', "the saves folder"),
    (HDD_STORE, 'val native = File(context.filesDir, "native")', "the native core's folder"),
    (HDD_STORE, 'val root = File(native, "hdd")', "the hard disk's folder"),
    (XBOX_HDD, 'fun folder(root: File, part: Int) = File(root, "Partition$part")', "a partition's folder"),
    (CORE, 'private fun hddDir() = File(filesDir, "native/hdd")', "the hard disk the core runs on"),
)
STATES_LINES = ((STATES, 'private val root = File(context.filesDir, "native/states")', "the savestates' folder"),)
INPUT_LINES = ((CONTROLLERS, "XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),", "the default binds"),)

_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)\s*$")
_VERSION = re.compile(r'^\s*versionName = "([^"]+)"\s*$')
_SUFFIX = re.compile(r'^\s*applicationIdSuffix = "\.debug"\s*$')
_OPENED = re.compile(r"\bgetSharedPreferences\(\s*([^,]+?)\s*,")
_OTHER_WAY = re.compile(r"^(?!\s*import\b).*?(\w*sharedpreferences\w*|\bgetPreferences\()", re.IGNORECASE | re.MULTILINE)


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for com.rfandango.haku_x, as Obtainium picks it, at its tag's commit. The pack is
    cached under var/cache/packs beside the source caches, where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def scan(tree: Tree) -> Scan:
    """The sweep goes first: it checks the build, and it fetches in one go files that the rest then reads."""
    android.sweep(tree, SPEC, {code.path for code in SPEC.code_files}, set(), layout=LAYOUT)
    read = tree.read
    where: dict[str, str] = {}
    build_, version, where["build"], where["version"] = build(read(GRADLE).splitlines())
    places: dict[str, Place] = {}
    prefs = android.named_preferences_file(read, PREFS, places, where)
    for path in (PREFS, CORE):
        only_file(read(path), prefs, path, read)
    keys: list[Key] = []
    android.code_keys(read, SPEC, {"default": prefs}, [], {}, keys, where)
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    places["saves"] = Place("folder", purpose="saves", at=(Alternative("private", "files/native/hdd/Partition1/UDATA"),))
    places["states"] = Place("folder", purpose="states", at=(Alternative("private", "files/native/states"),))
    for name, lines in (("roms", ROMS_LINES), ("saves", SAVES_LINES), ("states", STATES_LINES)):
        where[place_item(name)] = shown(read, lines)
    where["input"] = shown(read, INPUT_LINES)
    return Scan(Facts(build_, version, places, Input("by_keycode", None), tuple(keys)), where)


def shown(read: android.Reader, lines: tuple[tuple[str, str, str], ...]) -> str:
    """Where a fact's first line is, once every one of its lines is there, whole."""
    found: list[str] = []
    for path, line, what in lines:
        number = next((number for number, text in enumerate(read(path).splitlines(), 1) if text.strip() == line), None)
        if number is None:
            raise ScanError(f"{path}: {what} no longer has the line {line!r}")
        found.append(f"{path}:{number}")
    return found[0]


def only_file(text: str, prefs: str, path: str, read: android.Reader) -> None:
    """A code file opens `prefs` and no other preferences file, and by getSharedPreferences alone: code_keys gives each of
    its keys to that one file, so another file's keys, however it is opened, would land in the wrong place."""
    names = {**android.constants(text), **{f"AppPrefs.{name}": value for name, value in android.constants(read(PREFS)).items()}}
    other = _OTHER_WAY.search(_OPENED.sub(lambda match: "\n" * match[0].count("\n"), text))
    if other:
        number = other.string.count("\n", 0, other.start(1)) + 1
        raise ScanError(f"{path}:{number}: {other[1].rstrip('(')} opens preferences in a way this scanner doesn't read")
    for match in _OPENED.finditer(text):  # over the whole text: a call may run over several lines
        name = match[1]
        opened = name.strip('"') if name.startswith('"') else names.get(name)
        if f"{opened}.xml" != prefs:
            number = text.count("\n", 0, match.start()) + 1
            raise ScanError(f"{path}:{number}: opens the preferences file {name}, not {prefs}, and this scanner reads every key here as {prefs}'s")


def build(gradle: list[str]) -> tuple[Build, str, str, str]:
    """The build, the version name, and where each is: literals of the app's one Gradle file. hakuX has no product
    flavor, and only the debug build adds to the package, so a flavor or another suffix is a scanner problem: the
    released package or its source sets would no longer be the ones read here."""
    for number, line in enumerate(gradle, 1):
        if "productFlavors" in line:
            raise ScanError(f"{GRADLE}:{number}: product flavors, which this scanner doesn't read")
        if "applicationIdSuffix" in line and not _SUFFIX.match(line):
            raise ScanError(f"{GRADLE}:{number}: an applicationIdSuffix other than the debug build's")
        if "versionNameSuffix" in line:
            raise ScanError(f"{GRADLE}:{number}: a versionNameSuffix, so versionName isn't the version the app shows")
    package, package_line = one(gradle, _APP_ID, "applicationId")
    target, _ = one(gradle, _TARGET, "targetSdk")
    version, version_line = one(gradle, _VERSION, "versionName")
    return Build(package, None, int(target)), version, f"{GRADLE}:{package_line}", f"{GRADLE}:{version_line}"


def one(gradle: list[str], pattern: re.Pattern[str], what: str) -> tuple[str, int]:
    """The one line that sets `what` to a literal: its value and its number."""
    found = [(match[1], number) for number, line in enumerate(gradle, 1) if (match := pattern.match(line))]
    if len(found) != 1:
        raise ScanError(f"{GRADLE}: {len(found)} lines set {what} to a literal, not one")
    return found[0]
```

```diff
diff --git i/src/reap/scan/apps/__init__.py w/src/reap/scan/apps/__init__.py
index 0b8c940..0784995 100644
--- i/src/reap/scan/apps/__init__.py
+++ w/src/reap/scan/apps/__init__.py
@@ -6,6 +6,6 @@ lists the commit's files; and `BEYOND`, the storage it knows it leaves alone. A
 line behind every item, for the report; the stored scan keeps none of it.
 """
 
-from reap.scan.apps import esde, melonds, ppsspp, retroarch, watermelonds
+from reap.scan.apps import esde, hakux, melonds, ppsspp, retroarch, watermelonds
 
-SCANNERS = {"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds}
+SCANNERS = {"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds, "hakux": hakux}
```

- [ ] **Step 5: Watch them pass**

Run: `uv run pytest -q tests/test_scan_hakux.py tests/test_scan_apps.py tests/test_architecture.py tests/test_docs_terms.py`
Expected: all pass, 42 of them hakuX's.

- [ ] **Step 6: Both suites, then commit**

Expected: B + 48 passed, 1 skipped, on each.

```bash
git add src/reap/scan/apps/hakux.py src/reap/scan/apps/__init__.py tests/test_scan_hakux.py docs/topics/scanning.md
git commit -m "hakuX's scanner: 35 private keys, the picked games folder, saves and states"
```

---

### Task 3: hakuX's stored scan and mapping

**Files:**
- Create: `src/reap/data/apps/hakux.yaml` (by hand), `src/reap/data/apps/hakux.scan.json` (by `accept`)
- Modify: `docs/topics/devices.md`
- Test: `tests/test_settings_step.py`

**Interfaces:**
- Consumes: `SCANNERS["hakux"]` from Task 2; the catalog's `hakux` app and `microsoft_xbox`'s default emulator.
- Produces: nothing later tasks use. The Dolphin step thread's rule will read this stored scan's `roms` place.

- [ ] **Step 1: The docs, first**

```diff
diff --git i/docs/topics/devices.md w/docs/topics/devices.md
index 8c09159..3fe8548 100644
--- i/docs/topics/devices.md
+++ w/docs/topics/devices.md
@@ -156,6 +156,12 @@ ES-DE's gamelists, on the Nova.
 | 16 | An app saves over a file reap created in shared storage | With RetroArch's data folder in shared storage (path access) and ES-DE's data folder picked there, let `reap apply` create a core override (`config/Snes9x/Snes9x.cfg`) and a system's gamelist (`gamelists/<system>/gamelist.xml`) the way it creates them ([writing.md](writing.md#the-file-route)), so each is the adb shell user's. Then save a core override from RetroArch's menu and change that system's emulator in ES-DE's menu, and read each file back: its time changes and the app's change is in it. Check 13 asked the same of a file that was already there, in `Android/data`. | Creating a file with `cp` leaves the app unable to save its own: the step needs another way to create one, such as asking you to save it once in the app first. |
 | 17 | RetroArch reads an override at the stored `library_name` | With `cores.snes9x.settings.controls.layout: nintendo`, `reap apply` creates `config/Snes9x/Snes9x.cfg`. Load an SNES game and check A is on the east button, then a game on another core and check it isn't ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)). | The folder RetroArch reads isn't the stored `library_name`, or the override isn't read: the core's `Spec` or RetroArch's place facts are fixed from the source, and accepted again ([scanning.md](scanning.md#cores)). |
 | 18 | ES-DE accepts a gamelist reap created | Enable a system whose wanted emulator isn't ES-DE's default (`sony_playstation` on DuckStation), let `reap apply` create its gamelist, and start ES-DE: no `<INVALID>` dialog at start, and the system's alternative-emulator menu shows the label reap wrote ([writing.md](writing.md#a-frontends-emulator-for-each-system)). | The form reap creates ([writing.md](writing.md#encoders-and-formats)) or the label rule is wrong, and is fixed from ES-DE's source. |
+| 40 | ES-DE starts a game in hakuX when hakuX's games folder is the system's own | In hakuX, pick `ROMs/xbox` and start an Xbox game from ES-DE. Then pick `ROMs` in its place and start the game again. | Expected: it starts with `ROMs/xbox` and not with `ROMs`, as ES-DE's guide says of apps that use Android's folder picker. If it starts with both, hakuX's pick can be either. If it starts with neither, the launch needs something the source didn't show, and Xbox isn't ready on hakuX. |
+| 41 | hakuX's picked folder shows in Android's grant table | After picking `ROMs/xbox`, look for its tree URI under hakuX's uid in `dumpsys activity permissions`, and run `reap plan` again: it lists no pick for hakuX. | The `roms` place isn't `kept: grant`: its stored scan says where the pick is kept instead ([scanning.md](scanning.md#places)). |
+| 42 | hakuX's own button map follows position on the RP5 | In the Xbox arrangement, with nothing changed: Settings > Physical controllers > the pad > Test, then press the south button. It shows A. | The by-hand line for `controls.layout` in hakuX's mapping says what to change on the RP5 too. |
+| 43 | hakuX's first start asks only for the games folder | Start hakuX on a device it has never run on. One setup screen asks for the folder; at most one dialog follows, recommending a Turnip GPU driver, and can be dismissed. | The mapping's `first_run` is corrected. |
+| 44 | A launch from ES-DE before hakuX's setup opens the setup | Start an Xbox game from ES-DE before picking a games folder in hakuX. | None needed: `plan` lists the pick either way. The answer goes into what `plan` says about the first run. |
+| 45 | The Back button opens hakuX's menu | In a game, press Back on the RP5. | Leaving a game and saving a state then need another way in, and hakuX's row in [scanning.md](scanning.md#starting-facts) is corrected. |
 
 ### Results
 
```

- [ ] **Step 2: Write the failing tests**

```diff
diff --git i/tests/test_settings_step.py w/tests/test_settings_step.py
index be19314..ceb0948 100644
--- i/tests/test_settings_step.py
+++ w/tests/test_settings_step.py
@@ -720,6 +720,50 @@ def test_an_instruction_the_plan_didnt_list_is_reported_not_listed(tmp_path):
     assert not [c for c in b.dev.commands if c.startswith("mkdir -p ")] and list(b.run.state.listed("melonds")) == ["controls.layout"]
 
 
+HAKUX = "com.rfandango.haku_x"
+XBOX = "systems: {microsoft_xbox: {enabled: true}}\napps: {hakux: {settings: {folders: {roms: ROMs/xbox}, controls: {layout: %s}}}}\n"
+
+
+@pytest.mark.parametrize("layout, faces", [
+    ("xbox", "A on the south button, B east, X west, Y north"), ("nintendo", "A on the east button, B south, X north, Y west"),
+])
+def test_hakux_is_one_line_by_hand_and_one_pick(tmp_path, layout, faces):
+    dev = nova_device()
+    dev.switch = "1"
+    install(dev, HAKUX, 36, "1.3.0", uid=10140)
+    b = bench(tmp_path, dev, [planned(tmp_path, "hakux", HAKUX, target_sdk=36, permissions=())], config=XBOX % layout)
+    plan = b.step.plan(b.run, b.earlier)
+    where = "Settings > Physical controllers > your controller; tap Swap A/B and X/Y if it isn't already"
+    assert plan.lines == [
+        f"  {'by hand':<16} {'hakux':<14} controls.layout: {where} = {faces}",
+        f"  {'pick':<16} {'hakux':<14} pick /storage/emulated/0/ROMs/xbox as hakux's roms folder",
+    ]
+    assert plan.notes == [
+        "hakux: no hotkey keys", "hakux keeps its saves in a folder reap can't see", "hakux keeps its states in a folder reap can't see",
+    ]
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert len(outcomes) == 2 and all(o.ok and o.pending for o in outcomes)
+    assert "mkdir -p /storage/emulated/0/ROMs/xbox" in dev.commands and dev.reads == []  # nothing of hakuX's is read or written
+    assert not [c for c in dev.commands if c.startswith(("am force-stop ", "monkey -p "))]  # and it isn't closed or launched
+    assert b.step.plan(b.run, b.earlier).lines == []
+
+
+def test_hakux_with_its_folder_picked_lists_no_pick(tmp_path):
+    dev = nova_device()
+    dev.switch = "1"
+    install(dev, HAKUX, 36, "1.3.0", uid=10140)
+    dev.remote_dirs.add(f"{STORAGE}/ROMs/xbox")
+    dev.grant_table = (  # the folder, and a game started from hakuX's library, whose own grant names no folder
+        f"  * UID 10140 holds:\n    UriPermission{{1 {TREE}primary%3AROMs%2Fxbox [user 0]}}\n"
+        f"    UriPermission{{2 {TREE}primary%3AROMs%2Fxbox/document/primary%3AROMs%2Fxbox%2FGame.iso [user 0]}}\n"
+    )
+    b = bench(tmp_path, dev, [planned(tmp_path, "hakux", HAKUX, target_sdk=36, permissions=())], config=XBOX % "xbox")
+    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == ["by"]
+    dev.grant_table = dev.grant_table.splitlines(True)[0] + dev.grant_table.splitlines(True)[2]  # the game's grant alone
+    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == ["by", "pick"]
+    assert Apps().mapping("hakux").first_run.asks == "pick"
+
+
 def test_a_by_hand_mapping_lists_every_setting_with_where(tmp_path):
     dev = nova_device()
     dev.switch = "1"
```

- [ ] **Step 3: Watch them fail**

Run: `uv run pytest -q tests/test_settings_step.py -k hakux`
Expected: 3 failed. With no mapping, `plan` gives one note, `hakux: reap has no facts about its settings`, and no lines.

- [ ] **Step 4: Write the mapping**

`src/reap/data/apps/hakux.yaml`. `accept` replaces the `reviewed` line, which has to be there for it to replace.

```yaml
# hakux's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "none", "commit": "none", "version": "none"}
first_run: {asks: pick, checked_on: "1.3.0"}
settings:
  controls.layout:      {route: by_hand, where: "Settings > Physical controllers > your controller; tap Swap A/B and X/Y if it isn't already",
                         values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "A on the east button, B south, X north, Y west"}}
```

- [ ] **Step 5: Scan the real source, and accept it**

Run: `uv run reap-scan apps scan hakux`
Expected: `hakux v1.3.0 (a90f01e) against no stored scan`, then `No stored scan yet: 35 keys in 4 places. Accept to
store them.`

Run: `uv run reap-scan apps accept hakux`, then `uv run reap-scan apps scan hakux --reviewed`
Expected: `hakux: accepted v1.3.0 (a90f01e): 35 keys in 4 places`, then `hakux v1.3.0: reproduces the stored scan`.

Run: `shasum -a 256 src/reap/data/apps/hakux.scan.json`
Expected: `4ef9be4ded156f929e96a8d8eee7d04cd2d6c9f4925810b14aa52be296a11878`, the scan this plan's code gave.

If hakuX has released since, the pack's rule picks the newer release. Then: read the report's differences against the
35 keys in the research file (D.1), accept the newer release, set `first_run.checked_on` to its version only after
reading its `SetupScreen.kt`, use its version in the tests, and say so in the task file.

- [ ] **Step 6: Watch the tests pass**

Run: `uv run pytest -q tests/test_settings_step.py -k hakux`, then `uv run pytest -q tests/test_appdata.py`
Expected: 3 passed; then all pass. `test_every_shipped_stored_scan_and_mapping_loads` finds hakuX by itself.

- [ ] **Step 7: Both suites, then commit**

Expected: B + 51 passed, 1 skipped, on each.

```bash
git add src/reap/data/apps/hakux.scan.json src/reap/data/apps/hakux.yaml tests/test_settings_step.py docs/topics/devices.md
git commit -m "hakuX's stored scan at v1.3.0 and its mapping: the button layout by hand, the games folder picked"
```

---

## After the tasks

- Read the changed files end to end, and write the summary CLAUDE.md asks for (naming, structure, leftovers, goal) into
  the run's task file.
- One review of the whole branch by a fresh Opus 5.5 subagent, given the diff and the design, not this thread's view.
- Check that "For the merge" in `tasks/2026-12-22-hakux-research.md` still matches what was built.
- Report to the orchestrator. The merge is its step, on the user's word. Device checks 40 to 45 are the RP5 run's.

## What the scanner doesn't see

The pre-flight changed copies of hakuX's real files in 72 ways a release might. With the code above, 36 are scanner
problems, 20 show as a New, Gone or Changed key, and 16 give the same scan. Of those 16, 7 are rewrites that change
nothing. The other 9 are the limits:
- **known already** (`docs/topics/scanning.md`, "What that buys and what it doesn't"; the backlog's line on receiver-less
  getters): a key read inside `with(sp) { … }`, one read through `AppPrefs`' store if it were made public, settings
  moved to a JSON file, and a change inside an unread file;
- **specific to hakuX:** a new folder pick for saves added beside today's fixed folder; default buttons chosen by the
  pad's name before its keycodes;
- **the build:** a flavor in a second Gradle file (`apply(from = …)`), and source added with `java.srcDir(…)`;
- **a default that differs** between the settings class and the core's activity: the settings class's is taken.

Two kinds among the 20 are wrong keys rather than missing ones: a `Bundle`'s keys in the core's activity, and a
commented-out getter. They are New in the report, with their line. The build and the `Bundle` cases are on the backlog.

## Found while planning

`apps.<app>.raw` is checked and shown, and never written, for any app. Nothing in `src/reap/settings/` reads it. The
example in `docs/topics/settings.md`, RetroArch's `quit_press_twice: false`, passes validation and `plan` never lists
it. `docs/spec.md`'s "Not built yet" list doesn't say so. For hakuX it means a raw key such as `show_fps: false` is
accepted and nothing tells you to set it by hand. It isn't this plan's to fix; it is on the backlog.

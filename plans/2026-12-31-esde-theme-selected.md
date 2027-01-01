# ES-DE's theme, selected (piece 3). Implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task by task.

**Status:** built on 2026-12-31 as written. The review's fixes came after, in a commit of their own (`tasks/2026-12-31-esde-theme-selected.md`), so
the blocks below are not the last word on `themes.py`, `theme.py`, the scanner and their tests.

**Goal:** `apps.esde.theme` chooses the theme ES-DE uses and its five looks, for a theme that is on the handheld.

**Architecture:** ES-DE's scanner stores where its themes are and what its source says of them. One reader of a theme's
`capabilities.xml`, in `reap.appdata`, serves the scanner and the settings step. The mapping's `theme` block names the keys, the
folders and the by-hand line, so no code names ES-DE. The settings step finds the theme on the device, checks each choice against
what it declares, and hands its keys to the file route; a theme that isn't there is an instruction, and its keys are held back.

**Tech stack:** Python 3.11+, PyYAML, pytest. No new dependency.

**Spec:** `plans/2026-12-31-esde-settings-design.md` ("The theme", "The theme (pieces 3, 5, 6)", "A new device", "File shapes", row 3);
`docs/topics/settings.md#es-des-theme`, `writing.md#a-frontends-theme` and `scanning.md#themes`, written first;
`tasks/2026-12-31-esde-theme-selected.md` for the choices the design leaves open.

## Global constraints

- Python 3.11 and 3.13 both. Python 3.11 takes no backslash and no repeated quote inside an f-string's braces.
- Imports only from a lower layer (`tests/test_architecture.py`).
- Tests use the simulated device and made-up theme folders only. No golden or expected-output files.
- No app is named in code outside its scanner: the keys, folders and words are the mapping's and the stored scan's.
- `format` stays 5 in the stored scans, and no other app's stored scan changes.
- Commits: subject line only, no body, no trailers. Never push, merge or rebase.
- Not in this piece: a change made in ES-DE being left (4), a theme copied from the computer (5) or fetched (6), ES-DE's menus (7).

## Review focus

- A theme folder that ES-DE takes for no theme: a name it passes over, or a folder with no `capabilities.xml` (a download cut short). Its
  name must never be written (`test_the_form_of_a_configs_line`, `test_a_theme_that_isnt_there_is_yours_to_get_on_every_run_…`).
- `aspect_ratio: 16:9` without quotes, which YAML reads as 969: the error says to quote it
  (`test_a_theme_is_a_name_and_its_choices_for_an_app_that_takes_one`).
- A `capabilities.xml` ES-DE reads and Python's parser doesn't: `--` in a comment, a bare `&`, a comment before the XML declaration
  (`test_a_theme_declares_its_choices`); and an empty one, which is a theme with no choices
  (`test_a_file_with_nothing_in_it_is_a_theme_with_no_choices`).
- The theme there at `plan` and gone at `apply`, or the other way round: nothing `plan` didn't list is written
  (`test_a_theme_gone_between_plan_and_apply_isnt_written`, `test_a_theme_that_comes_between_plan_and_apply_waits_for_a_plan_that_shows_it`).
- A profile that names another theme: the first theme's variant doesn't follow it
  (`test_a_tier_that_names_another_theme_starts_its_choices_afresh`).

## The backlog's lines on these files

The pre-flight's report is in `tasks/2026-12-31-esde-theme-selected.md`, with the lines of `tasks/backlog.md` that touch these files.

## How to read the code blocks

Each task's code is one diff against the branch as the task before left it, tests included. `git apply` takes a block as it is: copy
it from this file with a script, not by hand.

### Task 1: a theme's facts, and the reader of `capabilities.xml`

**Files:** create `src/reap/appdata/themes.py`, `tests/test_appdata_themes.py`; modify `src/reap/appdata/__init__.py`,
`src/reap/appdata/scan.py`, `src/reap/scan/compare.py`, `tests/test_scan_compare.py`

**Produces,** all from `reap.appdata`: `THEME_CHOICES`; `ThemeChoice(name, selectable)`; `Theme(variants, color_schemes, font_sizes,
aspect_ratios, transitions, suppressed_transitions)` with `takes(choice, words) -> tuple[str, ...]` and `holds_back(choice, name)
-> bool`; `ThemeWords(own_transitions, view_changes, font_sizes, aspect_ratios)`; `Themes(fallback, passed_over, words, list_, bundled)`; `read_capabilities(text, words) -> Theme`, which raises
`UnreadableTheme`; `theme_line(themes, key, value) -> str | None`; `theme_item(name) -> str`; `Facts.themes: Themes | None`

- [x] **Step 1:** apply the block's `tests/` files. `uv run --isolated --python 3.13 pytest -q tests/test_appdata_themes.py tests/test_scan_compare.py`
  fails to import the new names.
- [x] **Step 2:** apply the rest. The same command passes.
- [x] **Step 3:** both suites pass, then commit: `A stored scan can hold a frontend's themes, and reap reads what a theme declares`

`````diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 97f16e0..06294d8 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -10,6 +10,7 @@
 - `coremap`: a core's mapping, data/cores/<core>.yaml, and its check against the core's options and the settings list;
 - `shaders`: an app's shader facts, data/shaders/<app>.json, and a preset as RetroArch loads it;
 - `presets`: a shader preset file on a device, by what RetroArch would load from it;
+- `themes`: what a frontend's stored scan says of its themes, and what one theme declares;
 - `apps`: Apps, which loads each of an app's files once;
 - `common`: what those share.
 
@@ -120,6 +121,7 @@ from reap.appdata.scan import (
     spelled,
     system_item,
     system_json,
+    theme_item,
     written_copies,
     you_pick,
 )
@@ -166,3 +168,4 @@ from reap.appdata.shaders import (
     save_shaders,
     shader_path,
 )
+from reap.appdata.themes import THEME_CHOICES, Theme, ThemeChoice, Themes, ThemeWords, UnreadableTheme, read_capabilities, theme_json, theme_line, themes_json
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index 19c16e5..a4a4ccf 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -19,6 +19,7 @@ from typing import Any
 
 from reap.appdata.common import _QUOTE_IT, _check, _drop_none, _json, _lines, _path, _write_atomic, text
 from reap.appdata.native import Native, native_from, native_json
+from reap.appdata.themes import Themes, dump_themes, themes_from
 from reap.errors import ConfigError
 
 FORMAT = 5
@@ -360,9 +361,14 @@ def system_item(name: str) -> str:
     return f"system {name}"
 
 
+def theme_item(name: str) -> str:
+    """The `where` entry of a theme in the source."""
+    return f"theme {name}"
+
+
 @dataclass(frozen=True)
 class Facts:
-    """What a scan finds and what the stored scan keeps: the same fields."""
+    """What a scan finds and what the stored scan keeps: the same fields. `themes` is for a frontend that has them."""
 
     build: Build
     version: str
@@ -371,6 +377,7 @@ class Facts:
     keys: tuple[Key, ...]
     systems: dict[str, System] | None = None
     native: Native | None = None
+    themes: Themes | None = None
 
     def __post_init__(self) -> None:
         object.__setattr__(self, "keys", tuple(sorted(self.keys, key=lambda k: (k.file, k.key))))
@@ -572,6 +579,7 @@ def dump_stored(stored: StoredScan) -> str:
         f'  "input": {_json(input)},',
         f'  "native": {_json(native_json(facts.native))},',
         *systems,
+        *(dump_themes(facts.themes) if facts.themes is not None else []),
         '  "keys": [',
         *_lines(keys),
         "  ]",
@@ -669,6 +677,7 @@ def load_stored(apps_dir: Path, app: str) -> StoredScan | None:
             tuple(_key_from(k) for k in data["keys"]),
             {name: _system_from(system) for name, system in data["systems"].items()} if data["systems"] is not None else None,
             native_from(data["native"], "native"),
+            themes_from(data["themes"]) if "themes" in data else None,
         )
         stored = StoredScan(data["app"], Source(**data["source"]), facts)
     except ConfigError:
diff --git a/src/reap/appdata/themes.py b/src/reap/appdata/themes.py
new file mode 100644
index 0000000..7165503
--- /dev/null
+++ b/src/reap/appdata/themes.py
@@ -0,0 +1,236 @@
+"""A frontend's themes (docs/topics/scanning.md#themes): what its stored scan says of them, what one theme declares in its
+`capabilities.xml`, and the form of a config's `apps.<app>.theme`.
+
+One reader serves both the scanner, for the themes in the frontend's source, and the settings step, for one on a device. It
+takes the file as the frontend's own parser does, which is more forgiving than Python's."""
+
+from __future__ import annotations
+
+import re
+import xml.etree.ElementTree as ET
+from dataclasses import dataclass
+from fnmatch import fnmatchcase
+from typing import Any
+
+from reap.appdata.common import _QUOTE_IT, _built, _json, _lines, _record, _text_field
+
+THEME_CHOICES = ("variant", "color_scheme", "font_size", "aspect_ratio", "transitions")  # of a theme, each by its name in a config
+AUTOMATIC = "automatic"  # the frontend's word for working a choice out itself
+_TAKES_AUTOMATIC = ("aspect_ratio", "transitions")
+_WORDS = ("own_transitions", "view_changes", "font_sizes", "aspect_ratios")
+_EVERY_VARIANT = "all"  # the name a theme's files give every variant at once, so no variant has it
+
+_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
+_DECLARATION = re.compile(r"\s*<\?xml.*?\?>", re.DOTALL)
+_BARE_AMPERSAND = re.compile(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9A-Fa-f]+);)")
+
+
+class UnreadableTheme(ValueError):
+    """A theme's `capabilities.xml` that says nothing reap can go by, with why."""
+
+
+@dataclass(frozen=True)
+class ThemeChoice:
+    """A variant or a transition profile: its name, and whether a person may choose it. The frontend goes to one that isn't
+    `selectable` by itself, as for a game with no media."""
+
+    name: str
+    selectable: bool = True
+
+    def __post_init__(self) -> None:
+        _text_field("name", self.name)
+        if not isinstance(self.selectable, bool):
+            raise ValueError(f"selectable is true or false, not {self.selectable!r}")
+
+
+def _names(field: str, names: Any) -> tuple[str, ...]:
+    got = tuple(names)
+    if not all(isinstance(name, str) and name for name in got) or len(set(got)) != len(got):
+        raise ValueError(f"{field} is a list of names, none twice, not {list(got)!r}")
+    return got
+
+
+@dataclass(frozen=True)
+class ThemeWords:
+    """The names a frontend knows in a theme's `capabilities.xml`, whatever theme it is: the transitions that are its own, the
+    `view_changes` a transition profile animates, and the font sizes and aspect ratios. It passes over any other there."""
+
+    own_transitions: tuple[str, ...]
+    view_changes: tuple[str, ...]
+    font_sizes: tuple[str, ...]
+    aspect_ratios: tuple[str, ...]
+
+    def __post_init__(self) -> None:
+        for field in _WORDS:
+            names = _names(field, getattr(self, field))
+            if not names:
+                raise ValueError(f"{field} lists at least one name")
+            object.__setattr__(self, field, names)
+
+
+@dataclass(frozen=True)
+class Theme:
+    """What one theme declares. `suppressed_transitions` are those of the frontend's own it switches off."""
+
+    variants: tuple[ThemeChoice, ...] = ()
+    color_schemes: tuple[str, ...] = ()
+    font_sizes: tuple[str, ...] = ()
+    aspect_ratios: tuple[str, ...] = ()
+    transitions: tuple[ThemeChoice, ...] = ()
+    suppressed_transitions: tuple[str, ...] = ()
+
+    def __post_init__(self) -> None:
+        for field in ("color_schemes", "font_sizes", "aspect_ratios", "suppressed_transitions"):
+            object.__setattr__(self, field, _names(field, getattr(self, field)))
+        for field in ("variants", "transitions"):
+            object.__setattr__(self, field, tuple(getattr(self, field)))
+            _names(field, (each.name for each in getattr(self, field)))
+
+    def takes(self, choice: str, words: ThemeWords) -> tuple[str, ...]:
+        """The names a person may give one of THEME_CHOICES."""
+        automatic = (AUTOMATIC,) if choice in _TAKES_AUTOMATIC else ()
+        if choice == "transitions":
+            own = tuple(name for name in words.own_transitions if name not in self.suppressed_transitions)
+            return automatic + tuple(each.name for each in self.transitions if each.selectable) + own
+        if choice == "variant":
+            return tuple(each.name for each in self.variants if each.selectable)
+        names = {"color_scheme": self.color_schemes, "font_size": self.font_sizes, "aspect_ratio": self.aspect_ratios}[choice]
+        return automatic + names
+
+    def holds_back(self, choice: str, name: str) -> bool:
+        """Whether the theme has `name` for `choice` and marks it as not selectable."""
+        listed = {"variant": self.variants, "transitions": self.transitions}.get(choice, ())
+        return any(each.name == name and not each.selectable for each in listed)
+
+
+@dataclass(frozen=True)
+class Themes:
+    """What a frontend's source says of its themes: the one it `fallback`s to, and saves, when the one it is set to isn't there;
+    the folder names `passed_over` as no theme, `*` standing for any text; the `words` it knows in a theme's file; the address of
+    its theme `list_`; and each theme in the source, by its folder's name."""
+
+    fallback: str
+    passed_over: tuple[str, ...]
+    words: ThemeWords
+    list_: str
+    bundled: dict[str, Theme]
+
+    def __post_init__(self) -> None:
+        _text_field("fallback", self.fallback)
+        _text_field("list", self.list_)
+        object.__setattr__(self, "passed_over", _names("passed_over", self.passed_over))
+        if self.fallback not in self.bundled:
+            raise ValueError(f"fallback {self.fallback} isn't one of the themes in bundled")
+
+    def passes_over(self, name: str) -> bool:
+        """Whether the frontend takes a folder of this name for no theme, in any case."""
+        return any(fnmatchcase(name.casefold(), pattern.casefold()) for pattern in self.passed_over)
+
+
+# --- the JSON forms ------------------------------------------------------------------------------------
+
+_THEME_FIELDS = ("variants", "color_schemes", "font_sizes", "aspect_ratios", "transitions", "suppressed_transitions")
+_THEMES_FIELDS = ("fallback", "passed_over", *_WORDS, "list", "bundled")
+
+
+def theme_json(theme: Theme) -> dict[str, Any]:
+    def form(field: str) -> list[Any]:
+        value = getattr(theme, field)
+        return [{"name": each.name, "selectable": each.selectable} for each in value] if field in ("variants", "transitions") else list(value)
+
+    return {field: form(field) for field in _THEME_FIELDS}
+
+
+def themes_json(themes: Themes) -> dict[str, Any]:
+    """Every field but `bundled`, whose themes the stored scan lists one per line."""
+    words = {field: list(getattr(themes.words, field)) for field in _WORDS}
+    return {"fallback": themes.fallback, "passed_over": list(themes.passed_over), **words, "list": themes.list_}
+
+
+def dump_themes(themes: Themes) -> list[str]:
+    """The stored scan's lines for its `themes`: a field per line, and each theme in the source on its own."""
+    fields = [f"    {_json(name)}: {_json(value)}," for name, value in themes_json(themes).items()]
+    bundled = [f"{_json(name)}: {_json(theme_json(theme))}" for name, theme in sorted(themes.bundled.items())]
+    return ['  "themes": {', *fields, '    "bundled": {', *_lines(bundled, "      "), "    }", "  },"]
+
+
+def _theme_from(data: Any, path: str) -> Theme:
+    _record(data, path, _THEME_FIELDS)
+    choices = {
+        field: tuple(ThemeChoice(**_record(each, f"{path}.{field}", ("name", "selectable"))) for each in data[field]) for field in ("variants", "transitions")
+    }
+    return _built(path, Theme, **{**data, **choices})
+
+
+def themes_from(data: Any) -> Themes:
+    _record(data, "themes", _THEMES_FIELDS)
+    bundled = {name: _theme_from(theme, f"themes.bundled.{name}") for name, theme in data["bundled"].items()}
+    words = _built("themes", ThemeWords, *(data[field] for field in _WORDS))
+    return _built("themes", Themes, data["fallback"], data["passed_over"], words, data["list"], bundled)
+
+
+# --- capabilities.xml ----------------------------------------------------------------------------------
+
+
+def _selectable(entry: ET.Element) -> bool:
+    """As the frontend reads `<selectable>`: by its first character, and true where there is none."""
+    return (entry.findtext("selectable") or "")[:1] not in tuple("0fFnN")
+
+
+def _once(names: list[str]) -> tuple[str, ...]:
+    return tuple(dict.fromkeys(name for name in names if name))
+
+
+def _choices(entries: list[ET.Element], but: tuple[str, ...]) -> tuple[ThemeChoice, ...]:
+    """Each named entry once, the first of a name, but for the names in `but`."""
+    got: dict[str, ThemeChoice] = {}
+    for entry in entries:
+        name = entry.get("name") or ""
+        if name and name not in but:
+            got.setdefault(name, ThemeChoice(name, _selectable(entry)))
+    return tuple(got.values())
+
+
+def read_capabilities(text: str, words: ThemeWords) -> Theme:
+    """What a theme declares, from its `capabilities.xml`, without what the frontend passes over there: an entry with no name, a
+    second one of a name, a variant called `all`, a font size or an aspect ratio it doesn't know, and a transition profile that has
+    the name of one of its own or animates none of its view changes. A file with nothing in it is a theme with no choices.
+    UnreadableTheme for one the frontend could read nothing from."""
+    plain = _BARE_AMPERSAND.sub("&amp;", _COMMENT.sub("", text)).strip()  # a `--` in a comment and a bare `&` are fine to the frontend
+    if not _DECLARATION.sub("", plain).strip():
+        return Theme()
+    try:
+        root = ET.fromstring(plain)
+    except (ET.ParseError, ValueError) as exc:
+        raise UnreadableTheme(f"not well-formed XML ({exc})") from exc
+    if root.tag != "themeCapabilities":
+        raise UnreadableTheme(f"its root is {root.tag}, not themeCapabilities")
+
+    def texts(tag: str, known: tuple[str, ...]) -> tuple[str, ...]:
+        return _once([entry.text for entry in root.findall(tag) if entry.text in known])
+
+    changing = [entry for entry in root.findall("transitions") if any(entry.findtext(change) for change in words.view_changes)]
+    suppressed = [entry.text or "" for entry in root.findall("suppressTransitionProfiles/entry")]
+    return Theme(
+        variants=_choices(root.findall("variant"), (_EVERY_VARIANT,)),
+        color_schemes=_once([entry.get("name") or "" for entry in root.findall("colorScheme")]),
+        font_sizes=texts("fontSize", words.font_sizes),
+        aspect_ratios=texts("aspectRatio", words.aspect_ratios),
+        transitions=_choices(changing, words.own_transitions),
+        suppressed_transitions=tuple(name for name in words.own_transitions if name in suppressed),
+    )
+
+
+# --- a config's `theme` block --------------------------------------------------------------------------
+
+
+def theme_line(themes: Themes, key: str, value: Any) -> str | None:
+    """What is wrong with one line of a config's `apps.<app>.theme` by its form, or None: each is text, and the theme's name is a
+    folder's that the frontend takes for a theme. Whether the theme has a choice is for the theme on the device to say."""
+    if not isinstance(value, str) or not value:
+        return f"expected text, not {value!r}{_QUOTE_IT if isinstance(value, (bool, int, float)) else ''}"
+    if key != "name":
+        return None
+    if "/" in value or value in (".", "..") or value != value.strip() or not value.isprintable():
+        return f"expected the name of the theme's folder, such as {themes.fallback}, not a path"
+    return "a folder of this name is passed over, so no theme can have it" if themes.passes_over(value) else None
diff --git a/src/reap/scan/compare.py b/src/reap/scan/compare.py
index 9ba027e..8e6bc56 100644
--- a/src/reap/scan/compare.py
+++ b/src/reap/scan/compare.py
@@ -7,7 +7,10 @@ import json
 from dataclasses import dataclass, field
 from typing import Any
 
-from reap.appdata import Input, Native, Place, Scan, Key, StoredScan, dump_stored, input_json, place_item, place_json, key_item, key_json, system_item, system_json
+from reap.appdata import (
+    Input, Key, Native, Place, Scan, StoredScan, Themes, dump_stored, input_json, key_item, key_json, place_item, place_json, system_item,
+    system_json, theme_item, theme_json, themes_json,
+)
 
 
 @dataclass
@@ -104,6 +107,20 @@ def native_diff(before: Native | None, after: Native | None) -> str:
     )
 
 
+def _compare_themes(report: Report, before: Themes | None, after: Themes | None, scan: Scan, was: str) -> None:
+    """What the source says of the frontend's themes, a line for each field, and each theme in it New, Gone or Changed."""
+    old, new = themes_json(before) if before else {}, themes_json(after) if after else {}
+    if diff := ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in {**old, **new} if old.get(name) != new.get(name)):
+        report.changed.append(f"themes: {diff}{_at(scan, 'themes')}")
+    old_themes, new_themes = before.bundled if before else {}, after.bundled if after else {}
+    report.new += [f"{theme_item(name)}{_at(scan, theme_item(name))}" for name in sorted(new_themes.keys() - old_themes.keys())]
+    report.gone += [f"{theme_item(name)} {was}" for name in sorted(old_themes.keys() - new_themes.keys())]
+    for name in sorted(old_themes.keys() & new_themes.keys()):
+        one, other = theme_json(old_themes[name]), theme_json(new_themes[name])
+        if diff := ", ".join(f"{field} {_json(one[field])} -> {_json(other[field])}" for field in one if one[field] != other[field]):
+            report.changed.append(f"{theme_item(name)}: {diff}{_at(scan, theme_item(name))}")
+
+
 def compare(
     app: str, release: str, commit: str, stored: StoredScan | None, scan: Scan, uses: set[tuple[str, tuple[str, ...]]],
     shows: set[tuple[str, tuple[str, ...]]] | frozenset[tuple[str, tuple[str, ...]]] = frozenset(),
@@ -154,6 +171,7 @@ def compare(
         before, after = system_json(old_systems[name]), system_json(new_systems[name])
         if before != after:
             report.changed.append(f"{system_item(name)}: {_json(before)} -> {_json(after)}{_at(scan, system_item(name))}")
+    _compare_themes(report, stored.facts.themes, scan.facts.themes, scan, was)
     if stored.facts.build != scan.facts.build:
         fields = ", ".join(
             f"{name} {_json(getattr(stored.facts.build, name))} -> {_json(getattr(scan.facts.build, name))}"
diff --git a/tests/test_appdata_themes.py b/tests/test_appdata_themes.py
new file mode 100644
index 0000000..895b695
--- /dev/null
+++ b/tests/test_appdata_themes.py
@@ -0,0 +1,105 @@
+"""What a theme declares in its `capabilities.xml`, and the stored scan's `themes` (docs/topics/scanning.md#themes)."""
+
+from dataclasses import replace
+
+import pytest
+
+from reap.appdata import Theme, ThemeChoice, Themes, ThemeWords, UnreadableTheme, load_stored, read_capabilities, save_stored, theme_line
+from reap.errors import ConfigError
+from tests.test_appdata import STORED
+
+WORDS = ThemeWords(
+    ("builtin-instant", "builtin-slide", "builtin-fade"), ("systemToSystem", "systemToGamelist"), ("medium", "large"), ("16:9", "4:3", "3:2"),
+)
+THEMES = Themes(
+    "linear-es-de", ("themes-list", "*disabled"), WORDS, "https://example.org/themes-list.git",
+    {"linear-es-de": Theme((ThemeChoice("carousel"), ThemeChoice("noGameMedia", False)), ("dark", "light"), ("medium",), ("16:9", "4:3"),
+                           (ThemeChoice("instant"), ThemeChoice("hidden", False)), ("builtin-fade",))},
+)
+
+
+def capabilities(body):
+    return read_capabilities(f"<themeCapabilities>{body}</themeCapabilities>", WORDS)
+
+
+def test_a_theme_declares_its_choices():
+    got = read_capabilities("""\
+<!-- Theme -- capabilities for a made-up theme -->
+<?xml version="1.0"?>
+<themeCapabilities>
+    <themeName>Made & up</themeName>
+    <aspectRatio>16:9</aspectRatio>
+    <aspectRatio>4:3</aspectRatio>
+    <fontSize>medium</fontSize>
+    <colorScheme name="dark"><label language="en_US">Dark &nbsp; & grey</label></colorScheme>
+    <variant name="grid"><selectable>true</selectable></variant>
+    <variant name="plain"/>
+    <variant name="noGameMedia"><selectable>false</selectable></variant>
+    <transitions name="instant"><label>Instant</label><systemToSystem>instant</systemToSystem></transitions>
+    <suppressTransitionProfiles><entry>builtin-fade</entry><entry>builtin-zoom</entry></suppressTransitionProfiles>
+</themeCapabilities>
+""", WORDS)
+    assert got == Theme(
+        (ThemeChoice("grid"), ThemeChoice("plain"), ThemeChoice("noGameMedia", False)), ("dark",), ("medium",), ("16:9", "4:3"),
+        (ThemeChoice("instant"),), ("builtin-fade",),
+    )
+
+
+def test_what_the_frontend_passes_over_in_a_theme_is_no_choice():
+    got = capabilities(
+        '<variant/><variant name="all"/><variant name="grid"><selectable>no</selectable></variant><variant name="grid"/>'
+        '<colorScheme/><colorScheme name="dark"/><colorScheme name="dark"/><fontSize/><aspectRatio>16:9</aspectRatio><aspectRatio>16:9</aspectRatio>'
+        '<transitions name="builtin-fade"><systemToSystem>fade</systemToSystem></transitions>'
+        '<transitions name="empty"><label>Nothing</label><selectable>true</selectable></transitions>'
+        '<transitions name="misspelt"><systemToSytem>slide</systemToSytem></transitions>'
+        '<fontSize>huge</fontSize><fontSize> medium </fontSize><aspectRatio>22:9</aspectRatio>'
+    )
+    assert got == Theme((ThemeChoice("grid", False),), ("dark",), (), ("16:9",))
+
+
+@pytest.mark.parametrize("text, why", [
+    ("<themeCapabilities>", "not well-formed XML"), ("<theme/>", "its root is theme, not themeCapabilities"),
+])
+def test_a_file_that_declares_no_theme_is_unreadable(text, why):
+    with pytest.raises(UnreadableTheme, match=why):
+        read_capabilities(text, WORDS)
+
+
+@pytest.mark.parametrize("text", ["", "<!-- nothing to choose -->\n", '<?xml version="1.0"?>\n<!-- nothing -->'])
+def test_a_file_with_nothing_in_it_is_a_theme_with_no_choices(text):
+    assert read_capabilities(text, WORDS) == Theme()
+
+
+def test_what_each_choice_takes():
+    theme = THEMES.bundled["linear-es-de"]
+    takes = {choice: theme.takes(choice, WORDS) for choice in ("variant", "color_scheme", "font_size", "aspect_ratio", "transitions")}
+    assert takes == {
+        "variant": ("carousel",), "color_scheme": ("dark", "light"), "font_size": ("medium",), "aspect_ratio": ("automatic", "16:9", "4:3"),
+        "transitions": ("automatic", "instant", "builtin-instant", "builtin-slide"),
+    }
+    assert theme.holds_back("variant", "noGameMedia") and theme.holds_back("transitions", "hidden")
+    assert not theme.holds_back("variant", "carousel") and not theme.holds_back("font_size", "medium")
+
+
+def test_a_stored_scan_keeps_its_themes(tmp_path):
+    stored = replace(STORED, facts=replace(STORED.facts, themes=THEMES))
+    save_stored(tmp_path, stored)
+    assert load_stored(tmp_path, "retroarch") == stored
+    path = tmp_path / "retroarch.scan.json"
+    path.write_text(path.read_text(encoding="utf-8").replace('"fallback": "linear-es-de"', '"fallback": "slate-es-de"'), encoding="utf-8")
+    with pytest.raises(ConfigError, match="fallback slate-es-de isn't one of the themes in bundled"):
+        load_stored(tmp_path, "retroarch")
+
+
+@pytest.mark.parametrize("key, value, why", [
+    ("name", "themes/slate-es-de", "expected the name of the theme's folder, such as linear-es-de, not a path"),
+    ("name", "..", "not a path"), ("name", " slate-es-de", "expected the name of the theme's folder"), ("name", "a\nb", "the theme's folder"), ("name", "slate-es-de_DISABLED", "a folder of this name is passed over"), ("name", "themes-list", "is passed over"),
+    ("name", "", "expected text, not ''"), ("variant", None, "expected text, not None"),
+    ("aspect_ratio", 969, "expected text, not 969; YAML reads an unquoted"), ("transitions", False, "expected text, not False; YAML reads"),
+])
+def test_the_form_of_a_configs_line(key, value, why):
+    assert why in theme_line(THEMES, key, value)
+
+
+def test_any_text_is_a_choices_form_and_a_folders_name_a_themes():
+    assert theme_line(THEMES, "variant", "a/b") is None and theme_line(THEMES, "name", "slate-es-de") is None
diff --git a/tests/test_scan_compare.py b/tests/test_scan_compare.py
index 1623b99..ac5f959 100644
--- a/tests/test_scan_compare.py
+++ b/tests/test_scan_compare.py
@@ -1,6 +1,9 @@
 from dataclasses import replace
 
-from reap.appdata import Alternative, BiosFile, Build, Carried, Command, Facts, Input, Native, Place, Scan, Key, Source, StoredScan, System, Written, place_item, key_item, system_item
+from reap.appdata import (
+    Alternative, BiosFile, Build, Carried, Command, Facts, Input, Native, Place, Scan, Key, Source, StoredScan, System, Theme, ThemeChoice, Themes,
+    ThemeWords, Written, place_item, key_item, system_item, theme_item,
+)
 from reap.scan.compare import compare, reproduce
 
 FILE = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.cfg"),))
@@ -134,6 +137,23 @@ def test_systems_new_gone_and_changed():
     assert not report.failed
 
 
+def test_themes_new_gone_and_changed():
+    def scan(own, **bundled):
+        made = make_scan({"speed": ("int", "1")})
+        themes = Themes("linear", ("themes-list",), ThemeWords(own, ("systemToSystem",), ("medium",), ("16:9",)), "https://example.invalid/list.git", bundled)
+        return replace(made, facts=replace(made.facts, themes=themes), where={theme_item(name): f"{name}/capabilities.xml" for name in bundled})
+
+    old = scan(("slide",), linear=Theme((ThemeChoice("grid"),), ("dark",)), slate=Theme())
+    stored = StoredScan("app", STORED.source, old.facts)
+    assert compare("app", "v2", "c2c2c2c2", stored, old, set()).render().endswith("No change.")
+    report = compare("app", "v2", "c2c2c2c2", stored, scan(("slide", "fade"), linear=Theme((ThemeChoice("grid"),), ("dark", "light")), modern=Theme()), set())
+    assert report.new == ["theme modern (modern/capabilities.xml)"] and report.gone == ["theme slate (was in v1)"] and not report.failed
+    assert report.changed == [
+        'themes: own_transitions ["slide"] -> ["slide", "fade"]',
+        'theme linear: color_schemes ["dark"] -> ["dark", "light"] (linear/capabilities.xml)',
+    ]
+
+
 def test_the_counts_line_mentions_systems():
     scan = make_scan({"speed": ("int", "1")}, systems={"n64": System("n64"), "gb": System("gb")})
     report = compare("app", "v1", "c1c1c1c1", None, scan, set())
`````

### Task 2: ES-DE's scanner reads its themes

**Files:** modify `src/reap/scan/apps/esde.py`, `tests/test_scan_esde.py`; generate `src/reap/data/apps/esde.scan.json`

**Consumes:** Task 1's `Themes`, `ThemeWords`, `read_capabilities`, `theme_item`. **Produces:** the places `themes` and `downloaded_themes`, and `themes`, in ES-DE's stored scan

- [x] **Step 1:** apply the block's `tests/` files. `uv run --isolated --python 3.13 pytest -q tests/test_scan_esde.py` fails.
- [x] **Step 2:** apply `src/reap/scan/apps/esde.py` only. The same command passes.
- [x] **Step 3:** generate the stored scan, never by hand: `uv run reap-scan apps accept esde` prints `esde: accepted v3.5.0 (50e4b60): 204 keys in 8
  places`. `git diff` of `esde.scan.json` is the block's. `esde.yaml` doesn't change. `uv run reap-scan apps scan esde` says `No change.`, and with
  `--reviewed` `reproduces the stored scan`.
- [x] **Step 4:** both suites pass, then commit: `ES-DE's scanner reads where its themes are, and what each one in its source declares`

`````diff
diff --git a/src/reap/data/apps/esde.scan.json b/src/reap/data/apps/esde.scan.json
index b2c04fa..c3fe75a 100644
--- a/src/reap/data/apps/esde.scan.json
+++ b/src/reap/data/apps/esde.scan.json
@@ -8,9 +8,11 @@
     "custom_systems": {"kind": "folder", "at": [{"base": "data", "path": "custom_systems", "when": "always"}], "moved_by": []},
     "data": {"kind": "folder", "purpose": "data", "at": [{"base": "shared", "path": "ES-DE", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": "settings/es_settings.xml"},
     "downloaded_media": {"kind": "folder", "at": [{"base": "data", "path": "downloaded_media", "when": "always"}], "moved_by": [{"by": "key", "file": "es_settings.xml", "key": ["MediaDirectory"]}]},
+    "downloaded_themes": {"kind": "folder", "at": [{"base": "app_external", "path": "themes", "when": "always"}], "moved_by": []},
     "es_settings.xml": {"kind": "file", "format": "es_settings_xml", "keys_from": "own", "at": [{"base": "data", "path": "settings/es_settings.xml", "when": "always"}], "moved_by": []},
     "gamelist.xml": {"kind": "file", "format": "es_gamelist_xml", "keys_from": "own", "scope": "system", "layering": "first", "at": [{"base": "data", "path": "gamelists/{system}/gamelist.xml", "when": "always"}], "moved_by": []},
-    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "shared", "path": "ROMs", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": ".nomedia"}
+    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "shared", "path": "ROMs", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": ".nomedia"},
+    "themes": {"kind": "folder", "at": [{"base": "data", "path": "themes", "when": "always"}], "moved_by": []}
   },
   "input": {"autodetect": "by_guid", "modifier": null},
   "native": null,
@@ -211,6 +213,20 @@
     "zxnext": {"folder": "zxnext", "commands": []},
     "zxspectrum": {"folder": "zxspectrum", "commands": [{"label": "Fuse", "emulator": "RETROARCH", "packages": ["com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"], "core": "fuse"}, {"label": "Speccy (Standalone)", "emulator": "SPECCY", "packages": ["com.fms.speccy.deluxe", "com.fms.speccy"]}]}
   },
+  "themes": {
+    "fallback": "linear-es-de",
+    "passed_over": ["themes-list", "*disabled"],
+    "own_transitions": ["builtin-instant", "builtin-slide", "builtin-fade"],
+    "view_changes": ["systemToSystem", "systemToGamelist", "gamelistToGamelist", "gamelistToSystem", "startupToSystem", "startupToGamelist"],
+    "font_sizes": ["medium", "large", "small", "x-large", "x-small"],
+    "aspect_ratios": ["16:9", "16:9_vertical", "16:10", "16:10_vertical", "3:2", "3:2_vertical", "4:3", "4:3_vertical", "5:3", "5:3_vertical", "5:4", "5:4_vertical", "8:7", "8:7_vertical", "19.5:9", "19.5:9_vertical", "20:9", "20:9_vertical", "21:9", "21:9_vertical", "32:9", "32:9_vertical", "1:1"],
+    "list": "https://gitlab.com/es-de/themes/themes-list.git",
+    "bundled": {
+      "linear-es-de": {"variants": [{"name": "textlistWithVideos", "selectable": true}, {"name": "textlistWithoutVideos", "selectable": true}, {"name": "simpleTextlistWithVideos", "selectable": true}, {"name": "simpleTextlistWithoutVideos", "selectable": true}, {"name": "carousel", "selectable": true}, {"name": "simpleCarousel", "selectable": true}], "color_schemes": ["dark", "light", "oled", "nso", "live", "psn"], "font_sizes": ["medium", "large"], "aspect_ratios": ["16:9", "16:10", "4:3", "21:9"], "transitions": [{"name": "instantAndSlide", "selectable": true}, {"name": "instant", "selectable": true}, {"name": "fade", "selectable": true}], "suppressed_transitions": ["builtin-instant", "builtin-slide", "builtin-fade"]},
+      "modern-es-de": {"variants": [{"name": "withVideos", "selectable": true}, {"name": "withoutVideos", "selectable": true}, {"name": "withVideosLegacy", "selectable": true}, {"name": "withoutVideosLegacy", "selectable": true}, {"name": "noGameMedia", "selectable": false}], "color_schemes": ["dark", "light"], "font_sizes": ["medium", "large"], "aspect_ratios": ["16:9", "16:10", "4:3", "21:9"], "transitions": [{"name": "instant", "selectable": true}, {"name": "instantAndSlide", "selectable": true}, {"name": "instantAndFade", "selectable": true}], "suppressed_transitions": ["builtin-instant", "builtin-slide", "builtin-fade"]},
+      "slate-es-de": {"variants": [{"name": "withVideos", "selectable": true}, {"name": "withoutVideos", "selectable": true}, {"name": "noGameMedia", "selectable": false}], "color_schemes": ["dark", "light"], "font_sizes": ["medium", "large"], "aspect_ratios": ["16:9", "16:9_vertical", "4:3", "4:3_vertical"], "transitions": [{"name": "slide", "selectable": true}, {"name": "instant", "selectable": true}, {"name": "fade", "selectable": true}], "suppressed_transitions": ["builtin-instant", "builtin-slide", "builtin-fade"]}
+    }
+  },
   "keys": [
     {"file": "es_settings.xml", "key": ["AlternativeEmulatorPerGame"], "type": "bool", "default": "true"},
     {"file": "es_settings.xml", "key": ["ApplicationLanguage"], "type": "string", "default": "automatic"},
diff --git a/src/reap/scan/apps/esde.py b/src/reap/scan/apps/esde.py
index 7af030b..9bbba2f 100644
--- a/src/reap/scan/apps/esde.py
+++ b/src/reap/scan/apps/esde.py
@@ -13,7 +13,11 @@ At the release's commit it reads:
 - es-core/src/InputManager.cpp: pads matched by SDL GUID; es_input.xml, the per-pad bindings InputManager
   writes, is checked for its path's token only and not read;
 - resources/systems/android/es_systems.xml and es_find_rules.xml: every system, its folder, its commands and
-  their emulators' packages.
+  their emulators' packages;
+- es-core/src/ThemeData.cpp and utils/FileSystemUtil.cpp, and es-app/src/guis/GuiThemeDownloader.cpp: the folders it
+  looks for themes in and which of them wins, the theme it falls back to, the folder names it passes over, its own
+  transitions, font sizes and aspect ratios, the words it reads in a theme's capabilities.xml, and its theme list's address;
+- themes/<name>/capabilities.xml: what each theme in its source declares.
 
 Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
 (docs/topics/scanning.md#building-or-fixing-a-scanner).
@@ -24,7 +28,10 @@ from __future__ import annotations
 import re
 import xml.etree.ElementTree as ET
 
-from reap.appdata import Alternative, Build, Command, Facts, Input, Key, Mover, Place, Scan, System, key_item, place_item, system_item
+from reap.appdata import (
+    Alternative, Build, Command, Facts, Input, Key, Mover, Place, Scan, System, Theme, Themes, ThemeWords, UnreadableTheme, key_item, place_item,
+    read_capabilities, system_item, theme_item,
+)
 from reap.errors import ScanError
 from reap.scan.apps.cpp import compiled_lines, find, method, strip_comment
 from reap.scan.gitcache import GitCache
@@ -32,7 +39,8 @@ from reap.scan.release import Release, highest_tag
 from reap.scan.tree import Tree
 
 SOURCE = "https://gitlab.com/es-de/emulationstation-de.git"
-BEYOND = ("es_input.xml, the per-pad bindings InputManager writes", "collections and theme files under the data folder")
+BEYOND = ("es_input.xml, the per-pad bindings InputManager writes", "collections under the data folder",
+          "a theme's own files, but for its capabilities.xml")
 SETTINGS = "es-core/src/Settings.cpp"
 VERSION = "es-core/src/ApplicationVersion.h"
 CMAKE = "CMakeLists.txt"
@@ -42,6 +50,10 @@ FILEDATA = "es-app/src/FileData.cpp"
 SYSTEMDATA = "es-app/src/SystemData.cpp"
 GAMELIST_PARSER = "es-app/src/GamelistFileParser.cpp"
 INPUT_MANAGER = "es-core/src/InputManager.cpp"
+THEME_DATA = "es-core/src/ThemeData.cpp"
+FILE_SYSTEM = "es-core/src/utils/FileSystemUtil.cpp"
+DOWNLOADER = "es-app/src/guis/GuiThemeDownloader.cpp"
+THEMES = "themes/"  # each theme in the source, a folder of its own
 SYSTEMS = "resources/systems/android/es_systems.xml"
 FIND_RULES = "resources/systems/android/es_find_rules.xml"
 CFG = "es_settings.xml"
@@ -50,7 +62,7 @@ GAMELIST = "gamelist.xml"
 # The macros an Android build defines, and every macro Settings.cpp's #ifs may name; any other is a scanner problem.
 # USE_OPENGLES is inferred: CMake links OpenGL ES 3 only when GLES is on and ANDROID, so the closed Gradle build passes it.
 ANDROID_MACROS = frozenset({"__ANDROID__", "__linux__", "__unix__", "USE_OPENGLES"})
-KNOWN_MACROS = ANDROID_MACROS | {"__IOS__", "__APPLE__", "_WIN64", "__FreeBSD__", "STEAM_DECK", "RETRODECK", "VIDEO_HW_DECODING"}
+KNOWN_MACROS = ANDROID_MACROS | {"__IOS__", "__APPLE__", "_WIN64", "__FreeBSD__", "STEAM_DECK", "RETRODECK", "VIDEO_HW_DECODING", "APPIMAGE_BUILD"}
 
 _TYPES = {"Bool": "bool", "Int": "int", "Float": "float", "String": "string"}
 _MAP = re.compile(r'^\s*m(Bool|Int|Float|String)Map\["([^"]+)"\]\s*=\s*\{(.*)$')
@@ -86,6 +98,27 @@ _SAVE_TOKENS = (
     'append_attribute("value")',
     "settingsSkipSaving.cbegin()",
 )
+# The themes folders an Android build looks in, in the order in which a later one's theme replaces an earlier one's.
+_THEME_PATHS = (
+    'userThemeDirectory {Utils::FileSystem::getInternalAppDataDirectory() + "/themes"};',
+    'themePaths {Utils::FileSystem::getProgramDataPath() + "/themes", Utils::FileSystem::getAppDataDirectory() + "/themes", userThemeDirectory};',
+    "for (auto path : themePaths) {",
+    "sThemes[theme.getName()] = theme;",
+)
+_PASSED_OVER = re.compile(
+    r'if \(themeDirName == "([^"]+)" \|\| \(themeDirName\.length\(\) >= (\d+) && '
+    r'Utils::String::toLower\(themeDirName\.substr\(themeDirName\.length\(\) - \2, \2\)\) == "([^"]+)"\)\) continue;'
+)
+_ENTRY = re.compile(r'^\s*\{"([^"]+)"(?:, "[^"]*")?\}(?:,|(\};))\s*$')
+_FALLBACK = re.compile(r'theme = sThemes\.find\("([^"]+)"\);')
+_LIST_URL = re.compile(r'const std::string repositoryName \{"themes-list"\}; const std::string url \{"(https://[^"]+)"\};')
+# What parseThemeCapabilities reads of a theme's file, which reap.appdata's read_capabilities reads too.
+_CAPABILITIES = (
+    '"/capabilities.xml"', 'doc.child("themeCapabilities")', 'themeCapabilities.child("aspectRatio")', 'themeCapabilities.child("fontSize")',
+    'themeCapabilities.child("variant")', 'name == "all"', 'variant.child("selectable")', 'themeCapabilities.child("colorScheme")',
+    'themeCapabilities.child("transitions")', 'transitions.child("selectable")', "if (!readTransitions.empty()) {",
+    'themeCapabilities.child("suppressTransitionProfiles")', 'suppressTransitionProfiles.child("entry")',
+)
 
 
 def newest(cache: GitCache) -> Release:
@@ -116,29 +149,30 @@ def scan(tree: Tree) -> Scan:
     build, where["build"] = _build(read(CMAKE).splitlines())
     version, where["version"] = _version(read(VERSION).splitlines())
     input, where["input"] = _input(read(INPUT_MANAGER).splitlines())
-    return Scan(Facts(build, version, places, input, tuple(keys), systems), where)
+    themes = _themes(tree, places, where)
+    return Scan(Facts(build, version, places, input, tuple(keys), systems, themes=themes), where)
 
 
 # --- reading the source ------------------------------------------------------------------------------
 
 
-def _condition(expression: str, number: int) -> bool:
+def _condition(expression: str, number: int, file: str = SETTINGS) -> bool:
     """Whether an Android build takes a #if. A macro the scanner doesn't know is a scanner problem."""
 
     def defined(match: re.Match[str]) -> str:
         name = match.group(1)
         if name not in KNOWN_MACROS:
-            raise ScanError(f"{SETTINGS}:{number}: #if names {name}, which this scanner doesn't know")
+            raise ScanError(f"{file}:{number}: #if names {name}, which this scanner doesn't know")
         return " True " if name in ANDROID_MACROS else " False "
 
     text = _DEFINED.sub(defined, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
     tokens = text.replace("(", " ( ").replace(")", " ) ").split()
     if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
-        raise ScanError(f"{SETTINGS}:{number}: can't read #if {expression.strip()}")
+        raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}")
     try:
         return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
     except SyntaxError as exc:
-        raise ScanError(f"{SETTINGS}:{number}: can't read #if {expression.strip()}") from exc
+        raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}") from exc
 
 
 # --- keys --------------------------------------------------------------------------------------------
@@ -359,6 +393,95 @@ def _systems(systems_text: str, rules_text: str, where: dict[str, str]) -> dict[
     return systems
 
 
+# --- themes ------------------------------------------------------------------------------------------
+
+
+def _compiled(lines: list[str], signature: str, file: str) -> str:
+    """A method's text as an Android build compiles it, without comments, each run of white space one space."""
+    start, end = method(lines, signature, file)
+    body = compiled_lines(lines, start, end, lambda expression, number: _condition(expression, number, file), file)
+    return " ".join(" ".join(strip_comment(line) for _number, line in body).split())
+
+
+def _holds(text: str, token: str, file: str, context: str) -> None:
+    if token not in text:
+        raise ScanError(f"{file}: {context} no longer has {token!r}")
+
+
+def _one(pattern: re.Pattern[str], text: str, file: str, what: str) -> re.Match[str]:
+    found = pattern.search(text)
+    if found is None:
+        raise ScanError(f"{file}: can't find {what}")
+    return found
+
+
+def _listed(lines: list[str], name: str) -> tuple[str, ...]:
+    """One of ThemeData.cpp's lists of names, an entry to a line: each entry's first text, which is the name in a theme's file."""
+    start = f"ThemeData::{name} {{"
+    names: list[str] = []
+    for number, line in enumerate(lines[find(lines, start, THEME_DATA, "the source") :], find(lines, start, THEME_DATA, "the source") + 1):
+        entry = _ENTRY.match(strip_comment(line))
+        if entry is None:
+            raise ScanError(f"{THEME_DATA}:{number}: can't read this entry of {name}")
+        names.append(entry[1])
+        if entry[2]:
+            return tuple(names)
+    raise ScanError(f"{THEME_DATA}: {name} never ends")
+
+
+def _themes(tree: Tree, places: dict[str, Place], where: dict[str, str]) -> Themes:
+    """Where ES-DE keeps themes, and what its source says of them. Of the three folders, the one inside the app is no place,
+    since adb can't list it. `downloaded_themes` is the app's external files folder by ES-DE's own name for it; that Android's
+    getExternalFilesDir is behind that name is in the closed Android code, and was seen on a device."""
+    data, downloader = tree.read(THEME_DATA).splitlines(), tree.read(DOWNLOADER).splitlines()
+    populate = _compiled(data, "void ThemeData::populateThemes()", THEME_DATA)
+    for token in _THEME_PATHS:
+        _holds(populate, token, THEME_DATA, "populateThemes")
+    own_name = find(tree.read(FILE_SYSTEM).splitlines(), "std::string getInternalAppDataDirectory()", FILE_SYSTEM, "the folders")
+    after = tree.read(FILE_SYSTEM).splitlines()[own_name : own_name + 4]
+    find(after, "return AndroidVariables::sExternalDataDirectory;", FILE_SYSTEM, "getInternalAppDataDirectory")
+    downloading = " ".join(" ".join(strip_comment(line) for line in downloader).split())
+    _holds(downloading, '#if defined(__ANDROID__) mThemeDirectory = Utils::FileSystem::getInternalAppDataDirectory() + "/themes";', DOWNLOADER, "the downloader")
+    places["themes"] = Place("folder", at=(Alternative("data", "themes"),))
+    places["downloaded_themes"] = Place("folder", at=(Alternative("app_external", "themes"),))
+    found = find(data, "themePaths {Utils::FileSystem::getProgramDataPath()", THEME_DATA, "populateThemes")
+    where[place_item("themes")] = where["themes"] = f"{THEME_DATA}:{found}"
+    found = find(downloader, 'getInternalAppDataDirectory() + "/themes"', DOWNLOADER, "the downloader")
+    where[place_item("downloaded_themes")] = f"{DOWNLOADER}:{found}"
+    passed = _one(_PASSED_OVER, populate, THEME_DATA, "the folder names populateThemes passes over")
+    if int(passed[2]) != len(passed[3]):
+        raise ScanError(f"{THEME_DATA}: populateThemes compares the last {passed[2]} characters of a name with {passed[3]!r}")
+    missing = _compiled(data, "const std::string ThemeData::getSystemThemeFile(const std::string& system)", THEME_DATA)
+    fallback = _one(_FALLBACK, missing, THEME_DATA, "the theme getSystemThemeFile falls back to")[1]
+    _holds(missing, 'Settings::getInstance()->setString("Theme", theme->first);', THEME_DATA, "getSystemThemeFile")
+    for token in ('transitionsSetting == "automatic"', 'sSelectedAspectRatio == "automatic"'):
+        find(data, token, THEME_DATA, "the theme's choices")
+    reading = _compiled(data, "ThemeData::ThemeCapability ThemeData::parseThemeCapabilities(const std::string& path)", THEME_DATA)
+    for token in _CAPABILITIES:
+        _holds(reading, token, THEME_DATA, "parseThemeCapabilities")
+    ratios = _listed(data, "sSupportedAspectRatios")
+    if "automatic" not in ratios:
+        raise ScanError(f"{THEME_DATA}: sSupportedAspectRatios no longer has automatic")
+    words = ThemeWords(
+        _listed(data, "sSupportedTransitionAnimations"), _listed(data, "sSupportedTransitions"), _listed(data, "sSupportedFontSizes"),
+        tuple(ratio for ratio in ratios if ratio != "automatic"),
+    )
+    bundled: dict[str, Theme] = {}
+    for path in tree.paths(THEMES):
+        name, _, rest = path.removeprefix(THEMES).partition("/")
+        if rest != "capabilities.xml":
+            continue
+        try:
+            bundled[name] = read_capabilities(tree.read(path), words)
+        except UnreadableTheme as exc:
+            raise ScanError(f"{path}: {exc}") from exc
+        where[theme_item(name)] = path
+    if fallback not in bundled:
+        raise ScanError(f"{THEMES}{fallback}/capabilities.xml isn't in the source, and ES-DE falls back to that theme")
+    address = _one(_LIST_URL, downloading, DOWNLOADER, "the theme list's address")[1]
+    return Themes(fallback, (passed[1], f"*{passed[3]}"), words, address, bundled)
+
+
 # --- build, version, input ---------------------------------------------------------------------
 
 
diff --git a/tests/test_scan_esde.py b/tests/test_scan_esde.py
index 6d99072..9ae6d51 100644
--- a/tests/test_scan_esde.py
+++ b/tests/test_scan_esde.py
@@ -1,6 +1,10 @@
+import re
+
 import pytest
 
-from reap.appdata import Alternative, Build, Command, Input, Key, Mover, Place, System, key_item, place_item, system_item
+from reap.appdata import (
+    Alternative, Build, Command, Input, Key, Mover, Place, System, Theme, ThemeChoice, ThemeWords, key_item, place_item, system_item, theme_item,
+)
 from reap.errors import ScanError
 from reap.scan.apps import SCANNERS, esde
 from reap.scan.tree import DictTree
@@ -279,6 +283,117 @@ RULES_XML = """\
 </ruleList>
 """
 
+THEME_DATA_CPP = """\
+std::vector<std::string> ThemeData::sSupportedTransitionAnimations {
+    {"builtin-instant"}, // The one used for "automatic".
+    {"builtin-slide"},
+    {"builtin-fade"}};
+
+std::vector<std::string> ThemeData::sSupportedTransitions {
+    {"systemToSystem"},
+    {"systemToGamelist"}};
+
+std::vector<std::pair<std::string, std::string>> ThemeData::sSupportedFontSizes {
+    {"medium", "medium"},
+    {"x-large", "extra large"}};
+
+std::vector<std::pair<std::string, std::string>> ThemeData::sSupportedAspectRatios {
+    {"automatic", "automatic"},
+    {"16:9_vertical", "16:9 vertical"}};
+
+void ThemeData::loadFile()
+{
+        if (sSelectedAspectRatio == "automatic") {
+        }
+}
+
+void ThemeData::populateThemes()
+{
+    // Check for themes first under the user theme directory.
+#if defined(__ANDROID__)
+    const std::string userThemeDirectory {Utils::FileSystem::getInternalAppDataDirectory() +
+                                          "/themes"};
+#else
+    std::string userThemeDirectory;
+#endif
+
+#if defined(__ANDROID__)
+    const std::vector<std::string> themePaths {Utils::FileSystem::getProgramDataPath() + "/themes",
+                                               Utils::FileSystem::getAppDataDirectory() + "/themes",
+                                               userThemeDirectory};
+#elif defined(_WIN64) || defined(APPIMAGE_BUILD)
+    const std::vector<std::string> themePaths {userThemeDirectory};
+#endif
+
+    for (auto path : themePaths) {
+                if (themeDirName == "themes-list" ||
+                    (themeDirName.length() >= 8 &&
+                     Utils::String::toLower(themeDirName.substr(themeDirName.length() - 8, 8)) ==
+                         "disabled"))
+                    continue;
+                sThemes[theme.getName()] = theme;
+    }
+}
+
+const std::string ThemeData::getSystemThemeFile(const std::string& system)
+{
+        theme = sThemes.find("linear-es-de");
+        Settings::getInstance()->setString("Theme", theme->first);
+}
+
+void ThemeData::setThemeTransitions()
+{
+    if (transitionsSetting == "automatic") {
+    }
+}
+
+ThemeData::ThemeCapability ThemeData::parseThemeCapabilities(const std::string& path)
+{
+    const std::string capFile {path + "/capabilities.xml"};
+        const pugi::xml_node& themeCapabilities {doc.child("themeCapabilities")};
+        for (pugi::xml_node aspectRatio {themeCapabilities.child("aspectRatio")}; aspectRatio;
+        for (pugi::xml_node fontSize {themeCapabilities.child("fontSize")}; fontSize;
+        for (pugi::xml_node variant {themeCapabilities.child("variant")}; variant;
+            else if (name == "all") {
+            const pugi::xml_node& selectableTag {variant.child("selectable")};
+        for (pugi::xml_node colorScheme {themeCapabilities.child("colorScheme")}; colorScheme;
+        for (pugi::xml_node transitions {themeCapabilities.child("transitions")}; transitions;
+            const pugi::xml_node& selectableTag {transitions.child("selectable")};
+            if (!readTransitions.empty()) {
+        for (pugi::xml_node suppressTransitionProfiles {
+                 themeCapabilities.child("suppressTransitionProfiles")};
+            for (pugi::xml_node entries {suppressTransitionProfiles.child("entry")}; entries;
+}
+"""
+
+FILE_SYSTEM_CPP = """\
+        std::string getInternalAppDataDirectory()
+        {
+#if defined(__ANDROID__)
+            return AndroidVariables::sExternalDataDirectory;
+#endif
+        }
+"""
+
+DOWNLOADER_CPP = """\
+#if defined(__ANDROID__)
+    mThemeDirectory = Utils::FileSystem::getInternalAppDataDirectory() + "/themes";
+#elif defined(__IOS__)
+    mThemeDirectory = Utils::FileSystem::getAppDataDirectory() + "/themes";
+#endif
+
+    const std::string repositoryName {"themes-list"};
+    const std::string url {"https://gitlab.com/es-de/themes/themes-list.git"};
+"""
+
+LINEAR = """\
+<themeCapabilities>
+    <colorScheme name="dark"/>
+    <variant name="carousel"/>
+    <suppressTransitionProfiles><entry>builtin-fade</entry></suppressTransitionProfiles>
+</themeCapabilities>
+"""
+
 FILES = {
     esde.SETTINGS: SETTINGS_CPP,
     esde.VERSION: VERSION_H,
@@ -291,6 +406,11 @@ FILES = {
     esde.INPUT_MANAGER: INPUT_CPP,
     esde.SYSTEMS: SYSTEMS_XML,
     esde.FIND_RULES: RULES_XML,
+    esde.THEME_DATA: THEME_DATA_CPP,
+    esde.FILE_SYSTEM: FILE_SYSTEM_CPP,
+    esde.DOWNLOADER: DOWNLOADER_CPP,
+    "themes/linear-es-de/capabilities.xml": LINEAR,
+    "themes/linear-es-de/theme.xml": "<theme/>",
 }
 
 
@@ -476,7 +596,7 @@ def test_the_media_and_custom_systems_folders():
     scan = esde.scan(tree())
     assert scan.facts.places["downloaded_media"] == Place("folder", at=(Alternative("data", "downloaded_media"),), moved_by=(Mover("key", CFG, ("MediaDirectory",)),))
     assert scan.facts.places["custom_systems"] == Place("folder", at=(Alternative("data", "custom_systems"),))
-    assert set(scan.facts.places) == {"data", "roms", CFG, GAMELIST, "downloaded_media", "custom_systems"}
+    assert set(scan.facts.places) == {"data", "roms", CFG, GAMELIST, "downloaded_media", "custom_systems", "themes", "downloaded_themes"}
 
 
 def test_a_media_folder_without_its_key_is_a_scanner_problem():
@@ -568,4 +688,42 @@ def test_where_covers_every_fact():
     expected |= {place_item(name) for name in scan.facts.places}
     expected |= {key_item(key.file, key.key) for key in scan.facts.keys}
     expected |= {system_item(name) for name in scan.facts.systems}
+    expected |= {"themes", *(theme_item(name) for name in scan.facts.themes.bundled)}
     assert set(scan.where) == expected
+
+
+def test_the_themes_folders_adb_can_list_and_what_the_source_says_of_themes():
+    scan = esde.scan(tree())
+    assert scan.facts.places["themes"] == Place("folder", at=(Alternative("data", "themes"),))
+    assert scan.facts.places["downloaded_themes"] == Place("folder", at=(Alternative("app_external", "themes"),))
+    themes = scan.facts.themes
+    assert (themes.fallback, themes.passed_over) == ("linear-es-de", ("themes-list", "*disabled"))
+    assert themes.words == ThemeWords(
+        ("builtin-instant", "builtin-slide", "builtin-fade"), ("systemToSystem", "systemToGamelist"), ("medium", "x-large"), ("16:9_vertical",))
+    assert themes.list_ == "https://gitlab.com/es-de/themes/themes-list.git"
+    assert themes.bundled == {"linear-es-de": Theme((ThemeChoice("carousel"),), ("dark",), suppressed_transitions=("builtin-fade",))}
+    assert scan.where[place_item("themes")].startswith(f"{esde.THEME_DATA}:") and scan.where[place_item("downloaded_themes")] == f"{esde.DOWNLOADER}:2"
+    assert scan.where[theme_item("linear-es-de")] == "themes/linear-es-de/capabilities.xml"
+
+
+@pytest.mark.parametrize("path, old, new, problem", [
+    (esde.THEME_DATA, '                                               Utils::FileSystem::getAppDataDirectory() + "/themes",\n', "", "populateThemes no longer has 'themePaths"),
+    (esde.THEME_DATA, "length() - 8, 8)", "length() - 9, 8)", "can't find the folder names populateThemes passes over"),
+    (esde.THEME_DATA, '"disabled"))', '"disable"))', "compares the last 8 characters of a name with 'disable'"),
+    (esde.THEME_DATA, 'sThemes.find("linear-es-de")', "sThemes.find(defaultTheme)", "can't find the theme getSystemThemeFile falls back to"),
+    (esde.THEME_DATA, 'variant.child("selectable")', 'variant.child("hidden")', "parseThemeCapabilities no longer has"),
+    (esde.THEME_DATA, "defined(APPIMAGE_BUILD)", "defined(SNAP_BUILD)", "#if names SNAP_BUILD"),
+    (esde.THEME_DATA, '{"x-large", "extra large"}', "extraLarge", "can't read this entry of sSupportedFontSizes"),
+    (esde.THEME_DATA, '    {"automatic", "automatic"},\n', "", "sSupportedAspectRatios no longer has automatic"),
+    (esde.FILE_SYSTEM, "sExternalDataDirectory", "sInternalDataDirectory", "getInternalAppDataDirectory no longer has"),
+    (esde.DOWNLOADER, "https://gitlab.com/es-de/themes/themes-list.git", "", "can't find the theme list's address"),
+    ("themes/linear-es-de/capabilities.xml", "</themeCapabilities>", "", "capabilities.xml: not well-formed XML"),
+])
+def test_themes_kept_read_or_found_another_way_are_a_scanner_problem(path, old, new, problem):
+    with pytest.raises(ScanError, match=re.escape(problem)):
+        esde.scan(edit(path, old, new))
+
+
+def test_a_source_without_the_theme_it_falls_back_to_is_a_scanner_problem():
+    with pytest.raises(ScanError, match="isn't in the source, and ES-DE falls back to that theme"):
+        esde.scan(tree(**{"themes/linear-es-de/capabilities.xml": None}))
`````

### Task 3: the mapping's `theme` block, and its keys no raw keys

**Files:** create `tests/test_appdata_theme_block.py`; modify `src/reap/appdata/mapping.py`, `src/reap/appdata/__init__.py`, `src/reap/data/apps/esde.yaml`

**Consumes:** `THEME_CHOICES`, `Facts.themes`. **Produces:** `ThemeKeys(file, name, choices, folders, describes, by_hand)` from `reap.appdata`; `Mapping.theme`

- [x] **Step 1:** apply the block's `tests/` files. `uv run --isolated --python 3.13 pytest -q tests/test_appdata_theme_block.py` fails.
- [x] **Step 2:** apply the rest. The same command passes.
- [x] **Step 3:** both suites pass, then commit: `ES-DE's mapping says which keys take its theme, and they are no raw keys`

`````diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 06294d8..9c7c42f 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -56,6 +56,7 @@ from reap.appdata.mapping import (
     Shader,
     SystemFeed,
     SystemFiles,
+    ThemeKeys,
     check_mapping,
     load_mapping,
     raw_refusal,
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index d11154e..6035f63 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -19,6 +19,7 @@ import yaml
 from reap.appdata.common import BUTTONS, SLOTS, _check, _path, _write_atomic, text
 from reap.appdata.scan import Facts, Key, StoredScan, bool_words, data_folder_moves, find_key, own_files, you_pick
 from reap.appdata.settings import Setting
+from reap.appdata.themes import THEME_CHOICES
 from reap.errors import ConfigError
 
 ROUTES = ("file", "import", "automation", "by_hand")
@@ -292,6 +293,38 @@ class Shader:
         return self.switch, self.unpacked, self.unpacked_to
 
 
+@dataclass(frozen=True)
+class ThemeKeys:
+    """How a frontend is told which theme to use (docs/topics/scanning.md#appyaml-the-mapping): in `file`, the key that holds the
+    theme's `name` and the one of each of its `choices`; `folders`, the places it keeps themes in, the one it prefers first;
+    `describes`, the file in a theme's folder that declares its choices; and `by_hand`, where in the app you get a theme."""
+
+    file: str
+    name: tuple[str, ...]
+    choices: dict[str, tuple[str, ...]]
+    folders: tuple[str, ...]
+    describes: str
+    by_hand: str
+
+    def __post_init__(self) -> None:
+        for field in ("file", "describes", "by_hand"):
+            value = getattr(self, field)
+            if not isinstance(value, str) or not value:
+                raise ValueError(f"{field} is non-empty text, not {value!r}")
+        if "/" in self.describes:
+            raise ValueError(f"describes is a file at the top of a theme's folder, not {self.describes!r}")
+        object.__setattr__(self, "name", _path(self.name))
+        if not isinstance(self.choices, dict) or set(self.choices) != set(THEME_CHOICES):
+            raise ValueError(f"choices gives a key for each of {', '.join(THEME_CHOICES)}, and for nothing else")
+        object.__setattr__(self, "choices", {choice: _named(choice, lambda key=key: _path(key)) for choice, key in self.choices.items()})
+        if not isinstance(self.folders, (list, tuple)) or not self.folders or not all(isinstance(place, str) for place in self.folders):
+            raise ValueError(f"folders is a list of places, not {self.folders!r}")
+        object.__setattr__(self, "folders", tuple(self.folders))
+
+    def keys(self) -> tuple[tuple[str, ...], ...]:
+        return self.name, *self.choices.values()
+
+
 def _byte_counts(name: str, value: Any) -> tuple[int, ...]:
     if not isinstance(value, (list, tuple)) or not all(type(size) is int and size > 0 for size in value):
         raise ValueError(f"{name} is a list of byte counts, not {value!r}")
@@ -422,7 +455,7 @@ class Mapping:
     that it takes buttons without the pad's name. `unbound` is what the app writes for a button bound to nothing, which a file route writes for a button setting's `none`.
     `by_hand` says every setting is set in the app, in place of routes. `emulator`, for a frontend, is where it keeps
     each system's emulator. `system_files` says whose files each of its system-files places takes. `shader` says how the
-    app takes a look from its own shader pack."""
+    app takes a look from its own shader pack, and `theme`, for a frontend with themes, how it is told which to use."""
 
     app: str
     reviewed: Reviewed | None
@@ -437,6 +470,7 @@ class Mapping:
     emulator: Emulator | None = None
     system_files: dict[str, SystemFiles] = field(default_factory=dict)
     shader: Shader | None = None
+    theme: ThemeKeys | None = None
 
     def shows(self) -> set[tuple[str, tuple[str, ...]]]:
         """(file, key) for every key a by-hand route or a by-hand binds block sends you to."""
@@ -452,7 +486,7 @@ class Mapping:
 
     def uses(self) -> set[tuple[str, tuple[str, ...]]]:
         """(file, key) for every key the mapping writes, reads or sends you to: each file route's, each by-hand route's that
-        names one, each of a bind slot's, the pad's name's, the emulator's, and the shader block's three."""
+        names one, each of a bind slot's, the pad's name's, the emulator's, the shader block's three, and the theme block's."""
         used = {(route.file, route.key) for route in self.settings.values() if route.route == "file"} | self.shows()
         if self.binds is not None:
             used |= {(self.binds.file, key) for keys in self.binds.slots.values() for key in keys}
@@ -462,6 +496,8 @@ class Mapping:
             used.add((self.emulator.file, self.emulator.key))
         if self.shader is not None:
             used |= {(ref.file, ref.key) for ref in self.shader.keys()}
+        if self.theme is not None:
+            used |= {(self.theme.file, key) for key in self.theme.keys()}
         return used
 
 
@@ -482,7 +518,7 @@ def _read_mapping(path: Path) -> tuple[str, dict[str, Any]]:
 
 _MAPPING_BLOCKS = (
     "reviewed", "first_run", "chords", "unbound", "binds", "pad", "data_folder", "by_hand", "emulator", "system_files", "shader",
-    "settings",
+    "theme", "settings",
 )
 
 
@@ -610,6 +646,7 @@ def load_mapping(apps_dir: Path, app: str) -> Mapping | None:
         emulator=block("emulator", lambda d: Emulator(**_map(d))),
         system_files=block("system_files", _system_files_from) or {},
         shader=block("shader", _shader_from),
+        theme=block("theme", lambda d: ThemeKeys(**_map(d))),
     )
 
 
@@ -750,11 +787,32 @@ def _shader_problems(mapping: Mapping, facts: Any, own: dict, settings: dict[str
     return problems
 
 
+def _theme_problems(mapping: Mapping, facts: Facts, own: dict, key_problem: Callable) -> list[str]:
+    """What is wrong with a mapping's theme block against the stored scan."""
+    theme = mapping.theme
+    problems = []
+    if facts.themes is None:
+        problems.append("the stored scan says nothing of themes")
+    if theme.file not in own or own[theme.file].scope is not None:
+        problems.append(f"file: {theme.file} isn't an unscoped file place with its own keys")
+    else:
+        for name, key in (("name", theme.name), *theme.choices.items()):
+            if problem := key_problem(theme.file, key):
+                problems.append(f"{name}: {problem}")
+            elif (type := find_key(facts, theme.file, key).type) != "string":
+                problems.append(f"{name}: {'/'.join(key)} is a {type} key, not a string one")
+    for place in theme.folders:
+        if place not in facts.places or facts.places[place].kind != "folder":
+            problems.append(f"folders: {place} isn't a folder place")
+    return problems
+
+
 def raw_refusal(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str | None:
     """Why `apps.<app>.raw` can't set a key, with what to set instead; None when it can (docs/topics/settings.md#an-apps-
     own-keys). A folder only a pick grants; a key that moves a folder reap has a setting for, which also makes the folder
-    and says what is left behind; the switch a look goes with; a button the by-hand layout names, since two lines would then
-    ask for one button; and any key of a binds file only the app writes."""
+    and says what is left behind; the switch a look goes with; a theme's name and its choices, which are written once the theme
+    is there; a button the by-hand layout names, since two lines would then ask for one button; and any key of a binds file only
+    the app writes."""
     if key.type == "picker_uri":
         return "only a pick in the app grants what this key names, so writing it does nothing"
     for place in facts.places.values():
@@ -763,6 +821,10 @@ def raw_refusal(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> st
                 return f"this key moves the app's {place.purpose} folder; set apps.{app}.settings.folders.{place.purpose}"
     if mapping is not None and mapping.shader is not None and mapping.shader.switch == KeyRef(key.file, key.key):
         return f"reap turns shaders on and off with a look; set apps.{app}.settings.{mapping.shader.setting}"
+    if mapping is not None and mapping.theme is not None and key.file == mapping.theme.file:
+        line = next((name for name, path in (("name", mapping.theme.name), *mapping.theme.choices.items()) if path == key.key), None)
+        if line is not None:
+            return f"reap writes this key once the theme is on the device and has the choice; set apps.{app}.theme.{line}"
     layout = f"apps.{app}.settings.controls.layout"
     if mapping is not None and mapping.lays_out(key.file, key.key):
         return f"reap lists this button with the layout; set {layout}"
@@ -788,6 +850,8 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
                 problems.append(f"system_files.{name}: by_hand says where, so it takes systems, each with needs")
     if mapping.by_hand is not None and mapping.shader is not None:
         problems.append("shader: a by_hand mapping takes no shader block")
+    if mapping.by_hand is not None and mapping.theme is not None:
+        problems.append("theme: a by_hand mapping takes no theme block")
     if stored is None:
         if mapping.by_hand is None or names_more or mapping.refusals:
             problems.append("no stored scan to check the mapping against; without one a mapping says by_hand and nothing that names a file or key")
@@ -877,6 +941,8 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
                     problems.append(f"emulator.prefer.{app}: no command of any system is labelled {label}")
         if mapping.shader is not None:
             problems.extend(f"shader: {problem}" for problem in _shader_problems(mapping, facts, own, settings, key_problem))
+        if mapping.theme is not None:
+            problems.extend(f"theme: {problem}" for problem in _theme_problems(mapping, facts, own, key_problem))
         # a file route writes a button setting's `none` as the mapping's `unbound`, so the two go together
         writes_buttons = any(
             route.route == "file" and (setting := settings.get(name)) is not None and setting.type == "button"
diff --git a/src/reap/data/apps/esde.yaml b/src/reap/data/apps/esde.yaml
index 54c3aa8..9fdbc81 100644
--- a/src/reap/data/apps/esde.yaml
+++ b/src/reap/data/apps/esde.yaml
@@ -2,6 +2,13 @@
 reviewed: {"release": "v3.5.0", "commit": "50e4b600ae533d772bae3ff880d11a09b05dbe84", "version": "3.5.0"}
 first_run: {asks: pick, checked_on: "3.5.0"}
 emulator: {file: gamelist.xml, key: [alternativeEmulator, label]}
+theme:
+  file: es_settings.xml
+  name: Theme
+  choices: {variant: ThemeVariant, color_scheme: ThemeColorScheme, font_size: ThemeFontSize, aspect_ratio: ThemeAspectRatio, transitions: ThemeTransitions}
+  folders: [downloaded_themes, themes]  # ES-DE takes a theme in both from the first
+  describes: capabilities.xml
+  by_hand: Main menu > UI Settings > Theme downloader
 settings:
   controls.layout: {route: file, file: es_settings.xml, key: InputSwapButtons, encoder: text, values: {xbox: "false", nintendo: "true"}}
   controls.on_screen: {route: file, file: es_settings.xml, key: InputTouchOverlay, encoder: text, values: {shown: "true", hidden: "false"}}
diff --git a/tests/test_appdata_theme_block.py b/tests/test_appdata_theme_block.py
new file mode 100644
index 0000000..0971333
--- /dev/null
+++ b/tests/test_appdata_theme_block.py
@@ -0,0 +1,68 @@
+"""The mapping's `theme` block (docs/topics/scanning.md#appyaml-the-mapping), held to ES-DE's shipped stored scan."""
+
+import dataclasses
+
+import pytest
+
+from reap.appdata import Apps, check_mapping, data_dir, find_key, load_mapping, load_settings, load_stored, raw_refusal
+from reap.errors import ConfigError
+
+CFG = "es_settings.xml"
+SETTINGS = load_settings()
+STORED = load_stored(data_dir() / "apps", "esde")
+CHOICES = {"variant": "ThemeVariant", "color_scheme": "ThemeColorScheme", "font_size": "ThemeFontSize", "aspect_ratio": "ThemeAspectRatio",
+           "transitions": "ThemeTransitions"}
+BLOCK = {"file": CFG, "name": "Theme", "choices": CHOICES, "folders": ["downloaded_themes", "themes"], "describes": "capabilities.xml", "by_hand": "Main menu"}
+
+
+def mapping(tmp_path, extra="", **changed):
+    body = "theme:\n" + "".join(f"  {name}: {value}\n" for name, value in {**BLOCK, **changed}.items())
+    (tmp_path / "esde.yaml").write_text("reviewed: {release: v3.5.0, commit: abc, version: '3.5.0'}\n" + body + extra, encoding="utf-8")
+    return load_mapping(tmp_path, "esde")
+
+
+def test_a_theme_block_uses_its_six_keys(tmp_path):
+    got = mapping(tmp_path)
+    check_mapping(got, STORED, SETTINGS)
+    assert got.uses() == {(CFG, (key,)) for key in ("Theme", *CHOICES.values())}
+
+
+@pytest.mark.parametrize("changed, problem", [
+    ({"file": "gamelist.xml"}, "theme: file: gamelist.xml isn't an unscoped file place with its own keys"),
+    ({"name": "Themes"}, "theme: name: es_settings.xml has no key Themes"),
+    ({"choices": {**CHOICES, "variant": "ThemeVariantTriggers"}}, "theme: variant: ThemeVariantTriggers is a bool key, not a string one"),
+    ({"folders": ["themes", "es_settings.xml"]}, "theme: folders: es_settings.xml isn't a folder place"),
+])
+def test_a_theme_block_is_held_to_the_stored_scan(tmp_path, changed, problem):
+    with pytest.raises(ConfigError) as info:
+        check_mapping(mapping(tmp_path, **changed), STORED, SETTINGS)
+    assert problem in str(info.value)
+
+
+def test_a_scan_that_says_nothing_of_themes_and_a_by_hand_mapping_take_no_theme_block(tmp_path):
+    bare = dataclasses.replace(STORED, facts=dataclasses.replace(STORED.facts, themes=None))
+    with pytest.raises(ConfigError, match="theme: the stored scan says nothing of themes"):
+        check_mapping(mapping(tmp_path), bare, SETTINGS)
+    with pytest.raises(ConfigError, match="theme: a by_hand mapping takes no theme block"):
+        check_mapping(mapping(tmp_path, "by_hand: {where: in its menu}\n"), STORED, SETTINGS)
+
+
+@pytest.mark.parametrize("changed, problem", [
+    ({"choices": {"variant": "ThemeVariant"}}, "theme: choices gives a key for each of variant, color_scheme"),
+    ({"describes": "theme/capabilities.xml"}, "theme: describes is a file at the top of a theme's folder"),
+    ({"folders": "themes"}, "theme: folders is a list of places"),
+    ({"by_hand": ""}, "theme: by_hand is non-empty text"),
+])
+def test_a_theme_blocks_shape_is_checked(tmp_path, changed, problem):
+    with pytest.raises(ConfigError) as info:
+        mapping(tmp_path, **changed)
+    assert problem in str(info.value)
+
+
+def test_a_themes_keys_are_no_raw_keys_and_its_language_is():
+    shipped = Apps().mapping("esde")
+    for line, name in {"name": "Theme", **CHOICES}.items():
+        why = raw_refusal("esde", shipped, STORED.facts, find_key(STORED.facts, CFG, (name,)))
+        assert why.endswith(f"set apps.esde.theme.{line}")
+    for name in ("ThemeLanguage", "ThemeVariantTriggers"):
+        assert raw_refusal("esde", shipped, STORED.facts, find_key(STORED.facts, CFG, (name,))) is None
`````

### Task 4: `apps.esde.theme` in the config

**Files:** modify `src/reap/config/validate.py`, `src/reap/config/merge.py`, `tests/test_validate.py`, `tests/test_merge.py`

**Consumes:** `theme_line`, `THEME_CHOICES`, `Mapping.theme`. **Produces:** `run.values["apps"][app]["theme"]`, a map of text with a `name` wherever it holds anything

- [x] **Step 1:** apply the block's `tests/` files. `uv run --isolated --python 3.13 pytest -q tests/test_validate.py tests/test_merge.py`: three of the four new tests fail; the one on raw keys passes already, by Task 3.
- [x] **Step 2:** apply the rest. The same command passes.
- [x] **Step 3:** both suites pass, then commit: `A config can name ES-DE's theme and its choices`

`````diff
diff --git a/src/reap/config/merge.py b/src/reap/config/merge.py
index 88f44ea..b3e63ed 100644
--- a/src/reap/config/merge.py
+++ b/src/reap/config/merge.py
@@ -14,10 +14,15 @@ SourcePath = tuple[str, ...]
 ATOMIC: frozenset[SourcePath] = frozenset({("controller",), ("screen",)})
 
 
-def _afresh(path: SourcePath, value: dict) -> bool:
-    """A look that a tier gives its presets starts afresh there: what the tiers below gave the name is dropped, since
-    their parameters are another preset's (docs/topics/configuration.md#merging)."""
-    return len(path) == 2 and path[0] == "shaders" and "presets" in value
+def _afresh(path: SourcePath, held: dict, value: dict) -> bool:
+    """What a tier starts afresh, dropping what the tiers below gave (docs/topics/configuration.md#merging): a look it gives its
+    presets, since their parameters are another preset's, and a theme where it names another than they did, since their choices
+    are that theme's."""
+    if len(path) == 2 and path[0] == "shaders":
+        return "presets" in value
+    if len(path) == 3 and path[0] == "apps" and path[2] == "theme" and "name" in held and "name" in value:
+        return str(held["name"]).casefold() != str(value["name"]).casefold()
+    return False
 
 
 def _adds(path: SourcePath) -> bool:
@@ -50,7 +55,7 @@ def _merge(target: dict, sources: dict, data: dict, prefix: SourcePath, label: s
     for key, value in data.items():
         path = prefix + (key,)
         if isinstance(value, dict) and path not in ATOMIC:
-            if not isinstance(target.get(key), dict) or _afresh(path, value):
+            if not isinstance(target.get(key), dict) or _afresh(path, target[key], value):
                 _forget(sources, path)
                 target[key] = {}
             if not value and not target[key]:
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index d5f083f..a2a7191 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -10,6 +10,7 @@ from typing import Any, Callable, Collection, Iterable
 from reap.appdata import (
     NO_SHADER,
     CARD_REFUSED,
+    THEME_CHOICES,
     Apps,
     CoreOption,
     Setting,
@@ -28,6 +29,7 @@ from reap.appdata import (
     resolve_preset,
     screen_from,
     shader_name,
+    theme_line,
 )
 from reap.config.library import KINDS, STORAGES, command_words, library_of
 from reap.config.match import match_tier
@@ -51,11 +53,12 @@ GONE_KEYS = {("pack", "variant"): "the pack has shipped one file since v8.0.0; r
 ENTRY_KEYS = {
     "chipsets": ("description", "soc_models"),
     "systems": ("enabled", "emulator", "core", "settings", "options", "library"),
-    "apps": ("pack_id", "package", "source", "install", "hold", "settings", "raw", "data_folder"),
+    "apps": ("pack_id", "package", "source", "install", "hold", "settings", "raw", "data_folder", "theme"),
     "cores": ("builds", "settings", "options"),
 }
 LIBRARY_KEYS = ("command", "copy", "artwork", "keep_free")
 SYSTEM_LIBRARY_KEYS = ("set",)
+THEME_LINES = ("name", *THEME_CHOICES)  # what `apps.<app>.theme` holds
 SHADER_KEYS = ("presets", "parameters")  # what a look in the table of shader names holds
 NO_SET = "none"  # the `system_set` that turns nothing on
 BUILD_KEYS = ("id", "min_gles")
@@ -254,6 +257,8 @@ def _check_entries(kind, value, path, problems, *, user, system_ids, settings, a
                 _check_options(val, f"{here}.options", problems, core=name if kind == "cores" else None, apps=apps)
             elif key == "data_folder":
                 _check_data_folder(val, here, name, problems, apps)
+            elif key == "theme":
+                _check_theme(val, f"{here}.theme", name, problems, apps)
             elif key == "library":
                 _check_system_library(val, f"{here}.library", problems)
 
@@ -532,6 +537,25 @@ def _check_data_folder(value, here, app, problems, apps) -> None:
                 problems.add(f"{path}: {refusal.why}")
 
 
+def _check_theme(value, path, app, problems, apps) -> None:
+    """A tier's `apps.<app>.theme`, for an app whose mapping has a theme block (docs/topics/settings.md#es-des-theme): its name and its
+    choices by their form. Whether the theme is there and has them is for the settings step to see on the device."""
+    try:
+        mapping = apps.mapping(app)
+    except ConfigError:  # one that doesn't load is that app's problem in `plan`
+        return
+    if mapping is None or mapping.theme is None:
+        problems.add(f"{path}: `{app}` has no theme that reap can set")
+    elif not isinstance(value, dict):
+        problems.add(f"{path}: expected a map, such as {{name: {apps.stored(app).facts.themes.fallback}}}")
+    else:
+        for key, val in value.items():
+            if key not in THEME_LINES:
+                problems.unknown(path, key, THEME_LINES)
+            elif (message := theme_line(apps.stored(app).facts.themes, key, val)) is not None:
+                problems.add(f"{path}.{key}: {message}")
+
+
 def _check_profiles(value, path, problems, *, user, system_ids, system_sets, settings, apps) -> None:
     if not isinstance(value, list):
         problems.add(f"{path}: expected a list of profiles")
@@ -695,6 +719,8 @@ def validate_resolved(
             problems.add(f"apps.{key}: needs a pack_id, a source, or a package (for an app that comes only from extra-apks/)")
         elif "package" not in spec and not is_package_name(str(spec.get("pack_id", ""))):
             problems.add(f"apps.{key}: `pack_id` {spec.get('pack_id')!r} is not a package name, so `package` is required")
+        if spec.get("theme") and "name" not in spec["theme"]:
+            problems.add(f"apps.{key}.theme: needs a `name`; a choice is one that theme has")
     for setting in settings.values():
         if not (setting.device_wide or setting.group == "folders" or setting.input is not None):
             continue  # no value means reap doesn't manage it
diff --git a/tests/test_merge.py b/tests/test_merge.py
index 76dea50..708e905 100644
--- a/tests/test_merge.py
+++ b/tests/test_merge.py
@@ -46,3 +46,16 @@ def test_an_empty_map_names_the_layer_that_set_it():
     merged = merge_layers([Layer(1, "a", {"x": {"y": 1}}), Layer(4, "b", {"x": {}, "z": {}})])
     assert merged.values == {"x": {"y": 1}, "z": {}}
     assert merged.sources == {("x", "y"): "a", ("z",): "b"}
+
+
+def test_a_tier_that_names_another_theme_starts_its_choices_afresh():
+    def theme(*tiers):
+        merged = merge_layers([Layer(4 + n, str(n), {"apps": {"esde": {"theme": each}}}) for n, each in enumerate(tiers)])
+        return merged.values["apps"]["esde"]["theme"], merged.sources
+
+    below = {"name": "slate-es-de", "variant": "withVideos", "color_scheme": "dark"}
+    assert theme(below, {"variant": "withoutVideos"})[0] == {**below, "variant": "withoutVideos"}
+    assert theme(below, {"name": "Slate-ES-DE"})[0] == {**below, "name": "Slate-ES-DE"}  # the same one, to ES-DE
+    values, sources = theme(below, {"name": "linear-es-de", "color_scheme": "oled"})
+    assert values == {"name": "linear-es-de", "color_scheme": "oled"} and ("apps", "esde", "theme", "variant") not in sources
+    assert theme({"color_scheme": "dark"}, {"name": "slate-es-de"})[0] == {"color_scheme": "dark", "name": "slate-es-de"}
diff --git a/tests/test_validate.py b/tests/test_validate.py
index a8f0bbe..33bf436 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -534,3 +534,34 @@ def test_games_to_copy_need_a_rom_folder():
         resolved({"command": "copy-library"})
     resolved({"command": "copy-library", "copy": ["system_files"]})
     resolved({"copy": ["games"]})  # with no command nothing is copied
+
+
+def test_a_theme_is_a_name_and_its_choices_for_an_app_that_takes_one():
+    fine = {"name": "slate-es-de", "variant": "withVideos", "aspect_ratio": "16:9", "transitions": "automatic"}
+    validate_layer({"apps": {"esde": {"theme": fine}}}, "config.yaml", user=True, system_ids=IDS)
+    message = problems({"apps": {
+        "esde": {"theme": {"name": "themes/slate-es-de", "varient": "x", "aspect_ratio": 969}}, "ppsspp": {"theme": fine}, "duckstation": {"theme": fine}}})
+    assert "apps.esde.theme.name: expected the name of the theme's folder, such as linear-es-de, not a path" in message
+    assert "apps.esde.theme: unknown key `varient` (did you mean `variant`?)" in message
+    assert "apps.esde.theme.aspect_ratio: expected text, not 969; YAML reads an unquoted" in message and "4:3 as a number), so quote it" in message
+    for app in ("ppsspp", "duckstation"):
+        assert f"apps.{app}.theme: `{app}` has no theme that reap can set" in message
+    assert "apps.esde.theme: expected a map, such as {name: linear-es-de}" in problems({"apps": {"esde": {"theme": "slate-es-de"}}})
+
+
+def test_a_themes_keys_are_refused_under_raw_with_where_they_go():
+    message = problems({"apps": {"esde": {"raw": {"es_settings.xml": {"Theme": "slate-es-de", "ThemeVariant": "withVideos"}}}}})
+    assert "apps.esde.raw.es_settings.xml.Theme: reap writes this key once" in message and "set apps.esde.theme.name" in message
+    assert "set apps.esde.theme.variant" in message
+    validate_layer({"apps": {"esde": {"raw": {"es_settings.xml": {"ThemeLanguage": "en_US", "ThemeVariantTriggers": False}}}}},
+                   "config.yaml", user=True, system_ids=IDS)
+
+
+def test_a_themes_choice_needs_its_name_once_the_tiers_have_merged(tmp_path):
+    def resolved(theme):
+        validate_resolved({"apps": {"esde": {"package": "org.es_de.frontend", "theme": theme}}}, "config for S1", settings={})
+
+    resolved({})
+    resolved({"name": "slate-es-de"})
+    with pytest.raises(ConfigError, match="apps.esde.theme: needs a `name`; a choice is one that theme has"):
+        resolved({"variant": "withVideos"})
`````

### Task 5: the theme found on the device, and its keys

**Files:** create `src/reap/settings/theme.py`, `tests/test_settings_theme.py`; modify `src/reap/settings/step.py`

**Consumes:** `ThemeKeys`, `Themes`, `read_capabilities`, `Reads`. **Produces:** `theme_wanted(reads, keys, given) -> ThemeWanted(items, problems)`; `only_planned(files, planned) -> (files, what was left out)`

- [x] **Step 1:** apply the block's `tests/` files. `uv run --isolated --python 3.13 pytest -q tests/test_settings_theme.py` fails.
- [x] **Step 2:** apply the rest. The same command passes.
- [x] **Step 3:** both suites pass, then commit: `reap chooses ES-DE's theme and its looks once the theme is on the device`

`````diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 262a970..b3139f7 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -47,6 +47,7 @@ from reap.settings.scoped import (
 )
 from reap.settings.shaders import begin
 from reap.settings.system_files import _count_files, _loose_notes, _system_files, system_files_to_come
+from reap.settings.theme import only_planned, theme_wanted
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for, your_folder
 
 sleep = time.sleep  # every wait; tests replace it
@@ -478,6 +479,13 @@ class SettingsStep:
             wanted = [
                 replace(item, label=labels.get(item.ref, item.label)) if isinstance(item, Instruction) else item for item in wanted
             ]
+            given = (run.values["apps"].get(key) or {}).get("theme")
+            if mapping.theme is not None and given and not any(within(stored.facts, mapping.theme.file, place) for place in pending):
+                # in a pending place its file waits for a pick, which a note says, and so does a theme in there
+                theme = theme_wanted(reads, mapping.theme, given)
+                wanted += theme.items
+                work.notes += [item.text for item in theme.items if isinstance(item, Note)]
+                work.problems += theme.problems
             wanted += _system_files(run, reads, work, yours, rom_folders)
             missing = _own_missing(reads, wanted, pending)
             shown_roms = _plain(whole).removeprefix(f"{_plain(storage)}/") if whole is not None else None
@@ -678,6 +686,7 @@ class SettingsStep:
         outcomes = [Outcome(False, problem) for problem in now.problems]
         if now.waits:
             outcomes.append(Outcome(True, now.waits, pending=True))
+        now.files, late = only_planned(now.files, planned.files)
         files = {(file.place, file.scoped) for file in planned.files}  # a scoped place's by each of its files
         labels = {instruction.label for instruction in planned.instructions}
         extra = [file for file in now.files if (file.place, file.scoped) not in files]
@@ -686,7 +695,7 @@ class SettingsStep:
             extra = [file for file in extra if not (file.created or file.scoped is not None)]
             outcomes.append(Outcome(True, f"{key}: its per-core and per-system files follow on the next run; run reap again",
                                     pending=True))
-        unplanned = [file.shown for file in extra]
+        unplanned = [file.shown for file in extra] + late
         unplanned += [instruction.text for instruction in now.instructions if instruction.label not in labels]
         current = {(file.place, file.scoped) for file in now.files}
         for file in planned.files:  # what the plan listed and is no longer reap's to write: you changed it since
diff --git a/src/reap/settings/theme.py b/src/reap/settings/theme.py
new file mode 100644
index 0000000..ed74e0e
--- /dev/null
+++ b/src/reap/settings/theme.py
@@ -0,0 +1,99 @@
+"""The theme a frontend is to use, `apps.<app>.theme` (docs/topics/writing.md#a-frontends-theme), for the settings step: found in the
+folders the app keeps themes in, its choices checked against what it declares, and its keys wanted only once it is there, since a
+frontend replaces the name of a theme it can't find. Which keys, folders and file is the mapping's `theme` block's to say."""
+
+from __future__ import annotations
+
+from dataclasses import dataclass, replace
+
+from reap.appdata import THEME_CHOICES, Theme, ThemeKeys, UnreadableTheme, read_capabilities
+from reap.errors import DeviceError
+from reap.settings.files import FileWork, Reads, _listing
+from reap.settings.wanted import Instruction, KeyChange, Note
+
+_LABEL = "theme."  # what a change to one of the theme's keys is labelled with, before the config's word for it
+
+
+@dataclass(frozen=True)
+class _Found:
+    """A theme the app has: its folder's name, as it is spelled there, and what it declares."""
+
+    name: str
+    theme: Theme
+
+
+@dataclass
+class ThemeWanted:
+    """What comes of `apps.<app>.theme` on this device: the keys to write, or what is yours to do and a note; and what is wrong."""
+
+    items: list[KeyChange | Instruction | Note]
+    problems: list[str]
+
+
+def _in_folders(reads: Reads, keys: ThemeKeys, name: str) -> str | None:
+    """The folder of the theme called `name`, in any case, in the first of the app's places that has one. A folder that lacks the file
+    that describes a theme isn't one: a download that was cut short, say."""
+    for place in keys.folders:
+        folder = reads.located(place).path
+        if folder is None or not reads.exists(folder):
+            continue
+        for each in _listing(reads.dev, folder):
+            if each.casefold() == name.casefold() and reads.exists(f"{folder}/{each}/{keys.describes}"):
+                return f"{folder}/{each}"
+    return None
+
+
+def _find(reads: Reads, keys: ThemeKeys, name: str) -> _Found | None:
+    """The theme as the app would load it: a copy in one of its folders, else the one it ships. None where it has neither."""
+    themes = reads.facts.themes
+    folder = _in_folders(reads, keys, name)
+    if folder is not None:
+        text = reads.dev.read(f"{folder}/{keys.describes}").decode("utf-8-sig", errors="replace")
+        try:
+            return _Found(folder.rsplit("/", 1)[-1], read_capabilities(text, themes.words))
+        except UnreadableTheme as exc:
+            raise UnreadableTheme(f"{folder}/{keys.describes}: {exc}") from exc
+    if name.casefold() == themes.fallback.casefold():
+        return _Found(themes.fallback, themes.bundled[themes.fallback])
+    return None
+
+
+def _no_such(app: str, found: _Found, choice: str, value: str, takes: tuple[str, ...]) -> str:
+    """What is wrong with a choice the theme doesn't take, with the names it does."""
+    what = choice.replace("_", " ")
+    listed = f"it has: {', '.join(takes)}" if takes else "it has none to choose from"
+    if found.theme.holds_back(choice, value):
+        return f"{app}: {found.name} keeps its {what} '{value}' for itself, so it can't be chosen; {listed}"
+    return f"{app}: {found.name} has no {what} '{value}'; {listed}"
+
+
+def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str]) -> ThemeWanted:
+    """`given` is the config's `apps.<app>.theme`, checked by its form as it loaded."""
+    app, line = reads.app, f"apps.{reads.app}.theme"
+    if "name" not in given:
+        return ThemeWanted([], [])
+    try:
+        found = _find(reads, keys, given["name"])
+    except (DeviceError, UnreadableTheme) as exc:
+        return ThemeWanted([], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"])
+    if found is None:
+        name = given["name"]
+        get = Instruction("theme", f"theme: {keys.by_hand}: download {name}", repeats=True)
+        return ThemeWanted([get, Note(f"{app}: its theme's settings wait for {name} to be on the device")], [])
+    wanted = ThemeWanted([KeyChange(keys.file, keys.name, found.name, f"{_LABEL}name", why=line)], [])
+    for choice in [choice for choice in THEME_CHOICES if choice in given]:
+        takes = found.theme.takes(choice, reads.facts.themes.words)
+        if given[choice] in takes:
+            wanted.items.append(KeyChange(keys.file, keys.choices[choice], given[choice], f"{_LABEL}{choice}", why=line))
+        else:
+            wanted.problems.append(_no_such(app, found, choice, given[choice], takes))
+    return wanted
+
+
+def only_planned(files: list[FileWork], planned: list[FileWork]) -> tuple[list[FileWork], list[str]]:
+    """`files` without each of the theme's keys that `plan` didn't list, and what those are: a theme can arrive, or be updated, between
+    the two, and you see every change before it is made."""
+    listed = {(change.file, change.key) for file in planned for change in file.changes}
+    late = [change for file in files for change in file.changes if change.label.startswith(_LABEL) and (change.file, change.key) not in listed]
+    kept = [replace(file, changes=[change for change in file.changes if change not in late]) for file in files]
+    return [file for file in kept if file.changes], [f"{change.file} {'/'.join(change.key)}" for change in late]
diff --git a/tests/test_settings_theme.py b/tests/test_settings_theme.py
new file mode 100644
index 0000000..c32126e
--- /dev/null
+++ b/tests/test_settings_theme.py
@@ -0,0 +1,191 @@
+"""ES-DE's theme from `apps.esde.theme` to its settings file, on a simulated device (docs/topics/writing.md#a-frontends-theme)."""
+
+import pytest
+
+from reap.errors import DeviceError
+from reap.run import Outcome
+from reap.settings.step import SettingsStep
+from tests.test_settings_formats import ES
+from tests.test_settings_step import (
+    ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, key_of, nova_device, planned, set_lines,
+)
+
+DOWNLOADED = f"{STORAGE}/Android/data/{ESDE}/files/themes"
+BY_HAND = f"{STORAGE}/ES-DE/themes"
+GET = "theme: Main menu > UI Settings > Theme downloader: download made-up-es-de"
+WAITS = "esde: its theme's settings wait for made-up-es-de to be on the device"
+MADE_UP = b"""<!-- a made-up theme -->
+<themeCapabilities>
+    <aspectRatio>16:9</aspectRatio>
+    <fontSize>medium</fontSize>
+    <colorScheme name="dark"/><colorScheme name="light"/>
+    <variant name="grid"/><variant name="list"/><variant name="noGameMedia"><selectable>false</selectable></variant>
+    <transitions name="quick"><systemToSystem>instant</systemToSystem></transitions>
+    <suppressTransitionProfiles><entry>builtin-fade</entry></suppressTransitionProfiles>
+</themeCapabilities>
+"""
+
+
+@pytest.fixture
+def opened():
+    """A Nova where ES-DE has been set up, its data and ROM folders picked, with no theme but the one that ships in it."""
+    dev = nova_device()
+    dev.switch = "1"
+    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
+    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
+    dev.grant_table = (f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
+                       f"    UriPermission{{3c4d {TREE}primary%3AROMs [user 0]}}\n")
+    dev.remote_files.update({ES_SETTINGS: ES, f"{STORAGE}/ROMs/.nomedia": b""})
+    return dev
+
+
+def themed(tmp_path, dev, theme, outcome="unchanged", step=None):
+    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))], step=step,
+              config=f"apps: {{obtainium: {{install: false}}, esde: {{theme: {theme}}}}}\n")
+    b.plan = b.step.plan(b.run, b.earlier)
+    return b
+
+
+def changes(plan):
+    """Each key listed, with what it goes from and to, and why."""
+    return {key_of(line): line[90:].strip() for line in set_lines(plan)}
+
+
+def test_a_theme_that_is_there_is_chosen_with_its_choices_and_a_second_plan_is_quiet(tmp_path, opened):
+    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
+    theme = "{name: made-up-es-de, variant: list, color_scheme: dark, font_size: medium, aspect_ratio: '16:9', transitions: builtin-slide}"
+    b = themed(tmp_path, opened, theme)
+    assert b.plan.problems == [] and b.plan.notes == [] and b.plan.asked == []
+    assert changes(b.plan) == {
+        "Theme": "(absent) -> 'made-up-es-de'   (apps.esde.theme)", "ThemeVariant": "(absent) -> 'list'   (apps.esde.theme)",
+        "ThemeColorScheme": "(absent) -> 'dark'   (apps.esde.theme)",
+        "ThemeFontSize": "(absent) -> 'medium'   (apps.esde.theme)", "ThemeAspectRatio": "(absent) -> '16:9'   (apps.esde.theme)",
+        "ThemeTransitions": "(absent) -> 'builtin-slide'   (apps.esde.theme)",
+    }
+    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 6 keys in es_settings.xml")]
+    written = opened.remote_files[ES_SETTINGS]
+    assert b'<string name="Theme" value="made-up-es-de" />' in written and b'<string name="ThemeVariant" value="list" />' in written
+    again = themed(tmp_path, opened, theme).plan
+    assert again.lines == [] and not again.changes
+
+
+def test_a_theme_that_isnt_there_is_yours_to_get_on_every_run_and_none_of_its_keys_is_written(tmp_path, opened):
+    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/theme.xml"] = b"<theme/>"  # a download that was cut short
+    for _run in range(2):
+        b = themed(tmp_path, opened, "{name: made-up-es-de, variant: list}")
+        assert b.plan.lines == [f"  {'by hand':<16} {'esde':<14} {GET}"] and b.plan.notes == [WAITS] and b.plan.problems == []
+        assert [(each.text, each.unseen) for each in b.plan.asked] == [(GET, False)]
+        assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, f"esde: {GET}", pending=True)]
+        assert opened.remote_files[ES_SETTINGS] == ES
+    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
+    b = themed(tmp_path, opened, "{name: made-up-es-de, variant: list}")
+    assert set(changes(b.plan)) == {"Theme", "ThemeVariant"} and b.plan.asked == [] and b.plan.notes == []
+
+
+def test_the_rest_of_the_file_is_written_while_the_theme_waits(tmp_path, opened):
+    b = themed(tmp_path, opened, "{name: made-up-es-de}, settings: {controls: {layout: nintendo}}")
+    assert list(changes(b.plan)) == ["InputSwapButtons"]
+    assert b.step.apply(b.run, b.plan, b.earlier) == [
+        Outcome(True, "esde: wrote 1 key in es_settings.xml"), Outcome(True, f"esde: {GET}", pending=True)]
+
+
+def test_a_theme_gone_between_plan_and_apply_isnt_written(tmp_path, opened):
+    path = f"{DOWNLOADED}/made-up-es-de/capabilities.xml"
+    opened.remote_files[path] = MADE_UP
+    b = themed(tmp_path, opened, "{name: made-up-es-de}")
+    del opened.remote_files[path]
+    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(False, f"esde: {GET}: not in the plan; run plan again")]
+    assert opened.remote_files[ES_SETTINGS] == ES
+
+
+@pytest.mark.parametrize("more, written", [("", []), (", settings: {controls: {layout: nintendo}}", [Outcome(True, "esde: wrote 1 key in es_settings.xml")])])
+def test_a_theme_that_comes_between_plan_and_apply_waits_for_a_plan_that_shows_it(tmp_path, opened, more, written):
+    b = themed(tmp_path, opened, "{name: made-up-es-de, variant: list}" + more)
+    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
+    unplanned = [Outcome(False, f"esde: es_settings.xml {key}: not in the plan; run plan again") for key in ("Theme", "ThemeVariant")]
+    assert b.step.apply(b.run, b.plan, b.earlier) == [*unplanned, *written]
+    assert b"made-up-es-de" not in opened.remote_files[ES_SETTINGS]
+
+
+def test_a_theme_in_a_data_folder_still_to_be_picked_isnt_asked_for_again(tmp_path, opened):
+    opened.remote_files[f"{BY_HAND}/made-up-es-de/capabilities.xml"] = MADE_UP
+    moved, theme = f"{STORAGE}/Emulators/ES-DE", "{name: made-up-es-de, variant: list}, data_folder: Emulators/ES-DE"
+    b = themed(tmp_path, opened, theme, step=SettingsStep(move_files=True))
+    b.step.apply(b.run, b.plan, b.earlier)
+    assert f"{moved}/themes/made-up-es-de/capabilities.xml" in opened.remote_files
+    again = b.step.plan(b.run, b.earlier)  # its files are there, and ES-DE hasn't been given the folder
+    assert [each.text for each in again.asked] == [f"pick {moved} as esde's data folder"] and WAITS not in again.notes
+
+
+@pytest.mark.parametrize("theme, key, problem", [
+    ("variant: carousel", "ThemeVariant", "esde: made-up-es-de has no variant 'carousel'; it has: grid, list"),
+    ("variant: noGameMedia", "ThemeVariant", "esde: made-up-es-de keeps its variant 'noGameMedia' for itself, so it can't be chosen; it has: grid, list"),
+    ("color_scheme: Dark", "ThemeColorScheme", "esde: made-up-es-de has no color scheme 'Dark'; it has: dark, light"),
+    ("aspect_ratio: '4:3'", "ThemeAspectRatio", "esde: made-up-es-de has no aspect ratio '4:3'; it has: automatic, 16:9"),
+    ("transitions: builtin-fade", "ThemeTransitions",
+     "esde: made-up-es-de has no transitions 'builtin-fade'; it has: automatic, quick, builtin-instant, builtin-slide"),
+])
+def test_a_choice_the_theme_hasnt_got_is_a_problem_and_the_others_are_written(tmp_path, opened, theme, key, problem):
+    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
+    b = themed(tmp_path, opened, f"{{name: made-up-es-de, font_size: medium, {theme}}}")
+    assert b.plan.problems == [problem] and b.plan.failed
+    assert set(changes(b.plan)) == {"Theme", "ThemeFontSize"} and key not in changes(b.plan)
+    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(False, problem), Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
+
+
+def test_the_theme_that_ships_is_checked_against_the_stored_scan_and_a_copy_on_the_device_goes_before_it(tmp_path, opened):
+    b = themed(tmp_path / "a", opened, "{name: linear-es-de, color_scheme: oled, variant: grid}")
+    assert list(changes(b.plan)) == ["ThemeColorScheme"]  # it is ES-DE's theme already
+    [problem] = b.plan.problems
+    assert problem.startswith("esde: linear-es-de has no variant 'grid'; it has: textlistWithVideos, ")
+    opened.remote_files[f"{BY_HAND}/linear-es-de/capabilities.xml"] = MADE_UP
+    b = themed(tmp_path / "b", opened, "{name: linear-es-de, variant: grid}")
+    assert b.plan.problems == [] and list(changes(b.plan)) == ["ThemeVariant"]
+
+
+def test_of_two_copies_the_downloaders_is_the_one_es_de_loads(tmp_path, opened):
+    opened.remote_files[f"{BY_HAND}/made-up-es-de/capabilities.xml"] = MADE_UP.replace(b'"grid"', b'"older"')
+    assert themed(tmp_path / "a", opened, "{name: made-up-es-de, variant: older}").plan.problems == []
+    opened.remote_files[f"{DOWNLOADED}/made-up-es-de/capabilities.xml"] = MADE_UP
+    b = themed(tmp_path / "b", opened, "{name: made-up-es-de, variant: older}")
+    assert b.plan.problems == ["esde: made-up-es-de has no variant 'older'; it has: grid, list"]
+
+
+def test_the_name_is_written_as_the_folder_has_it(tmp_path, opened):
+    opened.remote_files[f"{DOWNLOADED}/Made-Up-es-de/capabilities.xml"] = MADE_UP
+    b = themed(tmp_path, opened, "{name: made-up-es-de}")
+    assert changes(b.plan)["Theme"].startswith("(absent) -> 'Made-Up-es-de'")
+
+
+@pytest.mark.parametrize("held, why", [(b"<themeCapabilities>", "not well-formed XML"), (b"<theme/>", "its root is theme, not themeCapabilities")])
+def test_a_theme_reap_cant_follow_is_a_problem_and_nothing_of_it_is_written(tmp_path, opened, held, why):
+    path = f"{DOWNLOADED}/made-up-es-de/capabilities.xml"
+    opened.remote_files[path] = held
+    b = themed(tmp_path, opened, "{name: made-up-es-de}")
+    [problem] = b.plan.problems
+    assert f"{path}: {why}" in problem and b.plan.lines == [] and b.plan.asked == []
+
+
+def test_a_themes_folder_that_cannot_be_listed_is_a_problem(tmp_path, opened):
+    opened.remote_dirs.add(DOWNLOADED)
+
+    def refuse(command):
+        raise DeviceError("NOVA0001: ls: Permission denied")
+
+    opened.on(f"ls -A1 {DOWNLOADED}", refuse)
+    b = themed(tmp_path, opened, "{name: made-up-es-de}")
+    assert b.plan.problems == ["esde: its theme's settings aren't written, since reap can't tell what the theme has: NOVA0001: ls: Permission denied"]
+
+
+def test_a_themes_folder_that_isnt_there_isnt_listed(tmp_path, opened):  # a device refuses `ls` on one
+    themed(tmp_path, opened, "{name: made-up-es-de}")
+    assert not [command for command in opened.commands if command.startswith("ls -A1 ")]
+
+
+def test_before_es_de_was_ever_opened(tmp_path):
+    b = themed(tmp_path / "a", nova_device(), "{name: linear-es-de, color_scheme: oled}", outcome="install")
+    got = changes(b.plan)
+    assert got["Theme"] == "(absent) -> 'linear-es-de'   (apps.esde.theme)" and got["ThemeColorScheme"] == "(absent) -> 'oled'   (apps.esde.theme)"
+    b = themed(tmp_path / "b", nova_device(), "{name: made-up-es-de}, settings: {controls: {layout: nintendo}}", outcome="install")
+    assert list(changes(b.plan)) == ["InputSwapButtons"] and WAITS in b.plan.notes
+    assert GET in [each.text for each in b.plan.asked]
`````

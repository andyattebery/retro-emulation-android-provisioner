# Obtainium's scanner: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development to carry this out task by task.

**Goal:** piece 1 of `plans/2026-12-31-obtainium-settings-design.md`: reap reads Obtainium's settings and its file import from its source, and
nothing a user of `reap plan` sees changes.

**Architecture:** a Dart reader that works on tokens (`scan/apps/dart.py`), a scanner on it (`scan/apps/obtainium.py`), one new place fact,
`read`, and a mapping that holds only its review, which the settings step and the check of raw keys pass over.

**Tech stack:** Python 3.11 and 3.13, pytest; `git` for the scan. No new dependency.

**Status:** built. An independent review then had the scanner compare more of the source whole, so `dart.py`, `obtainium.py` and their tests in the repository are
stricter than the code below, which is as it was pre-flighted ([Pre-flight](#pre-flight)). The task file says what the review found.

## Global constraints

- Only piece 1. No `obtainium.github_token`, no file import, no device.
- No stored-file `format` number changes, and no other app's stored scan changes.
- No golden or expected-output tests; tests need no network.
- Docs hold current facts only. They changed first, in this plan's own commit.
- Commits on this branch only: a subject line, no body, no trailers. No push, merge or rebase.
- Each diff below is against the commit before its task. New files are given whole.

## The pieces and the flow

```
reap-scan apps scan obtainium
  newest   defaults.yaml's source for Obtainium ─► GitHub's pick ─► the tag's commit
  scan     lib/**/*.dart ─► dart.Source (tokens) ─► each setting: key, type, default, secret, saved
                                                 ─► import: carries `settings`, read {when, steps, says, confirm}
                                                 ─► app_data, and what applist.py goes by, pinned
           pubspec.yaml, build.gradle.kts ─► version, build
  accept   obtainium.scan.json + obtainium.yaml (its review alone)
```

## Task 1: the place fact `read`

**Files:** modify `src/reap/appdata/scan.py`, `src/reap/appdata/__init__.py`, `src/reap/scan/compare.py`; test `tests/test_appdata.py`, `tests/test_scan_compare.py`.

**Produces:** `Read(when, steps=(), says=None, confirm=None)` from `reap.appdata`, and `Place.read`.

- [ ] Apply the tests, and see them fail (`Read` can't be imported):

````diff
diff --git i/tests/test_appdata.py w/tests/test_appdata.py
index 42cf11a..42a607b 100644
--- i/tests/test_appdata.py
+++ w/tests/test_appdata.py
@@ -31,6 +31,7 @@ from reap.appdata import (
     NeededFile,
     PadName,
     Place,
+    Read,
     Refusal,
     Reviewed,
     Screen,
@@ -525,6 +526,39 @@ def test_a_settings_copy_says_what_it_carries_and_when_it_is_written(tmp_path):
     assert load_stored(tmp_path, "app") == stored
 
 
+def test_a_settings_copy_says_when_the_app_reads_it(tmp_path):
+    asked = Read("asked", ("Settings", "Import"), {"one": "Took {n} app", "other": "Took {n} apps"}, "Continue")
+    by_itself = settings_copy(written=None, read=Read("unset"), at=(Alternative("app_external", "once.json"),))
+    stored = StoredScan("app", SOURCE, with_copies(asked=settings_copy(written=None, read=asked), once=by_itself))
+    text = dump_stored(stored)
+    assert '"read": {"when": "asked", "steps": ["Settings", "Import"], "says": {"one": "Took {n} app", "other": "Took {n} apps"}, "confirm": "Continue"}}' in text
+    assert '"read": {"when": "unset"}}' in text and "read" not in place_json(settings_copy())
+    (tmp_path / "app.scan.json").write_text(text, encoding="utf-8")
+    assert load_stored(tmp_path, "app") == stored
+
+
+def test_when_a_settings_copy_is_read_is_checked():
+    with pytest.raises(ValueError, match="only a copy says when it is read"):
+        Place("file", at=(Alternative("none"),), read=Read("unset"))
+    with pytest.raises(ValueError, match="when must be one of unset, asked"):
+        Read("always")
+    for fields in ({"when": "asked"}, {"when": "unset", "steps": ("Import",)}, {"when": "unset", "confirm": "Continue"}):
+        with pytest.raises(ValueError, match="asked has the steps that ask, and unset has nothing more"):
+            Read(**fields)
+    for fields, problem in (({"steps": ("",)}, "steps are labels"), ({"says": {"other": "{n}"}}, "says is a text"),
+                            ({"says": {"one": "one", "other": "{n}"}}, "says is a text"), ({"confirm": ""}, "confirm is a button's label")):
+        with pytest.raises(ValueError, match=problem):
+            Read("asked", **{"steps": ("Import",), **fields})
+
+
+def test_a_mapping_with_only_its_review_sets_nothing(tmp_path):
+    save_reviewed(tmp_path, "app", Reviewed("v1", "c", "1"))
+    assert load_mapping(tmp_path, "app").sets_nothing
+    for line in ("first_run: {asks: nothing, checked_on: '1'}", "by_hand: {where: in its settings}", "unbound: '0'"):
+        (tmp_path / "other.yaml").write_text(line, encoding="utf-8")
+        assert not load_mapping(tmp_path, "other").sets_nothing, line
+
+
 def test_a_place_says_that_the_app_makes_its_file_only_as_it_saves(tmp_path):
     late = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "late.ini"),), made="on_save")
     stored = StoredScan("app", SOURCE, Facts(FACTS.build, "1", {"late.ini": late}, None, (Key("late.ini", ("k",), "int"),)))
diff --git i/tests/test_scan_compare.py w/tests/test_scan_compare.py
index ac5f959..ac0943f 100644
--- i/tests/test_scan_compare.py
+++ w/tests/test_scan_compare.py
@@ -1,7 +1,7 @@
 from dataclasses import replace
 
 from reap.appdata import (
-    Alternative, BiosFile, Build, Carried, Command, Facts, Input, Native, Place, Scan, Key, Source, StoredScan, System, Theme, ThemeChoice, Themes,
+    Alternative, BiosFile, Build, Carried, Command, Facts, Input, Native, Place, Read, Scan, Key, Source, StoredScan, System, Theme, ThemeChoice, Themes,
     ThemeWords, Written, place_item, key_item, system_item, theme_item,
 )
 from reap.scan.compare import compare, reproduce
@@ -211,6 +211,15 @@ def test_a_changed_holds_is_reported():
     ]
 
 
+def test_how_a_settings_copy_is_asked_for_is_compared():
+    def places(*steps):
+        return {"a.cfg": FILE, "copy": Place("file", format="json", keys_from="carried", at=(Alternative("none"),), carries=(Carried("a.cfg", ()),), read=Read("asked", steps))}
+
+    stored = StoredScan("app", STORED.source, make_scan({"speed": ("int", "1")}, places=places("Settings", "Import")).facts)
+    report = compare("app", "v2", "c2c2c2c2", stored, make_scan({"speed": ("int", "1")}, places=places("Settings", "Restore")), set())
+    assert report.changed == ['place copy: read {"when": "asked", "steps": ["Settings", "Import"]} -> {"when": "asked", "steps": ["Settings", "Restore"]} (Paths.java:3)']
+
+
 def test_what_a_settings_copy_carries_and_when_it_is_written_are_compared():
     copy = Place("file", format="json", keys_from="carried", at=(Alternative("app_external", "copy.json"),), carries=(Carried("a.cfg", ("global",)),), written=Written("always"))
     old = make_scan({"speed": ("int", "1")}, places={"a.cfg": FILE, "copy.json": copy})
````

- [ ] Apply the code. The test of `sets_nothing` passes with task 2:

````diff
diff --git i/src/reap/appdata/__init__.py w/src/reap/appdata/__init__.py
index 9c7c42f..1d2c8b7 100644
--- i/src/reap/appdata/__init__.py
+++ w/src/reap/appdata/__init__.py
@@ -97,6 +97,7 @@ from reap.appdata.scan import (
     ListRule,
     Mover,
     Place,
+    Read,
     Scan,
     Source,
     StoredScan,
diff --git i/src/reap/appdata/scan.py w/src/reap/appdata/scan.py
index f03e73a..f644729 100644
--- i/src/reap/appdata/scan.py
+++ w/src/reap/appdata/scan.py
@@ -36,6 +36,7 @@ SCOPES = ("core", "content_folder", "game", "system")
 LAYERINGS = ("stack", "first")
 KEYS_FROM = ("own", "cores", "shaders", "carried")  # or the name of a file place
 WRITTEN = ("always", "key")  # when an app writes a settings copy
+READ = ("unset", "asked")  # when an app reads a settings copy: by itself while it has none of the settings, or as you ask it to
 MADE = ("on_save",)  # when an app makes a file its first run doesn't: as it first saves what is in it
 TAKES = ("all", "per_game")  # of a source's keys: every one, or those marked per_game
 TYPES = ("bool", "int", "float", "hex", "string", "path", "picker_uri", "string_set", "enum", "keyboard_key", "button", "axis", "mouse_button", "binding")
@@ -163,6 +164,31 @@ class Written:
         object.__setattr__(self, "if_", tuple(self.if_))
 
 
+@dataclass(frozen=True)
+class Read:
+    """When the app reads a settings copy (docs/topics/scanning.md#places): once by itself, while it has none of its settings
+    (unset), or as you ask it to (asked). Asked has `steps`, the labels to tap, in order, and, where the source gives them,
+    what the app `says` once it has read the copy, for one of what it counts ({n}) and for any other number, and `confirm`, the
+    button that goes on where it asks before it writes over what it has."""
+
+    when: str
+    steps: tuple[str, ...] = ()
+    says: dict[str, str] | None = None
+    confirm: str | None = None
+
+    def __post_init__(self) -> None:
+        _check("when", self.when, READ)
+        object.__setattr__(self, "steps", tuple(self.steps))
+        if not all(isinstance(step, str) and step for step in self.steps):
+            raise ValueError(f"steps are labels, not {self.steps!r}")
+        if (self.when == "asked") != bool(self.steps) or (self.when != "asked" and (self.says is not None or self.confirm is not None)):
+            raise ValueError("read when: asked has the steps that ask, and unset has nothing more")
+        if self.says is not None and (set(self.says) != {"one", "other"} or not all(isinstance(text, str) and "{n}" in text for text in self.says.values())):
+            raise ValueError(f"says is a text with {{n}} for one and for any other number, not {self.says!r}")
+        if self.confirm is not None and (not isinstance(self.confirm, str) or not self.confirm):
+            raise ValueError(f"confirm is a button's label, not {self.confirm!r}")
+
+
 @dataclass(frozen=True)
 class Place:
     """A folder or file the app uses and reap finds or changes (docs/topics/scanning.md#places). `made: on_save` is for an
@@ -184,6 +210,7 @@ class Place:
     holds: tuple[BiosFile, ...] | None = None
     carries: tuple[Carried, ...] = ()
     written: Written | None = None
+    read: Read | None = None
 
     def __post_init__(self) -> None:
         _check("kind", self.kind, KINDS)
@@ -211,6 +238,8 @@ class Place:
             raise ValueError("a copy is a file with a format, and takes no scope or takes")
         if self.written is not None and not self.carries:
             raise ValueError("only a copy says when it is written")
+        if self.read is not None and not self.carries:
+            raise ValueError("only a copy says when it is read")
         object.__setattr__(self, "carries", tuple(self.carries))
         if (self.keys_from not in (None, "own", "carried")) != (self.takes is not None):
             raise ValueError("a place whose keys_from isn't own says which of its source's keys it takes, and only such a place does")
@@ -499,6 +528,11 @@ def _written_json(w: Written) -> dict[str, Any]:
     return _drop_none([("when", w.when), ("if", [_condition_json(c) for c in w.if_] if w.if_ else None)])
 
 
+def _read_json(r: Read) -> dict[str, Any]:
+    says = {number: r.says[number] for number in ("one", "other")} if r.says is not None else None
+    return _drop_none([("when", r.when), ("steps", list(r.steps) if r.steps else None), ("says", says), ("confirm", r.confirm)])
+
+
 def place_json(p: Place) -> dict[str, Any]:
     return _drop_none(
         [
@@ -517,6 +551,7 @@ def place_json(p: Place) -> dict[str, Any]:
             ("holds", [_bios_file_json(h) for h in p.holds] if p.holds is not None else None),
             ("carries", [_carried_json(c) for c in p.carries] if p.carries else None),
             ("written", _written_json(p.written) if p.written is not None else None),
+            ("read", _read_json(p.read) if p.read is not None else None),
         ]
     )
 
@@ -625,16 +660,20 @@ def _written_from(data: dict[str, Any]) -> Written:
     return Written(data["when"], tuple(_condition_from(c) for c in data.get("if", [])))
 
 
+def _read_from(data: dict[str, Any]) -> Read:
+    return Read(data["when"], tuple(data.get("steps", ())), data.get("says"), data.get("confirm"))
+
+
 def _place_from(data: dict[str, Any]) -> Place:
     data = dict(data)
     at = tuple(_alternative_from(a) for a in data.pop("at", []))
     moved_by = tuple(_mover_from(c) for c in data.pop("moved_by", []))
     holds = data.pop("holds", None)
     carries = tuple(_carried_from(c) for c in data.pop("carries", []))
-    written = data.pop("written", None)
+    written, read = data.pop("written", None), data.pop("read", None)
     return Place(
         **data, at=at, moved_by=moved_by, holds=tuple(_bios_file_from(h) for h in holds) if holds is not None else None,
-        carries=carries, written=_written_from(written) if written is not None else None,
+        carries=carries, written=_written_from(written) if written is not None else None, read=_read_from(read) if read is not None else None,
     )
 
 
diff --git i/src/reap/scan/compare.py w/src/reap/scan/compare.py
index 8e6bc56..c808114 100644
--- i/src/reap/scan/compare.py
+++ w/src/reap/scan/compare.py
@@ -89,7 +89,7 @@ def _key_diff(before: Key, after: Key) -> str:
 
 def _place_diff(before: Place, after: Place) -> str:
     old, new = place_json(before), place_json(after)
-    fields = ("kind", "purpose", "format", "keys_from", "takes", "keeps_foreign", "made", "scope", "layering", "at", "moved_by", "marker", "holds", "carries", "written")
+    fields = ("kind", "purpose", "format", "keys_from", "takes", "keeps_foreign", "made", "scope", "layering", "at", "moved_by", "marker", "holds", "carries", "written", "read")
     return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))
 
 
````

- [ ] `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py`

## Task 2: a mapping that sets nothing

**Files:** modify `src/reap/appdata/mapping.py`, `src/reap/settings/step.py`, `src/reap/config/validate.py`.

**Produces:** `Mapping.sets_nothing`. `accept` always writes a mapping, and one for Obtainium would have had the settings step ask the device about it
and note that it is newer than its facts, and `apps.obtainium.raw` taken. An emulator whose mapping is that bare is still looked at, for its folders.

````diff
diff --git i/src/reap/appdata/mapping.py w/src/reap/appdata/mapping.py
index 6035f63..03995ed 100644
--- i/src/reap/appdata/mapping.py
+++ w/src/reap/appdata/mapping.py
@@ -472,6 +472,11 @@ class Mapping:
     shader: Shader | None = None
     theme: ThemeKeys | None = None
 
+    @property
+    def sets_nothing(self) -> bool:
+        """Whether nothing but the review is in it, as `accept` writes a new one: reap has the app's facts, and sets none of them."""
+        return self == Mapping(self.app, self.reviewed, {})
+
     def shows(self) -> set[tuple[str, tuple[str, ...]]]:
         """(file, key) for every key a by-hand route or a by-hand binds block sends you to."""
         shown = {(route.file, route.key) for route in self.settings.values() if route.route == "by_hand" and route.key is not None}
diff --git i/src/reap/config/validate.py w/src/reap/config/validate.py
index d9dbff9..87aea61 100644
--- i/src/reap/config/validate.py
+++ w/src/reap/config/validate.py
@@ -408,6 +408,9 @@ def _check_raw(value, here, app, problems, apps) -> None:
         mapping = apps.mapping(app)
     except ConfigError:  # one that doesn't load is that app's problem in `plan`
         mapping = None
+    if mapping is not None and mapping.sets_nothing:
+        problems.add(f"{path}: reap sets none of `{app}`'s own keys, so it takes no raw keys")
+        return
     files = raw_files(stored.facts)
     for file, keys in value.items():
         if file not in files:
diff --git i/src/reap/settings/step.py w/src/reap/settings/step.py
index ed7b9fe..cfae4ef 100644
--- i/src/reap/settings/step.py
+++ w/src/reap/settings/step.py
@@ -406,7 +406,8 @@ class SettingsStep:
             except ConfigError as exc:
                 problems.append(f"{key}: {exc}")
                 continue
-            if mapping is None:  # an app that is no system's emulator (Obtainium) has no settings to miss
+            # an app that is no system's emulator has no settings to miss, nor any reap sets where its mapping has only the review (Obtainium)
+            if mapping is None or (mapping.sets_nothing and key not in emulators):
                 if key in emulators:
                     notes.append(f"{key}: reap has no facts about its settings")
                 continue
````

- [ ] `uv run pytest -q tests/test_appdata.py tests/test_settings_step.py tests/test_validate.py`
- [ ] Commit tasks 1 and 2: `A settings copy says when the app reads it, and a mapping with only its review sets nothing`

## Task 3: the Dart reader

**Files:** create `src/reap/scan/apps/dart.py`, `tests/test_scan_dart.py`.

- [ ] The test first; it fails for want of the module:

`tests/test_scan_dart.py`, new:

````python file=tests/test_scan_dart.py
import pytest

from reap.errors import ScanError
from reap.scan.apps.dart import Source

FILE = "lib/a.dart"


def source(text):
    return Source(text, FILE)


def test_layout_comments_and_the_formatters_commas_dont_count():
    spread = source("f(\n  'a', // one\n  /* two /* nested */ */ b: [1, 2,],\n);")
    assert spread.tokens == source("f('a', b: [1, 2]);").tokens
    assert spread.find("f('a', b:") == [0]
    assert spread.at(2) == f"{FILE}:2" and spread.at(4) == f"{FILE}:3"


def test_a_text_is_one_token_with_the_code_in_it():
    text = "'a ${b('}', \"${c}\")} \\' d'"
    assert source(f"x = {text};").tokens == ["x", "=", text, ";"]
    assert source(r"r'^\w+$' + '''one 'two'" "\nthree''' + \"don't // stop\"").tokens == [r"r'^\w+$'", "+", "'''one 'two'\nthree'''", "+", "\"don't // stop\""]
    assert source("for (var x in xs) {}").tokens[:4] == ["for", "(", "var", "x"]  # an r that starts no raw text


def test_what_never_closes_or_closes_nothing_is_a_scanner_problem():
    for text, problem in (("\n'a", "a text that never closes"), ("\n/* a", "a comment that never closes"), ("\n'${a'", "never closes"),
                          ("\nf(a", r"a \( that never closes"), ("\nf(a]", "a ] that closes nothing")):
        with pytest.raises(ScanError, match=f"{FILE}:2: .*{problem}"):
            source(text)


def test_a_body_is_found_by_its_name_however_it_is_declared():
    made = source(
        "class A {\n  int get a => 1 + f(2);\n  set a(int v) { b(v); }\n  T? b<T>(T v) async { return v; }\n"
        "  static C c() => C(x: () { return 1; });\n  void d() { a; b(1); c(); }\n}"
    )
    bodies = {name: made.text(*made.body(name, "x")) for name in "abcd"}
    assert bodies == {"a": "1 + f ( 2 )", "b": "return v ;", "c": "C ( x : ( ) { return 1 ; } )", "d": "a ; b ( 1 ) ; c ( ) ;"}
    for name in ("e", "v"):
        with pytest.raises(ScanError, match=f"{FILE}: how: {name} is declared 0 times, not once"):
            made.body(name, "how")
    with pytest.raises(ScanError, match="f is declared 2 times"):
        source("int f() => 1; int f(int a) => 2;").body("f", "how")


def test_a_body_compared_whole_says_where_it_differs():
    made = source("void f() {\n  a();\n  b(1);\n}")
    assert made.same("f", "a(); b(1,);", "how") == made.body("f", "how")
    for code, problem in (("a(); c(1);", r":3: how: f has changed: `b \( 1 \) ;` where it had `c \( 1 \) ;`"),
                          ("a();", r":3: how: f has changed: it goes on with `b"), ("a(); b(1); c();", r":4: how: f has changed: `its end` where it had `c")):
        with pytest.raises(ScanError, match=problem):
            made.same("f", code, "how")


def test_arguments_are_read_by_name_and_place():
    made = source("f('a', b: g(1, 2), c: () { h(3, 4); }, [5, 6]);")
    assert [(each.name, made.text(each.start, each.end)) for each in made.arguments(1)] == [
        (None, "'a'"), ("b", "g ( 1 , 2 )"), ("c", "( ) { h ( 3 , 4 ) ; }"), (None, "[ 5 , 6 ]")]
    assert made.argument(1, "b", "how").name == "b"
    with pytest.raises(ScanError, match=f"{FILE}:1: how: no d"):
        made.argument(1, "d", "how")


def test_a_plain_text_and_a_constant_are_read_and_nothing_else():
    made = source("const String a = 'x'; static const b = \"y\"; final c = 'z'; const d = 'p' 'q'; const e = '$a';")
    assert [made.constant(name) for name in "abcdef"] == ["x", "y", None, None, None, None]


@pytest.mark.parametrize("shown, always", [
    ("return Column(children: [A(), W()]);", True),
    ("if (a) { b(); } return Column(children: [W()]);", True),
    ("return Column(children: [if (a) B(), C(child: D(W()))]);", True),
    ("return Column(children: [A(), if (a) W()]);", False),
    ("return Column(children: [if (a) B() else C(child: W())]);", False),
    ("return Column(children: [for (final a in b) W()]);", False),
    ("return Column(child: a ? W() : B());", False),
    ("return Column(child: a ? B() : W());", False),
    ("if (a) return W(); return B();", False),
])
def test_whether_an_element_is_always_shown(shown, always):
    made = source(f"Widget f() {{ {shown} }}")
    found = made.condition(made.one("W(", "how"))
    assert (found is None) == always
````

- [ ] The code:

`src/reap/scan/apps/dart.py`, new:

````python file=src/reap/scan/apps/dart.py
"""Dart source as a scanner reads it: by its tokens (docs/topics/scanning.md#building-or-fixing-a-scanner).

Dart's formatter breaks a line wherever it gets long, so no line says much by itself. `Source` cuts a file into tokens, each
with its line: a name, a number, a whole text with whatever it has in its ${…}, or a sign. Comments and spacing are gone, and
so is a comma before a closing bracket, which the formatter adds by itself. Code a scanner looks for is written as Dart and
cut the same way, so `find("prefs?.setInt(")` finds the call however it is laid out."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from reap.errors import ScanError

_OPEN, _CLOSE = "([{", ")]}"
_SKIPPED = re.compile(r"\s+|//[^\n]*")
_TOKEN = re.compile(r"[A-Za-z_$][\w$]*|0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|=>|\?\?=|\?\?|\?\.|\.\.\.|\.\.|&&|\|\||[=!<>]=|[^\s\w]")
_QUOTE = re.compile(r"""r?('{3}|"{3}|'|")""")
_COMMENT = re.compile(r"/\*|\*/")
_PLAIN = re.compile(r"""(['"])([^'"\\$]*)\1""")
_AFTER_ARGUMENTS = ("{", "=>", "async", "sync")


@dataclass(frozen=True)
class Argument:
    """One of a call's arguments, or a list's items: its name where it has one, and its tokens, from `start` up to `end`."""

    name: str | None
    start: int
    end: int


def cut(text: str, path: str) -> Iterator[tuple[str, int]]:
    """Each token of a text, with its line."""
    at, line, held = 0, 1, None
    while at < len(text):
        end, token = _next(text, at, path, line)
        if token is not None:
            if held is not None and token not in _CLOSE:
                yield held
            held = (token, line) if token == "," else None
            if held is None:
                yield token, line
        line += text.count("\n", at, end)
        at = end
    if held is not None:
        yield held


def _next(text: str, at: int, path: str, line: int) -> tuple[int, str | None]:
    """Where what is at `at` ends, and it, or None for spacing and a comment."""
    if skipped := _SKIPPED.match(text, at):
        return skipped.end(), None
    if text.startswith("/*", at):
        return _comment_end(text, at, path, line), None
    quote = _QUOTE.match(text, at)
    end = _text_end(text, quote, path, line) if quote else _TOKEN.match(text, at).end()
    return end, text[at:end]


def _comment_end(text: str, start: int, path: str, line: int) -> int:
    depth = 0
    for match in _COMMENT.finditer(text, start):
        depth += 1 if match[0] == "/*" else -1
        if depth == 0:
            return match.end()
    raise ScanError(f"{path}:{line}: a comment that never closes")


def _text_end(text: str, quote: re.Match[str], path: str, line: int) -> int:
    """The index after a text, whose ${…} may hold code with texts of its own. A raw one has none, and no escapes."""
    closing, raw, at = quote[1], quote[0][0] == "r", quote.end()
    while at < len(text) and (text[at] != "\n" or len(closing) == 3):
        if text.startswith(closing, at):
            return at + len(closing)
        if raw or text[at] not in "\\$":
            at += 1
        elif text.startswith("${", at):
            at = _code_end(text, at + 2, path, line)
        else:
            at += 2 if text[at] == "\\" else 1
    raise ScanError(f"{path}:{line}: a text that never closes")


def _code_end(text: str, at: int, path: str, line: int) -> int:
    """The index after the } that closes a ${, from after it."""
    depth = 1
    while at < len(text):
        at, token = _next(text, at, path, line)
        depth += {"{": 1, "}": -1}.get(token or "", 0)
        if depth == 0:
            return at
    raise ScanError(f"{path}:{line}: a ${{ that never closes")


class Source:
    """A file's tokens, and what can be asked of them. A token is named by its index."""

    def __init__(self, text: str, path: str) -> None:
        self.path = path
        cut_up = list(cut(text, path))
        self.tokens, self._lines = [token for token, _line in cut_up], [line for _token, line in cut_up]
        self._pairs = self._matched()

    def _matched(self) -> dict[int, int]:
        pairs, opened = {}, []
        for index, token in enumerate(self.tokens):
            if token in _OPEN:
                opened.append(index)
            elif token in _CLOSE:
                if not opened or _OPEN.index(self.tokens[opened[-1]]) != _CLOSE.index(token):
                    raise ScanError(f"{self.path}:{self._lines[index]}: a {token} that closes nothing")
                pairs[index] = opened[-1]
                pairs[opened.pop()] = index
        if opened:
            raise ScanError(f"{self.path}:{self._lines[opened[-1]]}: a {self.tokens[opened[-1]]} that never closes")
        return pairs

    # --- where -----------------------------------------------------------------------------------

    def at(self, index: int) -> str:
        """`path:line` of a token, for a report or a problem."""
        return f"{self.path}:{self._lines[index]}"

    def text(self, start: int, end: int) -> str:
        return " ".join(self.tokens[start:end])

    def find(self, code: str, start: int = 0, end: int | None = None) -> list[int]:
        """Where each run of tokens that `code` makes starts, between two indices."""
        wanted = _cut(code)
        last = (len(self.tokens) if end is None else end) - len(wanted)
        return [index for index in range(start, last + 1) if self.tokens[index] == wanted[0] and self.tokens[index : index + len(wanted)] == wanted]

    def one(self, code: str, what: str, start: int = 0, end: int | None = None) -> int:
        """Where the one place is that holds `code`. None, or more than one, is a ScanError naming `what` it is."""
        found = self.find(code, start, end)
        if len(found) != 1:
            where = f" ({', '.join(self.at(index) for index in found)})" if found else ""
            raise ScanError(f"{self.path}: {what}: `{code}` is there {len(found)} times{where}, not once")
        return found[0]

    def close(self, index: int) -> int:
        """The index of the bracket that closes the one at `index`."""
        return self._pairs[index]

    # --- what ------------------------------------------------------------------------------------

    def body(self, name: str, what: str) -> tuple[int, int]:
        """The tokens of the body of the file's one function, method or getter called `name`: inside its braces, or, for
        one that is an expression, from after its => to its semicolon."""
        found = list(self._bodies(name))
        if len(found) != 1:
            raise ScanError(f"{self.path}: {what}: {name} is declared {len(found)} times, not once")
        return found[0]

    def _bodies(self, name: str) -> Iterator[tuple[int, int]]:
        for index, token in enumerate(self.tokens):
            if token != name or index == 0 or self.tokens[index - 1] in (".", "?.", "set"):
                continue
            after = index + 1
            if self.tokens[index - 1] != "get":
                if self.tokens[after : after + 1] == ["<"]:
                    after = self.tokens.index(">", after) + 1
                if self.tokens[after : after + 1] != ["("]:
                    continue
                after = self._pairs[after] + 1
            if after >= len(self.tokens) or self.tokens[after] not in _AFTER_ARGUMENTS:
                continue
            while self.tokens[after] in ("async", "sync", "*"):
                after += 1
            if self.tokens[after] == "{":
                yield after + 1, self._pairs[after]
            elif self.tokens[after] == "=>":
                yield after + 1, self._expression_end(after + 1)

    def _expression_end(self, index: int) -> int:
        while index < len(self.tokens) and self.tokens[index] != ";" and self.tokens[index] not in _CLOSE:
            index = self._pairs[index] + 1 if self.tokens[index] in _OPEN else index + 1
        return index

    def declares(self, index: int) -> bool:
        """Whether the name at `index`, with a ( after it, is being declared there, not called: a body comes after it."""
        return self.tokens[self._pairs[index + 1] + 1 : self._pairs[index + 1] + 2] in [[token] for token in _AFTER_ARGUMENTS]

    def same(self, name: str, code: str, what: str) -> tuple[int, int]:
        """The body of `name`, which has to be `code`, token for token. A difference is a ScanError at its first line."""
        start, end = self.body(name, what)
        wanted = _cut(code)
        for index, token in enumerate(wanted):
            if start + index >= end or self.tokens[start + index] != token:
                is_ = self.text(start + index, min(start + index + 8, end)) or "its end"
                raise ScanError(f"{self.at(min(start + index, end))}: {what}: {name} has changed: `{is_}` where it had `{' '.join(wanted[index : index + 8])}`")
        if start + len(wanted) != end:
            raise ScanError(f"{self.at(start + len(wanted))}: {what}: {name} has changed: it goes on with `{self.text(start + len(wanted), min(start + len(wanted) + 8, end))}`")
        return start, end

    def arguments(self, index: int) -> list[Argument]:
        """What the commas divide between the bracket at `index` and the one that closes it: a call's arguments, or a list's
        items. A comma between the types of a <…> divides too."""
        found, start, end = [], index + 1, self._pairs[index]
        at = start
        while at <= end:
            if at == end or self.tokens[at] == ",":
                if at > start:
                    named = self.tokens[start + 1 : start + 2] == [":"] and re.fullmatch(r"\w+", self.tokens[start]) is not None
                    found.append(Argument(self.tokens[start] if named else None, start + 2 if named else start, at))
                start = at = at + 1
            else:
                at = self._pairs[at] + 1 if self.tokens[at] in _OPEN else at + 1
        return found

    def argument(self, index: int, name: str, what: str) -> Argument:
        """The argument called `name` of the call whose bracket is at `index`."""
        found = [each for each in self.arguments(index) if each.name == name]
        if len(found) != 1:
            raise ScanError(f"{self.at(index)}: {what}: no {name}")
        return found[0]

    def condition(self, index: int) -> int | None:
        """Where an `if`, a `for` or a `?` is that decides whether the element at `index` is in the lists around it, up to the
        statement they are in; None where it always is."""
        while index > 0:
            before = self.tokens[index - 1]
            if before in (";", "{"):
                return None
            if before in (",", "(", "["):  # the element starts here: on to the bracket it is in
                while self.tokens[index - 1] not in _OPEN:
                    index = self._pairs[index - 1] if self.tokens[index - 1] in _CLOSE else index - 1
                if self.tokens[index - 1] == "{":
                    return None
                index -= 1
                continue
            index = self._pairs[index - 1] if before in _CLOSE else index - 1
            if self.tokens[index] in ("if", "for", "?"):
                return index
            if self.tokens[index] == "return":  # after a block it is a statement of its own, and after a ) it has a condition
                return index - 1 if self.tokens[index - 1] == ")" else None
        return None

    def string(self, start: int, end: int) -> str | None:
        """The text that is all there is between two indices, as the app has it; None for anything else, one with an escape
        or a ${…} among them."""
        match = _PLAIN.fullmatch(self.tokens[start]) if end - start == 1 else None
        return match[2] if match else None

    def constant(self, name: str) -> str | None:
        """The text that the file's one `const String <name>` is, or None."""
        found = [index + 2 for index, token in enumerate(self.tokens[:-3]) if token == name and self.tokens[index + 1] == "=" and "const" in self.tokens[max(0, index - 2) : index]]
        return self.string(found[0], found[0] + 1) if len(found) == 1 and self.tokens[found[0] + 1] == ";" else None


def _cut(code: str) -> list[str]:
    """Code a scanner looks for, which may open a bracket it doesn't close."""
    return [token for token, _line in cut(code, "the code looked for")]
````

- [ ] `uv run pytest -q tests/test_scan_dart.py`

## Task 4: the scanner, its release rule and its stored scan

**Files:** create `src/reap/scan/apps/obtainium.py`, `tests/test_scan_obtainium.py`; modify `src/reap/scan/release.py`, `src/reap/scan/apps/__init__.py`,
`src/reap/obtainium/applist.py` (its docstring), `tests/test_settings_step.py`, `tests/test_validate.py`. Generated: `src/reap/data/apps/obtainium.scan.json` and `obtainium.yaml`.

**Consumes:** `Read` (task 1), `sets_nothing` (task 2), `Source`, `Argument` (task 3).

- [ ] The tests:

`tests/test_scan_obtainium.py`, new:

````python file=tests/test_scan_obtainium.py
import json

import pytest

from reap.appdata import Alternative, Build, Carried, Key, Place, Read, load_mapping
from reap.appdata.common import data_dir
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import SCANNERS, obtainium
from reap.scan.tree import DictTree
from tests.fakenet import FakeWeb
from tests.test_scan_release import Tags, release

PREFS = obtainium.PREFS
GITHUB, FORGEJO = "lib/app_sources/github.dart", "lib/app_sources/codeberg.dart"
HELPERS = "\n".join(
    f"  T {name}(String key) {'=>' if code.startswith('_get<') else '{'} {code}{';' if code.startswith('_get<') else ' }'}" for name, code in obtainium.HELPERS.items()
)
SETTINGS = """\
import 'package:shared_preferences/shared_preferences.dart';
const Color obtainiumThemeColor = Color(0xFF6438B5);

enum ThemeSettings { system, light, dark }

enum GroupByMode { none, category, source }

enum BgGuardMode { nothing, checksOnly, checksAndUpdates }

class SettingsProvider with ChangeNotifier {
  SharedPreferences? prefs;

  Future<void> _initializeSettings() async {
    prefs = await SharedPreferences.getInstance();
  }

""" + HELPERS + """

  void _migrate() {
    if (_getString('groupBy') != null) return;
    final legacy = _getBool('groupByCategory');
    if (legacy != null) {
      prefs?.setString('groupBy', legacy ? GroupByMode.category.name : GroupByMode.none.name);
      prefs?.remove('groupByCategory');
    }
  }

  ThemeSettings get theme {
    final stored = _getInt('theme');
    if (stored != null && stored >= 0 && stored < ThemeSettings.values.length) {
      return ThemeSettings.values[stored];
    }
    return ThemeSettings.system;
  }

  set theme(ThemeSettings t) {
    prefs?.setInt('theme', t.index);
  }

  Color get themeColor {
    final int? colorCode = _getInt('themeColor');
    return (colorCode != null) ? Color(colorCode) : obtainiumThemeColor;
  }

  set themeColor(Color c) {
    prefs?.setInt('themeColor', c.toARGB32());
  }

  String get groupBy {
    final stored = _getString('groupBy');
    if (stored != null && GroupByMode.values.any((m) => m.name == stored)) return stored;
    return _getBool('groupByCategory') == true ? GroupByMode.category.name : GroupByMode.none.name;
  }

  String get mode {
    final stored = _getString('mode');
    return stored == 'shizuku' || stored == 'dhizuku' ? stored! : 'auto';
  }

  set mode(String m) {
    prefs?.setString('mode', m);
  }

  BgGuardMode get guard => _bgGuardMode('guard', 'legacyGuard');

  set guard(BgGuardMode mode) => _setBgGuardMode('guard', mode);

  int get interval {
    final stored = _getInt('interval') ?? 360;
    return stored < 0 ? 0 : stored;
  }

  set interval(int min) {
    prefs?.setInt('interval', min);
  }

  double get slider => _getDouble('slider') ?? 6.0;

  set slider(double val) {
    prefs?.setDouble('slider', val);
  }

  bool get pinUpdates {
    return _getBool('pinUpdates') ?? true;
  }

  set pinUpdates(bool value) {
    // prefs?.setBool('commentedOut', value);
    prefs?.setBool('pinUpdates', value);
  }

  String? get exportName => getSettingString('exportName');

  set exportName(String? val) {
    prefs?.setString('exportName', val!);
  }

  List<String> get searchDeselected {
    return prefs?.getStringList('searchDeselected') ?? SourceProvider().sources.map((s) => s.id).toList();
  }

  set searchDeselected(List<String> list) {
    prefs?.setStringList('searchDeselected', list);
  }
}
"""
TRANSFER = """\
extension AppsProviderImportExport on AppsProvider {
  Map<String, dynamic> generateExportJSON() {
    additionalSettings.removeWhere((key, _) => key.endsWith('-creds'));
    final settingsValueKeys = settingsProvider.prefs?.getKeys().toSet();
    settingsValueKeys?.removeWhere((k) => k.endsWith('-creds'));
    return settingsValueKeys.map((key) => MapEntry(key, settingsProvider.prefs?.get(key)));
  }

  Future<MapEntry<List<App>, bool>> import(String appsJSON) async {""" + obtainium.IMPORT + """
  }

  void _applyImportedSettings(Map<String, dynamic> settingsMap) {""" + obtainium.APPLY + """
  }
}
"""
IMPORT_PAGE = """\
class _ImportSectionState extends State<ImportSection> {
  Widget build(BuildContext context) {
    return Column(
      children: [
        if (importInProgress) const LinearProgressIndicator(),
        ConnectedCard(
          child: ActionListTile(
            label: tr('obtainiumImport'),
            onTap: importInProgress ? null : () => _runObtainiumImport(context),
          ),
        ),
        ActionListTile(label: tr('importFromURLList'), onTap: () => _other(context)),
      ],
    );
  }

  Future<void> _runObtainiumImport(BuildContext context) async {
    final PlatformFile? file;
    file = await FilePicker.pickFile();
    await _importData(context, data);
  }

  Future<void> _importData(BuildContext context, String data) async {""" + obtainium.IMPORT_DATA + """
  }
}
"""
ENGLISH = {
    "settings": "Settings", "importExport": "Import/export", "obtainiumImport": "Obtainium import", "importedX": "Imported {}",
    "apps": {"one": "{} App", "other": "{} Apps"}, "continue": "Continue",
}
GRADLE = """\
android {
    defaultConfig {
        applicationId = "dev.imranr.obtainium"
        targetSdk = flutter.targetSdkVersion
    }
    productFlavors {
        create("normal") {
            dimension = "default"
            applicationIdSuffix = ""
        }
        create("fdroid") {
            applicationIdSuffix = ".fdroid"
        }
    }
}
"""
FILES = {
    obtainium.SETTINGS: SETTINGS,
    obtainium.TRANSFER: TRANSFER,
    obtainium.IMPORT_PAGE: IMPORT_PAGE,
    obtainium.PROVIDER: "Future<Directory> getAppStorageDir() async {\n  final extDir = await getExternalStorageDirectory();\n  if (extDir != null) {\n    return extDir;\n  }\n  return await getApplicationDocumentsDirectory();\n}\n",
    obtainium.LIFECYCLE: """\
extension AppsProviderLifecycle on AppsProvider {
  Future<Directory> getAppsDir() async {
    return Directory('${(await getAppStorageDir()).path}/app_data');
  }

  Future<void> _writeAppJson(App app) async {
    final String filePath = '${(await getAppsDir()).path}/${app.id}.json';
    await File(filePath).writeAsString(jsonEncode(app.toJson()), flush: true);
  }

  App? reconcileInstallStatus(App app, PackageInfo? installedInfo) {
    app = autoDisableVersionDetection(app);
    return app;
  }
}
""",
    obtainium.APP: """\
class App {
  Map<String, dynamic> toJson() => {
    'id': id,
    'url': url,
    'additionalSettings': jsonEncode(additionalSettings),
    'overrideSource': overrideSource,
  };
}

bool isTempId(App app) {
  return RegExp(r'^[0-9]+$').hasMatch(app.id) ||
      RegExp(r'^[0-9a-f]{12}$').hasMatch(app.id);
}

void setInstalledVersionMatch(Map<String, dynamic> settings, InstalledVersionMatch match) {
  settings[versionDetectionSetting] = match != InstalledVersionMatch.off;
}

App autoDisableVersionDetection(App app) {
  setInstalledVersionMatch(settings, InstalledVersionMatch.off);
  return app.copyWith(additionalSettings: settings);
}
""",
    obtainium.APP_SOURCE: """\
abstract class AppSource {
  List<GeneratedFormItem> get sourceConfigSettingFormItems => [];

  Map<String, String> values(SettingsProvider settingsProvider) {
    for (var e in sourceConfigSettingFormItems) {
      results[e.key] = settingsProvider.getSettingBool(e.key) ? settingsProvider.getSettingString(e.key) : app.settings.getString('anAppsOwn');
    }
  }
}
""",
    GITHUB: """\
class GitHub extends AppSource {
  @override
  List<GeneratedFormItem> get sourceConfigSettingFormItems => [
    GeneratedFormTextField('github-creds', label: tr('githubPATLabel'), password: true, required: false),
    GeneratedFormTextField('GHReqPrefix', label: tr('GHReqPrefix')),
    GeneratedFormSwitch('checkRepoRename', label: tr('repoRenamedCheck'), value: false),
  ];
}
""",
    FORGEJO: """\
class Codeberg extends AppSource {
  static const String _tokenKey = 'forgejo-creds';

  @override
  List<GeneratedFormItem> get sourceConfigSettingFormItems => [_tokenFormItem(isDefaultHost: true)];

  GeneratedFormTextField _tokenFormItem({required bool isDefaultHost}) => GeneratedFormTextField(_tokenKey, password: true);

  Future<String> token(SettingsProvider settingsProvider) async => settingsProvider.getSettingString(_tokenKey) ?? '';
}
""",
    obtainium.HOME: """\
class AppsPageState extends State<AppsPage> {
  Widget build(BuildContext context) {
    if (loading) {
      start();
    }
    return CustomAppBar(
      actions: [
        if (settingsProvider.isTV) IconButton(onPressed: toggle, tooltip: tr('close')),
        IconButton(
          onPressed: () {
            NavHelper.pushSettingsPage(context);
          },
          tooltip: tr('settings'),
        ),
      ],
    );
  }
}
""",
    obtainium.NAVIGATION: "class NavHelper {\n  static void pushSettingsPage(BuildContext context) {\n    Navigator.of(context).push(MaterialPageRoute(builder: (_) => const SettingsPage()));\n  }\n}\n",
    obtainium.SETTINGS_PAGE: """\
class _SettingsPageState extends State<SettingsPage> {
  Widget build(BuildContext context) {
    return Column(
      children: shapeCardTiles([
        _settingsRow(
          context,
          title: tr('importExport'),
          onTap: () => _pushPage(context, title: tr('importExport'), childBuilder: (_) => Column(children: [const ImportSection()])),
        ),
        _settingsRow(context, title: tr('updates'), onTap: () => _pushPage(context, title: tr('updates'))),
      ]),
    );
  }

  Widget _buildSourceSpecificForm(BuildContext context) {
    item.value = settingsProvider.prefs == null ? null : settingsProvider.getSettingString(item.key);
    settingsProvider.setSettingBool(key, value == true);
  }
}
""",
    obtainium.ENGLISH: json.dumps(ENGLISH),
    obtainium.PUBSPEC: "name: obtainium\n\nversion: 1.7.6+2364\n",
    obtainium.GRADLE: GRADLE,
    "android/app/src/main/kotlin/MainActivity.kt": "class MainActivity : FlutterActivity()\n",
    "test/settings_test.dart": "void main() { SharedPreferences.setMockInitialValues({'fromATest': true}); }\n",
}


def scan(changes=None):
    return obtainium.scan(DictTree({**FILES, **(changes or {})}, "v1.7.6"))


def replaced(path, old, new):
    assert FILES[path].count(old) >= 1, old
    return {path: FILES[path].replace(old, new)}


def keys(facts):
    return {key.key[0]: key for key in facts.keys}


def test_the_scanner_is_registered_and_its_mapping_sets_nothing():
    assert SCANNERS["obtainium"] is obtainium
    assert load_mapping(data_dir() / "apps", "obtainium").sets_nothing


def test_newest_is_the_release_reap_installs(tmp_path):
    made = [release("v1.8.0-beta", "2026-12-20T00:00:00Z", prerelease=True), release("v1.7.6", "2026-12-18T00:00:00Z"), release("v1.7.5", "2026-12-01T00:00:00Z")]
    http = Http(transport=FakeWeb({"https://api.github.com/repos/ImranR98/Obtainium/releases?per_page=100": json.dumps(made)}))
    found = obtainium.newest(Tags(["v1.7.5", "v1.7.6", "v1.8.0-beta"]), http)
    assert (found.name, found.commit) == ("v1.7.6", "v1.7.6-commit")


def test_each_setting_with_its_type_its_default_and_whether_it_is_secret():
    def key(name, type, default=None, **fields):
        return Key(PREFS, (name,), type, default, **fields)

    assert keys(scan().facts) == {each.key[0]: each for each in (
        key("theme", "enum", "0", values=(("0", "system"), ("1", "light"), ("2", "dark"))),
        key("themeColor", "int", "4284758197"),
        key("groupBy", "enum", "none", values=(("none", None), ("category", None), ("source", None))),
        key("groupByCategory", "bool", "false", saved=False),  # an older version's, only read
        key("mode", "enum", "auto", values=(("shizuku", None), ("dhizuku", None), ("auto", None))),
        key("guard", "enum", "checksAndUpdates", values=(("nothing", None), ("checksOnly", None), ("checksAndUpdates", None))),
        key("legacyGuard", "bool", saved=False),
        key("interval", "int", "360"),
        key("slider", "float", "6.0"),
        key("pinUpdates", "bool", "true"),
        key("exportName", "string"),
        key("searchDeselected", "string_set"),
        key("github-creds", "string", secret=True),
        key("GHReqPrefix", "string"),
        key("checkRepoRename", "bool", "false"),
        key("forgejo-creds", "string", secret=True),
    )}


def test_the_places_and_how_the_import_is_asked_for():
    assert scan().facts.places == {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)),
        "app_data": Place("folder", at=(Alternative("app_external", "app_data"), Alternative("private", when="fallback"))),
        "import": Place(
            "file", format="json", keys_from="carried", at=(Alternative("none"),), carries=(Carried(PREFS, ("settings",)),),
            read=Read("asked", ("Settings", "Import/export", "Obtainium import"),
                      {"one": "Imported {n} app + settings", "other": "Imported {n} apps + settings"}, "Continue"),
        ),
    }


def test_the_build_and_the_version():
    facts = scan().facts
    assert facts.build == Build("dev.imranr.obtainium", "normal", None) and facts.version == "1.7.6"
    assert scan(replaced(obtainium.GRADLE, "flutter.targetSdkVersion", "37")).facts.build.target_sdk == 37


def test_where_covers_every_fact():
    found = scan()
    facts = found.facts
    assert set(found.where) == {f"key {PREFS} {name}" for name in keys(facts)} | {f"place {name}" for name in facts.places} | {"build", "version"}
    for path, line in (at.rsplit(":", 1) for at in found.where.values()):
        assert 0 < int(line) <= len(FILES[path].splitlines())


def test_what_upstream_may_change_freely_is_read():
    added = keys(scan(replaced(obtainium.SETTINGS, "  bool get pinUpdates {", "  bool get more => _getBool('more') ?? false;\n  set more(bool v) { prefs?.setBool('more', v); }\n  bool get pinUpdates {")).facts)
    assert added["more"] == Key(PREFS, ("more",), "bool", "false")
    english = json.dumps({**ENGLISH, "obtainiumImport": "Import a file", "importedX": "Took in {}"})
    read = scan({obtainium.ENGLISH: english}).facts.places["import"].read
    assert read.steps[-1] == "Import a file" and read.says["other"] == "Took in {n} apps + settings"
    assert scan(replaced(obtainium.TRANSFER, "bool hasSettings = false;", "// said at the end\n    bool hasSettings =\n        false;")).facts == scan().facts
    assert keys(scan(replaced(FORGEJO, "'forgejo-creds'", "'codeberg-creds'")).facts)["codeberg-creds"].secret


@pytest.mark.parametrize("path, old, new, problem", [
    # the settings
    (obtainium.SETTINGS, "_getInt('interval') ?? 360", "_getInt('interval') ?? fallback", "no default this scanner can read for interval"),
    (obtainium.SETTINGS, "prefs?.setInt('interval', min)", "prefs?.setString('interval', '$min')", "interval is written as string and read as int"),
    (obtainium.SETTINGS, "_getBool('pinUpdates') ?? true", "(_getBool('pinUpdates') ?? true) || (_getBool('pinUpdates') ?? false)", "pinUpdates has more than one default"),
    (obtainium.SETTINGS, "_getBool('pinUpdates')", "_getBool('pin$what')", r"_getBool takes the key 'pin\$what', which this scanner can't tell"),
    (obtainium.SETTINGS, "return _getBool(settingId) ?? false;", "return _getBool(settingId) ?? true;", "getSettingBool has changed"),
    (obtainium.SETTINGS, "prefs = await", "SharedPreferences.setPrefix('o.');\n    prefs = await", "the preferences are set up in a way"),
    (obtainium.SETTINGS, "prefs?.remove('groupByCategory')", "prefs?.clear()", r"a use of the preferences this scanner doesn't read: prefs \?\. clear"),
    (obtainium.SETTINGS, "{ system, light, dark }", "{ system(0), light(1); const ThemeSettings(this.n); }", "ThemeSettings is more than a list of names"),
    (obtainium.SETTINGS, "return ThemeSettings.system;", "return isTV ? ThemeSettings.dark : ThemeSettings.system;", "theme's default isn't one this scanner can read"),
    (obtainium.SETTINGS, "stored == 'dhizuku' ?", "known(stored) ?", "mode holds what it has stored against something"),
    (obtainium.SETTINGS, "Color(0xFF6438B5)", "Color(seed)", "the theme colour's default is seed"),
    # which are secret
    (GITHUB, "'github-creds'", "'githubToken'", "githubToken is a password field, but the export leaves out only what ends in -creds"),
    (GITHUB, "password: true", "password: hidden", "whether github-creds is a password isn't said outright"),
    (GITHUB, "GeneratedFormSwitch(", "GeneratedFormDropdown(", "a field this scanner doesn't read: GeneratedFormDropdown"),
    (GITHUB, "=> [", "=> super.sourceConfigSettingFormItems + [", "the sources' own settings are more than a list"),
    (obtainium.TRANSFER, "settingsValueKeys?.removeWhere((k) => k.endsWith('-creds'));", "", "what the export leaves out isn't one ending"),
    # what the import takes, and how it ends
    (obtainium.TRANSFER, "settingsMap.forEach((key, value) {", "settingsMap.forEach((key, value) { if (key.endsWith('-creds')) return;", "_applyImportedSettings has changed"),
    (obtainium.TRANSFER, "decodedJSON['settings'] as Map", "decodedJSON['preferences'] as Map", "import has changed: `'preferences'"),
    (obtainium.TRANSFER, "bool hasSettings = false;", "await settingsProvider.reset(); bool hasSettings = false;", "import has changed"),
    (obtainium.IMPORT_PAGE, "if (!proceed) return;", "if (!proceed || locked) return;", "_importData has changed"),
    (obtainium.IMPORT_PAGE, "FilePicker.pickFile()", "FilePicker.pickFile(type: FileType.custom)", "how the import starts"),
    # the way to it
    (obtainium.IMPORT_PAGE, "        ConnectedCard(", "        if (!isTV) ConnectedCard(", "isn't always shown"),
    (obtainium.IMPORT_PAGE, "label: tr('obtainiumImport')", "label: title", "a label this scanner doesn't read: title"),
    (obtainium.SETTINGS_PAGE, "const ImportSection()", "const TransferSection()", "0 of its _settingsRow"),
    (obtainium.HOME, "NavHelper.pushSettingsPage(context);", "NavHelper.pushMenu(context);", "0 of its IconButton"),
    (obtainium.NAVIGATION, "const SettingsPage()", "const MenuPage()", "the way to the import"),
    (obtainium.ENGLISH, '"Imported {}"', '"Imported {count}"', "importedX isn't a text with 1 gaps"),
    (obtainium.ENGLISH, '"one": "{} App", ', "", "apps isn't a text for one"),
    (obtainium.ENGLISH, '"Continue"', '""', "continue isn't a text"),
    # the app list, the build
    (obtainium.LIFECYCLE, "${app.id}.json", "${app.id}.db", "the app list"),
    (obtainium.LIFECYCLE, "'${(await getAppStorageDir()).path}/app_data'", "folder", "getAppsDir names no folder"),
    (obtainium.PROVIDER, "return extDir;", "return inside(extDir);", "the app list"),
    (obtainium.APP, "jsonEncode(additionalSettings)", "additionalSettings", "the app list"),
    (obtainium.APP, "{12}", "{16}", "the app list"),
    (obtainium.PUBSPEC, "1.7.6+2364", "next", "no version: line"),
    (obtainium.GRADLE, 'applicationIdSuffix = ""', 'applicationIdSuffix = ".gh"', "no normal flavour"),
    (obtainium.GRADLE, "targetSdk =", "targetSdkVersion =", "not one applicationId and one targetSdk"),
])
def test_what_no_longer_says_a_fact_is_a_scanner_problem(path, old, new, problem):
    with pytest.raises(ScanError, match=problem):
        scan(replaced(path, old, new))


@pytest.mark.parametrize("path, text, problem", [
    ("lib/main.dart", "void main() async { (await SharedPreferences.getInstance()).setBool('a', true); }", "lib/main.dart:1: the preferences are opened outside"),
    ("lib/main.dart", "void main() { final p = settings.prefs; }", "lib/main.dart:1: a use of the preferences this scanner doesn't read"),
    ("lib/main.dart", "void main() { settings.getSettingString(name); }", "getSettingString takes the key name, which this scanner can't tell"),
    ("lib/app_sources/new.dart", "class New { List<GeneratedFormItem> get sourceConfigSettingFormItems { return [A()]; } }", "the sources' own settings are more than a list"),
    ("android/app/src/main/kotlin/MainActivity.kt", 'val p = getSharedPreferences("x", 0)', "MainActivity.kt: Android code that opens preferences"),
])
def test_another_file_that_reaches_the_settings_is_read_or_a_scanner_problem(path, text, problem):
    with pytest.raises(ScanError, match=problem):
        scan({path: text})


def test_a_setting_another_file_names_is_a_key():
    found = keys(scan({"lib/main.dart": "void main() { settings.prefs?.setString('fromMain', 'x'); settings.getSettingString('fromMain'); }"}).facts)
    assert found["fromMain"] == Key(PREFS, ("fromMain",), "string") and "anAppsOwn" not in found and "fromATest" not in found
````

````diff
diff --git i/tests/test_settings_step.py w/tests/test_settings_step.py
index 78b55d8..86e9923 100644
--- i/tests/test_settings_step.py
+++ w/tests/test_settings_step.py
@@ -1014,9 +1014,12 @@ def test_an_app_with_no_mapping_is_one_note(tmp_path):
 def test_an_app_that_is_no_systems_emulator_gets_no_note(tmp_path):
     dev = nova_device()
     dev.switch = "1"
-    b = bench(tmp_path, dev, [planned(tmp_path, "obtainium", "dev.imranr.obtainium", outcome="install")])
+    install(dev, "dev.imranr.obtainium", 35, "99.0.0", uid=10150)  # newer than reap's facts, which set nothing of it
+    b = bench(tmp_path, dev, [planned(tmp_path, "obtainium", "dev.imranr.obtainium")])
+    before = len(dev.commands)
     plan = b.step.plan(b.run, b.earlier)
     assert plan.notes == [] and plan.lines == [] and not plan.changes
+    assert dev.commands[before:] == ["settings get system flip_button_layout"]  # nothing asked about the app
 
 
 ESDE = "org.es_de.frontend"
diff --git i/tests/test_validate.py w/tests/test_validate.py
index 2c88c09..59f35c5 100644
--- i/tests/test_validate.py
+++ w/tests/test_validate.py
@@ -423,6 +423,11 @@ def test_a_button_that_is_in_no_slot_of_a_by_hand_layout_or_in_a_file_reap_write
                    "config.yaml", user=True, system_ids=IDS)
 
 
+def test_an_app_reap_sets_nothing_in_takes_no_raw_keys():  # Obtainium: its shipped facts, and a mapping with only its review
+    message = problems({"apps": {"obtainium": {"raw": {"FlutterSharedPreferences.xml": {"pinUpdates": False}}}}})
+    assert "apps.obtainium.raw: reap sets none of `obtainium`'s own keys, so it takes no raw keys" in message
+
+
 def test_a_scoped_file_takes_no_raw_keys(apps):
     # FACTS' gamelist.xml has its own keys but scope: system, so only the scope rule can refuse it
     message = problems({"apps": {"retroarch": {"raw": {"gamelist.xml": {"alternativeEmulator": {"label": "x"}}}}}}, apps=apps)
````

- [ ] The code:

````diff
diff --git i/src/reap/obtainium/applist.py w/src/reap/obtainium/applist.py
index d3bdf24..3678414 100644
--- i/src/reap/obtainium/applist.py
+++ w/src/reap/obtainium/applist.py
@@ -1,9 +1,9 @@
 """Obtainium's own app list, read back over adb, and what it lacks of the pack
 (docs/topics/obtainium.md#reading-the-list-back).
 
-What reap knows of the files is from Obtainium's source at v1.7.4: one JSON file for each app, on one line
-(`_writeAppJson` in lib/providers/apps_provider_lifecycle.dart), with `additionalSettings` as JSON in a string
-(`toJson` in lib/models/app.dart)."""
+What reap knows of the files is from Obtainium's source: one JSON file for each app, on one line (`_writeAppJson` in
+lib/providers/apps_provider_lifecycle.dart), with `additionalSettings` as JSON in a string (`toJson` in lib/models/app.dart).
+Obtainium's scanner checks each of these facts (`APP_LIST` in reap.scan.apps.obtainium), so a release that changes one stops its scan."""
 
 from __future__ import annotations
 
diff --git i/src/reap/scan/apps/__init__.py w/src/reap/scan/apps/__init__.py
index eef9031..521c7f0 100644
--- i/src/reap/scan/apps/__init__.py
+++ w/src/reap/scan/apps/__init__.py
@@ -7,9 +7,9 @@ release's name; and `BEYOND`, the storage it knows it leaves alone. A Scan's `wh
 line behind every item, for the report; the stored scan keeps none of it.
 """
 
-from reap.scan.apps import armsx2, dolphin, esde, flycast, hakux, melonds, ppsspp, retroarch, watermelonds
+from reap.scan.apps import armsx2, dolphin, esde, flycast, hakux, melonds, obtainium, ppsspp, retroarch, watermelonds
 
 SCANNERS = {
     "retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds, "hakux": hakux, "armsx2": armsx2,
-    "dolphin": dolphin, "flycast": flycast,
+    "dolphin": dolphin, "flycast": flycast, "obtainium": obtainium,
 }
diff --git i/src/reap/scan/release.py w/src/reap/scan/release.py
index 9ba8f18..14863c2 100644
--- i/src/reap/scan/release.py
+++ w/src/reap/scan/release.py
@@ -7,10 +7,12 @@ from dataclasses import dataclass
 from pathlib import Path
 from urllib.parse import urlparse
 
+from reap.config.builtin import load_builtin
 from reap.errors import ReapError, ScanError
 from reap.net import Http
 from reap.pack.fetch import fetch_pack
 from reap.pack.github import resolve_github
+from reap.pack.model import PackEntry, entry_from_source
 from reap.scan.gitcache import GitCache
 
 
@@ -64,10 +66,20 @@ def pack_release(cache: GitCache, url: str, entry_id: str, http: Http, pack_dir:
         raise ScanError(f"{entry_id}: the pack's entry points at {entry.url}, not {url}")
     if entry.source != "GitHub":
         raise ScanError(f"{entry_id}: the pack's entry is a {entry.source or 'plain'} source, not a GitHub release")
+    return _github_release(cache, url, entry, http)
+
+
+def source_release(cache: GitCache, url: str, app: str, http: Http) -> Release:
+    """The release reap installs for an app that has a source of its own in defaults.yaml instead of a pack entry (Obtainium),
+    picked by that source's settings, at its tag's commit."""
+    return _github_release(cache, url, entry_from_source(app, load_builtin().defaults["apps"][app]["source"]), http)
+
+
+def _github_release(cache: GitCache, url: str, entry: PackEntry, http: Http) -> Release:
     try:
         found = resolve_github(entry, http)
     except ReapError as exc:
-        raise ScanError(f"{entry_id}: {exc}") from exc
+        raise ScanError(f"{entry.id}: {exc}") from exc
     return tag_release(cache, url, found.version)
 
 
````

`src/reap/scan/apps/obtainium.py`, new:

````python file=src/reap/scan/apps/obtainium.py
"""Obtainium's scanner: its settings, the import that takes them, and its app list, read from ImranR98/Obtainium's Dart.

Obtainium keeps its settings in Flutter's preferences file, in its own storage, which adb can't reach. Its "Obtainium import"
reads a file you pick, and puts the settings in it into that file: a settings copy the app only reads (`read`).

Files read:

- lib/providers/settings_provider.dart: nearly every setting. Each call on the preferences names its key as a text, or is in
  one of the helpers in HELPERS, which are compared whole, since each key's type and default rest on what they do;
- lib/app_sources/: the fields each source has on the Source-specific screen, the tokens among them, and the three keys two
  sources keep for themselves;
- lib/providers/apps_provider_import_export.dart: what the import takes, and which settings the export calls secret;
- lib/pages/ and lib/utils/nav_helper.dart: the way to the import and what it says at the end, with the words from
  assets/translations/en.json;
- lib/providers/apps_provider_lifecycle.dart, apps_provider.dart and lib/models/app.dart: the app list, one file for each app,
  which reap reads back. What reap.obtainium.applist goes by is pinned here;
- pubspec.yaml and android/app/build.gradle.kts: the version and the build.

Every Dart file under lib/ that reaches the settings is swept: a call whose key this can't tell is a scanner problem, and so is
Android code that opens preferences.

Keys go by the app's own names, as its import has them. In the preferences file Flutter's plugin puts `flutter.` before each.

The functions the import goes through (IMPORT, APPLY, IMPORT_DATA) are compared whole, token for token, because a pin can't
tell a call that is made from one that a new condition skips. Spacing, comments and the formatter's commas never count.

The release is the one reap installs: Obtainium isn't in the pack, so it's the one the built-in source picks."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from reap.appdata import Alternative, Build, Carried, Facts, Key, Place, Read, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps.dart import Argument, Source
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, source_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/ImranR98/Obtainium.git"
FLAVOR = "normal"
SETTINGS = "lib/providers/settings_provider.dart"
TRANSFER = "lib/providers/apps_provider_import_export.dart"
PROVIDER = "lib/providers/apps_provider.dart"
LIFECYCLE = "lib/providers/apps_provider_lifecycle.dart"
APP = "lib/models/app.dart"
SOURCES = "lib/app_sources/"
APP_SOURCE = SOURCES + "app_source.dart"
HOME = "lib/pages/apps.dart"
SETTINGS_PAGE = "lib/pages/settings.dart"
IMPORT_PAGE = "lib/pages/import_export.dart"
NAVIGATION = "lib/utils/nav_helper.dart"
ENGLISH = "assets/translations/en.json"
PUBSPEC = "pubspec.yaml"
GRADLE = "android/app/build.gradle.kts"
FILES = (SETTINGS, TRANSFER, PROVIDER, LIFECYCLE, APP, APP_SOURCE, HOME, SETTINGS_PAGE, IMPORT_PAGE, NAVIGATION, ENGLISH, PUBSPEC, GRADLE)
PREFS = "FlutterSharedPreferences.xml"
COPY = "import"

BEYOND = (
    "what its plugins keep beside its settings in the preferences file, the language easy_localization saves among them",
    "the type a setting has in the preferences file: Flutter's plugin keeps a decimal and a list as text",
    "the default of searchDeselected, which Obtainium works out from its sources as it runs",
    "the label and the screen of each setting",
    "the settings of one app's entry, which are in its file in app_data, and may hold a token of its own",
    "the links Obtainium takes, which reap.obtainium.link writes",
    "the import's words in another language than English",
    "Import from Downloads, which only a TV shows, and what Android's picker shows",
)

# The helpers every setting goes through.
HELPERS = {
    "_get": "final value = prefs?.get(key); if (value is T) return value; return null;",
    "_getBool": "_get<bool>(key)",
    "_getInt": "_get<int>(key)",
    "_getDouble": "_get<double>(key)",
    "_getString": "_get<String>(key)",
    "getSettingString": "final String? str = _getString(settingId); return str?.isNotEmpty == true ? str : null;",
    "setSettingString": "prefs?.setString(settingId, value); notifyListeners();",
    "getSettingBool": "return _getBool(settingId) ?? false;",
    "setSettingBool": "prefs?.setBool(settingId, value); notifyListeners();",
    "_bgGuardMode": """
        final stored = _getString(key);
        if (stored != null && BgGuardMode.values.any((m) => m.name == stored)) { return BgGuardMode.values.byName(stored); }
        final legacy = _getBool(legacyKey);
        if (legacy != null) { return legacy ? BgGuardMode.checksOnly : BgGuardMode.checksAndUpdates; }
        return BgGuardMode.checksAndUpdates;""",
    "_setBgGuardMode": "prefs?.setString(key, mode.name); notifyListeners();",
}
_GETS = {
    "_getBool": "bool", "_getInt": "int", "_getDouble": "float", "_getString": "string", "getSettingString": "string", "getSettingBool": "bool",
    "getString": "string", "getStringList": "string_set",
}
_SETS = {
    "setBool": "bool", "setInt": "int", "setDouble": "float", "setString": "string", "setStringList": "string_set",
    "setSettingString": "string", "setSettingBool": "bool",
}
_LITERAL = {"bool": r"true|false", "int": r"\d+", "float": r"\d+\.\d+"}
# Outside the settings provider, the calls that take whatever key a screen's field or an imported file has.
COMPUTED = {
    (SETTINGS_PAGE, "item . key"), (SETTINGS_PAGE, "key"), (APP_SOURCE, "e . key"), (TRANSFER, "key"),
}
NO_DEFAULT = frozenset({"searchDeselected"})  # saved, with a default no source line gives

# The import: what it takes of a file with no schemaVersion, as the pack's and reap's have none, and what it does with it.
IMPORT = """
    dynamic decodedJSON;
    try { decodedJSON = jsonDecode(appsJSON); } catch (e) { throw ObtainiumError('${tr('failedToImport')}: ${e.toString()}'); }
    final hasSchemaVersion = decodedJSON is Map && decodedJSON.containsKey('schemaVersion');
    List<App> importedApps;
    ExportSchema? schema;
    try {
      if (hasSchemaVersion) {
        schema = ExportSchema.fromJson(decodedJSON as Map<String, dynamic>);
        importedApps = schema.apps.map(appFromStoredJson).toList();
      } else {
        final newFormat = decodedJSON is! List;
        importedApps = ((newFormat ? decodedJSON['apps'] : decodedJSON) as List<dynamic>).map((e) => appFromStoredJson(e)).toList();
      }
    } catch (e) { throw ObtainiumError('${tr('failedToImport')}: ${e.toString()}'); }
    for (final app in importedApps) {
      if (!isValidAppId(app.id)) {
        AppLogger.warn('Rejected import with unsafe app ID: ${app.id}');
        throw ObtainiumError(tr('invalidInput'));
      }
    }
    await waitForAppsToLoad();
    for (var i = 0; i < importedApps.length; i++) {
      final a = importedApps[i];
      final installedInfo = await getInstalledInfo(a.id);
      importedApps[i] = prepareImportedApp(a, realInstalledVersionOf(a, installedInfo));
    }
    await saveApps(importedApps, onlyIfExists: false);
    bool hasSettings = false;
    if (hasSchemaVersion && schema != null) {
      if (schema.settings != null) { hasSettings = true; _applyImportedSettings(schema.settings!); }
    } else if (decodedJSON is! List && decodedJSON['settings'] != null) {
      hasSettings = true;
      _applyImportedSettings(decodedJSON['settings'] as Map<String, Object?>);
    }
    return MapEntry<List<App>, bool>(importedApps, hasSettings);"""
APPLY = """
    settingsMap.forEach((key, value) {
      if (value is int) { settingsProvider.prefs?.setInt(key, value); }
      else if (value is double) { settingsProvider.prefs?.setDouble(key, value); }
      else if (value is bool) { settingsProvider.prefs?.setBool(key, value); }
      else if (value is List) { settingsProvider.prefs?.setStringList(key, value.whereType<String>().toList()); }
      else if (value is String) { settingsProvider.setSettingString(key, value); }
    });"""
UNDER = "settings"  # where a file has the settings, in IMPORT
# From the file's text to the message: it asks before it writes over an app it has, and says what it took.
IMPORT_DATA = """
    final appsProvider = context.read<AppsProvider>();
    final settingsProvider = context.read<SettingsProvider>();
    try { jsonDecode(data); } catch (e) { throw ObtainiumError(tr('invalidInput')); }
    final conflictCount = appsProvider.appIdsInImportJSON(data).where((id) => appsProvider.apps.containsKey(id)).length;
    if (conflictCount > 0) {
      if (!context.mounted) return;
      final proceed = await showConfirmDialog(
        context,
        title: tr('importX', args: [tr('appsString').toLowerCase()]),
        content: Text(tr('importOverwriteWarning', args: [conflictCount.toString()])),
        confirmText: tr('continue'),
      );
      if (!proceed) return;
    }
    final value = await appsProvider.import(data);
    appsProvider.addMissingCategories(settingsProvider);
    if (!context.mounted) return;
    showMessage(
      '${tr('importedX', args: [plural('apps', value.key.length).toLowerCase()])}${value.value ? ' + ${tr('settings').toLowerCase()}' : ''}',
      context,
    );"""

# What reap.obtainium.applist goes by, each in one function: (file, function, code).
APP_LIST = (
    (LIFECYCLE, "_writeAppJson", "'${(await getAppsDir()).path}/${app.id}.json'"),
    (LIFECYCLE, "_writeAppJson", "jsonEncode(app.toJson())"),
    (APP, "toJson", "'id': id"),
    (APP, "toJson", "'url': url"),
    (APP, "toJson", "'overrideSource': overrideSource"),
    (APP, "toJson", "'additionalSettings': jsonEncode(additionalSettings)"),
    (APP, "isTempId", "return RegExp(r'^[0-9]+$').hasMatch(app.id) || RegExp(r'^[0-9a-f]{12}$').hasMatch(app.id);"),
    (LIFECYCLE, "reconcileInstallStatus", "app = autoDisableVersionDetection(app);"),
    (APP, "autoDisableVersionDetection", "setInstalledVersionMatch(settings, InstalledVersionMatch.off);"),
    (APP, "setInstalledVersionMatch", "settings[versionDetectionSetting] = match != InstalledVersionMatch.off;"),
)
_FOLDER = re.compile(r"'\$\{\(await getAppStorageDir\(\)\)\.path\}/([\w-]+)'")
_EXPORTS = re.compile(r"removeWhere \( \( (?:\w+|\w+ , \w+) \) => \w+ \. endsWith \( '([^']+)' \) \)")
_VERSION = re.compile(r"^version: (\d+(?:\.\d+)+)\+\d+$", re.MULTILINE)


def newest(cache: GitCache, http: Http | None = None) -> Release:
    """The release reap installs, by the source in defaults.yaml, at its tag's commit."""
    return source_release(cache, SOURCE, "obtainium", http or Http())


def scan(tree: Tree) -> Scan:
    tree.fetch([*FILES, *(path for path in tree.paths(SOURCES) if path.endswith(".dart"))])
    where: dict[str, str] = {}
    files = {path: Source(tree.read(path), path) for path in FILES if path.endswith(".dart")}
    suffix = _secret_suffix(files[TRANSFER])
    keys = _keys(tree, files, suffix, where)
    places = {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)),
        COPY: _import(files, _english(tree.read(ENGLISH)), where),
        "app_data": _app_data(files, where),
    }
    where[place_item(PREFS)] = files[SETTINGS].at(files[SETTINGS].one("prefs = await SharedPreferences.getInstance();", "the preferences"))
    version, where["version"] = _version(tree.read(PUBSPEC))
    return Scan(Facts(_build(tree.read(GRADLE), where), version, places, None, keys), where)


# --- settings ----------------------------------------------------------------------------------------


@dataclass
class _Setting:
    """What the calls that name a key say of it."""

    at: str
    gets: set[str] = field(default_factory=set)
    sets: set[str] = field(default_factory=set)
    defaults: set[str] = field(default_factory=set)
    values: tuple[tuple[str, str | None], ...] | None = None


def _keys(tree: Tree, files: dict[str, Source], suffix: str, where: dict[str, str]) -> tuple[Key, ...]:
    found: dict[str, _Setting] = {}
    _provider(files[SETTINGS], found)
    _sweep(tree, files, found)
    passwords = _fields(tree, files[APP_SOURCE], found)
    for name in sorted(passwords):
        if not name.endswith(suffix):
            raise ScanError(f"{found[name].at}: {name} is a password field, but the export leaves out only what ends in {suffix}")
    keys = []
    for name, setting in found.items():
        where[key_item(PREFS, (name,))] = setting.at
        keys.append(_key(name, setting, name.endswith(suffix)))
    return tuple(keys)


def _key(name: str, setting: _Setting, secret: bool) -> Key:
    """One key. What writes it says its type: a getter may also try the type an older version wrote."""
    types = setting.sets or setting.gets
    if len(types) != 1 or (setting.gets and not types <= setting.gets):
        raise ScanError(f"{setting.at}: {name} is written as {_or(setting.sets)} and read as {_or(setting.gets)}")
    if len(setting.defaults) > 1:
        raise ScanError(f"{setting.at}: {name} has more than one default: {_or(setting.defaults)}")
    type, default = next(iter(types)), next(iter(setting.defaults), None)
    if default is None and setting.sets and type != "string" and name not in NO_DEFAULT:
        raise ScanError(f"{setting.at}: no default this scanner can read for {name}")
    return Key(PREFS, (name,), "enum" if setting.values else type, default=default, values=setting.values, secret=secret, saved=bool(setting.sets))


def _or(words: set[str]) -> str:
    return " or ".join(sorted(words)) or "nothing"


def _provider(source: Source, found: dict[str, _Setting]) -> None:
    """Every key the settings provider names."""
    what = "how a setting is read and written"
    skipped = [source.same(name, code, what) for name, code in HELPERS.items()]
    for index in [*_calls(source), *source.find("_bgGuardMode("), *source.find("_setBgGuardMode(")]:
        if not any(start <= index < end for start, end in skipped) and not source.declares(index):
            _call(source, index, found, None)
    _prefs(source)
    enums = {source.tokens[index + 1]: _members(source, index) for index in source.find("enum") if source.tokens[index + 2] == "{"}
    for name in _getters(source):
        _choice(source, name, enums, found)
    _colour(source, found)


def _calls(source: Source) -> list[int]:
    """Where each call that reads or writes a setting has its name."""
    return [index for index, token in enumerate(source.tokens[:-1]) if (token in _GETS or token in _SETS) and source.tokens[index + 1] == "("]


def _call(source: Source, index: int, found: dict[str, _Setting], computed: set[tuple[str, str]] | None) -> None:
    """A call's key, its type and its default."""
    method, arguments = source.tokens[index], source.arguments(index + 1)
    if not arguments:
        raise ScanError(f"{source.at(index)}: {method} names no key")
    guard = method in ("_bgGuardMode", "_setBgGuardMode")
    for argument, type in ((arguments[0], "string"), (arguments[1], "bool")) if method == "_bgGuardMode" else ((arguments[0], None),):
        name = source.string(argument.start, argument.end) or source.constant(source.text(argument.start, argument.end))
        if name is None:
            if computed is not None and (source.path, source.text(argument.start, argument.end)) in computed:
                continue
            raise ScanError(f"{source.at(index)}: {method} takes the key {source.text(argument.start, argument.end)}, which this scanner can't tell")
        setting = found.setdefault(name, _Setting(source.at(index)))
        if method in _SETS or method == "_setBgGuardMode":
            setting.sets.add(_SETS.get(method, "string"))
            continue
        setting.gets.add(type or _GETS[method])
        if not guard:
            default = _default(source, index, _GETS[method])
            if default is not None:
                setting.defaults.add(default)


def _default(source: Source, index: int, type: str) -> str | None:
    """What a read comes to where nothing is set: the value after its ??, or what a comparison takes a missing one for."""
    after = source.close(index + 1) + 1
    sign, value = source.tokens[after], source.tokens[after + 1]
    if source.tokens[index] == "getSettingBool":
        return "false"
    if sign == "??":
        if re.fullmatch(_LITERAL.get(type, "(?!)"), value) and source.tokens[after + 2] in (";", ")"):
            return value
        if type == "string" and source.tokens[after + 2] == ";":
            return source.string(after + 1, after + 2) or None  # an empty text is no text to getSettingString
        return None
    if type == "bool" and sign in ("==", "!=") and value in ("true", "false"):
        return "false" if value == "true" else "true"
    return None


def _prefs(source: Source) -> None:
    """Every use of the preferences is one this scanner reads, or a removal, and they are opened as they are, with no prefix of
    Obtainium's own."""
    declared = source.one("SharedPreferences? prefs;", "the preferences")
    opened = source.one("prefs = await SharedPreferences.getInstance();", "the preferences")
    for index, token in enumerate(source.tokens):
        if token.startswith("SharedPreferences") and index not in (declared, opened + 3):
            raise ScanError(f"{source.at(index)}: the preferences are set up in a way this scanner doesn't read: {source.text(index, index + 4)}")
        if token == "prefs" and index not in (declared + 2, opened):
            dot, method, bracket = source.tokens[index + 1 : index + 4]
            if dot not in (".", "?.") or bracket != "(" or (method not in _GETS and method not in _SETS and method not in ("get", "remove")):
                raise ScanError(f"{source.at(index)}: a use of the preferences this scanner doesn't read: {source.text(index, index + 4)}")
    if len(source.find("prefs?.get(")) != 1:
        raise ScanError(f"{source.at(source.find('prefs?.get(')[-1])}: a setting read with no type")


def _getters(source: Source) -> list[str]:
    return [source.tokens[index + 1] for index in source.find("get") if source.tokens[index + 2] in ("{", "=>")]


def _members(source: Source, index: int) -> list[str]:
    """An enum's names, in order. One with more to it than names isn't read."""
    items = source.arguments(index + 2)
    if any(item.end - item.start != 1 for item in items):
        raise ScanError(f"{source.at(index)}: {source.tokens[index + 1]} is more than a list of names, which this scanner doesn't read")
    return [source.tokens[item.start] for item in items]


def _choice(source: Source, getter: str, enums: dict[str, list[str]], found: dict[str, _Setting]) -> None:
    """A getter that holds what is stored against a list: an enum's names, or two texts it names itself. The key is the one it
    reads as `stored`, and the default is what its last return comes to."""
    start, end = source.body(getter, "a setting's getter")
    guards = source.find("_bgGuardMode(", start, end)
    if guards:
        start, end = source.body("_bgGuardMode", "a setting's getter")
        name = source.string(guards[0] + 2, guards[0] + 3)
    else:
        stored = source.find("final stored =", start, end)
        if not stored:
            if source.find(".values", start, end):
                raise ScanError(f"{source.at(start)}: {getter} goes by an enum, but not by what it has stored, which this scanner doesn't read")
            return
        call = next(index for index in range(stored[0], end) if source.tokens[index] == "(") - 1
        name = source.string(call + 2, call + 3)
    used = {source.tokens[index] for index in range(start, end - 2) if source.tokens[index + 1 : index + 3] == [".", "values"]}
    last = start + max((index for index, token in enumerate(source.tokens[start:end]) if token == "return"), default=0) + 1
    setting = found.get(name or "")
    if setting is None:
        raise ScanError(f"{source.at(start)}: {getter} reads what it has stored by a key this scanner can't tell")
    if not used:
        if setting.gets == {"string"}:
            setting.values, default = _texts(source, getter, last, end)
            setting.defaults = {default}
        return  # a number with a floor (updateInterval)
    if len(used) != 1 or not used <= enums.keys():
        raise ScanError(f"{source.at(start)}: {getter} goes by {_or(used)}, not by one enum of this file")
    kind = used.pop()
    names = enums[kind]
    chosen = re.fullmatch(rf"(?:\(? ?_getBool \( '\w+' \) (?:== (?:true|false)|\?\? false \)) \? {kind} \. \w+(?: \. name)? : )?{kind} \. (\w+)(?: \. name)? ;", source.text(last, end))
    if chosen is None or chosen[1] not in names:
        raise ScanError(f"{source.at(last)}: {getter}'s default isn't one this scanner can read: {source.text(last, end)}")
    by_number = "int" in setting.gets
    values = tuple((str(number), name) if by_number else (name, None) for number, name in enumerate(names))
    setting.values, setting.defaults = values, {str(names.index(chosen[1])) if by_number else chosen[1]}


def _texts(source: Source, getter: str, start: int, end: int) -> tuple[tuple[tuple[str, None], ...], str]:
    """`stored == 'a' || stored == 'b' ? stored! : 'c'`: the three texts, and the last, which is the default."""
    text = source.text(start, end)
    if not re.fullmatch(r"stored == '\w+'(?: \|\| stored == '\w+')* \? stored ! : '\w+' ;", text):
        raise ScanError(f"{source.at(start)}: {getter} holds what it has stored against something this scanner doesn't read: {text}")
    texts = re.findall(r"'(\w+)'", text)
    return tuple((value, None) for value in texts), texts[-1]


def _colour(source: Source, found: dict[str, _Setting]) -> None:
    """themeColor's default, a colour this file names, as the whole number it is stored as."""
    what = "the theme colour's default"
    start, end = source.body("themeColor", what)
    source.one("final int? colorCode = _getInt('themeColor'); return (colorCode != null) ? Color(colorCode) : obtainiumThemeColor;", what, start, end)
    number = source.tokens[source.one("const Color obtainiumThemeColor = Color(", what) + 6]
    if not re.fullmatch(r"0x[0-9a-fA-F]{8}", number):
        raise ScanError(f"{source.path}: {what} is {number}, not a colour's number")
    found["themeColor"].defaults.add(str(int(number, 16)))


def _sweep(tree: Tree, files: dict[str, Source], found: dict[str, _Setting]) -> None:
    """The keys the rest of lib/ names, in every file that reaches the settings."""
    calls = [f"{method}(" for method in (*_GETS, *_SETS)]
    marked = {path for path, _line in tree.lines_holding(["SharedPreferences", "prefs", *calls], (".dart",)) if path.startswith("lib/")}
    for path in sorted(marked - {SETTINGS}):
        source = files[path] if path in files else Source(tree.read(path), path)
        for index, token in enumerate(source.tokens):
            if token.startswith("SharedPreferences"):
                raise ScanError(f"{source.at(index)}: the preferences are opened outside {SETTINGS}")
            if token == "prefs" and source.tokens[index - 1] in (".", "?.") and source.tokens[index + 1] != "==":
                method = source.tokens[index + 2] if source.tokens[index + 1] in (".", "?.") else None
                if method not in _GETS and method not in _SETS and (path, method) not in ((TRANSFER, "get"), (TRANSFER, "getKeys")):
                    raise ScanError(f"{source.at(index)}: a use of the preferences this scanner doesn't read: {source.text(index, index + 4)}")
        for index in _calls(source):
            if source.tokens[index - 1] in (".", "?.") and _on_settings(source, index):
                _call(source, index, found, COMPUTED)
    opened = [path for path, _line in tree.lines_holding(["SharedPreferences"], (".kt", ".java")) if path.startswith("android/app/src/")]
    if opened:
        raise ScanError(f"{opened[0]}: Android code that opens preferences, which this scanner doesn't read")


def _on_settings(source: Source, index: int) -> bool:
    """Whether a call is on the preferences or by a name only the settings provider has: an app's own settings have a
    getString too."""
    return source.tokens[index] in HELPERS or source.tokens[index - 2] == "prefs"


def _fields(tree: Tree, base: Source, found: dict[str, _Setting]) -> set[str]:
    """The keys of the Source-specific screen's fields, and which of them are passwords. Its screen reads and writes each."""
    what, getter = "the sources' own settings", "sourceConfigSettingFormItems"
    passwords: set[str] = set()
    base.same(getter, "[]", what)
    for path in sorted({path for path, _line in tree.lines_holding([f"get {getter}"], (".dart",)) if path.startswith("lib/")} - {APP_SOURCE}):
        source = Source(tree.read(path), path)
        start, end = source.body(getter, what)
        if source.tokens[start] != "[" or source.close(start) != end - 1:
            raise ScanError(f"{source.at(start)}: {what} are more than a list, which this scanner doesn't read")
        for item in source.arguments(start):
            _field(source, item, found, passwords, what)
    if not passwords:
        raise ScanError(f"{SOURCES}: {what} have no password field")
    return passwords


def _field(source: Source, item: Argument, found: dict[str, _Setting], passwords: set[str], what: str) -> None:
    """One field: a text or a switch, or a call to a function of the file that is one."""
    start = item.start
    if source.tokens[start].startswith("_") and source.tokens[start + 1] == "(" and source.close(start + 1) == item.end - 1:
        start, _end = source.body(source.tokens[start], what)
    kind = source.tokens[start]
    if kind not in ("GeneratedFormTextField", "GeneratedFormSwitch"):
        raise ScanError(f"{source.at(item.start)}: a field this scanner doesn't read: {source.text(item.start, item.start + 3)}")
    key, *rest = source.arguments(start + 1)
    name = source.string(key.start, key.end) or source.constant(source.text(key.start, key.end))
    if name is None:
        raise ScanError(f"{source.at(start)}: a field with the key {source.text(key.start, key.end)}, which this scanner can't tell")
    setting = found.setdefault(name, _Setting(source.at(start)))
    switch = kind == "GeneratedFormSwitch"
    setting.gets.add("bool" if switch else "string")
    setting.sets.add("bool" if switch else "string")
    if switch:
        setting.defaults.add("false")  # by getSettingBool, which its screen and its source read it with
    for argument in rest:
        if argument.name == "password":
            if source.text(argument.start, argument.end) not in ("true", "false"):
                raise ScanError(f"{source.at(argument.start)}: whether {name} is a password isn't said outright")
            if source.tokens[argument.start] == "true":
                passwords.add(name)


def _secret_suffix(source: Source) -> str:
    """How a secret's key ends, by what the export leaves out of an entry's settings and of the app's."""
    start, end = source.body("generateExportJSON", "what the export leaves out")
    endings = _EXPORTS.findall(source.text(start, end))
    if len(endings) != 2 or len(set(endings)) != 1:
        raise ScanError(f"{source.at(start)}: what the export leaves out isn't one ending, of an entry's settings and of the app's: {endings}")
    return endings[0]


# --- the import --------------------------------------------------------------------------------------


def _import(files: dict[str, Source], english: dict[str, object], where: dict[str, str]) -> Place:
    """The file the import takes: the settings in it, each replacing its own and no other, and how it is asked for."""
    what = "what the import takes"
    files[TRANSFER].same("import", IMPORT, what)
    files[TRANSFER].same("_applyImportedSettings", APPLY, what)
    page = files[IMPORT_PAGE]
    data, _end = page.same("_importData", IMPORT_DATA, "how the import ends")
    start, end = page.body("_runObtainiumImport", "how the import starts")
    page.one("file = await FilePicker.pickFile();", "how the import starts", start, end)
    page.one("await _importData(context, data);", "how the import starts", start, end)
    where[place_item(COPY)] = page.at(data)
    return Place("file", format="json", keys_from="carried", at=(Alternative("none"),), carries=(Carried(PREFS, (UNDER,)),),
                 read=Read("asked", _steps(files, english), _says(english), _word(english, "continue")))


def _steps(files: dict[str, Source], english: dict[str, object]) -> tuple[str, ...]:
    """What to tap, from the app list on: the button that opens the settings, the row whose page has the import, the import."""
    what = "the way to the import"
    nav = files[NAVIGATION]
    nav.one("SettingsPage()", what, *nav.body("pushSettingsPage", what))
    return (
        _word(english, _tapped(files[HOME], "IconButton(", "onPressed", "NavHelper.pushSettingsPage(", "tooltip", what)),
        _word(english, _tapped(files[SETTINGS_PAGE], "_settingsRow(", "onTap", "ImportSection()", "title", what)),
        _word(english, _tapped(files[IMPORT_PAGE], "ActionListTile(", "onTap", "_runObtainiumImport(", "label", what)),
    )


def _tapped(source: Source, widget: str, action: str, does: str, label: str, what: str) -> str:
    """The name of the words on the one `widget` whose `action` does something: one that is always there."""
    found = []
    for index in source.find(widget):
        tapped = [each for each in source.arguments(index + 1) if each.name == action]
        if tapped and source.find(does, tapped[0].start, tapped[0].end):
            found.append(index)
    if len(found) != 1:
        raise ScanError(f"{source.path}: {what}: {len(found)} of its {widget}…) lead to {does}…), not one")
    hidden = source.condition(found[0])
    if hidden is not None:
        raise ScanError(f"{source.at(hidden)}: {what}: what leads to {does}…) isn't always shown")
    words = source.argument(found[0] + 1, label, what)
    name = source.string(words.start + 2, words.end - 1) if source.tokens[words.start : words.start + 2] == ["tr", "("] else None
    if name is None:
        raise ScanError(f"{source.at(words.start)}: {what}: a {label} this scanner doesn't read: {source.text(words.start, words.end)}")
    return name


def _english(text: str) -> dict[str, object]:
    try:
        words = json.loads(text)
    except ValueError as exc:
        raise ScanError(f"{ENGLISH}: not readable JSON ({exc})") from exc
    if not isinstance(words, dict):
        raise ScanError(f"{ENGLISH}: not a map of words")
    return words


def _word(english: dict[str, object], name: str, holes: int = 0) -> str:
    """The English text called `name`, with as many {} as it should have, and no link to another text."""
    text = english.get(name)
    if not isinstance(text, str) or not text or text.count("{}") != holes or "{" in text.replace("{}", "") or "@:" in text:
        raise ScanError(f"{ENGLISH}: {name} isn't a text with {holes} gaps: {text!r}")
    return text


def _says(english: dict[str, object]) -> dict[str, str]:
    """The message at the end of an import that had settings, for one app and for any other number, as IMPORT_DATA puts it together."""
    counted = english.get("apps")
    if not isinstance(counted, dict) or set(counted) != {"one", "other"}:
        raise ScanError(f"{ENGLISH}: apps isn't a text for one and a text for any other number: {counted!r}")
    return {
        number: _word(english, "importedX", 1).replace("{}", _word(counted, number, 1).lower().replace("{}", "{n}")) + f" + {_word(english, 'settings').lower()}"
        for number in ("one", "other")
    }


# --- the app list, the build -------------------------------------------------------------------------


def _app_data(files: dict[str, Source], where: dict[str, str]) -> Place:
    """The folder with a file for each app, in the app's external storage, or its own where that can't be had."""
    what = "the app list"
    for path, name, code in APP_LIST:
        files[path].one(code, what, *files[path].body(name, what))
    provider, lifecycle = files[PROVIDER], files[LIFECYCLE]
    start, end = provider.body("getAppStorageDir", what)
    provider.one("final extDir = await getExternalStorageDirectory(); if (extDir != null) {", what, start, end)
    provider.one("return extDir;", what, start, end)
    start, end = lifecycle.body("getAppsDir", what)
    for index in range(start, end):
        if match := _FOLDER.fullmatch(lifecycle.tokens[index]):
            where[place_item("app_data")] = lifecycle.at(index)
            return Place("folder", at=(Alternative("app_external", match[1]), Alternative("private", when="fallback")))
    raise ScanError(f"{lifecycle.at(start)}: {what}: getAppsDir names no folder this scanner reads")


def _version(text: str) -> tuple[str, str]:
    match = _VERSION.search(text)
    if match is None:
        raise ScanError(f"{PUBSPEC}: no version: line with a version and a build number")
    return match[1], f"{PUBSPEC}:{text.count(chr(10), 0, match.start()) + 1}"


def _build(text: str, where: dict[str, str]) -> Build:
    """The flavour the release workflow builds, which adds nothing to the package. Its target SDK is Flutter's own, which no
    file of Obtainium's gives."""
    lines = [line.split("//")[0].rstrip() for line in text.splitlines()]
    package = re.findall(r'^\s*applicationId = "([\w.]+)"$', "\n".join(lines), re.MULTILINE)
    target = re.findall(r"^\s*targetSdk = (\d+|flutter\.targetSdkVersion)$", "\n".join(lines), re.MULTILINE)
    flavor = re.search(rf'create\("{FLAVOR}"\) \{{([^}}]*)\}}', "\n".join(lines))
    if len(package) != 1 or len(target) != 1:
        raise ScanError(f"{GRADLE}: not one applicationId and one targetSdk this scanner reads")
    if flavor is None or not re.search(r'applicationIdSuffix = ""$', flavor[1], re.MULTILINE):
        raise ScanError(f"{GRADLE}: no {FLAVOR} flavour whose package has no suffix")
    where["build"] = f"{GRADLE}:{next(number for number, line in enumerate(lines, 1) if 'applicationId = ' in line)}"
    return Build(package[0], FLAVOR, int(target[0]) if target[0].isdigit() else None)
````

- [ ] `uv run reap-scan apps accept obtainium`: `accepted v1.7.6 (9f0bb2c): 91 keys in 3 places`. Never edit the two files it writes.
- [ ] `uv run reap-scan apps scan obtainium --reviewed`: `reproduces the stored scan`; `uv run reap-scan apps scan obtainium`: `No change.`
- [ ] `git diff --stat` shows no other app's stored scan.
- [ ] Both suites: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
- [ ] Commit: `Obtainium's scanner: its settings, its import from a file, and what reap goes by in its app list`

## Checked once, on the real source

46 plausible upstream edits replayed on `v1.7.6`, outside the suite: each stops the scan or is read right. The list is in `tasks/2026-12-31-obtainium-scanner.md`.

## Pre-flight

2026-12-31, on a fresh copy of the branch with this plan's own text applied by a script:

- The patches apply and the new files are the prototype's. `accept` and `scan --reviewed` say what task 4 expects.
- **Both suites pass:** 3,911 passed and 1 skipped on 3.13, and the same on 3.11.
- It found one fault, in this file and not in the code: a diff that ended in a blank line had lost it. Mended, and run again from the start.

**Backlog lines that touch these files** (`tasks/backlog.md`):

| line | what becomes of it |
|---|---|
| 2026-12-31 obtainium-settings: `applist.py`'s facts can come from the scan | kept, and reworded. The scan now checks each of them, so a release that changes one stops it. The schema has no field for an entry's names, a placeholder's form or what Obtainium turns off itself, and one app would use it, so `applist.py` goes on holding them |
| 2026-12-31 obtainium-settings: check A, on a handheld | kept: it is before piece 3 |
| 2026-12-31 obtainium-settings, and 2026-12-25 obtainium-link-length and obtainium-import-read-back: the import step | kept: they are for the next change to `step.py` in `obtainium/`, which this plan doesn't touch |
| 2026-12-31 secrets by name: the step shares one `Secrets` | kept: for piece 3 |
| 2026-12-31 secrets by name's review: whether another app keeps a secret under a second key | kept for the other apps. Obtainium doesn't among its settings; an app's entry may hold a token of its own, which `applist.py` leaves out already |
| 2026-12-22 what-the-tests-catch: `compare.py` lists its fields by hand | kept: this adds `read` to the list, with a test of it |
| 2026-10-16 scanner-sweep: `compare.py` indents only a problem's first line | kept: this scanner's problems are one line each |

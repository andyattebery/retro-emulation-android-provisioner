# ES-DE, Piece 4, What You Change on the Device Stays: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. The implementer commits each task on this branch.

**Goal:** A key of ES-DE's `es_settings.xml` that you changed in ES-DE since reap wrote it is left, with a note on every run.

**Architecture:** The rule core options have, `decide`, moves to a new module of the settings step, `reap.settings.on_record`, which also works out one
file's keys by it (`FileKeys`). `state.json` gets a section `kept` beside `options`, read into the same `OptionsRecord`. An app's mapping says for which
of its files the rule holds, `kept_on_device`; which keys of such a file it leaves out comes from the stored scan.

**Tech Stack:** Python >= 3.11, pytest.

**Spec:** `plans/2026-12-31-esde-settings-design.md`, "What you change on the device (piece 4, decision 4)". The docs are written on this branch
(`5df0f2f`): `docs/topics/writing.md`, "A key you changed on the device", is what the code has to do.

**Status:** run 2027-01-01, all four tasks; the record is `tasks/2027-01-01-esde-kept-on-device.md`. The blocks below are what Tasks 1 to 3 built (`fcf90ff`, `aa24a3e`, `3a5d930`). The fixes after
them changed `state.py`, `on_record.py`, `files.py`, `step.py`, their tests and the docs: the record goes by the file's path now, not by its place. So for the code read the branch.

**Pre-flight, 2027-01-01,** by an Opus agent on a clone of its own: every diff applied, and the counts were as written. What it found, each checked, and what became of it:

1. *high:* with ES-DE's data folder on a card that was out for two runs, or a theme there, or an old copy of the folder on internal storage, the record was lost and the next `apply` wrote over a
   change. Fixed: the record of a file on a card that is out isn't touched;
2. a key that wasn't being written could stop the whole file as ES-DE closed. Fixed;
3. `apply` still wrote unlisted keys of the kinds outside the rule, which the docs denied. Fixed: every key of such a file is held to `plan`'s;
4. after an unconfirmed write, a key put back to ES-DE's default, with no line in the file, was written over. Fixed;
5. a theme whose copy waits came off the record with no line. Fixed;
6. twenty broken lines no test noticed. Two weren't needed and went; the others have tests, but for the few nothing reaches today. 26 lines broken again: each is noticed;
7. kept: a reinstall drops the record (the design), a theme taken out and put back with no `apply` between (as for core options), a new theme with the old one's variant (the table; in the backlog).

## Global constraints

- Work in this worktree, on its branch. Commit each task with `git commit -m "<the subject the task gives>"`: a subject line only, no body, no trailers. Never push,
  merge, rebase or stash.
- Don't touch a device, `adb`, or the main checkout's `var/`. Secrets in tests are made up.
- No code under `src/reap/` names an app, but for the scanners: ES-DE is data.
- Core options behave as before: `tests/test_settings_options.py` changes only in where it imports `decide` from.
- No format number moves, and no golden or expected-output test is added.
- Both Pythons: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.

## Review focus

What the design implies and a person is most likely to meet:

- ES-DE saves its settings as reap closes it: a key to write that changed then stops the file, and is not written over.
- The data folder moves, by `--move-files` or by hand, after a change in ES-DE: the record goes with the file.
- The data folder's card is out for one run: the record stays.
- A theme reap can't read for one run, or a choice it hasn't got: what is on record of its keys stays.
- A number ES-DE writes in another form than the config's is the same value.


| file | change |
|---|---|
| `src/reap/state.py` | `kept` beside `options`: `kept_recorded`, `begin_kept`, `record_kept`, `keep_kept`, `forget_kept`; what the two sections share is in `_begin`, `_settle` and `_keep` |
| `src/reap/appdata/mapping.py` | `Mapping.kept_on_device`, its shape and its check against the stored scan |
| `src/reap/data/apps/esde.yaml` | the switch, for `es_settings.xml` |
| `src/reap/settings/on_record.py` | new: `decide`, for core options and for a file's keys; `FileKeys`, one file in one run; `held_to_plan`, in `apply` |
| `src/reap/settings/files.py` | `KeptKeys`, `KeptFile`, `reads_as`; `rewrite` refuses a key that changed since it was decided on |
| `src/reap/settings/theme.py` | `ThemeWanted.missing`, `named_keys` |
| `src/reap/settings/wanted.py` | `KeyChange.yours` |
| `src/reap/settings/step.py` | the keys go through `FileKeys`; the `record` lines; the record kept in `apply` |
| `src/reap/settings/options.py` | takes `decide` from `on_record` |

Each task's code is a diff against the commit before it. Apply it with `git apply`, run the tests it names, read the diff through once, commit.

## Task 1: the record in state.json

**Produces:** `DeviceState.kept_recorded(app, first_install_time) -> dict[place, OptionsRecord]`, `begin_kept`, `record_kept`, `keep_kept(…, drop)`, `forget_kept(app, place)`; `OptionsRecord.known(held, typed, same)`; `OptionsRecord.path`.

- [ ] **Step 1: apply this diff**

````diff
diff --git a/src/reap/state.py b/src/reap/state.py
index d06a800..13d800f 100644
--- a/src/reap/state.py
+++ b/src/reap/state.py
@@ -3,6 +3,7 @@
 from __future__ import annotations
 
 import json
+import operator
 import os
 from collections.abc import Callable, Collection
 from dataclasses import dataclass, field
@@ -11,7 +12,7 @@ from pathlib import Path
 
 EMPTY = {
     "pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None, "settings": {}, "places": {},
-    "presets": {}, "options": {}, "themes": {},
+    "presets": {}, "options": {}, "kept": {}, "themes": {},
 }
 
 
@@ -30,28 +31,50 @@ def write_json_atomic(path: Path, data, *, indent: int | None = 2) -> None:
 
 @dataclass(frozen=True)
 class OptionsRecord:
-    """What reap knows of one core options file: `values`, by option, the value it last wrote there or found there as wanted; `made`,
+    """What reap knows of one core options file, or of an app's file whose keys it leaves once you changed them on the device: `values`, by option or key path, the value it last wrote there or found there as wanted; `made`,
     whether it made the file; `there`, whether the file was there then, since a value can be right without one; `begun`, each option of a write it never saw finished, with the value before, the one to come and whether you typed that; and
     `untyped`, the value of each that nobody typed for that file, or that your config has stopped naming: what tells a value of reap's
-    own, and not one to hold you to."""
+    own, and not one to hold you to. `path` is where an app's file was; a core options file is on record by its path."""
 
     values: dict[str, str] = field(default_factory=dict)
     made: bool = False
     begun: dict[str, tuple[str | None, str, bool]] = field(default_factory=dict)
     untyped: dict[str, str] = field(default_factory=dict)
     there: bool = True
+    path: str | None = None
 
-    def known(self, held: Callable[[str], str | None], typed: bool) -> dict[str, str]:
+    def known(
+        self, held: Callable[[str], str | None], typed: bool, same: Callable[[str, str], bool] = operator.eq,
+    ) -> dict[str, str]:
         """What counts as on record for a value you `typed`, or for one nobody did: `values`, with each option of an unfinished write
         that the file, by what it `held`, has another value for than before it: that write landed, whatever the value is now. For a
-        value nobody typed, `untyped` too."""
+        value nobody typed, `untyped` too. `same` says whether two texts are one value to the app."""
         landed = {
             name: new for name, (old, new, was_typed) in self.begun.items()
-            if (was_typed or not typed) and (now := held(name)) is not None and now != old
+            if (was_typed or not typed) and (now := held(name)) is not None and (old is None or not same(now, old))
         }
         return {**({} if typed else self.untyped), **self.values, **landed}
 
 
+def _begin(record: dict, changes: dict[str, tuple[str | None, str, bool]]) -> None:
+    record.setdefault("begun", {}).update({name: list(change) for name, change in changes.items()})
+
+
+def _settle(record: dict, values: dict[str, str], typed: Collection[str]) -> None:
+    for name, value in values.items():
+        for past in ("values", "untyped", "begun"):
+            record.get(past, {}).pop(name, None)
+        (record["values"] if name in typed else record.setdefault("untyped", {}))[name] = value
+
+
+def _keep(record: dict, names: dict[str, bool]) -> None:
+    for name in [name for name in record["values"] if not names.get(name)]:
+        record.setdefault("untyped", {})[name] = record["values"].pop(name)
+    record["begun"] = {
+        name: [old, new, was_typed and names[name]] for name, (old, new, was_typed) in record.get("begun", {}).items() if name in names
+    }
+
+
 class DeviceState:
     def __init__(self, path: Path, data: dict):
         self.path = Path(path)
@@ -175,24 +198,36 @@ class DeviceState:
     def options_recorded(self, app: str, first_install_time: str | None) -> dict[str, OptionsRecord]:
         """The app's core options files, by path on the device (docs/topics/writing.md#what-reap-records). None of them where they
         were made under another firstInstallTime, as for the presets."""
-        entry = self.data["options"].get(app) or {}
+        return self._recorded("options", app, first_install_time)
+
+    def kept_recorded(self, app: str, first_install_time: str | None) -> dict[str, OptionsRecord]:
+        """The app's files whose keys are left once you changed them on the device, by place (docs/topics/writing.md#a-key-you-changed-on-
+        the-device). None of them under another firstInstallTime, as for the options."""
+        return self._recorded("kept", app, first_install_time)
+
+    def _recorded(self, section: str, app: str, first_install_time: str | None) -> dict[str, OptionsRecord]:
+        entry = self.data[section].get(app) or {}
         if entry.get("first_install_time") != first_install_time:
             return {}
         return {
-            path: OptionsRecord(
-                dict(record["values"]), record["made"], {name: tuple(each) for name, each in record.get("begun", {}).items()},
-                dict(record.get("untyped", {})), record["there"],
+            name: OptionsRecord(
+                dict(record["values"]), record.get("made", False), {key: tuple(each) for key, each in record.get("begun", {}).items()},
+                dict(record.get("untyped", {})), record.get("there", True), record.get("path"),
             )
-            for path, record in entry.get("files", {}).items()
+            for name, record in entry.get("files", {}).items()
         }
 
-    def _options(self, app: str, path: str, first_install_time: str | None, made: bool) -> dict:
-        """One options file's record, to add to: a new one where reap `made` the file. Those from another install go first."""
-        entry = self.data["options"].get(app) or {}
+    def _files(self, section: str, app: str, first_install_time: str | None) -> dict[str, dict]:
+        """The app's records of files in one section, to add to. Those from another install go first."""
+        entry = self.data[section].get(app) or {}
         if entry.get("first_install_time") != first_install_time:
             entry = {"first_install_time": first_install_time, "files": {}}
-        self.data["options"][app] = entry
-        files = entry.setdefault("files", {})
+        self.data[section][app] = entry
+        return entry.setdefault("files", {})
+
+    def _options(self, app: str, path: str, first_install_time: str | None, made: bool) -> dict:
+        """One options file's record, to add to: a new one where reap `made` the file."""
+        files = self._files("options", app, first_install_time)
         if made or path not in files:
             files[path] = {"values": {}, "made": made, "there": True}
         return files[path]
@@ -202,8 +237,7 @@ class DeviceState:
     ) -> None:
         """Options reap is about to write, each with the value before, the one to come and whether you typed that: on record until record_options says they're
         written."""
-        begun = self._options(app, path, first_install_time, made).setdefault("begun", {})
-        begun.update({name: list(change) for name, change in changes.items()})
+        _begin(self._options(app, path, first_install_time, made), changes)
 
     def record_options(
         self, app: str, path: str, values: dict[str, str], typed: Collection[str], first_install_time: str | None, made: bool = False,
@@ -215,10 +249,7 @@ class DeviceState:
         if record["there"] and not there:
             record = self._options(app, path, first_install_time, made=True)  # a new record
         record.update({"at": now(), "there": there, "made": record["made"] and there})
-        for name, value in values.items():
-            for past in ("values", "untyped", "begun"):
-                record.get(past, {}).pop(name, None)
-            (record["values"] if name in typed else record.setdefault("untyped", {}))[name] = value
+        _settle(record, values, typed)
 
     def keep_options(self, app: str, in_effect: dict[str, dict[str, bool]], first_install_time: str | None) -> None:
         """Of each file in `in_effect`, only the options you typed there, those with true, stay in the record's `values`: one taken out of the
@@ -226,12 +257,43 @@ class DeviceState:
         entry = self.data["options"].get(app) or {}
         for path, names in in_effect.items() if entry.get("first_install_time") == first_install_time else ():
             if path in entry.get("files", {}):
-                record = entry["files"][path]
-                for name in [name for name in record["values"] if not names.get(name)]:
-                    record.setdefault("untyped", {})[name] = record["values"].pop(name)
-                record["begun"] = {
-                    name: [old, new, was_typed and names[name]] for name, (old, new, was_typed) in record.get("begun", {}).items() if name in names
-                }
+                _keep(entry["files"][path], names)
+
+    def _kept(self, app: str, place: str, path: str, first_install_time: str | None) -> dict:
+        """One kept file's record, to add to, with where the file is now."""
+        record = self._files("kept", app, first_install_time).setdefault(place, {"values": {}})
+        record["path"] = path
+        return record
+
+    def begin_kept(
+        self, app: str, place: str, path: str, changes: dict[str, tuple[str | None, str, bool]], first_install_time: str | None,
+    ) -> None:
+        """Keys reap is about to write in a file whose keys are left once you changed them, each as `begin_options` has it."""
+        _begin(self._kept(app, place, path, first_install_time), changes)
+
+    def record_kept(
+        self, app: str, place: str, path: str, values: dict[str, str], typed: Collection[str], first_install_time: str | None,
+    ) -> None:
+        """The keys reap wrote in such a file, or found as wanted, with which of them somebody `typed`."""
+        record = self._kept(app, place, path, first_install_time)
+        record["at"] = now()
+        _settle(record, values, typed)
+
+    def keep_kept(
+        self, app: str, place: str, path: str, in_effect: dict[str, bool], first_install_time: str | None, drop: Collection[str] = (),
+    ) -> None:
+        """Of such a file's record, what still counts: of the keys, those `in_effect` as `keep_options` has it, and none of those in `drop`."""
+        if place not in self.kept_recorded(app, first_install_time):
+            return
+        record = self._kept(app, place, path, first_install_time)
+        for name in drop:
+            for past in ("values", "untyped", "begun"):
+                record.get(past, {}).pop(name, None)
+        _keep(record, in_effect)
+
+    def forget_kept(self, app: str, place: str) -> None:
+        """Drop such a file's record: the file is gone, or is another one."""
+        (self.data["kept"].get(app) or {}).get("files", {}).pop(place, None)
 
     def record_theme(self, app: str, name: str, source: str) -> None:
         """A theme reap copied to the device from `source`, its folder in the workspace. Nothing goes by it: the folders on the device say
diff --git a/tests/test_state.py b/tests/test_state.py
index 5018e39..48dfcb6 100644
--- a/tests/test_state.py
+++ b/tests/test_state.py
@@ -143,6 +143,35 @@ def test_a_write_cut_off_counts_as_typed_only_where_the_value_was(tmp_path):
     assert state.options_recorded("retroarch", "t1")["/a.opt"].begun == {"x": ("1", "2", False), "y": ("1", "2", False)}
 
 
+def test_the_record_of_a_kept_file_goes_by_its_place_and_follows_its_path(tmp_path, monkeypatch):
+    monkeypatch.setattr(state_module, "now", lambda: "2027-01-01T17:00:00+00:00")
+    path = tmp_path / "S1" / "state.json"
+    path.parent.mkdir()
+    path.write_text(json.dumps({"options": {}}))  # a file from before the section gets it
+    state = DeviceState.load(path)
+    state.keep_kept("esde", "s.xml", "/a/s.xml", {"x": True}, "t1")  # nothing on record, so nothing is made
+    assert state.data["kept"] == {} and state.kept_recorded("esde", "t1") == {}
+    state.begin_kept("esde", "s.xml", "/a/s.xml", {"x": ("0", "1", True), "y": (None, "2", False)}, "t1")
+    state.record_kept("esde", "s.xml", "/a/s.xml", {"x": "1", "y": "2", "z": "3"}, ["x", "z"], "t1")
+    state.save()
+    assert json.loads(path.read_text())["kept"]["esde"] == {"first_install_time": "t1", "files": {"s.xml": {
+        "path": "/a/s.xml", "at": "2027-01-01T17:00:00+00:00", "values": {"x": "1", "z": "3"}, "untyped": {"y": "2"}, "begun": {}}}}
+    state = DeviceState.load(path)
+    assert state.options_recorded("esde", "t1") == {} == state.kept_recorded("esde", "t2")
+    state.begin_kept("esde", "s.xml", "/b/s.xml", {"z": ("3", "4", True)}, "t1")
+    state.keep_kept("esde", "s.xml", "/b/s.xml", {"x": False, "y": False}, "t1", drop=["z", "w"])
+    assert state.kept_recorded("esde", "t1") == {"s.xml": OptionsRecord({}, untyped={"x": "1", "y": "2"}, path="/b/s.xml")}
+    state.forget_kept("esde", "s.xml")
+    state.forget_kept("ppsspp", "s.xml")
+    assert state.kept_recorded("esde", "t1") == {}
+
+
+def test_a_write_cut_off_landed_only_where_the_value_is_another_one_to_the_app():
+    record = OptionsRecord(begun={"x": ("0.5", "0.75", True)})
+    assert record.known({"x": "0.500000"}.get, typed=True) == {"x": "0.75"}
+    assert record.known({"x": "0.500000"}.get, typed=True, same=lambda one, other: float(one) == float(other)) == {}
+
+
 def test_the_file_is_written_only_when_something_changed(tmp_path):
     path = tmp_path / "S1" / "state.json"
     state = DeviceState.load(path)
````

- [ ] **Step 2: run its tests, and see them pass.** Run: `uv run --isolated --python 3.13 pytest -q tests/test_state.py tests/test_settings_options.py`
- [ ] **Step 3: commit:** `state.json records a file's keys as it does a core's options`

## Task 2: the switch in the mapping

**Produces:** `Mapping.kept_on_device: tuple[str, ...]`.

- [ ] **Step 1: apply this diff**

````diff
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index a9cce00..d51cc01 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -17,7 +17,7 @@ from typing import Any
 import yaml
 
 from reap.appdata.common import BUTTONS, SLOTS, _check, _path, _write_atomic, text
-from reap.appdata.scan import Facts, Key, StoredScan, bool_words, data_folder_moves, find_key, own_files, you_pick
+from reap.appdata.scan import Facts, Key, StoredScan, bool_words, data_folder_moves, find_key, is_private, own_files, you_pick
 from reap.appdata.settings import Setting
 from reap.appdata.themes import THEME_CHOICES
 from reap.errors import ConfigError
@@ -459,7 +459,8 @@ class Mapping:
     `by_hand` says every setting is set in the app, in place of routes. `emulator`, for a frontend, is where it keeps
     each system's emulator. `system_files` says whose files each of its system-files places takes. `shader` says how the
     app takes a look from its own shader pack, and `theme`, for a frontend with themes, how it is told which to use. `accounts` gives, for
-    each account of yours the app signs in to, the key of each of its parts."""
+    each account of yours the app signs in to, the key of each of its parts. `kept_on_device` are the files whose keys reap leaves once you
+    changed them on the device."""
 
     app: str
     reviewed: Reviewed | None
@@ -476,6 +477,7 @@ class Mapping:
     shader: Shader | None = None
     theme: ThemeKeys | None = None
     accounts: dict[str, dict[str, KeyRef]] = field(default_factory=dict)
+    kept_on_device: tuple[str, ...] = ()
 
     @property
     def sets_nothing(self) -> bool:
@@ -529,7 +531,7 @@ def _read_mapping(path: Path) -> tuple[str, dict[str, Any]]:
 
 _MAPPING_BLOCKS = (
     "reviewed", "first_run", "chords", "unbound", "binds", "pad", "data_folder", "by_hand", "emulator", "system_files", "shader",
-    "theme", "accounts", "settings",
+    "theme", "accounts", "kept_on_device", "settings",
 )
 
 
@@ -610,6 +612,14 @@ def _accounts_from(data: Any) -> dict[str, dict[str, KeyRef]]:
     return {name: {part: _key_ref(f"{name}.{part}", ref) for part, ref in parts.items()} for name, parts in accounts.items()}
 
 
+def _files_from(data: Any) -> tuple[str, ...]:
+    if not isinstance(data, list) or not data or not all(isinstance(file, str) and file for file in data):
+        raise ValueError(f"expected a list of files, not {data!r}")
+    if twice := next((file for file in data if data.count(file) > 1), None):
+        raise ValueError(f"names {twice} twice")
+    return tuple(data)
+
+
 def _block(path: Path, block: str, build: Callable[[Any], Any], data: Any) -> Any:
     """One block of the mapping, built; a shape error is a ConfigError naming the file and the block."""
     try:
@@ -667,6 +677,7 @@ def load_mapping(apps_dir: Path, app: str) -> Mapping | None:
         shader=block("shader", _shader_from),
         theme=block("theme", lambda d: ThemeKeys(**_map(d))),
         accounts=block("accounts", _accounts_from) or {},
+        kept_on_device=block("kept_on_device", _files_from) or (),
     )
 
 
@@ -849,6 +860,17 @@ def _account_problems(mapping: Mapping, facts: Facts, own: dict, key_problem: Ca
     return problems
 
 
+def _kept_problems(mapping: Mapping, own: dict, facts: Facts) -> list[str]:
+    """What is wrong with the files whose keys are left once changed on the device, against the stored scan."""
+    problems = []
+    for file in mapping.kept_on_device:
+        if file not in own or own[file].scope is not None:
+            problems.append(f"{file} isn't an unscoped file place with its own keys")
+        elif is_private(facts, file):
+            problems.append(f"{file} is in the app's own storage, where reap can't write")
+    return problems
+
+
 def raw_refusal(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str | None:
     """Why `apps.<app>.raw` can't set a key, with what to set instead; None when it can (docs/topics/settings.md#an-apps-
     own-keys). A folder only a pick grants; a key that moves a folder reap has a setting for, which also makes the folder
@@ -896,6 +918,8 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
         problems.append("theme: a by_hand mapping takes no theme block")
     if mapping.by_hand is not None and mapping.accounts:
         problems.append("accounts: a by_hand mapping takes no accounts block")
+    if mapping.by_hand is not None and mapping.kept_on_device:
+        problems.append("kept_on_device: a by_hand mapping takes no files")
     if stored is None:
         if mapping.by_hand is None or names_more or mapping.refusals:
             problems.append("no stored scan to check the mapping against; without one a mapping says by_hand and nothing that names a file or key")
@@ -988,6 +1012,7 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
         if mapping.theme is not None:
             problems.extend(f"theme: {problem}" for problem in _theme_problems(mapping, facts, own, key_problem))
         problems.extend(f"accounts.{problem}" for problem in _account_problems(mapping, facts, own, key_problem))
+        problems.extend(f"kept_on_device: {problem}" for problem in _kept_problems(mapping, own, facts))
         # a file route writes a button setting's `none` as the mapping's `unbound`, so the two go together
         writes_buttons = any(
             route.route == "file" and (setting := settings.get(name)) is not None and setting.type == "button"
diff --git a/tests/test_appdata_kept_block.py b/tests/test_appdata_kept_block.py
new file mode 100644
index 0000000..43e6a27
--- /dev/null
+++ b/tests/test_appdata_kept_block.py
@@ -0,0 +1,36 @@
+"""The mapping's `kept_on_device` list (docs/topics/scanning.md#appyaml-the-mapping), held to the shipped stored scans."""
+
+import pytest
+
+from reap.appdata import check_mapping, data_dir, load_mapping, load_settings, load_stored
+from reap.errors import ConfigError
+
+SETTINGS = load_settings()
+
+
+def checked(tmp_path, files, app="esde", extra=""):
+    (tmp_path / f"{app}.yaml").write_text(f"reviewed: {{release: v1, commit: abc, version: '1'}}\nkept_on_device: {files}\n{extra}", encoding="utf-8")
+    got = load_mapping(tmp_path, app)
+    check_mapping(got, load_stored(data_dir() / "apps", app), SETTINGS)
+    return got
+
+
+def test_a_mapping_that_lists_a_file_sets_something(tmp_path):
+    got = checked(tmp_path, "[es_settings.xml]")
+    assert got.kept_on_device == ("es_settings.xml",) and not got.sets_nothing and got.uses() == set()
+
+
+@pytest.mark.parametrize("files, app, extra, problem", [
+    ("[gamelist.xml]", "esde", "", "kept_on_device: gamelist.xml isn't an unscoped file place with its own keys"),
+    ("[themes]", "esde", "", "kept_on_device: themes isn't an unscoped file place"),
+    ("[nowhere.xml]", "esde", "", "kept_on_device: nowhere.xml isn't an unscoped file place"),
+    ("[me.magnum.melonds_preferences.xml]", "melonds", "", "is in the app's own storage, where reap can't write"),
+    ("[es_settings.xml]", "esde", "by_hand: {where: in its menu}\n", "kept_on_device: a by_hand mapping takes no files"),
+    ("es_settings.xml", "esde", "", "kept_on_device: expected a list of files, not 'es_settings.xml'"),
+    ("[]", "esde", "", "kept_on_device: expected a list of files"), ("[1]", "esde", "", "kept_on_device: expected a list of files"),
+    ("[es_settings.xml, es_settings.xml]", "esde", "", "kept_on_device: names es_settings.xml twice"),
+])
+def test_it_is_held_to_the_stored_scan_and_its_shape(tmp_path, files, app, extra, problem):
+    with pytest.raises(ConfigError) as info:
+        checked(tmp_path, files, app, extra)
+    assert problem in str(info.value)
````

- [ ] **Step 2: run its tests, and see them pass.** Run: `uv run --isolated --python 3.13 pytest -q tests/test_appdata_kept_block.py tests/test_appdata.py`
- [ ] **Step 3: commit:** `a mapping lists the files whose keys are left once changed on the device`

## Task 3: the rule, in the settings step

**Consumes:** Tasks 1 and 2. Six existing tests change: a second run needs the first one's record saved, a theme named at ES-DE's default goes on record, and a built-in value no longer goes over another one on the device.

- [ ] **Step 1: apply this diff**

````diff
diff --git a/src/reap/data/apps/esde.yaml b/src/reap/data/apps/esde.yaml
index 8bb547c..6ea5fb1 100644
--- a/src/reap/data/apps/esde.yaml
+++ b/src/reap/data/apps/esde.yaml
@@ -14,6 +14,7 @@ accounts:
   screenscraper:
     username: {file: es_settings.xml, key: ScraperUsernameScreenScraper}
     password: {file: es_settings.xml, key: ScraperPasswordScreenScraper}
+kept_on_device: [es_settings.xml]  # what you change in ES-DE's own menus stays
 settings:
   controls.layout: {route: file, file: es_settings.xml, key: InputSwapButtons, encoder: text, values: {xbox: "false", nintendo: "true"}}
   controls.on_screen: {route: file, file: es_settings.xml, key: InputTouchOverlay, encoder: text, values: {shown: "true", hidden: "false"}}
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 4398b5d..d1cbc23 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -63,6 +63,29 @@ class Recorded:
     there: bool
 
 
+@dataclass(frozen=True)
+class KeptKeys:
+    """The keys to write in a file that go by the rule for what you changed on the device (reap.settings.on_record): `before`, by key path, what each
+    counts as until it is written, its default where the file has no line for it."""
+
+    before: dict[tuple[str, ...], str | None]
+
+
+@dataclass
+class KeptFile:
+    """What is to become of the record of a file whose keys are left once you changed them on the device, by the file's `place` and its `path` now:
+    `in_effect`, each key with a wanted value, with whether you typed it; `right`, the value of each that is as wanted and isn't on record so; `left`, those reap
+    leaves; `off`, those on record that count for nothing, since the theme they are for is gone; `gone`, that the record is of a file that isn't there any more."""
+
+    place: str
+    path: str
+    in_effect: dict[str, bool] = field(default_factory=dict)
+    right: dict[str, str] = field(default_factory=dict)
+    left: set[str] = field(default_factory=set)
+    off: tuple[str, ...] = ()
+    gone: bool = False
+
+
 @dataclass
 class FileWork:
     """One of an app's files with keys to change. `old` holds each changed key's value in the file now (None: absent),
@@ -72,7 +95,7 @@ class FileWork:
     `plan` lists, and `was` the bytes of the file the decision to write was made on, None for one that wasn't there.
     `made_in` is the folder of an own file the app makes only as it saves (its place's `made`), so reap makes it: in that
     folder alone, which the app's first run makes. One adb made would be adb's, and the app couldn't save its other files
-    there. `options` is for a core options file."""
+    there. `options` is for a core options file, and `kept` for one whose keys are left once you changed them on the device."""
 
     place: str
     path: str
@@ -86,6 +109,7 @@ class FileWork:
     was: bytes | None = None
     made_in: str | None = None
     options: OptionsFile | None = None
+    kept: KeptKeys | None = None
 
     @property
     def shown(self) -> str:
@@ -178,7 +202,8 @@ class AppWork:
     them. `in_effect` maps each options file's path to the options in effect for it, each with whether you typed it for that file, and `right`
     holds the paths of those that need nothing written: all is as the config wants. `arriving` holds the system files your library is
     about to bring, which count as there, and those that are late, which don't. `left` are the copies a stopped run left beside the app's files.
-    `theme` is a theme of yours to copy to the device before its keys are written."""
+    `theme` is a theme of yours to copy to the device before its keys are written. `kept` are the files whose keys are left once you changed them on
+    the device, with what is to become of their record."""
 
     key: str
     package: str
@@ -214,6 +239,7 @@ class AppWork:
     arriving: Arriving = field(default_factory=Arriving)
     left: list[str] = field(default_factory=list)
     theme: ThemeCopy | None = None
+    kept: list[KeptFile] = field(default_factory=list)
 
 
 def _lost(dev: DeviceLike) -> bool:
@@ -314,17 +340,18 @@ class Reads:
         return doc.get(key) if doc is not None else None
 
 
+def reads_as(current: str | None, stored: Key | None, unbound: str | None, below: str | None = None) -> str | None:
+    """What a key's value in a file comes to: an absent key as `below`, where there is a file below, else as the stored key's default, else, for a button
+    or binding key, as the mapping's unbound; None where nothing says."""
+    if current is not None or below is not None or stored is None:
+        return current if current is not None else below
+    return unbound if stored.default is None and stored.type in ("button", "binding") else stored.default
+
+
 def same(current: str | None, wanted: str, stored: Key | None, unbound: str | None, below: str | None = None) -> bool:
-    """Whether a key holds the wanted value already (design decision 6): an absent key reads as `below` (the file
-    below's wanted value, in a scoped file that layers on another), else as the stored key's default, else, for a
-    button or binding key, as the mapping's unbound; else it never matches. A number is compared as one (same_value)."""
-    if current is None and below is not None:
-        current = below
-    elif current is None and stored is not None:
-        if stored.default is not None:
-            current = stored.default
-        elif stored.type in ("button", "binding"):
-            current = unbound
+    """Whether a key holds the wanted value already (design decision 6), an absent one by what it reads as (`reads_as`; `below` is the file
+    below's wanted value, in a scoped file that layers on another), and never where nothing says. A number is compared as one (same_value)."""
+    current = reads_as(current, stored, unbound, below)
     return current is not None and same_value(stored, current, wanted)
 
 
@@ -345,7 +372,8 @@ def rewrite(
     copied into the old one and read back, and the copy removed whether or not that worked (reap.device.staged). A file written whole is written only over the bytes
     it was decided on (`was`); another is a FormatError, and the file is left. A scoped file that wasn't there when the
     work was planned, and still isn't, starts empty, or a core options file as another (`_first_lines`), and is created,
-    with no original to keep; one that appeared since (closing the app can write it) is read like any other. `writing` is
+    with no original to keep; one that appeared since (closing the app can write it) is read like any other. A key under the rule for what you
+    changed on the device that has another value by now than it was decided on is a FormatError, and the file is left. `writing` is
     called just before the file itself is written: from then on a failure can leave part of it. Returns
     None when the file reads back as the bytes pushed; else what differs: the first managed key that didn't read back,
     or `bytes differ` when every one did. MissingFile and FormatError fail this file; any other DeviceError is adb
@@ -356,6 +384,9 @@ def rewrite(
         # written whole only over the bytes it was decided on: a preset saved in the app since then is yours
         raise FormatError(f"{file.path} changed since it was read; run plan again")
     doc = parse(file.format, data)
+    for key in [change.key for change in file.changes if file.kept is not None and change.key in file.kept.before]:
+        if doc.get(key) not in (file.kept.before[key], file.old[key]):  # the app saved it as it closed
+            raise FormatError(f"{'/'.join(key)} changed on the device since it was read; run plan again")
     if not created and not original.exists():
         original.parent.mkdir(parents=True, exist_ok=True)
         original.write_bytes(keep(data))
diff --git a/src/reap/settings/on_record.py b/src/reap/settings/on_record.py
new file mode 100644
index 0000000..e9b37ce
--- /dev/null
+++ b/src/reap/settings/on_record.py
@@ -0,0 +1,158 @@
+"""A value you changed on the device since reap wrote it (docs/topics/writing.md#a-key-you-changed-on-the-device), for the settings step: whether
+one is to be written or left (`decide`, which a core's options go by too), and the keys of a file that the app's mapping lists in
+`kept_on_device` (`FileKeys`). Which keys of such a file the rule leaves out comes from the stored scan: nothing here names an app."""
+
+from __future__ import annotations
+
+import operator
+from collections.abc import Callable, Collection
+from dataclasses import replace
+from functools import partial
+
+from reap.appdata import Facts, Key, same_value
+from reap.config.paths import alike, volume_of
+from reap.settings.files import AppWork, FileWork, KeptFile, KeptKeys, Reads, reads_as
+from reap.settings.formats import Document
+from reap.settings.wanted import KeyChange
+from reap.state import OptionsRecord
+
+
+def decide(
+    held: str | None, default: str | None, wanted: str, typed: bool, record: str | None, same: Callable[[str, str], bool] = operator.eq,
+) -> str:
+    """Whether a value is `right`, or reap is to `write` it or `leave` it: the two tables of docs/topics/writing.md, for a core's options
+    (#retroarchs-core-options-files) and for a file's keys (#a-key-you-changed-on-the-device). `held` is the file's value, None where it has no line
+    for it; `typed` whether you typed the wanted value; `record` the value reap last wrote or found right there; `same` whether two texts are one
+    value to the app."""
+
+    def one(a: str | None, b: str | None) -> bool:
+        return a == b or (a is not None and b is not None and same(a, b))
+
+    now = held if held is not None else default
+    if one(now, wanted):
+        return "right"
+    if typed:
+        return "leave" if one(record, wanted) else "write"
+    if record is None:
+        return "write" if one(now, default) else "leave"
+    return "write" if one(now, record) else "leave"
+
+
+def named(key: tuple[str, ...]) -> str:
+    """A key path as the record and `plan` have it."""
+    return "/".join(key)
+
+
+def _by(change: KeyChange) -> str:
+    """Where a wanted value is from, as the end of a note's second half."""
+    if change.yours:
+        return "in your config"
+    return "as reap works it out" if change.why is not None else "as reap's built-in value"
+
+
+class FileKeys:
+    """One file whose keys are left once you changed them on the device, in one run: `doc`, None where it isn't there, and the `record` of it,
+    if any. `theme` are the keys of a frontend's theme, where your config names one that is `missing` from the device: what is on record of
+    them counts for nothing. `held` are keys your config names whose value reap can't work out now, so they stay on record."""
+
+    def __init__(
+        self, reads: Reads, work: AppWork, place: str, path: str, doc: Document | None, record: OptionsRecord | None,
+        held: Collection[tuple[str, ...]] = (), missing: Collection[tuple[str, ...]] = (),
+    ):
+        self.facts: Facts = reads.facts
+        self.work, self.there = work, doc is not None
+        self.off = {named(key) for key in missing}
+        self.away = record is not None and self._away(reads, path, doc, record)
+        gone = record is not None and not self.away and self._gone(reads, path, doc, record)
+        self.record = record if record is not None and not gone and not self.away else OptionsRecord()
+        on_record = {*self.record.values, *self.record.untyped, *self.record.begun}
+        self.file = KeptFile(place, path, gone=gone, off=tuple(sorted(self.off & on_record)))
+        self.file.in_effect.update({named(key): True for key in held if named(key) not in self.off})
+        self.moves = {mover.key for each in self.facts.places.values() for mover in each.moved_by if mover.file == place}
+        self.before: dict[tuple[str, ...], str | None] = {}
+
+    @staticmethod
+    def _gone(reads: Reads, path: str, doc: Document | None, record: OptionsRecord) -> bool:
+        """Whether the file on record is gone, or is another than the app's now: the app has made one elsewhere, and the old one is still
+        there. One that moved is the same file."""
+        return doc is None or (alike(record.path) != alike(path) and reads.exists(record.path))
+
+    @staticmethod
+    def _away(reads: Reads, path: str, doc: Document | None, record: OptionsRecord) -> bool:
+        """Whether the file on record is on a card that is out. One reap finds elsewhere meanwhile isn't the app's while the app still holds the
+        card's folder by a pick."""
+        if volume_of(record.path) == "primary" or reads.exists("/".join(record.path.split("/")[:3])):
+            return False
+        held = any(f"{alike(record.path)}/".startswith(f"{alike(grant)}/") for grant in reads.ctx.grants)
+        return doc is None or (alike(record.path) != alike(path) and held)
+
+    def covers(self, stored: Key | None) -> bool:
+        """Whether a key goes by the rule: no secret, none that moves a folder, and none the app never saves."""
+        return stored is not None and not stored.secret and stored.saved and stored.key not in self.moves
+
+    def to_write(self, change: KeyChange, stored: Key, held: str | None) -> bool:
+        """Whether reap is to write a key, of which the file has the value `held`. One that is right and not on record so, or left, is noted
+        for what comes of the file."""
+        name, same = named(change.key), partial(same_value, stored)
+        default = reads_as(None, stored, self.work.mapping.unbound)
+        now = held if held is not None else default
+        self.file.in_effect[name] = change.yours
+        if self.there:
+            record = self.record if name not in self.off else OptionsRecord()
+            on_record = record.known(lambda each: now if each == name else None, change.yours, same).get(name)
+            verdict = decide(held, default, change.value, change.yours, on_record, same)
+            if verdict == "right" and self._unrecorded(name, change, default, record, same):
+                self.file.right[name] = change.value
+            if verdict == "leave":
+                self.file.left.add(name)
+                has = f"is {now!r} on the device and" if now is not None else "has no line on the device and is"
+                self.work.notes.append(f"{self.work.key}: {self.file.place} {name} {has} {change.value!r} {_by(change)}; left as set on the device")
+            if verdict != "write":
+                return False
+        self.before[change.key] = now
+        return True
+
+    @staticmethod
+    def _unrecorded(name: str, change: KeyChange, default: str | None, record: OptionsRecord, same: Callable[[str, str], bool]) -> bool:
+        """Whether a key that is as wanted is still to go on record. A default nobody typed decides nothing, so it needs no record."""
+        if name in record.begun:
+            return True
+        on_record = record.values.get(name) if change.yours else {**record.untyped, **record.values}.get(name, default)
+        return on_record is None or not same(on_record, change.value)
+
+    def add_to(self, work: AppWork, file: FileWork | None) -> None:
+        """What came of the file, put with the app's work, and with the `file` to write where there is one. The record of a file on a card that is out is
+        left as it is."""
+        if self.away:
+            return
+        work.kept.append(self.file)
+        if file is not None:
+            file.kept = KeptKeys(self.before)
+
+
+def held_to_plan(files: list[FileWork], planned: list[FileWork], kept: list[KeptFile]) -> tuple[list[FileWork], list[str], list[str]]:
+    """`files`, each whose keys are left once you changed them without the keys `plan` didn't list, and without those under the rule that have another
+    value on the device than `plan` showed; then what each of the two are, those `plan` listed and reap now leaves among the second. A file `plan` didn't
+    list at all is the step's to refuse."""
+    listed = {(file.place, change.key): file for file in planned if file.kept is not None for change in file.changes}
+    places = {file.place for file in planned}
+    late, changed = [], [
+        f"{place} {named(key)}" for place, key in listed if any(each.place == place and named(key) in each.left for each in kept)
+    ]
+    got = []
+    for file in files:
+        if file.kept is None or file.place not in places:
+            got.append(file)
+            continue
+        going = []
+        for change in file.changes:
+            was = listed.get((file.place, change.key))
+            if was is None:
+                late.append(f"{file.place} {named(change.key)}")
+            elif was.kept.before.get(change.key) != file.kept.before.get(change.key):
+                changed.append(f"{file.place} {named(change.key)}")
+            else:
+                going.append(change)
+        if going:
+            got.append(replace(file, changes=going))
+    return got, late, changed
diff --git a/src/reap/settings/options.py b/src/reap/settings/options.py
index fcb176f..3a0065e 100644
--- a/src/reap/settings/options.py
+++ b/src/reap/settings/options.py
@@ -15,6 +15,7 @@ from reap.run import DeviceRun
 from reap.settings.files import AppWork, FileWork, OptionsFile, Reads, Recorded, shown_name
 from reap.settings.formats import Document, parse
 from reap.settings.mapped import Wanted, mapped_scales, wanted_options
+from reap.settings.on_record import decide
 from reap.settings.places import conditions, join_and, switched_off
 from reap.settings.rules import scaled
 from reap.settings.scoped import LATER, _cores, _listed, _runs, _shares_core_file
@@ -65,20 +66,6 @@ class _Settled:
     notes: list[str] = field(default_factory=list)
 
 
-def _decide(held: str | None, default: str | None, wanted: str, typed: bool, record: str | None) -> str:
-    """Whether an option is `right`, or reap is to `write` it or `leave` it: the two tables of
-    docs/topics/writing.md#retroarchs-core-options-files. `held` is the file's value, None where it has no line for the option;
-    `typed` whether you typed the wanted value for that file; `record` the value reap last wrote or found right there."""
-    now = held if held is not None else default
-    if now == wanted:
-        return "right"
-    if typed:
-        return "leave" if record == wanted else "write"
-    if record is None:
-        return "write" if now == default else "leave"
-    return "write" if now == record else "leave"
-
-
 def _left(what: str, now: str | None, option: CoreOption, wanted: Wanted, typed: bool, record: str | None) -> str:
     """The note on an option reap leaves: `what` is the app, the file and the option, `typed` whether the value is yours for that very
     file; another names where it's from."""
@@ -179,7 +166,7 @@ class CoreOptions:
         got = _Settled()
         for name, wanted in effects.items():
             option, now, on_record = options[name], held(name), record(name, typed(wanted))
-            verdict = _decide(now, option.default, wanted.value, typed(wanted), on_record)
+            verdict = decide(now, option.default, wanted.value, typed(wanted), on_record)
             if verdict == "leave":
                 now = now if now is not None else option.default
                 what = f"{self.work.key}: {shown} {name}"
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index e1b8c4b..f5b00fd 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -8,7 +8,7 @@ from __future__ import annotations
 import posixpath
 import shlex
 import time
-from collections.abc import Callable
+from collections.abc import Callable, Collection
 from contextlib import suppress
 from dataclasses import dataclass, replace
 
@@ -33,11 +33,12 @@ from reap.settings.arriving import Arriving
 from reap.settings.artwork import plan_artwork
 from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
-from reap.settings.files import AppWork, FileWork, Reads, _lost, held_secret, rewrite, same, shown_name
-from reap.settings.formats import FormatError, parse
+from reap.settings.files import AppWork, FileWork, KeptFile, Reads, _lost, held_secret, rewrite, same, shown_name
+from reap.settings.formats import Document, FormatError, parse
 from reap.settings.kept import Leftovers, clear, left_on_computer, left_on_device, to_empty, without_secrets
 from reap.settings.mapped import reached
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
+from reap.settings.on_record import FileKeys, held_to_plan, named
 from reap.settings.options import core_options
 from reap.settings.places import (
     DATA_FOLDER, AppContext, FolderMove, _plain, data_place, join_and, named_after_pad, preference_labels, within,
@@ -50,7 +51,7 @@ from reap.settings.scoped import (
 )
 from reap.settings.shaders import begin
 from reap.settings.system_files import _count_files, _loose_notes, _system_files, system_files_to_come
-from reap.settings.theme import only_planned, theme_wanted, without_theme
+from reap.settings.theme import ThemeWanted, named_keys, only_planned, theme_wanted, without_theme
 from reap.settings.theme_copy import copy_theme, left_themes
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for, your_folder
 
@@ -261,6 +262,26 @@ def _options(values: dict[str, str]) -> str:
     return f"{len(values)} option{'' if len(values) == 1 else 's'}"
 
 
+def _keys(count: int) -> str:
+    return f"{count} key{'' if count == 1 else 's'}"
+
+
+def _without(kept: list[KeptFile], keys: Collection[tuple[str, ...]]) -> list[KeptFile]:
+    """`kept` with none of `keys` to go on record."""
+    names = {named(key) for key in keys}
+    return [replace(file, right={name: value for name, value in file.right.items() if name not in names}) for file in kept]
+
+
+def _theme_waits(work: AppWork) -> bool:
+    """Whether the theme your config names won't be on the device by the end of an apply, as far as reap can see: one it copies has its keys listed."""
+    return work.theme is None or work.theme.waits is not None
+
+
+def _records(work: AppWork) -> bool:
+    """Whether apply changes the record of a file whose keys are left once you changed them on the device, for a key `plan` names."""
+    return any(file.right or file.off for file in work.kept)
+
+
 def _lines(work: AppWork, moving: bool) -> list[str]:
     lines = [work.theme.line(work.key)] if work.theme is not None else []
     for file in work.files:
@@ -284,6 +305,12 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
         are, them = ("is", "it") if len(each.values) == 1 else ("are", "them")
         shown, so = (each.shown, "already") if each.there else (f"{each.shown} isn't needed", "without it")
         lines.append(f"  {'record':<16} {work.key:<14} {shown}: {_options(each.values)} {are} as wanted {so}; reap records {them}")
+    for file in work.kept:  # keys that are as wanted already and not yet on record, and those of a theme that is gone
+        if file.right:
+            tail = f"(as wanted already; reap records {'it' if len(file.right) == 1 else 'them'})"
+            lines.append(f"  {'record':<16} {work.key:<14} {file.place:<24} {', '.join(file.right)}   {tail}")
+        if file.off and _theme_waits(work):
+            lines.append(f"  {'record':<16} {work.key:<14} {file.place:<24} {', '.join(file.off)}   (off the record until the theme is back)")
     for copies in work.copies:
         what = f"{_count_files(len(copies.files))} {copies.source} -> {copies.target}"
         if copies.arriving:
@@ -437,7 +464,7 @@ class SettingsStep:
                 closing = f"  {'warning':<16} {work.key:<14} is closed for this change"
                 work.artwork = replace(work.artwork, lines=(*work.artwork.lines, closing))
         own = mode_plan.changes or bool(left) or any(
-            work.files or work.copies or work.adopt or work.recorded or _to_move(work, moving) for work in works
+            work.files or work.copies or work.adopt or work.recorded or _records(work) or _to_move(work, moving) for work in works
         )
         own = own or any(not run.device.exists(folder) for work in works for folder in work.folders)  # apply makes them
         own = own or any(work.theme is not None and work.theme.waits is None for work in works)
@@ -517,7 +544,7 @@ class SettingsStep:
             wanted = [
                 replace(item, label=labels.get(item.ref, item.label)) if isinstance(item, Instruction) else item for item in wanted
             ]
-            given = (run.values["apps"].get(key) or {}).get("theme")
+            given, theme = (run.values["apps"].get(key) or {}).get("theme"), None
             if mapping.theme is not None and given and not any(within(stored.facts, mapping.theme.file, place) for place in pending):
                 # in a pending place its file waits for a pick, which a note says, and so does a theme in there
                 picking = work.moving.get(data_place(stored.facts))
@@ -539,7 +566,7 @@ class SettingsStep:
             )
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
-            self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending)
+            self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending, theme=theme)
             options.add_to(work)
             work.later = f"{key}: {LATER}" in work.notes
             wanted = _read_back(reads, stored.facts, wanted)
@@ -604,13 +631,14 @@ class SettingsStep:
 
     def _files(
         self, run: DeviceRun, reads: Reads, work: AppWork, wanted: list[KeyChange | Instruction | Note], fresh: bool,
-        pending: dict[str, str],
+        pending: dict[str, str], theme: ThemeWanted | None,
     ) -> None:
         """The changes, by file, a scoped place's by each of its files: each key the file doesn't hold yet (every key,
         in an own-keys file that isn't there, which the app's first run makes; each key that differs from the file
         below or the default, in one that isn't there and that apply creates). `fresh`: the app is installed
         this run, so a first run that needs you is still to come and makes its data folder. A file inside a `pending`
-        place is neither read nor written until you pick it."""
+        place is neither read nor written until you pick it. In a file the mapping lists in `kept_on_device`, a key you changed on the device since reap
+        wrote it is left (reap.settings.on_record), and `theme`, a frontend's, is what says whether its keys count as on record."""
         key, facts, mapping = work.key, reads.facts, work.mapping
         data = data_place(facts)
         unknown = data is not None and reads.located(data).how == "unknown"
@@ -661,10 +689,14 @@ class SettingsStep:
             keys_in = file if place.keys_from == "own" else place.keys_from  # a place that takes another file's keys
             made_in = posixpath.dirname(located.path) if place.made is not None else None
             compared = doc is not None or scoped is not None or made_in is not None  # one the first run makes gets every key
+            ruled = self._file_keys(run, reads, work, file, located.path, doc, theme) if file in mapping.kept_on_device else None
             for change in group:
                 stored = find_key(facts, keys_in, change.key)
                 current = doc.get(change.key) if doc is not None else None
-                if compared and same(current, change.value, stored, mapping.unbound, below=change.below):
+                if ruled is not None and ruled.covers(stored):
+                    if not ruled.to_write(change, stored, current):
+                        continue
+                elif compared and same(current, change.value, stored, mapping.unbound, below=change.below):
                     continue
                 kept.append(change)
                 old[change.key] = current
@@ -674,14 +706,30 @@ class SettingsStep:
                 if stored is not None and not stored.saved and place.keeps_foreign is not True:
                     work.notes.append(f"{key}: {'/'.join(change.key)} in {shown} lasts only until {key} next saves its"
                                       " settings; a later plan may list it again")
-            if not kept:  # a file that isn't there and needs no key is never created
-                continue
             present = doc is not None
-            work.files.append(FileWork(file, located.path, place.format, kept, present, old, frozenset(secret), scoped, made_in=made_in))
+            work_on = FileWork(file, located.path, place.format, kept, present, old, frozenset(secret), scoped, made_in=made_in) if kept else None
+            if ruled is not None:
+                ruled.add_to(work, work_on)
+            if work_on is None:  # a file that isn't there and needs no key is never created
+                continue
+            work.files.append(work_on)
             needs_run = not present and scoped is None and not (made_in is not None and reads.exists(made_in))
             if needs_run and work.first_run is None:
                 work.first_run = "launch" if asks == "nothing" else "pending"
 
+    @staticmethod
+    def _file_keys(
+        run: DeviceRun, reads: Reads, work: AppWork, file: str, path: str, doc: Document | None, theme: ThemeWanted | None,
+    ) -> FileKeys:
+        """One file's keys by the rule for what you changed on the device, with what is on record of it."""
+        keys = work.mapping.theme if work.mapping.theme is not None and work.mapping.theme.file == file else None
+        given = (run.values["apps"].get(work.key) or {}).get("theme") or {}
+        return FileKeys(
+            reads, work, file, path, doc, run.state.kept_recorded(work.key, work.first_install_time).get(file),
+            held=named_keys(keys, given) if keys is not None else (),
+            missing=keys.keys() if keys is not None and theme is not None and theme.missing else (),
+        )
+
     def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
         work: SettingsWork = plan.data
         moving = self._move_files
@@ -689,7 +737,7 @@ class SettingsStep:
         todo = [
             app for app in work.apps
             if app.files or app.instructions or app.found or app.waits or app.copies or app.adopt or app.recorded
-            or _to_move(app, moving) or app.theme is not None
+            or _to_move(app, moving) or app.theme is not None or _records(app)
         ]
         cleared = clear(run.device, work.left)
         if not all(outcome.ok for outcome in cleared) and _lost(run.device):
@@ -729,10 +777,23 @@ class SettingsStep:
         if now.first_install_time != run.state.settings_first_install(key):
             run.state.forget_settings(key)  # reinstalled: what was listed for it is listed again
         run.state.keep_options(key, now.in_effect, now.first_install_time)  # one you took out of the config is new when it's put back
+        for file in now.kept:
+            if file.gone:
+                run.state.forget_kept(key, file.place)
+            else:
+                run.state.keep_kept(key, file.place, file.path, file.in_effect, now.first_install_time, drop=file.off)
         outcomes = [Outcome(False, problem) for problem in now.problems]
+        outcomes += [
+            Outcome(True, f"{key}: {join_and(list(file.off))} of {file.place} off the record until the theme is back")
+            for file in now.kept if file.off and _theme_waits(now)
+        ]
         if now.waits:
             outcomes.append(Outcome(True, now.waits, pending=True))
         now.files, late = only_planned(now.files, planned.files)
+        now.files, unlisted, changed = held_to_plan(now.files, planned.files, now.kept)
+        outcomes += [
+            Outcome(False, f"{key}: {what} wasn't written: changed on the device since the plan; run plan again") for what in changed
+        ]
         files = {(file.place, file.scoped) for file in planned.files}  # a scoped place's by each of its files
         labels = {instruction.label for instruction in planned.instructions}
         extra = [file for file in now.files if (file.place, file.scoped) not in files]
@@ -741,7 +802,7 @@ class SettingsStep:
             extra = [file for file in extra if not (file.created or file.scoped is not None)]
             outcomes.append(Outcome(True, f"{key}: its per-core and per-system files follow on the next run; run reap again",
                                     pending=True))
-        unplanned = [file.shown for file in extra] + late
+        unplanned = [file.shown for file in extra] + late + unlisted
         theme = now.theme
         if theme is not None and (planned.theme is None or planned.theme.target != theme.target):
             unplanned.append(f"copying the theme {theme.name} to {theme.folder}")
@@ -819,7 +880,7 @@ class SettingsStep:
                 outcome, copied, lost = copy_theme(run, key, theme)
                 outcomes.append(outcome)
             if not copied:  # a frontend replaces the name of a theme it can't find
-                work = replace(work, files=without_theme(work.files))
+                work = replace(work, files=without_theme(work.files), kept=_without(work.kept, work.mapping.theme.keys()))
         if lost:
             outcomes += [Outcome(False, f"{key}: moving {f.old} to {f.new}: {NOT_ATTEMPTED}") for f in first]
         else:
@@ -860,6 +921,10 @@ class SettingsStep:
                 if path in planned.recorded or any(file.path == path for file in planned.files):
                     run.state.record_options(key, path, each.values, each.typed, work.first_install_time, there=each.there)
                     outcomes.append(Outcome(True, f"{key}: {_options(each.values)} of {each.shown} on record"))
+            for file in [file for file in work.kept if file.right]:
+                typed = [name for name in file.right if file.in_effect[name]]
+                run.state.record_kept(key, file.place, file.path, file.right, typed, work.first_install_time)
+                outcomes.append(Outcome(True, f"{key}: {_keys(len(file.right))} of {file.place} on record"))
         return outcomes, lost
 
     def point_artwork(self, run: DeviceRun, plan: StepPlan) -> Outcome:
@@ -938,6 +1003,7 @@ class SettingsStep:
         original = workspace.device_dir(run.facts.serial) / "originals" / work.package / file.path.lstrip("/")
         record = (work.key, file.path, file.whole.decode("utf-8"), work.first_install_time) if file.whole is not None else None
 
+        ruled = [change for change in file.changes if file.kept is not None and change.key in file.kept.before]
         made = False  # whether reap makes the options file: one the app saved as it closed is the app's
 
         def writing() -> None:  # a write that stops part way leaves a preset that is still reap's, or options that may be
@@ -950,6 +1016,10 @@ class SettingsStep:
                     name: (file.options.before[name], change.value, name in file.options.typed) for change in file.changes for name in change.key
                 }
                 run.state.begin_options(work.key, file.path, changes, work.first_install_time, made=made)
+            if ruled:
+                before = file.kept.before
+                changes = {named(change.key): (before[change.key], change.value, change.yours) for change in ruled}
+                run.state.begin_kept(work.key, file.place, file.path, changes, work.first_install_time)
 
         try:
             facts = self.apps.stored(work.key).facts
@@ -965,5 +1035,8 @@ class SettingsStep:
             return Outcome(True, f"{work.key}: wrote {file.shown}")
         if file.options is not None:
             run.state.record_options(work.key, file.path, file.options.records, file.options.typed, work.first_install_time, made=made)
-        count = len(file.changes)
-        return Outcome(True, f"{work.key}: wrote {count} key{'' if count == 1 else 's'} in {file.shown}")
+        if ruled:
+            typed = [named(change.key) for change in ruled if change.yours]
+            values = {named(change.key): change.value for change in ruled}
+            run.state.record_kept(work.key, file.place, file.path, values, typed, work.first_install_time)
+        return Outcome(True, f"{work.key}: wrote {_keys(len(file.changes))} in {file.shown}")
diff --git a/src/reap/settings/theme.py b/src/reap/settings/theme.py
index c7e5319..3ad8734 100644
--- a/src/reap/settings/theme.py
+++ b/src/reap/settings/theme.py
@@ -29,13 +29,19 @@ class _Found:
 @dataclass
 class ThemeWanted:
     """What comes of `apps.<app>.theme` on this device: the keys to write, or what is yours to do and a note; what is wrong; and the theme to
-    copy first, when it is on your computer and not on the device."""
+    copy first, when it is on your computer and not on the device. `missing` is whether the device hasn't got it, whatever comes of that."""
 
     items: list[KeyChange | Instruction | Note]
     problems: list[str]
+    missing: bool
     copy: ThemeCopy | None = None
 
 
+def named_keys(keys: ThemeKeys, given: dict[str, str]) -> list[tuple[str, ...]]:
+    """The keys that the config's `apps.<app>.theme` has a line for."""
+    return [key for line, key in (("name", keys.name), *keys.choices.items()) if line in given]
+
+
 def _in_folders(reads: Reads, keys: ThemeKeys, name: str) -> str | None:
     """The folder of the theme called `name`, in any case, in the first of the app's places that has one. A folder that lacks the file
     that describes a theme isn't one: a download that was cut short, say."""
@@ -83,24 +89,25 @@ def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str], themes: P
     folder that is still to be picked as the app's data folder, if any."""
     app, line = reads.app, f"apps.{reads.app}.theme"
     if "name" not in given:
-        return ThemeWanted([], [])
-    name, yours, source = given["name"], [], None
+        return ThemeWanted([], [], missing=False)
+    name, yours, source, missing = given["name"], [], None, False
     try:
         found = _find(reads, keys, name)
-        if found is None:
+        missing = found is None
+        if missing:
             yours = on_computer(themes, name)
             source = next((folder for folder in yours if holds(folder, keys.describes)), None)
             if source is not None:
                 path = source / keys.describes
                 found = _Found(source.name, _declared(reads, str(path), path.read_bytes()))
     except (DeviceError, UnreadableTheme, OSError) as exc:
-        return ThemeWanted([], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"])
+        return ThemeWanted([], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"], missing=missing)
     waiting = Note(f"{app}: its theme's settings wait for {name} to be on the device")
     if found is None:
         get = Instruction("theme", f"theme: {keys.by_hand}: download {name}", repeats=True)
         no_theme = [Note(f"{app}: {folder} has no {keys.describes} at its top, so it isn't copied: it is no theme to {app}") for folder in yours]
-        return ThemeWanted([get, waiting, *no_theme], [])
-    wanted = ThemeWanted([KeyChange(keys.file, keys.name, found.name, f"{_LABEL}name", why=line)], [])
+        return ThemeWanted([get, waiting, *no_theme], [], missing=missing)
+    wanted = ThemeWanted([KeyChange(keys.file, keys.name, found.name, f"{_LABEL}name", why=line)], [], missing=missing)
     for choice in [choice for choice in THEME_CHOICES if choice in given]:
         takes = found.theme.takes(choice, reads.facts.themes.words)
         if given[choice] in takes:
@@ -112,7 +119,7 @@ def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str], themes: P
     try:
         wanted.copy = theme_copy(reads, keys, source, picking)
     except (CantCopy, DeviceError, OSError) as exc:
-        return ThemeWanted([], [f"{app}: {source.name} {exc}" if isinstance(exc, CantCopy) else f"{app}: {source.name} can't be copied: {exc}"])
+        return ThemeWanted([], [f"{app}: {source.name} {exc}" if isinstance(exc, CantCopy) else f"{app}: {source.name} can't be copied: {exc}"], missing=missing)
     if picking is not None and reads.document(keys.file) is not None:
         wanted.items = [waiting]  # the file there is the one in the folder the app is to leave
     return wanted
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index 1fc9ae4..1b3f250 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -60,7 +60,8 @@ class KeyChange:
     key (a key move: the app may ignore a folder that isn't there). `scoped` names which of a scoped place's files
     it's in; `below` is what the key compares as where that file doesn't hold it: the wanted value of the file below
     in a layered stack, or the instance's default. `why` is a rule's sentence for a value it worked out, which `plan`
-    prints beside the change."""
+    prints beside the change. `yours` is whether you typed the value, for a setting's or the config's own: what a rule works
+    out nobody did, and no built-in one."""
 
     file: str
     key: tuple[str, ...]
@@ -70,6 +71,7 @@ class KeyChange:
     scoped: Scoped | None = None
     below: str | None = None
     why: str | None = None
+    yours: bool = True
 
 
 @dataclass(frozen=True)
@@ -505,7 +507,7 @@ def app_wanted(
             value, why = derived.value, derived.why
         change = _route(app, settings[name], route, value, mapping, stored, arrangement, chord)
         if isinstance(change, KeyChange):
-            change = replace(change, why=why)
+            change = replace(change, why=why, yours=effective[name].yours and why is None)
         elif isinstance(change, Instruction):
             change = replace(change, yours=effective[name].yours)
         got.append(change)
diff --git a/tests/test_appdata_kept_block.py b/tests/test_appdata_kept_block.py
index 43e6a27..d896650 100644
--- a/tests/test_appdata_kept_block.py
+++ b/tests/test_appdata_kept_block.py
@@ -2,7 +2,7 @@
 
 import pytest
 
-from reap.appdata import check_mapping, data_dir, load_mapping, load_settings, load_stored
+from reap.appdata import Apps, check_mapping, data_dir, load_mapping, load_settings, load_stored
 from reap.errors import ConfigError
 
 SETTINGS = load_settings()
@@ -15,6 +15,11 @@ def checked(tmp_path, files, app="esde", extra=""):
     return got
 
 
+def test_it_is_on_for_es_des_settings_file_alone():
+    apps = {path.stem for path in (data_dir() / "apps").glob("*.yaml")}
+    assert {app: files for app in apps if (files := Apps().mapping(app).kept_on_device)} == {"esde": ("es_settings.xml",)}
+
+
 def test_a_mapping_that_lists_a_file_sets_something(tmp_path):
     got = checked(tmp_path, "[es_settings.xml]")
     assert got.kept_on_device == ("es_settings.xml",) and not got.sets_nothing and got.uses() == set()
diff --git a/tests/test_settings_on_record.py b/tests/test_settings_on_record.py
new file mode 100644
index 0000000..872b04a
--- /dev/null
+++ b/tests/test_settings_on_record.py
@@ -0,0 +1,638 @@
+"""A key of ES-DE's settings file you changed on the device (docs/topics/writing.md#a-key-you-changed-on-the-device), through the settings step, on a
+simulated handheld with the shipped scan and mapping."""
+
+import dataclasses
+import json
+import re
+
+import pytest
+
+from reap.appdata import Apps, find_key
+from reap.errors import DeviceError
+from reap.run import Outcome
+from reap.settings.files import FileWork, KeptFile, KeptKeys
+from reap.settings.on_record import decide, held_to_plan
+from reap.settings.step import SettingsStep
+from reap.settings.wanted import KeyChange
+from tests.test_settings_step import (
+    CFG, CFG_PATH, ES_SETTINGS, ESDE, MANAGE, READ, RETROARCH, STORAGE, TREE, WRITE, bench, install, nova_device, planned,
+)
+from tests.test_settings_theme import BY_HAND, DOWNLOADED, GET, MADE_UP, opened  # noqa: F401 (a fixture)
+
+APPS = Apps()  # one load of the shipped facts for the file
+CFG_NAME = "es_settings.xml"
+THEME = "made-up-es-de"
+LEFT = "; left as set on the device"
+PLAN_AGAIN = "changed on the device since the plan; run plan again"
+
+
+def es(**values):
+    """ES-DE's settings file with these keys, as ES-DE writes it."""
+    kinds = {"bool": "bool", "int": "int"}
+    stored = {name: find_key(APPS.stored("esde").facts, CFG_NAME, (name,)) for name in values}
+    lines = [f'<{kinds.get(stored[name].type, "string")} name="{name}" value="{value}" />\n' for name, value in sorted(values.items())]
+    return ('<?xml version="1.0"?>\n' + "".join(lines)).encode()
+
+
+def has(dev, name, path=ES_SETTINGS):
+    found = re.search(rf'name="{name}" value="([^"]*)"', dev.remote_files[path].decode())
+    return found.group(1) if found else None
+
+
+def choose(dev, path=ES_SETTINGS, **values):
+    """Changed in ES-DE's menu: each key of its file with its new value."""
+    held = dict(re.findall(r'name="([^"]*)" value="([^"]*)"', dev.remote_files[path].decode()))
+    dev.remote_files[path] = es(**{**held, **values})
+
+
+def handheld(tmp_path, dev, esde="", more="", outcome="unchanged", step=None):
+    """ES-DE set up, `esde` under `apps.esde` of the config and `more` at its top."""
+    config = f"{more}apps: {{obtainium: {{install: false}}, esde: {{{esde}}}}}\n"
+    return bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))], config=config,
+                 step=step or SettingsStep(apps=APPS))
+
+
+def raw(**values):
+    return "raw: {es_settings.xml: {" + ", ".join(f"{name}: {value}" for name, value in values.items()) + "}}"
+
+
+def themed(more=""):
+    return f"theme: {{name: {THEME}, variant: list{more}}}"
+
+
+def plan_of(b):
+    return b.step.plan(b.run, b.earlier)
+
+
+def apply(b):
+    """A plan carried out, and the record saved as a run saves it."""
+    plan = plan_of(b)
+    return plan, carry_out(b, plan)
+
+
+def carry_out(b, plan):
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    b.run.state.save()
+    return outcomes
+
+
+def lines(plan):
+    return [" ".join(line.split()) for line in plan.lines if " esde " in line]
+
+
+def notes(plan):
+    return [note for note in plan.notes if CFG_NAME in note]
+
+
+def quiet(b):
+    plan = plan_of(b)
+    return plan.lines == [] and notes(plan) == [] and not plan.changes and not plan.failed
+
+
+def on_record(b, file=CFG_NAME):
+    return b.run.state.data["kept"].get("esde", {}).get("files", {}).get(file, {})
+
+
+@pytest.mark.parametrize("held, wanted, typed, record, verdict", [
+    ("0.750000", "0.75", True, None, "right"), ("0.5", "0.75", True, "0.750000", "leave"), ("0.5", "0.75", True, "0.6", "write"),
+    (None, "0.75", True, "0.75", "leave"), ("0.60", "0.75", False, "0.6", "write"), ("1.0", "0.75", False, None, "write"),
+    (None, "0.75", False, None, "write"), ("0.5", "0.75", False, None, "leave"),
+])
+def test_a_number_is_one_value_in_any_form(held, wanted, typed, record, verdict):
+    assert decide(held, "1", wanted, typed, record, lambda one, other: float(one) == float(other)) == verdict
+
+
+def test_the_four_rows_for_a_value_you_typed(tmp_path, opened):
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", StartupSystem="snes")
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes"))
+    plan, outcomes = apply(b)
+    assert lines(plan) == [  # another and nothing on record; and the config's value, which goes on record
+        "set esde es_settings.xml ScraperRegion 'eu' -> 'us' (apps.esde.raw)",
+        "record esde es_settings.xml StartupSystem (as wanted already; reap records it)",
+    ]
+    assert outcomes == [Outcome(True, "esde: wrote 1 key in es_settings.xml"), Outcome(True, "esde: 1 key of es_settings.xml on record")]
+    assert on_record(b)["values"] == {"ScraperRegion": "us", "StartupSystem": "snes"} and on_record(b)["path"] == ES_SETTINGS
+    assert quiet(handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes")))
+
+    choose(opened, ScraperRegion="jp")  # another, and the record holds the config's: yours
+    for _run in range(2):
+        b = handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes"))
+        plan, outcomes = apply(b)
+        assert plan.lines == [] and not plan.changes and outcomes == [] and has(opened, "ScraperRegion") == "jp"
+        assert notes(plan) == [f"esde: es_settings.xml ScraperRegion is 'jp' on the device and 'us' in your config{LEFT}"]
+
+    b = handheld(tmp_path, opened, raw(ScraperRegion="wor", StartupSystem="snes"))  # another than the config's: you changed the config
+    plan, _outcomes = apply(b)
+    assert lines(plan) == ["set esde es_settings.xml ScraperRegion 'jp' -> 'wor' (apps.esde.raw)"] and notes(plan) == []
+    assert has(opened, "ScraperRegion") == "wor" and quiet(handheld(tmp_path, opened, raw(ScraperRegion="wor", StartupSystem="snes")))
+
+
+def test_what_you_chose_on_the_device_written_in_the_config_ends_the_note(tmp_path, opened):
+    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+    choose(opened, ScraperRegion="jp")
+    b = handheld(tmp_path, opened, raw(ScraperRegion="jp"))
+    opened.commands.clear()
+    plan, outcomes = apply(b)
+    assert [line.split()[0] for line in plan.lines] == ["record"] and outcomes == [Outcome(True, "esde: 1 key of es_settings.xml on record")]
+    assert plan.changes and not plan.waiting  # or `reap apply` would pass the device over
+    assert not any(command.startswith("am force-stop") for command in opened.commands) and quiet(handheld(tmp_path, opened, raw(ScraperRegion="jp")))
+    choose(opened, ScraperRegion="eu")
+    assert len(notes(plan_of(handheld(tmp_path, opened, raw(ScraperRegion="jp"))))) == 1
+
+
+def test_a_value_back_at_es_des_default_is_left_too(tmp_path, opened):
+    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false")  # no line for it: its default
+    plan = plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+    assert plan.lines == [] and notes(plan) == [f"esde: es_settings.xml ScraperRegion is 'eu' on the device and 'us' in your config{LEFT}"]
+
+
+def test_a_built_in_value_goes_over_the_default_and_never_over_a_choice(tmp_path, opened):
+    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="true")
+    b = handheld(tmp_path, opened)
+    plan, outcomes = apply(b)
+    assert plan.lines == [] and outcomes == [] and b.run.state.data["kept"] == {}
+    assert notes(plan) == [f"esde: es_settings.xml InputSwapButtons is 'true' on the device and 'false' as reap's built-in value{LEFT}"]
+    b = handheld(tmp_path, opened, "settings: {controls: {layout: xbox}}")  # the same value, typed: the first time
+    assert lines(apply(b)[0]) == ["set esde es_settings.xml InputSwapButtons 'true' -> 'false'"]
+
+
+def test_a_value_you_no_longer_type_is_still_reaps_to_change(tmp_path, opened):
+    apply(handheld(tmp_path, opened, "settings: {controls: {layout: nintendo}}"))
+    assert has(opened, "InputSwapButtons") == "true"
+    plan, _outcomes = apply(handheld(tmp_path, opened))  # the built-in layout again, over reap's own last write
+    assert lines(plan) == ["set esde es_settings.xml InputSwapButtons 'true' -> 'false'"]
+    b = handheld(tmp_path, opened)
+    assert quiet(b) and on_record(b)["values"] == {} and on_record(b)["untyped"] == {"InputSwapButtons": "false"}
+    choose(opened, InputSwapButtons="true")
+    assert plan_of(b := handheld(tmp_path, opened)).lines == [] and len(notes(plan_of(b))) == 1
+
+
+def test_a_built_in_value_that_goes_on_record_isnt_taken_for_typed(tmp_path, opened, monkeypatch):
+    def nobody_typed(esde=""):
+        b = handheld(tmp_path, opened, "settings: {controls: {layout: nintendo}}" + esde)
+        b.run.resolved = dataclasses.replace(b.run.resolved, yours=frozenset())
+        return b
+
+    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="true")
+    b = nobody_typed()
+    apply(b)
+    assert on_record(b)["untyped"] == {"InputSwapButtons": "true"} and on_record(b)["values"] == {}
+    choose(opened, InputSwapButtons="false")  # yours, over a value of reap's
+    b = nobody_typed(", " + raw(ScraperRegion="us"))
+    plan, _outcomes = apply(b)
+    assert len(notes(plan)) == 1 and on_record(b)["untyped"] == {"InputSwapButtons": "true"}
+
+
+def test_a_number_es_de_writes_its_own_way_is_the_same_value(tmp_path, opened):
+    config = raw(ScreensaverTimer="60000")
+    apply(handheld(tmp_path, opened, config))
+    choose(opened, ScreensaverTimer="060000")
+    assert quiet(handheld(tmp_path, opened, config))
+    b = handheld(tmp_path, opened, config)
+    on_record(b)["values"]["ScreensaverTimer"] = "0060000"
+    assert plan_of(b).lines == []
+    choose(opened, ScreensaverTimer="120000")
+    plan = plan_of(b)
+    assert plan.lines == [] and len(notes(plan)) == 1
+
+
+def test_a_key_put_back_in_the_config_is_new(tmp_path, opened):
+    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+    apply(handheld(tmp_path, opened, raw(StartupSystem="snes")))
+    choose(opened, ScraperRegion="jp")
+    assert "ScraperRegion 'jp' -> 'us'" in lines(plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us"))))[0]
+
+
+def test_the_kinds_of_key_outside_the_rule_are_put_back_and_not_on_record(tmp_path, opened):
+    media, account = f"{STORAGE}/media", "accounts: {screenscraper: {username: 'env:REAP_TEST_NAME', password: 'env:REAP_TEST_NAME'}}\n"
+    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false")
+    wanted = raw(MediaDirectory=media, Debug="true", ScraperRegion="us")
+    with pytest.MonkeyPatch.context() as patch:
+        patch.setenv("REAP_TEST_NAME", "made-up")
+        b = handheld(tmp_path, opened, wanted, account)
+        apply(b)
+        assert on_record(b)["values"] == {"ScraperRegion": "us"} and "made-up" not in json.dumps(b.run.state.data)
+        choose(opened, MediaDirectory=f"{STORAGE}/other", Debug="false", ScraperUsernameScreenScraper="theirs", ScraperRegion="jp")
+        b = handheld(tmp_path, opened, wanted, account)
+        plan, _outcomes = apply(b)
+    assert {line.split()[3] for line in lines(plan)} == {"MediaDirectory", "Debug", "ScraperUsernameScreenScraper"}
+    assert has(opened, "MediaDirectory") == media and has(opened, "ScraperUsernameScreenScraper") == "made-up" and has(opened, "ScraperRegion") == "jp"
+    assert not any("MediaDirectory" in note or "Scraper" in note and "Region" not in note for note in notes(plan))
+
+
+def test_the_emulator_for_a_system_is_written_as_it_was(tmp_path, opened):
+    path = f"{STORAGE}/ES-DE/gamelists/psx/gamelist.xml"
+    more = "system_set: none\nsystems: {sony_playstation: {enabled: true}}\n"
+    b = handheld(tmp_path, opened, more=more)
+    apply(b)
+    written = opened.remote_files[path]
+    opened.remote_files[path] = re.sub(rb"<label>[^<]*<", b"<label>Another (Standalone)<", written)
+    b = handheld(tmp_path, opened, more=more)
+    plan, _outcomes = apply(b)
+    assert any("psx/gamelist.xml" in line for line in lines(plan)) and opened.remote_files[path] == written and on_record(b) == {}
+
+
+def test_another_apps_file_is_put_back_as_before(tmp_path):
+    dev = nova_device()
+    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
+    dev.remote_files[CFG_PATH] = CFG
+    for _run in range(2):
+        b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config="system_set: none\napps: {retroarch: {raw: {retroarch.cfg: {quit_press_twice: false}}}}\n",
+                  step=SettingsStep(apps=APPS))
+        plan, _outcomes = apply(b)
+        assert any("quit_press_twice" in line for line in plan.lines) and b.run.state.data["kept"] == {}
+        dev.remote_files[CFG_PATH] = dev.remote_files[CFG_PATH].replace(b'quit_press_twice = "false"', b'quit_press_twice = "true"')
+
+
+# The theme
+
+@pytest.fixture
+def with_theme(tmp_path, opened):
+    """The theme on the device, chosen by reap."""
+    opened.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"] = MADE_UP
+    apply(handheld(tmp_path, opened, themed()))
+    assert quiet(handheld(tmp_path, opened, themed()))
+    return opened
+
+
+def test_another_theme_or_choice_you_picked_in_es_de_is_left(tmp_path, with_theme):
+    choose(with_theme, Theme="linear-es-de", ThemeVariant="grid")
+    b = handheld(tmp_path, with_theme, themed())
+    plan, outcomes = apply(b)
+    assert plan.lines == [] and outcomes == [] and has(with_theme, "Theme") == "linear-es-de"
+    assert notes(plan) == [
+        f"esde: es_settings.xml Theme is 'linear-es-de' on the device and '{THEME}' in your config{LEFT}",
+        f"esde: es_settings.xml ThemeVariant is 'grid' on the device and 'list' in your config{LEFT}",
+    ]
+
+
+def test_a_theme_that_went_comes_off_the_record_once_and_is_chosen_again_when_it_is_back(tmp_path, with_theme):
+    path = f"{DOWNLOADED}/{THEME}/capabilities.xml"
+    del with_theme.remote_files[path]
+    choose(with_theme, Theme="linear-es-de")  # ES-DE didn't find it
+    b = handheld(tmp_path, with_theme, themed())
+    plan, outcomes = apply(b)
+    assert lines(plan) == ["record esde es_settings.xml Theme, ThemeVariant (off the record until the theme is back)", f"by hand esde {GET}"]
+    assert outcomes == [Outcome(True, "esde: Theme and ThemeVariant of es_settings.xml off the record until the theme is back"),
+                        Outcome(True, f"esde: {GET}", pending=True)]
+    assert notes(plan) == [] and on_record(b)["values"] == {} and has(with_theme, "Theme") == "linear-es-de"
+    assert lines(plan_of(handheld(tmp_path, with_theme, themed()))) == [f"by hand esde {GET}"]
+    with_theme.remote_files[path] = MADE_UP
+    b = handheld(tmp_path, with_theme, themed())
+    plan, _outcomes = apply(b)
+    assert lines(plan) == [f"set esde es_settings.xml Theme 'linear-es-de' -> '{THEME}' (apps.esde.theme)",
+                           "record esde es_settings.xml ThemeVariant (as wanted already; reap records it)"]
+    assert has(with_theme, "Theme") == THEME and quiet(handheld(tmp_path, with_theme, themed()))
+
+
+def in_workspace(tmp_path):
+    folder = tmp_path / "themes" / THEME
+    folder.mkdir(parents=True)
+    (folder / "capabilities.xml").write_bytes(MADE_UP)
+
+
+def test_a_theme_that_went_and_is_copied_is_chosen_in_the_same_run(tmp_path, with_theme):
+    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
+    choose(with_theme, Theme="linear-es-de")
+    in_workspace(tmp_path)
+    b = handheld(tmp_path, with_theme, themed())
+    plan, _outcomes = apply(b)
+    assert [line.split()[0] for line in lines(plan)] == ["copy", "set", "record"] and has(with_theme, "Theme") == THEME
+    assert f"{BY_HAND}/{THEME}/capabilities.xml" in with_theme.remote_files and quiet(handheld(tmp_path, with_theme, themed()))
+
+
+def test_a_theme_whose_copy_failed_stays_off_the_record(tmp_path, with_theme, monkeypatch):
+    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
+    choose(with_theme, Theme="linear-es-de")
+    in_workspace(tmp_path)
+
+    def refuse(local, remote):
+        raise DeviceError("push: denied")
+
+    monkeypatch.setattr(with_theme, "push", refuse)
+    b = handheld(tmp_path, with_theme, themed())
+    _plan, outcomes = apply(b)
+    assert [each.ok for each in outcomes] == [False] and on_record(b)["values"] == {} and has(with_theme, "Theme") == "linear-es-de"
+
+
+@pytest.mark.parametrize("described, why", [(b"<themeCapabilities>", "can't tell what the theme has"), (MADE_UP, "to be left free")])
+def test_a_theme_that_went_and_cannot_be_copied_comes_off_the_record(tmp_path, with_theme, described, why):
+    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
+    choose(with_theme, Theme="linear-es-de")
+    in_workspace(tmp_path)
+    (tmp_path / "themes" / THEME / "capabilities.xml").write_bytes(described)
+    with_theme.on("df -k ", lambda command: "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/fuse 100 90 10 90% /storage/emulated\n")
+    b = handheld(tmp_path, with_theme, themed())
+    plan, _outcomes = apply(b)
+    assert why in plan.problems[0] and "off the record" in lines(plan)[0] and plan.changes and on_record(b)["values"] == {}
+
+
+def test_a_theme_whose_copy_waits_comes_off_the_record_with_a_line(tmp_path, with_theme):
+    del with_theme.remote_files[f"{DOWNLOADED}/{THEME}/capabilities.xml"]
+    in_workspace(tmp_path)
+    b = handheld(tmp_path, with_theme, f"{themed()}, data_folder: Emulators/ES-DE")
+    plan, outcomes = apply(b)
+    assert any("off the record until the theme is back" in line for line in lines(plan)) and on_record(b)["values"] == {}
+    assert Outcome(True, "esde: Theme and ThemeVariant of es_settings.xml off the record until the theme is back") in outcomes
+
+
+def test_a_theme_that_went_takes_an_unfinished_write_of_its_keys_with_it(tmp_path, opened):
+    path = f"{DOWNLOADED}/{THEME}/capabilities.xml"
+    opened.remote_files[path] = MADE_UP
+
+    def refuse(command):
+        raise DeviceError("cp: denied")
+
+    opened.on(f"cp {ES_SETTINGS}", refuse)
+    b = handheld(tmp_path, opened, themed())
+    apply(b)
+    assert set(on_record(b)["begun"]) == {"Theme", "ThemeVariant"}
+    del opened.remote_files[path]
+    b = handheld(tmp_path, opened, themed())
+    assert "off the record" in lines(apply(b)[0])[0] and on_record(b)["begun"] == {}
+
+
+def test_a_theme_reap_cannot_read_for_now_keeps_its_record(tmp_path, with_theme):
+    path = f"{DOWNLOADED}/{THEME}/capabilities.xml"
+    choose(with_theme, ThemeVariant="grid")
+    with_theme.remote_files[path] = b"<themeCapabilities>"
+    b = handheld(tmp_path, with_theme, f"{themed()}, {raw(ScraperRegion='us')}")
+    plan, _outcomes = apply(b)
+    assert len(plan.problems) == 1 and [line.split()[3] for line in lines(plan)] == ["ScraperRegion"]
+    with_theme.remote_files[path] = MADE_UP
+    plan = plan_of(handheld(tmp_path, with_theme, themed()))
+    assert plan.lines == [] and len(notes(plan)) == 1 and "ThemeVariant is 'grid'" in notes(plan)[0]
+
+
+def test_a_choice_the_theme_hasnt_got_keeps_what_is_on_record(tmp_path, with_theme):
+    choose(with_theme, ThemeVariant="grid")
+    apply(handheld(tmp_path, with_theme, f"theme: {{name: {THEME}, variant: carousel}}, {raw(ScraperRegion='us')}"))
+    assert has(with_theme, "ScraperRegion") == "us" and "ThemeVariant is 'grid'" in notes(plan_of(handheld(tmp_path, with_theme, themed())))[0]
+
+
+# The file itself
+
+def test_a_file_that_is_gone_holds_nothing_of_yours(tmp_path, opened):
+    config = raw(ScraperRegion="us")
+    apply(handheld(tmp_path, opened, config))
+    del opened.remote_files[ES_SETTINGS]
+    b = handheld(tmp_path, opened, config)
+    plan, outcomes = apply(b)
+    assert "set esde es_settings.xml ScraperRegion (absent) -> 'us' (apps.esde.raw)" in lines(plan)
+    assert [each.pending for each in outcomes] == [True] and on_record(b) == {}
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", InputSwapButtons="false")  # ES-DE made it again
+    b = handheld(tmp_path, opened, config)
+    assert lines(apply(b)[0]) == ["set esde es_settings.xml ScraperRegion 'eu' -> 'us' (apps.esde.raw)"] and quiet(handheld(tmp_path, opened, config))
+
+
+@pytest.mark.parametrize("moved", [True, False])
+def test_a_file_that_moved_keeps_its_record_and_a_new_one_elsewhere_has_none(tmp_path, opened, moved):
+    config = raw(ScraperRegion="us")
+    apply(handheld(tmp_path, opened, config))
+    choose(opened, ScraperRegion="jp")
+    new = f"{STORAGE}/Emulators/ES-DE/settings/es_settings.xml"
+    opened.remote_files[new] = opened.remote_files.pop(ES_SETTINGS) if moved else es(ScraperRegion="jp", InputSwapButtons="false")
+    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "primary%3AEmulators%2FES-DE")
+    b = handheld(tmp_path, opened, f"{config}, data_folder: Emulators/ES-DE")
+    plan, _outcomes = apply(b)
+    assert ("ScraperRegion 'jp' -> 'us'" in " ".join(lines(plan))) is not moved and len(notes(plan)) == moved
+    assert has(opened, "ScraperRegion", new) == ("jp" if moved else "us")
+
+
+@pytest.mark.parametrize("out, granted", [(True, True), (True, False), (False, True)])
+def test_a_file_on_a_card_that_is_out_keeps_its_record(tmp_path, opened, out, granted):
+    config, card = raw(ScraperRegion="us"), "/storage/ABCD-1234"
+    path = f"{card}/ES-DE/settings/es_settings.xml"
+    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "ABCD-1234%3AES-DE")
+    opened.remote_files[path] = opened.remote_files.pop(ES_SETTINGS)
+    more = f"device: {{storage: {STORAGE}}}\n"
+    apply(handheld(tmp_path, opened, config, more))
+    assert on_record(handheld(tmp_path, opened, config, more))["path"] == path
+    del opened.remote_files[path]
+    opened.remote_dirs -= {each for each in opened.remote_dirs if each.startswith(card)}
+    if not out:
+        opened.remote_files[f"{card}/a.txt"] = b""
+    if not granted:
+        opened.grant_table = ""
+    for _run in range(2):
+        b = handheld(tmp_path, opened, config, more)
+        apply(b)
+    assert on_record(b).get("path") == (path if out else None)
+
+
+def test_a_card_that_was_out_takes_nothing_off_the_record(tmp_path, opened):
+    """ES-DE's data folder on a card, its theme there too, and an old copy of the folder on internal storage."""
+    card, config = "/storage/ABCD-1234", f"{themed()}, {raw(ScraperRegion='us')}"
+    path, theme = f"{card}/ES-DE/settings/es_settings.xml", f"{card}/ES-DE/themes/{THEME}/capabilities.xml"
+    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "ABCD-1234%3AES-DE")
+    opened.remote_files.update({path: opened.remote_files.pop(ES_SETTINGS), theme: MADE_UP})
+    apply(handheld(tmp_path, opened, config))
+    choose(opened, path, ScraperRegion="jp", ThemeVariant="grid")
+    for old_copy in (False, True):
+        out = {name: opened.remote_files.pop(name) for name in (path, theme)}
+        opened.remote_dirs -= {each for each in opened.remote_dirs if each.startswith(card)}
+        if old_copy:
+            opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", InputSwapButtons="false")
+        for _run in range(2):
+            b = handheld(tmp_path, opened, config)
+            plan, _outcomes = apply(b)
+            assert not any("left as set" in note for note in plan.notes) and on_record(b)["path"] == path
+            assert set(on_record(b)["values"]) == {"Theme", "ThemeVariant", "ScraperRegion"}
+        opened.remote_files.update(out)
+        opened.remote_files.pop(ES_SETTINGS, None)
+        plan, _outcomes = apply(handheld(tmp_path, opened, config))
+        assert plan.lines == [] and len(notes(plan)) == 2 and has(opened, "ScraperRegion", path) == "jp" and has(opened, "ThemeVariant", path) == "grid"
+
+
+def test_a_card_given_up_for_internal_storage_isnt_waited_for(tmp_path, opened):
+    card, config = "/storage/ABCD-1234", raw(ScraperRegion="us")
+    path, before = f"{card}/ES-DE/settings/es_settings.xml", opened.grant_table
+    opened.grant_table = before.replace("primary%3AES-DE", "ABCD-1234%3AES-DE")
+    opened.remote_files[path] = opened.remote_files.pop(ES_SETTINGS)
+    apply(handheld(tmp_path, opened, config))
+    opened.remote_files[ES_SETTINGS] = opened.remote_files.pop(path)  # the folder copied over, picked in ES-DE, and the card thrown away
+    opened.remote_dirs -= {each for each in opened.remote_dirs if each.startswith(card)}
+    opened.grant_table = before
+    choose(opened, ScraperRegion="jp")
+    assert len(notes(plan_of(handheld(tmp_path, opened, config)))) == 1
+
+
+def test_a_path_by_another_of_its_names_is_the_same_file(tmp_path, opened):
+    config = raw(ScraperRegion="us")
+    b = handheld(tmp_path, opened, config)
+    apply(b)
+    on_record(b)["path"] = "/sdcard/ES-DE/settings/es_settings.xml"
+    b.run.state.save()
+    opened.remote_files["/sdcard/ES-DE/settings/es_settings.xml"] = opened.remote_files[ES_SETTINGS]
+    choose(opened, ScraperRegion="jp")
+    assert len(notes(plan_of(handheld(tmp_path, opened, config)))) == 1
+
+
+def test_a_reinstalled_es_de_has_no_record(tmp_path, opened):
+    config = raw(ScraperRegion="us")
+    apply(handheld(tmp_path, opened, config))
+    choose(opened, ScraperRegion="jp")
+    install(opened, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,), first_install="2027-01-01 09:00:00")
+    assert "ScraperRegion 'jp' -> 'us'" in lines(plan_of(handheld(tmp_path, opened, config)))[0]
+
+
+# Between plan and apply
+
+def test_a_key_that_comes_up_after_the_plan_isnt_written(tmp_path, opened):
+    config = raw(ScraperRegion="us", StartupSystem="snes")
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="us", InputSwapButtons="false")
+    b = handheld(tmp_path, opened, config)
+    plan = plan_of(b)
+    choose(opened, ScraperRegion="jp")  # not on record yet
+    assert carry_out(b, plan) == [Outcome(False, "esde: es_settings.xml ScraperRegion: not in the plan; run plan again"),
+                                  Outcome(True, "esde: wrote 1 key in es_settings.xml")]
+    assert has(opened, "ScraperRegion") == "jp" and has(opened, "StartupSystem") == "snes"
+
+
+def test_no_kind_of_key_is_written_unlisted(tmp_path, opened):
+    config = raw(ScraperRegion="us", MediaDirectory=f"{STORAGE}/media", VSync="false")
+    opened.remote_files[ES_SETTINGS] = es(MediaDirectory=f"{STORAGE}/media", VSync="false")
+    b = handheld(tmp_path, opened, config)
+    plan = plan_of(b)
+    choose(opened, MediaDirectory=f"{STORAGE}/other", VSync="true")
+    assert [each.message for each in carry_out(b, plan) if not each.ok] == [
+        f"esde: es_settings.xml {key}: not in the plan; run plan again" for key in ("MediaDirectory", "VSync")]
+    assert has(opened, "VSync") == "true" and has(opened, "ScraperRegion") == "us"
+
+
+def test_a_file_plan_listed_nothing_for_is_refused_as_one(tmp_path, opened):
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="us", InputSwapButtons="false")
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
+    plan = plan_of(b)
+    choose(opened, ScraperRegion="jp")
+    assert carry_out(b, plan) == [Outcome(False, "esde: es_settings.xml: not in the plan; run plan again")] and has(opened, "ScraperRegion") == "jp"
+
+
+def test_es_de_opened_between_plan_and_apply_has_its_keys_written(tmp_path, opened):
+    del opened.remote_files[ES_SETTINGS]
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
+    plan = plan_of(b)
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="eu", InputSwapButtons="false")
+    assert all(each.ok for each in carry_out(b, plan)) and has(opened, "ScraperRegion") == "us"
+    del opened.remote_files[ES_SETTINGS]
+    plan = plan_of(b)
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="jp", InputSwapButtons="false")  # and a region chosen there
+    assert not all(each.ok for each in carry_out(b, plan)) and has(opened, "ScraperRegion") == "jp"
+
+
+@pytest.mark.parametrize("config, key, chosen", [
+    (raw(ScraperRegion="us"), "ScraperRegion", "jp"), ("settings: {controls: {layout: nintendo}}", "StartupSystem", "snes"),
+])
+def test_a_key_plan_showed_with_another_value_isnt_written(tmp_path, opened, config, key, chosen):
+    b = handheld(tmp_path, opened, config)
+    plan = plan_of(b)
+    choose(opened, **{key: chosen})
+    outcomes = carry_out(b, plan)
+    if key == "ScraperRegion":
+        assert outcomes == [Outcome(False, f"esde: es_settings.xml ScraperRegion wasn't written: {PLAN_AGAIN}")]
+    else:  # a key your config says nothing of stops nothing
+        assert outcomes == [Outcome(True, "esde: wrote 1 key in es_settings.xml")]
+    assert has(opened, key) == chosen
+
+
+def test_a_built_in_value_plan_listed_is_left_where_you_chose_another_since(tmp_path, opened):
+    apply(handheld(tmp_path, opened, "settings: {controls: {layout: nintendo}}, " + raw(StartupSystem="snes")))
+    b = handheld(tmp_path, opened)
+    plan = plan_of(b)
+    assert "InputSwapButtons 'true' -> 'false'" in lines(plan)[0]
+    opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false")  # the one you want: nothing wrong
+    assert all(each.ok for each in carry_out(b, plan))
+
+
+def test_a_key_plan_listed_that_reap_now_leaves_is_said_to_have_changed():
+    change = KeyChange(CFG_NAME, ("InputSwapButtons",), "true", "controls.layout", yours=False)
+    planned_ = FileWork(CFG_NAME, ES_SETTINGS, "es_settings_xml", [change], True, kept=KeptKeys({change.key: "false"}))
+    now = KeptFile(CFG_NAME, ES_SETTINGS, left={"InputSwapButtons"})
+    assert held_to_plan([], [planned_], [now]) == ([], [], ["es_settings.xml InputSwapButtons"])
+    assert held_to_plan([], [planned_], [KeptFile(CFG_NAME, ES_SETTINGS)]) == ([], [], [])  # as wanted by now
+
+
+def test_a_default_es_de_writes_out_as_it_closes_is_no_change(tmp_path, opened):
+    opened.on(f"am force-stop {ESDE}", lambda command: choose(opened, ScraperRegion="eu") or "")
+    assert all(each.ok for each in apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))[1]) and has(opened, "ScraperRegion") == "us"
+
+
+def test_a_key_held_back_stops_no_other_as_es_de_closes(tmp_path, opened):
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="us", InputSwapButtons="false")
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us", StartupSystem="snes"))
+    plan = plan_of(b)
+    choose(opened, ScraperRegion="jp")
+    opened.on(f"am force-stop {ESDE}", lambda command: choose(opened, ScraperRegion="wor") or "")
+    assert [each.ok for each in carry_out(b, plan)] == [False, True]
+    assert has(opened, "ScraperRegion") == "wor" and has(opened, "StartupSystem") == "snes"
+
+
+def test_a_key_es_de_saves_as_it_closes_isnt_written_over(tmp_path, opened):
+    def closing(command):
+        choose(opened, ScraperRegion="jp")
+        return ""
+
+    opened.on(f"am force-stop {ESDE}", closing)
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
+    _plan, outcomes = apply(b)
+    assert outcomes == [Outcome(False, "esde: es_settings.xml: ScraperRegion changed on the device since it was read; run plan again")]
+    assert has(opened, "ScraperRegion") == "jp" and on_record(b) == {}
+
+
+# A write that fails
+
+def test_a_write_the_device_refuses_is_listed_again(tmp_path, opened):
+    def refuse(command):
+        raise DeviceError("cp: denied")
+
+    opened.on(f"cp {ES_SETTINGS}", refuse)
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
+    assert [each.ok for each in apply(b)[1]] == [False] and on_record(b)["begun"] == {"ScraperRegion": ["eu", "us", True]}
+    opened._handlers = [each for each in opened._handlers if not each[0].startswith("cp ")]
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
+    assert len(lines(apply(b)[0])) == 1 and on_record(b)["begun"] == {} and quiet(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+
+
+def test_a_write_that_landed_unconfirmed_isnt_repeated_over_a_change(tmp_path, opened):
+    opened.remote_files[ES_SETTINGS] = es(ScraperRegion="wor", InputSwapButtons="false")
+    def lost(command):
+        raise DeviceError("no device")
+
+    opened.on(f"rm -f {ES_SETTINGS}", lost)
+    assert not apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))[1][0].ok and has(opened, "ScraperRegion") == "us"
+    opened._handlers = [each for each in opened._handlers if not each[0].startswith("rm -f ")]
+    assert [line.split()[0] for line in lines(plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us"))))] == ["remove", "record"]
+    for chosen in ({"ScraperRegion": "jp"}, {}):  # another, or its default, with no line for it
+        opened.remote_files[ES_SETTINGS] = es(InputSwapButtons="false", **chosen)
+        plan = plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+        assert [line.split()[0] for line in lines(plan)] == ["remove"] and len(notes(plan)) == 1
+
+
+def test_a_write_that_never_landed_is_forgotten_once_the_config_goes_back(tmp_path, opened):
+    apply(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+
+    def refuse(command):
+        raise DeviceError("cp: denied")
+
+    opened.on(f"cp {ES_SETTINGS}", refuse)
+    apply(handheld(tmp_path, opened, raw(ScraperRegion="jp")))
+    opened._handlers = [each for each in opened._handlers if not each[0].startswith("cp ")]
+    b = handheld(tmp_path, opened, raw(ScraperRegion="us"))
+    assert [line.split()[0] for line in lines(apply(b)[0])] == ["record"] and on_record(b)["begun"] == {}
+    choose(opened, ScraperRegion="jp")  # the very value of that write, chosen on the device
+    plan = plan_of(handheld(tmp_path, opened, raw(ScraperRegion="us")))
+    assert plan.lines == [] and len(notes(plan)) == 1
+
+
+def test_a_file_reap_cannot_read_keeps_its_record(tmp_path, opened):
+    config = raw(ScraperRegion="us")
+    apply(handheld(tmp_path, opened, config))
+    choose(opened, ScraperRegion="jp")
+    held = opened.remote_files[ES_SETTINGS]
+    opened.remote_files[ES_SETTINGS] = b"\xff\xfe broken"
+    b = handheld(tmp_path, opened, config)
+    plan, _outcomes = apply(b)
+    assert plan.failed and on_record(b)["values"] == {"ScraperRegion": "us"}
+    opened.remote_files[ES_SETTINGS] = held
+    assert len(notes(plan_of(handheld(tmp_path, opened, config)))) == 1
diff --git a/tests/test_settings_options.py b/tests/test_settings_options.py
index e82fc47..42de51b 100644
--- a/tests/test_settings_options.py
+++ b/tests/test_settings_options.py
@@ -8,7 +8,7 @@ import pytest
 
 from reap.appdata import Apps
 from reap.errors import DeviceError
-from reap.settings.options import _decide
+from reap.settings.on_record import decide
 from reap.settings.step import SettingsStep
 from tests.test_settings_step import (
     CFG, CFG_PATH, INSTALLED, READ, RETROARCH, STORAGE, WRITE, bench, install, nova_device, original_of, planned,
@@ -149,7 +149,7 @@ def test_with_no_options_in_the_config_no_file_is_read_for_a_core_whose_size_goe
     ("a", "b", False, None, "leave"), ("a", "b", False, "c", "leave"), ("a", "b", False, "b", "leave"), ("d", "b", False, "b", "leave"),
 ])
 def test_the_two_tables(held, wanted, typed, record, verdict):
-    assert _decide(held, "d", wanted, typed, record) == verdict
+    assert decide(held, "d", wanted, typed, record) == verdict
 
 
 def test_an_option_changed_on_the_device_is_left_until_the_config_changes(tmp_path):
diff --git a/tests/test_settings_secrets.py b/tests/test_settings_secrets.py
index a8bdb42..c5c105c 100644
--- a/tests/test_settings_secrets.py
+++ b/tests/test_settings_secrets.py
@@ -288,7 +288,7 @@ def test_a_secret_shows_nowhere_on_its_way_to_the_app(tmp_path, monkeypatch):
     assert "secret:name" in shown[1] and "env:REAP_TEST_PASSWORD" in shown[1]
     for name in ("Username", "Password"):
         assert f"Scraper{name}ScreenScraper   (another) -> (secret)   (apps.esde.raw)" in planned_[1]
-    assert applied[0] == 0 and "esde: wrote 3 keys in es_settings.xml" in applied[1] and again[0] == 0
+    assert applied[0] == 0 and "esde: wrote 2 keys in es_settings.xml" in applied[1] and again[0] == 0
     written = dev.remote_files[ES_SETTINGS].decode()
     assert f'ScreenScraper" value="{MARK}&lt;&amp;&gt;"' in written and THEIRS not in written
     assert "ok    secrets: 2 named in your config; 1 in" in doctor[1]
diff --git a/tests/test_settings_theme.py b/tests/test_settings_theme.py
index 0f7c352..0f8482a 100644
--- a/tests/test_settings_theme.py
+++ b/tests/test_settings_theme.py
@@ -66,6 +66,7 @@ def test_a_theme_that_is_there_is_chosen_with_its_choices_and_a_second_plan_is_q
     assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 6 keys in es_settings.xml")]
     written = opened.remote_files[ES_SETTINGS]
     assert b'<string name="Theme" value="made-up-es-de" />' in written and b'<string name="ThemeVariant" value="list" />' in written
+    b.run.state.save()
     again = themed(tmp_path, opened, theme).plan
     assert again.lines == [] and not again.changes
 
@@ -157,7 +158,7 @@ def test_the_name_is_written_as_the_folder_has_it(tmp_path, opened):
     b = themed(tmp_path / "a", opened, "{name: made-up-es-de}")
     assert changes(b.plan)["Theme"].startswith("(absent) -> 'Made-Up-es-de'") and b.plan.problems == []
     b = themed(tmp_path / "b", opened, "{name: Linear-ES-DE}")  # the one that ships, and ES-DE's already
-    assert b.plan.lines == [] and b.plan.problems == [] and b.plan.asked == []
+    assert set_lines(b.plan) == [] and b.plan.problems == [] and b.plan.asked == []
 
 
 @pytest.mark.parametrize("held, why", [(b"<themeCapabilities>", "not well-formed XML"), (b"<theme/>", "its root is theme, not themeCapabilities")])
diff --git a/tests/test_settings_theme_copy.py b/tests/test_settings_theme_copy.py
index a132184..b6c5d19 100644
--- a/tests/test_settings_theme_copy.py
+++ b/tests/test_settings_theme_copy.py
@@ -45,6 +45,7 @@ def test_a_theme_on_your_computer_is_copied_and_chosen_in_one_run_and_a_second_p
     assert list(opened.pushed)[:4][-1] == f"{STAGED}/capabilities.xml"  # until then it is no theme to ES-DE
     record = b.run.state.data["themes"]["esde"]["copied"][NAME]
     assert record["from"] == f"themes/{NAME}" and record["at"]
+    b.run.state.save()
     again = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}").plan
     assert again.lines == [] and not again.changes
 
@@ -57,8 +58,9 @@ def test_the_git_file_of_a_submodule_isnt_copied_either(tmp_path, opened):
 def test_a_theme_chosen_already_is_copied_all_the_same(tmp_path, opened, yours):
     opened.remote_files[ES_SETTINGS] = ES.replace(b"</", b"</", 1) + f'<string name="Theme" value="{NAME}" />\n'.encode()
     b = themed(tmp_path, opened, f"{{name: {NAME}}}")
-    assert b.plan.lines == [LINE] and b.plan.changes
-    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED]
+    records = f"  {'record':<16} {'esde':<14} {'es_settings.xml':<24} Theme   (as wanted already; reap records it)"
+    assert b.plan.lines == [LINE, records] and b.plan.changes
+    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, Outcome(True, "esde: 1 key of es_settings.xml on record")]
 
 
 def test_its_choices_are_checked_against_the_copy_on_your_computer_and_its_name_is_as_its_folder_has_it(tmp_path, opened):
@@ -196,7 +198,7 @@ def test_a_copy_stopped_since_the_plan_is_started_again_too(tmp_path, opened, yo
 def test_a_stopped_copy_goes_whatever_the_config_names_now(tmp_path, opened):
     opened.remote_files[f"{STAGED}/theme.xml"] = b"<theme/>"
     b = themed(tmp_path, opened, "{name: linear-es-de}")
-    assert [line.split()[:3] for line in b.plan.lines] == [["remove", "esde", f"{NAME}.reap-tmp,"]] and b.plan.changes
+    assert b.plan.lines[0].split()[:3] == ["remove", "esde", f"{NAME}.reap-tmp,"] and b.plan.changes
     b.step.apply(b.run, b.plan, b.earlier)
     assert under(opened, BY_HAND) == {}
 
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
index 86cd86e..49b316b 100644
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -499,3 +499,13 @@ def test_a_raw_key_over_a_built_in_setting_is_yours_with_its_own_value():
     values = {**eff(), "display.filter": InEffect("nearest", "settings", False)}
     (item,) = [item for item in wanted("armsx2", values, raw=raw) if isinstance(item, Instruction) and item.label == "display.filter"]
     assert (item.value, item.yours) == ("2", True)
+
+
+def test_a_change_says_whether_you_typed_its_value():
+    def typed(app, name, values, **kwargs):
+        return [change.yours for change in wanted(app, values, NOVA.arrangements["xbox"], **kwargs) if isinstance(change, KeyChange) and change.label == name]
+
+    assert typed("esde", "controls.layout", eff()) == [False] and typed("esde", "controls.layout", eff(**{"controls.layout": "xbox"})) == [True]
+    scale, fit = "display.resolution_scale", Fit(SCREEN, Native((480, 272), 16 / 9))
+    assert typed("ppsspp", scale, eff(**{scale: "auto"}), fit=fit) == [False]  # a rule worked it out
+    assert typed("ppsspp", scale, eff(**{scale: 3}), fit=fit) == [True]
````

- [ ] **Step 2: run its tests, and see them pass.** Run: `uv run --isolated --python 3.13 pytest -q tests/test_settings_on_record.py tests/test_settings_theme.py tests/test_settings_theme_copy.py tests/test_settings_secrets.py tests/test_settings_options.py tests/test_settings_wanted.py tests/test_appdata_kept_block.py`
- [ ] **Step 3: commit:** `a key of ES-DE's settings file you changed on the device is left`

## Task 4: both suites

- [ ] **Step 1:** both suites pass: 4285 passed, 1 skipped on each Python.

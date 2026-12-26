# Core Options, Piece 4, Writing Options to the Device: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. The implementer commits each task on this branch.

**Goal:** `reap apply` writes the options a config names into RetroArch's options files, for a core and for one system on it, and leaves an option
changed on the device since.

**Architecture:** `reap.config.settings.effective_options` says which value is in effect at a level. A new module of the settings step,
`reap.settings.options`, turns those into `FileWork`s, records and notes, beside `reap.settings.shaders`, whose shape it follows: `plan` works them out,
`apply` works them out again and keeps to the plan. `state.json` gains `options`, what reap last wrote or found right in each file.

**Tech Stack:** Python ≥ 3.11, pytest.

**Spec:** `plans/2026-12-25-core-options-design.md`, section 3 with decision 1 as answered, section 6, and piece 4 of the table. The docs are already
written on this branch: `docs/topics/writing.md`, "RetroArch's core options files", is what the code has to do.

**Status:** run 2026-12-26, all four tasks; the record is `tasks/2026-12-26-core-options-writing.md`. The blocks below are what Tasks 1 to 3 built (`22ad7ff`, `fe037ba`,
`91be384`). The fixes after them (`315d1b0`, `b2c0d9f`, `7a93f6b`) changed `options.py`, `state.py`, `files.py`, `step.py`, their tests and `writing.md`, so for the code read the
branch.

**Pre-flight, 2026-12-26,** by a fresh agent on a copy of its own: every diff applied and every count came as written. One Critical finding, four Important,
five Minor, all fixed in the blocks below:

- Critical: a system's option was lost when its core's option changed in the same run, since the new file was compared with the core's file as it was before.
- A system's value already on record was written over a change made in RetroArch's menu, where the system had no file of its own. The design's "created when"
  cell says to; the user's answer to decision 1 says not to, and that stands.
- A built-in value left in the core's file was written into a new system's file one run later.
- `global_core_options` and `game_specific_options` were judged by the file, not by what the same run writes there.
- adb lost between the copy and the read-back left no record: `begun` now holds the write, as for a shader preset.
- Minor: the third note said reap wrote a value it may only have found; the `record` line said a file that isn't there "has" options; two doc sentences;
  and no word of a file RetroArch can't save over, made in its own `Android/data` folder.

51 deliberate breakages, 19 caught by no test; those that matter to a user are now. Its random sequences of config changes, device changes and applies found the
Critical one by themselves, and ran again after each round of fixes: 658 in all, 89 of them on the blocks below. None wrote over a
change made on the device, or had a second `plan` list an option. They found two false notes more, from an option taken out of the config and put back, and from a built-in value that goes and comes back as
another: `dropped`, in the record, is for those. One is left, for a built-in value alone (the backlog).

**The backlog lines that touch these files** (`tasks/backlog.md` at `b41ce67`), from the pre-flight:

- Settled by this plan: 398, 1046 and 1049; 490's "writing"; 229's half for the options files; 147's half for them (`plan` notes it).
- Kept, about options: 189, 494, 497, 500, 505, 507, 1051, 1053.
- Considered, and left as they are: 49, 117, 557, 559 (`(new)` runs over the file's column), 567, 569, 574, 597, 892.
- Of the same files, on other matters: 119, 121, 123, 126, 128, 134, 138, 145, 366, 378, 482, 521, 540, 543, 552, 565, 579, 580, 585, 600, 603, 626, 750, 781, 795,
  988, 1013.

## Global constraints

- Docs hold current facts only. No stored-file `format` number changes. No golden or expected-output test files.
- Nothing in `reap.settings` names an app or a core; the places come from the stored scan.
- A commit message is a subject line only, with no trailers.
- Not in this plan: a frame size that depends on an option (piece 5), and a setting that reaches an option (piece 6).
- The suite on both Pythons before it is called done: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.

## The pieces, for a reader

| piece | what it does |
|---|---|
| `effective_options` | for a core, or a system on it: each option the config names, its value, which of the two maps gave it, and whether it's yours |
| `core_options` | the entry: which cores want options, the two switches of RetroArch's that turn the files off, then `_Options.core` for each core |
| `_Options.core` | the core's file, then each of its systems', then the notes on other files in the folder |
| `_decide` | the design's two tables: right, write or leave |
| `_Start`, `OptionsFile` | what a new file starts as: the core's file on the device, or the core's options from RetroArch's one file for every core |
| `OptionsRecord` | `state.json`'s `options`, by app and file: `values`; `made`, whether reap made the file; `begun`, a write not seen finished; and `dropped`, what the config has stopped naming |

What the code adds that the design leaves unsaid, each with its reason, is in `tasks/2026-12-26-core-options-writing.md`, "Decisions".

## How to apply a block

Each task's code is one diff against the commit before it, in the task's ` ````diff ` block. Save this as
`extract.py` outside the repo; run from the repo's root, it prints the n-th:

```python
import re, sys
text = open("plans/2026-12-26-core-options-4-writing.md", encoding="utf-8").read()
print(re.findall(r"^````diff\n(.*?)\n````$", text, re.S | re.M)[int(sys.argv[1]) - 1])
```

## Tasks

### Task 1: Which option is in effect, and the record

**Files:** modify `src/reap/state.py`, `src/reap/config/settings.py`, `src/reap/config/show.py`, `src/reap/settings/formats.py`; tests in
`tests/test_state.py`, `tests/test_core_options.py`, `tests/test_settings_formats.py`.

**Produces:**
- `effective_options(resolved, names, core, system=None) -> dict[str, InEffect]` in `reap.config.settings`;
- `OptionsRecord(values, made, begun, dropped)`, with `known(held, typed) -> dict[str, str]`; `DeviceState.options_recorded(app, first_install_time) -> dict[path, OptionsRecord]`,
  `begin_options(app, path, changes, first_install_time, made)`, `record_options(app, path, values, first_install_time, made=False)` and
  `keep_options(app, in_effect, first_install_time)`;
- `retroarch_cfg` reads and rewrites a key with a hyphen.

- [ ] **Step 1: Extract this task's diff.** `python3 extract.py 1 > task1.diff`, the script under "How to apply a block", both kept outside the repo.
- [ ] **Step 2: Apply the tests alone, and see them fail.** `git apply --include='tests/*' task1.diff`, then `uv run --isolated --python 3.13 pytest -q tests/test_state.py tests/test_core_options.py tests/test_settings_formats.py`. Expected: an ImportError for `effective_options` and one for `OptionsRecord`, which stop the run at collection; `tests/test_settings_formats.py` alone fails with `doc.keys() == []`.
- [ ] **Step 3: Apply the code.** `git apply --exclude='tests/*' task1.diff`, then the same command. Expected: all pass.
- [ ] **Step 4: The whole suite** on 3.13. Expected: 3208 passed, 1 skipped.
- [ ] **Step 5: Commit.** `git commit -m "The config says which core option is in effect, and a device's record can hold what reap wrote"`, a subject line only.

````diff
diff --git a/src/reap/config/settings.py b/src/reap/config/settings.py
index 379a403..a54632b 100644
--- a/src/reap/config/settings.py
+++ b/src/reap/config/settings.py
@@ -3,6 +3,7 @@ takes for one app, core or system, and which raw keys are secret."""
 
 from __future__ import annotations
 
+from collections.abc import Collection
 from typing import Any, Iterator, NamedTuple
 
 from reap.appdata import Apps, Setting, find_key
@@ -48,6 +49,24 @@ def effective(
     return got
 
 
+def effective_options(
+    resolved: Resolved, names: Collection[str], core: str, system: str | None = None
+) -> dict[str, InEffect]:
+    """Each option of a core that the config names, for the core or for one `system` on it, with the value it takes: the system's own
+    over the core's, and any of yours over a built-in one, as for a setting (docs/topics/settings.md#a-cores-options). `names` are the
+    options the core has, so one of another core's is left out."""
+    levels = [("systems", system, "options")] if system is not None else []
+    levels.append(("cores", core, "options"))
+    got: dict[str, InEffect] = {}
+    for name in dict.fromkeys(name for level in levels for name in _at(resolved.values, level) or {} if name in names):
+        found = [
+            InEffect(value, ".".join(level), (*level, name) in resolved.yours)
+            for level in levels if (value := _at(resolved.values, (*level, name))) is not None
+        ]
+        got[name] = next((each for each in found if each.yours), found[0])
+    return got
+
+
 def _at(values: Any, path: tuple[str, ...]) -> Any:
     """What `values` holds at `path`; None where a key on it is missing or isn't a map."""
     for key in path:
diff --git a/src/reap/config/show.py b/src/reap/config/show.py
index 85373e7..561643a 100644
--- a/src/reap/config/show.py
+++ b/src/reap/config/show.py
@@ -6,6 +6,7 @@ from collections.abc import Collection, Mapping
 from types import MappingProxyType
 from typing import Any, Iterator
 
+from reap.config.options import running_core
 from reap.config.resolve import Resolved
 
 # Columns align up to these widths. A longer key or value runs over on its own row, so one outlier
@@ -50,11 +51,15 @@ MODEL_ROWS = {("controller",): _controller, ("screen",): _screen}
 
 def _unused(path: tuple[str, ...], resolved: Resolved) -> bool:
     """Whether a value has no effect: a core under another emulator than RetroArch, or a built-in setting for one app, core
-    or system where you set that setting for every app, since any of yours beats a built-in one."""
+    or system where you set that setting for every app, since any of yours beats a built-in one; so does an option of yours for a
+    core beat a built-in one for a system on it."""
     if len(path) == 3 and path[0] == "systems" and path[2] == "core":
         return resolved.values["systems"][path[1]].get("emulator") != "retroarch"
     if len(path) == 5 and path[2] == "settings":
         return path not in resolved.yours and path[2:] in resolved.yours
+    if len(path) == 4 and path[0] == "systems" and path[2] == "options":
+        core = running_core(resolved.values["systems"][path[1]])
+        return path not in resolved.yours and ("cores", core, "options", path[3]) in resolved.yours
     return False
 
 
diff --git a/src/reap/settings/formats.py b/src/reap/settings/formats.py
index a79192e..0ce9800 100644
--- a/src/reap/settings/formats.py
+++ b/src/reap/settings/formats.py
@@ -18,7 +18,7 @@ FORMATS_HANDLED = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml",
 
 _BOM = "\ufeff"
 _LINE_END = re.compile(r"(\r\n|\r|\n)")  # only these: the apps read lines so, and the raw-value refusal matches
-_CFG_KEY = re.compile(r"^(\s*)([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$")
+_CFG_KEY = re.compile(r"^(\s*)([A-Za-z0-9_-]+)\s*=\s*(.*?)\s*$")  # a hyphen: four cores' options have one
 _INI_COMMENT = re.compile(r"^\s*[;#]")
 _INI_HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*$")
 _INI_KEY = re.compile(r"^\s*([^=;#\[][^=]*?)\s*=\s*(.*?)\s*$")
diff --git a/src/reap/state.py b/src/reap/state.py
index f983320..7533dce 100644
--- a/src/reap/state.py
+++ b/src/reap/state.py
@@ -4,12 +4,14 @@ from __future__ import annotations
 
 import json
 import os
+from collections.abc import Callable
+from dataclasses import dataclass, field
 from datetime import datetime, timezone
 from pathlib import Path
 
 EMPTY = {
     "pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None, "settings": {}, "places": {},
-    "presets": {},
+    "presets": {}, "options": {},
 }
 
 
@@ -26,6 +28,27 @@ def write_json_atomic(path: Path, data, *, indent: int | None = 2) -> None:
     os.replace(tmp, path)
 
 
+@dataclass(frozen=True)
+class OptionsRecord:
+    """What reap knows of one core options file: `values`, by option, the value it last wrote there or found there as wanted; `made`,
+    whether it made the file; `begun`, each option of a write it never saw finished, with the value before and the one to come; and
+    `dropped`, the value of each that your config has stopped naming: what tells a value of reap's own, and not one to hold you to."""
+
+    values: dict[str, str] = field(default_factory=dict)
+    made: bool = False
+    begun: dict[str, tuple[str | None, str]] = field(default_factory=dict)
+    dropped: dict[str, str] = field(default_factory=dict)
+
+    def known(self, held: Callable[[str], str | None], typed: bool) -> dict[str, str]:
+        """What counts as on record for a value you `typed`, or for one nobody did: `values`, with each option of an unfinished write
+        that the file, by what it `held`, has another value for than either of the write's: that write landed, and the value was
+        changed since. For a value nobody typed, `dropped` too."""
+        landed = {
+            name: new for name, (old, new) in self.begun.items() if (now := held(name)) is not None and now not in (old, new)
+        }
+        return {**({} if typed else self.dropped), **self.values, **landed}
+
+
 class DeviceState:
     def __init__(self, path: Path, data: dict):
         self.path = Path(path)
@@ -142,5 +165,56 @@ class DeviceState:
         entry.setdefault("written", {})[path] = {"text": text, "at": now()}
         entry.get("begun", {}).pop(path, None)
 
+    def options_recorded(self, app: str, first_install_time: str | None) -> dict[str, OptionsRecord]:
+        """The app's core options files, by path on the device (docs/topics/writing.md#what-reap-records). None of them where they
+        were made under another firstInstallTime, as for the presets."""
+        entry = self.data["options"].get(app) or {}
+        if entry.get("first_install_time") != first_install_time:
+            return {}
+        return {
+            path: OptionsRecord(
+                dict(record["values"]), record["made"], {name: (old, new) for name, (old, new) in record.get("begun", {}).items()},
+                dict(record.get("dropped", {})),
+            )
+            for path, record in entry.get("files", {}).items()
+        }
+
+    def _options(self, app: str, path: str, first_install_time: str | None, made: bool) -> dict:
+        """One options file's record, to add to: a new one where reap `made` the file. Those from another install go first."""
+        entry = self.data["options"].get(app) or {}
+        if entry.get("first_install_time") != first_install_time:
+            entry = {"first_install_time": first_install_time, "files": {}}
+        self.data["options"][app] = entry
+        files = entry.setdefault("files", {})
+        if made or path not in files:
+            files[path] = {"values": {}, "made": made}
+        return files[path]
+
+    def begin_options(
+        self, app: str, path: str, changes: dict[str, tuple[str | None, str]], first_install_time: str | None, made: bool
+    ) -> None:
+        """Options reap is about to write, each with the value before and the one to come: on record until record_options says they're
+        written."""
+        self._options(app, path, first_install_time, made)["begun"] = {name: list(change) for name, change in changes.items()}
+
+    def record_options(self, app: str, path: str, values: dict[str, str], first_install_time: str | None, made: bool = False) -> None:
+        """The options reap wrote in a file, or found there as wanted, over those on record."""
+        record = self._options(app, path, first_install_time, made)
+        record["values"].update(values)
+        record["at"] = now()
+        record.pop("begun", None)
+        for name in values:
+            record.get("dropped", {}).pop(name, None)
+
+    def keep_options(self, app: str, in_effect: dict[str, frozenset[str]], first_install_time: str | None) -> None:
+        """Of each file in `in_effect`, only the options named there stay in the record's `values`: one taken out of the config is new when
+        you put it back."""
+        entry = self.data["options"].get(app) or {}
+        for path, names in in_effect.items() if entry.get("first_install_time") == first_install_time else ():
+            if path in entry.get("files", {}):
+                record = entry["files"][path]
+                for name in [name for name in record["values"] if name not in names]:
+                    record.setdefault("dropped", {})[name] = record["values"].pop(name)
+
     def save(self) -> None:
         write_json_atomic(self.path, self.data)
diff --git a/tests/test_core_options.py b/tests/test_core_options.py
index b37fd24..d707e10 100644
--- a/tests/test_core_options.py
+++ b/tests/test_core_options.py
@@ -10,6 +10,7 @@ from reap import cli
 from reap.appdata import Apps, CoreSource, StoredCore, save_core
 from reap.config.options import unused_options
 from reap.config.resolve import resolve
+from reap.config.settings import effective_options
 from reap.config.show import render
 from reap.config.user import load_user
 from reap.config.validate import validate_layer
@@ -198,3 +199,27 @@ def test_a_config_file_with_options_loads(tmp_path, apps):
     (tmp_path / "config.yaml").write_text("cores: {snes9x: {options: {snes9x_aspect: 4:3}}}\n", encoding="utf-8")
     with pytest.raises(ConfigError, match="not 243 .did you mean `'4:3'`"):
         load_user(tmp_path / "config.yaml", IDS, apps=apps)
+
+
+# Which value is in effect
+
+def test_a_systems_own_option_beats_its_cores_and_any_of_yours_a_built_in_one(builtin):
+    systems = {"nintendo_snes": {"options": {"snes9x_blend": "blur"}}}
+    core = {"snes9x": {"options": {"snes9x_blend": "merge", "snes9x_aspect": "8:7"}}}
+    names = {"snes9x_blend", "snes9x_aspect"}
+
+    def got(resolved, system="nintendo_snes"):
+        return {name: (each.value, each.where, each.yours) for name, each in effective_options(resolved, names, "snes9x", system).items()}
+
+    yours = resolve(builtin, {"systems": systems, "cores": core}, thor())
+    aspect = ("8:7", "cores.snes9x.options", True)
+    assert got(yours) == {"snes9x_blend": ("blur", "systems.nintendo_snes.options", True), "snes9x_aspect": aspect}
+    assert got(yours, None) == {"snes9x_blend": ("merge", "cores.snes9x.options", True), "snes9x_aspect": aspect}
+    assert effective_options(yours, {"mgba_x"}, "snes9x", "nintendo_snes") == {}  # another core's
+    defaults = {**builtin.defaults, "systems": {**builtin.defaults["systems"]}}
+    defaults["systems"]["nintendo_snes"] = {**defaults["systems"]["nintendo_snes"], **systems["nintendo_snes"]}
+    ours = resolve(replace(builtin, defaults=defaults), {"cores": core}, thor())  # the system's is built in, the core's yours
+    assert got(ours)["snes9x_blend"] == ("merge", "cores.snes9x.options", True)
+    (row,) = [line for line in render(ours).splitlines() if line.startswith("systems.nintendo_snes.options.snes9x_blend")]
+    assert " ".join(row.split()[1:]) == "blur (unused) built-in defaults"
+    assert "(unused)" not in render(yours)  # yours for the system beats yours for its core
diff --git a/tests/test_settings_formats.py b/tests/test_settings_formats.py
index bc1a717..e1a95b9 100644
--- a/tests/test_settings_formats.py
+++ b/tests/test_settings_formats.py
@@ -312,3 +312,10 @@ def test_a_shader_preset_is_read_by_retroarchs_rules_and_never_edited_in_place()
         doc.set(("sat",), "0.9")
     odd = parse("shader_preset", b'#include "other.slangp"\nsat = 1\n')  # never a failed parse: loaded_text says why it's left
     assert odd.keys() == [] and odd.text == '#include "other.slangp"\nsat = 1\n'
+
+
+def test_a_retroarch_key_with_a_hyphen_is_read_and_changed_in_place():  # as four cores' options are named
+    doc = parse("retroarch_cfg", b'mupen64plus-43screensize = "640x480"\n# mupen64plus-aspect = "x"\n')
+    assert doc.keys() == [("mupen64plus-43screensize",)] and doc.get(("mupen64plus-43screensize",)) == "640x480"
+    doc.set(("mupen64plus-43screensize",), "960x720")
+    assert doc.render() == b'mupen64plus-43screensize = "960x720"\n# mupen64plus-aspect = "x"\n'
diff --git a/tests/test_state.py b/tests/test_state.py
index 3c1b235..b636586 100644
--- a/tests/test_state.py
+++ b/tests/test_state.py
@@ -1,7 +1,7 @@
 import json
 
 from reap import state as state_module
-from reap.state import DeviceState
+from reap.state import DeviceState, OptionsRecord
 
 
 def test_settings_records_round_trip(tmp_path, monkeypatch):
@@ -93,3 +93,32 @@ def test_a_preset_begun_is_on_record_until_it_is_written(tmp_path):
     assert state.presets_begun("retroarch", "2026-12-25 09:00:00") == {} == state.presets_begun("ppsspp", installed)
     state.record_preset("retroarch", path, "new", installed)
     assert state.presets_begun("retroarch", installed) == {} and state.presets_written("retroarch", installed) == {path: "new"}
+
+
+def test_option_records_round_trip_and_go_with_a_reinstall(tmp_path, monkeypatch):
+    monkeypatch.setattr(state_module, "now", lambda: "2026-12-26T20:00:00+00:00")
+    path = tmp_path / "S1" / "state.json"
+    state = DeviceState.load(path)
+    assert state.options_recorded("retroarch", "t1") == {} == state.options_recorded("retroarch", None)  # None: not installed yet
+    state.record_options("retroarch", "/a.opt", {"x": "1", "y": "2"}, "t1", made=True)
+    state.record_options("retroarch", "/a.opt", {"x": "3"}, "t1")  # over what is on record; still a file reap made
+    state.begin_options("retroarch", "/b.opt", {"z": (None, "1")}, "t1", made=False)
+    state.save()
+    state = DeviceState.load(path)
+    assert state.options_recorded("retroarch", "t1") == {
+        "/a.opt": OptionsRecord({"x": "3", "y": "2"}, True), "/b.opt": OptionsRecord({}, False, {"z": (None, "1")}),
+    }
+    state.record_options("retroarch", "/b.opt", {"z": "1"}, "t1")
+    state.record_options("retroarch", "/a.opt", {"x": "4"}, "t1", made=True)  # made again
+    assert state.options_recorded("retroarch", "t1") == {"/a.opt": OptionsRecord({"x": "4"}, True), "/b.opt": OptionsRecord({"z": "1"})}
+    state.keep_options("retroarch", {"/a.opt": frozenset(), "/c.opt": frozenset({"x"})}, "t1")
+    assert state.options_recorded("retroarch", "t1") == {
+        "/a.opt": OptionsRecord({}, True, {}, {"x": "4"}), "/b.opt": OptionsRecord({"z": "1"}),
+    }
+    record = state.options_recorded("retroarch", "t1")["/a.opt"]  # reap's own value still tells as reap's; yours starts anew
+    assert record.known({}.get, typed=False) == {"x": "4"} and record.known({}.get, typed=True) == {}
+    state.record_options("retroarch", "/a.opt", {"x": "5"}, "t1")
+    assert state.options_recorded("retroarch", "t1")["/a.opt"] == OptionsRecord({"x": "5"}, True)
+    assert state.options_recorded("retroarch", "t2") == {}
+    state.record_options("retroarch", "/b.opt", {"z": "5"}, "t2")
+    assert state.options_recorded("retroarch", "t2") == {"/b.opt": OptionsRecord({"z": "5"})}
````

### Task 2: What a new file starts as, and two shared helpers

**Files:** modify `src/reap/settings/files.py`, `src/reap/settings/scoped.py`. No behaviour changes yet: Task 3's tests cover the new parts, and the
suite covers what is moved.

**Produces:**
- `OptionsFile(records, start=b"", starts_as=None)`, `FileWork.options`, `AppWork.recorded: dict[path, (shown, values)]`, `AppWork.in_effect: dict[path, frozenset[str]]`; `rewrite` starts a
  created file as `options` says;
- `_own_missing(reads, wanted, pending) -> bool` and `_shares_core_file(systems, folders, library) -> str | None` in `scoped`.

- [ ] **Step 1: Extract this task's diff.** `python3 extract.py 2 > task2.diff`, the script under "How to apply a block", both kept outside the repo.
- [ ] **Step 2: Apply it.** `git apply task2.diff`.
- [ ] **Step 3: The whole suite** on 3.13. Expected: 3208 passed, 1 skipped.
- [ ] **Step 4: Commit.** `git commit -m "A file reap makes can start as another one, and two helpers of the per-core files stand alone"`, a subject line only.

````diff
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 0c1357f..efc5de6 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -30,6 +30,17 @@ def shown_name(place: str, path: str, scoped: Scoped | None, whole: bool = False
     return "/".join(path.split("/")[-2:])
 
 
+@dataclass(frozen=True)
+class OptionsFile:
+    """What a core options file has beside its changes (reap.settings.options): `records`, the value to have on record for each option once
+    the file is written; and, for a file that isn't there, what it starts as: the lines of the file at `starts_as`, where that is there
+    when it's written, else `start`."""
+
+    records: dict[str, str]
+    start: bytes = b""
+    starts_as: str | None = None
+
+
 @dataclass
 class FileWork:
     """One of an app's files with keys to change. `old` holds each changed key's value in the file now (None: absent),
@@ -39,7 +50,7 @@ class FileWork:
     `plan` lists, and `was` the bytes of the file the decision to write was made on, None for one that wasn't there.
     `made_in` is the folder of an own file the app makes only as it saves (its place's `made`), so reap makes it: in that
     folder alone, which the app's first run makes. One adb made would be adb's, and the app couldn't save its other files
-    there."""
+    there. `options` is for a core options file."""
 
     place: str
     path: str
@@ -52,6 +63,7 @@ class FileWork:
     whole: bytes | None = None
     was: bytes | None = None
     made_in: str | None = None
+    options: OptionsFile | None = None
 
     @property
     def shown(self) -> str:
@@ -97,7 +109,9 @@ class AppWork:
     bundle the app last unpacked, with the value it has once it has unpacked this build's, set where a preset waits for
     that. `build` is the app's versionCode once the apps step has run. `later` says the app's own files weren't there, so
     its per-core and per-system files follow on a later run. `raw` holds your keys of the app's own (`apps.<app>.raw`) that
-    adb can write, and `asked` everything there is for you to do in the app, what you were told before included."""
+    adb can write, and `asked` everything there is for you to do in the app, what you were told before included. `recorded`
+    maps a core options file to its shown name and its options that are as wanted already and aren't on record so: `plan` lists it
+    and `apply` records them. `in_effect` maps each options file's path to the options the config names for it."""
 
     key: str
     package: str
@@ -125,6 +139,8 @@ class AppWork:
     later: bool = False
     raw: list[KeyChange] = field(default_factory=list)
     asked: list[Asked] = field(default_factory=list)
+    recorded: dict[str, tuple[str, dict[str, str]]] = field(default_factory=dict)
+    in_effect: dict[str, frozenset[str]] = field(default_factory=dict)
 
 
 def _lost(dev: DeviceLike) -> bool:
@@ -224,6 +240,14 @@ def same(current: str | None, wanted: str, stored: Key | None, unbound: str | No
     return current is not None and same_value(stored, current, wanted)
 
 
+def _first_lines(dev: DeviceLike, file: FileWork) -> bytes:
+    """What a file reap makes starts as: nothing, but for a core options file (OptionsFile)."""
+    if file.options is None:
+        return b""
+    source = file.options.starts_as
+    return dev.read(source) if source is not None and dev.exists(source) else file.options.start
+
+
 def rewrite(
     dev: DeviceLike, file: FileWork, facts: Facts, original: Path, tmp: Path, writing: Callable[[], None] = lambda: None
 ) -> str | None:
@@ -231,14 +255,14 @@ def rewrite(
     changed, or, for a file written `whole`, its every byte replaced, pushed beside the old one as `<path>.reap-tmp`,
     copied into the old one and the copy removed, then read back. A file written whole is written only over the bytes
     it was decided on (`was`); another is a FormatError, and the file is left. A scoped file that wasn't there when the
-    work was planned, and still isn't, starts empty and is created,
+    work was planned, and still isn't, starts empty, or a core options file as another (`_first_lines`), and is created,
     with no original to keep; one that appeared since (closing the app can write it) is read like any other. `writing` is
     called just before the file itself is written: from then on a failure can leave part of it. Returns
     None when the file reads back as the bytes pushed; else what differs: the first managed key that didn't read back,
     or `bytes differ` when every one did. MissingFile and FormatError fail this file; any other DeviceError is adb
     failing."""
     created = file.created and not dev.exists(file.path)
-    data = b"" if created else dev.read(file.path)
+    data = _first_lines(dev, file) if created else dev.read(file.path)
     if file.whole is not None and (None if created else data) != file.was:
         # written whole only over the bytes it was decided on: a preset saved in the app since then is yours
         raise FormatError(f"{file.path} changed since it was read; run plan again")
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
index fe7acc6..31d707f 100644
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -188,11 +188,24 @@ def _level_notes(app: str, level: str, items: list, below: set[str]) -> list[Not
     ]
 
 
+def _shares_core_file(systems: list[str], folders: dict[str, str], library: str) -> str | None:
+    """The system whose folder is named as its core's own is, but for case: the two names are one file where storage ignores case."""
+    return next((system for system in systems if folders[system].casefold() == library.casefold()), None)
+
+
 LATER = "its own files aren't there yet; its per-core and per-system files follow on a later run"
 
 # The work, with the device.
 
 
+def _own_missing(reads: Reads, wanted: list[KeyChange | Instruction | Note], pending: dict[str, str]) -> bool:
+    """Whether a file of the app's own that its `wanted` changes are in isn't there yet, or can't be read; one inside a `pending` place
+    isn't asked for."""
+    own = {item.file for item in wanted if isinstance(item, KeyChange) and item.scoped is None}
+    own = {file for file in own if not any(within(reads.facts, file, place) for place in pending)}
+    return any(reads.document(file) is None for file in own)
+
+
 def _scoped(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
     wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
@@ -207,10 +220,8 @@ def _scoped(
     `pending` place isn't asked for: it's neither read nor written until you pick it. `looks` is the app's looks, for
     one whose mapping has a shader block: each level's switch goes into that level's changes, and its presets are
     gathered there (reap.settings.shaders)."""
-    key, mapping, facts = work.key, work.mapping, reads.facts
-    own = {item.file for item in wanted if isinstance(item, KeyChange) and item.scoped is None}
-    own = {file for file in own if not any(within(facts, file, place) for place in pending)}
-    missing = any(reads.document(file) is None for file in own)  # read first: then no scoped folder is looked at
+    key, mapping = work.key, work.mapping
+    missing = _own_missing(reads, wanted, pending)  # read first: then no scoped folder is looked at
     got: list[KeyChange | Note] = []
     if mapping.emulator is not None:
         got += _frontend(apps, run, key, mapping)
@@ -384,7 +395,7 @@ def _levels(
 
     known = [system for system, _spec in systems if system in folders] if per_folder else []
     notes = [_no_folder_known(key, system) for system, _spec in systems if per_folder and system not in folders]
-    shares = next((system for system in known if folders[system].casefold() == library.casefold()), None)
+    shares = _shares_core_file(known, folders, library)
     first = level(shares, app_below, Scoped(library_name=library))
     under = {**app_below, **{(c.file, c.key): c.value for c in first.changes if isinstance(c, KeyChange)}}
     rest = [
````

### Task 3: Writing the options files

**Files:** create `src/reap/settings/options.py`, `tests/test_settings_options.py`; modify `src/reap/settings/step.py`,
`src/reap/config/options.py` (`names_any` goes with piece 3's note), `tests/test_settings_step.py`.

**Consumes:** everything Tasks 1 and 2 produce.

**Produces:** `core_options(apps, run, reads, work, missing, roms) -> None`, which adds the options files' work, notes and problems to `work`.

- [ ] **Step 1: Extract this task's diff.** `python3 extract.py 3 > task3.diff`, the script under "How to apply a block", both kept outside the repo.
- [ ] **Step 2: Apply the tests alone, and see them fail.** `git apply --include='tests/*' task3.diff`, then `uv run --isolated --python 3.13 pytest -q tests/test_settings_options.py`. Expected: an ImportError: `reap.settings.options` doesn't exist.
- [ ] **Step 3: Apply the code.** `git apply --exclude='tests/*' task3.diff`, then the same command. Expected: all pass.
- [ ] **Step 4: The whole suite** on 3.13. Expected: 3270 passed, 1 skipped.
- [ ] **Step 5: Commit.** `git commit -m "reap writes a core's own options, and leaves one changed on the device"`, a subject line only.

````diff
diff --git a/src/reap/config/options.py b/src/reap/config/options.py
index 577af07..4517a8e 100644
--- a/src/reap/config/options.py
+++ b/src/reap/config/options.py
@@ -31,11 +31,6 @@ def _named(values: dict[str, Any], kind: str) -> Iterator[tuple[str, dict[str, A
             yield key, spec, name, value
 
 
-def names_any(values: dict[str, Any]) -> bool:
-    """Whether the merged config names a core option at all."""
-    return any(True for kind in ("cores", "systems") for _each in _named(values, kind))
-
-
 def unused_options(values: dict[str, Any], apps: Apps) -> dict[tuple[str, ...], str]:
     """The path of each system's option that does nothing, and why: another core than the system's has it, or the system
     isn't on RetroArch. The config is a checked one, so some core has each."""
diff --git a/src/reap/settings/options.py b/src/reap/settings/options.py
new file mode 100644
index 0000000..7bfaaa5
--- /dev/null
+++ b/src/reap/settings/options.py
@@ -0,0 +1,343 @@
+"""A core's own options in RetroArch's options files (docs/topics/writing.md#retroarchs-core-options-files), for the settings
+step: the core's file, and one for a system that wants another value than its core's file gives it. The app reads one of its options
+files and no more, so each carries everything wanted at its level. An option you changed on the device since is left, with a
+note. Which files they are comes from the stored scan's places that take their keys from the cores: nothing here names an app."""
+
+from __future__ import annotations
+
+import posixpath
+from collections.abc import Callable
+from dataclasses import dataclass, field
+
+from reap.appdata import Apps, CoreOption, StoredCore
+from reap.config.settings import InEffect, effective_options
+from reap.run import DeviceRun
+from reap.settings.files import AppWork, FileWork, OptionsFile, Reads, shown_name
+from reap.settings.formats import Document, parse
+from reap.settings.places import conditions, join_and, switched_off
+from reap.settings.scoped import LATER, _cores, _listed, _runs, _shares_core_file
+from reap.settings.system_files import _own as _in_own_storage
+from reap.settings.wanted import KeyChange, Scoped
+from reap.state import OptionsRecord
+
+
+@dataclass(frozen=True)
+class _Level:
+    """One options file's level: `system`, None for the core's, its `folder` under the ROM folder, `scoped` its file's names, and
+    `effects`, each option in effect there."""
+
+    system: str | None
+    folder: str | None
+    scoped: Scoped
+    effects: dict[str, InEffect]
+
+
+@dataclass(frozen=True)
+class _Start:
+    """What a new options file starts as: the lines of `doc`, None for none, which are `shown`'s."""
+
+    doc: Document | None = None
+    shown: str = ""
+
+    def get(self, name: str) -> str | None:
+        return self.doc.get((name,)) if self.doc is not None else None
+
+
+@dataclass
+class _Settled:
+    """What a level's options come to in one file: `write` the ones to write, `keep` the value to have on record for each that is as
+    wanted, `gives` what the file has for each once reap is done, and `notes` on the ones left."""
+
+    write: dict[str, str] = field(default_factory=dict)
+    keep: dict[str, str] = field(default_factory=dict)
+    gives: dict[str, str | None] = field(default_factory=dict)
+    notes: list[str] = field(default_factory=list)
+
+
+def _decide(held: str | None, default: str | None, wanted: str, typed: bool, record: str | None) -> str:
+    """Whether an option is `right`, or reap is to `write` it or `leave` it: the two tables of
+    docs/topics/writing.md#retroarchs-core-options-files. `held` is the file's value, None where it has no line for the option;
+    `typed` whether you typed the wanted value for that file; `record` the value reap last wrote or found right there."""
+    now = held if held is not None else default
+    if now == wanted:
+        return "right"
+    if typed:
+        return "leave" if record == wanted else "write"
+    if record is None:
+        return "write" if now == default else "leave"
+    return "write" if now == record else "leave"
+
+
+def _left(what: str, now: str | None, option: CoreOption, wanted: InEffect, typed: bool, record: str | None) -> str:
+    """The note on an option reap leaves: `what` is the app, the file and the option."""
+    gives = f"{'your config' if typed else wanted.where} gives" if wanted.yours else "the built-in value is"
+    if now is not None and now == option.default and record == wanted.value:
+        return (f"{what} is back at its default ({now!r}; {gives} {wanted.value!r}): set on the device, or the installed core doesn't"
+                f" take {wanted.value!r}; reap leaves it")
+    held = repr(now) if now is not None else "no line for it"
+    if typed:
+        return f"{what} was changed on the device ({held}; {gives} {wanted.value!r}); reap leaves it"
+    return f"{what} is {held} on the device ({gives} {wanted.value!r}); reap leaves it"
+
+
+class _Options:
+    """One app's options files in one run. `roms` is your ROM folder as `plan` names it, None where it is `none`."""
+
+    def __init__(self, run: DeviceRun, reads: Reads, work: AppWork, roms: str | None):
+        self.reads, self.work, self.roms = reads, work, roms
+        self.places = {place.scope: name for name, place in reads.facts.places.items() if place.keys_from == "cores"}
+        self.recorded = run.state.options_recorded(work.key, work.first_install_time)
+        self.given = {(change.file, change.key): change.value for change in work.raw}  # written before these files are
+        self.kept_out: list[str] = []  # the systems that want a value of their own where the app reads no file per folder
+
+    def _note(self, text: str) -> None:
+        self.work.notes.append(f"{self.work.key}: {text}")
+
+    def _path(self, scope: str, scoped: Scoped) -> str | None:
+        """Where a level's file is; one reap can't place is that file's problem."""
+        path = self.reads.located(self.places[scope], scoped, self.given).path
+        if path is None:
+            self.work.problems.append(f"{self.work.key}: {self.places[scope]} for {scoped.label()} is nowhere reap can see")
+        return path
+
+    def _document(self, scope: str, scoped: Scoped, path: str) -> tuple[Document | None, bool]:
+        """A level's file, None where it isn't there, and whether it is there but can't be read, which is its own problem."""
+        doc = self.reads.document(self.places[scope], scoped, self.given)
+        return doc, shown_name(self.places[scope], path, scoped) in self.reads.problems
+
+    def names(self, level: _Level) -> None:
+        """The options the config names for one file on record, the only ones to stay there: every one in effect, or, for a system with no
+        file, those set for the system itself."""
+        scope = "core" if level.folder is None else "content_folder"
+        path = self.reads.located(self.places[scope], level.scoped, self.given).path if scope in self.places else None
+        if path not in self.recorded:
+            return
+        there = scope == "core" or self._document(scope, level.scoped, path)[0] is not None
+        self.work.in_effect[path] = frozenset(name for name, each in level.effects.items() if there or each.where.startswith("systems."))
+
+    def _one_file(self, stored: StoredCore) -> _Start | None:
+        """What the app would start a core's first file from: that core's options in its one file for every core, where the
+        device has one. None where that is there and can't be read, which is its own problem."""
+        place = self.places.get(None)
+        if place is None:
+            return _Start()
+        met = {(c.file, c.key): c.is_ for c in conditions(self.reads.ctx, place)}  # where it is while in use
+        path = self.reads.located(place, None, met).path
+        doc = self.reads.document(place, None, met) if path is not None else None
+        if place in self.reads.problems:
+            return None
+        lines = parse(self.reads.facts.places[place].format, b"")
+        for name in sorted(stored.options) if doc is not None else []:
+            if (value := doc.get((name,))) is not None:
+                lines.set((name,), value)
+        return _Start(lines, posixpath.basename(path)) if lines.keys() else _Start()
+
+    def _settle(
+        self, effects: dict[str, InEffect], options: dict[str, CoreOption], shown: str, held: Callable[[str], str | None],
+        record: Callable[[str, bool], str | None], typed: Callable[[InEffect], bool],
+    ) -> _Settled:
+        """A level's options against one file: what it `held`, and the `record` for an option, by whether you `typed` its value."""
+        got = _Settled()
+        for name, wanted in effects.items():
+            option, now, on_record = options[name], held(name), record(name, typed(wanted))
+            verdict = _decide(now, option.default, wanted.value, typed(wanted), on_record)
+            if verdict == "leave":
+                now = now if now is not None else option.default
+                what = f"{self.work.key}: {shown} {name}"
+                got.notes.append(_left(what, now, option, wanted, typed(wanted), on_record))
+                got.gives[name] = now
+                continue
+            got.gives[name] = got.keep[name] = wanted.value
+            if verdict == "write":
+                got.write[name] = wanted.value
+        return got
+
+    def _add(
+        self, scope: str, level: _Level, path: str, there: bool, options: dict[str, CoreOption], write: dict[str, str],
+        keep: dict[str, str], held: Callable[[str], str | None], start: _Start = _Start(), starts_as: str | None = None,
+        new: str = "",
+    ) -> None:
+        """One file's work: the options to `write`, each with the value `held` now, and what to have on record; or, where there is
+        nothing to write, what isn't on record yet. `new` is what `plan` says of a file that isn't there."""
+        place = self.places[scope]
+        shown = shown_name(place, path, level.scoped)
+        if not write:
+            known = self.recorded.get(path, OptionsRecord()).values
+            unrecorded = {name: value for name, value in keep.items() if known.get(name) != value}
+            if unrecorded:
+                self.work.recorded[path] = (shown, unrecorded)
+            return
+        changes = [
+            KeyChange(place, (name,), value, level.effects[name].where, scoped=level.scoped, why=new or None if not index else None)
+            for index, (name, value) in enumerate(write.items())
+        ]
+        self.work.files.append(FileWork(
+            place, path, self.reads.facts.places[place].format, changes, there, {(name,): held(name) for name in write},
+            scoped=level.scoped, options=OptionsFile(keep, start.doc.render() if start.doc is not None else b"", starts_as),
+        ))
+        if not there and _in_own_storage(path):
+            self._note(f"{shown} will be in {self.work.key}'s own folder under Android/data, where it can't save over a file reap makes:"
+                       " an option you change in its menu won't last there")
+        for name in write:
+            if options[name].open:
+                self._note(f"{shown} {name}: reap can't check this value; the core makes its list when it runs")
+
+    def core(self, stored: StoredCore, levels: list[_Level], folders_off: bool) -> None:
+        """One core's files: its own, then each of its systems'."""
+        first, *systems = levels
+        path = self._path("core", first.scoped)
+        if path is None:
+            return
+        doc, broken = self._document("core", first.scoped, path)
+        start: _Start | None = _Start(doc, posixpath.basename(path)) if doc is not None else None
+        if doc is None and not broken:
+            start = self._one_file(stored)
+        settled = _Settled()
+        if start is not None:
+            shown = shown_name(self.places["core"], path, first.scoped) if doc is not None or start.doc is None else start.shown
+            record = self.recorded.get(path, OptionsRecord())
+            record = record if doc is not None else OptionsRecord()  # a file that isn't there holds nothing of yours
+            settled = self._settle(first.effects, stored.options, shown, start.get,
+                                   lambda name, typed: record.known(start.get, typed).get(name), lambda each: each.yours)
+            self.work.notes += settled.notes
+            new = f"starts from {start.shown}" if doc is None and start.doc is not None else ""
+            self._add("core", first, path, doc is not None, stored.options, settled.write, settled.keep, start.get, start, new=new)
+
+        def gives(name: str) -> str | None:  # what a system on this core has with no file of its own, once reap is done
+            if name in settled.gives:
+                return settled.gives[name]
+            held = start.get(name)
+            return held if held is not None else stored.options[name].default
+
+        ours = {path.casefold()}
+        for level in systems if "content_folder" in self.places else []:
+            if folders_off:
+                if start is not None and self._own(level, stored, gives, settled, "", {}).write:
+                    self.kept_out.append(level.system)
+                continue
+            own_path = self._path("content_folder", level.scoped)
+            if own_path is None:
+                continue
+            ours.add(own_path.casefold())
+            if level.effects:
+                self._system(stored, level, own_path, path, start, settled, gives, made=doc is not None or bool(settled.write))
+        if not folders_off:
+            self._others(path, ours)
+
+    def _own(
+        self, level: _Level, stored: StoredCore, gives: Callable[[str], str | None], core: _Settled, shown: str,
+        known: dict[str, str],
+    ) -> _Settled:
+        """The values set for a system itself, against what its core's file `gives` it, `known` those on record for the system. One of yours
+        that was right there is left once the core's value is changed on the device, and written once your config changes the core's. A
+        built-in one stands over a value reap wrote for the core, never over one of yours."""
+        own = {name: each for name, each in level.effects.items() if each.where.startswith("systems.")}
+
+        def record(name: str, typed: bool) -> str | None:
+            if not typed:
+                return core.keep.get(name)
+            return known.get(name) if core.keep.get(name) != gives(name) else None
+
+        return self._settle(own, stored.options, shown, gives, record, lambda each: each.yours)
+
+    def _system(
+        self, stored: StoredCore, level: _Level, path: str, core_path: str, start: _Start | None, core: _Settled,
+        gives: Callable[[str], str | None], made: bool,
+    ) -> None:
+        """One system's file: as any where it's there; else made where a value set for the system isn't what the core's file `gives`
+        it, starting as that file. `made`: the core's file is there by the time this one is written."""
+        doc, broken = self._document("content_folder", level.scoped, path)
+        shown = shown_name(self.places["content_folder"], path, level.scoped)
+        record = self.recorded.get(path, OptionsRecord())
+        if doc is not None:
+            has = _Start(doc).get
+            settled = self._settle(level.effects, stored.options, shown, has, lambda name, typed: record.known(has, typed).get(name),
+                                   lambda each: each.yours and (record.made or each.where.startswith("systems.")))
+            self.work.notes += settled.notes
+            self._add("content_folder", level, path, True, stored.options, settled.write, settled.keep, has)
+            return
+        if broken or start is None:  # start: the core's own file can't be read, so nothing says what this one starts as
+            return
+        core_shown = shown_name(self.places["core"], core_path, Scoped(library_name=stored.library_name))
+        own = self._own(level, stored, gives, core, core_shown, {} if record.made else record.values)
+        self.work.notes += own.notes
+        if not own.write:
+            self._add("content_folder", level, path, False, stored.options, {}, own.keep, start.get)
+            return
+        write, keep = {}, {name: each.value for name, each in level.effects.items()}  # left or not
+        for name, each in level.effects.items():
+            value = own.gives.get(name, gives(name))
+            before = start.get(name)
+            is_there = value is None or value == (before if before is not None else stored.options[name].default)
+            if name in own.write or not is_there:  # its own over the core's, which may change in this same run
+                write[name] = value
+        starts = [f"starts as {posixpath.basename(core_path)}"] if made else [f"starts from {start.shown}"] if start.doc is not None else []
+        where = f"{self.roms}/{level.folder}" if self.roms is not None else f"its {level.folder} folder"
+
+        def held(name: str) -> str | None:  # what the file starts with: for a value of its own, as the core's is by then
+            return core.write[name] if name in own.write and name in core.write else start.get(name)
+
+        new = "; ".join([*starts, f"for the games directly in {where}"])
+        self._add("content_folder", level, path, False, stored.options, write, keep, held, start, core_path, new)
+
+    def _others(self, path: str, ours: set[str]) -> None:
+        """The rest of the core's folder: a game's options file, or a folder's that isn't an enabled system's."""
+        listed, notes = _listed(self.reads, self.work.key, posixpath.dirname(path))
+        self.work.notes += [note.text for note in notes]
+        for other in listed:
+            if other.endswith(posixpath.splitext(path)[1]) and other.casefold() not in ours:
+                self._note(f"{other} is the options file for the games it covers; reap leaves it")
+
+
+def _levels(apps: Apps, run: DeviceRun, core: str, stored: StoredCore, systems: list[str]) -> list[_Level]:
+    """A core's level, then each of its systems' that has a folder. A system whose folder has the core's own name shares the
+    core's file, which then holds the system's values."""
+    folders, library = apps.folders(), stored.library_name
+    known = [system for system in systems if system in folders]
+    shares = _shares_core_file(known, folders, library)
+
+    def level(system: str | None, folder: str | None = None) -> _Level:
+        effects = effective_options(run.resolved, stored.options, core, system)
+        return _Level(system, folder, Scoped(library_name=library, content_folder=folder), effects)
+
+    return [level(shares), *(level(system, folders[system]) for system in known if system != shares)]
+
+
+def core_options(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, missing: bool, roms: str | None) -> None:
+    """The app's options files into its work (docs/topics/writing.md#retroarchs-core-options-files). `missing`: one of the app's own
+    files isn't there yet, so none of these is made."""
+    options = _Options(run, reads, work, roms)
+    core_place = options.places.get("core")
+    if core_place is None:
+        return
+    systems = _runs(run.values, work.key)
+    known: list[tuple[StoredCore, list[_Level]]] = []
+    for core in _cores(systems):
+        stored = apps.core(core)
+        if stored is None or stored.options is None:  # one the config can name no option of
+            continue
+        known.append((stored, _levels(apps, run, core, stored, [system for system, spec in systems if spec.get("core") == core])))
+    wanted = [(stored, levels) for stored, levels in known if any(level.effects for level in levels)]
+    if missing or any(reads.document(condition.file) is None for condition in conditions(reads.ctx, core_place)):
+        if any(each.value != stored.options[name].default for stored, levels in wanted for level in levels
+               for name, each in level.effects.items()):
+            work.notes.append(f"{work.key}: {LATER}")
+        return
+    off = switched_off(reads.ctx, core_place, options.given)
+    if off is not None and wanted:
+        names = dict.fromkeys(
+            each.where.split(".")[1] for _stored, levels in wanted for level in levels for each in level.effects.values()
+        )
+        work.notes.append(f"{work.key}: {'/'.join(off[0].key)} is {off[1]}, so the options for {join_and(list(names))} aren't written:"
+                          " reap doesn't write the one file that then holds every core's")
+        return
+    folders_off = switched_off(reads.ctx, options.places["content_folder"], options.given) if "content_folder" in options.places else None
+    for _stored, levels in known:
+        for level in levels:
+            options.names(level)
+    for stored, levels in wanted:
+        options.core(stored, levels, folders_off is not None)
+    if options.kept_out:
+        condition, value = folders_off
+        work.notes.append(f"{work.key}: {'/'.join(condition.key)} is {value}, so {join_and(options.kept_out)} can't have options of"
+                          f" {'its' if len(options.kept_out) == 1 else 'their'} own: the core's apply")
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 69a3fe7..e7acadd 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -17,7 +17,7 @@ from reap.appdata import (
     Apps, Arrangement, Controller, Facts, Key, Mapping, Setting, StoredScan, controller_from, find_key, raw_text, same_value, text,
     written_copies,
 )
-from reap.config.options import names_any, unused_options
+from reap.config.options import unused_options
 from reap.config.settings import effective
 from reap.device.adb import DeviceLike, MissingFile
 from reap.device.facts import PackageInfo, package_info, uri_grants
@@ -32,13 +32,15 @@ from reap.settings.copying import _copy, _planned_copies
 from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same, shown_name
 from reap.settings.formats import FormatError, parse
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
+from reap.settings.options import core_options
 from reap.settings.places import (
-    DATA_FOLDER, AppContext, FolderMove, data_place, join_and, named_after_pad, preference_labels, within,
+    DATA_FOLDER, AppContext, FolderMove, _plain, data_place, join_and, named_after_pad, preference_labels, within,
 )
 from reap.settings.raw import raw_wanted
 from reap.settings.rules import app_fit, screen_of
 from reap.settings.scoped import (
-    LATER, _known_rom_folders, _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped, _system_file_folders,
+    LATER, _known_rom_folders, _no_folder_known, _no_folder_notes, _own_missing, _rom_folders, _runs, _scoped,
+    _system_file_folders,
 )
 from reap.settings.shaders import begin
 from reap.settings.system_files import _count_files, _loose_notes, _system_files
@@ -79,12 +81,9 @@ def _build_notes(key: str, mapping: Mapping, stored: StoredScan | None, info: Pa
 
 
 def _option_notes(run: DeviceRun, apps: Apps) -> list[str]:
-    """What `plan` says of the config's core options: that none is written yet, and each of yours that does nothing."""
-    if not names_any(run.values):
-        return []
-    notes = ["reap doesn't write core options yet, so `apply` does nothing with the ones in your config"]
+    """What `plan` says of each core option of yours that does nothing."""
     unused = unused_options(run.values, apps)
-    return notes + [f"{'.'.join(path)} is unused: {why}" for path, why in unused.items() if path in run.resolved.yours]
+    return [f"{'.'.join(path)} is unused: {why}" for path, why in unused.items() if path in run.resolved.yours]
 
 
 def _access(run: DeviceRun, app_plan: AppPlan, grants: list[Grant], info: PackageInfo | None, predicted: bool) -> Access:
@@ -234,6 +233,10 @@ def _closes(work: AppWork, moving: bool) -> bool:
     return writes or _to_move(work, moving)
 
 
+def _options(values: dict[str, str]) -> str:
+    return f"{len(values)} option{'' if len(values) == 1 else 's'}"
+
+
 def _lines(work: AppWork, moving: bool) -> list[str]:
     lines = []
     for file in work.files:
@@ -243,7 +246,8 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
             was, now = ("(secret)", "(secret)") if change.key in file.secret else (was, repr(change.value))
             name = "/".join(change.key)
             why = f"   ({change.why})" if change.why is not None else ""
-            lines.append(f"  {'set':<16} {work.key:<14} {file.shown:<24} {name:<30} {was} -> {now}{why}")
+            shown = f"{file.shown} (new)" if file.options is not None and file.created else file.shown
+            lines.append(f"  {'set':<16} {work.key:<14} {shown:<24} {name:<30} {was} -> {now}{why}")
     for folder in work.moves:
         if folder.stays:
             lines.append(
@@ -259,6 +263,10 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
             )
     for shown, _text in work.adopt.values():  # a preset that is the config's look already, and not yet on record
         lines.append(f"  {'record':<16} {work.key:<14} {shown} is your config's look already; reap takes it as its own")
+    for shown, values in work.recorded.values():  # options that are as wanted already, and not yet on record
+        them = "it" if len(values) == 1 else "them"
+        lines.append(f"  {'record':<16} {work.key:<14} {shown}: {_options(values)} {'is' if len(values) == 1 else 'are'} as your config"
+                     f" gives {them} already; reap records {them}")
     for copies in work.copies:
         what = f"{_count_files(len(copies.files))} {copies.source} -> {copies.target}"
         lines.append(f"  {'copy':<16} {work.key:<14} {what}")
@@ -374,7 +382,9 @@ class SettingsStep:
         if closes:
             closing = join_and(closes)
             lines.append(f"  {'warning':<16} writing settings closes {closing}: save any game in progress first")
-        own = mode_plan.changes or any(work.files or work.copies or work.adopt or _to_move(work, moving) for work in works)
+        own = mode_plan.changes or any(
+            work.files or work.copies or work.adopt or work.recorded or _to_move(work, moving) for work in works
+        )
         own = own or any(not run.device.exists(folder) for work in works for folder in work.folders)  # apply makes them
         yours = any(work.instructions for work in works)
         return StepPlan(
@@ -447,9 +457,12 @@ class SettingsStep:
                 self.apps, self.settings, run, reads, work, wanted, arrangement, storage, fit.screen, pending, looks,
             )
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
-            work.later = f"{key}: {LATER}" in work.notes
+            missing = _own_missing(reads, wanted, pending)
             wanted += scoped
             self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending)
+            shown_roms = _plain(whole).removeprefix(f"{_plain(storage)}/") if whole is not None else None
+            core_options(self.apps, run, reads, work, missing, shown_roms)
+            work.later = f"{key}: {LATER}" in work.notes
             wanted = _read_back(reads, stored.facts, wanted)
             work.notes += [
                 f"{why}; it is {key}'s own copy of its settings, so what is by hand is listed as if it weren't there"
@@ -591,7 +604,8 @@ class SettingsStep:
         moving = self._move_files
         todo = [
             app for app in work.apps
-            if app.files or app.instructions or app.found or app.waits or app.copies or app.adopt or _to_move(app, moving)
+            if app.files or app.instructions or app.found or app.waits or app.copies or app.adopt or app.recorded
+            or _to_move(app, moving)
         ]
         try:
             mode = apply_mode(run.device, work.mode)
@@ -627,6 +641,7 @@ class SettingsStep:
             return [Outcome(False, f"{key}: {exc}")], _lost(run.device)
         if now.first_install_time != run.state.settings_first_install(key):
             run.state.forget_settings(key)  # reinstalled: what was listed for it is listed again
+        run.state.keep_options(key, now.in_effect, now.first_install_time)  # one you took out of the config is new when it's put back
         outcomes = [Outcome(False, problem) for problem in now.problems]
         if now.waits:
             outcomes.append(Outcome(True, now.waits, pending=True))
@@ -731,6 +746,10 @@ class SettingsStep:
                 if path in planned.adopt:
                     run.state.record_preset(key, path, written, work.first_install_time)
                     outcomes.append(Outcome(True, f"{key}: {shown} is on record as reap's"))
+            for path, (shown, values) in now.recorded.items():  # as the config wants them already, by the time apply looked
+                if path in planned.recorded or any(file.path == path for file in planned.files):
+                    run.state.record_options(key, path, values, work.first_install_time)
+                    outcomes.append(Outcome(True, f"{key}: {_options(values)} of {shown} on record"))
         return outcomes, lost
 
     def _await_unpack(
@@ -797,9 +816,12 @@ class SettingsStep:
         original = workspace.device_dir(run.facts.serial) / "originals" / work.package / file.path.lstrip("/")
         record = (work.key, file.path, file.whole.decode("utf-8"), work.first_install_time) if file.whole is not None else None
 
-        def writing() -> None:  # a preset's write that stops part way leaves one that is still reap's
+        def writing() -> None:  # a write that stops part way leaves a preset that is still reap's, or options that may be
             if record is not None:
                 run.state.begin_preset(*record)
+            if file.options is not None:
+                changes = {change.key[0]: (file.old.get(change.key), change.value) for change in file.changes}
+                run.state.begin_options(work.key, file.path, changes, work.first_install_time, made=file.created)
 
         try:
             differs = rewrite(run.device, file, self.apps.stored(work.key).facts, original, workspace.var / "tmp", writing)
@@ -810,5 +832,7 @@ class SettingsStep:
         if record is not None:  # a shader preset: on record as reap's, so a later change to its look reaches it
             run.state.record_preset(*record)
             return Outcome(True, f"{work.key}: wrote {file.shown}")
+        if file.options is not None:
+            run.state.record_options(work.key, file.path, file.options.records, work.first_install_time, made=file.created)
         count = len(file.changes)
         return Outcome(True, f"{work.key}: wrote {count} key{'' if count == 1 else 's'} in {file.shown}")
diff --git a/tests/test_settings_options.py b/tests/test_settings_options.py
new file mode 100644
index 0000000..c974dae
--- /dev/null
+++ b/tests/test_settings_options.py
@@ -0,0 +1,535 @@
+"""A core's own options in RetroArch's options files, through the settings step (docs/topics/writing.md#retroarchs-core-options-
+files): a made-up Nova with RetroArch set up, the shipped scan and mapping, and the shipped cores' options."""
+
+import json
+from dataclasses import replace
+
+import pytest
+
+from reap.appdata import Apps
+from reap.errors import DeviceError
+from reap.settings.options import _decide
+from reap.settings.step import SettingsStep
+from tests.test_settings_step import (
+    CFG, CFG_PATH, INSTALLED, READ, RETROARCH, STORAGE, WRITE, bench, install, nova_device, original_of, planned,
+)
+
+APPS = Apps()  # one load of the shipped facts for the file
+CONFIG = f"{STORAGE}/RetroArch/config"
+GAMBATTE = f"{CONFIG}/Gambatte/Gambatte.opt"
+GENESIS, GAME_GEAR = f"{CONFIG}/Genesis Plus GX/Genesis Plus GX.opt", f"{CONFIG}/Genesis Plus GX/gamegear.opt"
+ONE_FILE = f"{STORAGE}/Android/data/{RETROARCH}/files/retroarch-core-options.cfg"
+COLOR, PALETTE, FILTER, SPRITES = (
+    "gambatte_gb_colorization", "gambatte_gb_internal_palette", "genesis_plus_gx_lcd_filter", "genesis_plus_gx_no_sprite_limit",
+)
+NONE = "system_set: none\nsettings: {folders: {roms: ROMs, saves: none, states: none}}\n"
+GB = NONE + "systems: {nintendo_game_boy: {enabled: true}}\n"
+SEGA = "sega_genesis: {enabled: true}"
+LATER = "retroarch: its own files aren't there yet; its per-core and per-system files follow on a later run"
+
+
+def gambatte(palette="GB - Pocket"):
+    return GB + f"cores: {{gambatte: {{options: {{{COLOR}: internal, {PALETTE}: {palette}}}}}}}\n"
+
+
+def genesis(own=f"{FILTER}: enabled", core=""):
+    """The Game Gear and the Genesis on one core, with options for the Game Gear (`own`) and for the core."""
+    cores = f"cores: {{genesis_plus_gx: {{options: {{{core}}}}}}}\n" if core else ""
+    return NONE + f"systems: {{{SEGA}, sega_game_gear: {{enabled: true, options: {{{own}}}}}}}\n" + cores
+
+
+def opt(**values):
+    return "".join(f'{name} = "{value}"\n' for name, value in sorted(values.items())).encode()
+
+
+def handheld(tmp_path, config, files=None, cfg=b"", dev=None):
+    """RetroArch installed and set up, with `files` on the device and `cfg` added to its retroarch.cfg."""
+    if dev is None:
+        dev = nova_device()
+        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
+        dev.remote_files[CFG_PATH] = CFG + cfg
+    dev.remote_files.update(files or {})
+    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config=config, step=SettingsStep(apps=APPS))
+
+
+def again(b, config, files=None):
+    """The same device and state, with another config or other files."""
+    return handheld(b.ws.root, config, files, dev=b.dev)
+
+
+def lines(plan):
+    """The plan's lines for options files, their columns closed up."""
+    return [" ".join(line.split()) for line in plan.lines if ".opt" in line]
+
+
+def notes(plan):
+    return [note for note in plan.notes if "option" in note or ".opt" in note]
+
+
+def apply(b):
+    plan = plan_of(b)
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    b.run.state.save()
+    return plan, [outcome for outcome in outcomes if ".opt" in outcome.message]
+
+
+def plan_of(b):
+    return b.step.plan(b.run, b.earlier)
+
+
+def quiet(b):
+    """A plan that has nothing to say of options."""
+    plan = plan_of(b)
+    return lines(plan) == [] and notes(plan) == [] and not plan.changes and not plan.failed
+
+
+def test_a_cores_options_make_its_file_and_a_second_plan_is_quiet(tmp_path):
+    b = handheld(tmp_path, gambatte())
+    plan, outcomes = apply(b)
+    assert [line for line in plan.lines if ".opt" in line] == [
+        f"  {'set':<16} {'retroarch':<14} {'Gambatte/Gambatte.opt (new)':<24} {COLOR:<30} (absent) -> 'internal'",
+        f"  {'set':<16} {'retroarch':<14} {'Gambatte/Gambatte.opt (new)':<24} {PALETTE:<30} (absent) -> 'GB - Pocket'",
+    ]
+    assert [(each.ok, each.message) for each in outcomes] == [(True, "retroarch: wrote 2 keys in Gambatte/Gambatte.opt")]
+    assert b.dev.remote_files[GAMBATTE] == opt(**{COLOR: "internal", PALETTE: "GB - Pocket"})
+    assert f"mkdir -p '{CONFIG}/Gambatte'" in b.dev.commands or f"mkdir -p {CONFIG}/Gambatte" in b.dev.commands
+    b = again(b, gambatte())
+    assert quiet(b)
+    b.dev.remote_files[GAMBATTE] += opt(gambatte_audio_resampler="sinc")  # RetroArch wrote every option as the core closed
+    assert quiet(again(b, gambatte()))
+
+
+def test_a_file_that_is_there_has_only_the_named_options_changed(tmp_path):
+    before = b'# mine\r\ngambatte_audio_resampler = "cc"\r\n' + COLOR.encode() + b' = "auto"\r\n'
+    b = handheld(tmp_path, gambatte(), {GAMBATTE: before})
+    plan, _outcomes = apply(b)
+    assert lines(plan)[0].endswith(f"Gambatte/Gambatte.opt {COLOR} 'auto' -> 'internal'")  # nothing on record: yours goes in
+    assert b.dev.remote_files[GAMBATTE] == before.replace(b'"auto"', b'"internal"') + f'{PALETTE} = "GB - Pocket"\r\n'.encode()
+    assert original_of(b, RETROARCH, GAMBATTE).read_bytes() == before
+    assert "writing settings closes retroarch" in "".join(plan.lines)
+
+
+def test_an_option_with_a_hyphen_is_read_and_changed_in_place(tmp_path):
+    path, name = f"{CONFIG}/Mupen64Plus-Next/Mupen64Plus-Next.opt", "mupen64plus-43screensize"
+    config = NONE + f"systems: {{nintendo_64: {{enabled: true}}}}\ncores: {{mupen64plus_next: {{options: {{{name}: 960x720}}}}}}\n"
+    b = handheld(tmp_path, config, {path: opt(**{name: "640x480"})})
+    assert lines(apply(b)[0]) == [f"set retroarch Mupen64Plus-Next/Mupen64Plus-Next.opt {name} '640x480' -> '960x720'"]
+    assert b.dev.remote_files[path] == opt(**{name: "960x720"}) and quiet(again(b, config))
+
+
+def test_a_wanted_default_makes_no_file_and_is_put_on_record_once(tmp_path):
+    config = GB + f"cores: {{gambatte: {{options: {{{COLOR}: disabled}}}}}}\n"
+    b = handheld(tmp_path, config)
+    plan, outcomes = apply(b)
+    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt: 1 option is as your config gives it already; reap records it"]
+    assert plan.changes and [each.message for each in outcomes] == ["retroarch: 1 option of Gambatte/Gambatte.opt on record"]
+    assert GAMBATTE not in b.dev.remote_files and quiet(again(b, config))
+    b = again(b, config, {GAMBATTE: opt(**{COLOR: "auto"})})  # then chosen in RetroArch's menu
+    assert lines(plan_of(b)) == [] and "was changed on the device ('auto'" in notes(plan_of(b))[0]
+
+
+def test_a_config_with_no_options_has_no_options_file_read(tmp_path):
+    b = handheld(tmp_path, GB, {GAMBATTE: opt(**{COLOR: "auto"})})
+    apply(b)
+    assert not any(path.endswith(".opt") for path in b.dev.reads) and b.run.state.data["options"] == {}
+
+
+# When the device and the config disagree
+
+@pytest.mark.parametrize("held, wanted, typed, record, verdict", [
+    # a value you typed for that file
+    ("b", "b", True, None, "right"), (None, "d", True, None, "right"),
+    ("a", "b", True, None, "write"), (None, "b", True, None, "write"),
+    ("a", "b", True, "c", "write"), ("c", "b", True, "c", "write"),
+    ("a", "b", True, "b", "leave"), ("d", "b", True, "b", "leave"), (None, "b", True, "b", "leave"),
+    # a value nobody typed for it
+    ("b", "b", False, None, "right"),
+    (None, "b", False, None, "write"), ("d", "b", False, None, "write"),
+    ("c", "b", False, "c", "write"),
+    ("a", "b", False, None, "leave"), ("a", "b", False, "c", "leave"), ("a", "b", False, "b", "leave"), ("d", "b", False, "b", "leave"),
+])
+def test_the_two_tables(held, wanted, typed, record, verdict):
+    assert _decide(held, "d", wanted, typed, record) == verdict
+
+
+def test_an_option_changed_on_the_device_is_left_until_the_config_changes(tmp_path):
+    b = handheld(tmp_path, gambatte())
+    apply(b)
+    on_device = opt(**{COLOR: "internal", PALETTE: "GB - Light"})
+    b = again(b, gambatte(), {GAMBATTE: on_device})
+    note = (f"retroarch: Gambatte/Gambatte.opt {PALETTE} was changed on the device ('GB - Light'; your config gives 'GB - Pocket');"
+            " reap leaves it")
+    for _run in range(2):  # on every run, and nothing is written
+        plan, outcomes = apply(b)
+        assert (lines(plan), notes(plan), outcomes, plan.changes) == ([], [note], [], False)
+    assert b.dev.remote_files[GAMBATTE] == on_device
+    b = again(b, gambatte("GB - DMG"))  # the config changed: its value is written, over the device's
+    plan, _outcomes = apply(b)
+    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - Light' -> 'GB - DMG'"] and notes(plan) == []
+    assert quiet(again(b, gambatte("GB - DMG")))
+
+
+def test_an_option_back_at_its_default_is_left_with_the_two_reasons(tmp_path):
+    b = handheld(tmp_path, gambatte())
+    apply(b)
+    b = again(b, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
+    assert notes(plan_of(b)) == [
+        f"retroarch: Gambatte/Gambatte.opt {PALETTE} is back at its default ('GB - DMG'; your config gives 'GB - Pocket'): set on the"
+        " device, or the installed core doesn't take 'GB - Pocket'; reap leaves it"
+    ]
+
+
+def test_the_devices_value_written_in_the_config_ends_the_note_and_is_on_record(tmp_path):
+    b = handheld(tmp_path, gambatte())
+    apply(b)
+    b = again(b, gambatte("GB - Light"), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - Light"})})
+    plan, _outcomes = apply(b)
+    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt: 1 option is as your config gives it already; reap records it"]
+    assert notes(plan) == [] and quiet(again(b, gambatte("GB - Light")))
+    b = again(b, gambatte("GB - Light"), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
+    assert lines(plan_of(b)) == []  # changed again after: left
+
+
+def test_a_reinstalled_app_has_no_record(tmp_path):
+    b = handheld(tmp_path, gambatte())
+    apply(b)
+    install(b.dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE), first_install="2026-12-26 09:00:00")
+    b = again(b, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - Light"})})
+    plan, _outcomes = apply(b)
+    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - Light' -> 'GB - Pocket'"]
+    record = json.loads((b.ws.device_dir("NOVA0001") / "state.json").read_text())["options"]["retroarch"]
+    assert record["first_install_time"] == "2026-12-26 09:00:00" != INSTALLED
+    assert record["files"][GAMBATTE]["values"] == {COLOR: "internal", PALETTE: "GB - Pocket"}
+
+
+def test_a_file_you_removed_is_made_again(tmp_path):
+    b = handheld(tmp_path, gambatte())
+    apply(b)
+    del b.dev.remote_files[GAMBATTE]
+    assert len(lines(plan_of(again(b, gambatte())))) == 2
+
+
+def test_a_write_cut_off_before_it_was_read_back_isnt_repeated_over_a_change(tmp_path):
+    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "auto", PALETTE: "GB - DMG"})})
+
+    def lost(command):
+        raise DeviceError("no device")
+
+    b.dev.on(f"rm -f {GAMBATTE}", lost)  # the copy landed, and then adb lost the device
+    _plan, (outcome,) = apply(b)
+    assert not outcome.ok and b"GB - Pocket" in b.dev.remote_files[GAMBATTE]
+    b.dev._handlers = [each for each in b.dev._handlers if not each[0].startswith("rm -f ")]
+    landed = b.dev.remote_files[GAMBATTE]
+    assert [line.split()[0] for line in lines(plan_of(again(b, gambatte())))] == ["record"]
+    b = again(b, gambatte(), {GAMBATTE: landed.replace(b"GB - Pocket", b"GB - Light")})
+    assert not any(PALETTE in line for line in lines(plan_of(b))) and "was changed on the device ('GB - Light'" in notes(plan_of(b))[0]
+    b = again(b, gambatte(), {GAMBATTE: opt(**{COLOR: "auto", PALETTE: "GB - DMG"})})  # or it never landed: written
+    assert len(lines(plan_of(b))) == 2
+
+
+def built_in(b):
+    b.run.resolved = replace(b.run.resolved, yours=frozenset())
+    return plan_of(b)
+
+
+def test_a_built_in_value_goes_over_the_default_and_never_over_a_choice(tmp_path):
+    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "disabled", PALETTE: "GB - Light"})})
+    plan = built_in(b)
+    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {COLOR} 'disabled' -> 'internal'"]
+    assert notes(plan) == [f"retroarch: Gambatte/Gambatte.opt {PALETTE} is 'GB - Light' on the device (the built-in value is"
+                           " 'GB - Pocket'); reap leaves it"]
+
+
+def test_a_built_in_value_that_goes_and_comes_back_as_another_is_still_reaps(tmp_path):
+    def run_with(b, value):
+        b = again(b, genesis(core=f"genesis_plus_gx_overscan: {value}, {SPRITES}: enabled" if value else f"{SPRITES}: enabled", own=""))
+        b.run.resolved = replace(b.run.resolved, yours=frozenset())
+        plan = plan_of(b)
+        b.step.apply(b.run, plan, b.earlier)
+        b.run.state.save()
+        return b, plan
+
+    b, _plan = run_with(handheld(tmp_path, NONE), "full")
+    b.dev.remote_files[CFG_PATH] = CFG  # something else to write, so that the next apply looks at RetroArch at all
+    b, _plan = run_with(b, None)
+    b, plan = run_with(b, "top/bottom")
+    assert lines(plan) == ["set retroarch Genesis Plus GX/Genesis Plus GX.opt genesis_plus_gx_overscan 'full' -> 'top/bottom'"]
+    assert notes(plan) == []
+
+
+# A system's file
+
+def test_a_new_systems_file_starts_as_its_cores_on_the_device(tmp_path):
+    core = opt(**{FILTER: "disabled", SPRITES: "enabled", "someone_elses": "1"})
+    b = handheld(tmp_path, genesis(), {GENESIS: core})
+    plan, _outcomes = apply(b)
+    assert lines(plan) == [
+        f"set retroarch Genesis Plus GX/gamegear.opt (new) {FILTER} 'disabled' -> 'enabled' (starts as Genesis Plus GX.opt; for the"
+        " games directly in ROMs/gamegear)"
+    ]
+    assert b.dev.remote_files[GAME_GEAR] == core.replace(b'filter = "disabled"', b'filter = "enabled"')
+    assert b.dev.remote_files[GENESIS] == core and quiet(again(b, genesis()))
+    b.dev.remote_files[GENESIS] = opt(**{FILTER: "disabled", SPRITES: "disabled"})  # it is on its own from here
+    assert quiet(again(b, genesis()))
+
+
+def test_a_new_systems_file_holds_its_cores_options_too(tmp_path):  # with no file for the core yet: made in the same run
+    config = genesis(core=f"{SPRITES}: enabled")
+    b = handheld(tmp_path, config)
+    plan, _outcomes = apply(b)
+    assert [line.split(".opt ")[1].split(" (starts")[0] for line in lines(plan)] == [
+        f"(new) {SPRITES} (absent) -> 'enabled'", f"(new) {FILTER} (absent) -> 'enabled'", f"(new) {SPRITES} (absent) -> 'enabled'",
+    ]
+    assert b.dev.remote_files[GENESIS] == opt(**{SPRITES: "enabled"})
+    assert b.dev.remote_files[GAME_GEAR] == f'{SPRITES} = "enabled"\n{FILTER} = "enabled"\n'.encode()
+    assert quiet(again(b, config))
+    b = again(b, genesis(core=f"{SPRITES}: disabled"))  # the core's option in the config still reaches both
+    assert [line.split()[2:] for line in lines(plan_of(b))] == [
+        f"Genesis Plus GX/Genesis Plus GX.opt {SPRITES} 'enabled' -> 'disabled'".split(),
+        f"Genesis Plus GX/gamegear.opt {SPRITES} 'enabled' -> 'disabled'".split(),
+    ]
+
+
+def test_what_was_left_in_the_cores_file_is_left_in_a_new_systems_file(tmp_path):
+    core = genesis(own="", core=f"{SPRITES}: enabled")
+    b = handheld(tmp_path, core)
+    apply(b)
+    config = genesis(core=f"{SPRITES}: enabled")
+    b = again(b, core, {GENESIS: opt(**{SPRITES: "disabled"})})
+    assert GAME_GEAR not in b.dev.remote_files and lines(plan_of(b)) == []  # the Game Gear wants what the core wants
+    b = again(b, config)
+    plan, _outcomes = apply(b)
+    assert [line.split(" (starts")[0] for line in lines(plan)] == [
+        f"set retroarch Genesis Plus GX/gamegear.opt (new) {FILTER} (absent) -> 'enabled'"
+    ]
+    assert b.dev.remote_files[GAME_GEAR] == opt(**{SPRITES: "disabled"}) + opt(**{FILTER: "enabled"})
+    b = again(b, config)
+    assert lines(plan_of(b)) == []  # and stays left, in both
+    assert len([note for note in notes(plan_of(b)) if "back at its default" in note]) == 2
+
+
+@pytest.mark.parametrize("more", ["", f", {SPRITES}: enabled"])
+@pytest.mark.parametrize("before", [None, "enabled"])
+def test_a_systems_own_value_holds_while_its_cores_changes_in_the_same_run(tmp_path, before, more):
+    """The Game Gear's is the core's default, or what its file has now; the core's own is another from this run on."""
+    own, core = ("disabled", "enabled") if before is None else ("enabled", "disabled")
+    config = genesis(own=f"{FILTER}: {own}{more}", core=f"{FILTER}: {core}")
+    b = handheld(tmp_path, config, {GENESIS: opt(**{FILTER: before})} if before else None)
+    plan, _outcomes = apply(b)
+    assert f"Genesis Plus GX/gamegear.opt (new) {FILTER} '{core}' -> '{own}'" in lines(plan)[1]
+    assert opt(**{FILTER: own}).strip() in b.dev.remote_files[GAME_GEAR] and opt(**{FILTER: core}) == b.dev.remote_files[GENESIS]
+    assert quiet(again(b, config))
+
+
+def test_a_systems_value_on_record_is_left_once_its_cores_file_is_changed_on_the_device(tmp_path):
+    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{FILTER: "enabled"})})
+    assert lines(apply(b)[0]) == ["record retroarch Genesis Plus GX/gamegear.opt: 1 option is as your config gives it already; reap records it"]
+    b = again(b, genesis(), {GENESIS: opt(**{FILTER: "disabled"})})  # in the menu, in a game on this core
+    plan, _outcomes = apply(b)
+    assert lines(plan) == [] and len(notes(plan)) == 1 and GAME_GEAR not in b.dev.remote_files
+    assert notes(plan)[0].startswith(f"retroarch: Genesis Plus GX/Genesis Plus GX.opt {FILTER} is back at its default ('disabled'")
+    b = again(b, genesis(core=f"{FILTER}: disabled"))  # and once your config is what changes the core's, the system's own is written
+    assert any("gamegear.opt (new)" in line for line in lines(plan_of(b)))
+
+
+def test_an_option_taken_out_of_the_config_is_new_when_it_is_put_back(tmp_path):  # the device never touched
+    b = handheld(tmp_path, genesis(core=f"{FILTER}: enabled"))
+    apply(b)  # the Game Gear's is right with no file, and on record
+    b = again(b, genesis(own="", core=f"{FILTER}: disabled"))
+    apply(b)
+    b = again(b, genesis())
+    plan, _outcomes = apply(b)
+    assert lines(plan)[0].startswith(f"set retroarch Genesis Plus GX/gamegear.opt (new) {FILTER} 'disabled' -> 'enabled'") and notes(plan) == []
+    assert quiet(again(b, genesis()))
+
+
+def test_a_cores_option_counts_as_typed_in_a_systems_file_reap_made(tmp_path):
+    b = handheld(tmp_path, genesis())
+    apply(b)
+    b = again(b, genesis(core=f"{SPRITES}: enabled, genesis_plus_gx_overscan: full"),
+              {GAME_GEAR: opt(**{FILTER: "enabled", "genesis_plus_gx_overscan": "top/bottom"})})
+    assert "set retroarch Genesis Plus GX/gamegear.opt genesis_plus_gx_overscan 'top/bottom' -> 'full'" in lines(plan_of(b))
+
+
+def test_a_system_that_wants_what_its_core_gives_gets_no_file(tmp_path):
+    config = genesis(core=f"{FILTER}: enabled")
+    b = handheld(tmp_path, config)
+    plan, _outcomes = apply(b)
+    assert [line for line in lines(plan) if line.startswith("set")] == [
+        f"set retroarch Genesis Plus GX/Genesis Plus GX.opt (new) {FILTER} (absent) -> 'enabled'"
+    ]
+    assert GAME_GEAR not in b.dev.remote_files and quiet(again(b, config))
+
+
+def test_a_systems_file_from_before_reap_keeps_what_was_chosen_there(tmp_path):
+    config = genesis(own="", core=f"{SPRITES}: enabled, {FILTER}: enabled, genesis_plus_gx_overscan: full")
+    b = handheld(tmp_path, config, {GAME_GEAR: opt(**{SPRITES: "disabled", "genesis_plus_gx_overscan": "top/bottom"})})
+    plan, _outcomes = apply(b)
+    theirs = [line for line in lines(plan) if "gamegear" in line]
+    assert theirs == [f"set retroarch Genesis Plus GX/gamegear.opt {SPRITES} 'disabled' -> 'enabled'",
+                      f"set retroarch Genesis Plus GX/gamegear.opt {FILTER} (absent) -> 'enabled'"]
+    left = ("retroarch: Genesis Plus GX/gamegear.opt genesis_plus_gx_overscan is 'top/bottom' on the device"
+            " (cores.genesis_plus_gx.options gives 'full'); reap leaves it")
+    assert notes(plan) == [left] and notes(plan_of(again(b, config))) == [left]
+    named = genesis(own="genesis_plus_gx_overscan: full", core=f"{SPRITES}: enabled, {FILTER}: enabled")
+    b = again(b, named)  # named for the system: yours goes in
+    assert lines(plan_of(b)) == ["set retroarch Genesis Plus GX/gamegear.opt genesis_plus_gx_overscan 'top/bottom' -> 'full'"]
+
+
+def test_a_built_in_value_for_a_system_makes_no_file_over_a_choice_in_its_cores(tmp_path):
+    overscan = genesis(own="genesis_plus_gx_overscan: full")
+    plan = built_in(handheld(tmp_path, overscan, {GENESIS: opt(genesis_plus_gx_overscan="top/bottom")}))
+    assert lines(plan) == [] and len(notes(plan)) == 1 and "is 'top/bottom' on the device (the built-in value is 'full')" in notes(plan)[0]
+
+
+def test_a_built_in_value_left_in_the_cores_file_is_left_in_a_new_systems(tmp_path, monkeypatch):
+    core = f"{SPRITES}: enabled"
+    ours = ("cores", "genesis_plus_gx", "options", SPRITES)
+
+    def with_built_in(b):  # the core's option built in, the Game Gear's yours
+        b.run.resolved = replace(b.run.resolved, yours=b.run.resolved.yours - {ours})
+        return b
+
+    b = with_built_in(handheld(tmp_path, genesis(own="", core=core)))
+    apply(b)
+    b = with_built_in(again(b, genesis(core=core), {GENESIS: opt(**{SPRITES: "disabled"})}))
+    apply(b)
+    assert opt(**{SPRITES: "disabled"}) in b.dev.remote_files[GAME_GEAR]
+    assert lines(plan_of(with_built_in(again(b, genesis(core=core))))) == []
+
+
+def test_a_system_whose_folder_is_its_cores_name_has_one_file(tmp_path):  # PokeMini's folder is pokemini
+    config = (NONE + "systems: {nintendo_pokemon_mini: {enabled: true, options: {pokemini_lcdfilter: scanline}}}\n"
+              "cores: {pokemini: {options: {pokemini_lcdmode: 2shades}}}\n")
+    b = handheld(tmp_path, config)
+    apply(b)
+    assert [path for path in b.dev.remote_files if path.endswith(".opt")] == [f"{CONFIG}/PokeMini/PokeMini.opt"]
+    assert b.dev.remote_files[f"{CONFIG}/PokeMini/PokeMini.opt"].count(b"\n") == 2 and quiet(again(b, config))
+
+
+# RetroArch's one file for every core, and its two switches
+
+def test_a_new_cores_file_starts_from_the_one_file_for_every_core(tmp_path):
+    one = opt(**{COLOR: "auto", "gambatte_audio_resampler": "cc", "snes9x_region": "pal"})
+    b = handheld(tmp_path, gambatte(), {ONE_FILE: one})
+    plan, _outcomes = apply(b)
+    assert lines(plan) == [
+        f"set retroarch Gambatte/Gambatte.opt (new) {COLOR} 'auto' -> 'internal' (starts from retroarch-core-options.cfg)",
+        f"set retroarch Gambatte/Gambatte.opt (new) {PALETTE} (absent) -> 'GB - Pocket'",
+    ]
+    assert b.dev.remote_files[GAMBATTE] == opt(gambatte_audio_resampler="cc", **{COLOR: "internal"}) + opt(**{PALETTE: "GB - Pocket"})
+    assert b.dev.remote_files[ONE_FILE] == one and quiet(again(b, gambatte()))
+
+
+def test_with_one_file_for_every_core_nothing_is_written_and_one_note_says_so(tmp_path):
+    b = handheld(tmp_path, genesis(core=f"{SPRITES}: enabled"), cfg=b'global_core_options = "true"\n')
+    plan = plan_of(b)
+    assert lines(plan) == [] and notes(plan) == [
+        "retroarch: global_core_options is true, so the options for genesis_plus_gx and sega_game_gear aren't written: reap doesn't"
+        " write the one file that then holds every core's"
+    ]
+
+
+def test_one_file_for_every_core_is_no_news_to_a_config_with_no_options(tmp_path):
+    assert notes(plan_of(handheld(tmp_path, GB, cfg=b'global_core_options = "true"\n'))) == []
+
+
+@pytest.mark.parametrize("key, held, raw, files", [
+    ("global_core_options", "true", "false", [GENESIS, GAME_GEAR]), ("global_core_options", "false", "true", []),
+    ("game_specific_options", "false", "true", [GENESIS, GAME_GEAR]), ("game_specific_options", "true", "false", [GENESIS]),
+])
+def test_a_switch_your_config_changes_counts_in_the_run_that_writes_it(tmp_path, key, held, raw, files):
+    config = genesis(core=f"{SPRITES}: enabled") + f"apps: {{retroarch: {{raw: {{retroarch.cfg: {{{key}: {raw}}}}}}}}}\n"
+    b = handheld(tmp_path, config, cfg=f'{key} = "{held}"\n'.encode())
+    apply(b)
+    assert sorted(path for path in b.dev.remote_files if path.endswith(".opt")) == sorted(files)
+    assert lines(plan_of(again(b, config))) == []
+
+
+def test_with_folder_files_off_only_the_cores_is_written(tmp_path):
+    off = b'game_specific_options = "false"\n'
+    b = handheld(tmp_path, genesis(core=f"{SPRITES}: enabled"), {GAME_GEAR: opt(**{FILTER: "disabled"})}, cfg=off)
+    plan, _outcomes = apply(b)
+    assert lines(plan) == [f"set retroarch Genesis Plus GX/Genesis Plus GX.opt (new) {SPRITES} (absent) -> 'enabled'"]
+    assert notes(plan) == ["retroarch: game_specific_options is false, so sega_game_gear can't have options of its own: the core's apply"]
+    assert b.dev.remote_files[GAME_GEAR] == opt(**{FILTER: "disabled"})
+    b = handheld(tmp_path / "same", genesis(own=f"{SPRITES}: enabled", core=f"{SPRITES}: enabled"), cfg=off)
+    assert notes(plan_of(b)) == []  # the Game Gear wants what the core's file gives it
+
+
+# What else plan says
+
+def test_an_open_option_is_written_as_typed_and_noted_by_the_plan_that_writes_it(tmp_path):
+    config = NONE + "systems: {snk_neo_geo_cd: {enabled: true}}\ncores: {neocd: {options: {neocd_bios: My own BIOS}}}\n"
+    b = handheld(tmp_path, config)
+    plan, _outcomes = apply(b)
+    assert lines(plan) == ["set retroarch NeoCD/NeoCD.opt (new) neocd_bios (absent) -> 'My own BIOS'"]
+    assert notes(plan) == [
+        "retroarch: NeoCD/NeoCD.opt neocd_bios: reap can't check this value; the core makes its list when it runs"
+    ]
+    assert b.dev.remote_files[f"{CONFIG}/NeoCD/NeoCD.opt"] == opt(neocd_bios="My own BIOS") and quiet(again(b, config))
+    b = again(b, config, {f"{CONFIG}/NeoCD/NeoCD.opt": opt(neocd_region="USA")})  # its line gone, and the core gives no default
+    assert "neocd_bios was changed on the device (no line for it; your config gives 'My own BIOS')" in notes(plan_of(b))[0]
+
+
+def test_a_file_made_in_the_apps_own_storage_is_said_not_to_keep_what_its_menu_changes(tmp_path):
+    b = handheld(tmp_path, gambatte(), cfg=f'rgui_config_directory = "{STORAGE}/Android/data/{RETROARCH}/files/config"\n'.encode())
+    said = ("retroarch: Gambatte/Gambatte.opt will be in retroarch's own folder under Android/data, where it can't save over a file reap"
+            " makes: an option you change in its menu won't last there")
+    plan, _outcomes = apply(b)
+    assert notes(plan) == [said] and quiet(again(b, gambatte()))
+
+
+def test_another_options_file_in_the_cores_folder_is_noted_where_reap_wants_options(tmp_path):
+    files = {f"{CONFIG}/Gambatte/Tetris.opt": b"", f"{CONFIG}/Gambatte/gbc.opt": b"", f"{CONFIG}/Gambatte/Tetris.cfg": b"",
+             f"{CONFIG}/Snes9x/Chrono Trigger.opt": b""}
+    snes = NONE + "systems: {nintendo_game_boy: {enabled: true}, nintendo_snes: {enabled: true}}\n"
+    said = [f"retroarch: {CONFIG}/Gambatte/{name}.opt is the options file for the games it covers; reap leaves it" for name in ("Tetris", "gbc")]
+    b = handheld(tmp_path, snes + gambatte().removeprefix(GB), files)
+    assert notes(plan_of(b)) == said  # the Game Boy Color isn't enabled
+    assert notes(plan_of(handheld(tmp_path / "none", snes, files))) == []
+
+
+def test_before_retroarch_has_made_its_files_options_wait_with_one_note(tmp_path):
+    b = handheld(tmp_path, gambatte())
+    del b.dev.remote_files[CFG_PATH]
+    plan = plan_of(b)
+    assert lines(plan) == [] and plan.notes.count(LATER) == 1
+    plain = "systems: {sega_master_system: {enabled: true}}\nsettings: {display: {integer_scale: false}}\n"  # nothing else that waits
+    b = handheld(tmp_path / "default", f"system_set: none\n{plain}cores: {{genesis_plus_gx: {{options: {{{FILTER}: disabled}}}}}}\n")
+    del b.dev.remote_files[CFG_PATH]
+    assert LATER not in plan_of(b).notes  # the core starts there anyway
+
+
+@pytest.mark.parametrize("broken, left", [(GENESIS, []), (GAME_GEAR, [GENESIS]), (ONE_FILE, [])])
+def test_a_file_that_cannot_be_read_is_its_own_problem_and_never_replaced(tmp_path, broken, left):
+    b = handheld(tmp_path, genesis(core=f"{SPRITES}: enabled"))
+    b.dev.remote_dirs.add(broken)  # there, but reading it fails
+    plan, _outcomes = apply(b)
+    (problem,) = plan.problems
+    assert f"is at {broken}, but reap can't read it" in problem
+    assert [path for path in b.dev.remote_files if path.endswith(".opt")] == left  # nor is a system's made from what isn't known
+
+
+def test_apply_starts_a_systems_file_from_the_cores_as_closing_retroarch_left_it(tmp_path):
+    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{SPRITES: "disabled"})})
+    plan = plan_of(b)
+
+    def closed(_command):
+        b.dev.remote_files[GENESIS] = opt(**{SPRITES: "enabled"})
+        return ""
+
+    b.dev.on(f"am force-stop {RETROARCH}", closed)
+    b.step.apply(b.run, plan, b.earlier)
+    assert b.dev.remote_files[GAME_GEAR] == opt(**{SPRITES: "enabled"}) + opt(**{FILTER: "enabled"})
+
+
+def test_a_write_the_device_refuses_is_listed_again(tmp_path):
+    b = handheld(tmp_path, gambatte())
+
+    def refuse(command):
+        raise DeviceError("cp: denied")
+
+    b.dev.on(f"cp {GAMBATTE}", refuse)
+    _plan, (outcome,) = apply(b)
+    assert not outcome.ok and len(lines(plan_of(again(b, gambatte())))) == 2
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 29d8c7a..1105082 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -158,28 +158,15 @@ def test_plan_lists_the_mode_each_hotkey_the_face_binds_and_the_saves_key(nova):
     assert plan.lines[-1] == "  warning          writing settings closes retroarch: save any game in progress first"
 
 
-def test_plan_says_core_options_are_not_written_yet_and_which_of_yours_are_unused(tmp_path):
-    ra = [planned(tmp_path, "retroarch", RETROARCH)]
-
-    def option_plan(name, config):
-        dev = nova_device()
-        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
-        dev.remote_files[CFG_PATH] = CFG
-        b = bench(tmp_path / name, dev, ra, config=config)
-        return b, b.step.plan(b.run, b.earlier)
-
-    _bench, without = option_plan("without", SNES)
-    b, plan = option_plan("with", "cores: {snes9x: {options: {snes9x_blargg: rgb}}}\n"
-                                  "systems: {nintendo_snes: {enabled: true, options: {snes9x_region: pal, mgba_frameskip: auto}}}\n")
-    said = [note for note in plan.notes if note not in without.notes]
-    assert said == [
-        "reap doesn't write core options yet, so `apply` does nothing with the ones in your config",
+def test_plan_says_which_core_options_of_yours_are_unused(tmp_path):
+    dev = nova_device()
+    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
+    dev.remote_files[CFG_PATH] = CFG
+    b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)],
+              config="systems: {nintendo_snes: {enabled: true, options: {snes9x_region: pal, mgba_frameskip: auto}}}\n")
+    assert [note for note in b.step.plan(b.run, b.earlier).notes if "unused" in note] == [
         "systems.nintendo_snes.options.mgba_frameskip is unused: it is an option of mgba, and the system runs on snes9x",
     ]
-    assert plan.lines == without.lines  # and lists nothing to write for them
-    for name, config in (("core", "cores: {snes9x: {options: {snes9x_blargg: rgb}}}\n" + SNES),
-                         ("system", "systems: {nintendo_snes: {enabled: true, options: {snes9x_region: pal}}}\n")):
-        assert [note for note in option_plan(name, config)[1].notes if note not in without.notes] == said[:1]  # either map alone
     b.run.resolved = replace(b.run.resolved, yours=frozenset())
     assert not any("is unused" in note for note in b.step.plan(b.run, b.earlier).notes)  # a built-in value's isn't yours to mend
 
````

### Task 4: Seeing it run

- [ ] **Step 1: The suite on both Pythons.** Expected: 3270 passed, 1 skipped, on each.
- [ ] **Step 2: The command line against the tests' simulated device,** with a config that names options for a core and for one system: `plan`, `apply`,
  `plan` again (no line for an option), a game played (every option in the file), an option changed in the file (left, with the note), the config changed
  (written).
- [ ] **Step 3: The records.** `tasks/2026-12-26-core-options-writing.md`, and `tasks/backlog.md`: the lines of pieces 3 and 7 that name piece 4 leave,
  and what this run leaves goes in.

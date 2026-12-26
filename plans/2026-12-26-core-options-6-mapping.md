# Core Options, Piece 6, A Mapping per Core: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. The implementer commits each task on this branch.

**Goal:** `display.resolution_scale` reaches the Nintendo 64, Jaguar and Saturn cores as one of each core's own options, worked out for the screen where it is `auto`.

**Architecture:** A maintainer's file for a core, `data/cores/<core>.yaml`, says which option a setting sets and which choice each value is. `reap.appdata` loads it and checks it
against the core's stored options; `reap-scan cores` checks it against the options just read and says Broken. In the settings step a new module, `reap.settings.mapped`, puts the
options the config names and the ones the settings reach together, most specific first, and hands the result to piece 4's writer, which now knows which values nobody typed. Piece 5's
"why there is no size" becomes "the frame here", scaled where the option holds a mapped scale.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest.

**Spec:** `plans/2026-12-25-core-options-design.md`, sections 4 and 5, "Broken" in "A new release", and row 6 of the piece table. The docs are already written on this branch
(`docs/topics/settings.md`, "A setting that reaches a core's option"; `docs/topics/scanning.md`, "A core's mapping"; `writing.md`, `defaults.md`, `devices.md`, `architecture.md`).

**Status:** run 2026-12-26; the record is `tasks/2026-12-26-core-options-mapping.md`. The blocks below are what Tasks 1 to 3 built (`fba999a`, `b978210`, `6f1f176`). The fixes after them (`c82a1aa`,
`95f1ba0`) changed the source, tests and docs, so for the code read the branch.

**Pre-flight, 2026-12-26,** by a fresh agent on a copy of its own: every patch applied and each task passed the whole suite by itself. Nothing Critical, one Important, four Minor:

- Important, fixed: with `auto`, a target or a ceiling set for one system, a size put back to its default in the core's menu was written again, in a new file for the system. A system's worked-out value now
  goes by what is on record for its core's file.
- Minor, fixed by the same lines: reap's own value for the core was taken for a choice of yours once only a system wanted one, and a second `plan` could list a `record` line. Four sentences in the docs, fixed.
- Kept: an option you named for the Saturn core is said to go before your `auto`, though `auto` gives that core nothing. The design has `plan` name both.

Its random sequences, 13,915 applies on the plan's first code and about 29,800 with the fix, against its own model of the tables and of which file RetroArch reads: nothing left but its model's own simplifications.
Of 93 deliberate breakages 27 went unnoticed; the ones that matter to a user or a maintainer have a test now.

**The backlog lines that touch these files** (`tasks/backlog.md` at `ad29454`), from the pre-flight:

- Settled: 492, 496, 1070. Reworded: 195, 945, 1079.
- Kept, about sizes or options: 317, 413, 438, 454, 507, 523, 1062, 1065, 1067, 1073, 1077, 1081.
- Of the same files, on other matters: 128 to 152, 372, 376, 384, 412, 542, 558 to 602, 784, 794, 797, 896, 944, 987, 989, 1014.

## Global constraints

- Docs hold current facts only. No stored-file `format` number changes. No golden or expected-output test files.
- Nothing in `reap.settings` names an app or a core; which app runs cores comes from the stored scan's places.
- No option gets a built-in value of its own. No handheld.
- A commit message is a subject line only, with no trailers. Never push, merge or rebase.
- Tests need no network. The suite on both Pythons before it is called done: `uv run --isolated --python 3.13 pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`.

## The pieces, for a reader

| piece | what it does |
|---|---|
| `data/cores/<core>.yaml`, `appdata/coremap.py` | the mapping: `option`, `values`, `others`; its check, `core_mapping_problems`; `scales`, the scale each choice is |
| `Apps.core_mapping` | loads one, checked against the stored options; one that doesn't fit is refused |
| `broken`, `gone_from_frames` (`scan/cores.py`) | what the mapping, a built-in value or a frame uses of the core's options and the ones just read don't give |
| `Fit.scales`, `core_fit`, `scaled`, `_of_scales` (`settings/rules.py`) | `resolution_fit` for a core: its 1x size, and the lowest scale it has that reaches the target, under the ceiling |
| `Wanted`, `wanted_options`, `reached` (`settings/mapped.py`) | each option in effect at one level, by the design's four steps, with the two notes |
| `CoreOptions.frame` (`settings/options.py`) | the frame a system's core draws here, scaled where the mapping says how, or why it isn't known |
| `OptionsRecord.untyped` (`state.py`) | the values on record that nobody typed. It was `dropped`, which held only those the config had stopped naming |

## What the design leaves to the code, and how it is settled

- **A number of yours counts as typed at any level,** `settings:` included; what `auto` comes to doesn't, though you typed `auto`.
- **Naming an option writes it even where reap had worked the same value out before.** The record didn't tell the two apart, so the first run after naming it would have left
  the device's value. `untyped` does.
- **An untyped value that is the option's default makes no record.** With one or without, reap decides the same. So an RP5's plan says nothing of the N64 core.
- **A setting that comes to nothing leaves an option named less specifically in effect.**
- **A core's one size** is the frame all its stored systems share, so a core and its systems get one answer from `auto`, but for a target or a ceiling set for a system.
- **An option a frame was read at that has gone** is Broken now, where piece 5 made it a scanner problem. Another default still is one.
- **The note `no key for it`** goes for a setting that reaches one of the enabled systems' cores, and stays where it was set for a core with no mapping or for one of its systems.

## Review Focus

- `_add` and the record in `settings/options.py`: which values go on record as typed, and that a second `plan` lists nothing after any sequence of config changes, device changes and applies.
- `_before` and `wanted_options`: the four steps, with yours over built-in at every one.
- `CoreOptions.frame`: only the mapped option scales the frame; any other option in `at` off its value leaves none.
- Broken: that a scan says it for each of the three uses, and that `accept` stores nothing then.
- Every sentence a user reads in `plan`.

---

### Task 1: A core's mapping, loaded and checked

**Files:** create `src/reap/appdata/coremap.py`, `src/reap/data/cores/{mupen64plus_next,virtualjaguar,yabasanshiro}.yaml`, `tests/test_core_mappings.py`; change
`src/reap/appdata/apps.py`, `src/reap/appdata/__init__.py`.

**Produces:** `CoreMapping(core, settings: dict[str, MappedOption])`; `MappedOption(option, values, others)`; `load_core_mapping(cores_dir, core) -> CoreMapping | None`;
`core_mapping_problems(mapping, options, native, settings) -> list[str]`; `scales(line, setting) -> dict[str, int]`; `Apps.core_mapping(core) -> CoreMapping | None`.

- [ ] Apply the test file first and run it: `uv run --isolated --python 3.13 pytest -q tests/test_core_mappings.py` fails on the import.
- [ ] Apply the rest; the same command passes.
- [ ] The whole suite on both Pythons.
- [ ] Commit: `core options 6: a core's mapping, checked against its stored options`

````diff
diff --git c/src/reap/appdata/__init__.py w/src/reap/appdata/__init__.py
index 9ccb54f..655e632 100644
--- c/src/reap/appdata/__init__.py
+++ w/src/reap/appdata/__init__.py
@@ -7,6 +7,7 @@
 - `folders`: the folder table, data/folders.json;
 - `native`: a native size, a core's for one system or an app's;
 - `cores`: a core's stored facts, data/cores/<core>.scan.json;
+- `coremap`: a core's mapping, data/cores/<core>.yaml, and its check against the core's options and the settings list;
 - `shaders`: an app's shader facts, data/shaders/<app>.json, and a preset as RetroArch loads it;
 - `presets`: a shader preset file on a device, by what RetroArch would load from it;
 - `apps`: Apps, which loads each of an app's files once;
@@ -31,6 +32,7 @@ from reap.appdata.controller import (
     controller_from,
     controller_json,
 )
+from reap.appdata.coremap import CoreMapping, MappedOption, core_mapping_problems, load_core_mapping, scales
 from reap.appdata.cores import CORE_FORMAT, CoreFrame, CoreOption, CoreSource, StoredCore, dump_core, load_core, option_json, save_core
 from reap.appdata.folders import FOLDERS_FORMAT, Folders, dump_folders, load_folders, save_folders
 from reap.appdata.mapping import (
diff --git c/src/reap/appdata/apps.py w/src/reap/appdata/apps.py
index 6c0ac66..1db422d 100644
--- c/src/reap/appdata/apps.py
+++ w/src/reap/appdata/apps.py
@@ -1,11 +1,12 @@
-"""Apps: each app's stored scan and checked mapping, the folder table, the cores' facts and the shader facts, each
-loaded once."""
+"""Apps: each app's stored scan and checked mapping, the folder table, the cores' facts and checked mappings, and the shader
+facts, each loaded once."""
 
 from __future__ import annotations
 
 from pathlib import Path
 
 from reap.appdata.common import data_dir
+from reap.appdata.coremap import CoreMapping, core_mapping_problems, load_core_mapping
 from reap.appdata.cores import StoredCore, load_core
 from reap.appdata.folders import load_folders
 from reap.appdata.mapping import Mapping, check_mapping, load_mapping
@@ -30,6 +31,7 @@ class Apps:
         self._mappings: dict[str, Mapping | None] = {}
         self._folders: dict[str, str] | None = None
         self._cores: dict[str, StoredCore | None] = {}
+        self._core_mappings: dict[str, CoreMapping | None] = {}
         self._pack: object = _UNREAD
 
     @property
@@ -66,6 +68,17 @@ class Apps:
             self._cores[core] = load_core(self.apps_dir.parent / "cores", core) if core in self.cores() else None
         return self._cores[core]
 
+    def core_mapping(self, core: str) -> CoreMapping | None:
+        """A core's mapping, from cores/<core>.yaml beside `apps_dir`; None when it has none. It is checked against the core's stored
+        facts and the settings list when it is loaded; one that fails raises its ConfigError every time it is asked for."""
+        if core not in self._core_mappings:
+            stored = self.core(core)
+            mapping = load_core_mapping(self.apps_dir.parent / "cores", core) if stored is not None else None
+            if mapping is not None and (problems := core_mapping_problems(mapping, stored.options, stored.native, self.settings)):
+                raise ConfigError(f"{core}.yaml:\n  " + "\n  ".join(problems))
+            self._core_mappings[core] = mapping
+        return self._core_mappings[core]
+
     def cores(self) -> list[str]:
         """Every core reap has stored facts of, by its name."""
         return sorted(path.name.removesuffix(".scan.json") for path in (self.apps_dir.parent / "cores").glob("*.scan.json"))
diff --git c/src/reap/appdata/coremap.py w/src/reap/appdata/coremap.py
new file mode 100644
index 0000000..3e201ab
--- /dev/null
+++ w/src/reap/appdata/coremap.py
@@ -0,0 +1,145 @@
+"""A core's mapping, reap/data/cores/<core>.yaml (docs/topics/scanning.md#a-cores-mapping): which of the core's own options one
+of reap's settings sets, and which of the option's choices each of the setting's values is. People edit it. load_core_mapping
+checks its shape, and core_mapping_problems what it names, against the core's options and the settings list."""
+
+from __future__ import annotations
+
+from collections import Counter
+from collections.abc import Mapping
+from dataclasses import dataclass, field
+from pathlib import Path
+from typing import Any
+
+from reap.appdata.common import _record, text
+from reap.appdata.cores import CoreFrame, CoreOption
+from reap.appdata.mapping import _hint, _read_mapping, _values
+from reap.appdata.settings import Setting
+from reap.errors import ConfigError
+
+SCALES = "resolution_fit"  # the rule of a setting whose value multiplies the frame
+
+
+@dataclass(frozen=True)
+class MappedOption:
+    """How one setting reaches the core: `option`, `values`, the option's choice for each of the setting's values the core has, as
+    text, and `others`, its choices that are none of them."""
+
+    option: str
+    values: tuple[tuple[str, str], ...]
+    others: tuple[str, ...] = ()
+
+    def __post_init__(self) -> None:
+        if not isinstance(self.option, str) or not self.option:
+            raise ValueError(f"option is one of the core's options, as text, not {self.option!r}")
+        object.__setattr__(self, "values", _values(self.values))
+        if not isinstance(self.others, (list, tuple)) or not all(isinstance(each, (str, int, float)) for each in self.others):
+            raise ValueError(f"others is a list of the option's choices, not {self.others!r}")
+        object.__setattr__(self, "others", tuple(text(each) for each in self.others))
+
+
+@dataclass(frozen=True)
+class CoreMapping:
+    """A core's mapping: `settings`, a MappedOption by the name of each setting that reaches the core."""
+
+    core: str
+    settings: dict[str, MappedOption] = field(default_factory=dict)
+
+
+def scales(line: MappedOption, setting: Setting) -> dict[str, int]:
+    """The scale each of the option's choices is, by the choice; empty for a setting whose value multiplies no frame."""
+    if SCALES not in dict(setting.derived).values():
+        return {}
+    return {choice: int(scale) for scale, choice in line.values if scale.isdecimal()}
+
+
+def load_core_mapping(cores_dir: Path, core: str) -> CoreMapping | None:
+    """The core's mapping, or None when it has none. Only its shape is checked here."""
+    path = Path(cores_dir) / f"{core}.yaml"
+    if not path.exists():
+        return None
+    _text, data = _read_mapping(path)
+    try:
+        _record(data, "", ("settings",))
+        if not isinstance(data["settings"], dict) or not data["settings"]:
+            raise ValueError("settings must map each setting to the option it reaches")
+        lines = {}
+        for name, line in data["settings"].items():
+            here = f"settings.{name}"
+            _record(line, here, ("option", "values"), ("others",))
+            try:
+                lines[name] = MappedOption(line["option"], line["values"], line.get("others", ()))
+            except ValueError as exc:
+                raise ValueError(f"{here}: {exc}") from exc
+    except ValueError as exc:
+        raise ConfigError(f"{path}: {exc}") from exc
+    return CoreMapping(core, lines)
+
+
+def core_mapping_problems(
+    mapping: CoreMapping, options: Mapping[str, CoreOption] | None, native: Mapping[str, CoreFrame], settings: Mapping[str, Setting],
+) -> list[str]:
+    """What is wrong with what a mapping names: against the core's `options`, None where they aren't read, the frames it draws
+    (`native`) and the settings list."""
+    problems = []
+    taken = Counter(line.option for line in mapping.settings.values())
+    for name, line in mapping.settings.items():
+        here = f"settings.{name}"
+        setting = settings.get(name)
+        if setting is None:
+            problems.append(f"{here}: not a setting{_hint(name, settings)}")
+            continue
+        allowed = _plain_values(setting)
+        if allowed is None:
+            problems.append(f"{here}: only an enum, a bool or a whole number that no rule reads reaches a core's option")
+            continue
+        if unknown := sorted({value for value, _choice in line.values} - set(allowed)):
+            problems.append(f"{here}: values: unknown {', '.join(unknown)}")
+        if taken[line.option] > 1:
+            problems.append(f"{here}: another setting reaches {line.option} too")
+        option = (options or {}).get(line.option)
+        if option is None:
+            problems.append(f"{here}: the core has no option {line.option}{_hint(line.option, options or ())}")
+            continue
+        problems += [f"{here}: {line.option} {problem}" for problem in _choice_problems(line, option)]
+        problems += [f"{here}: {problem}" for problem in _frame_problems(line, option, scales(line, setting), native)]
+    return problems
+
+
+def _plain_values(setting: Setting) -> tuple[str, ...] | None:
+    """Every plain value a setting takes, as text; None for one whose values are no closed list, or that reaches nothing."""
+    if setting.device_wide or setting.input is not None:
+        return None
+    if setting.type == "number" and setting.whole:
+        return tuple(text(number) for number in range(setting.min, setting.max + 1))
+    return {"enum": setting.values, "bool": ("true", "false")}.get(setting.type)
+
+
+def _choice_problems(line: MappedOption, option: CoreOption) -> list[str]:
+    """What is wrong with where the option's choices are placed: each is in `values` or `others`, once, and its default in `values`."""
+    named = Counter([choice for _value, choice in line.values] + list(line.others))
+    choices = [name for name, _label in option.values]
+    problems = []
+    if gone := [choice for choice in named if choice not in choices]:
+        problems.append(f"has no choice {', '.join(gone)}")
+    if twice := [choice for choice, count in named.items() if count > 1]:
+        problems.append(f"has {', '.join(twice)} named twice")
+    if left := [choice for choice in choices if choice not in named]:
+        problems.append(f"has {', '.join(left)} too: say which of the setting's values each is, or put it in others")
+    if option.default not in {choice for _value, choice in line.values}:
+        problems.append(f"starts at {option.default}, which has to be one of values")
+    return problems
+
+
+def _frame_problems(line: MappedOption, option: CoreOption, scale: dict[str, int], native: Mapping[str, CoreFrame]) -> list[str]:
+    """For the setting that multiplies the frame: each size the core has goes by the option, and is whole at 1x."""
+    if option.default not in scale:
+        return []
+    problems = []
+    for system, frame in sorted(native.items()):
+        if frame.native is None:
+            continue
+        if line.option not in frame.at:
+            problems.append(f"the size of {system} doesn't say it was read at {line.option}")
+        elif any(number % scale[option.default] for number in frame.native.size):
+            problems.append(f"the size of {system} is no whole number of pixels at 1x")
+    return problems
diff --git c/src/reap/data/cores/mupen64plus_next.yaml w/src/reap/data/cores/mupen64plus_next.yaml
new file mode 100644
index 0000000..fe54ebd
--- /dev/null
+++ w/src/reap/data/cores/mupen64plus_next.yaml
@@ -0,0 +1,6 @@
+# mupen64plus_next's mapping (docs/topics/scanning.md#a-cores-mapping).
+settings:
+  display.resolution_scale:  # the size of a 4:3 picture; the core's 16:9 picture has an option of its own
+    option: mupen64plus-43screensize
+    values: {1: 320x240, 2: 640x480, 3: 960x720, 4: 1280x960, 5: 1600x1200, 6: 1920x1440, 7: 2240x1680, 8: 2560x1920}
+    others: [1440x1080, 2880x2160, 3200x2400, 3520x2640, 3840x2880]  # four and a half times, and 9 to 12
diff --git c/src/reap/data/cores/virtualjaguar.yaml w/src/reap/data/cores/virtualjaguar.yaml
new file mode 100644
index 0000000..3df1c51
--- /dev/null
+++ w/src/reap/data/cores/virtualjaguar.yaml
@@ -0,0 +1,3 @@
+# virtualjaguar's mapping (docs/topics/scanning.md#a-cores-mapping).
+settings:
+  display.resolution_scale: {option: virtualjaguar_internal_resolution, values: {1: 1x, 2: 2x}}
diff --git c/src/reap/data/cores/yabasanshiro.yaml w/src/reap/data/cores/yabasanshiro.yaml
new file mode 100644
index 0000000..d86596e
--- /dev/null
+++ w/src/reap/data/cores/yabasanshiro.yaml
@@ -0,0 +1,6 @@
+# yabasanshiro's mapping (docs/topics/scanning.md#a-cores-mapping).
+settings:
+  display.resolution_scale:
+    option: yabasanshiro_resolution_mode
+    values: {1: original, 2: 2x, 4: 4x}
+    others: [720p, 1080p, 4k]  # one size for every game, whatever its own
diff --git c/tests/test_core_mappings.py w/tests/test_core_mappings.py
new file mode 100644
index 0000000..f4bd857
--- /dev/null
+++ w/tests/test_core_mappings.py
@@ -0,0 +1,110 @@
+"""A core's mapping (docs/topics/scanning.md#a-cores-mapping): its file, and its check against the core's options, the frames it
+draws and the settings list."""
+
+import shutil
+from dataclasses import replace
+
+import pytest
+
+from reap.appdata import (
+    Apps, CoreFrame, CoreOption, Native, core_mapping_problems, data_dir, load_core_mapping, load_settings, save_core, scales,
+)
+from reap.errors import ConfigError
+
+SETTINGS = load_settings()
+SCALE = "display.resolution_scale"
+SIZE = CoreOption("Size", "2x", (("1x", None), ("2x", None), ("4x", "Four"), ("1080p", None)))
+FRAME = {"gb": CoreFrame(Native((320, 288), 1.111), {"a_size": "2x"})}
+GOOD = "settings:\n  display.resolution_scale: {option: a_size, values: {1: 1x, 2: 2x, 4: 4x}, others: [1080p]}\n"
+
+
+def mapping(tmp_path, text=GOOD):
+    (tmp_path / "a.yaml").write_text(text, encoding="utf-8")
+    return load_core_mapping(tmp_path, "a")
+
+
+def problems(tmp_path, text=GOOD, options=None, native=FRAME):
+    return core_mapping_problems(mapping(tmp_path, text), {"a_size": SIZE} if options is None else options, native, SETTINGS)
+
+
+def test_every_shipped_mapping_fits_its_cores_stored_facts():
+    apps = Apps()
+    named = {path.stem for path in (data_dir() / "cores").glob("*.yaml")}
+    assert named == {core for core in apps.cores() if apps.core_mapping(core) is not None} == {"mupen64plus_next", "virtualjaguar", "yabasanshiro"}
+
+
+def test_a_mapping_gives_the_scale_each_choice_is(tmp_path):
+    assert problems(tmp_path) == []
+    line = mapping(tmp_path).settings[SCALE]
+    assert scales(line, SETTINGS[SCALE]) == {"1x": 1, "2x": 2, "4x": 4} and line.others == ("1080p",)
+    assert load_core_mapping(tmp_path, "b") is None
+
+
+@pytest.mark.parametrize("old, new, said", [
+    ("a_size,", "a_sise,", "the core has no option a_sise (did you mean `a_size`?)"),
+    ("4: 4x", "4: 8x", "a_size has no choice 8x"),
+    (", others: [1080p]", "", "a_size has 1080p too: say which of the setting's values each is, or put it in others"),
+    ("[1080p]", "[1080p, 4x]", "a_size has 4x named twice"),
+    ("2: 2x, 4: 4x}, others: [1080p]", "4: 4x}, others: [1080p, 2x]", "a_size starts at 2x, which has to be one of values"),
+    ("4: 4x", "9: 4x", "values: unknown 9"),
+    ("4: 4x", "auto: 4x", "values: unknown auto"),
+    *((f"display.{name}:" if "." not in name else f"{name}:", None, "only an enum, a bool or a whole number that no rule reads reaches a core's option")
+      for name in ("resolution_target", "resolution_scale_max", "device.controller_mode", "folders.saves")),
+    ("resolution_scale:", "resolution_scal:", "not a setting (did you mean `display.resolution_scale`?)"),
+])
+def test_what_a_mapping_names_wrongly_is_said(tmp_path, old, new, said):
+    text = GOOD.replace("display.resolution_scale:", old) if new is None else GOOD.replace(old, new)
+    assert text != GOOD and any(said in problem for problem in problems(tmp_path, text))
+
+
+def test_a_choice_a_release_adds_or_drops_is_a_problem_until_a_person_places_it(tmp_path):
+    more = CoreOption("Size", "2x", (*SIZE.values, ("8x", None)))
+    assert problems(tmp_path, options={"a_size": more}) == [
+        f"settings.{SCALE}: a_size has 8x too: say which of the setting's values each is, or put it in others"]
+    assert problems(tmp_path, options={"a_size": CoreOption("Size", "2x", SIZE.values[:3])}) == [f"settings.{SCALE}: a_size has no choice 1080p"]
+    assert problems(tmp_path, options={"b": SIZE}) == [f"settings.{SCALE}: the core has no option a_size"]
+
+
+def test_a_size_the_scale_multiplies_goes_by_the_option_and_is_whole_at_1x(tmp_path):
+    without = {"gb": CoreFrame(Native((320, 288), 1.111)), "arcade": CoreFrame()}
+    assert problems(tmp_path, native=without) == [f"settings.{SCALE}: the size of gb doesn't say it was read at a_size"]
+    for size in ((321, 288), (320, 287)):
+        odd = {"gb": CoreFrame(Native(size, 1.111), {"a_size": "2x"})}
+        assert problems(tmp_path, native=odd) == [f"settings.{SCALE}: the size of gb is no whole number of pixels at 1x"]
+
+
+def test_two_settings_dont_reach_one_option(tmp_path):
+    choices = "option: a_size, values: {nearest: 1x, bilinear: 2x}, others: [4x, 1080p]"
+    assert problems(tmp_path, f"settings:\n  display.filter: {{{choices}}}\n") == []
+    assert sum("another setting reaches a_size too" in each for each in problems(tmp_path, f"{GOOD}  display.filter: {{{choices}}}\n")) == 2
+
+
+@pytest.mark.parametrize("text, said", [
+    ("settings: {}\n", "settings must map each setting"), ("a: 1\n", "unknown field a"), ("- a\n", "not a mapping"),
+    ("settings: {x: {option: a}}\n", "settings.x: needs values"), ("settings: {x: {option: a, values: [1]}}\n", "settings.x: values maps"),
+    ("settings: {x: {option: 1, values: {1: a}}}\n", "settings.x: option is one of the core's options"),
+    ("settings: {x: {option: a, values: {1: a}, others: b}}\n", "settings.x: others is a list"),
+])
+def test_a_file_of_another_shape_is_refused_by_name(tmp_path, text, said):
+    with pytest.raises(ConfigError, match="a.yaml: ") as raised:
+        mapping(tmp_path, text)
+    assert said in str(raised.value)
+
+
+def test_a_mapping_that_doesnt_fit_is_refused_when_its_loaded(tmp_path):
+    (tmp_path / "apps").mkdir()
+    (tmp_path / "cores").mkdir()
+    shutil.copy(data_dir() / "cores" / "virtualjaguar.scan.json", tmp_path / "cores")
+    apps = Apps(tmp_path / "apps", SETTINGS)
+    assert apps.core_mapping("virtualjaguar") is None
+    text = (data_dir() / "cores" / "virtualjaguar.yaml").read_text(encoding="utf-8")
+    (tmp_path / "cores" / "virtualjaguar.yaml").write_text(text.replace(", 2: 2x", ""), encoding="utf-8")
+    apps = Apps(tmp_path / "apps", SETTINGS)
+    for _time in range(2):
+        with pytest.raises(ConfigError, match="virtualjaguar.yaml:\n  settings.display.resolution_scale: virtualjaguar_internal_resolution has 2x too"):
+            apps.core_mapping("virtualjaguar")
+    (tmp_path / "cores" / "virtualjaguar.yaml").write_text(text, encoding="utf-8")
+    stored = Apps().core("virtualjaguar")
+    save_core(tmp_path / "cores", replace(stored, native={"atari_jaguar": CoreFrame(stored.native["atari_jaguar"].native)}))
+    with pytest.raises(ConfigError, match="the size of atari_jaguar doesn't say it was read at"):
+        Apps(tmp_path / "apps", SETTINGS).core_mapping("virtualjaguar")
````

### Task 2: Broken, in the scan's report

**Files:** change `src/reap/scan/cores.py`, `src/reap/scan/cli.py`, `tests/test_scan_cores.py`, `tests/test_scan_cli.py`.

**Consumes:** Task 1's names. **Produces:** `BuiltIn(where, key, value, of_a_system)`; `broken(stored, natives, read, mapping, settings, built_in) -> list[str]`;
`gone_from_frames(core, natives, read) -> list[str]`.

- [ ] Apply the tests first; they fail on the import of `BuiltIn`.
- [ ] Apply the rest; `tests/test_scan_cores.py` and `tests/test_scan_cli.py` pass.
- [ ] The whole suite on both Pythons.
- [ ] Commit: `core options 6: what reap's own data uses of a core's options and a release takes away is Broken`

````diff
diff --git c/src/reap/scan/cli.py w/src/reap/scan/cli.py
index 2d8aa5b..92934dc 100644
--- c/src/reap/scan/cli.py
+++ w/src/reap/scan/cli.py
@@ -124,8 +124,8 @@ def main(
             specs = cores.SPECS if specs is None else specs
             built = BuiltCores(http or Http(), workspace.var / "sources" / "cores")
             if args.action == "accept":
-                return _accept_core(args.core, specs, cache, built, data_dir / "cores", out, err)
-            return _scan_cores(args.cores or sorted(specs), specs, cache, built, data_dir / "cores", out)
+                return _accept_core(args.core, specs, cache, built, data_dir, out, err)
+            return _scan_cores(args.cores or sorted(specs), specs, cache, built, data_dir, out)
         apps_dir = data_dir / "apps"
         if args.action == "accept":
             return _accept(args.app, scanners, cache, apps_dir, out, err)
@@ -259,14 +259,41 @@ def _against_built(core: str, spec: cores.Spec, read: OptionsReading | None, cac
         return Checked(f"couldn't check the options against the built core: {exc}")
 
 
-def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, cores_dir: Path, out: TextIO) -> int:
+def _built_in_options(data_dir: Path, core: str) -> list[cores.BuiltIn]:
+    """The built-in values of core options, which a scan reports as Broken when the core no longer takes them: those for the core and
+    those for a system, in defaults.yaml and each built-in profile."""
+    tiers = [("", _yaml(data_dir / "defaults.yaml"))]
+    tiers += [(f"profile {each.get('name')}: ", each) for each in _yaml(data_dir / "profiles.yaml").get("profiles") or []]
+    found = []
+    for tier, values in tiers:
+        named = [(f"cores.{core}.options", (values.get("cores") or {}).get(core), False)]
+        named += [(f"systems.{system}.options", spec, True) for system, spec in (values.get("systems") or {}).items()]
+        for where, spec, of_a_system in named:
+            options = (spec or {}).get("options") or {}
+            found += [cores.BuiltIn(f"{tier}{where}", key, value, of_a_system) for key, value in options.items()]
+    return found
+
+
+def _yaml(path: Path) -> dict[str, Any]:
+    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}
+
+
+def _uses_of(data_dir: Path, core: str) -> tuple[appdata.CoreMapping | None, dict[str, appdata.Setting], list[cores.BuiltIn]]:
+    """What reap's own data uses of a core's options, for cores.broken: its mapping, with the settings list it's checked
+    against, and the built-in values."""
+    mapping = appdata.load_core_mapping(data_dir / "cores", core)
+    settings = appdata.load_settings(data_dir / "settings.json") if mapping is not None else {}
+    return mapping, settings, _built_in_options(data_dir, core)
+
+
+def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, data_dir: Path, out: TextIO) -> int:
     """Each core's facts at the head of its branch, reported against its stored facts, as _scan reports an
-    app's: a scanner problem or a failed fetch fails the run; a changed fact doesn't. What was read is still compared when
+    app's: a scanner problem, anything Broken or a failed fetch fails the run; another changed fact doesn't. What was read is still compared when
     something else can't be: a frame, or the options."""
     failed = False
     for core in names:
         spec = _spec(specs, core)
-        stored = appdata.load_core(cores_dir, core)
+        stored = appdata.load_core(data_dir / "cores", core)
         try:
             release = cores.newest(cache, spec)
             commit = cache.fetch(spec.repository, release.ref, release.commit)
@@ -281,7 +308,7 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, buil
         except ScanError as exc:
             report.problems.append(str(exc))
         else:
-            problems, natives, read = [], None, None
+            problems, broken, natives, read = [], [], None, None
             try:
                 natives = read_natives(tree, spec.native)
             except ScanError as exc:
@@ -291,12 +318,16 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, buil
             except ScanError as exc:
                 problems.append(str(exc))
             else:
-                if natives is not None and (off_default := cores.off_default(core, natives, read)):
-                    problems += off_default
+                broken = cores.broken(stored, natives or {}, read, *_uses_of(data_dir, core))
+                off_default, gone = cores.off_default(core, natives or {}, read), cores.gone_from_frames(core, natives or {}, read)
+                problems += off_default
+                broken += gone
+                if off_default or gone:
                     natives = None
             report = cores.compare(core, release, stored, name, where, natives, read)
             checked = _against_built(core, spec, read, cache, built, commit)
             report.problems += problems + ([checked.problem] if checked.problem else [])
+            report.broken += broken
             report.notes += checked.notes
         if spec.options is None:
             report.notes.append(NOT_READ)
@@ -305,21 +336,27 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, buil
     return 1 if failed else 0
 
 
-def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, cores_dir: Path, out: TextIO, err: TextIO) -> int:
-    """The facts at the head of the core's branch into data/cores/<core>.scan.json. Nothing a mapping uses can
-    break, so only a scanner problem or a failed fetch stops it; a stored file it can't read is replaced, and says so."""
-    spec = _spec(specs, core)
+def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, data_dir: Path, out: TextIO, err: TextIO) -> int:
+    """The facts at the head of the core's branch into data/cores/<core>.scan.json. A scanner problem, anything Broken or
+    a failed fetch stops it; a stored file it can't read is replaced, and says so."""
+    spec, cores_dir, stored = _spec(specs, core), data_dir / "cores", None
     try:
-        appdata.load_core(cores_dir, core)
+        stored = appdata.load_core(cores_dir, core)
     except ConfigError as exc:
         # load_core's message says to accept again, so accepting can't stop on it.
         print(f"{core}: the stored facts can't be read, so they're replaced as if there were none: {exc}", file=err)
     release = cores.newest(cache, spec)
     commit = cache.fetch(spec.repository, release.ref, release.commit)
     tree = GitTree(cache, spec.repository, commit)
-    name, _where = cores.library_name(tree, spec)
+    name, where = cores.library_name(tree, spec)
     natives = read_natives(tree, spec.native)
     read = cores.options(tree, spec)
+    if broken := cores.broken(stored, natives, read, *_uses_of(data_dir, core)) + cores.gone_from_frames(core, natives, read):
+        report = cores.compare(core, release, stored, name, where, None, read)
+        report.broken += broken
+        print(report.render(), file=out)
+        print(f"{core}: not accepted while anything is Broken", file=out)
+        return 1
     if off_default := cores.off_default(core, natives, read):
         raise ScanError("; ".join(off_default))
     native = {system: appdata.CoreFrame(reading.native, reading.at) for system, reading in natives.items()}
@@ -339,9 +376,7 @@ def _uses(data_dir: Path) -> tuple[shaderpack.Use, ...]:
     """What reap's built-in shader names use of the pack, which a scan reports as Broken when the pack no longer gives
     it: for each look of `shaders:` in defaults.yaml, its presets and every parameter id it or a built-in profile sets
     for it; a profile that gives a look presets of its own is a use of its own."""
-    defaults = yaml.safe_load((data_dir / "defaults.yaml").read_text(encoding="utf-8")) or {}
-    profiles_file = data_dir / "profiles.yaml"
-    profiles = (yaml.safe_load(profiles_file.read_text(encoding="utf-8")) or {}).get("profiles", []) if profiles_file.exists() else []
+    defaults, profiles = _yaml(data_dir / "defaults.yaml"), _yaml(data_dir / "profiles.yaml").get("profiles") or []
     uses: dict[tuple[str, tuple[str, ...]], set[str]] = {}
     base: dict[str, tuple[str, ...]] = {}
     for label, table in [("shaders", defaults.get("shaders") or {}), *((f"profile {p.get('name')}", p.get("shaders") or {}) for p in profiles)]:
diff --git c/src/reap/scan/cores.py w/src/reap/scan/cores.py
index 8fc1bca..6a08de5 100644
--- c/src/reap/scan/cores.py
+++ w/src/reap/scan/cores.py
@@ -15,10 +15,11 @@ from __future__ import annotations
 
 import json
 import re
-from collections.abc import Mapping
+from collections.abc import Collection, Mapping
 from dataclasses import dataclass, field
+from typing import Any
 
-from reap.appdata import CoreFrame, StoredCore, option_json
+from reap.appdata import CoreFrame, CoreMapping, CoreOption, Setting, StoredCore, core_mapping_problems, option_json
 from reap.errors import ScanError
 from reap.scan.apps.cpp import find, strip_comment
 from reap.scan.apps.native import Reading
@@ -128,21 +129,74 @@ def options(tree: Tree, spec: Spec) -> OptionsReading | None:
 
 
 def off_default(core: str, natives: Mapping[str, Reading], read: OptionsReading | None) -> list[str]:
-    """What is wrong with the options the frames were read at, one line for each option: each has to be one of the core's, at its
-    default. With another default, or the option gone, the core draws another size than the Spec says, and nothing else would show
-    it."""
+    """What is wrong with the options the frames were read at, one line for each option: each has to be at its default. With another
+    the core draws another size than the Spec says, and nothing else would show it. An option or a value that has gone is Broken
+    (`gone_from_frames`), not a problem of the scanner's."""
+    options = read.options if read is not None else {}
+    return [
+        f"{_drawn(core, drawn, key, value)}, and its default is {_json(options[key].default)} now ({read.where[key]}): {_READ_AGAIN}"
+        for (key, value), drawn in _read_at(natives) if key in options and _has(options, key, value) and options[key].default != value
+    ]
+
+
+_READ_AGAIN = "read the size again, and fix its Frame and the Frame's `at`"
+
+
+def _read_at(natives: Mapping[str, Reading]) -> list[tuple[tuple[str, str], list[str]]]:
+    """Each option a frame was read at, with its value there, and the systems whose frames were."""
     systems: dict[tuple[str, str], list[str]] = {}
     for system, reading in natives.items():
         for option in reading.at.items():
             systems.setdefault(option, []).append(system)
+    return sorted(systems.items())
+
+
+def _drawn(core: str, systems: list[str], key: str, value: str) -> str:
+    return f"the size {core} draws {', '.join(sorted(systems))} at is the one with {key} at {_json(value)}"
+
+
+def _has(options: Mapping[str, CoreOption], key: str, value: Any) -> bool:
+    return key in options and options[key].choice(value) is not None
+
+
+@dataclass(frozen=True)
+class BuiltIn:
+    """A built-in value of an option, as defaults.yaml or a built-in profile gives it: `where` it is, the option's `key`, and whether it's
+    for a system, which may run on another core."""
+
+    where: str
+    key: str
+    value: Any
+    of_a_system: bool = False
+
+
+def gone_from_frames(core: str, natives: Mapping[str, Reading], read: OptionsReading | None) -> list[str]:
+    """Each option a frame was read at that the core no longer has, or no longer with that choice: Broken, one line each."""
     options = read.options if read is not None else {}
-    problems = []
-    for (key, value), drawn in sorted(systems.items()):
-        if key in options and options[key].default == value:
+    return [
+        f"{_drawn(core, drawn, key, value)}, and {'it has no such choice' if key in options else 'the core has no such option'} now: {_READ_AGAIN}"
+        for (key, value), drawn in _read_at(natives) if not _has(options, key, value)
+    ]
+
+
+def broken(
+    stored: StoredCore | None, natives: Mapping[str, Reading], read: OptionsReading | None, mapping: CoreMapping | None,
+    settings: Mapping[str, Setting], built_in: Collection[BuiltIn],
+) -> list[str]:
+    """What is wrong with what else reap's own data uses of the core's options, against the ones just `read`: its mapping, with the
+    frames in `natives`, and the built-in values."""
+    options = read.options if read is not None else {}
+    before = (stored.options if stored is not None else None) or {}
+    lines = []
+    if mapping is not None:
+        frames = {system: CoreFrame(reading.native, reading.at) for system, reading in natives.items()}
+        lines += [f"{mapping.core}.yaml: {problem}" for problem in core_mapping_problems(mapping, options, frames, settings)]
+    for use in built_in:
+        if use.of_a_system and use.key not in options and use.key not in before:  # another core's
             continue
-        now = f"its default is {_json(options[key].default)} now ({read.where[key]})" if key in options else "the core has no such option now"
-        problems.append(f"the size {core} draws {', '.join(sorted(drawn))} at is the one with {key} at {_json(value)}, and {now}: read the size again, and fix its Frame and the Frame's `at`")
-    return problems
+        if not _has(options, use.key, use.value):
+            lines.append(f"{use.where}: {use.key} {f'has no choice {_json(use.value)}' if use.key in options else 'is gone'}")
+    return lines
 
 
 @dataclass
@@ -172,8 +226,8 @@ def compare(
     read: OptionsReading | None = None,
 ) -> CoreReport:
     """The name, the frames and the options read at the branch's head against the stored ones. A difference is New, Gone or
-    Changed, never Broken: reap goes by the stored facts until the new ones are accepted. `natives` or `read` is None where
-    they can't be read, or no reader reads them: nothing is said of those."""
+    Changed: reap goes by the stored facts until the new ones are accepted. What reap's own data uses and has gone is
+    for `broken` and `gone_from_frames` to say. `natives` or `read` is None where they can't be read, or no reader reads them: nothing is said of those."""
     report = CoreReport(
         core, release.name, release.commit, stored.source.commit if stored else None, systems=len(natives or {}), name=name, options=len(read.options) if read else 0,
     )
diff --git c/tests/test_scan_cli.py w/tests/test_scan_cli.py
index 5899e9a..3d96fd0 100644
--- c/tests/test_scan_cli.py
+++ w/tests/test_scan_cli.py
@@ -754,6 +754,33 @@ def test_a_frame_read_at_an_options_default_stops_the_scan_once_the_default_is_a
     assert code == 1 and "the size" not in out and "native" not in out  # the options can't be read: the frame is compared, with none
 
 
+def test_an_option_reaps_data_uses_and_a_release_takes_away_is_broken_and_never_accepted(tmp_path):
+    frame = Frame(*(Stated(value, (("libretro.c", "library_name = "),)) for value in (160, 144, 160 / 144)), at={"app_a": "off"})
+    spec = replace(CORE, options=Options("options.h"), native={"gb": frame})
+    data = tmp_path / "data"
+    run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=buildbot(BUILT))
+    accepted = load_core(data / "cores", "app")
+    shutil.copy(data_dir() / "settings.json", data / "settings.json")
+    (data / "cores" / "app.yaml").write_text("settings: {display.integer_scale: {option: app_b, values: {'false': 'off', 'true': 'on'}}}\n", encoding="utf-8")
+    (data / "defaults.yaml").write_text("cores: {app: {options: {app_b: off}}, other: {options: {x: y}}}\nsystems: {gb: {options: {b_other: x}}}\n", encoding="utf-8")
+    (data / "profiles.yaml").write_text("profiles:\n  - name: nova\n    match: {model: N}\n    systems: {gb: {options: {app_b: on}}}\n", encoding="utf-8")
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec, web=buildbot(BUILT))
+    assert code == 0 and out.endswith("  No change.\n")
+    now = with_options("app_c")
+    code, out, _err = run_cores(tmp_path, now, "scan", spec=spec, web=buildbot(b"\0app_c\0"))
+    assert code == 1 and (
+        "  Broken (4):\n"
+        "    app.yaml: settings.display.integer_scale: the core has no option app_b (did you mean `app_c`?)\n"
+        "    cores.app.options: app_b is gone\n"
+        "    profile nova: systems.gb.options: app_b is gone\n"
+        '    the size app draws gb at is the one with app_a at "off", and the core has no such option now: read the size again'
+    ) in out
+    assert "  Gone (2):" in out and "Scanner problem" not in out and "native gb" not in out
+    code, out, _err = run_cores(tmp_path, now, "accept", "app", spec=spec, web=buildbot(b"\0app_c\0"))
+    assert code == 1 and "  Broken (4):" in out and out.endswith("app: not accepted while anything is Broken\n")
+    assert load_core(data / "cores", "app") == accepted
+
+
 def test_a_core_that_puts_its_list_together_is_read_by_the_reader_for_it(tmp_path):
     source = (
         'static struct retro_core_option_v2_definition opt = { "app_a", "Label", NULL, NULL, NULL, NULL, { { "off", NULL }, { "on", NULL } }, "off" };\n'
diff --git c/tests/test_scan_cores.py w/tests/test_scan_cores.py
index 0bcbccc..7291056 100644
--- c/tests/test_scan_cores.py
+++ w/tests/test_scan_cores.py
@@ -3,11 +3,11 @@ import re
 import pytest
 import yaml
 
-from reap.appdata import Apps, CoreFrame, CoreOption, CoreSource, Native, StoredCore, data_dir
+from reap.appdata import Apps, CoreFrame, CoreMapping, CoreOption, CoreSource, MappedOption, Native, StoredCore, data_dir, load_settings
 from reap.errors import ScanError
 from reap.scan.apps.native import Frame, PerGame, Read, Reading
 from reap.scan.coreoptions import OptionsReading, Set, Unset
-from reap.scan.cores import SPECS, Spec, compare, library_name, newest, off_default
+from reap.scan.cores import SPECS, BuiltIn, Spec, broken, compare, gone_from_frames, library_name, newest, off_default
 from reap.scan.corespecs import _within
 from reap.scan.release import Release
 from reap.scan.tree import DictTree
@@ -155,14 +155,41 @@ def test_a_frame_whose_option_isnt_at_the_value_it_was_read_at_is_a_problem_once
     crop, turn = CoreOption("Crop", "on", (("off", None), ("on", None))), CoreOption("Turn", "off", (("off", None), ("on", None)))
     read = OptionsReading({"a_crop": crop, "a_turn": turn}, {"a_crop": "o.h:4", "a_turn": "o.h:9"})
     size = Native((320, 224), 1.306)
-    natives = {"nes": Reading(size, "l.c:9", {"a_crop": "off", "a_turn": "off"}), "gb": Reading(size, "l.c:9", {"a_crop": "off", "a_gone": "x"})}
+    natives = {"nes": Reading(size, "l.c:9", {"a_crop": "off", "a_turn": "off"}), "gb": Reading(size, "l.c:9", {"a_crop": "off", "a_gone": "x", "a_turn": "half"})}
     assert off_default("a", natives, read) == [
         'the size a draws gb, nes at is the one with a_crop at "off", and its default is "on" now (o.h:4): read the size again, and fix its Frame and the Frame\'s `at`',
+    ]
+    assert gone_from_frames("a", natives, read) == [  # Broken: there is no such size any more
         'the size a draws gb at is the one with a_gone at "x", and the core has no such option now: read the size again, and fix its Frame and the Frame\'s `at`',
+        'the size a draws gb at is the one with a_turn at "half", and it has no such choice now: read the size again, and fix its Frame and the Frame\'s `at`',
     ]
     assert off_default("a", {"nes": Reading(size, "l.c:9", {"a_turn": "off"})}, read) == []
 
 
+def test_what_reaps_data_uses_of_a_cores_options_and_has_gone_is_broken():
+    size = CoreOption("Size", "1x", (("1x", None), ("2x", None)))
+    stored = StoredCore("a", CoreSource("u", "master", "abcdef0123"), "A", {}, {"a_size": size, "a_old": size, "a_turn": size})
+    mapping = CoreMapping("a", {"display.resolution_scale": MappedOption("a_size", {1: "1x", 2: "2x"})})
+    natives = {"gb": Reading(Native((160, 144), 1.111), "l.c:9", {"a_size": "1x"})}
+    uses = [
+        BuiltIn("cores.a.options", "a_turn", "2x"), BuiltIn("profile nova: cores.a.options", "a_old", "1x"),
+        BuiltIn("systems.gb.options", "a_old", "1x", True), BuiltIn("systems.gb.options", "a_turn", "3x", True),
+        BuiltIn("systems.gb.options", "b_other", "1x", True),  # another core's, which the system may run on too
+    ]
+
+    def found(**options):
+        return broken(stored, natives, OptionsReading(options, dict.fromkeys(options, "o.h:4")), mapping, load_settings(), uses)
+
+    here = "a.yaml: settings.display.resolution_scale: "
+    gone = ["profile nova: cores.a.options: a_old is gone", "systems.gb.options: a_old is gone"]
+    assert found(a_size=size, a_turn=size) == [*gone, 'systems.gb.options: a_turn has no choice "3x"']
+    more = CoreOption("Size", "1x", (*size.values, ("3x", None)))
+    assert found(a_size=more, a_turn=more, a_old=size) == [f"{here}a_size has 3x too: say which of the setting's values each is, or put it in others"]
+    assert found(a_turn=more, a_old=size) == [f"{here}the core has no option a_size"]
+    natives["gb"] = Reading(Native((160, 144), 1.111), "l.c:9")
+    assert found(a_size=size, a_turn=more, a_old=size) == [f"{here}the size of gb doesn't say it was read at a_size"]
+
+
 def test_compare_reports_the_options_that_differ_and_never_as_broken():
     release = Release("master", "refs/heads/master", "1234567890")
     source = CoreSource("u", "master", "abcdef0123")
````

### Task 3: A setting reaches a core's option

**Files:** create `src/reap/settings/mapped.py`, `tests/test_settings_mapped.py`; change `src/reap/settings/{rules,options,scoped,wanted,files,step}.py`, `src/reap/state.py`,
`tests/test_settings_rules.py`, `tests/test_settings_options.py`, `tests/test_state.py`.

**Consumes:** Task 1's names. **Produces:** `Wanted(value, where, yours, own, why)` with `typed`; `wanted_options(...) -> (dict[str, Wanted], list[str])`; `reached(...) -> frozenset[str]`;
`core_fit(screen, stored, option, scales) -> Fit`; `CoreOptions.frame(stored, system, scoped) -> (Native | None, str | None)`; `OptionsRecord.untyped`.

- [ ] Apply the tests first; `tests/test_settings_mapped.py` fails, and `tests/test_settings_rules.py` on its import.
- [ ] Apply the rest; the four test files pass.
- [ ] The whole suite on both Pythons.
- [ ] Commit: `core options 6: the N64, Jaguar and Saturn cores' resolution follows the setting and the screen`

````diff
diff --git c/src/reap/settings/files.py w/src/reap/settings/files.py
index b1d7289..2ddd9ab 100644
--- c/src/reap/settings/files.py
+++ w/src/reap/settings/files.py
@@ -33,16 +33,28 @@ def shown_name(place: str, path: str, scoped: Scoped | None, whole: bool = False
 @dataclass(frozen=True)
 class OptionsFile:
     """What a core options file has beside its changes (reap.settings.options): `records`, the value to have on record for each option once
-    the file is written; `before`, what each option to write counts as until then, its default where the file has no line for it; and,
+    the file is written, and which of them somebody `typed` for it; `before`, what each option to write counts as until then, its default where the file has no line for it; and,
     for a file that isn't there, what it starts as: the lines of the file at `starts_as`, where that is there when it's written, else
     `start`."""
 
     records: dict[str, str]
+    typed: frozenset[str]
     before: dict[str, str | None]
     start: bytes = b""
     starts_as: str | None = None
 
 
+@dataclass(frozen=True)
+class Recorded:
+    """The options of one core options file that are as wanted already and aren't on record so: the file's `shown` name, each one's value,
+    which of them somebody `typed` for it, and whether the file is `there`."""
+
+    shown: str
+    values: dict[str, str]
+    typed: frozenset[str]
+    there: bool
+
+
 @dataclass
 class FileWork:
     """One of an app's files with keys to change. `old` holds each changed key's value in the file now (None: absent),
@@ -113,8 +125,8 @@ class AppWork:
     its per-core and per-system files follow on a later run. `raw` holds your keys of the app's own (`apps.<app>.raw`) that
     adb can write, and `asked` everything there is for you to do in the app, what you were told before included. `artwork` is a
     frontend's artwork folder (reap.settings.artwork). `recorded`
-    maps a core options file to its shown name, its options that are as wanted already and aren't on record so, and whether the file
-    is there: `plan` lists it and `apply` records them. `in_effect` maps each options file's path to the options the config names for it, and `right`
+    maps a core options file to its options that are as wanted already and aren't on record so: `plan` lists it and `apply` records
+    them. `in_effect` maps each options file's path to the options in effect for it, each with whether you typed it for that file, and `right`
     holds the paths of those that need nothing written: all is as the config wants."""
 
     key: str
@@ -144,8 +156,8 @@ class AppWork:
     raw: list[KeyChange] = field(default_factory=list)
     asked: list[Asked] = field(default_factory=list)
     artwork: str | None = None
-    recorded: dict[str, tuple[str, dict[str, str], bool]] = field(default_factory=dict)
-    in_effect: dict[str, frozenset[str]] = field(default_factory=dict)
+    recorded: dict[str, Recorded] = field(default_factory=dict)
+    in_effect: dict[str, dict[str, bool]] = field(default_factory=dict)
     right: set[str] = field(default_factory=set)
 
 
diff --git c/src/reap/settings/mapped.py w/src/reap/settings/mapped.py
new file mode 100644
index 0000000..9a62f4c
--- /dev/null
+++ w/src/reap/settings/mapped.py
@@ -0,0 +1,109 @@
+"""The options in effect for a core and for each system on it (docs/topics/settings.md#a-setting-that-reaches-a-cores-option): the
+ones the config names, and the one each of reap's settings sets that the core's mapping has a line for, whichever is the more
+specific. Which app runs cores comes from its stored scan's places: nothing here names an app or a core."""
+
+from __future__ import annotations
+
+from dataclasses import dataclass
+from typing import Any
+
+from reap.appdata import Apps, CoreMapping, Facts, MappedOption, Screen, Setting, StoredCore, scales, text
+from reap.config.resolve import Resolved
+from reap.config.settings import InEffect, effective, effective_options
+from reap.settings.rules import core_fit, work_out
+from reap.settings.scoped import _cores, _runs
+
+
+@dataclass(frozen=True)
+class Wanted:
+    """An option's value in effect at one level: `where` it's from, whether it's `yours`, whether it is set for the system itself
+    (`own`), and `why`, a rule's sentence for a value it worked out."""
+
+    value: str
+    where: str
+    yours: bool
+    own: bool = False
+    why: str | None = None
+
+    @property
+    def typed(self) -> bool:
+        """Whether you typed the value, for this level or a less specific one: what a rule works out nobody did, and no built-in one."""
+        return self.yours and self.why is None
+
+
+def reached(apps: Apps, values: dict[str, Any], app: str, facts: Facts) -> frozenset[str]:
+    """The settings that reach a core of an enabled system the app runs, as one of the core's options."""
+    if not any(place.keys_from == "cores" for place in facts.places.values()):  # it runs none; `core` is left from another emulator
+        return frozenset()
+    mappings = [apps.core_mapping(core) for core in _cores(_runs(values, app))]
+    return frozenset(name for mapping in mappings if mapping is not None for name in mapping.settings)
+
+
+def wanted_options(
+    apps: Apps, resolved: Resolved, settings: dict[str, Setting], app: str, core: str, stored: StoredCore, system: str | None,
+    screen: Screen | None,
+) -> tuple[dict[str, Wanted], list[str]]:
+    """Each option in effect for a core, or for one `system` on it, and what there is to say of the settings that reach it. Of an option
+    and the setting that sets it, any of yours beats a built-in one, and then the more specific level: at one level the option. A
+    setting that comes to nothing, a scale the core hasn't got or one no rule can work out, leaves the option as the config names it."""
+    options = effective_options(resolved, stored.options, core, system)
+    got = {name: _named(each) for name, each in options.items()}
+    notes: list[str] = []
+    mapping = apps.core_mapping(core)
+    if mapping is None:
+        return got, notes
+    effects = effective(resolved, settings, app=app, core=core, system=system)
+    for name, line in mapping.settings.items():
+        if name not in effects:
+            continue
+        setting, option = effects[name], options.get(line.option)
+        if option is not None and _before(option, setting):
+            if setting.yours and option.yours:
+                notes.append(f"{name}: {option.where} sets {line.option} instead")
+            continue
+        value = _mapped(settings, name, line, effects, stored, screen)
+        if value is not None:
+            got[line.option] = value
+        elif setting.yours and settings[name].rule_for(setting.value) is None:
+            notes.append(f"{name}: it has no {text(setting.value)}")
+    return got, notes
+
+
+def _named(option: InEffect) -> Wanted:
+    return Wanted(option.value, option.where, option.yours, own=_of_a_system(option))
+
+
+def _of_a_system(each: InEffect) -> bool:
+    return each.where.startswith("systems.")
+
+
+def _before(option: InEffect, setting: InEffect) -> bool:
+    """Whether an option the config names goes before the setting that sets it too."""
+    if option.yours != setting.yours:
+        return option.yours
+    return _of_a_system(option) or not _of_a_system(setting)
+
+
+def _mapped(
+    settings: dict[str, Setting], name: str, line: MappedOption, effects: dict[str, InEffect], stored: StoredCore, screen: Screen | None,
+) -> Wanted | None:
+    """The option's choice for a setting's value in effect, a derived one worked out for the core first; None where there is none."""
+    setting, went_by, why = effects[name], [effects[name]], None
+    value = setting.value
+    if (rule := settings[name].rule_for(value)) is not None:
+        fit = core_fit(screen, stored, line.option, scales(line, settings[name]))
+        derived = work_out(rule, fit, {each: effect.value for each, effect in effects.items()})
+        if derived.value is None:
+            return None
+        value, why = derived.value, derived.why or "worked out"
+        went_by += [effects[each] for each in effects if settings[each].input == rule]
+    choice = dict(line.values).get(text(value))
+    if choice is None:
+        return None
+    return Wanted(choice, setting.where, setting.yours, own=any(_of_a_system(each) for each in went_by), why=why)
+
+
+def mapped_scales(mapping: CoreMapping | None, settings: dict[str, Setting]) -> dict[str, dict[str, int]]:
+    """The scale each choice is, for each option of a core that multiplies its frame."""
+    lines = mapping.settings.items() if mapping is not None else ()
+    return {line.option: by for name, line in lines if (by := scales(line, settings[name]))}
diff --git c/src/reap/settings/options.py w/src/reap/settings/options.py
index 02620d7..02f7856 100644
--- c/src/reap/settings/options.py
+++ w/src/reap/settings/options.py
@@ -1,21 +1,22 @@
 """A core's own options in RetroArch's options files (docs/topics/writing.md#retroarchs-core-options-files), for the settings
 step: the core's file, and one for a system that wants another value than its core's file gives it. The app reads one of its options
 files and no more, so each carries everything wanted at its level. An option you changed on the device since is left, with a
-note. What a system's games then get also says whether their core still draws the frame reap knows (`CoreOptions.unsized`). Which files
+note. What a system's games then get also says which frame their core draws (`CoreOptions.frame`). Which files
 they are comes from the stored scan's places that take their keys from the cores: nothing here names an app."""
 
 from __future__ import annotations
 
 import posixpath
-from collections.abc import Callable
+from collections.abc import Callable, Collection
 from dataclasses import dataclass, field, replace
 
-from reap.appdata import Apps, Condition, CoreOption, StoredCore
-from reap.config.settings import InEffect, effective_options
+from reap.appdata import Apps, Condition, CoreOption, Native, Screen, Setting, StoredCore
 from reap.run import DeviceRun
-from reap.settings.files import AppWork, FileWork, OptionsFile, Reads, shown_name
+from reap.settings.files import AppWork, FileWork, OptionsFile, Reads, Recorded, shown_name
 from reap.settings.formats import Document, parse
+from reap.settings.mapped import Wanted, mapped_scales, wanted_options
 from reap.settings.places import conditions, join_and, switched_off
+from reap.settings.rules import scaled
 from reap.settings.scoped import LATER, _cores, _listed, _runs, _shares_core_file
 from reap.settings.system_files import _own as _in_own_storage
 from reap.settings.wanted import KeyChange, Scoped
@@ -26,13 +27,18 @@ _LISTED = 3  # how many other options files of a core get a note each; more are
 
 @dataclass(frozen=True)
 class _Level:
-    """One options file's level: `system`, None for the core's, its `folder` under the ROM folder, `scoped` its file's names, and
-    `effects`, each option in effect there."""
+    """One options file's level: `system`, None for the core's, its `folder` under the ROM folder, `scoped` its file's names,
+    `effects`, each option in effect there, and `notes`, what there is to say of the settings that reach one."""
 
     system: str | None
     folder: str | None
     scoped: Scoped
-    effects: dict[str, InEffect]
+    effects: dict[str, Wanted]
+    notes: tuple[str, ...] = ()
+
+    def wants(self, options: dict[str, CoreOption]) -> bool:
+        """Whether it wants any option at a value you typed, or at another than its default."""
+        return any(each.typed or each.value != options[name].default for name, each in self.effects.items())
 
 
 @dataclass(frozen=True)
@@ -49,10 +55,12 @@ class _Start:
 @dataclass
 class _Settled:
     """What a level's options come to in one file: `write` the ones to write, `keep` the value to have on record for each that is as
-    wanted, `gives` what the file has for each once reap is done, and `notes` on the ones left."""
+    wanted, `typed` those of them somebody typed for that file, `gives` what the file has for each once reap is done, and `notes` on
+    the ones left."""
 
     write: dict[str, str] = field(default_factory=dict)
     keep: dict[str, str] = field(default_factory=dict)
+    typed: set[str] = field(default_factory=set)
     gives: dict[str, str | None] = field(default_factory=dict)
     notes: list[str] = field(default_factory=list)
 
@@ -71,10 +79,13 @@ def _decide(held: str | None, default: str | None, wanted: str, typed: bool, rec
     return "write" if now == record else "leave"
 
 
-def _left(what: str, now: str | None, option: CoreOption, wanted: InEffect, typed: bool, record: str | None) -> str:
+def _left(what: str, now: str | None, option: CoreOption, wanted: Wanted, typed: bool, record: str | None) -> str:
     """The note on an option reap leaves: `what` is the app, the file and the option, `typed` whether the value is yours for that very
     file; another names where it's from."""
-    gives = f"{'your config' if typed else wanted.where} gives" if wanted.yours else "the built-in value is"
+    if wanted.why is not None:
+        gives = "reap works out"
+    else:
+        gives = f"{'your config' if typed else wanted.where} gives" if wanted.yours else "the built-in value is"
     if now is not None and now == option.default and record == wanted.value:
         return (f"{what} is back at its default ({now!r}; {gives} {wanted.value!r}): set on the device, or the installed core doesn't"
                 f" take {wanted.value!r}; reap leaves it")
@@ -94,6 +105,7 @@ class CoreOptions:
 
     def __init__(self, run: DeviceRun, reads: Reads, work: AppWork, roms: str | None):
         self.reads, self.roms = reads, roms
+        self.scales: dict[str, dict[str, dict[str, int]]] = {}  # by core, the scale each choice is of an option that multiplies its frame
         self.work = replace(work, files=[], notes=[], problems=[], recorded={}, in_effect={}, right=set())
         self.places = {place.scope: name for name, place in reads.facts.places.items() if place.keys_from == "cores"}
         self.recorded = run.state.options_recorded(work.key, work.first_install_time)
@@ -128,7 +140,14 @@ class CoreOptions:
             return
         doc, broken = self._document(scope, level.scoped, path)
         there = scope == "core" or doc is not None or broken
-        self.work.in_effect[path] = frozenset(name for name, each in level.effects.items() if there or each.where.startswith("systems."))
+        self.work.in_effect[path] = {
+            name: self._typed(level, path)(each) for name, each in level.effects.items() if there or each.own
+        }
+
+    def _typed(self, level: _Level, path: str) -> Callable[[Wanted], bool]:
+        """Whether you typed a value for the file at `path`, a level's: a core's option counts in its system's only where reap made that."""
+        made = level.folder is None or self.recorded.get(path, OptionsRecord()).made
+        return lambda each: each.typed and (made or each.own)
 
     def _one_file_path(self) -> tuple[str | None, dict[tuple[str, tuple[str, ...]], str]]:
         """Where the one file for every core is while it's in use, and the values it's in use under."""
@@ -152,8 +171,8 @@ class CoreOptions:
         return _Start(lines, posixpath.basename(path)) if lines.keys() else _Start()
 
     def _settle(
-        self, effects: dict[str, InEffect], options: dict[str, CoreOption], shown: str, held: Callable[[str], str | None],
-        record: Callable[[str, bool], str | None], typed: Callable[[InEffect], bool], its_own: bool = True,
+        self, effects: dict[str, Wanted], options: dict[str, CoreOption], shown: str, held: Callable[[str], str | None],
+        record: Callable[[str, bool], str | None], typed: Callable[[Wanted], bool], its_own: bool = True,
     ) -> _Settled:
         """A level's options against one file: what it `held`, and the `record` for an option, by whether you `typed` its value. The file
         isn't the level's own (`its_own`) for a system that goes by its core's."""
@@ -168,38 +187,55 @@ class CoreOptions:
                 got.gives[name] = now
                 continue
             got.gives[name] = got.keep[name] = wanted.value
+            if typed(wanted):
+                got.typed.add(name)
             if verdict == "write":
                 got.write[name] = wanted.value
         return got
 
     def _add(
         self, scope: str, level: _Level, path: str, there: bool, options: dict[str, CoreOption], write: dict[str, str],
-        keep: dict[str, str], held: Callable[[str], str | None], start: _Start = _Start(), starts_as: str | None = None,
-        new: str = "",
+        keep: dict[str, str], typed: Collection[str], held: Callable[[str], str | None], start: _Start = _Start(),
+        starts_as: str | None = None, new: str = "",
     ) -> None:
-        """One file's work: the options to `write`, each with the value `held` now, and what to have on record; or, where there is
-        nothing to write, what isn't on record yet. `new` is what `plan` says of a file that isn't there."""
+        """One file's work: the options to `write`, each with the value `held` now, and what to have on record, of which somebody `typed`
+        some; or, where there is nothing to write, what isn't on record yet. `new` is what `plan` says of a file that isn't there."""
         place = self.places[scope]
         shown = shown_name(place, path, level.scoped)
         if not write:
             record = self.recorded.get(path, OptionsRecord())
-            if keep.keys() >= {name for name, each in level.effects.items() if there or scope == "core" or each.where.startswith("systems.")}:
+            if keep.keys() >= {name for name, each in level.effects.items() if there or scope == "core" or each.own}:
                 self.work.right.add(path)
             # what was right in a file that is gone is recorded anew, and so is a system's once it has a file of its own
             anew = record.there != there and (record.there or scope != "core")
-            known = {} if anew else record.values
-            unrecorded = {name: value for name, value in keep.items() if known.get(name) != value or name in record.begun}
+            on_record = {**record.untyped, **record.values}
+            record = OptionsRecord() if anew else record
+
+            def missing(name: str, value: str) -> bool:
+                if name in record.begun:
+                    return True
+                if name in typed:
+                    return record.values.get(name) != value
+                if not there and scope != "core":  # it goes by its core's file, whose record says whose the value there is
+                    return False
+                # a default nobody typed decides nothing, so it needs no record
+                return on_record.get(name, options[name].default) != value or (anew and value != options[name].default)
+
+            unrecorded = {name: value for name, value in keep.items() if missing(name, value)}
             if unrecorded:
-                self.work.recorded[path] = (shown, unrecorded, there)
+                self.work.recorded[path] = Recorded(shown, unrecorded, frozenset(typed), there)
             return
+        whys = [[level.effects[name].why if value == level.effects[name].value else None] for name, value in write.items()]
+        whys[0].insert(0, new)
         changes = [
-            KeyChange(place, (name,), value, level.effects[name].where, scoped=level.scoped, why=new or None if not index else None)
-            for index, (name, value) in enumerate(write.items())
+            KeyChange(place, (name,), value, level.effects[name].where, scoped=level.scoped, why="; ".join(filter(None, why)) or None)
+            for (name, value), why in zip(write.items(), whys)
         ]
         before = {name: now if (now := held(name)) is not None else options[name].default for name in write}
         self.work.files.append(FileWork(
             place, path, self.reads.facts.places[place].format, changes, there, {(name,): held(name) for name in write},
-            scoped=level.scoped, options=OptionsFile(keep, before, start.doc.render() if start.doc is not None else b"", starts_as),
+            scoped=level.scoped,
+            options=OptionsFile(keep, frozenset(typed), before, start.doc.render() if start.doc is not None else b"", starts_as),
         ))
         if not there and _in_own_storage(path):
             self._note(f"{shown} will be in {self.work.key}'s own folder under Android/data, where it can't save over a file reap makes:"
@@ -219,16 +255,18 @@ class CoreOptions:
         if doc is None and not broken:
             start = self._one_file(stored)
         settled = _Settled()
+        reaps: dict[str, str] = {}  # what the core's file has of reap's, for a system's file that starts as it
         if start is not None:
             shown = shown_name(self.places["core"], path, first.scoped) if doc is not None or start.doc is None else start.shown
             record = self.recorded.get(path, OptionsRecord())
             record = record if doc is not None else OptionsRecord()  # a file that isn't there holds nothing of yours
             settled = self._settle(first.effects, stored.options, shown, start.get,
-                                   lambda name, typed: record.known(start.get, typed).get(name), lambda each: each.yours)
+                                   lambda name, typed: record.known(start.get, typed).get(name), self._typed(first, path))
+            reaps = {**record.known(start.get, typed=False), **settled.keep}
             self.work.notes += settled.notes
             self.comes_to[first.scoped] = settled.gives
             new = f"starts from {start.shown}" if doc is None and start.doc is not None else ""
-            self._add("core", first, path, doc is not None, stored.options, settled.write, settled.keep, start.get, start, new=new)
+            self._add("core", first, path, doc is not None, stored.options, settled.write, settled.keep, settled.typed, start.get, start, new=new)
 
         def gives(name: str) -> str | None:  # what a system on this core has with no file of its own, once reap is done
             if name in settled.gives:
@@ -239,7 +277,7 @@ class CoreOptions:
         ours = {path.casefold()}
         for level in systems if "content_folder" in self.places else []:
             if folders_off:
-                if start is not None and self._own(level, stored, gives, settled, "", {}).write:
+                if start is not None and self._own(level, stored, gives, settled, reaps, "", {}).write:
                     self.kept_out.append(level.system)
                 continue
             own_path = self._path("content_folder", level.scoped)
@@ -247,52 +285,52 @@ class CoreOptions:
                 continue
             ours.add(own_path.casefold())
             if level.effects:
-                self._system(stored, level, own_path, path, start, settled, gives, cores=doc is not None)
-        if not folders_off:
+                self._system(stored, level, own_path, path, start, settled, gives, reaps, cores=doc is not None)
+        if not folders_off and any(level.wants(stored.options) for level in levels):
             self._others(path, ours)
 
     def _own(
-        self, level: _Level, stored: StoredCore, gives: Callable[[str], str | None], core: _Settled, shown: str,
+        self, level: _Level, stored: StoredCore, gives: Callable[[str], str | None], core: _Settled, reaps: dict[str, str], shown: str,
         known: dict[str, str],
     ) -> _Settled:
         """The values set for a system itself, against what its core's file `gives` it, `known` those on record for the system. One of yours
-        that was right there is left once the core's value is changed on the device, and written once your config changes the core's. A
-        built-in one stands over a value reap wrote for the core, never over one of yours."""
-        own = {name: each for name, each in level.effects.items() if each.where.startswith("systems.")}
+        that was right there is left once the core's value is changed on the device, and written once your config changes the core's. One
+        nobody typed goes over what `reaps` has as reap's in the core's file, never over a choice of yours there."""
+        own = {name: each for name, each in level.effects.items() if each.own}
 
         def record(name: str, typed: bool) -> str | None:
             if not typed:
-                return core.keep.get(name)
+                return reaps.get(name)
             return known.get(name) if core.keep.get(name) != gives(name) else None
 
-        return self._settle(own, stored.options, shown, gives, record, lambda each: each.yours, its_own=False)
+        return self._settle(own, stored.options, shown, gives, record, lambda each: each.typed, its_own=False)
 
     def _system(
         self, stored: StoredCore, level: _Level, path: str, core_path: str, start: _Start | None, core: _Settled,
-        gives: Callable[[str], str | None], cores: bool,
+        gives: Callable[[str], str | None], reaps: dict[str, str], cores: bool,
     ) -> None:
         """One system's file: as any where it's there; else made where a value set for the system isn't what the core's file `gives`
-        it, starting as that file. `cores`: the core's file is on the device."""
+        it, starting as that file, of whose values `reaps` are reap's. `cores`: the core's file is on the device."""
         doc, broken = self._document("content_folder", level.scoped, path)
         shown = shown_name(self.places["content_folder"], path, level.scoped)
         record = self.recorded.get(path, OptionsRecord())
         if doc is not None:
             has = _Start(doc).get
             settled = self._settle(level.effects, stored.options, shown, has, lambda name, typed: record.known(has, typed).get(name),
-                                   lambda each: each.yours and (record.made or each.where.startswith("systems.")))
+                                   self._typed(level, path))
             self.work.notes += settled.notes
             self.comes_to[level.scoped] = settled.gives
-            self._add("content_folder", level, path, True, stored.options, settled.write, settled.keep, has)
+            self._add("content_folder", level, path, True, stored.options, settled.write, settled.keep, settled.typed, has)
             return
         if broken or start is None:  # start: the core's own file can't be read, so nothing says what this one starts as
             return
         core_shown = shown_name(self.places["core"], core_path, Scoped(library_name=stored.library_name))
         # what was right with no file of its own is on record so; a file that held it, the system's or its core's, may be gone since
-        own = self._own(level, stored, gives, core, core_shown, record.values if cores and not record.there else {})
+        own = self._own(level, stored, gives, core, reaps, core_shown, record.values if cores and not record.there else {})
         self.work.notes += own.notes
         self.comes_to[level.scoped] = own.gives  # any other option is as its core's file gives it
         if not own.write:
-            self._add("content_folder", level, path, False, stored.options, {}, own.keep, start.get)
+            self._add("content_folder", level, path, False, stored.options, {}, own.keep, own.typed, start.get)
             return
         write, keep = {}, {name: each.value for name, each in level.effects.items()}  # left or not
         for name, each in level.effects.items():
@@ -301,6 +339,9 @@ class CoreOptions:
             is_there = value is None or value == (before if before is not None else stored.options[name].default)
             if name in own.write or not is_there:  # its own over the core's, which may change in this same run
                 write[name] = value
+        # the copy has the core's other values too, and one of reap's there is still reap's
+        keep |= {name: value for name, value in reaps.items() if name not in keep and name in stored.options and gives(name) == value}
+        typed = {name for name, each in level.effects.items() if each.typed}
         starts = [f"starts from {start.shown}"] if start.doc is not None else []
         if cores or core.write:  # the core's file is there by the time this one is written
             starts = [f"starts as {posixpath.basename(core_path)}"]
@@ -310,7 +351,7 @@ class CoreOptions:
             return core.write[name] if name in own.write and name in core.write else start.get(name)
 
         new = "; ".join([*starts, f"for the games directly in {where}"])
-        self._add("content_folder", level, path, False, stored.options, write, keep, held, start, core_path, new)
+        self._add("content_folder", level, path, False, stored.options, write, keep, typed, held, start, core_path, new)
 
     def _others(self, path: str, ours: set[str]) -> None:
         """The rest of the core's folder: a game's options file, or a folder's that isn't an enabled system's."""
@@ -323,18 +364,26 @@ class CoreOptions:
         for other in others:
             self._note(f"{other} is the options file for the games it covers; reap leaves it")
 
-    def unsized(self, stored: StoredCore, system: str, scoped: Scoped) -> str | None:
-        """Why the frame reap has for a system isn't the one its core draws here, as the end of `the size … isn't known`: an option it
-        goes by (`CoreFrame.at`) has another value than it was read at, in the file its games use once reap is done. `scoped` is the
-        system's file. None where each is as it was read, and where these files aren't looked at yet."""
+    def frame(self, stored: StoredCore, system: str, scoped: Scoped) -> tuple[Native | None, str | None]:
+        """The frame a system's core draws here, None for one with no one size, and why it isn't known, as the end of `the size … isn't
+        known`: an option it goes by (`CoreFrame.at`) has another value than it was read at, in the file its games use once reap is
+        done. An option whose choices are scales, by the core's mapping, multiplies the frame instead. `scoped` is the system's file.
+        The frame is as it was read where these files aren't looked at yet."""
+        native, at = stored.native[system].native, stored.native[system].at
         if self.waits:
-            return None
+            return native, None
         try:
-            values = {name: self._value(stored, scoped, name) for name in stored.native[system].at}
+            values = {name: self._value(stored, scoped, name) for name in at}
         except _Unread as exc:
-            return f": reap can't read {exc}"
-        changed = [f"{name} at {value!r}" for name, value in values.items() if value != stored.native[system].at[name]]
-        return f" with {join_and(changed)}" if changed else None
+            return None, f": reap can't read {exc}"
+        changed = {name: value for name, value in values.items() if value != at[name]}
+        for name, by in self.scales.get(stored.core, {}).items():
+            if name in changed and changed[name] in by:
+                scale = by[changed.pop(name)]
+                native = scaled(native, scale, by[at[name]]) if native is not None else None
+        if changed:
+            return None, f" with {join_and([f'{name} at {value!r}' for name, value in changed.items()])}"
+        return native, None
 
     def _value(self, stored: StoredCore, scoped: Scoped, name: str) -> str | None:
         """An option's value for a system's games once reap is done: from the first of the system's file and its core's that the app
@@ -389,7 +438,9 @@ class CoreOptions:
         work.right |= self.work.right
 
 
-def _levels(apps: Apps, run: DeviceRun, core: str, stored: StoredCore, systems: list[str]) -> list[_Level]:
+def _levels(
+    apps: Apps, settings: dict[str, Setting], run: DeviceRun, app: str, core: str, stored: StoredCore, systems: list[str], screen: Screen | None,
+) -> list[_Level]:
     """A core's level, then each of its systems' that has a folder. A system whose folder has the core's own name shares the
     core's file, which then holds the system's values."""
     folders, library = apps.folders(), stored.library_name
@@ -397,15 +448,18 @@ def _levels(apps: Apps, run: DeviceRun, core: str, stored: StoredCore, systems:
     shares = _shares_core_file(known, folders, library)
 
     def level(system: str | None, folder: str | None = None) -> _Level:
-        effects = effective_options(run.resolved, stored.options, core, system)
-        return _Level(system, folder, Scoped(library_name=library, content_folder=folder), effects)
+        effects, notes = wanted_options(apps, run.resolved, settings, app, core, stored, system, screen)
+        return _Level(system, folder, Scoped(library_name=library, content_folder=folder), effects, tuple(notes))
 
     return [level(shares), *(level(system, folders[system]) for system in known if system != shares)]
 
 
-def core_options(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, missing: bool, roms: str | None) -> CoreOptions:
+def core_options(
+    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork, missing: bool, roms: str | None,
+    screen: Screen | None,
+) -> CoreOptions:
     """The app's options files (docs/topics/writing.md#retroarchs-core-options-files). `missing`: one of the app's own files isn't
-    there yet, so none of these is made."""
+    there yet, so none of these is made. `screen` is what a rule works a value out for."""
     options = CoreOptions(run, reads, work, roms)
     work = options.work
     core_place = options.places.get("core")
@@ -417,7 +471,13 @@ def core_options(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, missin
         stored = apps.core(core)
         if stored is None or stored.options is None:  # one the config can name no option of
             continue
-        known.append((stored, _levels(apps, run, core, stored, [system for system, spec in systems if spec.get("core") == core])))
+        on_core = [system for system, spec in systems if spec.get("core") == core]
+        levels = _levels(apps, settings, run, work.key, core, stored, on_core, screen)
+        options.scales[core] = mapped_scales(apps.core_mapping(core), settings)
+        known.append((stored, levels))
+        for level in levels:
+            label = f"cores.{core}" if level.folder is None else f"systems.{level.system}"
+            work.notes += [f"{work.key} ({label}) {note}" for note in level.notes if level.folder is None or note not in levels[0].notes]
     wanted = [(stored, levels) for stored, levels in known if any(level.effects for level in levels)]
     if missing or any(reads.document(condition.file) is None for condition in conditions(reads.ctx, core_place)):
         options.waits = True
@@ -428,10 +488,14 @@ def core_options(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, missin
     for scope in ("core", "content_folder"):
         if scope in options.places and (switch := switched_off(reads.ctx, options.places[scope], options.given)) is not None:
             options.off[scope] = switch
+    unwritten = [(stored.core, level) for stored, levels in wanted for level in levels if level.wants(stored.options)]
     if "core" in options.off and wanted:
+        if not unwritten:
+            return options
         condition, value = options.off["core"]
         names = dict.fromkeys(
-            each.where.split(".")[1] for _stored, levels in wanted for level in levels for each in level.effects.values()
+            each.where.split(".")[1] if each.where.startswith(("cores.", "systems.")) else core
+            for core, level in unwritten for each in level.effects.values()
         )
         work.notes.append(f"{work.key}: {'/'.join(condition.key)} is {value}, so the options for {join_and(list(names))} aren't written:"
                           " reap doesn't write the one file that then holds every core's")
diff --git c/src/reap/settings/rules.py w/src/reap/settings/rules.py
index dfa570f..cd5ec6b 100644
--- c/src/reap/settings/rules.py
+++ w/src/reap/settings/rules.py
@@ -9,7 +9,7 @@ from collections.abc import Callable
 from dataclasses import dataclass, replace
 from typing import Any
 
-from reap.appdata import Apps, Native, Route, Screen, Setting, StoredScan, find_key, screen_from
+from reap.appdata import Apps, Native, Route, Screen, Setting, StoredCore, StoredScan, find_key, screen_from
 from reap.config.resolve import Resolved
 from reap.config.settings import effective
 from reap.install.wanted import wanted_keys
@@ -22,13 +22,15 @@ class Fit:
     """What a rule goes by besides the settings: the `screen` apps open on, None where the model's hasn't been read, and
     the `native` size the picture is drawn at. That is None where there is no one size: an app that runs many systems, or,
     with `per_game`, one system whose games each have their own. `missing` says why, where reap should know the size and
-    doesn't. `largest` is the most the app's own setting goes up to, where its stored scan lists what it takes."""
+    doesn't. `largest` is the most the app's own setting goes up to, where its stored scan lists what it takes, and `scales` are
+    the ones a core has, lowest first, by its mapping."""
 
     screen: Screen | None = None
     native: Native | None = None
     missing: str | None = None
     largest: int | None = None
     per_game: bool = False
+    scales: tuple[int, ...] | None = None
 
 
 def screen_of(values: dict[str, Any]) -> Screen | None:
@@ -42,6 +44,22 @@ def app_fit(screen: Screen | None, stored: StoredScan | None) -> Fit:
     return Fit(screen, missing="its 1x size isn't known") if stored is None else Fit(screen, stored.facts.native)
 
 
+def scaled(native: Native, scale: int, start: int) -> Native:
+    """A core's frame at a `scale` of its mapping, from the one it draws at the scale it starts at."""
+    width, height = native.size
+    return Native((width // start * scale, height // start * scale), native.aspect)
+
+
+def core_fit(screen: Screen | None, stored: StoredCore, option: str, scales: dict[str, int]) -> Fit:
+    """What a rule goes by for a core: its 1x size, from the frame its systems share, and the `scales` its `option` has, by choice.
+    A core whose systems have no one size between them has none."""
+    sizes = {frame.native for frame in stored.native.values()}
+    native = sizes.pop() if len(sizes) == 1 else None
+    if native is not None and scales:
+        native = scaled(native, 1, scales[stored.options[option].default])
+    return Fit(screen, native, scales=tuple(sorted(scales.values())) or None)
+
+
 def for_route(fit: Fit, route: Route, stored: StoredScan | None) -> Fit:
     """`fit` for a value that goes by `route`: where it's the number itself, no rule gives more than the largest whole number
     the route's key takes, by the stored scan."""
@@ -88,7 +106,7 @@ def _integer_fit(fit: Fit, values: dict[str, Any]) -> Derived:
 def _resolution_fit(fit: Fit, values: dict[str, Any]) -> Derived:
     """The smallest whole multiple of the app's 1x height that reaches display.resolution_target of the height its picture
     is shown at, up to display.resolution_scale_max and to what the app has. Its picture is as high as the screen, or less where the screen is too
-    narrow for the app's shape."""
+    narrow for the app's shape. For a core, of the scales it has up to the ceiling: the lowest that reaches it, else the highest."""
     if fit.native is None:
         return Derived(None)
     width, height = fit.screen.held
@@ -97,9 +115,23 @@ def _resolution_fit(fit: Fit, values: dict[str, Any]) -> Derived:
     most = most if fit.largest is None else min(most, fit.largest)
     reaches = max(1, math.ceil(target * shown / fit.native.size[1]))
     why = f"{reaches} reaches {target} of {round(shown)} lines"
+    if fit.scales is not None:
+        return _of_scales(fit.scales, reaches, most, why)
     return Derived(min(reaches, most), why if reaches <= most else f"{why}; ceiling {most}")
 
 
+def _of_scales(scales: tuple[int, ...], reaches: int, most: int, why: str) -> Derived:
+    fitting = [scale for scale in scales if scale <= most]
+    if not fitting:
+        return Derived(None)
+    scale = next((each for each in fitting if each >= reaches), fitting[-1])
+    if scale > reaches:
+        why = f"{why}; the next it has is {scale}"
+    elif scale < reaches:
+        why = f"{why}; ceiling {most}" if scale == most or scales[-1] > most else f"{why}; it goes up to {scale}"
+    return Derived(scale, why)
+
+
 HANDLERS: dict[str, Callable[[Fit, dict[str, Any]], Derived]] = {"integer_fit": _integer_fit, "resolution_fit": _resolution_fit}
 
 
diff --git c/src/reap/settings/scoped.py w/src/reap/settings/scoped.py
index 882f261..393bbee 100644
--- c/src/reap/settings/scoped.py
+++ w/src/reap/settings/scoped.py
@@ -5,10 +5,10 @@ a frontend's emulator for each enabled system (`_frontend`), and the cores' and
 from __future__ import annotations
 
 import posixpath
-from collections.abc import Callable
+from collections.abc import Callable, Collection
 from dataclasses import dataclass, replace
 
-from reap.appdata import NO_SHADER, Apps, Arrangement, Facts, Mapping, Screen, Setting, StoredCore, find_key
+from reap.appdata import NO_SHADER, Apps, Arrangement, Facts, Mapping, Native, Screen, Setting, StoredCore, find_key
 from reap.config.resolve import Resolved
 from reap.config.settings import InEffect, effective
 from reap.errors import DeviceError
@@ -22,7 +22,7 @@ from reap.settings.wanted import (
     Instruction, KeyChange, Note, Scoped, app_wanted, frontend_changes, rescope, your_folder,
 )
 
-Unsized = Callable[[StoredCore, str, Scoped], str | None]  # reap.settings.options.CoreOptions.unsized
+Drawn = Callable[[StoredCore, str, Scoped], tuple[Native | None, str | None]]  # reap.settings.options.CoreOptions.frame
 
 # A core's and a system's files in a layered stack (writing.md#es-de-and-retroarchs-cores): which ones, from the config
 # and the facts alone, with no device call.
@@ -148,16 +148,16 @@ def _with_settings(
     )
 
 
-def _frame(stored: StoredCore, core: str, system: str, screen: Screen, scoped: Scoped, unsized: Unsized) -> Fit:
-    """What the rules go by for one system: the frame its core draws it at. A pair reap's facts have no entry for wasn't
-    read, which isn't the same as a system with no one size. Nor is the frame known where an option it goes by has another
-    value than it was read at, which `unsized` says."""
+def _frame(stored: StoredCore, core: str, system: str, screen: Screen, scoped: Scoped, drawn: Drawn) -> Fit:
+    """What the rules go by for one system: the frame its core draws it at, which `drawn` gives, or why it isn't known: an option it
+    goes by has another value than it was read at. A pair reap's facts have no entry for wasn't read, which isn't the same as
+    a system with no one size."""
     if system not in stored.native:
         return Fit(screen, missing=f"the size {core} draws {system} at isn't known")
-    frame = stored.native[system]
-    if frame.at and (why := unsized(stored, system, scoped)) is not None:
+    native, why = drawn(stored, system, scoped)
+    if why is not None:
         return Fit(screen, missing=f"the size {core} draws {system} at isn't known{why}")
-    return Fit(screen, frame.native, per_game=frame.native is None)
+    return Fit(screen, native, per_game=native is None)
 
 
 @dataclass(frozen=True)
@@ -214,7 +214,7 @@ def _own_missing(reads: Reads, wanted: list[KeyChange | Instruction | Note], pen
 def _scoped(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
     wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
-    pending: dict[str, str], unsized: Unsized, looks: Looks | None = None,
+    pending: dict[str, str], drawn: Drawn, reach: Collection[str], looks: Looks | None = None,
 ) -> list[KeyChange | Note]:
     """The app's changes in the files of its scoped places, one file per scope value
     (docs/topics/writing.md#es-de-and-retroarchs-cores): a frontend's emulator for each enabled system, and the
@@ -222,8 +222,8 @@ def _scoped(
     isn't there yet, none: a scoped file is created only once the app's first run has made its own files. Then a
     change that would be written (one whose value differs from what applies without the file) gives one note in
     place of the work, its notes included; with none such, the work's notes stand alone. An own file inside a
-    `pending` place isn't asked for: it's neither read nor written until you pick it. `unsized` says why a core's options
-    leave a system with no frame to go by (reap.settings.options). `looks` is the app's looks, for
+    `pending` place isn't asked for: it's neither read nor written until you pick it. `drawn` gives the frame a system's
+    core draws at the options its games get (reap.settings.options), and `reach` holds the settings that reach a core as an option. `looks` is the app's looks, for
     one whose mapping has a shader block: each level's switch goes into that level's changes, and its presets are
     gathered there (reap.settings.shaders)."""
     key, mapping = work.key, work.mapping
@@ -231,7 +231,7 @@ def _scoped(
     got: list[KeyChange | Note] = []
     if mapping.emulator is not None:
         got += _frontend(apps, run, key, mapping)
-    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, screen, unsized, look=not missing, looks=looks)
+    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, screen, drawn, reach, look=not missing, looks=looks)
     if not missing:
         return got
     shaders = looks is not None and looks.wants()
@@ -245,7 +245,7 @@ def _scoped(
 def _layered(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
     wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
-    unsized: Unsized, look: bool, looks: Looks | None = None,
+    drawn: Drawn, reach: Collection[str], look: bool, looks: Looks | None = None,
 ) -> list[KeyChange | Note]:
     """The cores' and systems' settings in a layered stack: for each core of the enabled systems the app runs, the
     file of its `core` place, then each of its systems' files of the `content_folder` place, both the `stack` places
@@ -275,7 +275,7 @@ def _layered(
             continue
         source = facts.places[core_place].keys_from
         levels, no_folder = _levels(apps, settings, run, work, core, stored, on_core, folder_place is not None,
-                                    _below(wanted, source), arrangement, storage, screen, unsized)
+                                    _below(wanted, source), arrangement, storage, screen, drawn, reach)
         located = reads.located(core_place, Scoped(library_name=stored.library_name))
         if located.path is None and located.how == "unknown" and off is not None:
             def holds(key_path: tuple[str, ...], value: str) -> bool:  # none of these files is read: the app's own is what applies
@@ -380,7 +380,7 @@ def _holds_in(reads: Reads, place: str, scoped: Scoped, key: tuple[str, ...], th
 def _levels(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, work: AppWork, core: str, stored: StoredCore,
     systems: list[tuple[str, dict]], per_folder: bool, app_below: dict[tuple[str, tuple[str, ...]], str],
-    arrangement: Arrangement | None, storage: str, screen: Screen | None, unsized: Unsized,
+    arrangement: Arrangement | None, storage: str, screen: Screen | None, drawn: Drawn, reach: Collection[str],
 ) -> tuple[list[_Level], list[Note]]:
     """What reap wants in one core's files, from the config and the facts alone: the core's level first, over the app's
     wanted values (`app_below`), then, for an app with a file `per_folder`, each of its `systems`' over the core's. A
@@ -388,16 +388,18 @@ def _levels(
     where storage ignores case, so the core's file holds the system's values (PokeMini's, whose folder is `pokemini`). A
     system with no folder in the table is a note."""
     key, folders = work.key, apps.folders()
-    library = stored.library_name
+    library, mapping = stored.library_name, apps.core_mapping(core)
+    own = mapping.settings if mapping is not None else {}  # the settings that reach this core
 
     def level(system: str | None, below: dict[tuple[str, tuple[str, ...]], str], scoped: Scoped) -> _Level:
         effects = effective(run.resolved, settings, app=key, core=core, system=system)
         ruled = any(settings[name].rule_for(each.value) is not None for name, each in effects.items() if name in work.mapping.settings)
         fit = Fit(screen)
         if system is not None and screen is not None and ruled:  # else nothing goes by the frame, and no options file is read for it
-            fit = _frame(stored, core, system, screen, scoped, unsized)
+            fit = _frame(stored, core, system, screen, scoped, drawn)
+        passed = {name for name in reach if name in own or not (name in effects and effects[name].where.startswith(("cores.", "systems.")))}
         changes = app_wanted(key, work.mapping, apps.stored(key), settings, effects, arrangement, storage=storage, fit=fit,
-                             raw=work.raw, level=True)
+                             raw=work.raw, level=True, passed=passed)
         name, label = (core, f"cores.{core}") if system is None else (system, f"systems.{system}")
         shader = work.mapping.shader
         return _Level(name, label, scoped, changes, below, effects.get(shader.setting) if shader is not None else None)
diff --git c/src/reap/settings/step.py w/src/reap/settings/step.py
index e0881d8..2965bc3 100644
--- c/src/reap/settings/step.py
+++ w/src/reap/settings/step.py
@@ -32,6 +32,7 @@ from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
 from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same, shown_name
 from reap.settings.formats import FormatError, parse
+from reap.settings.mapped import reached
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
 from reap.settings.options import core_options
 from reap.settings.places import (
@@ -264,14 +265,10 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
             )
     for shown, _text in work.adopt.values():  # a preset that is the config's look already, and not yet on record
         lines.append(f"  {'record':<16} {work.key:<14} {shown} is your config's look already; reap takes it as its own")
-    for shown, values, there in work.recorded.values():  # options that are as wanted already, and not yet on record
-        them = "it" if len(values) == 1 else "them"
-        if not there:
-            lines.append(f"  {'record':<16} {work.key:<14} {shown} isn't needed: {_options(values)} {'is' if len(values) == 1 else 'are'} as"
-                         f" your config gives {them} without it; reap records {them}")
-            continue
-        lines.append(f"  {'record':<16} {work.key:<14} {shown}: {_options(values)} {'is' if len(values) == 1 else 'are'} as your config"
-                     f" gives {them} already; reap records {them}")
+    for each in work.recorded.values():  # options that are as wanted already, and not yet on record
+        are, them = ("is", "it") if len(each.values) == 1 else ("are", "them")
+        shown, so = (each.shown, "already") if each.there else (f"{each.shown} isn't needed", "without it")
+        lines.append(f"  {'record':<16} {work.key:<14} {shown}: {_options(each.values)} {are} as wanted {so}; reap records {them}")
     for copies in work.copies:
         what = f"{_count_files(len(copies.files))} {copies.source} -> {copies.target}"
         lines.append(f"  {'copy':<16} {work.key:<14} {what}")
@@ -434,9 +431,10 @@ class SettingsStep:
 
         raw = raw_wanted(key, (run.values["apps"].get(key) or {}).get("raw"), stored)
         work.raw = [item for item in raw if isinstance(item, KeyChange)]
+        reach = reached(self.apps, run.values, key, stored.facts) if stored is not None else frozenset()
         wanted = app_wanted(
             key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values()),
-            system_files=list(_system_file_folders(run.values, key, yours).values()), fit=fit, raw=raw,
+            system_files=list(_system_file_folders(run.values, key, yours).values()), fit=fit, raw=raw, passed=reach,
         )
         wanted += [_no_folder_known(key, system) for system, _spec in _runs(run.values, key) if system not in table]
         work.notes += [item.text for item in wanted if isinstance(item, Note)]
@@ -457,12 +455,13 @@ class SettingsStep:
             wanted += _system_files(run, reads, work, yours, rom_folders)
             missing = _own_missing(reads, wanted, pending)
             shown_roms = _plain(whole).removeprefix(f"{_plain(storage)}/") if whole is not None else None
-            options = core_options(self.apps, run, reads, work, missing, shown_roms)  # first: the frame a core draws goes by them
+            # first: the frame a core draws goes by them
+            options = core_options(self.apps, self.settings, run, reads, work, missing, shown_roms, fit.screen)
             looks = begin(self.apps, run, reads, work, info)  # an app that takes a look from its own shader pack
             if looks is not None:
                 wanted += looks.for_app(effects, wanted)
             scoped = _scoped(
-                self.apps, self.settings, run, reads, work, wanted, arrangement, storage, fit.screen, pending, options.unsized, looks,
+                self.apps, self.settings, run, reads, work, wanted, arrangement, storage, fit.screen, pending, options.frame, reach, looks,
             )
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
@@ -758,10 +757,10 @@ class SettingsStep:
                 if path in planned.adopt:
                     run.state.record_preset(key, path, written, work.first_install_time)
                     outcomes.append(Outcome(True, f"{key}: {shown} is on record as reap's"))
-            for path, (shown, values, there) in now.recorded.items():  # as the config wants them already, by the time apply looked
+            for path, each in now.recorded.items():  # as wanted already, by the time apply looked
                 if path in planned.recorded or any(file.path == path for file in planned.files):
-                    run.state.record_options(key, path, values, work.first_install_time, there=there)
-                    outcomes.append(Outcome(True, f"{key}: {_options(values)} of {shown} on record"))
+                    run.state.record_options(key, path, each.values, each.typed, work.first_install_time, there=each.there)
+                    outcomes.append(Outcome(True, f"{key}: {_options(each.values)} of {each.shown} on record"))
         return outcomes, lost
 
     def _await_unpack(
@@ -849,6 +848,6 @@ class SettingsStep:
             run.state.record_preset(*record)
             return Outcome(True, f"{work.key}: wrote {file.shown}")
         if file.options is not None:
-            run.state.record_options(work.key, file.path, file.options.records, work.first_install_time, made=made)
+            run.state.record_options(work.key, file.path, file.options.records, file.options.typed, work.first_install_time, made=made)
         count = len(file.changes)
         return Outcome(True, f"{work.key}: wrote {count} key{'' if count == 1 else 's'} in {file.shown}")
diff --git c/src/reap/settings/wanted.py w/src/reap/settings/wanted.py
index 31b9b67..0224978 100644
--- c/src/reap/settings/wanted.py
+++ w/src/reap/settings/wanted.py
@@ -6,6 +6,7 @@ controller facts in the arrangement device.controller_mode sets. Folders reach a
 from __future__ import annotations
 
 import re
+from collections.abc import Collection
 from dataclasses import dataclass, replace
 from typing import Any, Iterator
 
@@ -262,16 +263,16 @@ def _unrouted(mapping: Mapping, settings: dict[str, Setting], shape: str) -> Ite
 
 
 def _no_key_notes(
-    app: str, mapping: Mapping, settings: dict[str, Setting], effective: _Effective, shape: str
+    app: str, mapping: Mapping, settings: dict[str, Setting], effective: _Effective, shape: str, passed: Collection[str]
 ) -> list[Note]:
     """A note for each setting the app has no route for, where the value in effect is one you set: a built-in one the app
-    can't take is passed over. An app that routes no hotkey at all gets one note for its hotkeys instead
+    can't take is passed over, and so is one that is `passed` on to a core. An app that routes no hotkey at all gets one note for its hotkeys instead
     (docs/topics/writing.md#a-setting-an-app-cant-express)."""
     no_hotkeys = not any(name.startswith("hotkeys.") for name in mapping.settings)
     got: list[Note] = []
     hotkeys_noted = False
     for name in _unrouted(mapping, settings, shape):
-        if name not in effective or not effective[name].yours:
+        if name not in effective or not effective[name].yours or name in passed:
             continue
         if settings[name].type == "shader" and effective[name].value == NO_SHADER:  # no shader is what it has already
             continue
@@ -451,13 +452,15 @@ def app_wanted(
     fit: Fit = Fit(),
     raw: list[KeyChange | Instruction | Note] | None = None,
     level: bool = False,
+    passed: Collection[str] = (),
 ) -> list[KeyChange | Instruction | Note]:
     """What `app` should hold for the values in `effective`, in this order: each route in the mapping's order, a note
     for each setting of yours it has no route for (one for all its hotkeys when it routes none), then its binds. A setting
     with no value is left alone. A mapping's `by_hand` block gives one instruction per setting instead, its folders on
     `storage`, and its ROM and system-files folders the ones in `roms` and `system_files`, where there are any. A derived
     value goes through its rule first, by `fit`: one the rule can't work out leaves its setting alone. `raw` is what the app's own keys in the
-    config ask for (reap.settings.raw), which go over the settings; `level` is for a core's or a system's values."""
+    config ask for (reap.settings.raw), which go over the settings; `level` is for a core's or a system's values. `passed` are the settings that reach a core as one of its
+    own options (reap.settings.mapped), so that no note says there is no key for them."""
     if mapping.by_hand is not None:
         return _by_hand(app, mapping.by_hand, settings, effective, storage, roms or [], system_files or [], fit)
     shape = _shape(mapping, stored)
@@ -505,7 +508,7 @@ def app_wanted(
         elif isinstance(change, Instruction):
             change = replace(change, yours=effective[name].yours)
         got.append(change)
-    got += _no_key_notes(app, mapping, settings, effective, shape)
+    got += _no_key_notes(app, mapping, settings, effective, shape, passed)
     got += _binds(app, mapping, stored, effective, arrangement)
     got = _with_pad_names(mapping, settings, got, arrangement)
     got = _with_raw(app, mapping, got, raw or [], effective, level)
diff --git c/src/reap/state.py w/src/reap/state.py
index dd8f692..0edddf0 100644
--- c/src/reap/state.py
+++ w/src/reap/state.py
@@ -4,7 +4,7 @@ from __future__ import annotations
 
 import json
 import os
-from collections.abc import Callable
+from collections.abc import Callable, Collection
 from dataclasses import dataclass, field
 from datetime import datetime, timezone
 from pathlib import Path
@@ -32,20 +32,21 @@ def write_json_atomic(path: Path, data, *, indent: int | None = 2) -> None:
 class OptionsRecord:
     """What reap knows of one core options file: `values`, by option, the value it last wrote there or found there as wanted; `made`,
     whether it made the file; `there`, whether the file was there then, since a value can be right without one; `begun`, each option of a write it never saw finished, with the value before and the one to come; and
-    `dropped`, the value of each that your config has stopped naming: what tells a value of reap's own, and not one to hold you to."""
+    `untyped`, the value of each that nobody typed for that file, or that your config has stopped naming: what tells a value of reap's
+    own, and not one to hold you to."""
 
     values: dict[str, str] = field(default_factory=dict)
     made: bool = False
     begun: dict[str, tuple[str | None, str]] = field(default_factory=dict)
-    dropped: dict[str, str] = field(default_factory=dict)
+    untyped: dict[str, str] = field(default_factory=dict)
     there: bool = True
 
     def known(self, held: Callable[[str], str | None], typed: bool) -> dict[str, str]:
         """What counts as on record for a value you `typed`, or for one nobody did: `values`, with each option of an unfinished write
         that the file, by what it `held`, has another value for than before it: that write landed, whatever the value is now. For a
-        value nobody typed, `dropped` too."""
+        value nobody typed, `untyped` too."""
         landed = {name: new for name, (old, new) in self.begun.items() if (now := held(name)) is not None and now != old}
-        return {**({} if typed else self.dropped), **self.values, **landed}
+        return {**({} if typed else self.untyped), **self.values, **landed}
 
 
 class DeviceState:
@@ -173,7 +174,7 @@ class DeviceState:
         return {
             path: OptionsRecord(
                 dict(record["values"]), record["made"], {name: (old, new) for name, (old, new) in record.get("begun", {}).items()},
-                dict(record.get("dropped", {})), record["there"],
+                dict(record.get("untyped", {})), record["there"],
             )
             for path, record in entry.get("files", {}).items()
         }
@@ -198,28 +199,29 @@ class DeviceState:
         begun.update({name: list(change) for name, change in changes.items()})
 
     def record_options(
-        self, app: str, path: str, values: dict[str, str], first_install_time: str | None, made: bool = False, there: bool = True
+        self, app: str, path: str, values: dict[str, str], typed: Collection[str], first_install_time: str | None, made: bool = False,
+        there: bool = True,
     ) -> None:
-        """The options reap wrote in a file, or found as wanted, over those on record; not `there`, they are right with no file, and
-        what a file had before is forgotten."""
+        """The options reap wrote in a file, or found as wanted, over those on record, with which of them somebody `typed` for it; not
+        `there`, they are right with no file, and what a file had before is forgotten."""
         record = self._options(app, path, first_install_time, made)
         if record["there"] and not there:
             record = self._options(app, path, first_install_time, made=True)  # a new record
-        record["values"].update(values)
         record.update({"at": now(), "there": there, "made": record["made"] and there})
-        for name in values:
-            for past in ("begun", "dropped"):
+        for name, value in values.items():
+            for past in ("values", "untyped", "begun"):
                 record.get(past, {}).pop(name, None)
+            (record["values"] if name in typed else record.setdefault("untyped", {}))[name] = value
 
-    def keep_options(self, app: str, in_effect: dict[str, frozenset[str]], first_install_time: str | None) -> None:
-        """Of each file in `in_effect`, only the options named there stay in the record's `values`: one taken out of the config is new when
-        you put it back, whatever became of a write of it."""
+    def keep_options(self, app: str, in_effect: dict[str, dict[str, bool]], first_install_time: str | None) -> None:
+        """Of each file in `in_effect`, only the options you typed there, those with true, stay in the record's `values`: one taken out of the
+        config is new when you put it back, whatever became of a write of it."""
         entry = self.data["options"].get(app) or {}
         for path, names in in_effect.items() if entry.get("first_install_time") == first_install_time else ():
             if path in entry.get("files", {}):
                 record = entry["files"][path]
-                for name in [name for name in record["values"] if name not in names]:
-                    record.setdefault("dropped", {})[name] = record["values"].pop(name)
+                for name in [name for name in record["values"] if not names.get(name)]:
+                    record.setdefault("untyped", {})[name] = record["values"].pop(name)
                 for name in [name for name in record.get("begun", {}) if name not in names]:
                     del record["begun"][name]
 
diff --git c/tests/test_settings_mapped.py w/tests/test_settings_mapped.py
new file mode 100644
index 0000000..0fdefc3
--- /dev/null
+++ w/tests/test_settings_mapped.py
@@ -0,0 +1,346 @@
+"""A setting that reaches a core's own option (docs/topics/settings.md#a-setting-that-reaches-a-cores-option), through the settings step:
+a made-up handheld with RetroArch set up, the shipped cores' facts and mappings, and a screen of the test's choosing."""
+
+import re
+
+import pytest
+
+from reap.settings.mapped import reached
+from reap.settings.step import SettingsStep
+from tests.test_settings_options import (
+    APPS, CFG, CFG_PATH, CONFIG, NONE, READ, RETROARCH, WRITE, bench, install, lines, nova_device, opt, planned,
+)
+
+N64, JAGUAR, SATURN, SNES = "nintendo_64", "atari_jaguar", "sega_saturn", "nintendo_snes"
+SIZE, INTERNAL, MODE = "mupen64plus-43screensize", "virtualjaguar_internal_resolution", "yabasanshiro_resolution_mode"
+N64_OPT, JAGUAR_OPT, SATURN_OPT = (f"{CONFIG}/{name}/{name}.opt" for name in ("Mupen64Plus-Next", "Virtual Jaguar", "YabaSanshiro"))
+N64_SHOWN, JAGUAR_SHOWN, SATURN_SHOWN = (f"{name}/{name}.opt" for name in ("Mupen64Plus-Next", "Virtual Jaguar", "YabaSanshiro"))
+FULL_HD, NOVA_SCREEN = (1920, 1080), (1280, 960)
+RP5 = {"resolution_scale": "auto", "resolution_target": 0.95, "resolution_scale_max": 2}  # what the 865's profile sets
+GEN_2 = {"resolution_scale": "auto", "resolution_target": 1.5, "resolution_scale_max": 4}  # and the 8 Gen 2's
+
+
+def config(display=None, own=None, cores="", systems=(N64, JAGUAR, SATURN)):
+    """The systems enabled, `display` settings for every app, `own` what a system's entry holds beside, by system, and `cores`."""
+    entries = ", ".join(f"{system}: {{enabled: true{', ' + own[system] if own and system in own else ''}}}" for system in systems)
+    folders = "folders: {roms: ROMs, saves: none, states: none}"
+    shown = "".join(f", {name}: {value}" for name, value in (display or {}).items())
+    return f"system_set: none\nsettings: {{{folders}, display: {{aspect: original{shown}}}}}\nsystems: {{{entries}}}\ncores: {{{cores}}}\n"
+
+
+def scale(value):
+    return f"settings: {{display: {{resolution_scale: {value}}}}}"
+
+
+def handheld(tmp_path, text, files=None, cfg=b"", dev=None, held=FULL_HD, built_in=("settings",)):
+    """`built_in`: the levels whose resolution settings count as built in, as a chipset's profile gives them."""
+    if dev is None:
+        dev = nova_device()
+        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
+        dev.remote_files[CFG_PATH] = CFG + b'auto_overrides_enable = "true"\n' + cfg
+        dev.remote_dirs.add(CONFIG)
+    dev.remote_files.update(files or {})
+    b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config=text, step=SettingsStep(apps=APPS), held=held)
+    theirs = {path for path in b.run.resolved.yours if path[-1].startswith("resolution_") and ".".join(path[:-2]) in built_in}
+    object.__setattr__(b.run.resolved, "yours", b.run.resolved.yours - theirs)
+    return b
+
+
+def again(b, text, files=None, **how):
+    return handheld(b.ws.root, text, files, dev=b.dev, **how)
+
+
+def plan_of(b):
+    return b.step.plan(b.run, b.earlier)
+
+
+def apply(b):
+    plan = plan_of(b)
+    b.step.apply(b.run, plan, b.earlier)
+    b.run.state.save()
+    return plan
+
+
+def said(plan):
+    """The notes on an option or the resolution."""
+    return [note for note in plan.notes if ".opt" in note or "resolution" in note or "option" in note]
+
+
+def quiet(plan):
+    return (lines(plan), said(plan)) == ([], []) and not plan.failed
+
+
+# What `auto` comes to
+
+def test_auto_on_an_865_doubles_the_jaguar_and_leaves_the_n64_and_the_saturn(tmp_path):
+    b = handheld(tmp_path, config(RP5))
+    plan = apply(b)
+    assert lines(plan) == [f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x' (5 reaches 0.95 of 1080 lines; ceiling 2)"]
+    assert said(plan) == [] and [path for path in b.dev.remote_files if path.endswith(".opt")] == [JAGUAR_OPT]
+    assert b.dev.remote_files[JAGUAR_OPT] == opt(**{INTERNAL: "2x"})
+    assert quiet(plan_of(again(b, config(RP5))))
+
+
+def test_auto_on_an_8_gen_2_goes_up_to_each_cores_most_and_the_ceiling(tmp_path):
+    plan = plan_of(handheld(tmp_path, config(GEN_2), held=NOVA_SCREEN))
+    assert lines(plan) == [
+        f"set retroarch {N64_SHOWN} (new) {SIZE} (absent) -> '1280x960' (6 reaches 1.5 of 960 lines; ceiling 4)",
+        f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x' (6 reaches 1.5 of 960 lines; it goes up to 2)",
+    ]
+
+
+@pytest.mark.parametrize("display", [RP5, GEN_2, {}])
+def test_with_no_screen_read_or_no_setting_nothing_reaches_a_core(tmp_path, display):
+    b = handheld(tmp_path, config(display), held=None if display else FULL_HD)
+    assert quiet(plan_of(b)) and not any(path.endswith(".opt") for path in b.dev.reads)
+
+
+def test_a_ceiling_for_one_core_or_one_system_bounds_auto_there(tmp_path):
+    one = "settings: {display: {resolution_scale_max: 1}}"
+    assert quiet(plan_of(handheld(tmp_path, config(RP5, cores=f"virtualjaguar: {{{one}}}"))))
+    plan = plan_of(handheld(tmp_path / "system", config(RP5, own={JAGUAR: one})))  # its own file goes back to 1x
+    assert [line.split(" (for")[0].split(" (starts")[0] for line in lines(plan)] == [
+        f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x' (5 reaches 0.95 of 1080 lines; ceiling 2)",
+        f"set retroarch Virtual Jaguar/atarijaguar.opt (new) {INTERNAL} '2x' -> '1x'",
+    ]
+
+
+def test_a_worked_out_size_never_goes_over_one_chosen_on_the_device(tmp_path):
+    config_, chosen = config(GEN_2, systems=(N64,)), opt(**{SIZE: "960x720"})
+    b = handheld(tmp_path, config_, {N64_OPT: chosen}, held=NOVA_SCREEN)
+    left = f"retroarch: {N64_SHOWN} {SIZE} is '960x720' on the device (reap works out '1280x960'); reap leaves it"
+    assert lines(apply(b)) == [] and said(plan_of(again(b, config_, held=NOVA_SCREEN))) == [left]
+    b = again(b, config_, {N64_OPT: opt(**{SIZE: "640x480"})}, held=NOVA_SCREEN)  # the default: nobody's choice
+    assert lines(apply(b)) == [f"set retroarch {N64_SHOWN} {SIZE} '640x480' -> '1280x960' (6 reaches 1.5 of 960 lines; ceiling 4)"]
+    assert quiet(plan_of(again(b, config_, held=NOVA_SCREEN)))
+    b = again(b, config_, {N64_OPT: chosen}, held=NOVA_SCREEN)  # and then changed there
+    assert lines(plan_of(b)) == [] and "was changed on the device ('960x720'; reap works out '1280x960')" in said(plan_of(b))[0]
+
+
+def test_a_ceiling_corrected_later_changes_reaps_own_value(tmp_path):
+    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
+    apply(b)
+    lower = config({**GEN_2, "resolution_scale_max": 2}, systems=(N64,))
+    b = again(b, lower, held=NOVA_SCREEN)
+    assert lines(apply(b)) == [f"set retroarch {N64_SHOWN} {SIZE} '1280x960' -> '640x480' (6 reaches 1.5 of 960 lines; ceiling 2)"]
+    b = again(b, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
+    assert len(lines(apply(b))) == 1 and b.dev.remote_files[N64_OPT] == opt(**{SIZE: "1280x960"})  # back up again: still reap's
+
+
+def test_naming_the_option_writes_it_over_a_size_reap_left(tmp_path):
+    """Though the value named is the one reap wrote before: nobody had typed it."""
+    b = handheld(tmp_path, config(RP5, systems=(JAGUAR,)))
+    apply(b)
+    b = again(b, config(RP5, systems=(JAGUAR,)), {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})
+    assert "is back at its default ('1x'; reap works out '2x')" in said(plan_of(b))[0] and lines(plan_of(b)) == []
+    named = config(RP5, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 2x}}}}")
+    b = again(b, named)
+    assert lines(apply(b)) == [f"set retroarch {JAGUAR_SHOWN} {INTERNAL} '1x' -> '2x'"]
+    b = again(b, named, {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})  # yours now, so a change there is left
+    assert lines(plan_of(b)) == [] and "your config gives '2x'" in said(plan_of(b))[0]
+
+
+def test_a_value_reap_worked_out_and_you_then_name_goes_on_record_as_yours(tmp_path):
+    b = handheld(tmp_path, config(RP5, systems=(JAGUAR,)))
+    apply(b)
+    named = config(RP5, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 2x}}}}")
+    b = again(b, named)
+    assert lines(apply(b)) == [f"record retroarch {JAGUAR_SHOWN}: 1 option is as wanted already; reap records it"]
+    b = again(b, named, {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})
+    assert lines(plan_of(b)) == [] and len(said(plan_of(b))) == 1
+
+
+# A number you set
+
+def test_a_number_for_every_app_reaches_the_cores_that_have_it(tmp_path):
+    b = handheld(tmp_path, config({"resolution_scale": 3}, systems=(N64, JAGUAR, SATURN, SNES)), built_in=())
+    plan = apply(b)
+    assert lines(plan) == [f"set retroarch {N64_SHOWN} (new) {SIZE} (absent) -> '960x720'"]
+    assert said(plan) == [f"retroarch (cores.{core}) display.resolution_scale: it has no 3" for core in ("virtualjaguar", "yabasanshiro")]
+    assert lines(plan_of(again(b, config({"resolution_scale": 3}), built_in=()))) == []
+
+
+def test_a_number_is_written_with_no_screen_and_with_no_one_size(tmp_path):
+    b = handheld(tmp_path, config(cores=f"yabasanshiro: {{{scale(4)}}}"), held=None)
+    assert lines(plan_of(b)) == [f"set retroarch {SATURN_SHOWN} (new) {MODE} (absent) -> '4x'"]
+
+
+def test_a_number_goes_past_the_ceiling_and_over_the_devices_size_the_first_time(tmp_path):
+    text = config(RP5, systems=(N64,), cores=f"mupen64plus_next: {{{scale(5)}}}")
+    b = handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "960x720"})})
+    assert lines(apply(b)) == [f"set retroarch {N64_SHOWN} {SIZE} '960x720' -> '1600x1200'"]
+    b = again(b, text, {N64_OPT: opt(**{SIZE: "960x720"})})
+    assert lines(plan_of(b)) == [] and "was changed on the device ('960x720'; your config gives '1600x1200')" in said(plan_of(b))[0]
+
+
+@pytest.mark.parametrize("own, cores, systems, notes", [
+    (None, "", (SNES,), ["retroarch display.resolution_scale: no key for it"]),  # nothing here takes it
+    (None, "", (SNES, N64), []),  # it reaches a core, and is set for neither the SNES nor its core
+    (None, f"snes9x: {{{scale(2)}}}", (SNES, N64), ["retroarch (cores.snes9x) display.resolution_scale: no key for it"]),
+    ({SNES: scale(2)}, "", (SNES, N64), [f"retroarch (systems.{SNES}) display.resolution_scale: no key for it"]),
+])
+def test_a_core_with_no_mapping_says_so_only_for_a_value_set_for_it(tmp_path, own, cores, systems, notes):
+    assert said(plan_of(handheld(tmp_path, config({"resolution_scale": 2}, own, cores, systems), built_in=()))) == notes
+
+
+# Which wins
+
+OPTION = f"options: {{{SIZE}: 1440x1080}}"
+CORES = "mupen64plus_next: {%s}"
+WINS = [  # the system's entry, the core's, the scale for every app: what the core's file and the system's hold, None for no file, and the notes
+    (OPTION, scale(2), 3, None, "1440x1080", [("systems.nintendo_64", "systems.nintendo_64.options")]),
+    (scale(4), OPTION, 3, "1440x1080", "1280x960", [("cores.mupen64plus_next", "cores.mupen64plus_next.options")]),
+    ("", OPTION, 3, "1440x1080", None, [("cores.mupen64plus_next", "cores.mupen64plus_next.options")]),
+    ("", scale(4), 3, "1280x960", None, []),
+    ("", "", 3, "960x720", None, []),
+    (scale(4), "", 3, "960x720", "1280x960", []),
+    (f"{OPTION}, {scale(4)}", "", 3, "960x720", "1440x1080", [("systems.nintendo_64", "systems.nintendo_64.options")]),
+]
+
+
+@pytest.mark.parametrize("own, core, every, cores_file, systems_file, notes", WINS)
+def test_the_more_specific_level_wins_and_at_one_level_the_option(tmp_path, own, core, every, cores_file, systems_file, notes):
+    text = config({"resolution_scale": every}, {N64: own} if own else None, CORES % core if core else "", (N64,))
+    b = handheld(tmp_path, text, built_in=())
+    plan = apply(b)
+    held = {path: content.decode() for path, content in b.dev.remote_files.items() if path.endswith(".opt")}
+    folders = f"{CONFIG}/Mupen64Plus-Next/n64.opt"
+    assert held == {path: f'{SIZE} = "{value}"\n' for path, value in ((N64_OPT, cores_file), (folders, systems_file)) if value}
+    assert said(plan) == [f"retroarch ({level}) display.resolution_scale: {option} sets {SIZE} instead" for level, option in notes]
+    assert lines(plan_of(again(b, text, built_in=()))) == []
+
+
+def test_an_option_of_yours_beats_a_built_in_setting_at_any_level_with_no_note(tmp_path):
+    text = config(RP5, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 1x}}}}")
+    plan = plan_of(handheld(tmp_path, text))
+    assert [line.split()[0] for line in lines(plan)] == ["record"] and said(plan) == []
+    text = config(own={JAGUAR: scale(2)}, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 1x}}}}")
+    assert [line.split()[0] for line in lines(plan_of(handheld(tmp_path / "s", text, built_in=("systems.atari_jaguar.settings",))))] == ["record"]
+
+
+def test_a_scale_the_core_hasnt_got_leaves_an_option_named_less_specifically(tmp_path):
+    text = config(own={JAGUAR: scale(3)}, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 2x}}}}")
+    plan = plan_of(handheld(tmp_path, text))
+    assert lines(plan) == [f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x'"]
+    assert said(plan) == ["retroarch (systems.atari_jaguar) display.resolution_scale: it has no 3"]
+
+
+# The frame at a mapped scale
+
+def whole(plan):
+    found = [re.match(r"  set +retroarch +(\S.*\.cfg) +video_scale_integer .* -> (.*)", line) for line in plan.lines]
+    return [each.groups() for each in found if each]
+
+
+def whole_notes(plan):
+    return [note for note in plan.notes if "integer_scale" in note]
+
+
+def test_whole_steps_go_on_working_as_the_resolution_changes(tmp_path):
+    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
+    plan = plan_of(b)
+    assert whole(plan) == [("Mupen64Plus-Next/n64.cfg", "'true'   (1x is 100.0% of the screen)")] and whole_notes(plan) == []
+    wide = f"mupen64plus_next: {{{scale(3)}}}"
+    plan = plan_of(handheld(tmp_path / "3", config(RP5, systems=(N64,), cores=wide), cfg=b'video_scale_integer = "true"\n'))
+    assert whole(plan) == [("Mupen64Plus-Next/n64.cfg", "'false'   (1x is 66.7% of the screen)")] and whole_notes(plan) == []
+
+
+def test_a_size_chosen_on_the_device_counts_where_it_is_a_scale(tmp_path):
+    text = config(systems=(N64,))
+    plan = plan_of(handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "1280x960"})}, held=NOVA_SCREEN))
+    assert whole(plan) == [("Mupen64Plus-Next/n64.cfg", "'true'   (1x is 100.0% of the screen)")]
+    unknown = "retroarch (systems.nintendo_64) display.integer_scale: the size mupen64plus_next draws nintendo_64 at isn't known with "
+    for index, (values, why) in enumerate([
+        ({SIZE: "1440x1080"}, f"{SIZE} at '1440x1080'"),  # a choice that is no scale
+        ({SIZE: "1280x960", "mupen64plus-aspect": "16:9"}, "mupen64plus-aspect at '16:9'"),  # another option the size goes by
+    ]):
+        plan = plan_of(handheld(tmp_path / str(index), text, {N64_OPT: opt(**values)}, held=NOVA_SCREEN))
+        assert (whole(plan), whole_notes(plan)) == ([], [unknown + why])
+
+
+def test_the_saturn_at_a_scale_still_has_a_size_for_each_game(tmp_path):
+    share = "settings: {display: {integer_scale: true}}"
+    text = config(own={SATURN: share}, systems=(SATURN,), cores=f"yabasanshiro: {{{scale(2)}}}")
+    plan = plan_of(handheld(tmp_path, text, cfg=b'video_scale_integer = "true"\n'))
+    assert whole(plan) == [("YabaSanshiro/saturn.cfg", "'false'   (its games each have their own size)")] and whole_notes(plan) == []
+
+
+# Where no option is written
+
+def test_with_one_file_for_every_core_only_a_value_that_would_be_written_is_said(tmp_path):
+    one = b'global_core_options = "true"\n'
+    assert said(plan_of(handheld(tmp_path, config(RP5, systems=(N64,)), cfg=one))) == []
+    (note,) = said(plan_of(handheld(tmp_path / "jaguar", config(RP5), cfg=one)))
+    assert note.startswith("retroarch: global_core_options is true, so the options for virtualjaguar aren't written")
+
+
+def test_a_games_own_file_is_no_news_where_reap_wants_nothing_but_the_default(tmp_path):
+    files = {f"{CONFIG}/Mupen64Plus-Next/Mario.opt": b"", f"{CONFIG}/Virtual Jaguar/Tempest.opt": b""}
+    plan = plan_of(handheld(tmp_path, config(RP5), files))
+    assert said(plan) == [f"retroarch: {CONFIG}/Virtual Jaguar/Tempest.opt is the options file for the games it covers; reap leaves it"]
+
+
+def test_reaps_value_in_a_copy_of_the_cores_file_is_still_reaps(tmp_path):
+    """The core's own scale, in the file a system's starts as, is no choice of yours once a rule wants another there."""
+    aspect = "options: {mupen64plus-aspect: '16:9'}"
+    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
+    apply(b)
+    off = {**GEN_2}
+    del off["resolution_scale"]  # nothing wants a size while the system's file is made
+    b = again(b, config(off, {N64: aspect}, systems=(N64,)), held=NOVA_SCREEN)
+    apply(b)
+    folders = f"{CONFIG}/Mupen64Plus-Next/n64.opt"
+    assert b.dev.remote_files[folders] == opt(**{SIZE: "1280x960", "mupen64plus-aspect": "16:9"})
+    b = again(b, config({**GEN_2, "resolution_scale_max": 3}, {N64: aspect}, systems=(N64,)), held=NOVA_SCREEN)
+    plan = apply(b)
+    assert sum(f"{SIZE} '1280x960' -> '960x720'" in line for line in lines(plan)) == 2 and said(plan) == []
+
+
+# When the device, the config and the record disagree
+
+def test_a_size_put_back_to_the_default_is_left_for_a_system_with_a_ceiling_of_its_own(tmp_path):
+    text = config(RP5, {JAGUAR: "settings: {display: {resolution_scale_max: 2}}"}, systems=(JAGUAR,))
+    b = handheld(tmp_path, text)
+    apply(b)
+    b = again(b, text, {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})  # in RetroArch's menu
+    assert lines(plan_of(b)) == [] and len(said(plan_of(b))) == 1
+
+
+def test_reaps_value_for_the_core_is_no_choice_of_yours_once_only_a_system_wants_one(tmp_path):
+    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
+    apply(b)
+    own = {N64: "settings: {display: {resolution_scale: auto}}"}
+    rest = {"resolution_target": 1.5, "resolution_scale_max": 3}
+    plan = plan_of(again(b, config(rest, own, systems=(N64,)), held=NOVA_SCREEN))
+    assert len(lines(plan)) == 1 and f"{SIZE} '1280x960' -> '960x720'" in lines(plan)[0] and said(plan) == []
+
+
+def test_a_default_reap_works_out_ends_an_older_record_of_the_file(tmp_path):
+    hle = "yabasanshiro_force_hle_bios"
+    b = handheld(tmp_path, config(own={SATURN: scale(4)}, systems=(SATURN,)), {SATURN_OPT: opt(**{MODE: "4x"})}, built_in=())
+    apply(b)
+    text = config(own={SATURN: f"options: {{{hle}: disabled}}"}, cores=f"yabasanshiro: {{options: {{{MODE}: original}}}}", systems=(SATURN,))
+    files = {f"{CONFIG}/YabaSanshiro/saturn.opt": opt(**{MODE: "original", hle: "disabled"}), SATURN_OPT: opt(**{MODE: "original"})}
+    b = again(b, text, files, built_in=())
+    apply(b)
+    assert quiet(plan_of(again(b, text, built_in=())))
+
+
+def test_auto_you_typed_yourself_is_still_worked_out(tmp_path):
+    text = config({"resolution_scale": "auto"}, systems=(N64, SATURN))
+    b = handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "960x720"})}, held=NOVA_SCREEN, built_in=())
+    plan = plan_of(b)
+    assert lines(plan) == [] and len(said(plan)) == 1 and "reap works out '1280x960'" in said(plan)[0]
+
+
+def test_auto_you_typed_for_one_system_leaves_a_size_chosen_in_its_cores_file(tmp_path):
+    text = config({"resolution_target": 1.5}, {N64: scale("auto")}, systems=(N64,))
+    b = handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "960x720"})}, held=NOVA_SCREEN, built_in=())
+    assert lines(plan_of(b)) == [] and len(said(plan_of(b))) == 1
+
+
+def test_a_core_left_from_another_emulator_isnt_reached(tmp_path):
+    values = {"systems": {N64: {"enabled": True, "emulator": "dolphin", "core": "mupen64plus_next"}}}
+    assert reached(APPS, values, "dolphin", APPS.stored("dolphin").facts) == frozenset()
+    values["systems"][N64]["emulator"] = "retroarch"
+    assert reached(APPS, values, "retroarch", APPS.stored("retroarch").facts) == {"display.resolution_scale"}
diff --git c/tests/test_settings_options.py w/tests/test_settings_options.py
index b08eaf1..e82fc47 100644
--- c/tests/test_settings_options.py
+++ w/tests/test_settings_options.py
@@ -121,7 +121,7 @@ def test_a_wanted_default_makes_no_file_and_is_put_on_record_once(tmp_path):
     config = GB + f"cores: {{gambatte: {{options: {{{COLOR}: disabled}}}}}}\n"
     b = handheld(tmp_path, config)
     plan, outcomes = apply(b)
-    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt isn't needed: 1 option is as your config gives it without it; reap records it"]
+    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt isn't needed: 1 option is as wanted without it; reap records it"]
     assert [each.message for each in outcomes] == ["retroarch: 1 option of Gambatte/Gambatte.opt on record"]
     assert GAMBATTE not in b.dev.remote_files and quiet(again(b, config))
     b = again(b, config, {GAMBATTE: opt(**{COLOR: "auto"})})  # then chosen in RetroArch's menu
@@ -184,7 +184,7 @@ def test_the_devices_value_written_in_the_config_ends_the_note_and_is_on_record(
     apply(b)
     b = again(b, gambatte("GB - Light"), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - Light"})})
     plan, _outcomes = apply(b)
-    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt: 1 option is as your config gives it already; reap records it"]
+    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt: 1 option is as wanted already; reap records it"]
     assert plan.changes and notes(plan) == [] and quiet(again(b, gambatte("GB - Light")))  # a record alone is a change to apply
     b = again(b, gambatte("GB - Light"), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
     assert lines(plan_of(b)) == []  # changed again after: left
@@ -426,7 +426,7 @@ def test_a_systems_own_value_holds_while_its_cores_changes_in_the_same_run(tmp_p
 def test_a_systems_value_on_record_is_left_once_its_cores_file_is_changed_on_the_device(tmp_path):
     b = handheld(tmp_path, genesis(), {GENESIS: opt(**{FILTER: "enabled"})})
     assert lines(apply(b)[0]) == [
-        "record retroarch Genesis Plus GX/gamegear.opt isn't needed: 1 option is as your config gives it without it; reap records it"
+        "record retroarch Genesis Plus GX/gamegear.opt isn't needed: 1 option is as wanted without it; reap records it"
     ]
     b = again(b, genesis(), {GENESIS: opt(**{FILTER: "disabled"})})  # in the menu, in a game on this core
     plan, _outcomes = apply(b)
@@ -437,6 +437,16 @@ def test_a_systems_value_on_record_is_left_once_its_cores_file_is_changed_on_the
     assert any("gamegear.opt (new)" in line for line in lines(plan_of(b)))
 
 
+def test_a_systems_value_with_no_file_stays_on_record_through_an_apply_with_other_work(tmp_path):
+    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{FILTER: "enabled"})})
+    apply(b)
+    b.dev.remote_files[CFG_PATH] = CFG  # something else to write
+    b = again(b, genesis())
+    apply(b)
+    b = again(b, genesis(), {GENESIS: opt(**{FILTER: "disabled"})})
+    assert lines(plan_of(b)) == [] and len(notes(plan_of(b))) == 1
+
+
 def test_an_option_taken_out_of_the_config_is_new_when_it_is_put_back(tmp_path):  # the device never touched
     b = handheld(tmp_path, genesis(core=f"{FILTER}: enabled"))
     apply(b)  # the Game Gear's is right with no file, and on record
diff --git c/tests/test_settings_rules.py w/tests/test_settings_rules.py
index 2ca5694..c17c27c 100644
--- c/tests/test_settings_rules.py
+++ w/tests/test_settings_rules.py
@@ -2,8 +2,8 @@
 
 import pytest
 
-from reap.appdata import RULES, Native, Screen
-from reap.settings.rules import HANDLERS, Derived, Fit, work_out
+from reap.appdata import RULES, CoreFrame, CoreOption, CoreSource, Native, Screen, StoredCore
+from reap.settings.rules import HANDLERS, Derived, Fit, core_fit, work_out
 
 
 def screen(width, height):
@@ -83,3 +83,32 @@ def test_nothing_is_worked_out_without_a_screen(rule):
 
 def test_an_app_with_no_one_size_gets_no_scale():
     assert resolution(None) == Derived(None)
+
+
+def of_scales(scales, on=WIDE, target=1.0, most=8):
+    """A core of 240 lines at 1x, with these scales."""
+    fit = Fit(on, Native((320, 240), 4 / 3), scales=scales)
+    return work_out("resolution_fit", fit, {"display.resolution_target": target, "display.resolution_scale_max": most})
+
+
+def test_a_cores_scale_is_one_it_has():
+    every = (1, 2, 3, 4, 5, 6, 7, 8)
+    assert of_scales(every) == Derived(5, "5 reaches 1.0 of 1080 lines")
+    assert of_scales(every, most=3) == Derived(3, "5 reaches 1.0 of 1080 lines; ceiling 3")
+    assert of_scales((1, 2)) == of_scales((1, 2), most=3) == Derived(2, "5 reaches 1.0 of 1080 lines; it goes up to 2")
+    assert of_scales((1, 2), most=2) == Derived(2, "5 reaches 1.0 of 1080 lines; ceiling 2")
+    assert of_scales((1, 2, 4), target=0.6) == Derived(4, "3 reaches 0.6 of 1080 lines; the next it has is 4")
+    assert of_scales((1, 2, 4), target=0.6, most=3) == Derived(2, "3 reaches 0.6 of 1080 lines; ceiling 3")
+    assert of_scales((2, 4), most=1) == Derived(None)
+
+
+def test_a_cores_1x_size_is_its_frame_over_the_scale_it_starts_at():
+    option = CoreOption("Size", "2x", (("1x", None), ("2x", None)))
+
+    def fit(**native):
+        stored = StoredCore("a", CoreSource("u", "b", "c"), "A", {name: CoreFrame(size, {"size": "2x"}) for name, size in native.items()}, {"size": option})
+        return core_fit(WIDE, stored, "size", {"1x": 1, "2x": 2})
+
+    double, other = Native((640, 480), 4 / 3), Native((512, 480), 4 / 3)
+    assert fit(gb=double, gbc=double) == Fit(WIDE, Native((320, 240), 4 / 3), scales=(1, 2))
+    assert fit(gb=double, gbc=other).native is None is fit(gb=None).native  # no one size between them
diff --git c/tests/test_state.py w/tests/test_state.py
index 66eb633..43ba7b2 100644
--- c/tests/test_state.py
+++ w/tests/test_state.py
@@ -100,28 +100,34 @@ def test_option_records_round_trip_and_go_with_a_reinstall(tmp_path, monkeypatch
     path = tmp_path / "S1" / "state.json"
     state = DeviceState.load(path)
     assert state.options_recorded("retroarch", "t1") == {} == state.options_recorded("retroarch", None)  # None: not installed yet
-    state.record_options("retroarch", "/a.opt", {"x": "1", "y": "2"}, "t1", made=True)
-    state.record_options("retroarch", "/a.opt", {"x": "3"}, "t1")  # over what is on record; still a file reap made
+    state.record_options("retroarch", "/a.opt", {"x": "1", "y": "2"}, "xy", "t1", made=True)
+    state.record_options("retroarch", "/a.opt", {"x": "3"}, "x", "t1")  # over what is on record; still a file reap made
     state.begin_options("retroarch", "/b.opt", {"z": (None, "1")}, "t1", made=False)
     state.save()
     state = DeviceState.load(path)
     assert state.options_recorded("retroarch", "t1") == {
         "/a.opt": OptionsRecord({"x": "3", "y": "2"}, True), "/b.opt": OptionsRecord({}, False, {"z": (None, "1")}),
     }
-    state.record_options("retroarch", "/b.opt", {"z": "1"}, "t1")
-    state.record_options("retroarch", "/a.opt", {"x": "4"}, "t1", made=True)  # made again
+    state.record_options("retroarch", "/b.opt", {"z": "1"}, "z", "t1")
+    state.record_options("retroarch", "/a.opt", {"x": "4"}, "x", "t1", made=True)  # made again
     assert state.options_recorded("retroarch", "t1") == {"/a.opt": OptionsRecord({"x": "4"}, True), "/b.opt": OptionsRecord({"z": "1"})}
-    state.keep_options("retroarch", {"/a.opt": frozenset(), "/c.opt": frozenset({"x"})}, "t1")
+    state.keep_options("retroarch", {"/a.opt": {}, "/c.opt": {"x": True}}, "t1")
     assert state.options_recorded("retroarch", "t1") == {
         "/a.opt": OptionsRecord({}, True, {}, {"x": "4"}), "/b.opt": OptionsRecord({"z": "1"}),
     }
     record = state.options_recorded("retroarch", "t1")["/a.opt"]  # reap's own value still tells as reap's; yours starts anew
     assert record.known({}.get, typed=False) == {"x": "4"} and record.known({}.get, typed=True) == {}
-    state.record_options("retroarch", "/a.opt", {"x": "5"}, "t1")
+    state.record_options("retroarch", "/a.opt", {"x": "4"}, "x", "t1")
+    state.keep_options("retroarch", {"/a.opt": {"x": False}}, "t1")  # still wanted, but nobody types it any more
+    assert state.options_recorded("retroarch", "t1")["/a.opt"] == OptionsRecord({}, True, {}, {"x": "4"})
+    state.record_options("retroarch", "/a.opt", {"x": "5", "w": "1"}, "x", "t1")  # one you typed, and one a rule worked out
+    record = state.options_recorded("retroarch", "t1")["/a.opt"]
+    assert record == OptionsRecord({"x": "5"}, True, {}, {"w": "1"}) and record.known({}.get, typed=True) == {"x": "5"}
+    state.record_options("retroarch", "/a.opt", {"x": "5"}, "x", "t1", made=True)
     assert state.options_recorded("retroarch", "t1")["/a.opt"] == OptionsRecord({"x": "5"}, True)
-    state.record_options("retroarch", "/a.opt", {"y": "1"}, "t1", there=False)  # the file is gone, and what it had
-    state.record_options("retroarch", "/a.opt", {"z": "2"}, "t1", there=False)  # and one more that is right without it
+    state.record_options("retroarch", "/a.opt", {"y": "1"}, "y", "t1", there=False)  # the file is gone, and what it had
+    state.record_options("retroarch", "/a.opt", {"z": "2"}, "z", "t1", there=False)  # and one more that is right without it
     assert state.options_recorded("retroarch", "t1")["/a.opt"] == OptionsRecord({"y": "1", "z": "2"}, there=False)
     assert state.options_recorded("retroarch", "t2") == {}
-    state.record_options("retroarch", "/b.opt", {"z": "5"}, "t2")
+    state.record_options("retroarch", "/b.opt", {"z": "5"}, "z", "t2")
     assert state.options_recorded("retroarch", "t2") == {"/b.opt": OptionsRecord({"z": "5"})}
````

### Task 4: The command line, the scans, the backlog and the record

- [ ] `reap plan` and `reap apply` on the simulated RP5, and on a simulated Thor (its screen isn't read): with no config, and with `settings: {display: {resolution_scale: 3}}`.
- [ ] `reap-scan cores scan` of the 24 cores, twice.
- [ ] `tasks/backlog.md`: the lines that name piece 6, and what is left over.
- [ ] `tasks/2026-12-26-core-options-mapping.md`.

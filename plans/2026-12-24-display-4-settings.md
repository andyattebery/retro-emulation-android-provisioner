# Display Plan 4, the Settings, the Rules and the Chipset Profiles: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. Each implementer commits its own task on this branch, with a subject line only.

**Goal:** A config says how a picture should look, `settings: {display: {…}}`, and reap puts it into each app's own keys: the
shape, whole-number scaling, the filter, the backend and the resolution. Two of them reap can work out for you, from the
model's screen and the size each core and app draws at.

**Architecture:** The settings list gains two types (`bool`, `number`) and two fields (`derived`, `input`). `effective` takes
your value before a built-in one. A new module, `reap.settings.rules`, holds one handler for each rule, and `app_wanted` puts a
derived value through it before the route. The files RetroArch keeps for each core and system are managed when a value wanted
there differs from the file below. Everything else is data: eight settings, 14 mapping lines, two chipset profiles.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest.

**Spec:** `plans/2026-12-22-display-first-pieces-design.md`, sections 4 to 7, as it stands on branch
`claude/display-research-6a517d` at `762baee`, with the user's rulings R12 and R13. Until that branch merges:
`git show claude/display-research-6a517d:plans/2026-12-22-display-first-pieces-design.md`.

**Not in this plan:** shaders; a core's own options, its resolution among them; writing an app's raw keys; the Thor's second
screen; PPSSPP's portrait layout; 120 Hz; a way to hand a managed setting back to the app.

**Status: written 2026-12-24, waiting for the user's approval. Nothing is built.** The code below was run in a scratch copy of
`main` at `d19b97b`, one commit for each task. Each commit passes the whole suite on both Pythons, and each task's new tests
fail without its code. Task 12 was run on a merge with plan 3's branch at `4c83ea7`. 49 faults planted in the new code: the
tests caught 44; four more are caught by tests added since, and the last was dead code, now gone.

## For the user

### One question

**A by-hand line for a value the app already starts with: leave it out, or list it once?** ARMSX2 and hakuX start at 1x and the
original shape, which is what reap wants on an RP5. My recommendation is to leave it out: `plan` then asks you only for what
needs doing, as it already does for a file, where a missing key counts as the app's default. If reap listed another value
before, going back to the default is still listed. **Its cost:** reap can't read these apps' settings, so if you changed one in
the app yourself, `plan` doesn't say to change it back. The plan is written this way (Task 11); listing them all is one line less.

### What I filled in, where the design left it open

- **A by-hand line names the key,** so the setting's name and the value's come from the stored scan and nobody types them:
  `Settings > Graphics: Resolution scale = 2x`. melonDS's renderer has no Vulkan, and nobody types that either: nothing the
  app calls a value of that key is `vulkan`. A release that adds one makes the missing entry an error.
- **A system you put on a core whose frame was never read for it** fills the screen, with a note saying the size isn't known.
- **Settings reap reads itself still need a built-in default:** `device.*`, `folders.*`, and a rule's inputs.
- **On DuckStation and NetherSX2,** which have no scan, one note names every setting a rule can't work out. Once whole-number
  scaling is on by default (Task 9), every `plan` with one of those apps has it.
- **`plan` prints `(absent) -> 'true'`** for a key an override file doesn't hold, as it does for any file. The design's example
  shows `false -> true`.

### What follows from what you decided, and may surprise

- **Your ceiling for every app lifts the chipset's for one.** `settings: {display: {resolution_scale_max: 3}}` also applies to
  ARMSX2, which the 865's profile holds at 1: your value beats a built-in one at any level (R5).
- **More of an app's files matter on a first run.** PPSSPP's `ppsspp.ini` and Dolphin's `GFX.ini` now hold a key reap manages, so
  they are waited for as `controls.ini` and `GCPadNew.ini` are.
- **Two numbers can be a step off, as you chose to keep them:** a Wii game is wider than the 4:3 Dolphin is stored at, and a
  GameCube game may draw 448 lines, not 528.
- **`resolution_fit` goes by the app's own shape,** as the design says, even where you force another with `display.aspect`.

### Defaults that wait for a device

| task | default | waits for | if the check fails |
|---|---|---|---|
| 9 | `display.integer_scale: true` | checks B and C, which are 17 and 16 in `docs/topics/devices.md` | it stays `false` |
| 10 | `apps.retroarch` on Vulkan, on both chipsets | check A, 52 in `docs/topics/devices.md` after Task 7, on a device of each family | put to you: a driver for each of the two cores, or no Vulkan default |

None has run. Until Task 9, whole steps are there for a config that asks for them. B and C can run on the Nova as well as the RP5.

## The pieces

```
 data/settings.json   8 display.* settings ──────┐   bool, number; derived: a rule's name; input: what a rule reads
 data/defaults.yaml   5 defaults, 3 with none ───┤
 data/profiles.yaml   two chipset profiles ──────┴─► resolve ──► effective(app, core, system)
                                                                   yours first, then built-in; the most specific of each
                                                                          │
 profile's screen: ─► Fit(screen, native, missing) ─► rules.work_out ◄────┤ a derived value: `true`, `auto`
 cores' and apps' native                                 │                │ a plain one
                                                         ▼                ▼
 data/apps/<app>.yaml  14 lines ────────────────► app_wanted: route, then the key's own spelling
                       and the by-hand apps'             │
                                     ┌───────────────────┼──────────────────────────┐
                                     ▼                   ▼                          ▼
                              the app's file     scoped.py: a core's or a     an instruction, or a note
                                                 system's file, where a       where the app can't take
                                                 value differs from below     what you asked for
```

| file | what changes |
|---|---|
| `src/reap/appdata/settings.py` | `Setting` gains `min`, `max`, `whole`, `derived`, `input` and `rule_for`; `RULES` |
| `src/reap/appdata/scan.py` | `bool_words` and `spelled`: how an app writes a value in one key |
| `src/reap/appdata/mapping.py` | what a line's `values` may say, checked against the key; a by-hand route may name its key |
| `src/reap/config/resolve.py`, `config/settings.py` | `Resolved.yours`; `effective` gives `InEffect(value, where, yours)` |
| `src/reap/config/validate.py` | a setting may have no default |
| `src/reap/config/show.py`, `commands/config_show.py` | what `auto` comes to |
| `src/reap/settings/rules.py` (new) | `integer_fit`, `resolution_fit`, `work_out`, `answers` |
| `src/reap/settings/encoders.py`, `wanted.py`, `step.py` | spelling, rules, notes for what you set, the sentence beside a change |
| `src/reap/settings/scoped.py` | which core and system files are managed; one file for names that differ by case |
| `src/reap/scan/compare.py`, `scan/cli.py` | a key a by-hand line sends you to that lost its label is Broken |

## Each schema it changes

No format number moves, and no stored scan changes.

**`data/settings.json`,** an entry's fields:

| field | on | holds |
|---|---|---|
| `type` | every setting | gains `bool` and `number` |
| `min`, `max` | `number`, required | two numbers, the smaller first |
| `whole` | `number` | `true`: a whole number, written with no decimal point |
| `derived` | `bool`, `number` | a value, and the rule that works it out: `{"true": "integer_fit"}`, `{"auto": "resolution_fit"}` |
| `input` | `number` | the rule that reads it; no app is given it |

**A config:** `settings.display`, and `display` under an app's, a core's or a system's `settings`.

```yaml
settings:
  display: {aspect: original, integer_scale: true, integer_scale_share: 0.93, filter: nearest, backend: vulkan,
            resolution_scale: auto, resolution_target: 0.95, resolution_scale_max: 2}
```

**`data/profiles.yaml`:** `snapdragon-865` and `snapdragon-8-gen-2`, one for each chipset family. The system-set work
(`plans/2026-12-23-system-set-design.md` on `claude/rp5-system-set-24329e`, not approved yet) puts its `system_set:` line in the
same profiles: that key is its, `settings:` and `apps:` are this plan's.

**A mapping, `data/apps/<app>.yaml`:** a `by_hand` route may have `file` and `key`; `values` takes a whole number's or a bool's
values too.

**What `reap plan` prints:** `'false' -> 'true'   (4x is 93.4% of the screen)` beside a value a rule gave.
**What `reap config show` prints:** `settings.display.resolution_scale  auto (dolphin 1, flycast 2)`.

## The tasks

| # | task | stands alone |
|---|---|---|
| 1 | the settings list: `bool`, `number`, `derived`, `input` | yes |
| 2 | your value beats a built-in one; notes only for what you set | after 1 |
| 3 | a setting with no default; a rule's input | after 2 |
| 4 | each value as the app's key takes it | after 3 |
| 5 | the rules | after 4 |
| 6 | which core and system files are managed; Pokémon Mini's one file | after 5 |
| 7 | the eight settings, their defaults, the 14 lines | after 6 |
| 8 | the chipset profiles, and what `config show` says | after 7 |
| 9 | whole-number scaling on by default | **waits on device checks 16 and 17** |
| 10 | Vulkan for RetroArch | **waits on device check 52** |
| 11 | melonDS's and WatermelonDS's by-hand lines | after 8 |
| 12 | ARMSX2's and hakuX's by-hand lines | after 11; **waits on plan 3's merge** |

**Tasks 1 to 8 are one piece** that needs neither plan 3 nor a device, and can merge without the rest. 9, 10 and 11 each follow
from 8 alone, in any order.

## Enforced by code, or convention

| | |
|---|---|
| a rule's name, and an input's rule, exist, and each has one handler | code: `Setting`, and a test |
| yours beats a built-in one | code: `effective`; a test at each level against each level |
| a line covers every value, or the scan shows the app has no room for it | code: `check_mapping`, on every shipped mapping |
| an app value in a line is one the key can hold | code: the same, where the scan lists the key's values |
| true and false as the app spells them | code: from the stored default; a key without one is refused |
| nothing about an app is typed | code for what a value is called and what is missing; **a person** for which of the app's values means `original` or `nearest`, and for melonDS's and WatermelonDS's `where` |
| a rule's arithmetic is RetroArch's | a person: read at `v1.22.2`. Device check 53 is the one look |
| the targets and ceilings suit each chip | nothing: unmeasured, and `docs/topics/defaults.md` says so |
| the screen in the profile is the one in your hand | nothing: no run reads it |

## Global Constraints

- Python ≥ 3.11; no dependency beyond PyYAML; every file read or written as `encoding="utf-8"`.
- **Nothing a person types into a data file states a fact about an app.** If a line needs one, it comes from the stored scan.
- **No format number moves** (`FORMAT` in `scan.py` stays `5`): the user's rule before reap's first release.
- Layers (`docs/architecture.md`, checked by `tests/test_architecture.py`): `reap.appdata` 1, `reap.config` 2, `reap.install` 4,
  `reap.settings` 5, `reap.commands` 7.
- No setting is named in code but in `reap.settings.rules`, whose handlers read their inputs by name.
- **`diff` blocks apply with `git apply -C1`** from the repository root, saved to a file first. A `python` block after "Create" is
  the whole file. Where the branch has moved the lines, make the same edit by hand and say so in the task's report.
- Run the whole suite on both Pythons before each commit: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`. They
  can run at the same time. Each "Expected" count is from `main` at `d19b97b`: judge by the tests added, not the total.
- Docs hold current facts only: no history, no dated counts.
- **No connected device is used.** Tasks 9 and 10 start on the user's word that their check passed.

## Review Focus

- **An app whose file isn't there yet:** a fresh RetroArch, Dolphin or PPSSPP. The new keys wait with the rest, nothing is made
  before the app has run, and one note stands for the core and system files:
  `test_a_rules_file_waits_for_the_apps_own_and_is_named_where_overrides_are_off` (Task 7).
- **A model whose screen reap hasn't read,** three of the four today. One note, no file made, and a whole-number setting you made
  in RetroArch's menu stays: `test_a_model_whose_screen_isnt_known_gets_no_steps` (Task 7),
  `test_a_model_whose_screen_hasnt_been_read_is_noted_once` (Task 5).
- **A screen or a share that changed since:** an override that says `true` for a system the rule now says false for goes back,
  with the reason: `test_a_value_the_rule_no_longer_gives_is_put_back` (Task 7).
- **The one file with two spellings:** `PokeMini/pokemini.cfg` already there on storage that ignores case, and on storage that
  doesn't: the two tests on names that differ only by case (Task 6). The next `plan` is empty.
- **What YAML makes of a value:** `integer_scale: "true"`, `resolution_scale: 2.0`, `integer_scale_share: true`. Refused with
  what was expected, never written: `test_a_bool_and_a_number_check_their_values` (Task 1).

---

### Task 1: The settings list takes a switch, a number, and a rule's name

**Files:** Modify `src/reap/appdata/settings.py`, `src/reap/appdata/__init__.py`; `docs/topics/settings.md`,
`docs/architecture.md`. Test: `tests/test_appdata.py`.

**Interfaces:**
- Produces: `Setting(name, type, values=None, min=None, max=None, whole=False, derived=(), input=None)`, where `derived` may be
  given as a map and is held as pairs; `Setting.rule_for(value) -> str | None`; `RULES = ("integer_fit", "resolution_fit")`.

- [ ] **Step 1: Write the failing tests**

`tests/test_appdata.py`:

```diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index b8e297f..dd4abd9 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -602,6 +602,50 @@ def test_only_a_folder_that_can_stay_put_takes_none():
     assert settings["folders.saves"].check(None) == "expected a path on the device, as text, or none"  # an empty `saves:`
 
 
+SCALE = Setting("x.scale", "number", min=1, max=8, whole=True, derived={"auto": "resolution_fit"})
+
+
+def test_a_bool_and_a_number_check_their_values():
+    assert Setting("x.y", "bool").check(True) is None
+    assert Setting("x.y", "bool").check("true") == "expected true or false, not 'true'"
+    assert Setting("x.y", "bool").check(1) == "expected true or false, not 1"
+    share = Setting("x.share", "number", min=0, max=1)
+    assert [share.check(value) for value in (0, 0.93, 1)] == [None, None, None]
+    for wrong in (1.01, -1, True, "0.5", float("nan"), None):
+        assert share.check(wrong) == f"expected a number from 0 to 1, not {wrong!r}"
+    assert SCALE.check(8) is None and SCALE.check("auto") is None
+    for wrong in (9, 2.0, "2", "off"):
+        assert SCALE.check(wrong) == f"expected a whole number from 1 to 8, or auto, not {wrong!r}"
+
+
+def test_a_derived_value_names_its_rule_and_a_plain_one_none():
+    switch = Setting("x.y", "bool", derived={"true": "integer_fit"})
+    assert switch.rule_for(True) == "integer_fit" and switch.rule_for(False) is None
+    assert SCALE.rule_for("auto") == "resolution_fit" and SCALE.rule_for(2) is None
+
+
+@pytest.mark.parametrize("fields, message", [
+    ({"type": "number", "min": 1}, "a number needs min and max"),
+    ({"type": "number", "min": 2, "max": 1}, "the smaller first"),
+    ({"type": "number", "min": 0.5, "max": 2, "whole": True}, "a whole number's min and max are whole numbers"),
+    ({"type": "bool", "min": 0, "max": 1}, "only a number has min, max or whole"),
+    ({"type": "number", "min": 0, "max": 1, "whole": "yes"}, "whole is true or false"),
+    ({"type": "bool", "derived": {"true": "best_fit"}}, "derived.true: a rule must be one of integer_fit, resolution_fit"),
+    ({"type": "bool", "derived": {"auto": "integer_fit"}}, "a bool's derived value must be one of true, false"),
+    ({"type": "number", "min": 0, "max": 1, "derived": {"1": "integer_fit"}}, "a number's derived value is a word"),
+    ({"type": "button", "derived": {"none": "integer_fit"}}, "only a bool or a number has a derived value"),
+    ({"type": "bool", "derived": ["true"]}, "derived maps a value to the rule"),
+    ({"type": "number", "min": 0, "max": 1, "input": "share"}, "input must be one of integer_fit, resolution_fit"),
+    ({"type": "bool", "input": "integer_fit"}, "a rule's input is a number with no derived value"),
+    ({"type": "button", "default": "north"}, "a setting holds only type, values, min, max, whole, derived, input, not default"),
+])
+def test_a_setting_that_mixes_what_its_type_takes_is_refused(tmp_path, fields, message):
+    path = tmp_path / "settings.json"
+    path.write_text(json.dumps({"x.y": fields}), encoding="utf-8")
+    with pytest.raises(ConfigError, match=re.escape(message)):
+        load_settings(path)
+
+
 def test_a_setting_outside_the_vocabulary_is_refused():
     with pytest.raises(ValueError, match="type must be one of button, enum, path, folder, absolute_path"):
         Setting("x.y", "text")
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_appdata.py`. Expected: an error collecting it, from
  `Setting("x.scale", "number", min=1, …)`: `unexpected keyword argument 'min'`.

- [ ] **Step 3: Add the types and the fields**

`src/reap/appdata/__init__.py`:

```diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 618480e..9946d0d 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -107,4 +107,4 @@ from reap.appdata.scan import (
     you_pick,
 )
 from reap.appdata.screen import Screen, ScreenFacts, screen_from, screen_json, stored_rate
-from reap.appdata.settings import SETTING_TYPES, Setting, load_settings
+from reap.appdata.settings import RULES, SETTING_TYPES, Setting, load_settings
```

`src/reap/appdata/settings.py`:

```diff
diff --git a/src/reap/appdata/settings.py b/src/reap/appdata/settings.py
index 2fe0507..70d6d39 100644
--- a/src/reap/appdata/settings.py
+++ b/src/reap/appdata/settings.py
@@ -10,21 +10,42 @@ from typing import Any
 from reap.appdata.common import BUTTONS, _QUOTE_IT, _check, data_dir, no_folder, text
 from reap.errors import ConfigError
 
-SETTING_TYPES = ("button", "enum", "path", "folder", "absolute_path")
+SETTING_TYPES = ("button", "enum", "path", "folder", "absolute_path", "bool", "number")
+RULES = ("integer_fit", "resolution_fit")  # what works a derived value out; each has its handler in reap.settings.rules
+_FIELDS = ("values", "min", "max", "whole", "derived", "input")  # what an entry may hold beside its type
 
 
 @dataclass(frozen=True)
 class Setting:
-    """One of reap's settings: its name, group.name; its value type; and, for an enum, its values as text."""
+    """One of reap's settings: its name, group.name; its value type; for an enum, its values as text; and for a number, the
+    `min` and `max` it is between, and whether it's `whole`. `derived` names the rule that works a value out for one app or
+    one system on one device, by the value as text: a bool's own `true` or `false`, or a word a number takes beside its
+    numbers. `input` names the rule that reads the setting: such a number reaches no app."""
 
     name: str
     type: str
     values: tuple[str, ...] | None = None
+    min: int | float | None = None
+    max: int | float | None = None
+    whole: bool = False
+    derived: tuple[tuple[str, str], ...] = ()
+    input: str | None = None
 
     def __post_init__(self) -> None:
         _check("type", self.type, SETTING_TYPES)
         if (self.type == "enum") != (self.values is not None):
             raise ValueError("an enum needs values, and only an enum does")
+        bounds = (self.min, self.max)
+        if self.type == "number":
+            if not all(_is_number(bound) for bound in bounds) or self.min >= self.max:
+                raise ValueError(f"a number needs min and max, two numbers, the smaller first, not {self.min!r} and {self.max!r}")
+            if self.whole and not all(isinstance(bound, int) for bound in bounds):
+                raise ValueError("a whole number's min and max are whole numbers")
+        elif bounds != (None, None) or self.whole:
+            raise ValueError("only a number has min, max or whole")
+        if not isinstance(self.whole, bool):
+            raise ValueError(f"whole is true or false, not {self.whole!r}")
+        self._check_rules()
         parts = self.name.split(".") if isinstance(self.name, str) else []
         if len(parts) != 2 or not all(parts):
             raise ValueError(f"a setting's name is group.name, not {self.name!r}")
@@ -33,6 +54,26 @@ class Setting:
                 raise ValueError(f"an enum's values are a list of one or more values, not {self.values!r}")
             object.__setattr__(self, "values", tuple(text(v) for v in self.values))
 
+    def _check_rules(self) -> None:
+        derived = tuple(self.derived.items()) if isinstance(self.derived, dict) else tuple(self.derived)
+        for word, rule in derived:
+            _check(f"derived.{word}: a rule", rule, RULES)
+            if self.type == "bool":
+                _check("a bool's derived value", word, ("true", "false"))
+            elif self.type != "number":
+                raise ValueError("only a bool or a number has a derived value")
+            elif not word.isidentifier():
+                raise ValueError(f"a number's derived value is a word, not {word!r}")
+        object.__setattr__(self, "derived", derived)
+        if self.input is not None:
+            _check("input", self.input, RULES)
+            if self.type != "number" or derived:
+                raise ValueError("a rule's input is a number with no derived value")
+
+    def rule_for(self, value: Any) -> str | None:
+        """The rule that works `value` out, or None when it's a plain value."""
+        return dict(self.derived).get(text(value))
+
     @property
     def device_wide(self) -> bool:
         """A device.* setting applies to the whole handheld: it has no per-app, per-core or per-system override."""
@@ -57,6 +98,14 @@ class Setting:
                 return None
             quote = _QUOTE_IT if isinstance(value, (bool, int, float)) else ""
             return f"expected one of {', '.join(self.values)}, not {value!r}{quote}"
+        if self.type == "bool":
+            return None if isinstance(value, bool) else f"expected true or false, not {value!r}"
+        if self.type == "number":
+            words = [word for word, _rule in self.derived]
+            if value in words or (_is_number(value, self.whole) and self.min <= value <= self.max):
+                return None
+            kind = "a whole number" if self.whole else "a number"
+            return f"expected {kind} from {self.min} to {self.max}{''.join(f', or {word}' for word in words)}, not {value!r}"
         if self.type == "absolute_path":
             if isinstance(value, str) and value.startswith("/"):
                 return None
@@ -68,6 +117,12 @@ class Setting:
         return f"expected a path on the device, as text{', or none' if self.type == 'folder' else ''}"
 
 
+def _is_number(value: Any, whole: bool = False) -> bool:
+    """Whether a value is a number, and with `whole` one written with no decimal point. A bool isn't one."""
+    kinds = int if whole else (int, float)
+    return isinstance(value, kinds) and not isinstance(value, bool)
+
+
 def _refuse_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
     """json's object_pairs_hook: a JSON object, refused when it names a key twice."""
     data: dict[str, Any] = {}
@@ -80,7 +135,7 @@ def _refuse_repeats(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
 
 def load_settings(path: Path | None = None) -> dict[str, Setting]:
     """The settings list, by name: the shipped data/settings.json, or the file at `path`. Anything but a map of
-    `name: {type, values?}` is a ConfigError naming the file."""
+    `name: {type, …}`, with the fields its type takes, is a ConfigError naming the file."""
     path = Path(path) if path is not None else data_dir() / "settings.json"
     try:
         data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_refuse_repeats)
@@ -94,11 +149,13 @@ def load_settings(path: Path | None = None) -> dict[str, Setting]:
     for name, entry in data.items():
         try:
             if not isinstance(entry, dict) or "type" not in entry:
-                raise ValueError("a setting is a map of its type and, for an enum, its values")
-            extra = sorted(set(entry) - {"type", "values"})
+                raise ValueError("a setting is a map of its type and what its type takes")
+            extra = sorted(set(entry) - {"type", *_FIELDS})
             if extra:
-                raise ValueError(f"a setting holds only type and values, not {', '.join(extra)}")
-            settings[name] = Setting(name, entry["type"], entry.get("values"))
+                raise ValueError(f"a setting holds only type, {', '.join(_FIELDS)}, not {', '.join(extra)}")
+            if not isinstance(entry.get("derived", {}), dict):
+                raise ValueError("derived maps a value to the rule that works it out")
+            settings[name] = Setting(name, **entry)
         except ValueError as exc:
             raise ConfigError(f"{path}: {name}: {exc}") from exc
     return settings
```

- [ ] **Step 4: Say so in the docs**

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index a4866fa..e5b6e98 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -64,7 +64,7 @@ pack release ──────fetch──────────────
 | `net.py` | `Http`: HTTPS only, browser headers, `GITHUB_TOKEN`, conditional downloads | [pack.md](topics/pack.md#http) |
 | `appdata/__init__.py` | the names the rest of reap imports, all from `reap.appdata`; the modules below are the package's own business | |
 | `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `data_folder_moves`, `you_pick`, `find_key`, `check_raw_value`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
-| `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, `load_settings`) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
+| `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, with `rule_for`, the rule that works a derived value out; `load_settings`), and the rules' names (`RULES`) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
 | `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/model.py` | the models' stored facts, `data/models/`: a file's two blocks (`StoredModel`; `model_from`), writing them deterministically (`dump_model`, `save_model`), and reading them back, refusing a file edited by hand (`load_model`) | [scanning.md](topics/scanning.md#the-facts) |
 | `appdata/controller.py` | a model's controller facts: their closed schema (`Controller`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`) and a profile's `controller` block (`controller_json`) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 8f246c6..34d7917 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -263,7 +263,7 @@ Rules:
 ## How a setting is defined
 
 The settings are data, not code. `src/reap/data/settings.json` lists each setting by its name,
-`group.name`, with its value type and, for an enum, its values. A setting in the `device` group applies
+`group.name`, with its value type and what that type takes. A setting in the `device` group applies
 to the whole handheld, so it goes under `device:` and has no per-app, per-core or per-system override.
 Each setting's default sits in `src/reap/data/defaults.yaml`, like every other built-in value.
 Validation, `reap config show` and the settings step all read that list, and none of them names a
@@ -285,7 +285,17 @@ since JSON has no trailing comma:
 | `path` | non-empty text other than `none`, in any case: a path on the device, relative to `device.storage` unless it starts with `/` | `folders.system_files` |
 | `folder` | a path, as for `path`, or `none` | `folders.roms`, `folders.saves`, `folders.states` |
 | `absolute_path` | text starting with `/` | `device.storage` |
+| `bool` | `true` or `false` | no setting yet |
+| `number` | a number from the setting's `min` to its `max`; with `whole`, one written with no decimal point | no setting yet |
 
+An entry may hold two more fields:
+
+- **`derived`** maps a value to the rule that works it out, for one app or one system on one device, giving one of the
+  setting's plain values: `{"true": "integer_fit"}` on a `bool`, or a word a `number` takes beside its numbers,
+  `{"auto": "resolution_fit"}`.
+- **`input`** names the rule that reads the setting. Such a setting is a number, and reaches no app.
+
+The rules are a closed vocabulary in `reap.appdata`, `integer_fit` and `resolution_fit`.
 The button positions, and the slots a mapping binds (the buttons and the eight stick directions), are
 closed vocabularies in `reap.appdata`, like the stored scan's: a value outside them is refused.
 
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 1953 passed 1 skipped.
- [ ] **Step 6: Commit:** `git commit -m "Settings may be true or false, or a number, and may name a rule"`

---

### Task 2: Your value beats a built-in one, and only yours is noted

Today the most specific level wins whatever tier wrote it, and every setting an app has no key for is noted on every `plan`. The
chipset profiles of Task 8 are the first built-in values at an app's level, so the order has to be right before them.

**Files:** Modify `src/reap/config/resolve.py`, `src/reap/config/settings.py`, `src/reap/settings/wanted.py`, `scoped.py`,
`moving.py`, `step.py`; `docs/topics/settings.md`, `writing.md`, `scanning.md`, `docs/architecture.md`. Test:
`tests/test_resolve.py`, `test_settings_wanted.py`, `test_settings_step.py`, `test_settings_dolphin.py`,
`test_adding_a_setting.py`.

**Interfaces:**
- Produces: `Resolved.yours: frozenset[tuple[str, ...]]`, the paths one of tiers 4 to 7 set (`Layer.tier >= 4`; a layer the
  system-set work adds has a tier below 4); `InEffect(value, where, yours)`, a named tuple; `effective(resolved, settings, *,
  app=None, core=None, system=None) -> dict[str, InEffect]`, whose first argument was the values and is now the `Resolved`.
- `_with_settings`, `_known_rom_folders` and `_no_folder_notes` in `scoped.py` take the `Resolved` too.

- [ ] **Step 1: Change the tests, and add the one for each level against each level**

`tests/test_adding_a_setting.py`:

```diff
diff --git a/tests/test_adding_a_setting.py b/tests/test_adding_a_setting.py
index ca712b7..b847ac4 100644
--- a/tests/test_adding_a_setting.py
+++ b/tests/test_adding_a_setting.py
@@ -68,7 +68,7 @@ def test_a_made_up_setting_is_validated_shown_and_resolved_without_code(tmp_path
     config.write_text("settings: {display: {scale: '2'}}\n")
     user = load_user(config, system_ids(builtin), settings=builtin.settings, apps=builtin.apps)
     resolved = resolve(builtin, user, FACTS_THOR)     # a DeviceFacts as tests/test_resolve.py's thor()
-    assert effective(resolved.values, builtin.settings, app="fakeapp")["display.scale"] == ("2", "settings")
+    assert effective(resolved, builtin.settings, app="fakeapp")["display.scale"] == ("2", "settings", True)
     line = [l for l in render(resolved).splitlines() if l.startswith("settings.display.scale")][0]
     assert line.split() == ["settings.display.scale", "2", "config.yaml", "top", "level"]
 
```

`tests/test_resolve.py`:

```diff
diff --git a/tests/test_resolve.py b/tests/test_resolve.py
index 6da6361..51171db 100644
--- a/tests/test_resolve.py
+++ b/tests/test_resolve.py
@@ -2,7 +2,7 @@ import pytest
 
 from reap.appdata import controller_from, load_settings
 from reap.config.builtin import Builtin
-from reap.config.resolve import resolve
+from reap.config.resolve import Resolved, resolve
 from reap.config.settings import effective
 from reap.device.facts import DeviceFacts
 from reap.errors import ConfigError
@@ -137,24 +137,43 @@ def test_effective_settings_go_system_core_app_then_shared():
               "apps": {"retroarch": {"settings": {"controls": {"layout": "nintendo"}, "hotkeys": {"exit": "none"}}}},
               "cores": {"snes9x": {"settings": {"hotkeys": {"menu": "north"}}}},
               "systems": {"nintendo_snes": {"settings": {"controls": {"layout": "xbox"}}}}}
-    got = effective(values, load_settings(), app="retroarch", core="snes9x", system="nintendo_snes")
-    assert got["controls.layout"] == ("xbox", "systems.nintendo_snes.settings")
-    assert got["hotkeys.menu"] == ("north", "cores.snes9x.settings")
-    assert got["hotkeys.exit"] == ("none", "apps.retroarch.settings")
+    built_in = Resolved(values, {}, None, ())
+    got = effective(built_in, load_settings(), app="retroarch", core="snes9x", system="nintendo_snes")
+    assert got["controls.layout"] == ("xbox", "systems.nintendo_snes.settings", False)
+    assert got["hotkeys.menu"] == ("north", "cores.snes9x.settings", False)
+    assert got["hotkeys.exit"] == ("none", "apps.retroarch.settings", False)
     assert "folders.roms" not in got  # no value anywhere: left out
     assert "device.storage" not in got
-    assert effective(values, load_settings(), app="ppsspp")["controls.layout"] == ("xbox", "settings")
+    assert effective(built_in, load_settings(), app="ppsspp")["controls.layout"] == ("xbox", "settings", False)
     # one setting at all four levels, each with its own value: only system > core > app > settings passes
     values["settings"]["hotkeys"]["save_state"] = "r1"
     values["apps"]["retroarch"]["settings"]["hotkeys"]["save_state"] = "l1"
     values["cores"]["snes9x"]["settings"]["hotkeys"]["save_state"] = "r2"
     values["systems"]["nintendo_snes"]["settings"]["hotkeys"] = {"save_state": "l2"}
-    lookup = lambda **names: effective(values, load_settings(), **names)["hotkeys.save_state"]
+    lookup = lambda **names: effective(built_in, load_settings(), **names)["hotkeys.save_state"][:2]
     assert lookup(app="retroarch", core="snes9x", system="nintendo_snes") == ("l2", "systems.nintendo_snes.settings")
     assert lookup(app="retroarch", core="snes9x", system=None) == ("r2", "cores.snes9x.settings")
     assert lookup(app="retroarch", core=None, system=None) == ("l1", "apps.retroarch.settings")
 
 
+def test_your_value_at_any_level_beats_a_built_in_one_at_any_other():
+    def layout(value):
+        return {"settings": {"controls": {"layout": value}}}
+
+    levels = {"settings": layout, "apps": lambda value: {"apps": {"retroarch": layout(value)}},
+              "cores": lambda value: {"cores": {"snes9x": layout(value)}}, "systems": lambda value: {"systems": {"nintendo_snes": layout(value)}}}
+    names = {"app": "retroarch", "core": "snes9x", "system": "nintendo_snes"}
+    for theirs in levels.values():
+        built_in = Builtin(BUILTIN.defaults, [{"name": "chip", "match": {"chipset": "snapdragon_8_gen_2"}, **theirs("xbox")}])
+        for level, ours in levels.items():
+            for user in (ours("nintendo"), {"profiles": [{"name": "mine", "match": {"serial": "SERIAL1"}, **ours("nintendo")}]}):
+                got = effective(resolve(built_in, user, thor()), load_settings(), **names)["controls.layout"]
+                assert (got.value, got.yours) == ("nintendo", True) and got.where.startswith(level)
+    built_in = Builtin(BUILTIN.defaults, [{"name": "chip", "match": {"chipset": "snapdragon_8_gen_2"}, **levels["apps"]("nintendo")}])
+    got = effective(resolve(built_in, {}, thor()), load_settings(), **names)["controls.layout"]
+    assert got == ("nintendo", "apps.retroarch.settings", False)  # with none of yours, the most specific built-in one
+
+
 def test_a_user_profiles_controller_replaces_the_models_whole():
     nova = Builtin(BUILTIN.defaults, [{"name": "thor", "match": {"model": "TestThor"}, "controller": NOVA_CONTROLLER}])
     one = {**NOVA_CONTROLLER, "switch": None, "arrangements": {"xbox": NOVA_CONTROLLER["arrangements"]["xbox"]}}
```

`tests/test_settings_dolphin.py`:

```diff
diff --git a/tests/test_settings_dolphin.py b/tests/test_settings_dolphin.py
index 2c8bd4b..475848a 100644
--- a/tests/test_settings_dolphin.py
+++ b/tests/test_settings_dolphin.py
@@ -74,7 +74,7 @@ def test_a_fresh_install_gets_the_whole_pad_and_one_pick(tmp_path):
     assert len(set_lines(plan)) == 23
     pick = f"  pick             dolphin        pick {STORAGE}/ROMs/gc as dolphin's roms folder"
     assert pick in plan.lines
-    assert "dolphin: no hotkey keys" in plan.notes and not any("bind" in note for note in plan.notes)
+    assert not any("bind" in note or "no hotkey" in note for note in plan.notes)
     install(dev, DOLPHIN, 37, "2609b")  # what the apps step did
     b.run.installed = installed_packages(dev)  # and what the pipeline reads again after it
     outcomes = b.step.apply(b.run, plan, b.earlier)
```

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index cc207de..f4d3986 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -897,7 +897,7 @@ def test_hakux_is_one_line_by_hand_and_one_pick(tmp_path, layout, faces):
         f"  {'pick':<16} {'hakux':<14} pick /storage/emulated/0/ROMs/xbox as hakux's roms folder",
     ]
     assert plan.notes == [
-        "hakux: no hotkey keys", "hakux keeps its saves in a folder reap can't see", "hakux keeps its states in a folder reap can't see",
+        "hakux keeps its saves in a folder reap can't see", "hakux keeps its states in a folder reap can't see",
     ]
     outcomes = b.step.apply(b.run, plan, b.earlier)
     assert len(outcomes) == 2 and all(o.ok and o.pending for o in outcomes)
@@ -980,7 +980,7 @@ def test_esde_from_extra_apks_reaches_the_step_under_its_key(tmp_path):  # an ex
         f"  {'set':<16} {'esde':<14} {'es_settings.xml':<24} {'InputSwapButtons':<30} 'false' -> 'true'",
         f"  {'warning':<16} writing settings closes esde: save any game in progress first",
     ]  # its roms folder is the ROMs grant already, so no pick
-    assert plan.notes == ["esde: no hotkey keys"] and plan.problems == []
+    assert plan.notes == [] and plan.problems == []
     assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, "esde: wrote 1 key in es_settings.xml")]
     assert b'<bool name="InputSwapButtons" value="true" />' in dev.remote_files[ES_SETTINGS]
     assert b.run.state.places_found("esde") == {"roms": f"{STORAGE}/ROMs"}
```

`tests/test_settings_wanted.py`:

```diff
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
index e065464..8ccb8ba 100644
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -8,7 +8,8 @@ from reap.appdata import (
     Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Mapping, Place, Route, Source, StoredScan, data_dir, load_model, load_settings,
 )
 from reap.config.builtin import load_builtin
-from reap.config.settings import effective
+from reap.config.resolve import Resolved
+from reap.config.settings import InEffect, effective
 from reap.settings.encoders import HANDLERS, Unencodable
 from reap.settings.wanted import (
     SWAP, Instruction, KeyChange, Note, Scoped, app_wanted, arrangement_for, frontend_changes,
@@ -25,8 +26,9 @@ DEFAULTS = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf
 
 
 def eff(**over):
-    """effective()'s shape for the built-in defaults, with `over` set at the top level."""
-    return {**effective({"settings": DEFAULTS["settings"]}, settings), **{name: (value, "settings") for name, value in over.items()}}
+    """effective()'s for the built-in defaults, with `over` set at the top level of config.yaml."""
+    built_in = effective(Resolved({"settings": DEFAULTS["settings"]}, {}, None, ()), settings)
+    return {**built_in, **{name: InEffect(value, "settings", True) for name, value in over.items()}}
 
 
 def wanted(app, values=None, arrangement=None, **kwargs):
@@ -83,9 +85,12 @@ def test_an_axis_only_bind_is_a_note_and_the_other_binds_are_written():
     assert [c.label for c in got if isinstance(c, KeyChange) and c.label.startswith("bind")] == ["bind south", "bind east", "bind west", "bind north"]
 
 
-def test_ppsspp_notes_no_modifier_and_no_layout_since_chords_and_binds_carry_them():
-    assert notes(wanted("ppsspp", arrangement=NOVA.arrangements["xbox"])) == ["ppsspp hotkeys.show_fps: no key for it"]
-    assert notes(wanted("ppsspp", eff(**{"hotkeys.modifier": "none"}), NOVA.arrangements["xbox"])) == ["ppsspp hotkeys.show_fps: no key for it"]
+def test_only_a_value_you_set_is_noted_where_the_app_has_no_key_for_it():
+    xbox = NOVA.arrangements["xbox"]
+    assert notes(wanted("ppsspp", arrangement=xbox)) == []  # its show_fps is a built-in default
+    yours = eff(**{"hotkeys.show_fps": "north", "hotkeys.modifier": "none", "controls.layout": "nintendo"})  # chords and binds carry two
+    assert notes(wanted("ppsspp", yours, xbox)) == ["ppsspp hotkeys.show_fps: no key for it"]
+    assert notes(wanted("dolphin", yours, xbox)) == ["dolphin: no hotkey keys"] and notes(wanted("dolphin", arrangement=xbox)) == []
 
 
 def test_a_hotkey_set_to_none_is_the_unbound_word():
@@ -95,11 +100,12 @@ def test_a_hotkey_set_to_none_is_the_unbound_word():
     assert retroarch[("input_menu_toggle_btn",)] == "nul" and ppsspp[("ControlMapping", "Pause")] == ""
 
 
-def test_melonds_gets_one_modifier_note_and_a_note_per_hotkey_it_lacks():
+def test_melonds_gets_one_modifier_note_and_a_note_per_hotkey_of_yours_it_lacks():
     assert notes(wanted("melonds")) == [
         "melonds can't hold select as a hotkey modifier; set apps.melonds.settings.hotkeys.modifier: none to bind each hotkey to its button alone",
-        "melonds hotkeys.exit: no key for it",
-        "melonds hotkeys.show_fps: no key for it",
+    ]
+    assert notes(wanted("melonds", eff(**{"hotkeys.exit": "start", "hotkeys.show_fps": "north"})))[1:] == [
+        "melonds hotkeys.exit: no key for it", "melonds hotkeys.show_fps: no key for it",
     ]
 
 
@@ -156,8 +162,7 @@ PAD = Binds(
 
 def pad_binds(arrangement, values=None, binds=PAD):
     """The binds' changes and notes for a made-up app that binds a pad and nothing else."""
-    got = app_wanted("fakeapp", Mapping("fakeapp", None, {}, binds=binds), None, settings, values or eff(), arrangement)
-    return [item for item in got if item != Note("fakeapp: no hotkey keys")]
+    return app_wanted("fakeapp", Mapping("fakeapp", None, {}, binds=binds), None, settings, values or eff(), arrangement)
 
 
 def test_the_device_key_comes_first_and_a_slot_writes_each_of_its_keys():
@@ -186,7 +191,7 @@ def test_no_bind_is_written_without_the_device_key(monkeypatch):
 def test_a_route_that_isnt_built_is_a_note():
     mapping = Mapping("fakeapp", None, {"controls.layout": Route("automation", actions=("input tap 1 1",))})
     got = app_wanted("fakeapp", mapping, None, settings, eff(), None)
-    assert notes(got) == ["fakeapp controls.layout: the automation route isn't built", "fakeapp: no hotkey keys"]
+    assert notes(got) == ["fakeapp controls.layout: the automation route isn't built"]
 
 
 def test_arrangement_for_the_dmg_in_retro_is_its_one_arrangement_with_a_note():
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_resolve.py tests/test_settings_wanted.py`. Expected: an
  error collecting the second, `cannot import name 'InEffect'`, which stops the run.

- [ ] **Step 3: Record what is yours, and take it first**

`src/reap/config/resolve.py`:

```diff
diff --git a/src/reap/config/resolve.py b/src/reap/config/resolve.py
index e7ef9e0..1d9ef33 100644
--- a/src/reap/config/resolve.py
+++ b/src/reap/config/resolve.py
@@ -21,12 +21,19 @@ _TIERS = {
 }
 
 
+_YOURS = 4  # the lowest tier of yours: config.yaml's top level
+
+
 @dataclass(frozen=True)
 class Resolved:
+    """One device's config: its merged `values`, the layer that set each (`sources`, by path), and the paths of those that
+    one of your own tiers set (`yours`)."""
+
     values: dict[str, Any]
     sources: dict[tuple[str, ...], str]
     family: str | None
     layers: tuple[str, ...]
+    yours: frozenset[tuple[str, ...]] = frozenset()
 
 
 def merged_chipsets(builtin: Builtin, user: dict) -> dict:
@@ -74,4 +81,6 @@ def resolve(builtin: Builtin, user: dict, facts: DeviceFacts) -> Resolved:
             merged.sources.pop(("cores", key), None)
             merged.sources[("cores", key, "builds")] = "built-in defaults"
     validate_resolved(merged.values, f"config for {facts.serial}", settings=builtin.settings)
-    return Resolved(merged.values, merged.sources, family, tuple(layer.label for layer in layers))
+    labels = {layer.label for layer in layers if layer.tier >= _YOURS}
+    yours = frozenset(path for path, label in merged.sources.items() if label in labels)
+    return Resolved(merged.values, merged.sources, family, tuple(layer.label for layer in layers), yours)
```

`src/reap/config/settings.py`:

```diff
diff --git a/src/reap/config/settings.py b/src/reap/config/settings.py
index 13fb156..379a403 100644
--- a/src/reap/config/settings.py
+++ b/src/reap/config/settings.py
@@ -3,47 +3,60 @@ takes for one app, core or system, and which raw keys are secret."""
 
 from __future__ import annotations
 
-from typing import Any, Iterator
+from typing import Any, Iterator, NamedTuple
 
 from reap.appdata import Apps, Setting, find_key
+from reap.config.resolve import Resolved
+
+
+class InEffect(NamedTuple):
+    """The value a setting takes: `where` it's from (systems.<system>.settings, cores.<core>.settings, apps.<app>.settings
+    or settings), and whether one of your own tiers set it, not a built-in one."""
+
+    value: Any
+    where: str
+    yours: bool
 
 
 def effective(
-    values: dict,
+    resolved: Resolved,
     settings: dict[str, Setting],
     *,
     app: str | None = None,
     core: str | None = None,
     system: str | None = None,
-) -> dict[str, tuple[Any, str]]:
-    """Every setting that isn't device-wide, by name, as `(value, where)`: `where` is the most specific of
-    systems.<system>.settings, cores.<core>.settings, apps.<app>.settings and settings that holds a value for it
-    (docs/topics/settings.md#overrides-for-one-app-core-or-system). A source whose name is None is skipped; a
-    setting with no value anywhere is left out."""
-    sources: list[tuple[str, dict]] = []
-    for section, name in (("systems", system), ("cores", core), ("apps", app)):
-        if name is None:
-            continue
-        entries = values.get(section)
-        entry = entries.get(name) if isinstance(entries, dict) else None
-        source = entry.get("settings") if isinstance(entry, dict) else None
-        if isinstance(source, dict):
-            sources.append((f"{section}.{name}.settings", source))
-    if isinstance(values.get("settings"), dict):
-        sources.append(("settings", values["settings"]))
-    got: dict[str, tuple[Any, str]] = {}
+) -> dict[str, InEffect]:
+    """Every setting that isn't device-wide, by name, with the value it takes: among the values your own tiers set for it,
+    the one from the most specific of systems.<system>.settings, cores.<core>.settings, apps.<app>.settings and settings;
+    where you set none, the same among the built-in ones (docs/topics/settings.md#overrides-for-one-app-core-or-system). A
+    level whose name is None is skipped; a setting with no value anywhere is left out."""
+    levels: list[tuple[str, ...]] = [
+        (section, name, "settings") for section, name in (("systems", system), ("cores", core), ("apps", app)) if name is not None
+    ]
+    levels.append(("settings",))
+    got: dict[str, InEffect] = {}
     for setting in settings.values():
         if setting.device_wide:
             continue
-        for where, source in sources:
-            group = source.get(setting.group, {})
-            value = group.get(setting.leaf) if isinstance(group, dict) else None
-            if value is not None:
-                got[setting.name] = (value, where)
-                break
+        paths = [level + (setting.group, setting.leaf) for level in levels]
+        found = [
+            InEffect(value, ".".join(path[:-2]), path in resolved.yours)
+            for path in paths if (value := _at(resolved.values, path)) is not None
+        ]
+        if found:
+            got[setting.name] = next((each for each in found if each.yours), found[0])
     return got
 
 
+def _at(values: Any, path: tuple[str, ...]) -> Any:
+    """What `values` holds at `path`; None where a key on it is missing or isn't a map."""
+    for key in path:
+        if not isinstance(values, dict) or key not in values:
+            return None
+        values = values[key]
+    return values
+
+
 def _leaf_paths(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[str, ...]]:
     """Every leaf's path, as `config show` walks them: a non-empty map is gone into, anything else is a leaf."""
     for name, value in values.items():
```

`src/reap/settings/moving.py`:

```diff
diff --git a/src/reap/settings/moving.py b/src/reap/settings/moving.py
index e9b57af..d64748f 100644
--- a/src/reap/settings/moving.py
+++ b/src/reap/settings/moving.py
@@ -184,8 +184,8 @@ def _yours(run: DeviceRun, settings: dict[str, Setting]) -> dict[str, str]:
     apps = run.values.get("apps") or {}
     got: dict[str, str] = {}
     for app in [None, *apps]:
-        for name, (value, _where) in effective(run.values, settings, app=app).items():
-            if settings[name].group == "folders" and (folder := your_folder(storage, value)) is not None:
+        for name, here in effective(run.resolved, settings, app=app).items():
+            if settings[name].group == "folders" and (folder := your_folder(storage, here.value)) is not None:
                 got.setdefault(folder, name)
     for app, entry in apps.items():
         folder = entry.get("data_folder") if isinstance(entry, dict) else None
@@ -198,8 +198,8 @@ def _rom_roots(run: DeviceRun, settings: dict[str, Setting], apps: Apps, works:
     """The ROM folders reap knows: every app's `folders.roms`, unless it's `none`, and the folder each `roms` place in this
     run is in now."""
     storage = text(run.values["device"]["storage"])
-    values = [effective(run.values, settings, app=app).get("folders.roms") for app in [None, *(run.values.get("apps") or {})]]
-    roots = [root for value in values if value is not None and (root := your_folder(storage, value[0])) is not None]
+    asked = [effective(run.resolved, settings, app=app).get("folders.roms") for app in [None, *(run.values.get("apps") or {})]]
+    roots = [root for each in asked if each is not None and (root := your_folder(storage, each.value)) is not None]
     for work in works:
         for place, path in work.located.items():
             if apps.stored(work.key).facts.places[place].purpose == "roms":
@@ -217,7 +217,7 @@ def _refusals(
     got = {}
     yours, roots = _yours(run, settings), _rom_roots(run, settings, apps, works)
     names = set(apps.folders().values())
-    roms = your_folder(text(run.values["device"]["storage"]), effective(run.values, settings, app=work.key)["folders.roms"][0])
+    roms = your_folder(text(run.values["device"]["storage"]), effective(run.resolved, settings, app=work.key)["folders.roms"].value)
     for folder in work.moves:
         if folder.stays:
             continue
```

`src/reap/settings/scoped.py`:

```diff
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
index 548fd3e..5b28916 100644
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -7,7 +7,8 @@ from __future__ import annotations
 import posixpath
 
 from reap.appdata import Apps, Arrangement, Facts, Mapping, Setting
-from reap.config.settings import effective
+from reap.config.resolve import Resolved
+from reap.config.settings import InEffect, effective
 from reap.errors import DeviceError
 from reap.run import DeviceRun
 from reap.settings.files import AppWork, Reads, _listing
@@ -55,20 +56,22 @@ def _system_folders(values: dict, table: dict[str, str], app: str, root: str) ->
     return {system: f"{root}/{table[system]}" for system, _spec in _runs(values, app) if system in table}
 
 
-def _rom_folders(values: dict, effects: dict, table: dict[str, str], app: str, storage: str) -> dict[str, str]:
+def _rom_folders(
+    values: dict, effects: dict[str, InEffect], table: dict[str, str], app: str, storage: str
+) -> dict[str, str]:
     """The folder `app` is asked for as its ROM folder, for each enabled system it runs, where it takes the folder by a
     pick or by hand (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for). Empty where `folders.roms` itself is
     the one: for an app that runs no system, and where the config sets `folders.roms` for the app. Empty too where that is
     `none`."""
-    value, where = effects["folders.roms"]
-    root = your_folder(storage, value)
-    if root is None or where == f"apps.{app}.settings":
+    roms = effects["folders.roms"]
+    root = your_folder(storage, roms.value)
+    if root is None or roms.where == f"apps.{app}.settings":
         return {}
     return _system_folders(values, table, app, root)
 
 
 def _known_rom_folders(
-    values: dict, settings: dict[str, Setting], table: dict[str, str], app: str, storage: str
+    resolved: Resolved, settings: dict[str, Setting], table: dict[str, str], app: str, storage: str
 ) -> dict[str, str]:
     """The ROM folders reap knows by name, for a pick to say which of them `app` has instead
     (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for): the one every app goes by and each system's in it, then the
@@ -76,7 +79,7 @@ def _known_rom_folders(
     on `device.storage`, or its whole path where it isn't on it. One set to `none` is left out."""
     got: dict[str, str] = {}
     for each in (None, app):
-        root = your_folder(storage, effective(values, settings, app=each)["folders.roms"][0])
+        root = your_folder(storage, effective(resolved, settings, app=each)["folders.roms"].value)
         if root is not None:
             for folder in (root, *(f"{root}/{name}" for name in table.values())):
                 got.setdefault(_alike(folder), _plain(folder).removeprefix(f"{_plain(storage)}/"))
@@ -103,18 +106,18 @@ def _below(changes: list, source: str) -> dict[tuple[str, tuple[str, ...]], str]
     }
 
 
-def _sets(effects: dict, where: str) -> bool:
+def _sets(effects: dict[str, InEffect], where: str) -> bool:
     """Whether any setting in `effects` (effective's) takes its value from `where`, such as `cores.snes9x.settings`."""
-    return any(source == where for _value, source in effects.values())
+    return any(each.where == where for each in effects.values())
 
 
-def _no_folder_notes(values: dict, settings: dict[str, Setting], app: str) -> list[Note]:
+def _no_folder_notes(resolved: Resolved, settings: dict[str, Setting], app: str) -> list[Note]:
     """For an app with no file per content folder, a note for each enabled system it runs whose own settings the
     config sets: those settings don't reach it (docs/topics/settings.md#overrides-for-one-app-core-or-system)."""
     return [
         Note(f"{app}: has no file per folder, so systems.{system}.settings don't apply to it")
-        for system, _spec in _runs(values, app)
-        if _sets(effective(values, settings, app=app, system=system), f"systems.{system}.settings")
+        for system, _spec in _runs(resolved.values, app)
+        if _sets(effective(resolved, settings, app=app, system=system), f"systems.{system}.settings")
     ]
 
 
@@ -124,13 +127,13 @@ def _no_folder_known(app: str, system: str) -> Note:
 
 
 def _with_settings(
-    values: dict, settings: dict[str, Setting], app: str, core: str, systems: list[tuple[str, dict]]
+    resolved: Resolved, settings: dict[str, Setting], app: str, core: str, systems: list[tuple[str, dict]]
 ) -> list[str]:
     """The core, then each of its systems, whose own settings the config sets: what a switched-off note names."""
-    got = [core] if _sets(effective(values, settings, app=app, core=core), f"cores.{core}.settings") else []
+    got = [core] if _sets(effective(resolved, settings, app=app, core=core), f"cores.{core}.settings") else []
     return got + [
         system for system, _spec in systems
-        if _sets(effective(values, settings, app=app, core=core, system=system), f"systems.{system}.settings")
+        if _sets(effective(resolved, settings, app=app, core=core, system=system), f"systems.{system}.settings")
     ]
 
 
@@ -193,7 +196,7 @@ def _layered(
     core_place, folder_place = _stacked(facts, "core", written), _stacked(facts, "content_folder", written)
     got: list[KeyChange | Note] = []
     if folder_place is None:
-        got += _no_folder_notes(run.values, settings, key)
+        got += _no_folder_notes(run.resolved, settings, key)
     if core_place is None:
         return got
     off = switched_off(reads.ctx, core_place)  # the key the place waits on, with its value here, when it's off
@@ -202,12 +205,12 @@ def _layered(
         stored = apps.core(core)
         on_core = [(system, spec) for system, spec in systems if spec.get("core") == core]
         if stored is None:
-            if _with_settings(run.values, settings, key, core, on_core):  # only what the config sets is lost
+            if _with_settings(run.resolved, settings, key, core, on_core):  # only what the config sets is lost
                 got.append(Note(f"{key}: no facts for core {core}; its settings aren't written"))
             continue
         located = reads.located(core_place, Scoped(library_name=stored.library_name))
         if located.path is None and located.how == "unknown" and off is not None:
-            unused += _with_settings(run.values, settings, key, core, on_core)
+            unused += _with_settings(run.resolved, settings, key, core, on_core)
             continue
         folder = posixpath.dirname(located.path) if look and located.path is not None else None
         listed, notes = _listed(reads, key, folder)
@@ -234,7 +237,7 @@ def _core_files(
     can't be encoded) is named by its level."""
     key, facts, mapping, stored = work.key, reads.facts, work.mapping, apps.stored(work.key)
     below = _below(app_level, facts.places[located.place].keys_from)
-    effects = effective(run.values, settings, app=key, core=core)
+    effects = effective(run.resolved, settings, app=key, core=core)
     changes = app_wanted(key, mapping, stored, settings, effects, arrangement, storage=storage)
     got: list[KeyChange | Note] = list(
         _level_notes(key, f"cores.{core}", changes, {item.text for item in app_level if isinstance(item, Note)})
@@ -253,7 +256,7 @@ def _core_files(
             scoped = Scoped(library_name=located.scoped.library_name, content_folder=folders[system])
             path = reads.located(folder_place, scoped).path
             ours.add(path)
-            theirs = effective(run.values, settings, app=key, core=core, system=system)
+            theirs = effective(run.resolved, settings, app=key, core=core, system=system)
             if _sets(theirs, f"systems.{system}.settings") or path in listed:
                 wanted = app_wanted(key, mapping, stored, settings, theirs, arrangement, storage=storage)
                 got += _level_notes(key, f"systems.{system}", wanted, seen)
```

`src/reap/settings/step.py`:

```diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 57f3a25..06713af 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -256,7 +256,7 @@ class SettingsStep:
         key, package = app_plan.want.key, app_plan.package
         mapping, stored = self.apps.mapping(key), self.apps.stored(key)
         storage = text(run.values["device"]["storage"])  # where your folders are: `absolute` resolves them
-        effects = effective(run.values, self.settings, app=key)
+        effects = effective(run.resolved, self.settings, app=key)
         info = package_info(run.device, package)
         work = AppWork(
             key, package, mapping, files=[], instructions=[], folders=[], found={},
@@ -266,9 +266,9 @@ class SettingsStep:
         arrangement = arrangement_for(*_controller(run))[0]
         table = self.apps.folders()
         roms = _rom_folders(run.values, effects, table, key, storage)
-        known = _known_rom_folders(run.values, self.settings, table, key, storage)
-        yours = absolute(storage, text(effects["folders.system_files"][0]))  # the folder your system files are in
-        whole = your_folder(storage, effects["folders.roms"][0])
+        known = _known_rom_folders(run.resolved, self.settings, table, key, storage)
+        yours = absolute(storage, text(effects["folders.system_files"].value))  # the folder your system files are in
+        whole = your_folder(storage, effects["folders.roms"].value)
 
         def rom_folders(system: str) -> list[str]:  # one you set for the app may be the system's or hold it
             if whole is None:  # `none`: reap doesn't know where they are
@@ -302,7 +302,7 @@ class SettingsStep:
             work.picked = [grant for grant in reads.ctx.grants if grant not in placed and reads.exists(grant)]
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
         else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
-            work.notes += [note.text for note in _no_folder_notes(run.values, self.settings, key)]
+            work.notes += [note.text for note in _no_folder_notes(run.resolved, self.settings, key)]
             _system_files(run, None, work, yours, rom_folders)
         if work.first_run == "launch" and _to_make(work):  # nothing, where each key of the missing file is held
             what = "files" if any(not file.present and file.scoped is None for file in work.files) else "folders"
@@ -325,8 +325,8 @@ class SettingsStep:
         """The app's Reads, holding its AppContext on this device."""
         key = app_plan.want.key
         folders = {
-            self.settings[name].leaf: folder for name, (value, _where) in effects.items()
-            if self.settings[name].group == "folders" and (folder := your_folder(storage, value)) is not None
+            self.settings[name].leaf: folder for name, each in effects.items()
+            if self.settings[name].group == "folders" and (folder := your_folder(storage, each.value)) is not None
         }
         data_folder = (run.values["apps"].get(key) or {}).get("data_folder")
         picks = any(mover.kept == "grant" for place in facts.places.values() for mover in place.moved_by)
```

`src/reap/settings/wanted.py`:

```diff
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index 560e3f9..f5861f8 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -12,11 +12,12 @@ from typing import Any, Iterator
 from reap.appdata import (
     ONE_ACTION_FORMATS, Arrangement, ByHand, Command, Controller, Facts, Mapping, Route, Setting, StoredScan, no_folder, text,
 )
+from reap.config.settings import InEffect
 from reap.settings.encoders import Unencodable, encode
 
 SWAP = {"south": "east", "east": "south", "west": "north", "north": "west"}  # controls.layout: nintendo, on binds
 
-_Effective = dict[str, tuple[Any, str]]  # config.settings.effective's shape: {name: (value, where)}
+_Effective = dict[str, InEffect]  # config.settings.effective's
 _PLACEHOLDER = re.compile(r"\{(\w+)\}")
 
 
@@ -134,7 +135,7 @@ def _by_hand(
     for name, setting in settings.items():
         if setting.device_wide:
             continue
-        value = effective[name][0]
+        value = effective[name].value
         shown = your_folder(storage, value) if setting.group == "folders" else text(value)
         if shown is None:
             continue
@@ -187,7 +188,7 @@ def _unwritable_modifier(
     route = mapping.settings.get("hotkeys.modifier")
     if route is None or route.route != "file":
         return None
-    value = effective["hotkeys.modifier"][0]
+    value = effective["hotkeys.modifier"].value
     try:
         encode(route.encoder, value, values=route.values, unbound=mapping.unbound, arrangement=arrangement)
     except Unencodable as exc:
@@ -209,13 +210,18 @@ def _unrouted(mapping: Mapping, settings: dict[str, Setting], shape: str) -> Ite
         yield name
 
 
-def _no_key_notes(app: str, mapping: Mapping, settings: dict[str, Setting], shape: str) -> list[Note]:
-    """A note for each setting the app has no route for; an app that routes no hotkey at all gets one note for its
-    hotkeys instead (docs/topics/writing.md#hotkeys)."""
+def _no_key_notes(
+    app: str, mapping: Mapping, settings: dict[str, Setting], effective: _Effective, shape: str
+) -> list[Note]:
+    """A note for each setting the app has no route for, where the value in effect is one you set: a built-in one the app
+    can't take is passed over. An app that routes no hotkey at all gets one note for its hotkeys instead
+    (docs/topics/writing.md#a-setting-an-app-cant-express)."""
     no_hotkeys = not any(name.startswith("hotkeys.") for name in mapping.settings)
     got: list[Note] = []
     hotkeys_noted = False
     for name in _unrouted(mapping, settings, shape):
+        if name not in effective or not effective[name].yours:
+            continue
         if no_hotkeys and name.startswith("hotkeys."):
             if not hotkeys_noted:
                 got.append(Note(f"{app}: no hotkey keys"))
@@ -234,7 +240,7 @@ def _binds(app: str, mapping: Mapping, effective: _Effective, arrangement: Arran
         return []
     if arrangement is None:
         return [Note(f"{app}: no controller facts for this model, so no binds")]
-    swap = text(effective["controls.layout"][0]) == "nintendo" and "controls.layout" not in mapping.settings
+    swap = text(effective["controls.layout"].value) == "nintendo" and "controls.layout" not in mapping.settings
     got: list[KeyChange | Note] = []
     if binds.device is not None:
         try:
@@ -295,7 +301,7 @@ def app_wanted(
     if mapping.by_hand is not None:
         return _by_hand(mapping.by_hand, settings, effective, storage, roms or [], system_files or [])
     shape = _shape(mapping, stored)
-    mod = text(effective["hotkeys.modifier"][0])
+    mod = text(effective["hotkeys.modifier"].value)
     got: list[KeyChange | Instruction | Note] = []
     modifier = shape == "modifier" and mod != "none"  # under none, an action on its button alone is what you asked for
     unwritable = _unwritable_modifier(app, mapping, effective, arrangement) if modifier else None
@@ -314,12 +320,12 @@ def app_wanted(
                 cant_hold = True
             continue
         chord = mod if _is_action(name) and shape == "chords" and mod != "none" else None
-        if chord is not None and text(effective[name][0]) == chord:  # no chord: an app may read it as the button alone
+        if chord is not None and text(effective[name].value) == chord:  # no chord: an app may read it as the button alone
             got.append(Note(f"{app} {name}: {chord} is the hotkey modifier itself"))
             got.append(_route(app, name, route, "none", mapping, arrangement, None))  # or an earlier bind would stay
             continue
-        got.append(_route(app, name, route, effective[name][0], mapping, arrangement, chord))
-    got += _no_key_notes(app, mapping, settings, shape)
+        got.append(_route(app, name, route, effective[name].value, mapping, arrangement, chord))
+    got += _no_key_notes(app, mapping, settings, effective, shape)
     got += _binds(app, mapping, effective, arrangement)
     return _one_action_each(app, mapping, stored, got, mod)
 
```

- [ ] **Step 4: Say so in the docs**

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index e5b6e98..84cb2e8 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -78,8 +78,8 @@ pack release ──────fetch──────────────
 | `device/facts.py` | `DeviceFacts`, `read_facts`, `installed_packages`, `package_info` (`PackageInfo`, with an installed app's target SDK, uid, and requested and granted permissions); `uri_grants`, the folders Android's grant table holds for a uid, each tree URI decoded by `uri_to_path` | [devices.md](topics/devices.md#how-a-device-is-identified), [install.md](topics/install.md#storage-access), [writing.md](topics/writing.md#where-a-place-is-now) |
 | `config/builtin.py`, `config/user.py` | loading the built-in data, with each `data/models/` file's blocks attached to its profile as `controller` and `screen`, and `config.yaml` | [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md#model-profiles) |
 | `config/validate.py` | checks on each tier and on the resolved config | [configuration.md](topics/configuration.md#validation) |
-| `config/merge.py`, `config/match.py`, `config/resolve.py` | the seven tiers and where each value came from | [configuration.md](topics/configuration.md#the-waterfall) |
-| `config/settings.py` | `effective`, the overrides' precedence with where each value came from; `secret_paths` for `config show` | [settings.md](topics/settings.md#overrides-for-one-app-core-or-system) |
+| `config/merge.py`, `config/match.py`, `config/resolve.py` | the seven tiers and where each value came from (`Resolved`), with the paths your own tiers set (`yours`) | [configuration.md](topics/configuration.md#the-waterfall) |
+| `config/settings.py` | `effective`, the value each setting takes (`InEffect`: the value, where it's from, and whether it's yours): the overrides' precedence, yours before a built-in one; `secret_paths` for `config show` | [settings.md](topics/settings.md#overrides-for-one-app-core-or-system) |
 | `config/show.py` | the text of `reap config show` | [configuration.md](topics/configuration.md#reap-config-show) |
 | `data/defaults.yaml`, `data/profiles.yaml` | the built-in data | [defaults.md](topics/defaults.md) |
 | `data/settings.json` | the settings list: each setting's value type and allowed values | [settings.md](topics/settings.md#how-a-setting-is-defined) |
```

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 5801520..ba605e4 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -414,7 +414,7 @@ Each route:
   both on every shipped mapping. Loading a config also checks the mapping of an app whose `data_folder` it
   sets, where that folder can move, because it reads the mapping's refusals.
 
-A setting the app can't express has no line, and is skipped with a note
+A setting the app can't express has no line, and is skipped, with a note where you set it
 ([writing.md](writing.md#a-setting-an-app-cant-express)). Folders need no line: how
 `settings.folders` and `data_folder` reach the app follows from its [places](#places). A line names a file
 with its own keys and no `scope`, and so does `binds`: a scoped place has a file for each core, folder, game or
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 34d7917..ff8efdf 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -215,6 +215,9 @@ validation says so.
 
 - **Precedence, key by key:** a system's setting beats its core's and its app's, a core's setting beats
   RetroArch's, and an app's setting beats `settings:`. The waterfall tiers apply within each, as usual.
+- **Yours beat the built-in ones, at any level:** where your own tiers set a value, the most specific of yours is used.
+  Only where you set none is the most specific built-in one. So your `settings: {controls: {layout: xbox}}` beats a
+  `nintendo` that a built-in profile sets for one app.
 - **Where a core's and a system's settings go:** into RetroArch's override files, layered over
   `retroarch.cfg`, for the systems you enable and their cores: a core's into the file for that core, and a
   system's into the file for its content folder, its folder under `folders.roms`. RetroArch picks that file by the
@@ -307,7 +310,7 @@ features:
 | feature | change | code? |
 |---|---|---|
 | declaring (this doc) | one entry in `settings.json`, and its default in `defaults.yaml`; a chipset profile may override it | no |
-| knowing ([scanning.md](scanning.md)) | a line in each app's mapping, pointing at a key in that app's stored scan. The scans already hold every key, so nothing is rescanned. An app without such a key gets no line, and `plan` says so | no |
+| knowing ([scanning.md](scanning.md)) | a line in each app's mapping, pointing at a key in that app's stored scan. The scans already hold every key, so nothing is rescanned. An app without such a key gets no line, and `plan` says so where you set it | no |
 | writing ([writing.md](writing.md)) | nothing, unless the value needs an encoding no app uses yet. Then that one encoder is added ([writing.md](writing.md#encoders-and-formats)) | only a new encoder |
 
 A test enforces this. It defines a made-up setting in test data only, and maps it for a fake
```

`docs/topics/writing.md`:

````diff
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 01534dd..d951484 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -71,7 +71,7 @@ What `plan` prints for the step, in the column style of every step (an action, t
   warning          duckstation    sony_playstation may not work without a file of 512 KiB, 4089584 bytes or 4 MiB: none in /storage/emulated/0/BIOS/sony_playstation
   by hand          melonds        controls.layout: Settings > Input > Key mapping: A, B, X, Y = A on the south button, B east, X west, Y north
   warning          writing settings closes retroarch and esde: save any game in progress first
-  note             esde: no hotkey keys
+  note             ppsspp hotkeys.show_fps: no key for it
 ```
 
 - **`controller mode`:** the mode, then the switch's table and key, as read and as wanted.
@@ -450,10 +450,11 @@ scan says whether it has a hotkey modifier, and its mapping whether it takes two
 - A hotkey set to `none` is written as the app's own word for a button bound to nothing, the mapping's
   `unbound` ([scanning.md](scanning.md#appyaml-the-mapping)): `nul` for RetroArch. It's written like any other
   value, so a button bound on an earlier run is unbound, and the next `plan` reads it back and lists nothing.
-- An action the app doesn't have gets a note, `<app> <setting>: no key for it`. Cemu, for example, has only
+- An action the app doesn't have gets a note where you set it ([A setting an app can't
+  express](#a-setting-an-app-cant-express)). Cemu, for example, has only
   menu and exit. An app without a modifier key gets no such note for `hotkeys.modifier`: a chord holds the
   modifier, or the note above says it can't be held.
-- An app whose mapping routes no hotkey at all, such as ES-DE, gets one note for them all,
+- An app whose mapping routes no hotkey at all, such as ES-DE, gets one note for all those you set,
   `<app>: no hotkey keys`. In the earlier project the apps with no hotkey keys were Dolphin, Eden,
   Vita3K, aPS3e, Xendroid, melonDS, Xemu and Pico8. melonDS's and WatermelonDS's hotkey actions live in a private
   binds file reap can't write, so the ones that match a setting are by hand: melonDS's Pause, Quick Save, Quick
@@ -836,8 +837,9 @@ key, the setting doesn't stick and the next `plan` isn't empty. The maintainers'
 
 ## A setting an app can't express
 
-A setting with no line in an app's mapping is skipped for that app, with a note in `plan`. It
-isn't a failure, so the run's exit code doesn't change.
+A setting with no line in an app's mapping is skipped for that app. Where the value in effect is one your config sets, at
+any level, `plan` notes it, `<app> <setting>: no key for it`: something you asked for didn't reach the app. A built-in
+default the app can't take is passed over in silence. Neither is a failure, so the run's exit code doesn't change.
 
 ## Encoders and formats
 
````

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 1954 passed 1 skipped.
- [ ] **Step 6: Commit:** `git commit -m "Your value beats a built-in one at any level, and only yours is noted where an app has no key for it"`

---

### Task 3: A setting may have no default, and a rule's input reaches no app

**Files:** Modify `src/reap/config/validate.py`, `src/reap/appdata/mapping.py`, `src/reap/settings/wanted.py`;
`docs/topics/settings.md`, `configuration.md`. Test: `tests/test_adding_a_setting.py`.

**Interfaces:**
- Consumes: `effective` (Task 2), which already leaves out a setting with no value.
- Produces: `app_wanted` with a setting missing from `effective`: nothing for it. `check_mapping` refuses a route for a setting
  with `input`.

- [ ] **Step 1: Replace the test that every setting needs a default**

`tests/test_adding_a_setting.py`:

```diff
diff --git a/tests/test_adding_a_setting.py b/tests/test_adding_a_setting.py
index b847ac4..ce8d480 100644
--- a/tests/test_adding_a_setting.py
+++ b/tests/test_adding_a_setting.py
@@ -26,6 +26,7 @@ from reap.install.wanted import Want
 from reap.pack.model import Pack
 from reap.run import DeviceRun, StepPlan
 from reap.settings.step import SettingsStep
+from reap.settings.wanted import app_wanted
 from reap.state import DeviceState
 from reap.workspace import Workspace
 from tests.apkbuild import make_apk
@@ -39,6 +40,7 @@ def data_with_a_made_up_setting(tmp_path) -> Path:
     data = tmp_path / "data"; (data / "apps").mkdir(parents=True)
     shipped = data_dir()
     shutil.copy(shipped / "profiles.yaml", data / "profiles.yaml")
+    shutil.copy(shipped / "apps" / "nethersx2.yaml", data / "apps" / "nethersx2.yaml")  # every setting by hand
     settings = json.loads((shipped / "settings.json").read_text())
     settings["display.scale"] = {"type": "enum", "values": ["1", "2"]}
     (data / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
@@ -105,10 +107,42 @@ def test_a_made_up_setting_is_planned_and_written_without_code(tmp_path):
     assert not any(l.startswith("  set") for l in step.plan(run, earlier).lines)
 
 
-def test_a_setting_without_a_default_fails_for_every_device(tmp_path):
+def test_a_setting_with_no_default_reaches_no_app_until_a_tier_sets_it(tmp_path):
     data = data_with_a_made_up_setting(tmp_path)
-    defaults = yaml.safe_load((data / "defaults.yaml").read_text()); del defaults["settings"]["display"]
+    defaults = yaml.safe_load((data / "defaults.yaml").read_text())
+    for group in ("display", "hotkeys", "controls"):
+        del defaults["settings"][group]
     (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
     builtin = load_builtin(data=data)
-    with pytest.raises(ConfigError, match="gives no value for settings.display.scale"):
+
+    def wanted(app, user):
+        effects = effective(resolve(builtin, user, FACTS_THOR), builtin.settings, app=app)
+        return app_wanted(app, builtin.apps.mapping(app), builtin.apps.stored(app), builtin.settings, effects, None)
+
+    assert wanted("fakeapp", {}) == []
+    assert [(c.label, c.value) for c in wanted("fakeapp", {"settings": {"display": {"scale": "2"}}})] == [("display.scale", "2")]
+    assert [i.label for i in wanted("nethersx2", {})] == ["folders.roms", "folders.system_files", "folders.saves", "folders.states"]
+    del defaults["settings"]["folders"]["saves"]  # where a folder is, reap has to know
+    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
+    with pytest.raises(ConfigError, match="gives no value for settings.folders.saves"):
+        resolve(load_builtin(data=data), {}, FACTS_THOR)
+
+
+def test_a_rules_input_reaches_no_app(tmp_path):
+    data = data_with_a_made_up_setting(tmp_path)
+    settings = json.loads((data / "settings.json").read_text())
+    settings["display.share"] = {"type": "number", "min": 0, "max": 1, "input": "integer_fit"}
+    (data / "settings.json").write_text(json.dumps(settings))
+    builtin = load_builtin(data=data)
+    with pytest.raises(ConfigError, match="gives no value for settings.display.share"):  # the rule has to have one
         resolve(builtin, {}, FACTS_THOR)
+    resolved = resolve(builtin, {"settings": {"display": {"share": 0.5}}}, FACTS_THOR)
+    for app in ("fakeapp", "nethersx2"):
+        effects = effective(resolved, builtin.settings, app=app)
+        got = app_wanted(app, builtin.apps.mapping(app), builtin.apps.stored(app), builtin.settings, effects, None)
+        assert effects["display.share"].yours and got and "display.share" not in repr(got)
+    line = "\n  display.share: {route: file, file: fake.ini, key: [Video, Scale], encoder: text}\n"
+    with (data / "apps" / "fakeapp.yaml").open("a") as mapping:
+        mapping.write(line)
+    with pytest.raises(ConfigError, match="display.share: a number the integer_fit rule reads takes no route"):
+        load_builtin(data=data).apps.mapping("fakeapp")
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_adding_a_setting.py`. Expected: 2 failed, 2 passed; the first with
  `the built-in data gives no value for settings.hotkeys.modifier`, the second for a note that names `display.share`.

- [ ] **Step 3: Leave alone what no tier sets**

`src/reap/appdata/mapping.py`:

```diff
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index 3e7e8df..cf9232f 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -683,6 +683,9 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
             if setting.device_wide:
                 problems.append(f"{here}: a device setting takes no route")
                 continue
+            if setting.input is not None:
+                problems.append(f"{here}: a number the {setting.input} rule reads takes no route")
+                continue
             if route.route == "file":
                 if route.file not in own:
                     problems.append(f"{here}: {route.file} isn't a file place with its own keys")
```

`src/reap/config/validate.py`:

```diff
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index 655de0d..e07e966 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -394,10 +394,12 @@ def validate_resolved(values: dict, where: str, settings: dict[str, Setting] | N
         elif "package" not in spec and not is_package_name(str(spec.get("pack_id", ""))):
             problems.add(f"apps.{key}: `pack_id` {spec.get('pack_id')!r} is not a package name, so `package` is required")
     for setting in settings.values():
+        if not (setting.device_wide or setting.group == "folders" or setting.input is not None):
+            continue  # no value means reap doesn't manage it
         path = ("device", setting.leaf) if setting.device_wide else ("settings", setting.group, setting.leaf)
         if not _has(values, path):
             problems.add(
-                f"the built-in data gives no value for {'.'.join(path)}; every setting needs a default"
-                " (docs/topics/settings.md#adding-a-setting)"
+                f"the built-in data gives no value for {'.'.join(path)}; a device setting, a folder and a rule's input"
+                " each need a default (docs/topics/settings.md#adding-a-setting)"
             )
     problems.raise_if_any()
```

`src/reap/settings/wanted.py`:

```diff
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index f5861f8..9be3dca 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -127,13 +127,13 @@ def _by_hand(
     by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str, roms: list[str],
     system_files: list[str],
 ) -> list[Instruction]:
-    """Every setting's value once, with where the app sets them all, but for a folder set to `none`. `roms` and
-    `system_files` are the folders `folders.roms` and `folders.system_files` name for the app, its systems' own; empty, the
-    setting's value is the folder."""
+    """Each value in effect once, with where the app sets them all, but for a folder set to `none` and a rule's input. `roms`
+    and `system_files` are the folders `folders.roms` and `folders.system_files` name for the app, its systems' own; empty,
+    the setting's value is the folder."""
     own = {"folders.roms": roms, "folders.system_files": system_files}
     got = []
     for name, setting in settings.items():
-        if setting.device_wide:
+        if setting.device_wide or setting.input is not None or name not in effective:
             continue
         value = effective[name].value
         shown = your_folder(storage, value) if setting.group == "folders" else text(value)
@@ -155,6 +155,11 @@ def _shape(mapping: Mapping, stored: StoredScan | None) -> str:
     return "none"
 
 
+def _value(effective: _Effective, name: str, unset: str) -> str:
+    """A setting's value as text; `unset` where no tier gives it one."""
+    return text(effective[name].value) if name in effective else unset
+
+
 def _is_action(name: str) -> bool:
     """A hotkey action: a `hotkeys.*` setting other than the modifier."""
     return name.startswith("hotkeys.") and name != "hotkeys.modifier"
@@ -197,11 +202,11 @@ def _unwritable_modifier(
 
 
 def _unrouted(mapping: Mapping, settings: dict[str, Setting], shape: str) -> Iterator[str]:
-    """The settings the app has no route for, other than folders. The binds' swap carries `controls.layout`; an app
-    without a modifier key has nothing a modifier route could write (a chord holds it, or the app-level note says it
-    can't be held)."""
+    """The settings the app has no route for, other than folders and a rule's inputs. The binds' swap carries
+    `controls.layout`; an app without a modifier key has nothing a modifier route could write (a chord holds it, or the
+    app-level note says it can't be held)."""
     for name, setting in settings.items():
-        if setting.device_wide or setting.group == "folders" or name in mapping.settings:
+        if setting.device_wide or setting.group == "folders" or setting.input is not None or name in mapping.settings:
             continue
         if name == "controls.layout" and mapping.binds is not None:
             continue
@@ -240,7 +245,7 @@ def _binds(app: str, mapping: Mapping, effective: _Effective, arrangement: Arran
         return []
     if arrangement is None:
         return [Note(f"{app}: no controller facts for this model, so no binds")]
-    swap = text(effective["controls.layout"].value) == "nintendo" and "controls.layout" not in mapping.settings
+    swap = _value(effective, "controls.layout", "xbox") == "nintendo" and "controls.layout" not in mapping.settings
     got: list[KeyChange | Note] = []
     if binds.device is not None:
         try:
@@ -295,13 +300,13 @@ def app_wanted(
     system_files: list[str] | None = None,
 ) -> list[KeyChange | Instruction | Note]:
     """What `app` should hold for the values in `effective`, in this order: each route in the mapping's order, a note
-    for each setting it has no route for (one for all its hotkeys when it routes none), then its binds. A mapping's
-    `by_hand` block gives one instruction per setting instead, its folders on `storage`, and its ROM and system-files
-    folders the ones in `roms` and `system_files`, where there are any."""
+    for each setting of yours it has no route for (one for all its hotkeys when it routes none), then its binds. A setting
+    with no value is left alone. A mapping's `by_hand` block gives one instruction per setting instead, its folders on
+    `storage`, and its ROM and system-files folders the ones in `roms` and `system_files`, where there are any."""
     if mapping.by_hand is not None:
         return _by_hand(mapping.by_hand, settings, effective, storage, roms or [], system_files or [])
     shape = _shape(mapping, stored)
-    mod = text(effective["hotkeys.modifier"].value)
+    mod = _value(effective, "hotkeys.modifier", "none")
     got: list[KeyChange | Instruction | Note] = []
     modifier = shape == "modifier" and mod != "none"  # under none, an action on its button alone is what you asked for
     unwritable = _unwritable_modifier(app, mapping, effective, arrangement) if modifier else None
@@ -309,6 +314,8 @@ def app_wanted(
         got.append(unwritable)
     cant_hold = False  # noted once for the app
     for name, route in mapping.settings.items():
+        if name not in effective:  # no tier gives it a value: reap doesn't manage it
+            continue
         if unwritable is not None and name.startswith("hotkeys."):
             continue
         if _is_action(name) and shape == "none" and mod != "none":
```

- [ ] **Step 4: Say so in the docs**

`docs/topics/configuration.md`:

```diff
diff --git a/docs/topics/configuration.md b/docs/topics/configuration.md
index b07a2c8..0b6c8ad 100644
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -128,8 +128,9 @@ reap validates each tier and each device's merged result before doing anything:
   applies to the whole handheld, so it has no per-app, per-core or per-system value". `folders` isn't
   allowed under a core's or a system's: "a folder setting applies to an app or to every app; set it under
   settings or apps.<app>.settings".
-- **Every setting has a value** once the tiers merge; a setting with no built-in default is an error
-  naming it.
+- **A `device.*` setting, a `folders.*` setting and a number a rule reads** each have a value once the tiers merge; one with
+  no built-in default is an error naming it. Any other setting may have none, and reap then leaves it alone
+  ([settings.md](settings.md#a-setting-with-no-default)).
 - **An app's own keys:** `apps.<app>.raw` is checked against that app's stored scan
   ([scanning.md](scanning.md#the-two-files-for-each-app)), with the closest key suggested. An app with no
   stored scan takes no raw keys. `cores.<core>.options` is refused: a core's stored facts hold no options
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index ff8efdf..37126f5 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -268,7 +268,7 @@ Rules:
 The settings are data, not code. `src/reap/data/settings.json` lists each setting by its name,
 `group.name`, with its value type and what that type takes. A setting in the `device` group applies
 to the whole handheld, so it goes under `device:` and has no per-app, per-core or per-system override.
-Each setting's default sits in `src/reap/data/defaults.yaml`, like every other built-in value.
+A setting's default sits in `src/reap/data/defaults.yaml`, like every other built-in value.
 Validation, `reap config show` and the settings step all read that list, and none of them names a
 setting in code.
 
@@ -296,12 +296,20 @@ An entry may hold two more fields:
 - **`derived`** maps a value to the rule that works it out, for one app or one system on one device, giving one of the
   setting's plain values: `{"true": "integer_fit"}` on a `bool`, or a word a `number` takes beside its numbers,
   `{"auto": "resolution_fit"}`.
-- **`input`** names the rule that reads the setting. Such a setting is a number, and reaches no app.
+- **`input`** names the rule that reads the setting. Such a setting is a number, and reaches no app: no mapping routes it,
+  `plan` never notes it, and no app set by hand is asked for it. It needs a built-in default.
 
 The rules are a closed vocabulary in `reap.appdata`, `integer_fit` and `resolution_fit`.
 The button positions, and the slots a mapping binds (the buttons and the eight stick directions), are
 closed vocabularies in `reap.appdata`, like the stored scan's: a value outside them is refused.
 
+### A setting with no default
+
+A setting may have no built-in default. Until some tier gives it a value, reap doesn't manage it: no key is written, no
+instruction is listed and no note is printed. Once a tier sets it, no higher one can hand it back to the app, since the
+waterfall has no "unset" ([configuration.md](configuration.md#merging)): choose another value instead. A `device.*` or a
+`folders.*` setting needs a default, since reap reads those itself.
+
 ## Adding a setting
 
 A new setting, such as the planned display settings, needs one change in each of the three
@@ -309,7 +317,7 @@ features:
 
 | feature | change | code? |
 |---|---|---|
-| declaring (this doc) | one entry in `settings.json`, and its default in `defaults.yaml`; a chipset profile may override it | no |
+| declaring (this doc) | one entry in `settings.json`, and its default in `defaults.yaml` where it has one; a chipset profile may set or override it | no |
 | knowing ([scanning.md](scanning.md)) | a line in each app's mapping, pointing at a key in that app's stored scan. The scans already hold every key, so nothing is rescanned. An app without such a key gets no line, and `plan` says so where you set it | no |
 | writing ([writing.md](writing.md)) | nothing, unless the value needs an encoding no app uses yet. Then that one encoder is added ([writing.md](writing.md#encoders-and-formats)) | only a new encoder |
 
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 1955 passed 1 skipped.
- [ ] **Step 6: Commit:** `git commit -m "A setting may have no default, and a rule's input reaches no app"`

---

### Task 4: Each value as the app's own key takes it

Numbers as numbers; true and false in the key's own words; an enum in the form the app writes, so PPSSPP gets `3 (VULKAN)`; and a
value with nowhere to go in the app's key as a note. Raw keys aren't written yet: `spelled` is what writes a raw bool when they are.

**Files:** Modify `src/reap/appdata/scan.py`, `mapping.py`, `__init__.py`; `src/reap/settings/encoders.py`, `wanted.py`;
`docs/topics/scanning.md`, `settings.md`, `docs/architecture.md`. Test: `tests/test_appdata.py`, `test_settings_wanted.py`.

**Interfaces:**
- Produces, from `reap.appdata`: `bool_words(key) -> tuple[str, str] | None`; `spelled(key, value) -> str`, a `ValueError` for a
  bool in a key with no stored default.
- `encode(…, key: Key | None = None)`; the `text` encoder uses it, the others take and ignore it.
- `_route(app, setting, route, value, mapping, stored, arrangement, chord)` in `wanted.py`.

- [ ] **Step 1: Write the failing tests**

`tests/test_appdata.py`:

```diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index dd4abd9..c8f9696 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -65,6 +65,7 @@ from reap.appdata import (
     save_reviewed,
     save_stored,
     screen_from,
+    spelled,
     stored_rate,
     system_item,
     text,
@@ -902,7 +903,7 @@ def test_check_mapping_against_the_stored_scan(tmp_path):
     assert "settings.hotkeys.menu: nope.cfg isn't a file place with its own keys" in message
     assert "settings.hotkeys.exit: retroarch.cfg has no key video_smoothe (did you mean `video_smooth`?)" in message
     assert "settings.controls.layout: values: missing nintendo" in message and "values: unknown snes" in message
-    assert "settings.folders.roms: only an enum or button setting takes values" in message
+    assert "settings.folders.roms: only an enum, a button, a whole number or a bool setting takes values" in message
     assert "binds.south: retroarch.cfg has no key input_player1_z_btn" in message
     assert "data_folder: this app's data folder can't move" in message
     assert "unbound: a file route for a button setting needs what the app writes for a button bound to nothing" in message
@@ -923,6 +924,66 @@ def test_check_mapping_against_the_stored_scan(tmp_path):
         check_mapping(write(tmp_path, "unbound: nul\nsettings:\n  hotkeys.menu: {route: by_hand, where: w}\n"), stored, SETTINGS)
 
 
+def one_line(tmp_path, setting, key, values=""):
+    """What check_mapping says of one file route, from `setting` to the made-up app's one key."""
+    facts = Facts(Build("org.example.app", None, 34), "1.0", {CFG: PLACES[CFG]}, None, (key,))
+    body = f"settings:\n  {setting.name}: {{route: file, file: {CFG}, key: {key.key[0]}, encoder: text{values}}}\n"
+    try:
+        check_mapping(write(tmp_path, body), StoredScan("retroarch", SOURCE, facts), {setting.name: setting})
+    except ConfigError as exc:
+        return str(exc).split(f"settings.{setting.name}: ", 1)[1]
+    return None
+
+
+def test_a_value_may_be_missing_only_where_the_apps_key_has_none_left(tmp_path):
+    shape = Setting("display.aspect", "enum", ("original", "4:3", "stretch"))
+    stretch = Key(CFG, ("DisplayStretch",), "bool", default="False")
+    assert one_line(tmp_path, shape, stretch, ", values: {original: 'False', stretch: 'True'}") is None
+    assert one_line(tmp_path, shape, stretch, ", values: {original: 'False'}") == "values: missing 4:3, stretch"
+    assert one_line(tmp_path, shape, stretch, ", values: {original: 'false', stretch: 'true'}").startswith(
+        "values: DisplayStretch is one of False, True, not false, true")
+    choice = Key(CFG, ("aspect",), "enum", values=(("0", "Auto"), ("1", "Wide"), ("2", "Fill")))
+    assert one_line(tmp_path, shape, choice, ", values: {original: '0', stretch: '2'}") == "values: missing 4:3"  # 1 is free
+    anything = Key(CFG, ("aspect",), "int")  # the scan doesn't say what it holds
+    assert one_line(tmp_path, shape, anything, ", values: {original: '0', stretch: '2'}") == "values: missing 4:3"
+
+
+def test_a_bool_setting_needs_a_key_whose_default_says_how_the_app_spells_it(tmp_path):
+    switch = Setting("display.integer_scale", "bool")
+    assert one_line(tmp_path, switch, Key(CFG, ("integer",), "bool", default="no")) is None
+    unread = "integer isn't a bool key with a stored default, which says how the app spells true and false"
+    assert one_line(tmp_path, switch, Key(CFG, ("integer",), "bool")) == unread
+    assert one_line(tmp_path, switch, Key(CFG, ("integer",), "int", default="0")) == unread
+    typed = one_line(tmp_path, switch, Key(CFG, ("integer",), "bool", default="no"), ", values: {true: 'yes', false: 'no'}")
+    assert typed.startswith("true and false are spelled as the key's stored default is")
+
+
+def test_a_number_is_written_as_itself_or_by_a_value_for_each(tmp_path):
+    key = Key(CFG, ("height",), "int", default="480")
+    scale = Setting("display.scale", "number", min=1, max=3, whole=True)
+    assert one_line(tmp_path, scale, key) is None
+    assert one_line(tmp_path, scale, key, ", values: {1: '480', 2: '960', 3: '1440'}") is None
+    assert one_line(tmp_path, scale, key, ", values: {1: '480', 4: '1920'}") == (
+        "values: unknown 4\n  settings.display.scale: values: missing 2, 3")
+    assert one_line(tmp_path, Setting("display.gain", "number", min=0, max=1), key, ", values: {0: '0'}") == "only a whole number takes values"
+
+
+@pytest.mark.parametrize("default, words", [
+    ("false", ("true", "false")), ("True", ("True", "False")), ("no", ("yes", "no")), ("on", ("on", "off")), ("0", ("1", "0")),
+])
+def test_true_and_false_are_spelled_as_the_keys_default_is(default, words):
+    key = Key(CFG, ("k",), "bool", default=default)
+    assert (spelled(key, True), spelled(key, False)) == words
+    with pytest.raises(ValueError, match="no stored default to spell true and false by"):
+        spelled(Key(CFG, ("k",), "bool"), True)
+
+
+def test_an_enums_value_is_written_in_the_apps_form():
+    key = Key("ppsspp.ini", ("Graphics", "GraphicsBackend"), "enum", values=(("0", "OPENGL"), ("3", "VULKAN")), written_as="{value} ({label})")
+    assert spelled(key, "3") == "3 (VULKAN)" and spelled(key, 0) == "0 (OPENGL)"
+    assert spelled(replace(key, written_as=None), "3") == "3"
+
+
 def test_a_mapping_names_a_list_key_as_stored(tmp_path):
     # find_key also finds Recent/FileName{n} by Recent/FileName3, as a raw key names it; a mapping line naming
     # FileName3 would give uses() a key path the scan's Broken check never matches
```

`tests/test_settings_wanted.py`:

```diff
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
index 8ccb8ba..5c199c8 100644
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -5,7 +5,8 @@ import pytest
 import yaml
 
 from reap.appdata import (
-    Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Mapping, Place, Route, Source, StoredScan, data_dir, load_model, load_settings,
+    Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Key, Mapping, Place, Route, Setting, Source, StoredScan, data_dir,
+    load_model, load_settings,
 )
 from reap.config.builtin import load_builtin
 from reap.config.resolve import Resolved
@@ -194,6 +195,28 @@ def test_a_route_that_isnt_built_is_a_note():
     assert notes(got) == ["fakeapp controls.layout: the automation route isn't built"]
 
 
+def one_setting(setting, key, value, values=None):
+    """What a made-up app gets for one setting of yours, on a file route to its one key."""
+    place = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.ini"),))
+    stored = StoredScan("fakeapp", Source("r", "v1", "c"), Facts(Build("org.example", None, 34), "v1", {"a.ini": place}, None, (key,)))
+    mapping = Mapping("fakeapp", None, {setting.name: Route("file", file="a.ini", key=key.key, encoder="text", values=values)})
+    (got,) = app_wanted("fakeapp", mapping, stored, {setting.name: setting}, {setting.name: InEffect(value, "settings", True)}, None)
+    return got.value if isinstance(got, KeyChange) else got.text
+
+
+def test_a_value_is_written_as_the_apps_key_takes_it():
+    assert one_setting(Setting("x.on", "bool"), Key("a.ini", ("On",), "bool", default="no"), True) == "yes"
+    assert one_setting(Setting("x.n", "number", min=1, max=8, whole=True), Key("a.ini", ("N",), "int"), 3) == "3"
+    backend = Key("a.ini", ("B",), "enum", values=(("0", "OPENGL"), ("3", "VULKAN")), written_as="{value} ({label})")
+    assert one_setting(Setting("x.b", "enum", ("opengl", "vulkan")), backend, "vulkan", {"opengl": "0", "vulkan": "3"}) == "3 (VULKAN)"
+
+
+def test_a_value_the_app_has_none_for_is_a_note_and_nothing_written():
+    stretch = Key("a.ini", ("Stretch",), "bool", default="False")
+    shape = Setting("x.shape", "enum", ("original", "4:3", "stretch"))
+    assert one_setting(shape, stretch, "4:3", {"original": "False", "stretch": "True"}) == "fakeapp x.shape: it has no 4:3"
+
+
 def test_arrangement_for_the_dmg_in_retro_is_its_one_arrangement_with_a_note():
     arrangement, note = arrangement_for(DMG, "retro")
     assert arrangement is DMG.arrangements["xbox"] and "has one arrangement, xbox" in note
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_appdata.py tests/test_settings_wanted.py`. Expected: an error collecting
  `test_appdata.py`, `cannot import name 'spelled'`, which stops the run.

- [ ] **Step 3: Spell a value by its key, and check a line's values against it**

`src/reap/appdata/__init__.py`:

```diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 9946d0d..c77b4d2 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -88,6 +88,7 @@ from reap.appdata.scan import (
     Source,
     StoredScan,
     System,
+    bool_words,
     check_raw_value,
     command_json,
     data_folder_moves,
@@ -102,6 +103,7 @@ from reap.appdata.scan import (
     place_json,
     raw_files,
     save_stored,
+    spelled,
     system_item,
     system_json,
     you_pick,
```

`src/reap/appdata/mapping.py`:

```diff
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index cf9232f..3ae740a 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -17,7 +17,7 @@ from typing import Any
 import yaml
 
 from reap.appdata.common import BUTTONS, SLOTS, _check, _path, _write_atomic, text
-from reap.appdata.scan import StoredScan, data_folder_moves, find_key, own_files, you_pick
+from reap.appdata.scan import Key, StoredScan, bool_words, data_folder_moves, find_key, own_files, you_pick
 from reap.appdata.settings import Setting
 from reap.errors import ConfigError
 
@@ -586,6 +586,53 @@ def _hint(word: str, choices: Iterable[str]) -> str:
     return f" (did you mean `{close[0]}`?)" if close else ""
 
 
+def _held(key: Key) -> set[str] | None:
+    """Every value the app's key can hold, by the stored scan: a bool's two words, an enum's values. None where the scan
+    doesn't say."""
+    if key.values is not None:
+        return {value for value, _label in key.values}
+    words = bool_words(key)
+    return set(words) if words is not None else None
+
+
+def _value_problems(setting: Setting, route: Route, key: Key | None) -> list[str]:
+    """What is wrong with a route's `values` for its setting. A file route's are checked against its `key` too: each is one
+    the key can hold, and a value of the setting's may be missing only where the key has none left for it, so the scan
+    shows that the app can't take it (docs/topics/scanning.md#appyaml-the-mapping)."""
+    filed = route.route == "file"
+    if route.values is None:
+        if filed and setting.type == "enum":
+            return ["an enum setting's file route needs values"]
+        if filed and setting.type == "bool" and key is not None and bool_words(key) is None:
+            return [f"{'/'.join(key.key)} isn't a bool key with a stored default, which says how the app spells true and false"]
+        return []
+    if setting.type == "number" and not setting.whole:
+        return ["only a whole number takes values"]
+    if setting.type == "bool" and filed:
+        return ["true and false are spelled as the key's stored default is, so a file route takes no values"]
+    if setting.type == "number":
+        allowed = tuple(text(number) for number in range(setting.min, setting.max + 1))
+    else:
+        allowed = {"enum": setting.values, "button": BUTTONS + ("none",), "bool": ("true", "false")}.get(setting.type)
+    if allowed is None:
+        return ["only an enum, a button, a whole number or a bool setting takes values"]
+    problems = []
+    if filed and setting.type == "button" and any(ours == "none" for ours, _theirs in route.values):
+        problems.append("values: unbound says how none is written")
+    given = {ours for ours, _theirs in route.values}
+    if unknown := sorted(given - set(allowed)):
+        problems.append(f"values: unknown {', '.join(unknown)}")
+    if not filed or setting.type not in ("enum", "number"):
+        return problems
+    taken, held = {theirs for _ours, theirs in route.values}, _held(key) if key is not None else None
+    if held is not None and (wrong := sorted(taken - held)):
+        problems.append(f"values: {'/'.join(key.key)} is one of {', '.join(sorted(held))}, not {', '.join(wrong)}")
+    absent = [value for value in allowed if value not in given]
+    if absent and (held is None or held - taken):
+        problems.append(f"values: missing {', '.join(absent)}")
+    return problems
+
+
 def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[str, Setting]) -> None:
     """Check what the mapping names against the app's stored scan and the settings list: every setting, file and
     key it names exists, and its values fit the setting. Every problem is listed in one ConfigError."""
@@ -686,6 +733,7 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
             if setting.input is not None:
                 problems.append(f"{here}: a number the {setting.input} rule reads takes no route")
                 continue
+            key = None
             if route.route == "file":
                 if route.file not in own:
                     problems.append(f"{here}: {route.file} isn't a file place with its own keys")
@@ -693,18 +741,8 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
                     problems.append(f"{here}: {problem}")
                 elif problem := key_problem(route.file, route.key):
                     problems.append(f"{here}: {problem}")
-                if setting.type == "enum" and route.values is None:
-                    problems.append(f"{here}: an enum setting's file route needs values")
-                if setting.type == "button" and route.values is not None and any(ours == "none" for ours, _theirs in route.values):
-                    problems.append(f"{here}: values: unbound says how none is written")
-            if route.values is not None and setting.type in ("path", "folder", "absolute_path"):
-                problems.append(f"{here}: only an enum or button setting takes values")
-            elif route.values is not None:
-                allowed = setting.values if setting.type == "enum" else BUTTONS + ("none",)
-                given = {ours for ours, _theirs in route.values}
-                if unknown := sorted(given - set(allowed)):
-                    problems.append(f"{here}: values: unknown {', '.join(unknown)}")
-                if route.route == "file" and setting.type == "enum" and (absent := sorted(set(allowed) - given)):
-                    problems.append(f"{here}: values: missing {', '.join(absent)}")
+                else:
+                    key = find_key(facts, route.file, route.key)
+            problems.extend(f"{here}: {problem}" for problem in _value_problems(setting, route, key))
     if problems:
         raise ConfigError(f"{mapping.app}.yaml:\n  " + "\n  ".join(problems))
```

`src/reap/appdata/scan.py`:

```diff
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index b870b56..fd472fd 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -636,6 +636,31 @@ def find_key(facts: Facts, file: str, key: tuple[str, ...]) -> Key | None:
     return listed
 
 
+# How apps spell true and false in a file. No word is in two pairs, so a key's stored default says which is its own.
+_BOOL_WORDS = (("true", "false"), ("True", "False"), ("yes", "no"), ("on", "off"), ("1", "0"))
+
+
+def bool_words(key: Key) -> tuple[str, str] | None:
+    """How the app writes true and false in a `bool` key, by the key's stored default. None for a key of another type, or
+    one whose source gives no default."""
+    return next((words for words in _BOOL_WORDS if key.type == "bool" and key.default in words), None)
+
+
+def spelled(key: Key, value: Any) -> str:
+    """A value as the app writes it in `key`: true or false in the key's own words, and an enum's value in its
+    `written_as` form, with its label. Any other as text."""
+    if isinstance(value, bool):
+        words = bool_words(key)
+        if words is None:
+            raise ValueError(f"{'/'.join(key.key)}: no stored default to spell true and false by")
+        return words[0] if value else words[1]
+    written = text(value)
+    labels = dict(key.values or ())
+    if key.written_as is None or written not in labels:
+        return written
+    return key.written_as.replace("{value}", written).replace("{label}", labels[written] or "")
+
+
 _HEX = re.compile(r"^(0x)?[0-9A-Fa-f]+$")
 # reap's handler keeps one key per line in each
 _LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml", "flycast_mapping")
```

`src/reap/settings/encoders.py`:

```diff
diff --git a/src/reap/settings/encoders.py b/src/reap/settings/encoders.py
index e1f4f24..6725d36 100644
--- a/src/reap/settings/encoders.py
+++ b/src/reap/settings/encoders.py
@@ -9,7 +9,7 @@ from collections.abc import Callable
 from dataclasses import replace
 from typing import Any
 
-from reap.appdata import SLOTS, Arrangement, Signal, text
+from reap.appdata import SLOTS, Arrangement, Key, Signal, spelled, text
 
 _NO_FACTS = "no controller facts for this model"
 # Dolphin's names for the keycodes the models' pads send: KEYCODE_NAMES in ControllerInterface/Android/Android.cpp, at
@@ -69,15 +69,17 @@ def _one_button(encoder: str, chord: str | None) -> None:
         raise Unencodable(f"{encoder} can't write a two-button chord")
 
 
-def _text(value: Any, *, values: _Values, chord: str | None, **_: Any) -> str:
+def _text(value: Any, *, values: _Values, chord: str | None, key: Key | None, **_: Any) -> str:
+    """The value, or its `values` entry, as the app writes it in `key` (`reap.appdata.spelled`), or as text without one."""
     if text(value) != "none":  # a hotkey set to none names no chord
         _one_button("text", chord)
     entry = _entry(values, value)
-    return entry if entry is not None else text(value)
+    given = entry if entry is not None else value
+    return spelled(key, given) if key is not None else text(given)
 
 
 def _keycode(
-    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None
+    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
 ) -> str:
     if value == "none":  # a hotkey set to none names no chord
         return _unbound(values, unbound)
@@ -99,7 +101,7 @@ def _binding_input(arrangement: Arrangement | None, slot: str) -> str:
 
 
 def _ppsspp_binding(
-    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None
+    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
 ) -> str:
     if value == "none":
         return _unbound(values, unbound)
@@ -109,7 +111,7 @@ def _ppsspp_binding(
 
 
 def _dolphin_expression(
-    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None
+    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
 ) -> str:
     """One slot as Dolphin's bind expression: the control's name between backticks, `` `Button A` `` for a key,
     `` `Axis 17+` `` for an axis and the way it moves."""
@@ -133,7 +135,7 @@ def _flycast_input(signal: Signal) -> str:
 
 
 def _flycast_binding(
-    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None
+    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None, **_: Any
 ) -> str:
     """One slot, or the modifier and the slot in the order they're pressed, `109,99`. Flycast wants a chord's inputs one
     right after the other. The Nova's triggers send a key first, then an axis (devices.md, Trigger keycodes), and
@@ -173,7 +175,9 @@ def encode(
     unbound: str | None,
     arrangement: Arrangement | None,
     chord: str | None = None,
+    key: Key | None = None,
 ) -> str:
     """`value` as the encoder writes it. `chord` is the modifier's slot, held with `value`, for an encoder that writes
-    a chord. Raises Unencodable for a value it can't write here."""
-    return HANDLERS[encoder](value, values=values, unbound=unbound, arrangement=arrangement, chord=chord)
+    a chord. `key` is the stored key it's written in, for `text`, which spells a value as that key does. Raises
+    Unencodable for a value it can't write here."""
+    return HANDLERS[encoder](value, values=values, unbound=unbound, arrangement=arrangement, chord=chord, key=key)
```

`src/reap/settings/wanted.py`:

```diff
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index 9be3dca..f609370 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -10,7 +10,8 @@ from dataclasses import dataclass, replace
 from typing import Any, Iterator
 
 from reap.appdata import (
-    ONE_ACTION_FORMATS, Arrangement, ByHand, Command, Controller, Facts, Mapping, Route, Setting, StoredScan, no_folder, text,
+    ONE_ACTION_FORMATS, Arrangement, ByHand, Command, Controller, Facts, Mapping, Route, Setting, StoredScan, find_key,
+    no_folder, text,
 )
 from reap.config.settings import InEffect
 from reap.settings.encoders import Unencodable, encode
@@ -166,13 +167,20 @@ def _is_action(name: str) -> bool:
 
 
 def _route(
-    app: str, name: str, route: Route, value: Any, mapping: Mapping, arrangement: Arrangement | None, chord: str | None
+    app: str, setting: Setting, route: Route, value: Any, mapping: Mapping, stored: StoredScan | None,
+    arrangement: Arrangement | None, chord: str | None,
 ) -> KeyChange | Instruction | Note:
-    """One setting by its route. `chord` is the modifier a hotkey action is held with."""
+    """One setting by its route. `chord` is the modifier a hotkey action is held with. A value the line leaves out is one
+    the app has none for, which check_mapping sees to."""
+    name = setting.name
     if route.route == "file":
+        if setting.type in ("enum", "number") and route.values is not None and text(value) not in dict(route.values):
+            return Note(f"{app} {name}: it has no {text(value)}")
+        key = find_key(stored.facts, route.file, route.key) if stored is not None else None
         try:
             encoded = encode(
-                route.encoder, value, values=route.values, unbound=mapping.unbound, arrangement=arrangement, chord=chord
+                route.encoder, value, values=route.values, unbound=mapping.unbound, arrangement=arrangement, chord=chord,
+                key=key,
             )
         except Unencodable as exc:
             return Note(f"{app} {name}: {exc}")
@@ -329,9 +337,9 @@ def app_wanted(
         chord = mod if _is_action(name) and shape == "chords" and mod != "none" else None
         if chord is not None and text(effective[name].value) == chord:  # no chord: an app may read it as the button alone
             got.append(Note(f"{app} {name}: {chord} is the hotkey modifier itself"))
-            got.append(_route(app, name, route, "none", mapping, arrangement, None))  # or an earlier bind would stay
+            got.append(_route(app, settings[name], route, "none", mapping, stored, arrangement, None))  # or an earlier bind would stay
             continue
-        got.append(_route(app, name, route, effective[name].value, mapping, arrangement, chord))
+        got.append(_route(app, settings[name], route, effective[name].value, mapping, stored, arrangement, chord))
     got += _no_key_notes(app, mapping, settings, effective, shape)
     got += _binds(app, mapping, effective, arrangement)
     return _one_action_each(app, mapping, stored, got, mod)
```

- [ ] **Step 4: Say so in the docs**

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 84cb2e8..311fca9 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -63,7 +63,7 @@ pack release ──────fetch──────────────
 | `context.py` | `Context`: workspace, adb, http, output streams, the yes/no prompt | |
 | `net.py` | `Http`: HTTPS only, browser headers, `GITHUB_TOKEN`, conditional downloads | [pack.md](topics/pack.md#http) |
 | `appdata/__init__.py` | the names the rest of reap imports, all from `reap.appdata`; the modules below are the package's own business | |
-| `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `data_folder_moves`, `you_pick`, `find_key`, `check_raw_value`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
+| `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `data_folder_moves`, `you_pick`, `find_key`, `check_raw_value`), and how the app writes a value in a key (`bool_words`, `spelled`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, with `rule_for`, the rule that works a derived value out; `load_settings`), and the rules' names (`RULES`) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
 | `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/model.py` | the models' stored facts, `data/models/`: a file's two blocks (`StoredModel`; `model_from`), writing them deterministically (`dump_model`, `save_model`), and reading them back, refusing a file edited by hand (`load_model`) | [scanning.md](topics/scanning.md#the-facts) |
```

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index ba605e4..f00e55d 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -397,15 +397,23 @@ Each route:
 
 | route | holds | checked |
 |---|---|---|
-| `file` | `file`, `key` (a key path; a one-name path may be written as a string), `encoder` ([writing.md](writing.md#encoders-and-formats)); `values`, required for an enum setting | `file` and `key` as for `binds`; for an enum setting, `values` names every one of its values |
+| `file` | `file`, `key` (a key path; a one-name path may be written as a string), `encoder` ([writing.md](writing.md#encoders-and-formats)); `values`, required for an enum setting | `file` and `key` as for `binds`; `values` as below |
 | `by_hand` | `where`: where the setting is in the app; optionally `values` | text |
 | `import` | `file`: what reap writes for the app to import; `start: tap`, or `intent: <action>` for an intent the app exports | the shape only; **provisional** until the gate |
 | `automation` | `actions`: a non-empty list of adb steps; optionally `check`: what to look for on the screen afterwards | the shape only; **provisional** until the gate |
 
 - **`values`** maps each of the setting's values to the app's, as text, such as
-  `{xbox: "false", nintendo: "true"}`. Only an enum or a button setting takes it, and on any route every
-  setting value it names is one of the setting's: an enum's values, or for a button the 16 positions and
-  `none`.
+  `{xbox: "false", nintendo: "true"}`. An enum, a button, a whole number or a bool setting takes it, and on any route every
+  setting value it names is one of the setting's: an enum's values, for a button the 16 positions and
+  `none`, or a number from the setting's `min` to its `max`.
+- **On a file route, the stored scan decides what `values` may say:**
+  - a whole number without `values` is written as the number; with them, each number from `min` to `max` has one;
+  - a bool setting takes none. True and false are spelled as the key's stored `default` is, `yes` and `no` for a default of
+    `yes`, so a bool setting's key is a `bool` with a default;
+  - each app value is one the key can hold, where the scan says: a `bool`'s two words, or an enum's `values`;
+  - every one of an enum setting's values is there, unless the key has no value left for it. PPSSPP's `DisplayStretch` is a
+    `bool` whose words mean `original` and `stretch`, so the scan itself shows that `4:3` has nowhere to go. Then `plan`
+    notes `ppsspp display.aspect: it has no 4:3` for that value, and reap writes nothing.
 - **The gate** is the decision, once every app's routes are counted, whether reap builds imports and
   automation. Until then a mapping may record those two routes as candidates, checked for shape only.
 - **Checked when:** `load_mapping` refuses a mapping whose shape is wrong: a block, or a field of one, it
@@ -438,7 +446,8 @@ The vocabularies are closed in `reap.appdata`, as the stored scan's are:
   `right_stick_down`, `right_stick_left` and `right_stick_right`. The triggers are the positions `l2` and
   `r2`: whether a model sends a keycode or an axis for them is for its controller facts and the encoder.
 - **Routes:** `file`, `import`, `automation`, `by_hand`.
-- **Encoders:** `text` (the value, or its `values` entry, as text), `keycode` (the position's keycode on this
+- **Encoders:** `text` (the value, or its `values` entry, as the app writes it in that key: true and false in the key's own
+  words, an enum's value in its `written_as` form), `keycode` (the position's keycode on this
   model, as a number; a position that sends only an axis there gets a note naming
   `reap-scan models probe --slots`), `device_name` (the pad's name on this model), `ppsspp_binding`
   (PPSSPP's `binding` form: `10-<keycode>` for the first pad, or `10-<4000 + axis*2, +1 if negative>` for an
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 37126f5..fa34a96 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -260,6 +260,7 @@ Rules:
   `reap config show` show `(secret)` in its place.
 - **Once raw keys are written:**
   - a raw key beats a setting that writes the same key, and `plan` names both;
+  - a true or false is spelled as the key's stored default is (`yes` for a default of `no`), as a setting's is;
   - one that the app keeps in private storage can't be written over adb, so its route is by hand
     ([writing.md](writing.md#routes)).
 
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 1966 passed 1 skipped. Every shipped mapping still passes `check_mapping`.
- [ ] **Step 6: Commit:** `git commit -m "A value is written as the app's own key takes it, and one the key has no room for is a note"`

---

### Task 5: The rules

**Files:** Create `src/reap/settings/rules.py`, `tests/test_settings_rules.py`. Modify `src/reap/settings/wanted.py`, `step.py`;
`docs/topics/settings.md`, `writing.md`, `devices.md`, `docs/architecture.md`. Test: `tests/test_settings_wanted.py`,
`test_settings_step.py`.

**Interfaces:**
- Consumes: `resolved.values["screen"]`, absent or `None` for a model that hasn't been read; `Facts.native`; `RULES`.
- Produces: `Fit(screen=None, native=None, missing=None)`; `Derived(value, why=None)`; `work_out(rule, fit, values) -> Derived`,
  `values` being the settings in effect by name; `HANDLERS`; `screen_of(values) -> Screen | None`; `app_fit(screen, stored) -> Fit`.
- `app_wanted(…, fit: Fit = Fit())`; `KeyChange.why`, which `rescope` keeps and `plan` prints.
- In the tests, `bench(…, held=(1600, 1000))`: a made-up screen on which none of those tests' systems scales in whole steps, so
  that Tasks 7 to 9 leave them alone. `held=None` is a model whose screen hasn't been read.

- [ ] **Step 1: Write the failing tests.** Create `tests/test_settings_rules.py`, and change the other two:

Create `tests/test_settings_rules.py`:

```python
"""The rules that work a derived value out (docs/topics/settings.md#values-reap-works-out), on made-up sizes."""

import pytest

from reap.appdata import RULES, Native, Screen
from reap.settings.rules import HANDLERS, Derived, Fit, work_out


def screen(width, height):
    return Screen("Built-in Screen", (width, height), (height, width), (60,))


WIDE, SQUARE = screen(1920, 1080), screen(1240, 1080)
FOUR_THIRDS = Native((256, 224), 4 / 3)


def test_every_rule_has_a_handler():
    assert set(HANDLERS) == set(RULES)


def integer(size, on=WIDE, share=0.93, aspect=None):
    values = {"display.integer_scale_share": share, **({"display.aspect": aspect} if aspect else {})}
    return work_out("integer_fit", Fit(on, size), values)


def test_whole_steps_are_on_where_the_largest_that_fits_reaches_the_share():
    assert integer(Native((160, 144), 10 / 9)) == Derived(True, "7x is 93.3% of the screen")
    assert integer(FOUR_THIRDS) == Derived(False, "4x is 83.0% of the screen")
    assert integer(FOUR_THIRDS, share=0.8).value is True and integer(FOUR_THIRDS, share=0).value is True
    assert integer(Native((320, 240), 4 / 3), on=screen(1280, 960), share=1) == Derived(True, "4x is 100.0% of the screen")


def test_the_width_may_be_what_stops_the_next_step():
    game = Native((160, 144), 4 / 3)  # 192 wide as shown: 6.46 times across, 7.5 down
    assert integer(game, on=SQUARE) == Derived(False, "6x is 92.9% of the screen")


def test_the_shape_is_the_one_in_effect_and_never_whole_when_stretched():
    assert integer(FOUR_THIRDS, on=screen(1280, 960)).why == "4x is 93.4% of the screen"
    assert integer(FOUR_THIRDS, on=screen(1280, 960), aspect="16:9").why == "3x is 93.3% of the screen"  # 398 wide
    assert integer(Native((320, 240), 4 / 3), on=screen(1280, 960), aspect="stretch") == Derived(False)


def test_a_frame_larger_than_the_screen_or_with_no_one_size_fills_it():
    assert integer(Native((1024, 768), 4 / 3), on=screen(640, 480), share=0).value is False
    assert integer(None) == Derived(False)


def resolution(size, on=WIDE, target=1.0, most=8):
    return work_out("resolution_fit", Fit(on, size), {"display.resolution_target": target, "display.resolution_scale_max": most})


def test_the_scale_is_the_smallest_that_reaches_the_target_up_to_the_ceiling():
    psp = Native((480, 272), 480 / 272)
    assert resolution(psp) == Derived(4, "4 reaches 1.0 of 1080 lines")
    assert resolution(psp, target=0.95, most=2) == Derived(2, "4 reaches 0.95 of 1080 lines; ceiling 2")
    assert resolution(Native((640, 540), 4 / 3)) == Derived(2, "2 reaches 1.0 of 1080 lines")  # met exactly
    assert resolution(Native((640, 1200), 4 / 3), target=0.5).value == 1  # never less than the app's own


def test_a_picture_wider_than_the_screen_is_measured_by_the_height_it_is_shown_at():
    assert resolution(Native((480, 272), 16 / 9), on=screen(1280, 960)) == Derived(3, "3 reaches 1.0 of 720 lines")


@pytest.mark.parametrize("rule", RULES)
def test_nothing_is_worked_out_without_a_screen(rule):
    assert work_out(rule, Fit(None, FOUR_THIRDS), {}) == Derived(None)


def test_an_app_with_no_one_size_gets_no_scale():
    assert resolution(None) == Derived(None)
```

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index f4d3986..400abfd 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -35,6 +35,7 @@ from reap.state import DeviceState
 from reap.workspace import Workspace
 from tests.apkbuild import make_apk
 from tests.fakes import FakeDevice, device_props
+from tests.test_appdata import NOVA_SCREEN
 from tests.test_settings_formats import CFG as TASK_1_CFG, ES
 
 STORAGE = "/storage/emulated/0"
@@ -100,15 +101,20 @@ def planned(tmp_path, key, package, outcome="unchanged", target_sdk=28, permissi
     return AppPlan(Want(key, "pack", None, package, False, None), outcome, package, installed, inspect_apk(path), path, None)
 
 
-def bench(tmp_path, dev, apps, config=SNES, grants=(), step=None):
-    """The step, a DeviceRun for `dev` with `config`, and the earlier plans: `apps` (AppPlans) and `grants`."""
+def bench(tmp_path, dev, apps, config=SNES, grants=(), step=None, held=(1600, 1000)):
+    """The step, a DeviceRun for `dev` with `config`, and the earlier plans: `apps` (AppPlans) and `grants`. The model's
+    screen is `held` as it's held, whatever its shipped facts say: by default a made-up size at which none of these tests'
+    systems nearly fills it in whole steps. None is a model whose screen hasn't been read."""
     tmp_path.mkdir(parents=True, exist_ok=True)
     (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
     ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
     builtin, user = load_configs(ctx)
     facts = read_facts(dev)
     state = DeviceState.load(ctx.workspace.device_dir(facts.serial) / "state.json")
-    run = DeviceRun(ctx, dev, facts, resolve(builtin, user, facts), Pack("v7.19.0", ()), installed_packages(dev), state)
+    resolved = resolve(builtin, user, facts)
+    screen = {"name": "Built-in Screen", "held": list(held), "panel": list(held), "rates": [60]} if held else None
+    resolved.values["screen"] = {**NOVA_SCREEN, "screens": [screen]} if screen else None
+    run = DeviceRun(ctx, dev, facts, resolved, Pack("v7.19.0", ()), installed_packages(dev), state)
     earlier = {"apps": StepPlan("apps", data=AppsPlan(tuple(apps))), "grants": StepPlan("grants", data=list(grants))}
     return SimpleNamespace(dev=dev, run=run, earlier=earlier, step=step or SettingsStep(), ws=ctx.workspace)
 
@@ -1214,6 +1220,13 @@ def test_a_mapping_that_does_not_load_is_that_apps_problem(tmp_path, nova):
     assert plan.lines == [MODE_LINE]
 
 
+def test_a_model_whose_screen_hasnt_been_read_is_noted_once(tmp_path):
+    note = "no screen facts for this model: nothing that depends on the screen is worked out"
+    for held, notes in ((None, [note]), ((1600, 1000), [])):
+        b = bench(tmp_path, nova_device(), [], held=held)
+        assert b.step.plan(b.run, b.earlier).notes == notes
+
+
 def test_the_mode_alone_is_a_change_on_a_device_with_nothing_else(tmp_path):
     b = bench(tmp_path, nova_device(), [])
     plan = b.step.plan(b.run, b.earlier)
```

`tests/test_settings_wanted.py`:

```diff
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
index 5c199c8..27a1db9 100644
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -5,13 +5,14 @@ import pytest
 import yaml
 
 from reap.appdata import (
-    Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Key, Mapping, Place, Route, Setting, Source, StoredScan, data_dir,
-    load_model, load_settings,
+    Alternative, Apps, Binds, Build, ByHand, Chords, DeviceKey, Facts, Key, Mapping, Native, Place, Route, Screen, Setting, Source,
+    StoredScan, data_dir, load_model, load_settings,
 )
 from reap.config.builtin import load_builtin
 from reap.config.resolve import Resolved
 from reap.config.settings import InEffect, effective
 from reap.settings.encoders import HANDLERS, Unencodable
+from reap.settings.rules import Fit
 from reap.settings.wanted import (
     SWAP, Instruction, KeyChange, Note, Scoped, app_wanted, arrangement_for, frontend_changes,
 )
@@ -211,6 +212,42 @@ def test_a_value_is_written_as_the_apps_key_takes_it():
     assert one_setting(Setting("x.b", "enum", ("opengl", "vulkan")), backend, "vulkan", {"opengl": "0", "vulkan": "3"}) == "3 (VULKAN)"
 
 
+SCALE = {
+    "x.scale": Setting("x.scale", "number", min=1, max=8, whole=True, derived={"auto": "resolution_fit"}),
+    "display.resolution_target": Setting("display.resolution_target", "number", min=0.5, max=2, input="resolution_fit"),
+    "display.resolution_scale_max": Setting("display.resolution_scale_max", "number", min=1, max=8, input="resolution_fit"),
+}
+SCREEN = Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60,))
+
+
+def scaled(value, fit, mapping=None):
+    """What a made-up app gets for a scale of yours that a rule may work out."""
+    effects = {name: InEffect(given, "settings", True) for name, given in zip(SCALE, (value, 1.0, 8))}
+    mapping = mapping or Mapping("fakeapp", None, {"x.scale": Route("file", file="a.ini", key=("Scale",), encoder="text")})
+    return app_wanted("fakeapp", mapping, None, SCALE, effects, None, fit=fit)
+
+
+def test_a_derived_value_is_written_as_the_plain_one_its_rule_gives():
+    sized = Fit(SCREEN, Native((640, 480), 4 / 3))
+    assert [(c.value, c.why) for c in scaled("auto", sized)] == [("3", "3 reaches 1.0 of 1080 lines")]
+    assert [(c.value, c.why) for c in scaled(5, sized)] == [("5", None)]  # yours, past what the rule would give
+
+
+def test_a_rule_with_nothing_to_go_by_leaves_the_setting_alone():
+    assert scaled("auto", Fit(SCREEN)) == []  # an app with no one size
+    assert scaled("auto", Fit(None, Native((640, 480), 4 / 3))) == []  # the step says once that the screen isn't known
+    assert scaled("auto", Fit(SCREEN, missing="its size isn't known")) == [Note("fakeapp x.scale: its size isn't known")]
+    assert scaled("auto", Fit(None, missing="its size isn't known")) == []
+
+
+def test_an_app_set_by_hand_whose_size_is_unknown_gets_one_note_for_what_rules_would_give():
+    by_hand = Mapping("fakeapp", None, {}, by_hand=ByHand("in its settings"))
+    unknown = Fit(SCREEN, missing="its size isn't known")
+    assert scaled("auto", unknown, by_hand) == [Note("fakeapp: its size isn't known, so reap can't work out x.scale for it")]
+    assert [i.text for i in scaled(2, unknown, by_hand)] == ["x.scale = 2, in its settings"]
+    assert scaled("auto", Fit(None, missing="its size isn't known"), by_hand) == []
+
+
 def test_a_value_the_app_has_none_for_is_a_note_and_nothing_written():
     stretch = Key("a.ini", ("Stretch",), "bool", default="False")
     shape = Setting("x.shape", "enum", ("original", "4:3", "stretch"))
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_settings_rules.py tests/test_settings_wanted.py`. Expected: an error
  collecting each: there is no `reap.settings.rules`.

- [ ] **Step 3: Create the module, and put derived values through it**

Create `src/reap/settings/rules.py`:

```python
"""The rules that work a derived value out (docs/topics/settings.md#values-reap-works-out): each gives one of the
setting's plain values, for one app or one system, from the screen apps open on, the size the picture is drawn at, and the
other settings in effect there."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from reap.appdata import Native, Screen, StoredScan, screen_from

_SHAPES = {"4:3": 4 / 3, "16:9": 16 / 9}  # display.aspect's fixed ones; `original` is the picture's own


@dataclass(frozen=True)
class Fit:
    """What a rule goes by besides the settings: the `screen` apps open on, None where the model's hasn't been read, and
    the `native` size the picture is drawn at. That is None where there is no one size: an app that runs many systems, a
    system whose games each have their own. `missing` says why, where reap should know the size and doesn't."""

    screen: Screen | None = None
    native: Native | None = None
    missing: str | None = None


def screen_of(values: dict[str, Any]) -> Screen | None:
    """The screen apps open on, where the config's model has screen facts."""
    data = values.get("screen")
    return screen_from(data).screens[0] if data else None


def app_fit(screen: Screen | None, stored: StoredScan | None) -> Fit:
    """What a rule goes by for an app: its 1x size, from its stored scan. An app without one has a size reap doesn't know."""
    return Fit(screen, missing="its 1x size isn't known") if stored is None else Fit(screen, stored.facts.native)


@dataclass(frozen=True)
class Derived:
    """A rule's answer: one of the setting's plain values, or None where the rule has nothing to go by, and why."""

    value: Any
    why: str | None = None


def _integer_fit(fit: Fit, values: dict[str, Any]) -> Derived:
    """Whether the largest whole multiple of the frame that fits the screen reaches display.integer_scale_share of the
    picture that fills it. RetroArch's own arithmetic at its defaults: the width is the height times the shape, rounded, and
    nothing is scaled in whole steps where one step doesn't fit (gfx/video_driver.c:2432-2459, :2557-2559 at v1.22.2)."""
    aspect = values.get("display.aspect", "original")
    if fit.native is None or aspect == "stretch":
        return Derived(False)
    width, height = fit.screen.held
    rows = fit.native.size[1]
    columns = math.floor(rows * _SHAPES.get(aspect, fit.native.aspect) + 0.5)
    fills = min(width / columns, height / rows)
    times = math.floor(fills)
    if times == 0:
        return Derived(False, "1x is larger than the screen")
    return Derived(times / fills >= values["display.integer_scale_share"], f"{times}x is {times / fills:.1%} of the screen")


def _resolution_fit(fit: Fit, values: dict[str, Any]) -> Derived:
    """The smallest whole multiple of the app's 1x height that reaches display.resolution_target of the height its picture
    is shown at, up to display.resolution_scale_max. Its picture is as high as the screen, or less where the screen is too
    narrow for the app's shape."""
    if fit.native is None:
        return Derived(None)
    width, height = fit.screen.held
    shown = min(height, width / fit.native.aspect)
    target, most = values["display.resolution_target"], values["display.resolution_scale_max"]
    reaches = max(1, math.ceil(target * shown / fit.native.size[1]))
    why = f"{reaches} reaches {target} of {round(shown)} lines"
    return Derived(min(reaches, most), why if reaches <= most else f"{why}; ceiling {most}")


HANDLERS: dict[str, Callable[[Fit, dict[str, Any]], Derived]] = {"integer_fit": _integer_fit, "resolution_fit": _resolution_fit}


def work_out(rule: str, fit: Fit, values: dict[str, Any]) -> Derived:
    """The rule's answer for the settings' `values` in effect, by name. Nothing where the screen hasn't been read."""
    return HANDLERS[rule](fit, values) if fit.screen is not None else Derived(None)
```

`src/reap/settings/step.py`:

```diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 06713af..fd9d799 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -28,6 +28,7 @@ from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same,
 from reap.settings.formats import FormatError
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
 from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place, join_and, named_after_pad, within
+from reap.settings.rules import app_fit, screen_of
 from reap.settings.scoped import (
     _known_rom_folders, _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped, _system_file_folders,
 )
@@ -52,6 +53,7 @@ def _controller(run: DeviceRun) -> tuple[Controller | None, str]:
     return controller, text(run.values["device"]["controller_mode"])
 
 
+
 def _build_notes(key: str, mapping: Mapping, stored: StoredScan | None, info: PackageInfo | None) -> list[str]:
     """Another build, or a newer version, than the mapping describes: written anyway (writing.md#the-file-route)."""
     if info is None:
@@ -164,7 +166,8 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
             was = "(absent)" if old is None else repr(old)
             was, now = ("(secret)", "(secret)") if change.key in file.secret else (was, repr(change.value))
             name = "/".join(change.key)
-            lines.append(f"  {'set':<16} {work.key:<14} {file.shown:<24} {name:<30} {was} -> {now}")
+            why = f"   ({change.why})" if change.why is not None else ""
+            lines.append(f"  {'set':<16} {work.key:<14} {file.shown:<24} {name:<30} {was} -> {now}{why}")
     for folder in work.moves:
         if folder.stays:
             lines.append(
@@ -204,6 +207,8 @@ class SettingsStep:
         controller, mode = _controller(run)
         mode_plan = plan_mode(run.device, controller, mode)
         notes = [note for note in (mode_plan.note, arrangement_for(controller, mode)[1]) if note]
+        if screen_of(run.values) is None:
+            notes.append("no screen facts for this model: nothing that depends on the screen is worked out")
         problems: list[str] = []
         works: list[AppWork] = []
         apps: AppsPlan = earlier["apps"].data
@@ -264,6 +269,7 @@ class SettingsStep:
             first_install_time=info.first_install_time if info is not None else None,
         )
         arrangement = arrangement_for(*_controller(run))[0]
+        fit = app_fit(screen_of(run.values), stored)
         table = self.apps.folders()
         roms = _rom_folders(run.values, effects, table, key, storage)
         known = _known_rom_folders(run.resolved, self.settings, table, key, storage)
@@ -277,7 +283,7 @@ class SettingsStep:
 
         wanted = app_wanted(
             key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values()),
-            system_files=list(_system_file_folders(run.values, key, yours).values()),
+            system_files=list(_system_file_folders(run.values, key, yours).values()), fit=fit,
         )
         wanted += [_no_folder_known(key, system) for system, _spec in _runs(run.values, key) if system not in table]
         work.notes += [item.text for item in wanted if isinstance(item, Note)]
```

`src/reap/settings/wanted.py`:

```diff
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index f609370..1221aad 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -15,6 +15,7 @@ from reap.appdata import (
 )
 from reap.config.settings import InEffect
 from reap.settings.encoders import Unencodable, encode
+from reap.settings.rules import Fit, work_out
 
 SWAP = {"south": "east", "east": "south", "west": "north", "north": "west"}  # controls.layout: nintendo, on binds
 
@@ -56,7 +57,8 @@ class KeyChange:
     (`hotkeys.menu`, `folders.saves`) or a bind (`bind south`). `folder` is a folder reap creates before writing the
     key (a key move: the app may ignore a folder that isn't there). `scoped` names which of a scoped place's files
     it's in; `below` is what the key compares as where that file doesn't hold it: the wanted value of the file below
-    in a layered stack, or the instance's default."""
+    in a layered stack, or the instance's default. `why` is a rule's sentence for a value it worked out, which `plan`
+    prints beside the change."""
 
     file: str
     key: tuple[str, ...]
@@ -65,6 +67,7 @@ class KeyChange:
     folder: str | None = None
     scoped: Scoped | None = None
     below: str | None = None
+    why: str | None = None
 
 
 @dataclass(frozen=True)
@@ -125,27 +128,43 @@ def _join(items: list[str], word: str) -> str:
 
 
 def _by_hand(
-    by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str, roms: list[str],
-    system_files: list[str],
-) -> list[Instruction]:
+    app: str, by_hand: ByHand, settings: dict[str, Setting], effective: _Effective, storage: str, roms: list[str],
+    system_files: list[str], fit: Fit,
+) -> list[Instruction | Note]:
     """Each value in effect once, with where the app sets them all, but for a folder set to `none` and a rule's input. `roms`
     and `system_files` are the folders `folders.roms` and `folders.system_files` name for the app, its systems' own; empty,
-    the setting's value is the folder."""
+    the setting's value is the folder. A value a rule can't work out for the app isn't listed: one note names those left out
+    since reap doesn't know the app's size."""
     own = {"folders.roms": roms, "folders.system_files": system_files}
-    got = []
+    got: list[Instruction | Note] = []
+    unsized: list[str] = []
     for name, setting in settings.items():
         if setting.device_wide or setting.input is not None or name not in effective:
             continue
         value = effective[name].value
+        if (rule := setting.rule_for(value)) is not None:
+            if fit.missing is not None:
+                unsized.append(name)
+                continue
+            value = work_out(rule, fit, _values(effective)).value
+            if value is None:
+                continue
         shown = your_folder(storage, value) if setting.group == "folders" else text(value)
         if shown is None:
             continue
         if own.get(name):
             shown = join_and(own[name])
         got.append(Instruction(name, f"{name} = {shown}, {by_hand.where}"))
+    if unsized and fit.screen is not None:  # without a screen no rule works anything out, which the step says once
+        got.append(Note(f"{app}: {fit.missing}, so reap can't work out {join_and(unsized)} for it"))
     return got
 
 
+def _values(effective: _Effective) -> dict[str, Any]:
+    """The values in effect alone, by name, as a rule reads them."""
+    return {name: each.value for name, each in effective.items()}
+
+
 def _shape(mapping: Mapping, stored: StoredScan | None) -> str:
     """How the app takes a hotkey (docs/topics/writing.md#hotkeys): a held `modifier`, two-button `chords`, or
     `none`."""
@@ -306,13 +325,15 @@ def app_wanted(
     storage: str = "/storage/emulated/0",
     roms: list[str] | None = None,
     system_files: list[str] | None = None,
+    fit: Fit = Fit(),
 ) -> list[KeyChange | Instruction | Note]:
     """What `app` should hold for the values in `effective`, in this order: each route in the mapping's order, a note
     for each setting of yours it has no route for (one for all its hotkeys when it routes none), then its binds. A setting
     with no value is left alone. A mapping's `by_hand` block gives one instruction per setting instead, its folders on
-    `storage`, and its ROM and system-files folders the ones in `roms` and `system_files`, where there are any."""
+    `storage`, and its ROM and system-files folders the ones in `roms` and `system_files`, where there are any. A derived
+    value goes through its rule first, by `fit`: one the rule can't work out leaves its setting alone."""
     if mapping.by_hand is not None:
-        return _by_hand(mapping.by_hand, settings, effective, storage, roms or [], system_files or [])
+        return _by_hand(app, mapping.by_hand, settings, effective, storage, roms or [], system_files or [], fit)
     shape = _shape(mapping, stored)
     mod = _value(effective, "hotkeys.modifier", "none")
     got: list[KeyChange | Instruction | Note] = []
@@ -339,7 +360,16 @@ def app_wanted(
             got.append(Note(f"{app} {name}: {chord} is the hotkey modifier itself"))
             got.append(_route(app, settings[name], route, "none", mapping, stored, arrangement, None))  # or an earlier bind would stay
             continue
-        got.append(_route(app, settings[name], route, effective[name].value, mapping, stored, arrangement, chord))
+        value, why = effective[name].value, None
+        if (rule := settings[name].rule_for(value)) is not None:
+            derived = work_out(rule, fit, _values(effective))
+            if fit.missing is not None and fit.screen is not None:
+                got.append(Note(f"{app} {name}: {fit.missing}"))
+            if derived.value is None:
+                continue
+            value, why = derived.value, derived.why
+        change = _route(app, settings[name], route, value, mapping, stored, arrangement, chord)
+        got.append(replace(change, why=why) if isinstance(change, KeyChange) else change)
     got += _no_key_notes(app, mapping, settings, effective, shape)
     got += _binds(app, mapping, effective, arrangement)
     return _one_action_each(app, mapping, stored, got, mod)
@@ -361,7 +391,8 @@ def rescope(
         )
         if place is not None:
             got.append(KeyChange(
-                place, change.key, change.value, change.label, scoped=scoped, below=below.get((change.file, change.key))
+                place, change.key, change.value, change.label, scoped=scoped, below=below.get((change.file, change.key)),
+                why=change.why,
             ))
     return got
 
```

- [ ] **Step 4: Say so in the docs**

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 311fca9..2e7b54f 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -113,6 +113,7 @@ pack release ──────fetch──────────────
 | `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
 | `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`, `flycast_binding`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
 | `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a path of yours on the device, and `your_folder`, a `folders.*` value there, or None for `none`; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/rules.py` | the rules that work a derived value out, one handler per `RULES` name in `HANDLERS` (`integer_fit`, `resolution_fit`): `work_out` gives a `Derived` (the plain value and why) from a `Fit` (the screen, the native size, and why that isn't known where it should be) and the values in effect; `screen_of` and `app_fit` give a device's screen and an app's `Fit` | [settings.md](topics/settings.md#values-reap-works-out) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `is_default`, whether the app uses a folder for a place by itself; `_picked`, the folders the app holds by a pick reap can read, and `holds_instead`, those of them reap knows by name and the app isn't asked for; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `picker_refuses`, the note for a folder Android's picker won't grant; `volume_of`, `is_volume_root`; `_plain`, a folder as reap writes it, and `_alike`, as reap compares it, equal for any of its names | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving`, `system_files` and `copying` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
```

`docs/topics/devices.md`:

```diff
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index 8dea5b9..0c31a2e 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -146,8 +146,8 @@ For each:
 They're the `screen` block of the model's file, `src/reap/data/models/<profile>.json`
 ([scanning.md](scanning.md#the-facts)), `null` until `reap-scan models probe --screen` has read a device of the
 model. reap attaches it to the model's built-in profile as `screen:` when it loads, and a profile of your own may
-hold one ([configuration.md](configuration.md#validation)). Nothing reads it yet: it's for the display settings
-([spec.md](../spec.md#planned-later-revisions)).
+hold one ([configuration.md](configuration.md#validation)). The rules that work a setting's value out go by the first
+screen's `held` ([settings.md](settings.md#values-reap-works-out)).
 
 | model | screen facts |
 |---|---|
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index fa34a96..d5d7d5b 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -300,10 +300,35 @@ An entry may hold two more fields:
 - **`input`** names the rule that reads the setting. Such a setting is a number, and reaches no app: no mapping routes it,
   `plan` never notes it, and no app set by hand is asked for it. It needs a built-in default.
 
-The rules are a closed vocabulary in `reap.appdata`, `integer_fit` and `resolution_fit`.
+The rules are a closed vocabulary in `reap.appdata`, `integer_fit` and `resolution_fit`, each with one handler in
+`reap.settings.rules`, which a test checks.
 The button positions, and the slots a mapping binds (the buttons and the eight stick directions), are
 closed vocabularies in `reap.appdata`, like the stored scan's: a value outside them is refused.
 
+### Values reap works out
+
+A rule gives a derived value's plain one from the screen apps open on ([devices.md](devices.md#screens)), the size the
+picture is drawn at ([scanning.md](scanning.md#native-sizes)), and the settings it reads, in effect for that app or system.
+
+- **`integer_fit`** says whether to scale in whole steps, for one system on RetroArch. The picture's shape is the one
+  `display.aspect` asks for, the core's own under `original`, and its width is its height times that, rounded. With `n` the
+  largest whole multiple of the frame that fits the screen, and `f` the multiple that would fill it, the answer is true when
+  `n / f` is at least `display.integer_scale_share`. It's false where not even one step fits, under `stretch`, and where
+  there is no one size: for RetroArch itself, for a core, and for a system whose games each have their own. This is
+  RetroArch's own arithmetic while its two other whole-number keys, `video_scale_integer_axis` and
+  `video_scale_integer_scaling`, are at their defaults; reap doesn't manage those.
+- **`resolution_fit`** gives an app's resolution scale. The height its picture is shown at is the screen's, or the screen's
+  width over the app's own shape where that is less. The scale is the smallest whole number whose multiple of the app's 1x
+  height is at least `display.resolution_target` times that, and at most `display.resolution_scale_max`. The ceiling
+  bounds this answer only: a number you write is written as you wrote it.
+
+Where a rule has nothing to go by, the setting is left alone:
+
+- **no screen facts for the model:** one note for the device;
+- **an app with no one size,** such as a DS app, which draws two screens as you lay them out: nothing is said;
+- **an app whose size reap doesn't know,** since it has no stored scan (DuckStation, NetherSX2): one note, naming the
+  settings left out.
+
 ### A setting with no default
 
 A setting may have no built-in default. Until some tier gives it a value, reap doesn't manage it: no key is written, no
```

`docs/topics/writing.md`:

```diff
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index d951484..962bdf8 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -78,7 +78,8 @@ What `plan` prints for the step, in the column style of every step (an action, t
 - **`set`:** one managed key: the app, the file, the key path (sections joined by `/`, as in
   `ControlMapping/Pause`), and the value in the file, or `(absent)`, then the wanted value. A secret key
   prints `(secret)` on both sides. A file of a core, a folder or a system shows as the last two parts of its
-  path, which tell it from the others of its kind: `Snes9x/Snes9x.cfg`, `psx/gamelist.xml`.
+  path, which tell it from the others of its kind: `Snes9x/Snes9x.cfg`, `psx/gamelist.xml`. A value a rule worked out has
+  the rule's reason after it: `'false' -> 'true'   (4x is 93.4% of the screen)`.
 - **`move`:** with `--move-files`, the items `apply` moves from a folder a place leaves to the new one
   ([Moving files when a folder changes](#moving-files-when-a-folder-changes)), in place of that folder's
   warning.
@@ -89,7 +90,9 @@ What `plan` prints for the step, in the column style of every step (an action, t
 - **`warning`:** for an app, the items left in a folder a place leaves, a system that needs a system file and has none, and
   a system file of yours that can't be used as it is ([System files](#system-files)); for the step, once, the apps `apply`
   closes.
-- **`note`** and **`problem`:** as for every step. A problem stops only what it names: a file, or an app.
+- **`note`** and **`problem`:** as for every step. A problem stops only what it names: a file, or an app. A device whose
+  model has no screen facts gets one note, `no screen facts for this model: nothing that depends on the screen is worked
+  out` ([settings.md](settings.md#values-reap-works-out)).
 
 ## The controller mode
 
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 1980 passed 1 skipped.
- [ ] **Step 6: Commit:** `git commit -m "A rule works a derived value out from the screen and the size the picture is drawn at"`

---

### Task 6: Which core and system files are managed

A file is managed when any value wanted there differs from the file below, or the file is there (R6). And where a system's folder
has its core's `library_name` but for case, there is one file, the core's, with the system's values (R12).

**Files:** Modify `src/reap/settings/scoped.py`, `step.py`; `docs/topics/writing.md`, `docs/architecture.md`. Test:
`tests/test_settings_step.py`.

**Interfaces:**
- Consumes: `Fit`, `app_wanted(…, fit=)` (Task 5); `StoredCore.native`, where a system with no entry wasn't read and one with
  `None` has no one size.
- Produces: `_scoped(…, storage, screen, pending)`; `_Level(name, label, scoped, changes, below)` with `differs(source)`;
  `_levels(…)`, from the config and the facts alone, so that nothing is asked of the device for a file reap won't manage.

- [ ] **Step 1: Write the failing tests**

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 400abfd..fc4793a 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -1530,6 +1530,63 @@ def test_overrides_switched_off_name_every_core_and_system_with_settings_in_one_
     assert not any("Gambatte" in l or "Snes9x" in l for l in plan.lines) and plan.problems == []
 
 
+MINI_CFG = f"{STORAGE}/RetroArch/config/PokeMini/PokeMini.cfg"
+MINI = (  # its content folder is `pokemini`, its core's library_name `PokeMini`
+    "systems: {nintendo_pokemon_mini: {enabled: true, settings: {controls: {layout: nintendo}}}}\n"
+    "cores: {pokemini: {settings: {controls: {layout: xbox}, hotkeys: {menu: north}}}}\n"
+)
+
+
+class IgnoresCase(dict):
+    """Files on storage that ignores case: a name found by any spelling, kept as it was first made."""
+
+    def _held(self, path):
+        return next((held for held in self if held.casefold() == path.casefold()), path)
+
+    def __contains__(self, path):
+        return dict.__contains__(self, self._held(path))
+
+    def __getitem__(self, path):
+        return dict.__getitem__(self, self._held(path))
+
+    def __setitem__(self, path, data):
+        dict.__setitem__(self, self._held(path), data)
+
+    def get(self, path, default=None):
+        return dict.get(self, self._held(path), default)
+
+
+@pytest.mark.parametrize("files, there", [(dict, None), (IgnoresCase, None), (IgnoresCase, "pokemini.cfg")])
+def test_a_system_and_core_whose_names_differ_only_by_case_share_the_cores_file(tmp_path, files, there):
+    b = nova_bench(tmp_path, config=MINI)
+    b.dev.remote_files = files(b.dev.remote_files)
+    if there:  # RetroArch saved a content-folder override there: the one file, by its other spelling
+        b.dev.remote_files[MINI_CFG.replace("PokeMini.cfg", there)] = b'input_player1_a_btn = "96"\n'
+    plan = b.step.plan(b.run, b.earlier)
+    mini = [line for line in set_lines(plan) if "PokeMini" in line or "pokemini" in line]
+    assert len(mini) == 5 and all("PokeMini/PokeMini.cfg" in line for line in mini)  # the system's faces, the core's menu
+    assert not any("for the games it covers" in note for note in plan.notes) and plan.problems == []
+    b.step.apply(b.run, plan, b.earlier)
+    assert b'input_player1_a_btn = "97"\n' in b.dev.remote_files[MINI_CFG]
+    assert b'input_menu_toggle_btn = "100"\n' in b.dev.remote_files[MINI_CFG]
+    assert set_lines(b.step.plan(b.run, b.earlier)) == []
+
+
+def test_a_file_that_differs_only_by_case_is_another_one_where_case_counts(tmp_path):
+    b = nova_bench(tmp_path, config=MINI)
+    other = MINI_CFG.replace("PokeMini.cfg", "pokemini.cfg")
+    b.dev.remote_files[other] = b'input_player1_a_btn = "96"\n'  # RetroArch reads it over the core's
+    assert f"retroarch: {other} sets input_player1_a_btn for the games it covers; reap leaves it" in b.step.plan(b.run, b.earlier).notes
+
+
+def test_a_core_or_system_set_to_what_applies_anyway_gets_no_file_and_loses_nothing_with_overrides_off(tmp_path):
+    config = SNES + "cores: {snes9x: {settings: {controls: {layout: xbox}}}}\n"  # the default
+    for cfg in (OVERRIDES_ON, OVERRIDES_OFF):
+        b = nova_bench(tmp_path / str(len(cfg)), config=config, cfg=cfg)
+        plan = b.step.plan(b.run, b.earlier)
+        assert not any("Snes9x" in line for line in plan.lines) and not any("won't take effect" in note for note in plan.notes)
+
+
 def test_an_existing_system_file_is_managed_without_its_settings_and_a_stale_key_takes_the_cores_value(tmp_path):
     b = nova_bench(tmp_path, config=SNES_NINTENDO)  # the core swaps the face binds; the system sets nothing
     folder_file = f"{RA_CONFIG}/Snes9x/snes.cfg"
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_settings_step.py`. Expected: 5 failed, the five just added.

- [ ] **Step 3: Work out each level first, then its files**

`src/reap/settings/scoped.py`:

```diff
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
index 5b28916..43fec5a 100644
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -5,8 +5,9 @@ a frontend's emulator for each enabled system (`_frontend`), and the cores' and
 from __future__ import annotations
 
 import posixpath
+from dataclasses import dataclass
 
-from reap.appdata import Apps, Arrangement, Facts, Mapping, Setting
+from reap.appdata import Apps, Arrangement, Facts, Mapping, Screen, Setting, StoredCore
 from reap.config.resolve import Resolved
 from reap.config.settings import InEffect, effective
 from reap.errors import DeviceError
@@ -14,6 +15,7 @@ from reap.run import DeviceRun
 from reap.settings.files import AppWork, Reads, _listing
 from reap.settings.formats import FormatError, parse
 from reap.settings.places import Located, _alike, _plain, join_and, switched_off, within
+from reap.settings.rules import Fit
 from reap.settings.wanted import (
     Instruction, KeyChange, Note, Scoped, app_wanted, frontend_changes, rescope, your_folder,
 )
@@ -128,13 +130,36 @@ def _no_folder_known(app: str, system: str) -> Note:
 
 def _with_settings(
     resolved: Resolved, settings: dict[str, Setting], app: str, core: str, systems: list[tuple[str, dict]]
-) -> list[str]:
-    """The core, then each of its systems, whose own settings the config sets: what a switched-off note names."""
-    got = [core] if _sets(effective(resolved, settings, app=app, core=core), f"cores.{core}.settings") else []
-    return got + [
-        system for system, _spec in systems
-        if _sets(effective(resolved, settings, app=app, core=core, system=system), f"systems.{system}.settings")
-    ]
+) -> bool:
+    """Whether the config sets the core's own settings, or one of its systems'."""
+    return _sets(effective(resolved, settings, app=app, core=core), f"cores.{core}.settings") or any(
+        _sets(effective(resolved, settings, app=app, core=core, system=system), f"systems.{system}.settings")
+        for system, _spec in systems
+    )
+
+
+def _frame(stored: StoredCore, core: str, system: str, screen: Screen | None) -> Fit:
+    """What the rules go by for one system: the frame its core draws it at. A pair reap's facts have no entry for wasn't
+    read, which isn't the same as a system with no one size."""
+    missing = None if system in stored.native else f"the size {core} draws {system} at isn't known"
+    return Fit(screen, stored.native.get(system), missing)
+
+
+@dataclass(frozen=True)
+class _Level:
+    """What reap wants in one core's or one system's file: `name`, the core or the system, `label` it goes by in a note,
+    `scoped` its file's names, `changes` what `app_wanted` gives for its values, and `below`, what each key compares as
+    where the file doesn't hold it: the wanted value of the file below."""
+
+    name: str
+    label: str
+    scoped: Scoped
+    changes: list[KeyChange | Instruction | Note]
+    below: dict[tuple[str, tuple[str, ...]], str]
+
+    def differs(self, source: str) -> bool:
+        """Whether any value wanted here, among the keys of `source`, isn't what applies without the file."""
+        return any(self.below.get(key) != value for key, value in _below(self.changes, source).items())
 
 
 def _level_notes(app: str, level: str, items: list, below: set[str]) -> list[Note]:
@@ -152,7 +177,7 @@ def _level_notes(app: str, level: str, items: list, below: set[str]) -> list[Not
 
 def _scoped(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
-    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str,
+    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
     pending: dict[str, str],
 ) -> list[KeyChange | Note]:
     """The app's changes in the files of its scoped places, one file per scope value
@@ -169,7 +194,7 @@ def _scoped(
     got: list[KeyChange | Note] = []
     if mapping.emulator is not None:
         got += _frontend(apps, run, key, mapping)
-    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, look=not missing)
+    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, screen, look=not missing)
     if not missing:
         return got
     if any(isinstance(item, KeyChange) and (item.below is None or item.value != item.below) for item in got):
@@ -180,14 +205,15 @@ def _scoped(
 
 def _layered(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
-    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, look: bool,
+    wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
+    look: bool,
 ) -> list[KeyChange | Note]:
     """The cores' and systems' settings in a layered stack: for each core of the enabled systems the app runs, the
     file of its `core` place, then each of its systems' files of the `content_folder` place, both the `stack` places
     that take their keys from a file the mapping writes (RetroArch's overrides, over retroarch.cfg). A core with no
     stored facts is a note when the config sets its settings or one of its systems'. While a key switches the
     core's files off, none are written, and one note for the app names the cores and systems whose settings won't
-    take effect. A system with settings on an app with no such file per folder is a note. Without `look` (the
+    take effect: those that want a value the file below doesn't give them. A system with settings on an app with no such file per folder is a note. Without `look` (the
     app's own files aren't there yet, so nothing scoped is written), no core's folder is listed, and none of its
     files read."""
     key, facts = work.key, reads.facts
@@ -208,15 +234,17 @@ def _layered(
             if _with_settings(run.resolved, settings, key, core, on_core):  # only what the config sets is lost
                 got.append(Note(f"{key}: no facts for core {core}; its settings aren't written"))
             continue
+        source = facts.places[core_place].keys_from
+        levels, no_folder = _levels(apps, settings, run, work, core, stored, on_core, folder_place is not None,
+                                    _below(wanted, source), arrangement, storage, screen)
         located = reads.located(core_place, Scoped(library_name=stored.library_name))
         if located.path is None and located.how == "unknown" and off is not None:
-            unused += _with_settings(run.resolved, settings, key, core, on_core)
+            unused += [level.name for level in levels if level.differs(source)]
             continue
         folder = posixpath.dirname(located.path) if look and located.path is not None else None
         listed, notes = _listed(reads, key, folder)
-        got += notes
-        got += _core_files(apps, settings, run, reads, work, core, located, listed, on_core, folder_place, wanted,
-                           arrangement, storage)
+        got += notes + no_folder
+        got += _core_files(reads, key, located, listed, levels, core_place, folder_place, wanted)
     if unused:
         condition, value = off
         got.append(Note(f"{key}: {'/'.join(condition.key)} is {value}, so the settings for {join_and(unused)} won't"
@@ -224,44 +252,64 @@ def _layered(
     return got
 
 
+def _levels(
+    apps: Apps, settings: dict[str, Setting], run: DeviceRun, work: AppWork, core: str, stored: StoredCore,
+    systems: list[tuple[str, dict]], per_folder: bool, app_below: dict[tuple[str, tuple[str, ...]], str],
+    arrangement: Arrangement | None, storage: str, screen: Screen | None,
+) -> tuple[list[_Level], list[Note]]:
+    """What reap wants in one core's files, from the config and the facts alone: the core's level first, over the app's
+    wanted values (`app_below`), then, for an app with a file `per_folder`, each of its `systems`' over the core's. A
+    system whose folder is named as the core's own is, but for case, has no file of its own: the two names are one file
+    where storage ignores case, so the core's file holds the system's values (PokeMini's, whose folder is `pokemini`). A
+    system with no folder in the table is a note."""
+    key, folders = work.key, apps.folders()
+    library = stored.library_name
+
+    def level(system: str | None, below: dict[tuple[str, tuple[str, ...]], str], scoped: Scoped) -> _Level:
+        effects = effective(run.resolved, settings, app=key, core=core, system=system)
+        fit = Fit(screen) if system is None else _frame(stored, core, system, screen)
+        changes = app_wanted(key, work.mapping, apps.stored(key), settings, effects, arrangement, storage=storage, fit=fit)
+        name, label = (core, f"cores.{core}") if system is None else (system, f"systems.{system}")
+        return _Level(name, label, scoped, changes, below)
+
+    known = [system for system, _spec in systems if system in folders] if per_folder else []
+    notes = [_no_folder_known(key, system) for system, _spec in systems if per_folder and system not in folders]
+    shares = next((system for system in known if folders[system].casefold() == library.casefold()), None)
+    first = level(shares, app_below, Scoped(library_name=library))
+    under = {**app_below, **{(c.file, c.key): c.value for c in first.changes if isinstance(c, KeyChange)}}
+    rest = [
+        level(system, under, Scoped(library_name=library, content_folder=folders[system]))
+        for system in known if system != shares
+    ]
+    return [first, *rest], notes
+
+
 def _core_files(
-    apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork, core: str,
-    located: Located, listed: list[str], systems: list[tuple[str, dict]], folder_place: str | None,
-    app_level: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str,
+    reads: Reads, key: str, located: Located, listed: list[str], levels: list[_Level], core_place: str,
+    folder_place: str | None, app_level: list[KeyChange | Instruction | Note],
 ) -> list[KeyChange | Note]:
-    """One core's files, `located` being its core file and `listed` what its folder holds: that file when the config
-    sets the core's settings or the file is listed (design decision 4), its absent keys comparing as the app's own
-    file's wanted values (in `app_level`, the app's own changes); then each of its `systems`' folder files the same
-    way, an absent key comparing as the core's wanted value, else the app's; then the layered-files check of what
-    else the folder holds. A note the core's or a system's values give that the level below doesn't (a value that
-    can't be encoded) is named by its level."""
-    key, facts, mapping, stored = work.key, reads.facts, work.mapping, apps.stored(work.key)
-    below = _below(app_level, facts.places[located.place].keys_from)
-    effects = effective(run.resolved, settings, app=key, core=core)
-    changes = app_wanted(key, mapping, stored, settings, effects, arrangement, storage=storage)
-    got: list[KeyChange | Note] = list(
-        _level_notes(key, f"cores.{core}", changes, {item.text for item in app_level if isinstance(item, Note)})
-    )
-    if _sets(effects, f"cores.{core}.settings") or located.path in listed:
-        got += rescope(changes, facts, "core", located.scoped, below)
-    ours = {located.path}
-    if folder_place is not None:
-        under = {**below, **_below(changes, facts.places[folder_place].keys_from)}
-        seen = {item.text for item in changes if isinstance(item, Note)}  # the core level's notes
-        folders = apps.folders()
-        for system, _spec in systems:
-            if system not in folders:
-                got.append(_no_folder_known(key, system))
-                continue
-            scoped = Scoped(library_name=located.scoped.library_name, content_folder=folders[system])
-            path = reads.located(folder_place, scoped).path
-            ours.add(path)
-            theirs = effective(run.resolved, settings, app=key, core=core, system=system)
-            if _sets(theirs, f"systems.{system}.settings") or path in listed:
-                wanted = app_wanted(key, mapping, stored, settings, theirs, arrangement, storage=storage)
-                got += _level_notes(key, f"systems.{system}", wanted, seen)
-                got += rescope(wanted, facts, "content_folder", scoped, under)
-    return got + _layers(reads, key, located, [path for path in listed if path not in ours], below)
+    """One core's files, `located` being its core file and `listed` what its folder holds: each of `levels`' files, when a
+    value wanted there differs from the file below or the file is listed; then the layered-files check of what else the
+    folder holds. A note a level's values give that the level below doesn't (a value that can't be encoded) is named by
+    its level."""
+    facts = reads.facts
+    source = facts.places[core_place].keys_from
+    twins = [path for path in listed if path != located.path and path.casefold() == located.path.casefold()]
+    if located.path in listed or not (twins and reads.exists(located.path)):  # else storage ignores case: the core's own file
+        twins = []
+    ours = {located.path, *twins}
+    seen = {item.text for item in app_level if isinstance(item, Note)}
+    got: list[KeyChange | Note] = []
+    for index, level in enumerate(levels):
+        got += _level_notes(key, level.label, level.changes, seen)
+        if index == 0:  # the core's: what the systems' notes are told apart from
+            seen = {item.text for item in level.changes if isinstance(item, Note)}
+        place, scope = (core_place, "core") if index == 0 else (folder_place, "content_folder")
+        path = located.path if index == 0 else reads.located(place, level.scoped).path
+        ours.add(path)
+        if level.differs(source) or path in listed or (index == 0 and twins):
+            got += rescope(level.changes, facts, scope, level.scoped, level.below)
+    return got + _layers(reads, key, located, [path for path in listed if path not in ours], levels[0].below)
 
 
 def _listed(reads: Reads, key: str, folder: str | None) -> tuple[list[str], list[Note]]:
```

`src/reap/settings/step.py`:

```diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index fd9d799..3fc005b 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -296,7 +296,7 @@ class SettingsStep:
             pending: dict[str, str] = {}  # a place whose files are in its new folder before you've picked it
             wanted += _moves(reads, work, recorded, held, pending, self._move_files, roms, known)
             wanted += _system_files(run, reads, work, yours, rom_folders)
-            scoped = _scoped(self.apps, self.settings, run, reads, work, wanted, arrangement, storage, pending)
+            scoped = _scoped(self.apps, self.settings, run, reads, work, wanted, arrangement, storage, fit.screen, pending)
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
             self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending)
```

- [ ] **Step 4: Say so in the docs**

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 2e7b54f..31798dc 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -118,7 +118,7 @@ pack release ──────fetch──────────────
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving`, `system_files` and `copying` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`), with the wrong ones the app holds; `_refusals`, the folders never moved from, since another place of any app, or a folder you picked in one, uses them, one of your folders (`_yours`) is in them, they are in or around a ROM folder (`_rom_roots`, `_roms_in`), or they may hold your games, since `folders.roms` is `none` and the app doesn't use them by default, each compared by any of its names; `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
-| `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_known_rom_folders` (those reap knows by name, for a pick to say which the app has instead), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder), from what reap wants at each `_Level`, the core's and each of its systems' (`_levels`, with `_frame`, the size a rule goes by); the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_known_rom_folders` (those reap knows by name, for a pick to say which the app has instead), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes` | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`, and those the app doesn't look for there, `_sought`, which `_passed_over` says; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one you pick, once yours is complete (`_picks`, with what's `_wrong` with it until then, and what `_passed_over` says), or only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`), with those of yours that would do but for the folder they are in (`_would_do`); `_tree`, the files in a folder with their sizes, `_differ`, which of some pairs aren't the same, `_taken`, the notes on your files whose place another has, `_untaken`, those on your files in none of the folders the app takes, and `_loose_notes`, the run's one on those in no system's folder; `_own`, whether a folder is in an app's own storage, where only the app makes folders | [writing.md](topics/writing.md#system-files) |
 | `settings/copying.py` | `apply`'s copies of your system files, those `system_files` worked out: kept to the plan's (`_planned_copies`) and made (`_copy`), each beside its place first, never over a file already there and never in a folder made in an app's own storage | [writing.md](topics/writing.md#system-files) |
 | `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file; `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed: it launches the app once for a first run and waits for the files and folders it makes (`_to_make`, `_open_once`, `_wait_for`), or else closes it, with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
```

`docs/topics/writing.md`:

```diff
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 962bdf8..427bc04 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -570,33 +570,39 @@ also has one of scope `content_folder`, as RetroArch's overrides are.
   That RetroArch reads the override there is open check 17 in [devices.md](devices.md#open-checks).
 - **The core's file** holds `cores.<core>.settings` ([settings.md](settings.md#overrides-for-one-app-core-or-system)):
   each key reap writes in `retroarch.cfg` for a setting or a bind (a folder's key isn't one), with the core's
-  value. reap manages the file when the config sets any of the core's settings, or when the file is there
-  already. A key the file doesn't hold compares as `retroarch.cfg`'s wanted value, so only a key whose value for
+  value. reap manages the file when any value it wants there differs from the one in `retroarch.cfg`, or when the file is
+  there already. A key the file doesn't hold compares as `retroarch.cfg`'s wanted value, so only a key whose value for
   the core differs is added; a key it holds is rewritten to the core's value, so one left from an override you've
   since removed goes back to RetroArch's. So `cores.snes9x.settings.controls.layout: nintendo` writes the four face
   binds swapped into `Snes9x/Snes9x.cfg`, and removing the line swaps them back on the next run. reap never removes
   the file or a key.
-- **A system's file** holds `systems.<system>.settings`, for each enabled system on that core, named by the
-  system's folder in the folder table (`{content_folder}`). It's managed the same way, when the config sets the
-  system's settings or the file is there, and a key it doesn't hold compares as the core's wanted value. Two
-  systems on one core get a file each (`Gambatte/gb.cfg`, `Gambatte/gbc.cfg`), and the core gets none unless its
-  settings are set or its file is there. A system the table has no folder for gets the note `retroarch: no
+- **A system's file** holds `systems.<system>.settings`, and any value a rule works out for the system
+  ([settings.md](settings.md#values-reap-works-out)), for each enabled system on that core, named by the
+  system's folder in the folder table (`{content_folder}`). It's managed the same way, when a value wanted there differs
+  from the core's or the file is there, and a key it doesn't hold compares as the core's wanted value. Two
+  systems on one core get a file each (`Gambatte/gb.cfg`, `Gambatte/gbc.cfg`), and the core gets none unless one of its
+  values differs or its file is there. A system the table has no folder for gets the note `retroarch: no
   folder known for <system>; reap-scan folders import`. RetroArch picks this file by the folder the game itself
   is in, so a game in a subfolder of the system's folder, such as a multi-disc game kept in a folder of its own,
   doesn't take the system's settings.
+- **A system whose folder has its core's name but for case** has no file of its own: Pokémon Mini's folder is `pokemini`
+  and its core's `library_name` is `PokeMini`, so on storage that ignores case the two files are one. reap writes the core's,
+  `PokeMini/PokeMini.cfg`, with the system's values, whether or not the storage ignores case.
+- **A system reap knows no frame size for** on the core you chose: `retroarch (systems.<system>) <setting>: the size <core>
+  draws <system> at isn't known`, and a value worked out from it is false.
 - **A value one of these files can't take,** such as a hotkey on a button that sends only an axis on this model,
   gets the note the app's own value would, named by its level: `retroarch (cores.snes9x) hotkeys.menu: …`, or
   `retroarch (systems.nintendo_snes) …`. A note the level below gives already isn't repeated.
 - **Switched off:** RetroArch reads its overrides only while `auto_overrides_enable` is on. While it's off, reap
   writes none of these files, and `plan` notes `retroarch: auto_overrides_enable is false, so the settings for
-  <cores and systems> won't take effect`, naming each core and system whose own settings the config sets; with
-  none set, there's no note.
+  <cores and systems> won't take effect`, naming each core and system that wants a value the file below doesn't give it;
+  with none, there's no note.
 - **The rest of the core's folder** is read, never changed. reap lists the folder once, and reads each other file
   in it of the core file's kind (`.cfg`): a content folder's or a game's override, which beats the core's file for
   the games it covers. One that sets a key reap manages for the core gets a note, `retroarch: <path> sets <key>
   for the games it covers; reap leaves it`, and one reap can't read or parse, `retroarch: can't read <path> to see
   what it sets: <why>`. A folder reap can't list gets `retroarch: can't list <folder>, so reap can't see the files
-  in it: <why>`, and its files are then managed only where the config sets their settings.
+  in it: <why>`, and its files are then managed only where a value wanted there differs from the level below.
 - **An app with no file per folder** can't take a system's settings: `<app>: has no file per folder, so
   systems.<system>.settings don't apply to it` ([A setting an app can't express](#a-setting-an-app-cant-express)).
 - **A core's options** (`cores.<core>.options`) aren't built yet, so refused
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 1985 passed 1 skipped.
- [ ] **Step 6: Commit:** `git commit -m "A core's or a system's file is managed when a value wanted there differs from the file below; one file for names that differ by case"`

---

### Task 7: The eight settings, their defaults and the 14 lines

`display.integer_scale` starts `false`: `true` is Task 9's. `filter`, `backend` and `resolution_scale` have no default.

**Where each app value comes from:** the design's section 6, which cites each app's source at its reviewed commit. Every key and,
where the scan lists them, every value is checked by `check_mapping` against the stored scan.

**Files:** Modify `src/reap/data/settings.json`, `defaults.yaml`, `apps/retroarch.yaml`, `apps/dolphin.yaml`, `apps/ppsspp.yaml`,
`apps/flycast.yaml`; seven docs. Create `tests/test_settings_display.py`. The other tests change since RetroArch, Dolphin and
PPSSPP now have a display key to write: their made-up files hold it, and the three command tests, which are about installing, run
with no app's settings.

**Interfaces:**
- Consumes: all of Tasks 1 to 6.
- Produces: the settings by name, `display.aspect`, `.integer_scale`, `.integer_scale_share`, `.filter`, `.backend`,
  `.resolution_scale`, `.resolution_target`, `.resolution_scale_max`; in the tests, `display(app, soc="", screen=WIDE, **values)`
  and `on_a_wide_screen(tmp_path, config, **files)`.
- Device checks 52 and 53 in `docs/topics/devices.md`. If those numbers are taken by then, use the next free ones, here and in
  Task 10.

- [ ] **Step 1: Write the failing tests,** and fit the ones that count an app's keys

`tests/test_adding_a_setting.py`:

```diff
diff --git a/tests/test_adding_a_setting.py b/tests/test_adding_a_setting.py
index ce8d480..f6ef5be 100644
--- a/tests/test_adding_a_setting.py
+++ b/tests/test_adding_a_setting.py
@@ -45,7 +45,7 @@ def data_with_a_made_up_setting(tmp_path) -> Path:
     settings["display.scale"] = {"type": "enum", "values": ["1", "2"]}
     (data / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
     defaults = yaml.safe_load((shipped / "defaults.yaml").read_text())
-    defaults["settings"]["display"] = {"scale": "1"}
+    defaults["settings"].setdefault("display", {})["scale"] = "1"
     defaults["apps"]["fakeapp"] = {"pack_id": "org.example.fakeapp", "install": False, "hold": False}
     (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
     facts = Facts(Build("org.example.fakeapp", None, 34), "1.0",
@@ -110,8 +110,7 @@ def test_a_made_up_setting_is_planned_and_written_without_code(tmp_path):
 def test_a_setting_with_no_default_reaches_no_app_until_a_tier_sets_it(tmp_path):
     data = data_with_a_made_up_setting(tmp_path)
     defaults = yaml.safe_load((data / "defaults.yaml").read_text())
-    for group in ("display", "hotkeys", "controls"):
-        del defaults["settings"][group]
+    del defaults["settings"]["display"]["scale"], defaults["settings"]["hotkeys"], defaults["settings"]["controls"]
     (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
     builtin = load_builtin(data=data)
 
@@ -121,7 +120,8 @@ def test_a_setting_with_no_default_reaches_no_app_until_a_tier_sets_it(tmp_path)
 
     assert wanted("fakeapp", {}) == []
     assert [(c.label, c.value) for c in wanted("fakeapp", {"settings": {"display": {"scale": "2"}}})] == [("display.scale", "2")]
-    assert [i.label for i in wanted("nethersx2", {})] == ["folders.roms", "folders.system_files", "folders.saves", "folders.states"]
+    by_hand = [i.label for i in wanted("nethersx2", {})]
+    assert by_hand[:4] == ["folders.roms", "folders.system_files", "folders.saves", "folders.states"] and "display.scale" not in by_hand
     del defaults["settings"]["folders"]["saves"]  # where a folder is, reap has to know
     (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
     with pytest.raises(ConfigError, match="gives no value for settings.folders.saves"):
```

`tests/test_builtin_data.py`:

```diff
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 8bafd3c..2ae1199 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -45,7 +45,7 @@ def test_every_target_model_profile_has_controller_facts():
 def test_the_default_scheme_is_the_one_defaults_md_tables():
     defaults = load_builtin().defaults
     assert defaults["device"] == {"controller_mode": "xbox", "storage": "/storage/emulated/0"}
-    assert defaults["settings"] == {
+    assert {group: values for group, values in defaults["settings"].items() if group != "display"} == {
         "hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                     "fast_forward": "r2", "exit": "start", "show_fps": "north"},
         "controls": {"layout": "xbox"},
```

`tests/test_cores_commands.py`:

```diff
diff --git a/tests/test_cores_commands.py b/tests/test_cores_commands.py
index 1697218..f9f07ea 100644
--- a/tests/test_cores_commands.py
+++ b/tests/test_cores_commands.py
@@ -29,6 +29,12 @@ def no_sleep(monkeypatch):
     monkeypatch.setattr(sideload_module, "sleep", lambda seconds: None)
 
 
+@pytest.fixture(autouse=True)
+def no_app_settings(monkeypatch):
+    """What the settings step does with an app is tests/test_settings_step.py's: here no app has a mapping."""
+    monkeypatch.setattr("reap.appdata.Apps.mapping", lambda self, app: None)
+
+
 def web(retroarch_certs=(b"cert-A",)):
     entry = {"id": "487343354", "url": "https://buildbot.example/stable/", "name": "RetroArch (AArch64)",
              "overrideSource": "HTML", "preferredApkIndex": 0,
```

`tests/test_obtainium_commands.py`:

```diff
diff --git a/tests/test_obtainium_commands.py b/tests/test_obtainium_commands.py
index 8f9d2b2..a3e72f5 100644
--- a/tests/test_obtainium_commands.py
+++ b/tests/test_obtainium_commands.py
@@ -2,6 +2,8 @@ import io
 import json
 from urllib.parse import unquote
 
+import pytest
+
 # Loaded before any test patches reap.state.now, so the sent_at check fails if the step binds `now` on import,
 # even when this file runs alone (in a whole-suite run, other test files load it first).
 import reap.obtainium.step
@@ -28,6 +30,12 @@ CONFIG = "systems:\n  sony_playstation_portable: {enabled: true}\nsettings: {fol
 NO_OBTAINIUM = CONFIG + "apps:\n  obtainium: {install: false}\n"
 
 
+@pytest.fixture(autouse=True)
+def no_app_settings(monkeypatch):
+    """What the settings step does with an app is tests/test_settings_step.py's: here no app has a mapping."""
+    monkeypatch.setattr("reap.appdata.Apps.mapping", lambda self, app: None)
+
+
 def web(tag="v7.19.0"):
     releases = [{"tag_name": "v1.6.17", "name": "v1.6.17", "published_at": "2026-09-13T00:00:00Z", "prerelease": False,
                  "draft": False, "assets": [{"name": "app-arm64-v8a-release.apk", "browser_download_url": OBT}]}]
```

`tests/test_plan_apply_commands.py`:

```diff
diff --git a/tests/test_plan_apply_commands.py b/tests/test_plan_apply_commands.py
index 4a2a4d4..8630a2b 100644
--- a/tests/test_plan_apply_commands.py
+++ b/tests/test_plan_apply_commands.py
@@ -28,6 +28,12 @@ def pack_json():
     return json.dumps({"apps": apps, "settings": {}})
 
 
+@pytest.fixture(autouse=True)
+def no_app_settings(monkeypatch):
+    """What the settings step does with an app is tests/test_settings_step.py's: here no app has a mapping."""
+    monkeypatch.setattr("reap.appdata.Apps.mapping", lambda self, app: None)
+
+
 def web(ppsspp_code=7, obtainium_code=3, ppsspp_min_sdk=21):
     releases = [{"tag_name": "v1.6.17", "name": "v1.6.17", "published_at": "2026-09-13T00:00:00Z", "prerelease": False, "draft": False,
                  "assets": [{"name": "app-arm64-v8a-release.apk", "browser_download_url": "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk"}]}]
```

`tests/test_resolve.py`:

```diff
diff --git a/tests/test_resolve.py b/tests/test_resolve.py
index 51171db..466cb6f 100644
--- a/tests/test_resolve.py
+++ b/tests/test_resolve.py
@@ -34,6 +34,7 @@ BUILTIN = Builtin(
                         "fast_forward": "r2", "exit": "start", "show_fps": "north"},
             "controls": {"layout": "xbox"},
             "folders": {"roms": "ROMs", "system_files": "BIOS", "saves": "Save Files", "states": "Save States"},
+            "display": {"integer_scale_share": 0.93, "resolution_target": 1.0, "resolution_scale_max": 8},  # rules' inputs
         },
     },
     profiles=[
```

Create `tests/test_settings_display.py`:

```python
"""The display settings on the shipped mappings, stored scans and cores' facts: what reaches each app's files, and how
(docs/topics/settings.md#display)."""

import pytest

from reap.appdata import Apps, Screen, load_settings
from reap.config.builtin import load_builtin
from reap.config.resolve import resolve
from reap.config.settings import effective
from reap.device.facts import DeviceFacts
from reap.settings.rules import Fit
from reap.settings.wanted import KeyChange, Note, app_wanted
from tests.test_settings_step import CFG_PATH, OVERRIDES_ON, RA_CONFIG, nova_bench, set_lines

WIDE = Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60,))
apps, settings = Apps(), load_settings()


def display(app, soc="", screen=WIDE, **values):
    """What `app` gets for display settings of yours on a device with `soc`, as {key: value}, and its display notes."""
    facts = DeviceFacts(connection_id="X1", serial="X1", manufacturer="", model="", codename="", soc_model=soc,
                        abis=("arm64-v8a",), sdk=33, gles_major=3)
    effects = effective(resolve(load_builtin(), {"settings": {"display": values}} if values else {}, facts), settings, app=app)
    stored = apps.stored(app)
    got = app_wanted(app, apps.mapping(app), stored, settings, effects, None, fit=Fit(screen, stored.facts.native))
    changes = {c.key[-1]: c.value for c in got if isinstance(c, KeyChange) and c.label.startswith("display.")}
    return changes, [n.text for n in got if isinstance(n, Note) and "display." in n.text]


def test_each_app_takes_a_backend_and_a_filter_in_its_own_words():
    yours = {"backend": "vulkan", "filter": "bilinear"}
    assert display("retroarch", **yours)[0].items() >= {"video_driver": "vulkan", "video_smooth": "true"}.items()
    assert display("ppsspp", **yours)[0].items() >= {"GraphicsBackend": "3 (VULKAN)", "BufferFiltering": "1"}.items()
    assert display("flycast", **yours)[0].items() >= {"pvr.rend": "4", "rend.LinearInterpolation": "yes"}.items()
    assert display("dolphin", **yours) == ({"AspectRatio": "0", "GFXBackend": "Vulkan"}, ["dolphin display.filter: no key for it"])


def test_a_shape_ppsspp_has_no_room_for_is_a_note():
    assert display("ppsspp", aspect="stretch") == ({"DisplayStretch": "True"}, [])
    assert display("ppsspp", aspect="16:9") == ({}, ["ppsspp display.aspect: it has no 16:9"])


def test_the_built_in_defaults_note_nothing_and_write_no_resolution_filter_or_backend():
    got = {app: display(app) for app in ("retroarch", "dolphin", "ppsspp", "flycast")}
    assert {app: notes for app, (_changes, notes) in got.items()} == dict.fromkeys(got, [])
    assert {app: sorted(changes) for app, (changes, _notes) in got.items()} == {
        "retroarch": ["aspect_ratio_index", "video_scale_integer"], "dolphin": ["AspectRatio"], "ppsspp": ["DisplayStretch"], "flycast": []}


def test_auto_reaches_the_pictures_own_height_on_a_chipset_reap_doesnt_know():
    assert display("dolphin", resolution_scale="auto")[0]["InternalResolution"] == "3"  # 528 lines, 1080 shown
    assert display("ppsspp", resolution_scale="auto")[0]["InternalResolution"] == "4"
    assert display("flycast", resolution_scale="auto")[0]["rend.Resolution"] == "1440"  # its 3x, by height
    assert display("flycast", resolution_scale="auto", resolution_scale_max=2)[0]["rend.Resolution"] == "960"
    assert display("flycast", resolution_scale=5, resolution_scale_max=2)[0]["rend.Resolution"] == "2400"  # yours, as written


SYSTEMS = ("nintendo_game_boy", "nintendo_snes", "nintendo_pokemon_mini", "sega_saturn")
WHOLE = "settings: {display: {integer_scale: true}}\nsystems: {%s}\n" % ", ".join(f"{system}: {{enabled: true}}" for system in SYSTEMS)


def on_a_wide_screen(tmp_path, config, **files):
    b = nova_bench(tmp_path, config=config, **files)
    b.run.resolved.values["screen"]["screens"][0].update(held=[1920, 1080], panel=[1920, 1080])
    return b


def whole(plan):
    """The plan's lines for RetroArch's whole-number key: each file, and what follows the change."""
    return [(line[34:58].strip(), line.partition(" -> ")[2]) for line in set_lines(plan) if "video_scale_integer" in line]


def test_whole_steps_go_to_the_systems_they_fit_each_with_why(tmp_path):
    b = on_a_wide_screen(tmp_path, WHOLE)
    plan = b.step.plan(b.run, b.earlier)
    assert whole(plan) == [
        ("Gambatte/gb.cfg", "'true'   (7x is 93.3% of the screen)"), ("PokeMini/PokeMini.cfg", "'true'   (4x is 94.8% of the screen)")]
    assert not any("sega_saturn" in note or "display." in note for note in plan.notes)  # each of its games has its own size
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[f"{RA_CONFIG}/Gambatte/gb.cfg"] == b'video_scale_integer = "true"\n'
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_a_systems_own_values_decide_its_steps(tmp_path):
    config = WHOLE.replace("nintendo_snes: {enabled: true}", "nintendo_snes: {enabled: true, settings: {display: {integer_scale_share: 0.8}}}")
    config = config.replace("nintendo_game_boy: {enabled: true}", "nintendo_game_boy: {enabled: true, settings: {display: {integer_scale: false}}}")
    b = on_a_wide_screen(tmp_path, config)
    assert [file for file, _why in whole(b.step.plan(b.run, b.earlier))] == ["PokeMini/PokeMini.cfg", "Snes9x/snes.cfg"]


def test_a_value_the_rule_no_longer_gives_is_put_back(tmp_path):
    b = on_a_wide_screen(tmp_path, WHOLE)
    b.dev.remote_files[f"{RA_CONFIG}/Snes9x/snes.cfg"] = b'video_scale_integer = "true"\n'  # as on another screen
    assert ("Snes9x/snes.cfg", "'false'   (4x is 83.0% of the screen)") in whole(b.step.plan(b.run, b.earlier))


def test_a_system_on_a_core_whose_frame_reap_never_read_is_noted_and_fills_the_screen(tmp_path):
    b = on_a_wide_screen(tmp_path, "settings: {display: {integer_scale: true}}\nsystems: {nintendo_snes: {enabled: true, core: handy}}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert whole(plan) == []
    assert "retroarch (systems.nintendo_snes) display.integer_scale: the size handy draws nintendo_snes at isn't known" in plan.notes


def test_a_model_whose_screen_isnt_known_gets_no_steps(tmp_path):
    b = nova_bench(tmp_path, config=WHOLE)
    b.run.resolved.values["screen"] = None
    b.dev.remote_files[f"{RA_CONFIG}/Gambatte/gb.cfg"] = b'video_scale_integer = "true"\n'  # yours, from RetroArch's menu
    assert whole(b.step.plan(b.run, b.earlier)) == []


@pytest.mark.parametrize("off", [False, True])
def test_a_rules_file_waits_for_the_apps_own_and_is_named_where_overrides_are_off(tmp_path, off):
    b = on_a_wide_screen(tmp_path, WHOLE, cfg=OVERRIDES_ON.replace(b'"true"', b'"false"') if off else OVERRIDES_ON)
    if not off:
        del b.dev.remote_files[CFG_PATH]
    plan = b.step.plan(b.run, b.earlier)
    said = ("retroarch: auto_overrides_enable is false, so the settings for nintendo_game_boy and nintendo_pokemon_mini won't take effect"
            if off else "retroarch: its own files aren't there yet; its per-core and per-system files follow on a later run")
    assert said in plan.notes and not any(".cfg" in file and "/" in file for file, _why in whole(plan))
```

`tests/test_settings_dolphin.py`:

```diff
diff --git a/tests/test_settings_dolphin.py b/tests/test_settings_dolphin.py
index 475848a..719aad1 100644
--- a/tests/test_settings_dolphin.py
+++ b/tests/test_settings_dolphin.py
@@ -12,7 +12,7 @@ from tests.test_settings_step import NOVA, STORAGE, TREE, bench, install, nova_d
 
 DOLPHIN = "org.dolphinemu.dolphinemu"
 CONFIG = f"{STORAGE}/Android/data/{DOLPHIN}/files/Config"
-PADS, INI = f"{CONFIG}/GCPadNew.ini", f"{CONFIG}/Dolphin.ini"
+PADS, INI, GFX = f"{CONFIG}/GCPadNew.ini", f"{CONFIG}/Dolphin.ini", f"{CONFIG}/GFX.ini"
 GAMECUBE = "systems: {nintendo_gamecube: {enabled: true}}\n"
 RP5 = device_props(**{
     "ro.serialno": "NOVA0001", "ro.product.manufacturer": "Retroid", "ro.product.model": "Retroid Pocket 5",
@@ -51,27 +51,27 @@ def on(tmp_path, props=RP5, config=GAMECUBE, **files):
     dev = nova_device()
     dev.props.update(props)
     install(dev, DOLPHIN, 37, "2609b")
-    dev.remote_files.update({INI: files.get("ini", b"[Analytics]\nID = 1\n"), PADS: files.get("pads", b"")})
+    dev.remote_files.update({INI: files.get("ini", b"[Analytics]\nID = 1\n"), PADS: files.get("pads", b""), GFX: files.get("gfx", b"")})
     return bench(tmp_path, dev, [planned(tmp_path, "dolphin", DOLPHIN, target_sdk=37)], config=config)
 
 
 def wanted(plan):
     """What the plan would write, by key, as `key -> value` from its set lines."""
-    return {line.split("GCPad1/")[1].split("  ")[0]: line.rpartition(" -> ")[2].strip("'") for line in set_lines(plan)}
+    return {line.split("GCPad1/")[1].split("  ")[0]: line.rpartition(" -> ")[2].strip("'") for line in set_lines(plan) if "GCPad1/" in line}
 
 
 def test_a_fresh_install_gets_the_whole_pad_and_one_pick(tmp_path):
     dev = nova_device()
     dev.props.update(RP5)
 
-    def launch(command):  # the first launch makes the files, GCPadNew.ini empty
-        dev.remote_files.update({INI: b"[Analytics]\nID = 1\n", PADS: b""})
+    def launch(command):  # the first launch makes the files, GCPadNew.ini and GFX.ini empty
+        dev.remote_files.update({INI: b"[Analytics]\nID = 1\n", PADS: b"", GFX: b""})
         return ""
 
     dev.on(f"monkey -p {DOLPHIN} ", launch)
     b = bench(tmp_path, dev, [planned(tmp_path, "dolphin", DOLPHIN, outcome="install", target_sdk=37)], config=GAMECUBE)
     plan = b.step.plan(b.run, b.earlier)
-    assert len(set_lines(plan)) == 23
+    assert len(wanted(plan)) == 23
     pick = f"  pick             dolphin        pick {STORAGE}/ROMs/gc as dolphin's roms folder"
     assert pick in plan.lines
     assert not any("bind" in note or "no hotkey" in note for note in plan.notes)
```

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index fc4793a..2374c8f 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -54,6 +54,7 @@ RETROARCH = "com.retroarch.aarch64"
 CFG_PATH = f"{STORAGE}/Android/data/{RETROARCH}/files/retroarch.cfg"
 CFG = TASK_1_CFG.replace(b'input_enable_hotkey_btn = "109"\n', b"")  # the modifier absent: 13 keys to write
 assert CFG != TASK_1_CFG
+CFG += b'aspect_ratio_index = "22"\n'  # RetroArch writes every key it has: display.aspect's default is its own
 SNES = "systems: {nintendo_snes: {enabled: true}}\n"
 NO_FOLDERS = "settings: {folders: {roms: none, saves: none, states: none}}\n"
 
@@ -182,7 +183,7 @@ def test_apply_closes_writes_into_the_file_by_tmp_and_cp_keeps_the_original_and_
     assert original_of(nova, RETROARCH, CFG_PATH).read_bytes() == CFG
     written = nova.dev.remote_files[CFG_PATH]
     kept = CFG.replace(b'"default"', b'"/storage/emulated/0/Save Files"')  # the one key it held changed in place
-    assert written.startswith(kept) and b'input_player1_a_btn = "96"\n' in written and len(written.splitlines()) == 3 + 12
+    assert written.startswith(kept) and b'input_player1_a_btn = "96"\n' in written and len(written.splitlines()) == 4 + 12
     assert f"{CFG_PATH}.reap-tmp" not in nova.dev.remote_files and list((nova.ws.var / "tmp").iterdir()) == []
     assert nova.dev.deleted == [f"{CFG_PATH}.reap-tmp"]  # the cfg written into, never replaced: it keeps the app's owner
     again = nova.step.plan(nova.run, nova.earlier)  # the device now answers "1" to settings get, and the file is the written one
@@ -500,11 +501,11 @@ def test_an_app_installed_this_run_is_planned_from_its_apk_and_launched_once(tmp
     waits = []
     monkeypatch.setattr(step_module, "sleep", waits.append)
     b, plan = installed_this_run(tmp_path / "launched", first_run_writes=True)
-    assert len(set_lines(plan)) == 13 and all(" (absent) -> " in l for l in set_lines(plan))
+    assert len(set_lines(plan)) == 15 and all(" (absent) -> " in l for l in set_lines(plan))  # and two at their defaults
     assert any("savefile_directory" in l for l in set_lines(plan))  # predicted from the APK: legacy storage, granted
     assert "retroarch: its files appear on its first run; apply opens it once and closes it" in plan.notes
     outcomes = b.step.apply(b.run, plan, b.earlier)
-    assert outcomes[-1] == Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")
+    assert outcomes[-1] == Outcome(True, "retroarch: wrote 15 keys in retroarch.cfg")
     assert [c for c in b.dev.commands if c.startswith("monkey -p ")] == ["monkey -p com.retroarch.aarch64 -c android.intent.category.LAUNCHER 1"]
     assert b.dev.commands.count("am force-stop com.retroarch.aarch64") == 1 and waits == [CLOSE_WAIT]
     waits.clear()
@@ -520,7 +521,7 @@ def test_a_file_an_app_writes_only_as_it_closes_is_found_after_the_wait(tmp_path
     monkeypatch.setattr(step_module, "sleep", waits.append)
     b, plan = installed_this_run(tmp_path, first_run_writes=False)
     b.dev.on(f"am force-stop {RETROARCH}", lambda command: b.dev.remote_files.update({CFG_PATH: CFG}) or "")
-    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")
+    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(True, "retroarch: wrote 15 keys in retroarch.cfg")
     assert waits == [1] * LAUNCH_WAIT + [CLOSE_WAIT]
 
 
@@ -640,8 +641,9 @@ def test_a_file_reap_can_place_nowhere_names_where_it_looked(tmp_path):
     b.run.values["apps"]["ppsspp"].pop("data_folder")
     plan = b.step.plan(b.run, b.earlier)
     files = f"{STORAGE}/Android/data/{PPSSPP}/files"  # its first-run default, the one folder the marker search has
-    assert plan.problems == [
-        f"ppsspp: controls.ini is nowhere reap can see (looked in {files}); set apps.ppsspp.data_folder to where its data is",
+    assert sorted(plan.problems) == [
+        f"ppsspp: {file} is nowhere reap can see (looked in {files}); set apps.ppsspp.data_folder to where its data is"
+        for file in ("controls.ini", "ppsspp.ini")
     ] and plan.failed
 
 
@@ -692,8 +694,9 @@ def test_a_data_folder_in_two_places_says_so(tmp_path):
     b.dev.remote_files[f"{EMULATORS_PPSSPP}/PSP/SYSTEM/ppsspp.ini"] = b"[General]\n"  # and where reap last found it
     b.run.state.record_place("ppsspp", "data", EMULATORS_PPSSPP)
     plan = b.step.plan(b.run, b.earlier)
-    assert plan.problems == [
-        f"ppsspp: controls.ini: its data folder is in two places ({files} and {EMULATORS_PPSSPP}); reap changes neither",
+    assert sorted(plan.problems) == [
+        f"ppsspp: {file}: its data folder is in two places ({files} and {EMULATORS_PPSSPP}); reap changes neither"
+        for file in ("controls.ini", "ppsspp.ini")
     ] and plan.failed
 
 
@@ -703,8 +706,9 @@ def test_a_data_folder_in_two_places_says_so_on_the_next_run_too(tmp_path):
     b.dev.remote_files.update({f"{folder}/PSP/SYSTEM/ppsspp.ini": b"[General]\n" for folder in (EMULATORS_PPSSPP, files)})
     for _run in range(2):  # on the second its pick is on record, and its files are in your folder
         plan = b.step.plan(b.run, b.earlier)
-        assert plan.problems == [
-            f"ppsspp: controls.ini: its data folder is in two places ({EMULATORS_PPSSPP} and {files}); reap changes neither",
+        assert sorted(plan.problems) == [
+            f"ppsspp: {file}: its data folder is in two places ({EMULATORS_PPSSPP} and {files}); reap changes neither"
+            for file in ("controls.ini", "ppsspp.ini")
         ]
         b.step.apply(b.run, plan, b.earlier)
 
```

`tests/test_settings_system_files_run.py`:

```diff
diff --git a/tests/test_settings_system_files_run.py b/tests/test_settings_system_files_run.py
index 92cd987..fb57086 100644
--- a/tests/test_settings_system_files_run.py
+++ b/tests/test_settings_system_files_run.py
@@ -6,7 +6,7 @@ from collections import Counter
 
 from reap.appdata import Apps
 from reap.run import Outcome
-from tests.test_settings_dolphin import PADS, RP5
+from tests.test_settings_dolphin import GFX, PADS, RP5
 from tests.test_settings_flycast import DEFAULT, HOME, pad_file
 from tests.test_settings_step import CFG, CFG_PATH, READ, STORAGE, WRITE, bench, install, nova_device, planned
 
@@ -37,7 +37,7 @@ def five_apps(tmp_path):
         granted = permissions if app == "retroarch" else ()
         install(dev, facts.build.package, facts.build.target_sdk, facts.version, uid=10100 + n, granted=granted)
         apps.append(planned(tmp_path, app, facts.build.package, target_sdk=facts.build.target_sdk, permissions=permissions))
-    dev.remote_files.update({CFG_PATH: CFG, PADS: b"", f"{HOME}/emu.cfg": b"", pad_file(): DEFAULT, f"{FLYCAST}/dc_nvmem.bin": b"n"})
+    dev.remote_files.update({CFG_PATH: CFG, PADS: b"", GFX: b"", f"{HOME}/emu.cfg": b"", pad_file(): DEFAULT, f"{FLYCAST}/dc_nvmem.bin": b"n"})
     dev.remote_dirs.update(f"{GC}/{region}" for region in ("USA", "EUR", "JAP"))
     dev.remote_files.update({f"{BIOS}/{name}": bytes(size) for name, size in YOURS.items()})
     config = "systems: {" + ", ".join(f"{system}: {{enabled: true}}" for system in SYSTEMS) + "}\n"
```

`tests/test_settings_wanted.py`:

```diff
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
index 27a1db9..4a94063 100644
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -41,6 +41,11 @@ def notes(got):
     return [n.text for n in got if isinstance(n, Note)]
 
 
+def controls(got):
+    """What the changes are for, but for the display settings."""
+    return [c.label for c in got if isinstance(c, KeyChange) and not c.label.startswith("display.")]
+
+
 def test_retroarch_gets_the_modifier_each_hotkey_and_four_face_binds():
     got = app_wanted("retroarch", apps.mapping("retroarch"), apps.stored("retroarch"), settings, eff(), NOVA.arrangements["xbox"])
     changes = {c.key: c.value for c in got if isinstance(c, KeyChange)}
@@ -69,14 +74,14 @@ def test_a_modifier_that_cannot_be_written_skips_the_hotkeys_with_one_note():
         "retroarch: l2 sends only an axis on this model; probe it with reap-scan models probe --slots l2; its hotkeys"
         " aren't written without the modifier"
     ]
-    assert [c.label for c in got if isinstance(c, KeyChange)] == ["bind south", "bind east", "bind west", "bind north"]
+    assert controls(got) == ["bind south", "bind east", "bind west", "bind north"]
 
 
 def test_under_modifier_none_an_unwritable_modifier_keeps_the_hotkeys():  # each on its button alone is what's asked
     mapping = dataclasses.replace(apps.mapping("retroarch"), unbound=None)  # no word for none
     got = app_wanted("retroarch", mapping, apps.stored("retroarch"), settings, eff(**{"hotkeys.modifier": "none"}), NOVA.arrangements["xbox"])
     assert notes(got) == ["retroarch hotkeys.modifier: no word for an unbound button in this mapping"]
-    assert [c.label for c in got if isinstance(c, KeyChange)] == HOTKEYS[1:] + ["bind south", "bind east", "bind west", "bind north"]
+    assert controls(got) == HOTKEYS[1:] + ["bind south", "bind east", "bind west", "bind north"]
 
 
 def test_an_axis_only_bind_is_a_note_and_the_other_binds_are_written():
@@ -123,7 +128,8 @@ def test_a_by_hand_hotkey_set_to_none_names_no_chord():
 
 def test_a_by_hand_block_lists_every_setting_once():
     got = app_wanted("duckstation", apps.mapping("duckstation"), None, settings, eff(), None)
-    assert len(got) == 12 and all(isinstance(i, Instruction) for i in got) and got[0].text == "hotkeys.modifier = select, in DuckStation's settings"
+    listed = [name for name, each in eff().items() if settings[name].input is None and settings[name].rule_for(each.value) is None]
+    assert [i.label for i in got] == listed and got[0].text == "hotkeys.modifier = select, in DuckStation's settings"
     assert got[8].text == "folders.roms = /storage/emulated/0/ROMs, in DuckStation's settings"
 
 
@@ -138,8 +144,8 @@ def test_a_by_hand_block_shows_folders_on_this_storage_and_an_absolute_one_as_gi
 def test_a_by_hand_block_names_each_rom_folder_the_app_is_asked_for():
     def roms(*folders):
         got = app_wanted("nethersx2", apps.mapping("nethersx2"), None, settings, eff(), None, roms=list(folders))
-        assert len(got) == 12
-        return next(i.text for i in got if i.label == "folders.roms")
+        (text,) = [i.text for i in got if i.label == "folders.roms"]
+        return text
 
     assert roms("/r/ps2") == "folders.roms = /r/ps2, in NetherSX2's settings"
     assert roms("/r/a", "/r/b", "/r/c") == "folders.roms = /r/a, /r/b and /r/c, in NetherSX2's settings"
@@ -152,7 +158,7 @@ def test_binds_without_controller_facts_are_one_note():
         "retroarch: no controller facts for this model; its hotkeys aren't written without the modifier",
         "retroarch: no controller facts for this model, so no binds",
     ]
-    assert not [c for c in got if isinstance(c, KeyChange)]
+    assert controls(got) == []
 
 
 PAD = Binds(
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_settings_display.py`. Expected: all 11 fail, most of them
  since `settings` has no `display`.

- [ ] **Step 3: Add the data**

`src/reap/data/apps/dolphin.yaml`:

```diff
diff --git a/src/reap/data/apps/dolphin.yaml b/src/reap/data/apps/dolphin.yaml
index 5300db0..45f7895 100644
--- a/src/reap/data/apps/dolphin.yaml
+++ b/src/reap/data/apps/dolphin.yaml
@@ -31,4 +31,7 @@ system_files:  # none needed: an IPL.bin is for the boot animation, which SkipIP
   bios_usa: {systems: {nintendo_gamecube: {from: USA}}}
   bios_eur: {systems: {nintendo_gamecube: {from: EUR}}}
   bios_jap: {systems: {nintendo_gamecube: {from: JAP}}}
-settings: {}
+settings:
+  display.aspect:           {route: file, file: GFX.ini, key: [Settings, AspectRatio], encoder: text, values: {original: "0", "4:3": "2", "16:9": "1", stretch: "3"}}
+  display.backend:          {route: file, file: Dolphin.ini, key: [Core, GFXBackend], encoder: text, values: {opengl: OGL, vulkan: Vulkan}}
+  display.resolution_scale: {route: file, file: GFX.ini, key: [Settings, InternalResolution], encoder: text}
```

`src/reap/data/apps/flycast.yaml`:

```diff
diff --git a/src/reap/data/apps/flycast.yaml b/src/reap/data/apps/flycast.yaml
index 378c4da..f610c95 100644
--- a/src/reap/data/apps/flycast.yaml
+++ b/src/reap/data/apps/flycast.yaml
@@ -22,3 +22,6 @@ settings:
   hotkeys.load_state:   {route: file, file: pad_map, key: [btn_jump_state], encoder: flycast_binding}
   hotkeys.fast_forward: {route: file, file: pad_map, key: [btn_fforward], encoder: flycast_binding}
   hotkeys.exit:         {route: file, file: pad_map, key: [btn_escape], encoder: flycast_binding}
+  display.filter:           {route: file, file: emu.cfg, key: [config, rend.LinearInterpolation], encoder: text, values: {nearest: "no", bilinear: "yes"}}
+  display.backend:          {route: file, file: emu.cfg, key: [config, pvr.rend], encoder: text, values: {opengl: "0", vulkan: "4"}}
+  display.resolution_scale: {route: file, file: emu.cfg, key: [config, rend.Resolution], encoder: text, values: {1: "480", 2: "960", 3: "1440", 4: "1920", 5: "2400", 6: "2880", 7: "3360", 8: "3840"}}
```

`src/reap/data/apps/ppsspp.yaml`:

```diff
diff --git a/src/reap/data/apps/ppsspp.yaml b/src/reap/data/apps/ppsspp.yaml
index 79ca2f4..fdc1ac8 100644
--- a/src/reap/data/apps/ppsspp.yaml
+++ b/src/reap/data/apps/ppsspp.yaml
@@ -14,3 +14,7 @@ settings:
   hotkeys.load_state:   {route: file, file: controls.ini, key: [ControlMapping, Load State], encoder: ppsspp_binding}
   hotkeys.fast_forward: {route: file, file: controls.ini, key: [ControlMapping, Fast-forward], encoder: ppsspp_binding}
   hotkeys.exit:         {route: file, file: controls.ini, key: [ControlMapping, Exit App], encoder: ppsspp_binding}
+  display.aspect:           {route: file, file: ppsspp.ini, key: [DisplayLayout.Landscape, DisplayStretch], encoder: text, values: {original: "False", stretch: "True"}}
+  display.filter:           {route: file, file: ppsspp.ini, key: [DisplayLayout.Landscape, BufferFiltering], encoder: text, values: {nearest: "2", bilinear: "1"}}
+  display.backend:          {route: file, file: ppsspp.ini, key: [Graphics, GraphicsBackend], encoder: text, values: {opengl: "0", vulkan: "3"}}
+  display.resolution_scale: {route: file, file: ppsspp.ini, key: [Graphics, InternalResolution], encoder: text}
```

`src/reap/data/apps/retroarch.yaml`:

```diff
diff --git a/src/reap/data/apps/retroarch.yaml b/src/reap/data/apps/retroarch.yaml
index 391aae6..b3ffd8c 100644
--- a/src/reap/data/apps/retroarch.yaml
+++ b/src/reap/data/apps/retroarch.yaml
@@ -60,3 +60,7 @@ settings:
   hotkeys.fast_forward: {route: file, file: retroarch.cfg, key: input_toggle_fast_forward_btn, encoder: keycode}
   hotkeys.exit:         {route: file, file: retroarch.cfg, key: input_exit_emulator_btn, encoder: keycode}
   hotkeys.show_fps:     {route: file, file: retroarch.cfg, key: input_fps_toggle_btn, encoder: keycode}
+  display.aspect:       {route: file, file: retroarch.cfg, key: aspect_ratio_index, encoder: text, values: {original: "22", "4:3": "0", "16:9": "1", stretch: "24"}}
+  display.integer_scale: {route: file, file: retroarch.cfg, key: video_scale_integer, encoder: text}
+  display.filter:       {route: file, file: retroarch.cfg, key: video_smooth, encoder: text, values: {nearest: "false", bilinear: "true"}}
+  display.backend:      {route: file, file: retroarch.cfg, key: video_driver, encoder: text, values: {opengl: gl, vulkan: vulkan}}
```

`src/reap/data/defaults.yaml`:

```diff
diff --git a/src/reap/data/defaults.yaml b/src/reap/data/defaults.yaml
index c8198b5..f513b3b 100644
--- a/src/reap/data/defaults.yaml
+++ b/src/reap/data/defaults.yaml
@@ -22,6 +22,9 @@ settings:
   hotkeys: {modifier: select, menu: west, save_state: r1, load_state: l1, fast_forward: r2, exit: start, show_fps: north}
   controls: {layout: xbox}
   folders: {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
+  # integer_scale: false until device checks 16 and 17 pass (docs/topics/devices.md#open-checks); filter, backend and
+  # resolution_scale have no default, so each app keeps its own
+  display: {aspect: original, integer_scale: false, integer_scale_share: 0.93, resolution_target: 1.0, resolution_scale_max: 8}
 
 chipsets:
   snapdragon_865:
```

`src/reap/data/settings.json`:

```diff
diff --git a/src/reap/data/settings.json b/src/reap/data/settings.json
index 0014bf9..efb4834 100644
--- a/src/reap/data/settings.json
+++ b/src/reap/data/settings.json
@@ -12,5 +12,13 @@
   "folders.roms": {"type": "folder"},
   "folders.system_files": {"type": "path"},
   "folders.saves": {"type": "folder"},
-  "folders.states": {"type": "folder"}
+  "folders.states": {"type": "folder"},
+  "display.aspect": {"type": "enum", "values": ["original", "4:3", "16:9", "stretch"]},
+  "display.integer_scale": {"type": "bool", "derived": {"true": "integer_fit"}},
+  "display.integer_scale_share": {"type": "number", "min": 0, "max": 1, "input": "integer_fit"},
+  "display.filter": {"type": "enum", "values": ["nearest", "bilinear"]},
+  "display.backend": {"type": "enum", "values": ["opengl", "vulkan"]},
+  "display.resolution_scale": {"type": "number", "min": 1, "max": 8, "whole": true, "derived": {"auto": "resolution_fit"}},
+  "display.resolution_target": {"type": "number", "min": 0.5, "max": 2, "input": "resolution_fit"},
+  "display.resolution_scale_max": {"type": "number", "min": 1, "max": 8, "whole": true, "input": "resolution_fit"}
 }
```

- [ ] **Step 4: Say so in the docs**

`docs/spec.md`:

```diff
diff --git a/docs/spec.md b/docs/spec.md
index cbfc229..384de0b 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -34,7 +34,7 @@ partly built. Updated 2026-12-23.
   - the other apps' scanners and mappings: Azahar, Cemu, Eden, Vita3K, aPS3e, Xendroid and Pico8, each a system's default
     emulator, and Xemu, ARMSX1 and ARMSX3. reap installs these and sets nothing in them;
   - the nightly run in [Maintenance](#maintenance);
-  - the display settings in [Planned](#planned-later-revisions).
+  - the by-hand apps' display lines, and the shaders and core options in [Planned](#planned-later-revisions).
 
 What still has to be seen on a device is in [devices.md](topics/devices.md#open-checks).
 
@@ -221,7 +221,7 @@ checked, and on which device.
 ### 12. App settings in config
 
 - **How:**
-  - `settings:` holds the settings: hotkeys, controls and folders, in reap's own terms. Buttons
+  - `settings:` holds the settings: hotkeys, controls, folders and display, in reap's own terms. Buttons
     are named by their position on the handheld. reap ships a default scheme, so a near-empty config
     configures every app reap has a mapping for.
   - Each app, core and system can override the settings for itself (folders only per app). An app also takes its
@@ -239,6 +239,10 @@ checked, and on which device.
   - When a folder changes, `plan` warns about files left in the old folder, and
     `reap apply --move-files` moves them, but nothing out of a ROM folder it knows, nor, with `folders.roms: none`, out of
     one that may hold your games.
+  - Whole-number scaling and an app's resolution can be worked out: reap goes by the model's screen, and by the size each
+    core and app draws at.
+  - Any value you set beats a built-in one, whether it's for every app or for one app, core or system. A setting nobody sets
+    is left as the app has it.
   - Everything merges through the waterfall. Settings are checked against reap's own list, and an app's
     own keys against its stored scan (feature 13).
 - **Why:**
@@ -296,7 +300,7 @@ checked, and on which device.
   - A core's and a system's settings go into RetroArch's file for that core, or for the system's folder,
     each layered over the one below it; each enabled system's emulator goes into ES-DE's file for that
     system. Such a file that isn't there is created, holding only the keys whose wanted value differs from
-    what applies without the file.
+    what applies without the file. `plan` says why beside a value reap worked out.
   - A folder that only the app's own picker can grant is an instruction. It stays listed until the app holds the folder,
     where reap can read the pick back. reap creates each folder it moves a place to first, before the pick or the key that
     moves it. An app that takes its ROM folder by a pick, or by hand, is asked for each enabled system's own, such as
@@ -350,9 +354,8 @@ where the check points.
 This lists what the feature does and why. How it works is decided when it is specified. It builds on
 features 12–14.
 
-- **Display:** aspect ratio, scaling, filters, shaders and resolution scale, for each app and each
-  core, added as settings ([settings.md](topics/settings.md#adding-a-setting)), so each system
-  looks and runs right on each chipset.
+- **Display:** shaders, and each core's own options, such as its resolution, added as settings
+  ([settings.md](topics/settings.md#adding-a-setting)), so each system looks and runs right on each chipset.
 
 ## Not doing
 
```

`docs/topics/configuration.md`:

```diff
diff --git a/docs/topics/configuration.md b/docs/topics/configuration.md
index 0b6c8ad..62b3fa9 100644
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -208,6 +208,7 @@ A raw key that the app's stored scan marks `secret` shows `(secret)` instead of
 | `settings.hotkeys.<action>` | a button, or `none` | the default scheme ([defaults.md](defaults.md#settings)) | `<action>` is `modifier`, `menu`, `save_state`, `load_state`, `fast_forward`, `exit` or `show_fps` ([settings.md](settings.md#hotkeys)). |
 | `settings.controls.layout` | `xbox` \| `nintendo` | `xbox` | Which way round apps take the four face buttons ([settings.md](settings.md#controls)). |
 | `settings.folders.<name>` | path, relative to `device.storage` unless it starts with `/`; or `none`, except for `system_files` | the default scheme | `<name>` is `roms`, `system_files`, `saves` or `states` ([settings.md](settings.md#folders)). |
+| `settings.display.<name>` | by name ([settings.md](settings.md#the-settings)) | the default scheme, or none | `<name>` is `aspect`, `integer_scale`, `integer_scale_share`, `filter`, `backend`, `resolution_scale`, `resolution_target` or `resolution_scale_max` ([settings.md](settings.md#display)). |
 | `profiles[].name` | string | — | A name for this profile. `config show` names it, and for a profile that matches by serial, `reap -d <name>` selects that device. |
 | `profiles[].match` | map | — | The keys described under [Matching a device](#matching-a-device). |
 | `profiles[].controller` | controller facts | built in for the target models, from `data/models/` ([defaults.md](defaults.md#model-profiles)) | A model's pad: its arrangement switch, and in each arrangement its identity and what each slot sends ([devices.md](devices.md#controllers); the fields are in [scanning.md](scanning.md#the-facts)). Only in a profile that matches by model or serial. |
```

`docs/topics/defaults.md`:

```diff
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index d064fd5..5180cb8 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -208,6 +208,11 @@ these on every app that can take them.
 | `settings.folders.system_files` | `BIOS` |
 | `settings.folders.saves` | `Save Files` |
 | `settings.folders.states` | `Save States` |
+| `settings.display.aspect` | `original` |
+| `settings.display.integer_scale` | `false` |
+| `settings.display.integer_scale_share` | `0.93` |
+| `settings.display.resolution_target` | `1.0` |
+| `settings.display.resolution_scale_max` | `8` |
 
 - **The hotkeys** are the Retro Game Corps guide's "Recommended RetroArch hotkeys", as the earlier
   project used them, with X and Y named by position (`west`, `north`).
@@ -215,8 +220,12 @@ these on every app that can take them.
   `/storage/emulated/0/Save Files` ([settings.md](settings.md#folders)).
 - **No data folders:** an app's `data_folder` has no built-in value, so reap never moves an app's data
   unless you set one ([settings.md](settings.md#an-apps-data-folder)).
-- **No display defaults:** display settings are planned for a later revision
-  ([spec.md](../spec.md#planned-later-revisions)).
+- **No default** for `display.filter`, `display.backend` and `display.resolution_scale`: each app keeps its own
+  ([settings.md](settings.md#a-setting-with-no-default)).
+- **`display.integer_scale` is `false`** until RetroArch is seen to read an override reap makes, and to save over it
+  (open checks 16 and 17 in [devices.md](devices.md#open-checks)).
+- **The share, 0.93,** is the user's choice. On a 16:9 screen it turns whole steps on for the Game Boy (7x, 93.3%) and not
+  for the SNES (4x, 83.0%). A model's profile may set another.
 
 ## Chipset families
 
```

`docs/topics/devices.md`:

```diff
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index 0c31a2e..f613bc9 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -215,6 +215,8 @@ ES-DE's gamelists, on the Nova; those from 19 on wait on the RP5, where each app
 | 49 | ARMSX2's setup takes the folder reap names | Pick `BIOS/sony_playstation_2` on the BIOS page of its setup. A BIOS appears in `Android/data/com.armsx2/files/bios`, the next `plan` no longer asks, and a game starts. | The instruction is listed once: reap can't see whether it's done. |
 | 50 | WatermelonDS starts with a BIOS of yours | Pick `BIOS/nintendo_ds` where the instruction says, with Use custom BIOS and firmware on, and start a game. The instruction's menu path is right, and `BIOS/nintendo_ds/dsi` can be picked as a DSi profile. With `bios7.bin` renamed `BIOS7.BIN`, the app doesn't take the folder. | The path in its mapping changes, or case stops counting for a folder you pick. |
 | 51 | Where DuckStation takes its BIOS | Find the BIOS setting, and whether it takes a folder or a file. | Its line names the folder and no more. |
+| 52 | RetroArch's two OpenGL ES cores start under Vulkan | With `video_driver = "vulkan"`, start an N64 game (mupen64plus_next) and a Saturn game (yabasanshiro) on a device of each chipset family: each shows its picture. | `display.backend: vulkan` isn't a chipset's default for RetroArch, or those two cores get a driver of their own. |
+| 53 | RetroArch shows the whole multiple the rule names | On the RP5 with `display.integer_scale: true`, start a Game Boy game and measure its picture in a screenshot: 1120x1008, 7x, as `plan` said. RetroArch may be given less than the 1920x1080 the rule goes by, inside the system bars. | The rule goes by the size RetroArch is given, and the model probe stores that. |
 
 ### Results
 
```

`docs/topics/scanning.md`:

````diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index f00e55d..93d5b36 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -352,6 +352,7 @@ binds:
 settings:
   hotkeys.modifier: {route: file, file: retroarch.cfg, key: [input_enable_hotkey_btn], encoder: keycode}
   hotkeys.menu: {route: file, file: retroarch.cfg, key: [input_menu_toggle_btn], encoder: keycode}
+  display.integer_scale: {route: file, file: retroarch.cfg, key: video_scale_integer, encoder: text}
 ```
 
 | field | holds | checked |
@@ -542,7 +543,8 @@ stored file it can't read, saying so.
 A native size is the size a picture is drawn at before anything scales it. For a core it's the frame the core hands
 RetroArch while a game runs, with every option at its default, and the aspect it reports with it. It's the core's, not
 the console's: PokeMini draws 384x256, the console's 96x64 four times, and Mupen64Plus-Next 640x480. For an app it's what
-its resolution setting multiplies: PPSSPP's 480x272, Dolphin's 640x528, Flycast's 640x480. No setting uses one yet.
+its resolution setting multiplies: PPSSPP's 480x272, Dolphin's 640x528, Flycast's 640x480. The rules that work a setting's
+value out go by it ([settings.md](settings.md#values-reap-works-out)).
 
 | field | holds |
 |---|---|
````

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index d5d7d5b..d547bcc 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -27,6 +27,8 @@ settings:                     # every app
              fast_forward: r2, exit: start, show_fps: north}
   controls: {layout: xbox}
   folders:  {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
+  display:  {aspect: original, integer_scale: false, integer_scale_share: 0.93,
+             resolution_target: 1.0, resolution_scale_max: 8}
 apps:
   <app>:
     settings: {controls: {layout: nintendo}}      # settings, for this app only
@@ -54,6 +56,14 @@ systems:
 | `controls.layout` | `xbox`, `nintendo` | which way round the app takes the four face buttons |
 | `folders.roms`, `folders.saves`, `folders.states` | a path on the device, relative to `device.storage` unless it starts with `/`, or `none` | where your games are, and where each app keeps saves and states. With `none`, the folder stays where the app keeps it |
 | `folders.system_files` | a path on the device, relative to `device.storage` unless it starts with `/` | where your system files (BIOS, firmware and disk images) are |
+| `display.aspect` | `original`, `4:3`, `16:9`, `stretch` | the picture's shape. `original` is the one the system gave it |
+| `display.integer_scale` | `true`, `false` | `true` scales in whole steps wherever they nearly fill the screen; `false` fills it. RetroArch only |
+| `display.integer_scale_share` | a number from 0 to 1 | how much of the picture that fills the screen whole steps must reach to be used; 0 uses them always |
+| `display.filter` | `nearest`, `bilinear` | how pixels are smoothed when the picture is scaled |
+| `display.backend` | `opengl`, `vulkan` | what the app draws with |
+| `display.resolution_scale` | a whole number from 1 to 8, or `auto` | how many times its own resolution an app draws at; `auto` fits it to the screen |
+| `display.resolution_target` | a number from 0.5 to 2 | the height `auto` reaches, as a share of the height the picture is shown at. Above 1, the picture is drawn larger and scaled down |
+| `display.resolution_scale_max` | a whole number from 1 to 8 | the most `auto` gives |
 
 `none` is a value, not a removal, so the waterfall's rule that there is no "unset"
 ([configuration.md](configuration.md#merging)) still holds.
@@ -177,6 +187,19 @@ What each app allows is in its stored scan and mapping ([scanning.md](scanning.m
 - **Moving a folder doesn't move what's in it** unless you run `reap apply --move-files`, which moves nothing out of a
   ROM folder it knows: see [Moving files when a folder changes](writing.md#moving-files-when-a-folder-changes).
 
+### Display
+
+- **What each app takes** is in its mapping ([scanning.md](scanning.md#appyaml-the-mapping)). RetroArch takes the shape, whole steps, the
+  filter and the backend; Dolphin the shape, the backend and the scale; PPSSPP the shape (`original` or `stretch`), the
+  filter, the backend and the scale; Flycast the filter, the backend and the scale. A RetroArch core's own resolution is
+  one of its options, which reap doesn't write yet.
+- **`filter`, `backend` and `resolution_scale` have no built-in default:** each app keeps its own until you set one
+  ([A setting with no default](#a-setting-with-no-default)).
+- **`integer_scale: true` and `resolution_scale: auto`** are worked out for each system and each app
+  ([Values reap works out](#values-reap-works-out)). The share, the target and the most are what those go by, so you can
+  set them for one app or one system too.
+- **PPSSPP in portrait** has a layout of its own, which reap doesn't write.
+
 ### An app's data folder
 
 Some apps let you choose where they keep their own data:
@@ -273,7 +296,7 @@ A setting's default sits in `src/reap/data/defaults.yaml`, like every other buil
 Validation, `reap config show` and the settings step all read that list, and none of them names a
 setting in code.
 
-The list is JSON: shipped data like the stored scans, not a file you edit. It holds the 14 settings,
+The list is JSON: shipped data like the stored scans, not a file you edit. It holds the 22 settings,
 one per line, so adding one is one added line and, when it goes last, a comma on the line before it,
 since JSON has no trailing comma:
 
@@ -285,12 +308,12 @@ since JSON has no trailing comma:
 | type | a value is | used by |
 |---|---|---|
 | `button` | one of the 16 positions in [Buttons](#buttons), or `none` | `hotkeys.*` |
-| `enum` | one of the setting's `values`, compared as text (`2` matches `"2"`) | `device.controller_mode`, `controls.layout` |
+| `enum` | one of the setting's `values`, compared as text (`2` matches `"2"`) | `device.controller_mode`, `controls.layout`, `display.aspect`, `display.filter`, `display.backend` |
 | `path` | non-empty text other than `none`, in any case: a path on the device, relative to `device.storage` unless it starts with `/` | `folders.system_files` |
 | `folder` | a path, as for `path`, or `none` | `folders.roms`, `folders.saves`, `folders.states` |
 | `absolute_path` | text starting with `/` | `device.storage` |
-| `bool` | `true` or `false` | no setting yet |
-| `number` | a number from the setting's `min` to its `max`; with `whole`, one written with no decimal point | no setting yet |
+| `bool` | `true` or `false` | `display.integer_scale` |
+| `number` | a number from the setting's `min` to its `max`; with `whole`, one written with no decimal point | `display.integer_scale_share`, `display.resolution_scale`, `display.resolution_target`, `display.resolution_scale_max` |
 
 An entry may hold two more fields:
 
@@ -338,7 +361,7 @@ waterfall has no "unset" ([configuration.md](configuration.md#merging)): choose
 
 ## Adding a setting
 
-A new setting, such as the planned display settings, needs one change in each of the three
+A new setting needs one change in each of the three
 features:
 
 | feature | change | code? |
```

  Set `Updated` in `docs/spec.md`'s Status to the day (`date +%F`).

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 1996 passed 1 skipped.
- [ ] **Step 6: Commit:** `git commit -m "Eight display settings, with lines for RetroArch, Dolphin, PPSSPP and Flycast"`

---

### Task 8: The chipset profiles, and what `config show` says of `auto`

**The profiles are shared with the system-set work.** If `snapdragon-865` or `snapdragon-8-gen-2` is in `profiles.yaml` already,
with a `system_set:` line, add `settings:` and `apps:` to it and leave its line alone. If not, this task makes both. RetroArch's
Vulkan line isn't here: it is Task 10's.

**Files:** Modify `src/reap/data/profiles.yaml`, `src/reap/settings/rules.py`, `src/reap/config/show.py`,
`src/reap/commands/config_show.py`; `docs/topics/defaults.md`, `configuration.md`, `docs/architecture.md`. Test:
`tests/test_settings_display.py`, `test_config_show.py`, and four that run on a known chipset.

**Interfaces:**
- Produces: `answers(resolved, settings, apps) -> dict[tuple[str, ...], str]` in `reap.settings.rules`;
  `render(resolved, secret=frozenset(), answers={})`.

- [ ] **Step 1: Write the failing tests**

`tests/test_config_show.py`:

```diff
diff --git a/tests/test_config_show.py b/tests/test_config_show.py
index e431298..d7140eb 100644
--- a/tests/test_config_show.py
+++ b/tests/test_config_show.py
@@ -1,9 +1,11 @@
 import io
 
+import pytest
+
 from reap import cli
 from reap.config.resolve import Resolved
 from reap.config.show import render
-from tests.fakes import FakeAdb, FakeDevice
+from tests.fakes import FakeAdb, FakeDevice, device_props
 from tests.test_appdata import NOVA_CONTROLLER, NOVA_SCREEN
 
 
@@ -78,3 +80,22 @@ def test_config_show_lists_controller_as_one_row():
 def test_config_show_lists_the_screens_as_one_row():
     resolved = Resolved(values={"screen": NOVA_SCREEN}, sources={("screen",): 'built-in model profile "rp-nova"'}, family=None, layers=())
     assert render(resolved) == 'screen  Retroid Pocket Nova: Built-in Screen 1280x960, Screen-2 1240x1080  built-in model profile "rp-nova"'
+
+
+RP5 = {"ro.product.model": "Retroid Pocket 5", "ro.product.manufacturer": "Moorechip", "ro.soc.model": "SM8250"}  # its screen is stored
+
+
+@pytest.mark.parametrize("props, dolphins, shared", [
+    (RP5, "auto (1)", "auto (ppsspp 2)"), ({}, "auto", "auto"),  # a model whose screen reap hasn't read
+])
+def test_config_show_says_what_auto_comes_to_for_each_wanted_app(tmp_path, props, dolphins, shared):
+    enabled = ("nintendo_gamecube", "sony_playstation_portable", "nintendo_ds", "nintendo_snes")
+    systems = "systems: {" + ", ".join(f"{system}: {{enabled: true}}" for system in enabled) + "}\n"
+    (tmp_path / "config.yaml").write_text(
+        systems + "settings: {display: {integer_scale: true}}\napps: {dolphin: {settings: {display: {resolution_scale: auto}}}}\n", encoding="utf-8")
+    out = io.StringIO()
+    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice(props=device_props(**props))]), out=out) == 0
+    rows = {line.split()[0]: line for line in out.getvalue().splitlines()}
+    assert rows["apps.dolphin.settings.display.resolution_scale"].split("scale", 1)[1].split("  config.yaml")[0].strip() == dolphins
+    assert rows["settings.display.resolution_scale"].split("scale", 1)[1].split("  built-in")[0].strip() == shared
+    assert rows["settings.display.integer_scale"].split()[1:3] == ["true", "config.yaml"]  # its answer is each system's
```

`tests/test_devices_command.py`:

```diff
diff --git a/tests/test_devices_command.py b/tests/test_devices_command.py
index 79ae4ef..7ec8762 100644
--- a/tests/test_devices_command.py
+++ b/tests/test_devices_command.py
@@ -128,7 +128,7 @@ def test_devices_command_lists_facts_and_matches(tmp_path):
     assert "S1  (T1)" in text
     assert "SM8550 -> snapdragon_8_gen_2" in text
     assert "codename thor" in text
-    assert "profiles   built-in: none; config.yaml: mine" in text
+    assert "profiles   built-in: snapdragon-8-gen-2; config.yaml: mine" in text
 
 
 def test_devices_lists_unknown_family(tmp_path):
```

`tests/test_settings_display.py`:

```diff
diff --git a/tests/test_settings_display.py b/tests/test_settings_display.py
index a57ebb0..1a40c9a 100644
--- a/tests/test_settings_display.py
+++ b/tests/test_settings_display.py
@@ -55,6 +55,20 @@ def test_auto_reaches_the_pictures_own_height_on_a_chipset_reap_doesnt_know():
     assert display("flycast", resolution_scale=5, resolution_scale_max=2)[0]["rend.Resolution"] == "2400"  # yours, as written
 
 
+@pytest.mark.parametrize("soc, screen, scales", [
+    ("SM8250", (1920, 1080), {"dolphin": "1", "ppsspp": "2", "flycast": "960"}),  # each at its ceiling
+    ("QCS8550", (1280, 960), {"dolphin": "3", "ppsspp": "4", "flycast": "1440"}),  # PPSSPP's picture is 725 lines there
+])
+def test_a_known_chipset_fits_each_apps_scale_to_the_screen_under_its_ceiling(soc, screen, scales):
+    held = Screen("Built-in Screen", screen, screen, (60,))
+    got = {app: display(app, soc=soc, screen=held)[0] for app in scales}
+    assert {app: changes.get("InternalResolution", changes.get("rend.Resolution")) for app, changes in got.items()} == scales
+
+
+def test_your_ceiling_for_every_app_beats_a_chipsets_for_one():
+    assert display("dolphin", soc="SM8250", resolution_scale_max=3)[0]["InternalResolution"] == "2"  # two reach 0.95 of 1080
+
+
 SYSTEMS = ("nintendo_game_boy", "nintendo_snes", "nintendo_pokemon_mini", "sega_saturn")
 WHOLE = "settings: {display: {integer_scale: true}}\nsystems: {%s}\n" % ", ".join(f"{system}: {{enabled: true}}" for system in SYSTEMS)
 
```

`tests/test_settings_flycast.py`:

```diff
diff --git a/tests/test_settings_flycast.py b/tests/test_settings_flycast.py
index fe44151..64c530e 100644
--- a/tests/test_settings_flycast.py
+++ b/tests/test_settings_flycast.py
@@ -72,8 +72,9 @@ def on(tmp_path, props=RP5, settings="", pads=(XBOX,), data=DEFAULT):
 
 
 def wanted(plan):
-    """What the plan would write: {action: its inputs}."""
-    return {line.split("pad_map")[1].split()[0]: line.rpartition(" -> ")[2].strip("'") for line in set_lines(plan)}
+    """What the plan would write to the pad's file: {action: its inputs}."""
+    lines = [line for line in set_lines(plan) if "pad_map" in line]
+    return {line.split("pad_map")[1].split()[0]: line.rpartition(" -> ")[2].strip("'") for line in lines}
 
 
 def written(b, name=XBOX):
@@ -140,5 +141,5 @@ def test_a_hotkey_left_out_is_unbound_not_left_as_it_was(tmp_path):
 def test_a_model_without_controller_facts_gets_notes(tmp_path, settings):
     b = on(tmp_path, props=OTHER, settings=settings)
     plan = b.step.plan(b.run, b.earlier)
-    assert set_lines(plan) == [] and plan.problems == []
+    assert wanted(plan) == {} and plan.problems == []
     assert any("no controller facts for this model" in note for note in plan.notes)
```

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 2374c8f..778c0e9 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -55,6 +55,7 @@ CFG_PATH = f"{STORAGE}/Android/data/{RETROARCH}/files/retroarch.cfg"
 CFG = TASK_1_CFG.replace(b'input_enable_hotkey_btn = "109"\n', b"")  # the modifier absent: 13 keys to write
 assert CFG != TASK_1_CFG
 CFG += b'aspect_ratio_index = "22"\n'  # RetroArch writes every key it has: display.aspect's default is its own
+PPSSPP_INI = b"[General]\nFirstRun = False\n[Graphics]\nInternalResolution = 4\n"  # the scale a Nova's screen and chipset give
 SNES = "systems: {nintendo_snes: {enabled: true}}\n"
 NO_FOLDERS = "settings: {folders: {roms: none, saves: none, states: none}}\n"
 
@@ -406,7 +407,7 @@ def with_ppsspp(nova, tmp_path):
     install(nova.dev, PPSSPP, 37, "v2.0.2", uid=10123)
     nova.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulators%2FPPSSPP [user 0]}}\n"
     system = f"{EMULATORS_PPSSPP}/PSP/SYSTEM"
-    nova.dev.remote_files[f"{system}/ppsspp.ini"] = b"[General]\nFirstRun = False\n"
+    nova.dev.remote_files[f"{system}/ppsspp.ini"] = PPSSPP_INI
     nova.dev.remote_files[f"{system}/controls.ini"] = b"[ControlMapping]\nCross = 10-97\n"
     ppsspp = planned(tmp_path / "psp", "ppsspp", PPSSPP, target_sdk=37, permissions=())
     config = SNES + "apps: {ppsspp: {data_folder: Emulators/PPSSPP}}\n"
@@ -729,7 +730,7 @@ def test_ppsspp_with_no_memstick_lists_the_pick_and_defers_its_keys(tmp_path):
 def test_a_file_waiting_for_a_first_run_that_needs_you_closes_nothing(tmp_path):
     b = ppsspp_bench(tmp_path)  # the memstick picked, but PPSSPP hasn't written controls.ini yet
     b.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulators%2FPPSSPP [user 0]}}\n"
-    b.dev.remote_files[f"{EMULATORS_PPSSPP}/PSP/SYSTEM/ppsspp.ini"] = b"[General]\nFirstRun = False\n"
+    b.dev.remote_files[f"{EMULATORS_PPSSPP}/PSP/SYSTEM/ppsspp.ini"] = PPSSPP_INI
     plan = b.step.plan(b.run, b.earlier)
     assert len(set_lines(plan)) == 9 and plan.changes
     assert not any(l.startswith("  warning ") for l in plan.lines)  # apply won't close PPSSPP
@@ -758,7 +759,7 @@ def test_ppsspp_with_its_memstick_picked_writes_controls_ini(tmp_path):
     b = ppsspp_bench(tmp_path)
     b.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulators%2FPPSSPP [user 0]}}\n"
     system = f"{EMULATORS_PPSSPP}/PSP/SYSTEM"
-    b.dev.remote_files[f"{system}/ppsspp.ini"] = b"[General]\nFirstRun = False\n"
+    b.dev.remote_files[f"{system}/ppsspp.ini"] = PPSSPP_INI
     b.dev.remote_files[f"{system}/controls.ini"] = b"[ControlMapping]\nCross = 10-97\nSave State = 10-109:10-103\n"
     plan = b.step.plan(b.run, b.earlier)
     assert [key_of(l) for l in set_lines(plan)] == [f"ControlMapping/{name}" for name in (
@@ -1039,7 +1040,7 @@ def test_a_memstick_that_holds_other_folders_is_never_moved_from(tmp_path):
     emulation = f"{STORAGE}/Emulation"
     dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulation [user 0]}}\n"
     dev.remote_files.update({
-        f"{emulation}/PSP/SYSTEM/ppsspp.ini": b"[General]\nFirstRun = False\n",
+        f"{emulation}/PSP/SYSTEM/ppsspp.ini": PPSSPP_INI,
         f"{emulation}/PSP/SYSTEM/controls.ini": b"[ControlMapping]\nCross = 10-97\n",
         f"{emulation}/roms/snes/a.sfc": b"rom", f"{emulation}/ES-DE/settings/es_settings.xml": ES,
     })
```

`tests/test_settings_system_files_run.py`:

```diff
diff --git a/tests/test_settings_system_files_run.py b/tests/test_settings_system_files_run.py
index fb57086..d89bc73 100644
--- a/tests/test_settings_system_files_run.py
+++ b/tests/test_settings_system_files_run.py
@@ -2,8 +2,6 @@
 Dolphin and Flycast, which reap copies to, ARMSX2, which asks for a BIOS itself, and WatermelonDS, whose folder you pick. The
 whole of what `plan`, `apply` and a second `plan` say of them. Each rule has its own tests in test_settings_system_files.py."""
 
-from collections import Counter
-
 from reap.appdata import Apps
 from reap.run import Outcome
 from tests.test_settings_dolphin import GFX, PADS, RP5
@@ -99,8 +97,7 @@ def test_a_copy_a_pick_and_an_ask_in_one_run(tmp_path):
     assert said(outcome.message.replace(": ", " ", 1) for outcome in asked) == [
         *PICKS["armsx2"], PS2, *PICKS["dolphin"], *PICKS["flycast"], *PICKS["watermelonds"], SAVES,
         "watermelonds set watermelonds's save_state_location to ~/Save States in the app", DS]
-    wrote = Counter(outcome.message.split(":")[0] for outcome in outcomes if ": wrote " in outcome.message)
-    assert wrote == Counter(["retroarch", "dolphin", "flycast"])
+    assert {outcome.message.split(":")[0] for outcome in outcomes if ": wrote " in outcome.message} == {"retroarch", "dolphin", "flycast"}
     assert [outcome for outcome in outcomes if ": copied " in outcome.message] == [
         Outcome(True, f"{app}: copied {n} from {BIOS}/{yours} to {theirs}") for app, each in COPIES.items() for n, yours, theirs in each]
     files = b.dev.remote_files
@@ -108,7 +105,7 @@ def test_a_copy_a_pick_and_an_ask_in_one_run(tmp_path):
     assert new == {
         f"{SYSTEM}/bios_CD_E.bin": 128 * KIB, f"{SYSTEM}/bios_CD_U.bin": 128 * KIB, f"{SYSTEM}/jp/sega_101.bin": 512 * KIB,
         f"{SYSTEM}/fbneo/neogeo.zip": 5, f"{GC}/USA/IPL.bin": 2 * MIB, f"{FLYCAST}/dc_boot.bin": 2 * MIB}
-    assert all(files[path] == data for path, data in before.items() if path not in (CFG_PATH, PADS, pad_file()))
+    assert all(files[path] == data for path, data in before.items() if path not in (CFG_PATH, PADS, GFX, f"{HOME}/emu.cfg", pad_file()))
 
     again = b.step.plan(b.run, b.earlier)  # what is left is yours to do, and reap can see it isn't done
     assert about_files(again) == ([
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_settings_display.py tests/test_config_show.py`. Expected: the tests on a
  known chipset and on `config show` fail: no profile sets a scale.

- [ ] **Step 3: Add the profiles and the answers**

`src/reap/commands/config_show.py`:

```diff
diff --git a/src/reap/commands/config_show.py b/src/reap/commands/config_show.py
index 5350866..e123617 100644
--- a/src/reap/commands/config_show.py
+++ b/src/reap/commands/config_show.py
@@ -6,6 +6,7 @@ from reap.commands.common import add_device_options, load_configs, select
 from reap.config.resolve import resolve
 from reap.config.settings import secret_paths
 from reap.config.show import render
+from reap.settings.rules import answers
 
 
 def add_parser(sub) -> None:
@@ -25,5 +26,6 @@ def run(ctx, args) -> int:
             "no chipset tier applies",
             file=ctx.err,
         )
-    print(render(resolved, secret_paths(resolved.values, builtin.apps)), file=ctx.out)
+    worked_out = answers(resolved, builtin.settings, builtin.apps)
+    print(render(resolved, secret_paths(resolved.values, builtin.apps), worked_out), file=ctx.out)
     return 0
```

`src/reap/config/show.py`:

```diff
diff --git a/src/reap/config/show.py b/src/reap/config/show.py
index 2ee1a3c..23bf386 100644
--- a/src/reap/config/show.py
+++ b/src/reap/config/show.py
@@ -2,6 +2,8 @@
 
 from __future__ import annotations
 
+from collections.abc import Mapping
+from types import MappingProxyType
 from typing import Any, Iterator
 
 from reap.config.resolve import Resolved
@@ -52,10 +54,14 @@ def _unused(path: tuple[str, ...], values: dict) -> bool:
     return False
 
 
-def render(resolved: Resolved, secret: set[tuple[str, ...]] | frozenset[tuple[str, ...]] = frozenset()) -> str:
+def render(
+    resolved: Resolved,
+    secret: set[tuple[str, ...]] | frozenset[tuple[str, ...]] = frozenset(),
+    answers: Mapping[tuple[str, ...], str] = MappingProxyType({}),
+) -> str:
     """One row per leaf, and one for each block of a model's facts: its path, its value, and the tier that set it. A path in
     `secret` (a raw key the stored scan marks secret: reap.config.settings.secret_paths) shows (secret) in place of
-    its value."""
+    its value. `answers` is what a value reap works out comes to (reap.settings.rules.answers), shown after it."""
     rows = []
     for path, value in _leaves(resolved.values):
         if path in secret:
@@ -64,6 +70,7 @@ def render(resolved: Resolved, secret: set[tuple[str, ...]] | frozenset[tuple[st
             text = MODEL_ROWS[path](value)
         else:
             text = _text(value) + (" (unused)" if _unused(path, resolved.values) else "")
+            text += f" ({answers[path]})" if path in answers else ""
         rows.append((".".join(path), text, resolved.sources.get(path, "")))
     key_width = max((len(r[0]) for r in rows if len(r[0]) <= KEY_WIDTH_MAX), default=0)
     value_width = max((len(r[1]) for r in rows if len(r[1]) <= VALUE_WIDTH_MAX), default=0)
```

`src/reap/data/profiles.yaml`:

```diff
diff --git a/src/reap/data/profiles.yaml b/src/reap/data/profiles.yaml
index 22e2ab3..2ba1a7f 100644
--- a/src/reap/data/profiles.yaml
+++ b/src/reap/data/profiles.yaml
@@ -2,6 +2,20 @@
 # docs/topics/defaults.md#model-profiles describes them. The model strings were read from the devices
 # by device check 1 (docs/topics/devices.md#open-checks).
 profiles:
+  # The scale ceilings and targets are the user's and unmeasured: ARMSX2 and hakuX have the hardest consoles to draw.
+  - name: snapdragon-865
+    match: {chipset: snapdragon_865}
+    settings: {display: {resolution_scale: auto, resolution_target: 0.95, resolution_scale_max: 2}}
+    apps:
+      dolphin: {settings: {display: {resolution_scale_max: 1}}}
+      armsx2: {settings: {display: {resolution_scale_max: 1}}}
+      hakux: {settings: {display: {resolution_scale_max: 1}}}
+  - name: snapdragon-8-gen-2
+    match: {chipset: snapdragon_8_gen_2}
+    settings: {display: {resolution_scale: auto, resolution_target: 1.5, resolution_scale_max: 4}}
+    apps:
+      armsx2: {settings: {display: {resolution_scale_max: 2}}}
+      hakux: {settings: {display: {resolution_scale_max: 2}}}
   - name: thor
     match: {model: "AYN Thor"}
   - name: rp5
```

`src/reap/settings/rules.py`:

```diff
diff --git a/src/reap/settings/rules.py b/src/reap/settings/rules.py
index ea24ede..500deef 100644
--- a/src/reap/settings/rules.py
+++ b/src/reap/settings/rules.py
@@ -9,7 +9,10 @@ from collections.abc import Callable
 from dataclasses import dataclass
 from typing import Any
 
-from reap.appdata import Native, Screen, StoredScan, screen_from
+from reap.appdata import Apps, Native, Screen, Setting, StoredScan, screen_from
+from reap.config.resolve import Resolved
+from reap.config.settings import effective
+from reap.install.wanted import wanted_keys
 
 _SHAPES = {"4:3": 4 / 3, "16:9": 16 / 9}  # display.aspect's fixed ones; `original` is the picture's own
 
@@ -81,3 +84,27 @@ HANDLERS: dict[str, Callable[[Fit, dict[str, Any]], Derived]] = {"integer_fit":
 def work_out(rule: str, fit: Fit, values: dict[str, Any]) -> Derived:
     """The rule's answer for the settings' `values` in effect, by name. Nothing where the screen hasn't been read."""
     return HANDLERS[rule](fit, values) if fit.screen is not None else Derived(None)
+
+
+def answers(resolved: Resolved, settings: dict[str, Setting], apps: Apps) -> dict[tuple[str, ...], str]:
+    """What each derived value comes to for the wanted apps that take it, for `reap config show`, by the path of the value it
+    is written as: `3` for one app's own, `dolphin 1, flycast 2` for one several apps share. A rule's answer for each system
+    isn't in it, nor one for an app with no size to go by."""
+    screen = screen_of(resolved.values)
+    got: dict[tuple[str, ...], list[tuple[str, str]]] = {}
+    for app in wanted_keys(resolved.values):
+        mapping, stored = apps.mapping(app), apps.stored(app)
+        if mapping is None or stored is None or stored.facts.native is None:
+            continue
+        effects = effective(resolved, settings, app=app)
+        values = {name: each.value for name, each in effects.items()}
+        for name in [name for name in mapping.settings if name in effects]:
+            rule = settings[name].rule_for(values[name])
+            if rule is None or (answer := work_out(rule, app_fit(screen, stored), values).value) is None:
+                continue
+            level = ("settings",) if effects[name].where == "settings" else ("apps", app, "settings")
+            got.setdefault((*level, *name.split(".")), []).append((app, str(answer)))
+    return {
+        path: ", ".join(f"{app} {value}" for app, value in each) if path[0] == "settings" else each[0][1]
+        for path, each in got.items()
+    }
```

- [ ] **Step 4: Say so in the docs**

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 31798dc..3696eaf 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -80,7 +80,7 @@ pack release ──────fetch──────────────
 | `config/validate.py` | checks on each tier and on the resolved config | [configuration.md](topics/configuration.md#validation) |
 | `config/merge.py`, `config/match.py`, `config/resolve.py` | the seven tiers and where each value came from (`Resolved`), with the paths your own tiers set (`yours`) | [configuration.md](topics/configuration.md#the-waterfall) |
 | `config/settings.py` | `effective`, the value each setting takes (`InEffect`: the value, where it's from, and whether it's yours): the overrides' precedence, yours before a built-in one; `secret_paths` for `config show` | [settings.md](topics/settings.md#overrides-for-one-app-core-or-system) |
-| `config/show.py` | the text of `reap config show` | [configuration.md](topics/configuration.md#reap-config-show) |
+| `config/show.py` | the text of `reap config show`, given the secret paths and what the rules come to | [configuration.md](topics/configuration.md#reap-config-show) |
 | `data/defaults.yaml`, `data/profiles.yaml` | the built-in data | [defaults.md](topics/defaults.md) |
 | `data/settings.json` | the settings list: each setting's value type and allowed values | [settings.md](topics/settings.md#how-a-setting-is-defined) |
 | `data/apps/<app>.scan.json`, `data/apps/<app>.yaml` | each app's stored scan (generated by `reap-scan apps accept`) and its mapping | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
@@ -113,7 +113,7 @@ pack release ──────fetch──────────────
 | `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
 | `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`, `flycast_binding`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
 | `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a path of yours on the device, and `your_folder`, a `folders.*` value there, or None for `none`; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/rules.py` | the rules that work a derived value out, one handler per `RULES` name in `HANDLERS` (`integer_fit`, `resolution_fit`): `work_out` gives a `Derived` (the plain value and why) from a `Fit` (the screen, the native size, and why that isn't known where it should be) and the values in effect; `screen_of` and `app_fit` give a device's screen and an app's `Fit` | [settings.md](topics/settings.md#values-reap-works-out) |
+| `settings/rules.py` | the rules that work a derived value out, one handler per `RULES` name in `HANDLERS` (`integer_fit`, `resolution_fit`): `work_out` gives a `Derived` (the plain value and why) from a `Fit` (the screen, the native size, and why that isn't known where it should be) and the values in effect; `screen_of` and `app_fit` give a device's screen and an app's `Fit`; `answers` is what each app's rules come to, for `config show` | [settings.md](topics/settings.md#values-reap-works-out) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `is_default`, whether the app uses a folder for a place by itself; `_picked`, the folders the app holds by a pick reap can read, and `holds_instead`, those of them reap knows by name and the app isn't asked for; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `picker_refuses`, the note for a folder Android's picker won't grant; `volume_of`, `is_volume_root`; `_plain`, a folder as reap writes it, and `_alike`, as reap compares it, equal for any of its names | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving`, `system_files` and `copying` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
```

`docs/topics/configuration.md`:

````diff
diff --git a/docs/topics/configuration.md b/docs/topics/configuration.md
index 62b3fa9..80bba98 100644
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -174,6 +174,11 @@ systems.nintendo_ds.emulator       watermelonds   built-in defaults
 A model's facts are one row for each block: `controller` shows the model probed and its arrangements, `screen` the
 model and each screen's size as held.
 
+Beside a `display.resolution_scale` of `auto` is what it comes to on this device
+([settings.md](settings.md#values-reap-works-out)): `auto (dolphin 1, flycast 2)` where several wanted apps share the value,
+`auto (3)` for one app's own. What `display.integer_scale` gives each system isn't shown: `reap plan` says it beside each file
+it changes.
+
 A raw key that the app's stored scan marks `secret` shows `(secret)` instead of its value
 ([settings.md](settings.md#an-apps-own-keys)).
 
@@ -230,7 +235,7 @@ systems:
   nintendo_ds:     {enabled: false, emulator: watermelonds}
   nintendo_switch: {enabled: false, emulator: eden}
   nintendo_3ds:    {enabled: false, emulator: azahar}
-# tier 2: no built-in chipset profiles in revision 1
+# tier 2, built-in chipset profile "snapdragon-8-gen-2": the apps' resolution scale (defaults.md, Chipset profiles)
 # tier 3, built-in model profile "thor": no settings, only its model's facts (data/models/thor.json); it marks the Thor as a target model
 ```
 
````

`docs/topics/defaults.md`:

```diff
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index 5180cb8..da12daa 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -4,7 +4,7 @@ This is the data reap ships with. It forms tiers 1–3 of the waterfall
 ([configuration.md](configuration.md#the-waterfall)). Any of it can be overridden in `config.yaml`.
 
 The source of truth is `src/reap/data/defaults.yaml` (systems, apps, cores, settings, chipset
-families), `src/reap/data/profiles.yaml` (model profiles) and `src/reap/data/models/<profile>.json` (each
+families), `src/reap/data/profiles.yaml` (chipset and model profiles) and `src/reap/data/models/<profile>.json` (each
 model profile's controller and screen facts). The tables below describe that data; if they disagree, the data
 files win. Fix the table.
 
@@ -255,5 +255,16 @@ isn't attached. Their fields are in [scanning.md](scanning.md#the-facts).
 - **A models file edited by hand** is refused until `accept` writes it again, as a stored scan is.
 - **A `controller:` or `screen:` written into `profiles.yaml`** beside a models file is refused.
 
-There are no built-in chipset profiles in revision 1. No difference between chipsets affects
-installation yet. Later revisions (resolution caps, shader weight) add them.
+## Chipset profiles
+
+What a chip can draw is a matter of the chip, so these set each app's resolution scale:
+
+| profile | match | `display.resolution_scale` | `display.resolution_target` | `display.resolution_scale_max` |
+|---|---|---|---|---|
+| snapdragon-865 | `snapdragon_865` | `auto` | `0.95` | `2`; `1` for Dolphin, ARMSX2 and hakuX |
+| snapdragon-8-gen-2 | `snapdragon_8_gen_2` | `auto` | `1.5` | `4`; `2` for ARMSX2 and hakuX |
+
+- **The targets and ceilings are the user's choice, and unmeasured:** no check says that a chip keeps up at them.
+- **ARMSX2's and hakuX's ceilings** wait for their by-hand lines.
+- **On a chipset in neither family,** no app's scale is set. `display.resolution_scale: auto` in your config then reaches the
+  height the picture is shown at, up to 8.
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: 2001 passed 1 skipped.
- [ ] **Step 6: Commit:** `git commit -m "Built-in profiles for the two chipsets fit each app's resolution to the screen, and config show says what auto comes to"`
- [ ] **Step 7: Take the closed lines out of `tasks/backlog.md`:** those marked `→ display plan 4` on the `no screen facts` note
  (Task 5), on Pokémon Mini's one file (Task 6), on a pair of core and system with no entry (Task 6) and on hakuX's ceiling (R13);
  and `display design revision → display plans 2 to 4`. The lines on device checks, on Dolphin's 528 lines and the Wii's shape,
  on Mesen-S and on the five stored sizes stay. Commit: `git commit -m "backlog: what display plan 4 closed"`

**The part that stands alone ends here.** The branch can be reviewed and merged.

---

### Task 9: Whole-number scaling on by default — WAITS ON DEVICE CHECKS 16 AND 17

**Don't start this without the user's word that both passed.** 17: RetroArch reads an override where reap puts it. 16: it can save
over one reap made. If 17 fails, this task isn't done. If only 16 fails, ask the user: the design's answer is a line in `plan`
saying that an override reap made can't be changed from RetroArch's menu, which this plan doesn't build.

With this, a near-empty config makes RetroArch an override file for each enabled system whole steps nearly fill the screen for. On
an RP5 with every system on that is seven, found by running the finished code: the two Game Boys, the Game Gear, the Lynx, the two
Neo Geo Pockets and Pokémon Mini, as the design worked out by hand.

**Files:** Modify `src/reap/data/defaults.yaml`; `docs/topics/settings.md`, `defaults.md`. Test: `tests/test_settings_display.py`.

- [ ] **Step 1: Write the failing test**

`tests/test_settings_display.py`:

```diff
diff --git a/tests/test_settings_display.py b/tests/test_settings_display.py
index 1a40c9a..86a1d07 100644
--- a/tests/test_settings_display.py
+++ b/tests/test_settings_display.py
@@ -95,6 +95,15 @@ def test_whole_steps_go_to_the_systems_they_fit_each_with_why(tmp_path):
     assert set_lines(b.step.plan(b.run, b.earlier)) == []
 
 
+def test_a_near_empty_config_scales_in_whole_steps_where_they_fit(tmp_path):
+    near_empty = WHOLE.partition("\n")[2]
+    assert "display" not in near_empty
+    b = on_a_wide_screen(tmp_path, near_empty)
+    plan = b.step.plan(b.run, b.earlier)
+    assert [file for file, _why in whole(plan)] == ["Gambatte/gb.cfg", "PokeMini/PokeMini.cfg"]
+    assert not any("display." in note for note in plan.notes)
+
+
 def test_a_systems_own_values_decide_its_steps(tmp_path):
     config = WHOLE.replace("nintendo_snes: {enabled: true}", "nintendo_snes: {enabled: true, settings: {display: {integer_scale_share: 0.8}}}")
     config = config.replace("nintendo_game_boy: {enabled: true}", "nintendo_game_boy: {enabled: true, settings: {display: {integer_scale: false}}}")
```

- [ ] **Step 2: Run it:** `uv run pytest -q tests/test_settings_display.py`. Expected: 1 failed, with no file listed.
- [ ] **Step 3: Change the default**

`src/reap/data/defaults.yaml`:

```diff
diff --git a/src/reap/data/defaults.yaml b/src/reap/data/defaults.yaml
index f513b3b..93422b2 100644
--- a/src/reap/data/defaults.yaml
+++ b/src/reap/data/defaults.yaml
@@ -22,9 +22,8 @@ settings:
   hotkeys: {modifier: select, menu: west, save_state: r1, load_state: l1, fast_forward: r2, exit: start, show_fps: north}
   controls: {layout: xbox}
   folders: {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
-  # integer_scale: false until device checks 16 and 17 pass (docs/topics/devices.md#open-checks); filter, backend and
-  # resolution_scale have no default, so each app keeps its own
-  display: {aspect: original, integer_scale: false, integer_scale_share: 0.93, resolution_target: 1.0, resolution_scale_max: 8}
+  # filter, backend and resolution_scale have no default, so each app keeps its own
+  display: {aspect: original, integer_scale: true, integer_scale_share: 0.93, resolution_target: 1.0, resolution_scale_max: 8}
 
 chipsets:
   snapdragon_865:
```

- [ ] **Step 4: Say so in the docs,** and record both checks under "Results" in `docs/topics/devices.md`, with the device and the date

`docs/topics/defaults.md`:

```diff
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index da12daa..19d6bb3 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -209,7 +209,7 @@ these on every app that can take them.
 | `settings.folders.saves` | `Save Files` |
 | `settings.folders.states` | `Save States` |
 | `settings.display.aspect` | `original` |
-| `settings.display.integer_scale` | `false` |
+| `settings.display.integer_scale` | `true` |
 | `settings.display.integer_scale_share` | `0.93` |
 | `settings.display.resolution_target` | `1.0` |
 | `settings.display.resolution_scale_max` | `8` |
@@ -222,8 +222,8 @@ these on every app that can take them.
   unless you set one ([settings.md](settings.md#an-apps-data-folder)).
 - **No default** for `display.filter`, `display.backend` and `display.resolution_scale`: each app keeps its own
   ([settings.md](settings.md#a-setting-with-no-default)).
-- **`display.integer_scale` is `false`** until RetroArch is seen to read an override reap makes, and to save over it
-  (open checks 16 and 17 in [devices.md](devices.md#open-checks)).
+- **`display.integer_scale` is `true`,** so with a near-empty config reap makes RetroArch an override file for each enabled
+  system that whole steps nearly fill the screen for ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)).
 - **The share, 0.93,** is the user's choice. On a 16:9 screen it turns whole steps on for the Game Boy (7x, 93.3%) and not
   for the SNES (4x, 83.0%). A model's profile may set another.
 
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index d547bcc..8f24294 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -27,7 +27,7 @@ settings:                     # every app
              fast_forward: r2, exit: start, show_fps: north}
   controls: {layout: xbox}
   folders:  {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
-  display:  {aspect: original, integer_scale: false, integer_scale_share: 0.93,
+  display:  {aspect: original, integer_scale: true, integer_scale_share: 0.93,
              resolution_target: 1.0, resolution_scale_max: 8}
 apps:
   <app>:
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: one more than before.
- [ ] **Step 6: Commit:** `git commit -m "Whole-number scaling is on by default"`

---

### Task 10: Vulkan for RetroArch — WAITS ON DEVICE CHECK 52 (THE DESIGN'S CHECK A)

**Don't start this without the user's word that it passed, for each chipset family:** an N64 game and a Saturn game show their
picture with `video_driver = "vulkan"`. If it passed on one family only, add that profile's line alone, and keep to it in the test.
If it failed, stop and ask the user, as the design says.

**Files:** Modify `src/reap/data/profiles.yaml`; `docs/topics/defaults.md`. Test: `tests/test_settings_display.py`,
`test_settings_step.py`, whose made-up `retroarch.cfg` takes the profile's driver.

- [ ] **Step 1: Write the failing test**

`tests/test_settings_display.py`:

```diff
diff --git a/tests/test_settings_display.py b/tests/test_settings_display.py
index 86a1d07..06d53fa 100644
--- a/tests/test_settings_display.py
+++ b/tests/test_settings_display.py
@@ -65,6 +65,13 @@ def test_a_known_chipset_fits_each_apps_scale_to_the_screen_under_its_ceiling(so
     assert {app: changes.get("InternalResolution", changes.get("rend.Resolution")) for app, changes in got.items()} == scales
 
 
+def test_retroarch_draws_with_vulkan_on_a_known_chipset_unless_you_say_otherwise():
+    for soc in ("SM8250", "QCS8550"):
+        assert display("retroarch", soc=soc)[0]["video_driver"] == "vulkan"
+        assert display("retroarch", soc=soc, backend="opengl")[0]["video_driver"] == "gl"  # yours for every app, over its for one
+    assert "GFXBackend" not in display("dolphin", soc="SM8250")[0] and "video_driver" not in display("retroarch")[0]
+
+
 def test_your_ceiling_for_every_app_beats_a_chipsets_for_one():
     assert display("dolphin", soc="SM8250", resolution_scale_max=3)[0]["InternalResolution"] == "2"  # two reach 0.95 of 1080
 
```

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 778c0e9..5bc656e 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -54,6 +54,7 @@ RETROARCH = "com.retroarch.aarch64"
 CFG_PATH = f"{STORAGE}/Android/data/{RETROARCH}/files/retroarch.cfg"
 CFG = TASK_1_CFG.replace(b'input_enable_hotkey_btn = "109"\n', b"")  # the modifier absent: 13 keys to write
 assert CFG != TASK_1_CFG
+CFG = CFG.replace(b'video_driver = "gl"', b'video_driver = "vulkan"')  # as the chipset's profile has it
 CFG += b'aspect_ratio_index = "22"\n'  # RetroArch writes every key it has: display.aspect's default is its own
 PPSSPP_INI = b"[General]\nFirstRun = False\n[Graphics]\nInternalResolution = 4\n"  # the scale a Nova's screen and chipset give
 SNES = "systems: {nintendo_snes: {enabled: true}}\n"
@@ -476,7 +477,7 @@ def test_a_read_back_that_differs_fails_the_file(nova):
 def test_a_read_back_whose_other_bytes_differ_fails_the_file(nova):
     def cp(command):  # the copy lands, but a line reap doesn't manage comes back changed
         _cp, tmp, path = shlex.split(command)
-        nova.dev.remote_files[path] = nova.dev.remote_files[tmp].replace(b'video_driver = "gl"', b'video_driver = "vulkan"')
+        nova.dev.remote_files[path] = nova.dev.remote_files[tmp].replace(b"# comment", b"# another")
         return ""
 
     nova.dev.on("cp ", cp)
@@ -502,11 +503,11 @@ def test_an_app_installed_this_run_is_planned_from_its_apk_and_launched_once(tmp
     waits = []
     monkeypatch.setattr(step_module, "sleep", waits.append)
     b, plan = installed_this_run(tmp_path / "launched", first_run_writes=True)
-    assert len(set_lines(plan)) == 15 and all(" (absent) -> " in l for l in set_lines(plan))  # and two at their defaults
+    assert len(set_lines(plan)) == 16 and all(" (absent) -> " in l for l in set_lines(plan))  # and three display keys
     assert any("savefile_directory" in l for l in set_lines(plan))  # predicted from the APK: legacy storage, granted
     assert "retroarch: its files appear on its first run; apply opens it once and closes it" in plan.notes
     outcomes = b.step.apply(b.run, plan, b.earlier)
-    assert outcomes[-1] == Outcome(True, "retroarch: wrote 15 keys in retroarch.cfg")
+    assert outcomes[-1] == Outcome(True, "retroarch: wrote 16 keys in retroarch.cfg")
     assert [c for c in b.dev.commands if c.startswith("monkey -p ")] == ["monkey -p com.retroarch.aarch64 -c android.intent.category.LAUNCHER 1"]
     assert b.dev.commands.count("am force-stop com.retroarch.aarch64") == 1 and waits == [CLOSE_WAIT]
     waits.clear()
@@ -522,7 +523,7 @@ def test_a_file_an_app_writes_only_as_it_closes_is_found_after_the_wait(tmp_path
     monkeypatch.setattr(step_module, "sleep", waits.append)
     b, plan = installed_this_run(tmp_path, first_run_writes=False)
     b.dev.on(f"am force-stop {RETROARCH}", lambda command: b.dev.remote_files.update({CFG_PATH: CFG}) or "")
-    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(True, "retroarch: wrote 15 keys in retroarch.cfg")
+    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(True, "retroarch: wrote 16 keys in retroarch.cfg")
     assert waits == [1] * LAUNCH_WAIT + [CLOSE_WAIT]
 
 
@@ -1287,10 +1288,10 @@ def test_rewrite_creates_a_scoped_file_and_keeps_no_original(tmp_path, nova):
 
 
 def test_rewrite_reads_a_scoped_file_that_appeared_since_it_was_planned(tmp_path, nova):  # closing the app made it
-    nova.dev.remote_files[SNES9X_CFG] = b'video_driver = "gl"\n'
+    nova.dev.remote_files[SNES9X_CFG] = b'video_vsync = "true"\n'
     assert rewrite(nova.dev, core_file(SNES9X, False), Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp") is None
-    assert nova.dev.remote_files[SNES9X_CFG] == b'video_driver = "gl"\ninput_player1_a_btn = "97"\n'
-    assert (tmp_path / "orig").read_bytes() == b'video_driver = "gl"\n'  # read like any file: its original kept
+    assert nova.dev.remote_files[SNES9X_CFG] == b'video_vsync = "true"\ninput_player1_a_btn = "97"\n'
+    assert (tmp_path / "orig").read_bytes() == b'video_vsync = "true"\n'  # read like any file: its original kept
 
 
 def test_a_scoped_file_that_cant_be_read_fails_only_that_instance(nova):  # Review Focus 5
@@ -1488,12 +1489,12 @@ def nova_bench(tmp_path, config=SNES, cfg=OVERRIDES_ON):
 
 def test_an_existing_core_file_is_managed_without_a_config_entry_and_a_stale_key_is_rewritten(tmp_path):  # decision 4
     b = nova_bench(tmp_path, config=SNES)
-    b.dev.remote_files[CORE_CFG] = b'input_player1_a_btn = "97"\nvideo_driver = "gl"\n'
+    b.dev.remote_files[CORE_CFG] = b'input_player1_a_btn = "97"\nvideo_vsync = "true"\n'
     plan = b.step.plan(b.run, b.earlier)
     core = [l for l in set_lines(plan) if "Snes9x/Snes9x.cfg" in l]
     assert [key_of(l) for l in core] == ["input_player1_a_btn"] and core[0].endswith("'97' -> '96'")
     b.step.apply(b.run, plan, b.earlier)
-    assert b.dev.remote_files[CORE_CFG] == b'input_player1_a_btn = "96"\nvideo_driver = "gl"\n'
+    assert b.dev.remote_files[CORE_CFG] == b'input_player1_a_btn = "96"\nvideo_vsync = "true"\n'
 
 
 def test_two_systems_on_one_core_get_their_own_folder_files_and_no_core_file(tmp_path):  # Review Focus 4
@@ -1595,13 +1596,13 @@ def test_a_core_or_system_set_to_what_applies_anyway_gets_no_file_and_loses_noth
 def test_an_existing_system_file_is_managed_without_its_settings_and_a_stale_key_takes_the_cores_value(tmp_path):
     b = nova_bench(tmp_path, config=SNES_NINTENDO)  # the core swaps the face binds; the system sets nothing
     folder_file = f"{RA_CONFIG}/Snes9x/snes.cfg"
-    b.dev.remote_files[folder_file] = b'input_player1_a_btn = "96"\nvideo_driver = "gl"\n'  # retroarch.cfg's, stale here
+    b.dev.remote_files[folder_file] = b'input_player1_a_btn = "96"\nvideo_vsync = "true"\n'  # retroarch.cfg's, stale here
     plan = b.step.plan(b.run, b.earlier)
     assert [l for l in set_lines(plan) if "Snes9x/snes.cfg" in l] == [
         f"  {'set':<16} {'retroarch':<14} {'Snes9x/snes.cfg':<24} {'input_player1_a_btn':<30} '96' -> '97'"
     ]  # its other keys are absent: they compare as the core file's, so nothing else is added
     b.step.apply(b.run, plan, b.earlier)
-    assert b.dev.remote_files[folder_file] == b'input_player1_a_btn = "97"\nvideo_driver = "gl"\n'
+    assert b.dev.remote_files[folder_file] == b'input_player1_a_btn = "97"\nvideo_vsync = "true"\n'
     assert set_lines(b.step.plan(b.run, b.earlier)) == []
 
 
```

- [ ] **Step 2: Run it:** `uv run pytest -q tests/test_settings_display.py`. Expected: 1 failed, `KeyError: 'video_driver'`.
- [ ] **Step 3: Add the line to each profile**

`src/reap/data/profiles.yaml`:

```diff
diff --git a/src/reap/data/profiles.yaml b/src/reap/data/profiles.yaml
index 2ba1a7f..739a7fb 100644
--- a/src/reap/data/profiles.yaml
+++ b/src/reap/data/profiles.yaml
@@ -7,6 +7,7 @@ profiles:
     match: {chipset: snapdragon_865}
     settings: {display: {resolution_scale: auto, resolution_target: 0.95, resolution_scale_max: 2}}
     apps:
+      retroarch: {settings: {display: {backend: vulkan}}}
       dolphin: {settings: {display: {resolution_scale_max: 1}}}
       armsx2: {settings: {display: {resolution_scale_max: 1}}}
       hakux: {settings: {display: {resolution_scale_max: 1}}}
@@ -14,6 +15,7 @@ profiles:
     match: {chipset: snapdragon_8_gen_2}
     settings: {display: {resolution_scale: auto, resolution_target: 1.5, resolution_scale_max: 4}}
     apps:
+      retroarch: {settings: {display: {backend: vulkan}}}
       armsx2: {settings: {display: {resolution_scale_max: 2}}}
       hakux: {settings: {display: {resolution_scale_max: 2}}}
   - name: thor
```

- [ ] **Step 4: Say so in the docs,** and record the check under "Results" in `docs/topics/devices.md`, with the devices and the date

`docs/topics/defaults.md`:

```diff
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index 19d6bb3..bcce334 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -257,7 +257,8 @@ isn't attached. Their fields are in [scanning.md](scanning.md#the-facts).
 
 ## Chipset profiles
 
-What a chip can draw is a matter of the chip, so these set each app's resolution scale:
+What a chip can draw is a matter of the chip, so these set each app's resolution scale, and `display.backend: vulkan` for
+RetroArch, on both:
 
 | profile | match | `display.resolution_scale` | `display.resolution_target` | `display.resolution_scale_max` |
 |---|---|---|---|---|
@@ -268,3 +269,5 @@ What a chip can draw is a matter of the chip, so these set each app's resolution
 - **ARMSX2's and hakuX's ceilings** wait for their by-hand lines.
 - **On a chipset in neither family,** no app's scale is set. `display.resolution_scale: auto` in your config then reaches the
   height the picture is shown at, up to 8.
+- **Vulkan is RetroArch's alone:** every other app keeps its own backend. Its two cores that need OpenGL ES,
+  mupen64plus_next and yabasanshiro, start under it (check 52 in [devices.md](devices.md#results)).
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: one more than before.
- [ ] **Step 6: Commit:** `git commit -m "RetroArch draws with Vulkan on the two known chipsets"`

---

### Task 11: melonDS and WatermelonDS, by hand

Their settings are private, so `plan` tells you what to change. A DS app draws two screens as you lay them out, so it has no one
size: `auto` gives it nothing, and a scale is listed only where you set a number.

**Where the typed parts come from,** each app's source at its reviewed commit: melonDS's three settings are on its Video screen
(`res/xml/pref_main.xml:28-32`, `pref_video.xml`); WatermelonDS's are on Screens, the filter under Appearance (`pref_main.xml:38-42`,
`pref_video.xml:18-39`; `values/strings.xml:423`, `:425`). `none` is nearest: `VideoFilterShaderProvider.kt:7`,
`ShaderProgramSource.kt:55-56`.

**Files:** Modify `src/reap/appdata/mapping.py`, `src/reap/settings/wanted.py`, `step.py`, `src/reap/scan/compare.py`, `cli.py`,
`src/reap/data/apps/melonds.yaml`, `watermelonds.yaml`; `docs/topics/scanning.md`, `writing.md`, `settings.md`, `docs/spec.md`,
`docs/architecture.md`. Test: `tests/test_appdata.py`, `test_settings_step.py`, `test_scan_compare.py`.

**Interfaces:**
- Produces: a `by_hand` `Route` with `file` and `key`, both or neither; `Mapping.shows()`, those keys, which `uses()` includes;
  `compare(…, uses, shows=frozenset())`; `Instruction.is_default`.

- [ ] **Step 1: Write the failing tests**

`tests/test_appdata.py`:

```diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index c8f9696..52d5a4d 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -924,10 +924,10 @@ def test_check_mapping_against_the_stored_scan(tmp_path):
         check_mapping(write(tmp_path, "unbound: nul\nsettings:\n  hotkeys.menu: {route: by_hand, where: w}\n"), stored, SETTINGS)
 
 
-def one_line(tmp_path, setting, key, values=""):
-    """What check_mapping says of one file route, from `setting` to the made-up app's one key."""
+def one_line(tmp_path, setting, key, values="", route="route: file, encoder: text"):
+    """What check_mapping says of one route, from `setting` to the made-up app's one key."""
     facts = Facts(Build("org.example.app", None, 34), "1.0", {CFG: PLACES[CFG]}, None, (key,))
-    body = f"settings:\n  {setting.name}: {{route: file, file: {CFG}, key: {key.key[0]}, encoder: text{values}}}\n"
+    body = f"settings:\n  {setting.name}: {{{route}, file: {CFG}, key: {key.key[0]}{values}}}\n"
     try:
         check_mapping(write(tmp_path, body), StoredScan("retroarch", SOURCE, facts), {setting.name: setting})
     except ConfigError as exc:
@@ -968,6 +968,21 @@ def test_a_number_is_written_as_itself_or_by_a_value_for_each(tmp_path):
     assert one_line(tmp_path, Setting("display.gain", "number", min=0, max=1), key, ", values: {0: '0'}") == "only a whole number takes values"
 
 
+def test_a_by_hand_route_to_a_key_goes_by_the_keys_label_and_values(tmp_path):
+    def by_hand(key, values):
+        return one_line(tmp_path, Setting("display.backend", "enum", ("opengl", "vulkan")), key, values, "route: by_hand, where: Video")
+
+    key = Key(CFG, ("renderer",), "enum", values=(("software", "Software"), ("gl", "OpenGL")), label="Renderer")
+    assert by_hand(key, ", values: {opengl: gl}") is None  # nothing it calls a value is `vulkan`
+    newer = replace(key, values=(*key.values, ("vk", "Vulkan")))
+    assert by_hand(newer, ", values: {opengl: gl}") == "values: missing vulkan"  # a release that has it now
+    assert by_hand(key, ", values: {opengl: opengl}").startswith("values: renderer is one of gl, software, not opengl")
+    assert by_hand(key, "") == "an enum setting's by_hand route to a key needs values"
+    assert by_hand(replace(key, label=None), ", values: {opengl: gl}") == "renderer has no label in the stored scan to send you to"
+    with pytest.raises(ConfigError, match="a by_hand route takes only where, values, and file and key together"):
+        write(tmp_path, "settings:\n  display.backend: {route: by_hand, where: Video, file: retroarch.cfg}\n")
+
+
 @pytest.mark.parametrize("default, words", [
     ("false", ("true", "false")), ("True", ("True", "False")), ("no", ("yes", "no")), ("on", ("on", "off")), ("0", ("1", "0")),
 ])
```

`tests/test_scan_compare.py`:

```diff
diff --git a/tests/test_scan_compare.py b/tests/test_scan_compare.py
index bdda5d6..42a7dd1 100644
--- a/tests/test_scan_compare.py
+++ b/tests/test_scan_compare.py
@@ -37,6 +37,14 @@ def test_with_no_stored_scan_a_used_key_the_scan_lacks_is_broken():
     )
 
 
+def test_a_key_a_mapping_sends_you_to_is_broken_when_it_loses_its_label():
+    labelled = replace(OLD.facts, keys=tuple(replace(key, label="Speed") if key.key == ("speed",) else key for key in OLD.facts.keys))
+    stored, speed = StoredScan("app", STORED.source, labelled), {("a.cfg", ("speed",))}
+    report = compare("app", "v2", "c2c2c2c2", stored, OLD, speed, speed)
+    assert report.broken == ["key a.cfg speed lost its label (was in v1): a mapping sends you to it"] and report.failed
+    assert compare("app", "v2", "c2c2c2c2", stored, OLD, speed).broken == []  # one it writes needs none
+
+
 def test_the_same_facts_from_other_lines_are_no_change():
     moved = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, where={key_item("a.cfg", ("speed",)): "Config.cpp:99"})
     report = compare("app", "v2", "c2c2c2c2", STORED, moved, set())
```

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 5bc656e..63ccd10 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -861,6 +861,28 @@ def test_melonds_with_the_default_modifier_is_one_note_and_with_none_is_by_hand(
     ]
 
 
+def test_a_by_hand_value_the_app_starts_with_is_listed_only_to_go_back_to_it(tmp_path):
+    def scale(value, dev=None):
+        b = melonds_bench(tmp_path, "apps: {melonds: {install: true, settings: {display: {resolution_scale: %s, filter: nearest}}}}\n" % value, dev)
+        plan = b.step.plan(b.run, b.earlier)
+        b.step.apply(b.run, plan, b.earlier)
+        b.run.state.save()
+        return b.dev, [line.split("melonds", 1)[1].strip() for line in plan.lines if "display." in line], plan.notes
+
+    where = "display.resolution_scale: Settings > Video: Internal resolution"
+    dev, lines, notes = scale(1)  # melonDS starts at 1x, with no filter
+    assert lines == [] and not any("display." in note for note in notes)
+    assert scale(3, dev)[1] == [f"{where} = 3x native (768x576)"]
+    assert scale(1, dev)[1] == [f"{where} = 1x native (256x192)"] and scale(1, dev)[1] == []
+
+
+def test_a_ds_app_has_no_one_size_so_auto_asks_nothing(tmp_path):
+    b = melonds_bench(tmp_path, "settings: {display: {resolution_scale: auto, backend: vulkan}}\n" + MELON)
+    plan = b.step.plan(b.run, b.earlier)
+    assert not any("display." in line for line in plan.lines)
+    assert [note for note in plan.notes if "display." in note] == ["melonds display.backend: it has no vulkan"]
+
+
 def test_a_reinstalled_app_is_listed_again(tmp_path):
     b = melonds_bench(tmp_path)
     plan = b.step.plan(b.run, b.earlier)
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_appdata.py tests/test_settings_step.py tests/test_scan_compare.py`.
  Expected: the four tests just added fail, the first with `a by_hand route takes only where and values`.

- [ ] **Step 3: Let a by-hand route name its key, and add the six lines**

`src/reap/appdata/mapping.py`:

```diff
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index 3ae740a..7b41e01 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -52,8 +52,9 @@ def _checked_on(value: Any) -> None:
 class Route:
     """How one setting reaches the app (docs/topics/scanning.md#the-two-files-for-each-app): a file reap writes
     (`file`, `key`, `encoder`), the app's own import (`file`, and `start: tap` or one `intent`), automation over
-    adb (`actions`, and optionally the `check` to look for), or by hand (`where`). `values` maps the setting's
-    values to the app's, as text. The import and automation shapes are provisional until the gate."""
+    adb (`actions`, and optionally the `check` to look for), or by hand (`where`). A by-hand route may name its `file` and
+    `key`: `where` is then the screen it's on, and its label and values come from the stored scan. `values` maps the
+    setting's values to the app's, as text. The import and automation shapes are provisional until the gate."""
 
     route: str
     file: str | None = None
@@ -85,8 +86,8 @@ class Route:
         elif self.route == "by_hand":
             if "where" not in given:
                 raise ValueError("a by_hand route needs where")
-            if given - {"where"}:
-                raise ValueError("a by_hand route takes only where and values")
+            if given - {"where", "file", "key"} or ("file" in given) != ("key" in given):
+                raise ValueError("a by_hand route takes only where, values, and file and key together")
         elif self.route == "import":
             if self.file is None:
                 raise ValueError("an import route needs file")
@@ -382,10 +383,14 @@ class Mapping:
     emulator: Emulator | None = None
     system_files: dict[str, SystemFiles] = field(default_factory=dict)
 
+    def shows(self) -> set[tuple[str, tuple[str, ...]]]:
+        """(file, key) for every key a by-hand route sends you to."""
+        return {(route.file, route.key) for route in self.settings.values() if route.route == "by_hand" and route.key is not None}
+
     def uses(self) -> set[tuple[str, tuple[str, ...]]]:
-        """(file, key) for every key the mapping writes: each file route's, each of a bind slot's, the device key, and
-        the emulator's."""
-        used = {(route.file, route.key) for route in self.settings.values() if route.route == "file"}
+        """(file, key) for every key the mapping writes or sends you to: each file route's, each by-hand route's that names
+        one, each of a bind slot's, the device key, and the emulator's."""
+        used = {(route.file, route.key) for route in self.settings.values() if route.route == "file"} | self.shows()
         if self.binds is not None:
             used |= {(self.binds.file, key) for keys in self.binds.slots.values() for key in keys}
             if self.binds.device is not None:
@@ -598,11 +603,13 @@ def _held(key: Key) -> set[str] | None:
 def _value_problems(setting: Setting, route: Route, key: Key | None) -> list[str]:
     """What is wrong with a route's `values` for its setting. A file route's are checked against its `key` too: each is one
     the key can hold, and a value of the setting's may be missing only where the key has none left for it, so the scan
-    shows that the app can't take it (docs/topics/scanning.md#appyaml-the-mapping)."""
+    shows that the app can't take it (docs/topics/scanning.md#appyaml-the-mapping). A by-hand route's that names a key are
+    too, but that one may be missing only where nothing the app calls the key's values is that word."""
     filed = route.route == "file"
+    named = filed or route.key is not None
     if route.values is None:
-        if filed and setting.type == "enum":
-            return ["an enum setting's file route needs values"]
+        if named and setting.type == "enum":
+            return [f"an enum setting's {'file route' if filed else 'by_hand route to a key'} needs values"]
         if filed and setting.type == "bool" and key is not None and bool_words(key) is None:
             return [f"{'/'.join(key.key)} isn't a bool key with a stored default, which says how the app spells true and false"]
         return []
@@ -622,13 +629,18 @@ def _value_problems(setting: Setting, route: Route, key: Key | None) -> list[str
     given = {ours for ours, _theirs in route.values}
     if unknown := sorted(given - set(allowed)):
         problems.append(f"values: unknown {', '.join(unknown)}")
-    if not filed or setting.type not in ("enum", "number"):
+    if not named or setting.type not in ("enum", "number"):
         return problems
     taken, held = {theirs for _ours, theirs in route.values}, _held(key) if key is not None else None
     if held is not None and (wrong := sorted(taken - held)):
         problems.append(f"values: {'/'.join(key.key)} is one of {', '.join(sorted(held))}, not {', '.join(wrong)}")
     absent = [value for value in allowed if value not in given]
-    if absent and (held is None or held - taken):
+    if not filed:
+        words = {word.casefold() for pair in (key.values or () if key is not None else ()) for word in pair if word}
+        absent = [value for value in absent if value in words]
+    elif held is not None and not held - taken:
+        absent = []
+    if absent:
         problems.append(f"values: missing {', '.join(absent)}")
     return problems
 
@@ -734,7 +746,7 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
                 problems.append(f"{here}: a number the {setting.input} rule reads takes no route")
                 continue
             key = None
-            if route.route == "file":
+            if route.key is not None:
                 if route.file not in own:
                     problems.append(f"{here}: {route.file} isn't a file place with its own keys")
                 elif problem := scoped_problem(route.file):
@@ -743,6 +755,8 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
                     problems.append(f"{here}: {problem}")
                 else:
                     key = find_key(facts, route.file, route.key)
+                    if route.route == "by_hand" and key.label is None:
+                        problems.append(f"{here}: {'/'.join(key.key)} has no label in the stored scan to send you to")
             problems.extend(f"{here}: {problem}" for problem in _value_problems(setting, route, key))
     if problems:
         raise ConfigError(f"{mapping.app}.yaml:\n  " + "\n  ".join(problems))
```

`src/reap/data/apps/melonds.yaml`:

```diff
diff --git a/src/reap/data/apps/melonds.yaml b/src/reap/data/apps/melonds.yaml
index f781a4b..f94e71f 100644
--- a/src/reap/data/apps/melonds.yaml
+++ b/src/reap/data/apps/melonds.yaml
@@ -15,3 +15,6 @@ settings:
   hotkeys.fast_forward: {route: by_hand, where: "Settings > Input > Key mapping: Fast Forward (Toggle)"}
   controls.layout:      {route: by_hand, where: "Settings > Input > Key mapping: A, B, X, Y",
                          values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "melonDS's default map (A east, B south, X north, Y west)"}}
+  display.filter:           {route: by_hand, where: Settings > Video, file: me.magnum.melonds_preferences.xml, key: video_filtering, values: {nearest: none, bilinear: linear}}
+  display.backend:          {route: by_hand, where: Settings > Video, file: me.magnum.melonds_preferences.xml, key: video_renderer, values: {opengl: opengl}}
+  display.resolution_scale: {route: by_hand, where: Settings > Video, file: me.magnum.melonds_preferences.xml, key: video_internal_resolution}
```

`src/reap/data/apps/watermelonds.yaml`:

```diff
diff --git a/src/reap/data/apps/watermelonds.yaml b/src/reap/data/apps/watermelonds.yaml
index 603c617..a25af76 100644
--- a/src/reap/data/apps/watermelonds.yaml
+++ b/src/reap/data/apps/watermelonds.yaml
@@ -17,3 +17,6 @@ settings:
   hotkeys.exit:         {route: by_hand, where: "Settings > Input > Key mapping: Exit game"}
   controls.layout:      {route: by_hand, where: "Settings > Input > Key mapping: A, B, X, Y",
                          values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "WatermelonDS's default map (A east, B south, X north, Y west)"}}
+  display.filter:           {route: by_hand, where: Settings > Screens > Appearance, file: me.magnum.melondualds_preferences.xml, key: video_filtering, values: {nearest: none, bilinear: linear}}
+  display.backend:          {route: by_hand, where: Settings > Screens, file: me.magnum.melondualds_preferences.xml, key: video_renderer, values: {opengl: opengl, vulkan: vulkan}}
+  display.resolution_scale: {route: by_hand, where: Settings > Screens, file: me.magnum.melondualds_preferences.xml, key: video_internal_resolution}
```

`src/reap/scan/cli.py`:

```diff
diff --git a/src/reap/scan/cli.py b/src/reap/scan/cli.py
index 70dfcff..e6dc33f 100644
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -165,7 +165,7 @@ def _scan(names: list[str], reviewed: bool, scanners: dict[str, Any], cache: Any
             report = Report(name, release.name, commit, stored.source.release if stored else None)
             report.problems.append(str(exc))
         else:
-            report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set())
+            report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set(), mapping.shows() if mapping else set())
         print(report.render(), file=out)
         failed |= report.failed
     return 1 if failed else 0
@@ -208,7 +208,7 @@ def _accept(name: str, scanners: dict[str, Any], cache: Any, apps_dir: Path, out
     release = scanner.newest(cache)
     commit = cache.fetch(scanner.SOURCE, release.ref, release.commit)
     scan = _run_scanner(name, scanner, cache, release, commit)
-    report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set())
+    report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set(), mapping.shows() if mapping else set())
     if report.failed:
         print(report.render(), file=out)
         print(f"{name}: not accepted while anything is Broken", file=out)
```

`src/reap/scan/compare.py`:

```diff
diff --git a/src/reap/scan/compare.py b/src/reap/scan/compare.py
index aeb8dc1..cd2c5f8 100644
--- a/src/reap/scan/compare.py
+++ b/src/reap/scan/compare.py
@@ -100,9 +100,13 @@ def native_diff(before: Native | None, after: Native | None) -> str:
     )
 
 
-def compare(app: str, release: str, commit: str, stored: StoredScan | None, scan: Scan, uses: set[tuple[str, tuple[str, ...]]]) -> Report:
+def compare(
+    app: str, release: str, commit: str, stored: StoredScan | None, scan: Scan, uses: set[tuple[str, tuple[str, ...]]],
+    shows: set[tuple[str, tuple[str, ...]]] | frozenset[tuple[str, tuple[str, ...]]] = frozenset(),
+) -> Report:
     """What changed between the stored scan and a new scan. A gone key that a mapping uses is Broken, and with
-    no stored scan, so is a used key the new scan lacks."""
+    no stored scan, so is a used key the new scan lacks. So is one of `shows`, which a mapping sends you to by its label,
+    that has lost it."""
     if stored is None:
         report = Report(app, release, commit, None, keys=len(scan.facts.keys), places=len(scan.facts.places), systems=len(scan.facts.systems or {}))
         for file, key in sorted(uses - {(s.file, s.key) for s in scan.facts.keys}):
@@ -122,7 +126,9 @@ def compare(app: str, release: str, commit: str, stored: StoredScan | None, scan
             report.gone.append(line)
     for file, key in sorted(old.keys() & new.keys()):
         diff = _key_diff(old[file, key], new[file, key])
-        if diff:
+        if (file, key) in shows and old[file, key].label is not None and new[file, key].label is None:
+            report.broken.append(f"{key_item(file, key)} lost its label {was}: a mapping sends you to it")
+        elif diff:
             report.changed.append(f"{key_item(file, key)}: {diff}{_at(scan, key_item(file, key))}")
     old_places, new_places = stored.facts.places, scan.facts.places
     for name in sorted(new_places.keys() - old_places.keys()):
```

`src/reap/settings/step.py`:

```diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 3fc005b..52ac231 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -320,6 +320,7 @@ class SettingsStep:
             item for item in wanted
             if isinstance(item, Instruction) and item.folder not in held
             and (item.repeats or recorded.get(item.label) != item.text)
+            and (item.label in recorded or not item.is_default)  # what the app starts with is asked for only to go back to it
         ]
         work.folders = _folders(work.instructions)
         return work
```

`src/reap/settings/wanted.py`:

```diff
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index 1221aad..378f2dd 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -74,13 +74,15 @@ class KeyChange:
 class Instruction:
     """Something to do in the app by hand, listed once for each text. `folder` is a folder reap creates before listing
     it (a picker move). `repeats` is for one reap can see isn't done: it is listed on every run until it is. `has` names
-    the folders the app holds instead: `plan` prints them after the text, and the text alone is recorded and compared."""
+    the folders the app holds instead: `plan` prints them after the text, and the text alone is recorded and compared.
+    `is_default` is for a value the app starts with, by its stored scan: it is listed only to undo one listed before."""
 
     label: str
     text: str
     folder: str | None = None
     repeats: bool = False
     has: str | None = None
+    is_default: bool = False
 
 
 @dataclass(frozen=True)
@@ -204,6 +206,13 @@ def _route(
         except Unencodable as exc:
             return Note(f"{app} {name}: {exc}")
         return KeyChange(route.file, route.key, encoded, name)
+    if route.route == "by_hand" and route.key is not None:
+        key = find_key(stored.facts, route.file, route.key)
+        theirs = dict(route.values or ()).get(text(value), text(value))
+        if key.values is not None and theirs not in dict(key.values):
+            return Note(f"{app} {name}: it has no {text(value)}")
+        shown = dict(key.values or ()).get(theirs) or theirs
+        return Instruction(name, f"{name}: {route.where}: {key.label} = {shown}", is_default=theirs == key.default)
     if route.route == "by_hand":
         shown = encode("text", value, values=route.values, unbound=None, arrangement=None)
         if chord is not None and text(value) != "none":  # a hotkey set to none names no chord
```

- [ ] **Step 4: Say so in the docs**

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 3696eaf..5ad32aa 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -65,7 +65,7 @@ pack release ──────fetch──────────────
 | `appdata/__init__.py` | the names the rest of reap imports, all from `reap.appdata`; the modules below are the package's own business | |
 | `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `data_folder_moves`, `you_pick`, `find_key`, `check_raw_value`), and how the app writes a value in a key (`bool_words`, `spelled`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, with `rule_for`, the rule that works a derived value out; `load_settings`), and the rules' names (`RULES`) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
-| `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
+| `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), the keys a mapping uses and those it sends you to (`uses`, `shows`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/model.py` | the models' stored facts, `data/models/`: a file's two blocks (`StoredModel`; `model_from`), writing them deterministically (`dump_model`, `save_model`), and reading them back, refusing a file edited by hand (`load_model`) | [scanning.md](topics/scanning.md#the-facts) |
 | `appdata/controller.py` | a model's controller facts: their closed schema (`Controller`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`) and a profile's `controller` block (`controller_json`) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
 | `appdata/screen.py` | a model's screen facts: their closed schema (`ScreenFacts`, `Screen`; `screen_from`), a profile's `screen` block (`screen_json`), and a refresh rate as reap stores it (`stored_rate`) | [devices.md](topics/devices.md#screens) |
```

`docs/spec.md`:

```diff
diff --git a/docs/spec.md b/docs/spec.md
index 384de0b..ec6244a 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -34,7 +34,7 @@ partly built. Updated 2026-12-23.
   - the other apps' scanners and mappings: Azahar, Cemu, Eden, Vita3K, aPS3e, Xendroid and Pico8, each a system's default
     emulator, and Xemu, ARMSX1 and ARMSX3. reap installs these and sets nothing in them;
   - the nightly run in [Maintenance](#maintenance);
-  - the by-hand apps' display lines, and the shaders and core options in [Planned](#planned-later-revisions).
+  - ARMSX2's and hakuX's display lines, and the shaders and core options in [Planned](#planned-later-revisions).
 
 What still has to be seen on a device is in [devices.md](topics/devices.md#open-checks).
 
```

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 93d5b36..350480b 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -399,7 +399,7 @@ Each route:
 | route | holds | checked |
 |---|---|---|
 | `file` | `file`, `key` (a key path; a one-name path may be written as a string), `encoder` ([writing.md](writing.md#encoders-and-formats)); `values`, required for an enum setting | `file` and `key` as for `binds`; `values` as below |
-| `by_hand` | `where`: where the setting is in the app; optionally `values` | text |
+| `by_hand` | `where`: where the setting is in the app; optionally `values`, and `file` and `key` for a setting whose key the scan labels: `where` is then the screen it's on, and `plan` adds the key's label and the value's | text; `file` and `key` as for `binds`, with a `label`; `values` as below |
 | `import` | `file`: what reap writes for the app to import; `start: tap`, or `intent: <action>` for an intent the app exports | the shape only; **provisional** until the gate |
 | `automation` | `actions`: a non-empty list of adb steps; optionally `check`: what to look for on the screen afterwards | the shape only; **provisional** until the gate |
 
@@ -437,7 +437,8 @@ file whose keys they take, and the settings step chooses the scoped file for a c
 and `{controller}` in its path, `mappings/Android_{controller}.cfg`: the settings step fills in the pad's name in the
 arrangement `device.controller_mode` sets ([The facts](#the-facts)), so a model with two arrangements has a file for each.
 
-The keys a mapping uses, which the scan's Broken check covers ([The app scan](#the-app-scan)), are every
+The keys a mapping uses, which the scan's Broken check covers ([The app scan](#the-app-scan)), are every key a by-hand route
+names, every
 file route's key, every key of every bind slot, the device key, and the `emulator` block's key.
 
 The vocabularies are closed in `reap.appdata`, as the stored scan's are:
@@ -470,6 +471,12 @@ The vocabularies are closed in `reap.appdata`, as the stored scan's are:
   Each name has one handler in `reap.settings.encoders`, which a test checks. The list grows by one name per form, as
   an app's mapping needs a form of its own.
 
+- **A by-hand line that names a key** takes the setting's name and value in the app from the stored scan, so they aren't
+  typed: melonDS's resolution scale of 3 is `Settings > Video: Internal resolution = 3x native (768x576)`. Its `values`, required for an enum setting,
+  each name one the key can hold. One of the setting's may be missing where nothing the app calls a value of that key is
+  that word: melonDS's renderer is `Software` or `OpenGL`, so `plan` notes `melonds display.backend: it has no vulkan`, and a
+  release that adds one makes the missing entry an error. A scan in which such a key has lost its label is Broken.
+
 A mapping line is written only when the match is certain, meaning the key's name or label names the
 setting. Otherwise, ask the user, giving the key, its label, and its file and line.
 
@@ -941,7 +948,8 @@ The report has these sections:
 
 - **Scanner problem:** fix the scanner. There's no comparison until it's fixed, but for a core's name: where only a frame
   can't be read, the name is still compared.
-- **Broken:** a key a mapping uses has gone, or, with no stored scan yet, isn't in the scan. Give that
+- **Broken:** a key a mapping uses has gone, or, with no stored scan yet, isn't in the scan; or one a by-hand route names
+  has lost its label. Give that
   setting another route, or ask the user.
 - **New, Gone, Changed:** candidates for a route. A New or Changed item gives its file and line.
 - **No change:** accept the release.
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 8f24294..14bc0e0 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -191,7 +191,8 @@ What each app allows is in its stored scan and mapping ([scanning.md](scanning.m
 
 - **What each app takes** is in its mapping ([scanning.md](scanning.md#appyaml-the-mapping)). RetroArch takes the shape, whole steps, the
   filter and the backend; Dolphin the shape, the backend and the scale; PPSSPP the shape (`original` or `stretch`), the
-  filter, the backend and the scale; Flycast the filter, the backend and the scale. A RetroArch core's own resolution is
+  filter, the backend and the scale; Flycast the filter, the backend and the scale. melonDS and WatermelonDS take the
+  filter, the backend and a scale of your own, by hand. A RetroArch core's own resolution is
   one of its options, which reap doesn't write yet.
 - **`filter`, `backend` and `resolution_scale` have no built-in default:** each app keeps its own until you set one
   ([A setting with no default](#a-setting-with-no-default)).
```

`docs/topics/writing.md`:

```diff
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 427bc04..ffd3937 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -199,7 +199,9 @@ lasts only until the app next saves: reap writes it like any other key, and `pla
   is reported as unverified.
 - **by hand:** reap tells you the value and where it is in the app, as `<setting>: <where> = <value>`
   (for a hotkey on an app that takes chords, `<modifier> + <button>`; `none` on the
-  modifier's own button, [with a note](#hotkeys)), and records that it did.
+  modifier's own button, [with a note](#hotkeys)), and records that it did. Where the mapping's line names a key, its value
+  in the app comes from the stored scan, and one the app starts with isn't listed, unless an instruction for that setting is
+  on record: then it's what puts it back.
 - **every setting by hand:** an app whose mapping says `by_hand` (DuckStation, NetherSX2: no public source, no
   stored scan yet) gets no file read and no build check; `plan` lists each setting's value once, as
   `<setting> = <value>, <where>`, and records it as for a by-hand route. A folder set to `none` is left out. Its
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: four more than before.
- [ ] **Step 6: Commit:** `git commit -m "melonDS and WatermelonDS list their display settings by hand, by the scan's own labels"`

---

### Task 12: ARMSX2 and hakuX, by hand — WAITS ON PLAN 3's MERGE

**Don't start this until display plan 3 is in `main` and `main` is in this branch.** It needs plan 3's `Key.menu_path`, the labels
and values of both apps' settings, and both 1x sizes (its Task 5). Written against `claude/nice-vaughan-4d550f` at `4c83ea7`, where
the sizes weren't stored yet: the run used the two plan 3 gives, 640x448 and 640x480. First check that these print a `native` size
each, and four and three keys:

```bash
grep -c -E '"(aspectRatio|displayBilinear|renderer|upscaleFloat)"\].*"menu_path"' src/reap/data/apps/armsx2.scan.json
grep -c -E '"(aspect_ratio|upscale_filter|render_scale)"\].*"menu_path"' src/reap/data/apps/hakux.scan.json
grep -h '"native"' src/reap/data/apps/armsx2.scan.json src/reap/data/apps/hakux.scan.json
```

- **hakuX has no backend setting,** and its scale stops at 4x: `plan` notes `it has no 5` for a number past that.
- **ARMSX2's development version has its settings redesigned,** Graphics API included, and plan 3's reader stops there. When a
  release has it, the scan stops first. These lines are for 3.0.5, and nothing here is made to fit the new one.
- **ARMSX2 without Vulkan 1.1 starts at Auto,** not the `vulkan` the scan has. Both chipset families have 1.1.

**Files:** Modify `src/reap/appdata/mapping.py`, `src/reap/settings/wanted.py`, `src/reap/scan/compare.py`,
`src/reap/data/apps/armsx2.yaml`, `hakux.yaml`; six docs. Test: `tests/test_settings_display.py`, `test_armsx2_plan.py`,
`test_scan_armsx2.py`, `test_settings_step.py`, `test_appdata.py`, `test_scan_compare.py`.

**Interfaces:**
- Consumes: `Key.menu_path: tuple[str, ...] | None` (plan 3); a by-hand route's `file` and `key`, `Mapping.shows` (Task 11).
- Produces: `where` on such a route exactly when the key has no `menu_path`; a key that lost either is Broken.

- [ ] **Step 1: Write the failing tests**

`tests/test_appdata.py`:

```diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 5bbe6c7..ce0c53c 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -987,6 +987,10 @@ def test_a_by_hand_route_to_a_key_goes_by_the_keys_label_and_values(tmp_path):
     assert by_hand(key, ", values: {opengl: opengl}").startswith("values: renderer is one of gl, software, not opengl")
     assert by_hand(key, "") == "an enum setting's by_hand route to a key needs values"
     assert by_hand(replace(key, label=None), ", values: {opengl: gl}") == "renderer has no label in the stored scan to send you to"
+    placed = replace(key, menu_path=("Settings", "Video"))
+    assert one_line(tmp_path, SCALE, replace(placed, type="enum"), "", "route: by_hand") is None
+    assert by_hand(placed, ", values: {opengl: gl}") == "the stored scan says where renderer is, so leave where out"
+    assert one_line(tmp_path, SCALE, key, "", "route: by_hand") == "the stored scan doesn't say where renderer is, so where has to"
     with pytest.raises(ConfigError, match="a by_hand route takes only where, values, and file and key together"):
         write(tmp_path, "settings:\n  display.backend: {route: by_hand, where: Video, file: retroarch.cfg}\n")
 
```

`tests/test_armsx2_plan.py`:

```diff
diff --git a/tests/test_armsx2_plan.py b/tests/test_armsx2_plan.py
index 674f36d..c83dfa8 100644
--- a/tests/test_armsx2_plan.py
+++ b/tests/test_armsx2_plan.py
@@ -31,6 +31,7 @@ def test_a_first_plan_lists_each_hand_step_and_a_second_the_pick_alone(tmp_path)
         f"  {'by hand':<16} {'armsx2':<14} hotkeys.exit: Settings > Hotkeys: Close Game & Quit = select + start",
         f"  {'by hand':<16} {'armsx2':<14} hotkeys.show_fps: Settings > Hotkeys: Cycle Perf Stats (OSD) = select + north",
         f"  {'by hand':<16} {'armsx2':<14} controls.layout: Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle = Cross on the south button, Circle east, Square west, Triangle north",
+        f"  {'by hand':<16} {'armsx2':<14} display.resolution_scale: Settings > Renderer > Display & Resolution: Upscale = 2x",
         f"  {'pick':<16} {'armsx2':<14} pick /storage/emulated/0/ROMs as armsx2's roms folder",
     ]
     assert plan.notes == [
```

`tests/test_scan_armsx2.py`:

```diff
diff --git a/tests/test_scan_armsx2.py b/tests/test_scan_armsx2.py
index 83e75a3..678ed07 100644
--- a/tests/test_scan_armsx2.py
+++ b/tests/test_scan_armsx2.py
@@ -368,4 +368,4 @@ def test_the_stored_scan_holds_what_the_mapping_names():
     named = [route.where.partition(": ")[2] for name, route in mapping.settings.items() if name.startswith("hotkeys.")]
     assert len(named) == 6 and set(named) <= labels
     assert {"Cross", "Circle", "Square", "Triangle"} <= labels
-    assert not mapping.uses()  # every route is by hand
+    assert mapping.uses() == mapping.shows()  # every route is by hand
```

`tests/test_scan_compare.py`:

```diff
diff --git a/tests/test_scan_compare.py b/tests/test_scan_compare.py
index f1f4035..3fbb913 100644
--- a/tests/test_scan_compare.py
+++ b/tests/test_scan_compare.py
@@ -43,6 +43,11 @@ def test_a_key_a_mapping_sends_you_to_is_broken_when_it_loses_its_label():
     report = compare("app", "v2", "c2c2c2c2", stored, OLD, speed, speed)
     assert report.broken == ["key a.cfg speed lost its label (was in v1): a mapping sends you to it"] and report.failed
     assert compare("app", "v2", "c2c2c2c2", stored, OLD, speed).broken == []  # one it writes needs none
+    placed = replace(labelled, keys=tuple(replace(key, menu_path=("Settings",)) if key.label else key for key in labelled.keys))
+    moved = make_scan({})
+    moved = replace(moved, facts=labelled)
+    assert compare("app", "v2", "c2c2c2c2", replace(stored, facts=placed), moved, speed, speed).broken == [
+        "key a.cfg speed lost its menu_path (was in v1): a mapping sends you to it"]
 
 
 def test_the_same_facts_from_other_lines_are_no_change():
```

`tests/test_settings_display.py`:

```diff
diff --git a/tests/test_settings_display.py b/tests/test_settings_display.py
index 06d53fa..e84477e 100644
--- a/tests/test_settings_display.py
+++ b/tests/test_settings_display.py
@@ -9,7 +9,7 @@ from reap.config.resolve import resolve
 from reap.config.settings import effective
 from reap.device.facts import DeviceFacts
 from reap.settings.rules import Fit
-from reap.settings.wanted import KeyChange, Note, app_wanted
+from reap.settings.wanted import Instruction, KeyChange, Note, app_wanted
 from tests.test_settings_step import CFG_PATH, OVERRIDES_ON, RA_CONFIG, nova_bench, set_lines
 
 WIDE = Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60,))
@@ -76,6 +76,28 @@ def test_your_ceiling_for_every_app_beats_a_chipsets_for_one():
     assert display("dolphin", soc="SM8250", resolution_scale_max=3)[0]["InternalResolution"] == "2"  # two reach 0.95 of 1080
 
 
+def test_armsx2_and_hakux_are_asked_for_what_they_dont_start_with(tmp_path):
+    def asked(app, soc, **values):
+        facts = DeviceFacts(connection_id="X1", serial="X1", manufacturer="", model="", codename="", soc_model=soc,
+                            abis=("arm64-v8a",), sdk=33, gles_major=3)
+        effects = effective(resolve(load_builtin(), {"settings": {"display": values}} if values else {}, facts), settings, app=app)
+        stored = apps.stored(app)
+        got = app_wanted(app, apps.mapping(app), stored, settings, effects, None, fit=Fit(WIDE, stored.facts.native))
+        return [i.text for i in got if isinstance(i, Instruction) and i.label.startswith("display.") and not i.is_default], [
+            n.text for n in got if isinstance(n, Note) and "display." in n.text]
+
+    assert asked("armsx2", "SM8250") == asked("hakux", "SM8250") == ([], [])  # 1x, as each starts
+    scale = "display.resolution_scale: Settings > %s = 2x"
+    assert asked("armsx2", "SM8550") == ([scale % "Renderer > Display & Resolution: Upscale"], [])
+    assert asked("hakux", "SM8550") == ([scale % "Graphics: Resolution scale"], [])
+    yours = asked("hakux", "", resolution_scale=5, filter="nearest", backend="vulkan", aspect="4:3")
+    assert yours == (["display.aspect: Settings > Display: Aspect ratio = 4:3"], [
+        "hakux display.filter: it has no nearest", "hakux display.resolution_scale: it has no 5", "hakux display.backend: no key for it"])
+    assert asked("armsx2", "", filter="nearest", aspect="stretch")[0] == [
+        "display.aspect: Settings > Renderer > Display & Resolution: Display Mode = Stretch",
+        "display.filter: Settings > Renderer > Display Effects: Display Filter = Nearest"]
+
+
 SYSTEMS = ("nintendo_game_boy", "nintendo_snes", "nintendo_pokemon_mini", "sega_saturn")
 WHOLE = "settings: {display: {integer_scale: true}}\nsystems: {%s}\n" % ", ".join(f"{system}: {{enabled: true}}" for system in SYSTEMS)
 
```

`tests/test_settings_step.py`:

```diff
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 63ccd10..af816f9 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -928,16 +928,17 @@ def test_hakux_is_one_line_by_hand_and_one_pick(tmp_path, layout, faces):
     where = "Settings > Physical controllers > your controller (check with Test, change with Swap A/B and X/Y)"
     assert plan.lines == [
         f"  {'by hand':<16} {'hakux':<14} controls.layout: {where} = {faces}",
+        f"  {'by hand':<16} {'hakux':<14} display.resolution_scale: Settings > Graphics: Resolution scale = 2x",
         f"  {'pick':<16} {'hakux':<14} pick /storage/emulated/0/ROMs/xbox as hakux's roms folder",
     ]
     assert plan.notes == [
         "hakux keeps its saves in a folder reap can't see", "hakux keeps its states in a folder reap can't see",
     ]
     outcomes = b.step.apply(b.run, plan, b.earlier)
-    assert len(outcomes) == 2 and all(o.ok and o.pending for o in outcomes)
+    assert len(outcomes) == 3 and all(o.ok and o.pending for o in outcomes)
     assert "mkdir -p /storage/emulated/0/ROMs/xbox" in dev.commands and dev.reads == []  # nothing of hakuX's is read or written
     assert not [c for c in dev.commands if c.startswith(("am force-stop ", "monkey -p "))]  # and it isn't closed or launched
-    assert b.step.plan(b.run, b.earlier).lines == plan.lines[1:]  # the pick, until it's made
+    assert b.step.plan(b.run, b.earlier).lines == plan.lines[-1:]  # the pick, until it's made
 
 
 def test_hakux_with_its_folder_picked_lists_no_pick(tmp_path):
@@ -950,9 +951,9 @@ def test_hakux_with_its_folder_picked_lists_no_pick(tmp_path):
         f"    UriPermission{{2 {TREE}primary%3AROMs%2Fxbox/document/primary%3AROMs%2Fxbox%2FGame.iso [user 0]}}\n"
     )
     b = bench(tmp_path, dev, [planned(tmp_path, "hakux", HAKUX, target_sdk=36, permissions=())], config=XBOX % "xbox")
-    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == ["by"]
+    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == ["by", "by"]
     dev.grant_table = dev.grant_table.splitlines(True)[0] + dev.grant_table.splitlines(True)[2]  # the game's grant alone
-    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == ["by", "pick"]
+    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == ["by", "by", "pick"]
     assert Apps().mapping("hakux").first_run.asks == "pick"
 
 
```

- [ ] **Step 2: Run them:** `uv run pytest -q tests/test_settings_display.py tests/test_armsx2_plan.py`. Expected: the tests for the
  two apps fail: neither is asked for a display setting.

- [ ] **Step 3: Take the place from the scan, and add the seven lines**

`src/reap/appdata/mapping.py`:

```diff
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index 7b41e01..76a1ba5 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -53,7 +53,8 @@ class Route:
     """How one setting reaches the app (docs/topics/scanning.md#the-two-files-for-each-app): a file reap writes
     (`file`, `key`, `encoder`), the app's own import (`file`, and `start: tap` or one `intent`), automation over
     adb (`actions`, and optionally the `check` to look for), or by hand (`where`). A by-hand route may name its `file` and
-    `key`: `where` is then the screen it's on, and its label and values come from the stored scan. `values` maps the
+    `key`: its label and values then come from the stored scan, and so does the screen it's on, or `where` says that for a key
+    the scan has no `menu_path` for. `values` maps the
     setting's values to the app's, as text. The import and automation shapes are provisional until the gate."""
 
     route: str
@@ -84,8 +85,8 @@ class Route:
             if given - {"file", "key", "encoder"}:
                 raise ValueError("a file route takes no where, start, intent, actions or check")
         elif self.route == "by_hand":
-            if "where" not in given:
-                raise ValueError("a by_hand route needs where")
+            if not given & {"where", "key"}:
+                raise ValueError("a by_hand route needs where, or the file and key of a setting the scan places")
             if given - {"where", "file", "key"} or ("file" in given) != ("key" in given):
                 raise ValueError("a by_hand route takes only where, values, and file and key together")
         elif self.route == "import":
@@ -757,6 +758,11 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
                     key = find_key(facts, route.file, route.key)
                     if route.route == "by_hand" and key.label is None:
                         problems.append(f"{here}: {'/'.join(key.key)} has no label in the stored scan to send you to")
+                    if route.route == "by_hand" and (route.where is None) != (key.menu_path is not None):
+                        problems.append(
+                            f"{here}: the stored scan says where {'/'.join(key.key)} is, so leave where out" if key.menu_path is not None
+                            else f"{here}: the stored scan doesn't say where {'/'.join(key.key)} is, so where has to"
+                        )
             problems.extend(f"{here}: {problem}" for problem in _value_problems(setting, route, key))
     if problems:
         raise ConfigError(f"{mapping.app}.yaml:\n  " + "\n  ".join(problems))
```

`src/reap/data/apps/armsx2.yaml`:

```diff
diff --git a/src/reap/data/apps/armsx2.yaml b/src/reap/data/apps/armsx2.yaml
index 1d5b753..22d4122 100644
--- a/src/reap/data/apps/armsx2.yaml
+++ b/src/reap/data/apps/armsx2.yaml
@@ -18,3 +18,7 @@ settings:
   hotkeys.show_fps:     {route: by_hand, where: "Settings > Hotkeys: Cycle Perf Stats (OSD)"}
   controls.layout:      {route: by_hand, where: "Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle",
                          values: {xbox: "Cross on the south button, Circle east, Square west, Triangle north", nintendo: "Cross on the east button, Circle south, Square north, Triangle west"}}
+  display.aspect:           {route: by_hand, file: ARMSX2.xml, key: [config.global, aspectRatio], values: {original: "1", "4:3": "2", "16:9": "3", stretch: "0"}}
+  display.filter:           {route: by_hand, file: ARMSX2.xml, key: [config.global, displayBilinear], values: {nearest: "0", bilinear: "1"}}
+  display.backend:          {route: by_hand, file: ARMSX2.xml, key: [config.global, renderer], values: {opengl: opengl, vulkan: vulkan}}
+  display.resolution_scale: {route: by_hand, file: ARMSX2.xml, key: [config.global, upscaleFloat]}
```

`src/reap/data/apps/hakux.yaml`:

```diff
diff --git a/src/reap/data/apps/hakux.yaml b/src/reap/data/apps/hakux.yaml
index c0e3f8a..335464e 100644
--- a/src/reap/data/apps/hakux.yaml
+++ b/src/reap/data/apps/hakux.yaml
@@ -4,3 +4,6 @@ first_run: {asks: pick, checked_on: "1.3.0"}
 settings:
   controls.layout:      {route: by_hand, where: "Settings > Physical controllers > your controller (check with Test, change with Swap A/B and X/Y)",
                          values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "A on the east button, B south, X north, Y west"}}
+  display.aspect:           {route: by_hand, file: x1box_prefs.xml, key: aspect_ratio, values: {original: auto, "4:3": "4:3", "16:9": "16:9", stretch: stretch}}
+  display.filter:           {route: by_hand, file: x1box_prefs.xml, key: upscale_filter, values: {bilinear: bilinear}}
+  display.resolution_scale: {route: by_hand, file: x1box_prefs.xml, key: render_scale}
```

`src/reap/scan/compare.py`:

```diff
diff --git a/src/reap/scan/compare.py b/src/reap/scan/compare.py
index b5cbcdf..03d0820 100644
--- a/src/reap/scan/compare.py
+++ b/src/reap/scan/compare.py
@@ -105,8 +105,8 @@ def compare(
     shows: set[tuple[str, tuple[str, ...]]] | frozenset[tuple[str, tuple[str, ...]]] = frozenset(),
 ) -> Report:
     """What changed between the stored scan and a new scan. A gone key that a mapping uses is Broken, and with
-    no stored scan, so is a used key the new scan lacks. So is one of `shows`, which a mapping sends you to by its label,
-    that has lost it."""
+    no stored scan, so is a used key the new scan lacks. So is one of `shows`, which a mapping sends you to by its label and
+    its menu_path, that has lost either."""
     if stored is None:
         report = Report(app, release, commit, None, keys=len(scan.facts.keys), places=len(scan.facts.places), systems=len(scan.facts.systems or {}))
         for file, key in sorted(uses - {(s.file, s.key) for s in scan.facts.keys}):
@@ -126,8 +126,10 @@ def compare(
             report.gone.append(line)
     for file, key in sorted(old.keys() & new.keys()):
         diff = _key_diff(old[file, key], new[file, key])
-        if (file, key) in shows and old[file, key].label is not None and new[file, key].label is None:
-            report.broken.append(f"{key_item(file, key)} lost its label {was}: a mapping sends you to it")
+        before, after = old[file, key], new[file, key]
+        lost = [name for name in ("label", "menu_path") if getattr(before, name) is not None and getattr(after, name) is None]
+        if (file, key) in shows and lost:
+            report.broken.append(f"{key_item(file, key)} lost its {' and '.join(lost)} {was}: a mapping sends you to it")
         elif diff:
             report.changed.append(f"{key_item(file, key)}: {diff}{_at(scan, key_item(file, key))}")
     old_places, new_places = stored.facts.places, scan.facts.places
```

`src/reap/settings/wanted.py`:

```diff
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index 378f2dd..a19a10d 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -212,7 +212,8 @@ def _route(
         if key.values is not None and theirs not in dict(key.values):
             return Note(f"{app} {name}: it has no {text(value)}")
         shown = dict(key.values or ()).get(theirs) or theirs
-        return Instruction(name, f"{name}: {route.where}: {key.label} = {shown}", is_default=theirs == key.default)
+        where = " > ".join(key.menu_path) if key.menu_path is not None else route.where
+        return Instruction(name, f"{name}: {where}: {key.label} = {shown}", is_default=theirs == key.default)
     if route.route == "by_hand":
         shown = encode("text", value, values=route.values, unbound=None, arrangement=None)
         if chord is not None and text(value) != "none":  # a hotkey set to none names no chord
```

- [ ] **Step 4: Say so in the docs**

`docs/spec.md`:

```diff
diff --git a/docs/spec.md b/docs/spec.md
index 1424a20..0d45c5c 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -34,7 +34,7 @@ partly built. Updated 2026-12-23.
   - the other apps' scanners and mappings: Azahar, Cemu, Eden, Vita3K, aPS3e, Xendroid and Pico8, each a system's default
     emulator, and Xemu, ARMSX1 and ARMSX3. reap installs these and sets nothing in them;
   - the nightly run in [Maintenance](#maintenance);
-  - ARMSX2's and hakuX's display lines, and the shaders and core options in [Planned](#planned-later-revisions).
+  - the shaders and core options in [Planned](#planned-later-revisions).
 
 What still has to be seen on a device is in [devices.md](topics/devices.md#open-checks).
 
```

`docs/topics/defaults.md`:

```diff
diff --git a/docs/topics/defaults.md b/docs/topics/defaults.md
index bcce334..1ec2445 100644
--- a/docs/topics/defaults.md
+++ b/docs/topics/defaults.md
@@ -266,7 +266,7 @@ RetroArch, on both:
 | snapdragon-8-gen-2 | `snapdragon_8_gen_2` | `auto` | `1.5` | `4`; `2` for ARMSX2 and hakuX |
 
 - **The targets and ceilings are the user's choice, and unmeasured:** no check says that a chip keeps up at them.
-- **ARMSX2's and hakuX's ceilings** wait for their by-hand lines.
+- **ARMSX2 and hakuX** are set by hand, so `plan` lists the scale only where it isn't the 1x each starts at.
 - **On a chipset in neither family,** no app's scale is set. `display.resolution_scale: auto` in your config then reaches the
   height the picture is shown at, up to 8.
 - **Vulkan is RetroArch's alone:** every other app keeps its own backend. Its two cores that need OpenGL ES,
```

`docs/topics/devices.md`:

```diff
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index f613bc9..be4d705 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -217,6 +217,7 @@ ES-DE's gamelists, on the Nova; those from 19 on wait on the RP5, where each app
 | 51 | Where DuckStation takes its BIOS | Find the BIOS setting, and whether it takes a folder or a file. | Its line names the folder and no more. |
 | 52 | RetroArch's two OpenGL ES cores start under Vulkan | With `video_driver = "vulkan"`, start an N64 game (mupen64plus_next) and a Saturn game (yabasanshiro) on a device of each chipset family: each shows its picture. | `display.backend: vulkan` isn't a chipset's default for RetroArch, or those two cores get a driver of their own. |
 | 53 | RetroArch shows the whole multiple the rule names | On the RP5 with `display.integer_scale: true`, start a Game Boy game and measure its picture in a screenshot: 1120x1008, 7x, as `plan` said. RetroArch may be given less than the 1920x1080 the rule goes by, inside the system bars. | The rule goes by the size RetroArch is given, and the model probe stores that. |
+| 54 | ARMSX2's and hakuX's display lines lead to the setting | Set `display.aspect: "4:3"` and `display.resolution_scale: 2` for both and follow `plan`'s lines: each screen, label and value is there as written. Nobody has seen them on a device. | The scanner's reading of that screen is wrong, and is fixed from the source. |
 
 ### Results
 
```

`docs/topics/scanning.md`:

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 6e83844..9db12f7 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -403,7 +403,7 @@ Each route:
 | route | holds | checked |
 |---|---|---|
 | `file` | `file`, `key` (a key path; a one-name path may be written as a string), `encoder` ([writing.md](writing.md#encoders-and-formats)); `values`, required for an enum setting | `file` and `key` as for `binds`; `values` as below |
-| `by_hand` | `where`: where the setting is in the app; optionally `values`, and `file` and `key` for a setting whose key the scan labels: `where` is then the screen it's on, and `plan` adds the key's label and the value's | text; `file` and `key` as for `binds`, with a `label`; `values` as below |
+| `by_hand` | `where`: where the setting is in the app; optionally `values`, and `file` and `key` for a setting whose key the scan labels: `plan` then gives the key's label and the value's, under its `menu_path`, or under `where`, the screen it's on, for a key without one | text; `file` and `key` as for `binds`, with a `label`; `where` exactly when the key has no `menu_path`; `values` as below |
 | `import` | `file`: what reap writes for the app to import; `start: tap`, or `intent: <action>` for an intent the app exports | the shape only; **provisional** until the gate |
 | `automation` | `actions`: a non-empty list of adb steps; optionally `check`: what to look for on the screen afterwards | the shape only; **provisional** until the gate |
 
@@ -479,7 +479,7 @@ The vocabularies are closed in `reap.appdata`, as the stored scan's are:
   typed: melonDS's resolution scale of 3 is `Settings > Video: Internal resolution = 3x native (768x576)`. Its `values`, required for an enum setting,
   each name one the key can hold. One of the setting's may be missing where nothing the app calls a value of that key is
   that word: melonDS's renderer is `Software` or `OpenGL`, so `plan` notes `melonds display.backend: it has no vulkan`, and a
-  release that adds one makes the missing entry an error. A scan in which such a key has lost its label is Broken.
+  release that adds one makes the missing entry an error. A scan in which such a key has lost its label or its `menu_path` is Broken.
 
 A mapping line is written only when the match is certain, meaning the key's name or label names the
 setting. Otherwise, ask the user, giving the key, its label, and its file and line.
@@ -960,7 +960,7 @@ The report has these sections:
 - **Scanner problem:** fix the scanner. There's no comparison until it's fixed, but for a core's name: where only a frame
   can't be read, the name is still compared.
 - **Broken:** a key a mapping uses has gone, or, with no stored scan yet, isn't in the scan; or one a by-hand route names
-  has lost its label. Give that
+  has lost its label or its `menu_path`. Give that
   setting another route, or ask the user.
 - **New, Gone, Changed:** candidates for a route. A New or Changed item gives its file and line.
 - **No change:** accept the release.
```

`docs/topics/settings.md`:

```diff
diff --git a/docs/topics/settings.md b/docs/topics/settings.md
index 5159f15..ccb7db6 100644
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -192,7 +192,8 @@ What each app allows is in its stored scan and mapping ([scanning.md](scanning.m
 - **What each app takes** is in its mapping ([scanning.md](scanning.md#appyaml-the-mapping)). RetroArch takes the shape, whole steps, the
   filter and the backend; Dolphin the shape, the backend and the scale; PPSSPP the shape (`original` or `stretch`), the
   filter, the backend and the scale; Flycast the filter, the backend and the scale. melonDS and WatermelonDS take the
-  filter, the backend and a scale of your own, by hand. A RetroArch core's own resolution is
+  filter, the backend and a scale of your own, by hand; ARMSX2 the shape, the filter, the backend and the scale, and hakuX
+  the shape, the filter (`bilinear` alone) and the scale, by hand too. A RetroArch core's own resolution is
   one of its options, which reap doesn't write yet.
 - **`filter`, `backend` and `resolution_scale` have no built-in default:** each app keeps its own until you set one
   ([A setting with no default](#a-setting-with-no-default)).
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: one more than before.
- [ ] **Step 6: Commit:** `git commit -m "ARMSX2 and hakuX list their display settings by hand, where each app's own settings screen has them"`
- [ ] **Step 7: Take the closed lines out of `tasks/backlog.md`:** plan 3's on an app's own largest scale, on a by-hand value that
  is the app's default, and on a by-hand line whose key loses its `menu_path`; and plan 2's on ARMSX2's and hakuX's `null`. The one
  on giving melonDS's and WatermelonDS's readers a `menu_path` stays. Commit: `git commit -m "backlog: what display plan 4's last task closed"`

---

## After the last task that can run

- [ ] Read every changed file end to end, and say in the task file: naming, structure, leftovers, and whether the goal is met.
- [ ] A fresh reviewer on Opus reads the whole branch against this plan and the design's sections 4 to 7.
- [ ] Update `tasks/2026-12-23-display-4-settings-plan.md`; one line in `tasks/backlog.md` for each thing left over.
- [ ] Merging is the orchestration session's, on the user's word.

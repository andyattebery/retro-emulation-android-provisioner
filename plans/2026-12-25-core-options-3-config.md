# Core Options, Piece 3, Options in the Config: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. The implementer commits each task on this branch.

**Goal:** a config names a core's own options, for the core or for one system on it; reap checks them, shows them and lists what a core has.
Nothing is written to a device.

**Architecture:** `CoreOption` (`reap.appdata`) says what a config's value means for it. `reap.config.validate` checks a core's options in each
tier and a system's in the merged config, `reap.config.options` holds what is asked of the merged ones, and `resolve` puts each value in the core's own
word. `reap config show`, the new `reap config options` and the settings step's notes read that.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest.

**Spec:** `plans/2026-12-25-core-options-design.md`, section 1 and piece 3 of "The pieces". The docs are already written, on this branch:
`docs/topics/settings.md`, "A core's options", is what the code has to do.

**Not in this plan:** writing an option, and the rule for a device that disagrees with the config (piece 4); a setting that reaches an option, and which of
the two wins (piece 6); fbneo's, mame2003_plus's and neocd's options (piece 7).

**Status:** run 2026-12-25, all five tasks; the record is `tasks/2026-12-25-core-options-config.md`. The blocks below are what Tasks 1 to 4 built
(`bfdce3e` to `400d5b5`). The review's fixes came after them (`cf4eb8f`, `5b915ca`) and changed `cores.py`, `validate.py`, `options.py`, their tests and four docs, so for the
code read the branch. What no longer holds here: `CoreOption.check` takes the core's name too; `true` or `false` that means no choice isn't told to quote it; a number that is
no choice gets the choice it stands for (`'4:3'`, `150%`) before any word about quotes; an unknown core or option gets more to go on.

**Before the run:** the code below was run in a scratch copy, commit by commit: the suite passes after each task on 3.13, and at the end on 3.13 and
3.11. `reap plan` ran from it against the tests' simulated Nova with the real pack and buildbot.

**Pre-flight, 2026-12-25,** by a fresh agent on a copy of its own: every diff applied and every expected result came as written; no Critical
finding, three Important and nine Minor. Fixed below: a core named in another case, which on macOS and Windows opened the other core's file
and stopped with an error about it; a choice with a bracket of its own, which read as a choice and its menu word (88 choices in 15 options); two tests
that didn't test what they said; a choice YAML can't read bare; the command's name in the long-list error; a line break or a double quote in an open
option; a character Windows's code page lacks, where output is piped; a second message after a wrong core; a parameter's name. 56
deliberate breakages: 20 were caught by no test, and 12 of those are now. The other 8 change nothing a user would miss (the order of a list, the
limit's exact size). Left: an unquoted date gets no hint to quote it, and no choice is a date (the backlog has the same of raw keys).

**The backlog lines that touch these files** (`tasks/backlog.md` at `c411eaf`), from the pre-flight:

- Settled by this plan: line 262 (`_check_options`' old refusal), and the config's part of line 493 (the seven pieces).
- Considered, and left as they are: 616 (`_hint` is in two places; the close match of a value is a third), 634 (`reap doctor` says `ok config` without
  merging the tiers, so a system's wrong option passes it, as a wrong `core` does), 260 (`render`'s `secret` defaults to none), 689 (a retyped value
  refused with no hint).
- Of core options, for other pieces: 188, 274, 400, 497, 500, 503, 506, 508, 874, 1020 to 1044.
- Of the same files, on other matters: 120, 122, 125, 127, 133, 144, 154, 368, 380, 485, 530, 541, 544, 547, 566, 568, 570, 580, 627, 781, 795, 892, 988, 991,
  1016 (code); 15, 65, 87, 137, 176, 218, 227, 331, 414, 416, 604, 625, 645, 723, 725, 809, 980 (docs).

## How it works

```
 cores.<core>.options ─────► validate_layer, each tier ──┐      against that core's stored options
 systems.<system>.options ─► the form only               │
                                  │                      ▼
                              merge ──► validate_resolved ──► settle ──► Resolved.values, in the core's own words
                                        a system's, against      │
                                        the core it runs on      ├─► reap config show    a row each; (unused) by unused_options
                                                                 └─► the settings step   one note, and one for each unused one of yours
 data/cores/<core>.scan.json ──► listing ──► reap config options <core>   no device, no config.yaml
```

## Decided here, each small

- **`CoreOption.check`, beside `Setting.check` and `check_raw_value`:** the three say what is wrong with a value in the same words, with the same hint
  about quotes.
- **A system's options are checked only once the tiers have merged,** since its core may come from any tier. A mistake in a profile for another
  device waits for that device, as one in `core` does.
- **The merged config holds the core's own word** (`off` becomes `disabled`), so `config show` says what piece 4 will write.
- **A hexadecimal number is refused with the hint,** as `4:3` is. A raw key's is too.
- **An unused option's value isn't checked:** nothing would use the answer.
- **An option of another core named under `cores.<core>` is refused,** and the error says whose it is. The design excuses only a system's.
- **A choice with a bracket of its own is shown in quotes,** since the listing puts the menu's word in brackets.
- **An open option takes any text but a line break or a double quote:** RetroArch's options file can't hold them, as `retroarch.cfg` can't.
- **An error gives the whole list of choices up to 800 characters,** then the count and the command. Four options of 687 have a longer list.
- **`reap config options` reads no config,** so it works while `config.yaml` has the mistake you are looking up. Piped on Windows it prints `?` for a
  character the code page lacks (mGBA has one), and so does every command.
- **`commands/config_show.py` becomes `commands/config.py`:** one module per command, and `config` now has two actions.
- **The note that options aren't written stands for any option in the merged config,** an unused one included.

## Global Constraints

- `docs/` holds current facts only, and is already changed: a task touches it only if the code can't do what it says.
- No stored file changes, and no `format` number. No golden, snapshot or expected-output test. No test needs the network.
- Nothing is written to a device, and `plan` lists no `set` line for an option.
- `src/reap/scan/` isn't touched. Nothing personal in `tasks/` or `plans/`. No device.
- `tests/test_architecture.py` enforces the layers: `reap.appdata` (1) imports nothing of `reap.config` (2).
- Git: `git add` the named files and `git commit -m "<subject>"` on this branch only. A subject line only: no body, no trailers. Never push, merge, rebase,
  reset or stash.
- The whole suite before each commit, on both Pythons at once, split over workers:
  `uv run --isolated --with pytest-xdist --python 3.13 pytest -q -n 7` and the same with `--python 3.11`.

## Review Focus

1. A value YAML changed before reap saw it (`4:3`, `0xd420`, `off`, `1.10`): matched where the choice is a plain number or a yes or no, else refused
   with the hint (Task 1, `test_a_value_means_the_choice_you_would_expect`; Task 2, `test_a_config_file_with_options_loads`).
2. A choice copied from `reap config options` into a config: means that choice, for every choice shipped (Task 1, `test_every_shipped_choice_typed_as_reap_shows_it…`).
3. A profile that switches a system's core or emulator away from the one its options are for: loads, and says what is unused (Task 2,
   `test_an_option_of_a_core_the_system_no_longer_runs_on_is_unused`).
4. The menu's word, or another case, in place of the core's: refused, with the choice meant (Task 1, `test_a_wrong_value_gets_the_list_and_the_likely_choice`).
5. Looking an option up while `config.yaml` is broken and nothing is plugged in (Task 3, `test_config_options_needs_no_device_and_no_good_config`).

---

### Task 1: What a value means

**Files:** Modify `src/reap/appdata/cores.py`, `src/reap/appdata/apps.py`. Create `tests/test_core_option_values.py`

**Interfaces:**
- Consumes: `CoreOption`, `Apps.core(core) -> StoredCore | None`, `_QUOTE_IT`, all as they are
- Produces: `CoreOption.choice(value) -> str | None`, `CoreOption.check(value) -> str | None`, `CoreOption.typed(choice) -> str`, `Apps.cores() -> list[str]`

- [x] **Step 1: Apply the test files of the diff below,** then run `uv run pytest -q tests/test_core_option_values.py`. Expected: FAIL, `CoreOption` has no `choice`
- [x] **Step 2: Apply the rest of the diff**

````diff
diff --git a/src/reap/appdata/apps.py b/src/reap/appdata/apps.py
index 96560de..6c0ac66 100644
--- a/src/reap/appdata/apps.py
+++ b/src/reap/appdata/apps.py
@@ -62,9 +62,14 @@ class Apps:
     def core(self, core: str) -> StoredCore | None:
         """A core's stored facts, from cores/<core>.scan.json beside `apps_dir`; None when it has none."""
         if core not in self._cores:
-            self._cores[core] = load_core(self.apps_dir.parent / "cores", core)
+            # by the list, not by whether the file opens: where the file system ignores case, Gambatte's would
+            self._cores[core] = load_core(self.apps_dir.parent / "cores", core) if core in self.cores() else None
         return self._cores[core]
 
+    def cores(self) -> list[str]:
+        """Every core reap has stored facts of, by its name."""
+        return sorted(path.name.removesuffix(".scan.json") for path in (self.apps_dir.parent / "cores").glob("*.scan.json"))
+
     def shader_pack(self) -> ShaderFacts | None:
         """The shader facts reap ships, from the one file in shaders/ beside `apps_dir` (RetroArch's); None when there's
         none. The table of shader names is one app's pack's, so two files are refused. Loading takes about 0.08 s, so it
diff --git a/src/reap/appdata/cores.py b/src/reap/appdata/cores.py
index c5049b9..fdd194c 100644
--- a/src/reap/appdata/cores.py
+++ b/src/reap/appdata/cores.py
@@ -3,18 +3,29 @@ own options, written and refused the way the stored scan is."""
 
 from __future__ import annotations
 
+import difflib
 import json
+import re
 from dataclasses import dataclass, field
 from pathlib import Path
 from typing import Any
 
-from reap.appdata.common import _built, _json, _lines, _record, _text_field, _write_atomic
+import yaml
+
+from reap.appdata.common import _QUOTE_IT, _built, _json, _lines, _record, _text_field, _write_atomic
 from reap.appdata.native import Native, native_from, native_json
 from reap.errors import ConfigError
 
 # A core's stored facts, in data/cores/<core>.scan.json, read from its source by reap-scan cores.
 CORE_FORMAT = 1
 
+# The words a core's choices use for yes and no, in any case: what YAML's true and false are matched to.
+_YES = ("enabled", "on", "true", "yes")
+_NO = ("disabled", "off", "false", "no")
+_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)", re.ASCII)
+_UNWRITABLE = re.compile(r'["\r\n]')  # what a value in one of RetroArch's options files can't hold, as in retroarch.cfg
+_LISTED = 800  # the most characters of choices an error lists; a longer list is for `reap config options` to give
+
 
 @dataclass(frozen=True)
 class CoreSource:
@@ -56,6 +67,56 @@ class CoreOption:
         if not self.open and (len(names) < 2 or self.default not in names):
             raise ValueError("an option that isn't open has two choices or more, its default among them")
 
+    def choice(self, value: Any) -> str | None:
+        """The choice a config's value means, in the core's own word, or None where it means none
+        (docs/topics/settings.md#a-cores-options): text as it is, a number the one choice that reads as that number, and
+        true or false the one choice that is a word for yes or for no. An open option takes any text its file can hold."""
+        names = [name for name, _label in self.values]
+        if isinstance(value, str):
+            return value if value in names or (self.open and not _UNWRITABLE.search(value)) else None
+        if isinstance(value, bool):
+            found = [name for name in names if name.lower() in (_YES if value else _NO)]
+        elif isinstance(value, (int, float)):
+            found = [name for name in names if _NUMBER.fullmatch(name) and float(name) == value]
+        else:
+            return None
+        return found[0] if len(found) == 1 else None
+
+    def check(self, value: Any) -> str | None:
+        """What is wrong with a config's value for this option, or None when it means one of the choices."""
+        if self.choice(value) is not None:
+            return None
+        quote = _QUOTE_IT if isinstance(value, (bool, int, float)) else ""
+        if self.open and isinstance(value, str):
+            return "a value in RetroArch's options file can't hold a line break or a double quote"
+        if self.open:
+            return f"the core makes its choices when it runs, so reap takes any text, not {value!r}{quote}"
+        hint = f" (did you mean `{self.typed(meant)}`?)" if isinstance(value, str) and (meant := self._meant(value)) else ""
+        listed = ", ".join(self.typed(name) for name, _label in self.values)
+        if len(listed) > _LISTED:
+            listed = f"its {len(self.values)} choices, which `reap config options <core>` lists"
+        return f"expected one of {listed}, not {value!r}{hint}{quote}"
+
+    def _meant(self, value: str) -> str | None:
+        """The choice a text that is none was likely meant for: one in another case, one by the menu's word for it, or the
+        closest spelling."""
+        for name, label in self.values:
+            if value.casefold() in (name.casefold(), (label or name).casefold()):
+                return name
+        return next(iter(difflib.get_close_matches(value, [name for name, _label in self.values], n=1, cutoff=0.6)), None)
+
+    def typed(self, choice: str) -> str:
+        """A choice as you'd type it in config.yaml: quoted where YAML would read the bare word as something this option
+        doesn't match to it, such as '4:3', or would drop part of it, such as a space at its end; and quoted where it holds a
+        bracket, so that nobody takes 'mame (ym2612)' for a choice `mame` and a remark."""
+        style = "'" if "(" in choice else None
+        dumped = yaml.safe_dump([choice], default_style=style, default_flow_style=True, allow_unicode=True, width=float("inf")).strip()[1:-1]
+        try:
+            bare = yaml.safe_load(choice)
+        except yaml.YAMLError:  # such as *x: only quoted is it a text
+            return dumped
+        return choice if isinstance(bare, (bool, int, float)) and self.choice(bare) == choice else dumped
+
 
 def option_json(option: CoreOption) -> dict[str, Any]:
     data: dict[str, Any] = {"label": option.label, "default": option.default, "values": [list(choice) for choice in option.values]}
diff --git a/tests/test_core_option_values.py b/tests/test_core_option_values.py
new file mode 100644
index 0000000..c77fd87
--- /dev/null
+++ b/tests/test_core_option_values.py
@@ -0,0 +1,101 @@
+"""What a config's value means for one of a core's own options, and how a choice is typed (docs/topics/settings.md#a-cores-options)."""
+
+import pytest
+import yaml
+
+from reap.appdata import Apps, CoreOption
+from reap.config.user import _Loader
+
+
+def option(*choices, default=None, open=False, label="Label"):
+    values = tuple(each if isinstance(each, tuple) else (each, None) for each in choices)
+    return CoreOption(label, default if default is not None else values[0][0], values, open)
+
+
+SNES9X = {
+    "snes9x_aspect": option("4:3", "auto", "8:7"),
+    "snes9x_blend": option("disabled", "merge", ("blur", "Smoothed")),
+    "snes9x_speed": option("1.0", "2", "60"),
+}
+MGBA = {"mgba_gb": option("OFF", "ON", label="Game Boy"), "mgba_carts": option(default="none", open=True)}
+
+
+@pytest.mark.parametrize("choices, value, choice", [
+    (("disabled", "auto"), "auto", "auto"),
+    (("disabled", "auto"), "Auto", None),  # text as it is
+    (("50", "60"), 60, "60"),
+    (("50", "60"), 60.0, "60"),
+    (("1.0", "1.10"), 1, "1.0"),
+    (("1.0", "1.10"), 1.1, "1.10"),
+    (("+1", "-1"), 1, "+1"),
+    (("50", "60"), 55, None),
+    (("50", "60"), "60.0", None),
+    (("1", "1.0"), 1, None),  # two read as it
+    (("50%", "60%"), 50, None),
+    (("disabled", "auto"), False, "disabled"),
+    (("auto", "OFF", "On"), False, "OFF"),
+    (("auto", "OFF", "On"), True, "On"),
+    (("False", "True"), False, "False"),
+    (("False", "True"), True, "True"),
+    (("no", "yes"), False, "no"),
+    (("no", "yes"), True, "yes"),
+    (("off", "weak"), True, None),  # no word for yes
+    (("off", "disabled"), False, None),  # two words for no
+    (("0", "1"), False, None),
+    (("0", "1"), True, None),
+    (("a", "b"), None, None),
+    (("inf", "nan"), float("inf"), None),
+])
+def test_a_value_means_the_choice_you_would_expect(choices, value, choice):
+    assert option(*choices).choice(value) == choice
+
+
+def test_an_open_option_takes_any_text_and_its_own_listed_words():
+    cartridge = option("none", "60", "off", open=True)
+    assert cartridge.choice("Game (USA).crt") == "Game (USA).crt"
+    assert (cartridge.choice(60), cartridge.choice(False)) == ("60", "off")
+    assert cartridge.choice(5) is None and "takes any text, not 5; YAML reads" in cartridge.check(5)
+    for text in ('a "b"', "a\nb"):  # RetroArch's file has no way to hold them
+        assert cartridge.choice(text) is None and "can't hold a line break or a double quote" in cartridge.check(text)
+
+
+def test_a_wrong_value_gets_the_list_and_the_likely_choice():
+    blend = SNES9X["snes9x_blend"]
+    assert blend.check("blur") is None and blend.check(False) is None
+    assert blend.check("blurr") == "expected one of disabled, merge, blur, not 'blurr' (did you mean `blur`?)"
+    assert "(did you mean `blur`?)" in blend.check("smoothed")  # the menu's word for it
+    assert "(did you mean `disabled`?)" in blend.check("Disabled")
+    assert "did you mean" not in blend.check("xyz")
+    assert blend.check(3).endswith("so quote it") and blend.check(True).endswith("so quote it")
+    assert SNES9X["snes9x_aspect"].check(243).startswith("expected one of '4:3', auto, '8:7', not 243; YAML reads")
+    assert "(did you mean `'4:3'`?)" in SNES9X["snes9x_aspect"].check("4;3")  # as you would type it
+
+
+def test_a_very_long_list_is_left_to_the_command_that_gives_it():
+    many = option(*(f"palette number {n}" for n in range(200)))
+    message = many.check("palette numbr 7")
+    assert message.startswith("expected one of its 200 choices, which `reap config options <core>` lists, not") and "did you mean `palette number 7`?" in message
+
+
+@pytest.mark.parametrize("choice, typed", [
+    ("60", "60"), ("off", "off"), ("auto", "auto"), ("+25%", "+25%"),
+    ("4:3", "'4:3'"), ("0x1F", "'0x1F'"), ("null", "'null'"), ("ends in a space ", "'ends in a space '"),
+    ("mame (ym2612)", "'mame (ym2612)'"),  # quoted for the reader: a bracket is where the listing puts the menu's word
+    ("*x", "'*x'"), ("[x", "'[x'"),
+])
+def test_a_choice_has_quotes_only_where_it_needs_them(choice, typed):
+    assert option(choice, "other").typed(choice) == typed
+
+
+def test_a_core_is_found_by_its_exact_name_only():  # its file would open under another case where the file system ignores case
+    assert Apps().core("gambatte") is not None
+    assert Apps().core("Gambatte") is None and Apps().core("../apps/retroarch") is None and Apps().core("x" * 300) is None
+
+
+def test_every_shipped_choice_typed_as_reap_shows_it_means_that_choice():
+    apps = Apps()
+    for core in apps.cores():
+        for name, each in (apps.core(core).options or {}).items():
+            for choice, _label in each.values:
+                (value,) = yaml.load(f"[{each.typed(choice)}]", Loader=_Loader)
+                assert each.choice(value) == choice, (name, choice, value)
````

- [x] **Step 3: Run `uv run pytest -q tests/test_core_option_values.py`.** Expected: PASS. Then the whole suite on both Pythons (Global Constraints). Expected: no failure.
- [x] **Step 4: Commit:** `git add src/reap/appdata/cores.py src/reap/appdata/apps.py tests/test_core_option_values.py` and `git commit -m "core options: what a config's value means for an option, and how a choice is typed"`

### Task 2: Both maps, checked and shown

**Files:** Create `src/reap/config/options.py`, `tests/test_core_options.py`. Modify `src/reap/config/validate.py`, `resolve.py`, `show.py`, `src/reap/commands/config_show.py`, `tests/test_validate.py` (the test of the old refusal goes)

**Interfaces:**
- Consumes: Task 1's
- Produces: `options_of(core, apps)`, `owner(name, apps)`, `running_core(spec)`, `names_any(values)`, `unused_options(values, apps) -> dict[path, why]`, `settle(values, apps)`; `no_options(core, apps) -> str | None` in `validate`; `render(…, unused=())`

- [x] **Step 1: Apply the test files of the diff below,** then run `uv run pytest -q tests/test_core_options.py tests/test_validate.py`. Expected: FAIL, `reap.config.options` doesn't exist
- [x] **Step 2: Apply the rest of the diff**

````diff
diff --git a/src/reap/commands/config_show.py b/src/reap/commands/config_show.py
index e123617..1473e73 100644
--- a/src/reap/commands/config_show.py
+++ b/src/reap/commands/config_show.py
@@ -3,6 +3,7 @@
 from __future__ import annotations
 
 from reap.commands.common import add_device_options, load_configs, select
+from reap.config.options import unused_options
 from reap.config.resolve import resolve
 from reap.config.settings import secret_paths
 from reap.config.show import render
@@ -27,5 +28,6 @@ def run(ctx, args) -> int:
             file=ctx.err,
         )
     worked_out = answers(resolved, builtin.settings, builtin.apps)
-    print(render(resolved, secret_paths(resolved.values, builtin.apps), worked_out), file=ctx.out)
+    secret, unused = secret_paths(resolved.values, builtin.apps), unused_options(resolved.values, builtin.apps)
+    print(render(resolved, secret, worked_out, unused), file=ctx.out)
     return 0
diff --git a/src/reap/config/options.py b/src/reap/config/options.py
new file mode 100644
index 0000000..410f8d2
--- /dev/null
+++ b/src/reap/config/options.py
@@ -0,0 +1,57 @@
+"""The cores' own options in a merged config (docs/topics/settings.md#a-cores-options): which core has one, which of a
+system's are unused, and each value as its core's own word."""
+
+from __future__ import annotations
+
+from typing import Any, Iterator
+
+from reap.appdata import Apps, CoreOption
+
+
+def options_of(core: str | None, apps: Apps) -> dict[str, CoreOption]:
+    """A core's stored options; empty for no core, and for one reap knows no options of."""
+    stored = apps.core(core) if core else None
+    return (stored.options if stored is not None else None) or {}
+
+
+def owner(name: str, apps: Apps) -> str | None:
+    """The core of reap's that has an option of this name, or None."""
+    return next((core for core in apps.cores() if name in options_of(core, apps)), None)
+
+
+def running_core(spec: dict[str, Any]) -> str | None:
+    """The core a system of the merged config runs on; None for one that isn't on RetroArch, whose `core` is ignored."""
+    return spec.get("core") if spec.get("emulator") == "retroarch" else None
+
+
+def _named(values: dict[str, Any], kind: str) -> Iterator[tuple[str, dict[str, Any], str, Any]]:
+    """Each option under `kind` (cores or systems) of the merged config: the core or system, its entry, the name, the value."""
+    for key, spec in (values.get(kind) or {}).items():
+        for name, value in (spec.get("options") or {}).items():
+            yield key, spec, name, value
+
+
+def names_any(values: dict[str, Any]) -> bool:
+    """Whether the merged config names a core option at all."""
+    return any(True for kind in ("cores", "systems") for _each in _named(values, kind))
+
+
+def unused_options(values: dict[str, Any], apps: Apps) -> dict[tuple[str, ...], str]:
+    """The path of each system's option that does nothing, and why: another core than the system's has it, or the system
+    isn't on RetroArch. The config is a checked one, so some core has each."""
+    unused = {}
+    for system, spec, name, _value in _named(values, "systems"):
+        core = running_core(spec)
+        if name not in options_of(core, apps):
+            runs = f"runs on {core}" if core else f"runs in {spec.get('emulator')}, not RetroArch"
+            unused[("systems", system, "options", name)] = f"it is an option of {owner(name, apps)}, and the system {runs}"
+    return unused
+
+
+def settle(values: dict[str, Any], apps: Apps) -> None:
+    """Each option in use in a checked config, put in its core's own word for the value. An unused one stays as typed."""
+    for kind in ("cores", "systems"):
+        for key, spec, name, value in list(_named(values, kind)):
+            option = options_of(key if kind == "cores" else running_core(spec), apps).get(name)
+            if option is not None:
+                spec["options"][name] = option.choice(value)
diff --git a/src/reap/config/resolve.py b/src/reap/config/resolve.py
index b2c40ef..cdfdd30 100644
--- a/src/reap/config/resolve.py
+++ b/src/reap/config/resolve.py
@@ -9,6 +9,7 @@ from typing import Any
 from reap.config.builtin import Builtin
 from reap.config.match import chipset_family, match_tier, matches
 from reap.config.merge import Layer, merge_layers
+from reap.config.options import settle
 from reap.config.validate import NO_SET, check_chipsets, validate_resolved
 from reap.device.facts import DeviceFacts
 from reap.errors import ConfigError
@@ -102,6 +103,8 @@ def resolve(builtin: Builtin, user: dict, facts: DeviceFacts) -> Resolved:
     # a look one of your tiers touches is checked against the shader facts; the built-in ones are a test's to check
     touched = {path[1] for path in yours if path[0] == "shaders" and len(path) > 1}
     validate_resolved(
-        merged.values, f"config for {facts.serial}", settings=builtin.settings, pack=builtin.apps.shader_pack, names=touched
+        merged.values, f"config for {facts.serial}", settings=builtin.settings, pack=builtin.apps.shader_pack, names=touched,
+        stored=builtin.apps,
     )
+    settle(merged.values, builtin.apps)
     return Resolved(merged.values, merged.sources, family, tuple(layer.label for layer in layers), yours)
diff --git a/src/reap/config/show.py b/src/reap/config/show.py
index b91cdca..85373e7 100644
--- a/src/reap/config/show.py
+++ b/src/reap/config/show.py
@@ -2,7 +2,7 @@
 
 from __future__ import annotations
 
-from collections.abc import Mapping
+from collections.abc import Collection, Mapping
 from types import MappingProxyType
 from typing import Any, Iterator
 
@@ -62,10 +62,12 @@ def render(
     resolved: Resolved,
     secret: set[tuple[str, ...]] | frozenset[tuple[str, ...]] = frozenset(),
     answers: Mapping[tuple[str, ...], str] = MappingProxyType({}),
+    unused: Collection[tuple[str, ...]] = (),
 ) -> str:
     """One row per leaf, and one for each block of a model's facts: its path, its value, and the tier that set it. A path in
     `secret` (a raw key the stored scan marks secret: reap.config.settings.secret_paths) shows (secret) in place of
-    its value. `answers` is what a value reap works out comes to (reap.settings.rules.answers), shown after it."""
+    its value. `answers` is what a value reap works out comes to (reap.settings.rules.answers), shown after it. `unused` is the
+    systems' options that do nothing (reap.config.options.unused_options)."""
     rows = []
     for path, value in _leaves(resolved.values):
         if path in secret:
@@ -73,7 +75,7 @@ def render(
         elif path in MODEL_ROWS:
             text = MODEL_ROWS[path](value)
         else:
-            text = _text(value) + (" (unused)" if _unused(path, resolved) else "")
+            text = _text(value) + (" (unused)" if path in unused or _unused(path, resolved) else "")
             text += f" ({answers[path]})" if path in answers else ""
         rows.append((".".join(path), text, resolved.sources.get(path, "")))
     key_width = max((len(r[0]) for r in rows if len(r[0]) <= KEY_WIDTH_MAX), default=0)
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index d2bcdc4..8841599 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -10,6 +10,7 @@ from typing import Any, Callable, Collection, Iterable
 from reap.appdata import (
     NO_SHADER,
     Apps,
+    CoreOption,
     Setting,
     ShaderFacts,
     UnusablePreset,
@@ -27,6 +28,7 @@ from reap.appdata import (
     shader_name,
 )
 from reap.config.match import match_tier
+from reap.config.options import options_of, owner, running_core
 from reap.errors import ConfigError
 
 TOP_KEYS = (
@@ -45,7 +47,7 @@ MOVED_KEYS = {("obtainium", "install"): "apps.obtainium.install"}  # still unkno
 GONE_KEYS = {("pack", "variant"): "the pack has shipped one file since v8.0.0; remove this key"}
 ENTRY_KEYS = {
     "chipsets": ("description", "soc_models"),
-    "systems": ("enabled", "emulator", "core", "settings"),
+    "systems": ("enabled", "emulator", "core", "settings", "options"),
     "apps": ("pack_id", "package", "source", "install", "hold", "settings", "raw", "data_folder"),
     "cores": ("builds", "settings", "options"),
 }
@@ -189,7 +191,7 @@ def _check_entries(kind, value, path, problems, *, user, system_ids, settings, a
             elif key == "raw":
                 _check_raw(val, here, name, problems, apps)
             elif key == "options":
-                _check_options(val, here, problems)
+                _check_options(val, f"{here}.options", problems, core=name if kind == "cores" else None, apps=apps)
             elif key == "data_folder":
                 _check_data_folder(val, here, name, problems, apps)
 
@@ -361,12 +363,58 @@ def _check_raw_level(level, path, prefix, facts, file, paths, problems, format,
             problems.unknown(path, part, sorted(nexts))
 
 
-def _check_options(value, here, problems) -> None:
-    """`cores.<core>.options`: a map, refused for now: nothing checks one against the core's stored options, or writes it."""
+def no_options(core: str, apps: Apps) -> str | None:
+    """Why reap knows no options of a core, or None when it knows them."""
+    stored = apps.core(core)
+    if stored is None:
+        return f"reap has no facts of a core `{core}`, so it knows none of its options{_hint(core, apps.cores())}"
+    if stored.options is None:
+        return f"reap doesn't know `{core}`'s options: the core builds its list of them as it runs, which reap can't read yet"
+    return None
+
+
+def _no_such_option(name: str, core: str, options: dict[str, CoreOption], apps: Apps) -> str:
+    whose = owner(name, apps)
+    return f"`{name}` isn't an option of `{core}`" + (f"; it is one of `{whose}`'s" if whose else _hint(name, options))
+
+
+def _check_options(value, path, problems, *, core, apps) -> None:
+    """One tier's `cores.<core>.options`, each option and its value checked against the core's stored options, or, with
+    `core` None, its `systems.<system>.options`, of which only the form is: which core the system runs on is known
+    once the tiers have merged (_system_options)."""
     if not isinstance(value, dict):
-        problems.add(f"{here}.options: expected a map")
-    else:
-        problems.add(f"{here}.options: core options aren't read yet (the core's stored facts hold none), so cores take no options yet")
+        problems.add(f"{path}: expected a map")
+        return
+    if core is not None and value and (why := no_options(core, apps)) is not None:
+        problems.add(f"{path}: {why}")
+        return
+    options = options_of(core, apps)
+    for name, val in value.items():
+        if not isinstance(name, str):
+            problems.add(f"{path}: names must be text; quote `{name}`")
+        elif not isinstance(val, (str, bool, int, float)):
+            problems.add(f"{path}.{name}: expected text, a number, or true or false")
+        elif core is not None and name not in options:
+            problems.add(f"{path}: {_no_such_option(name, core, options, apps)}")
+        elif core is not None and (message := options[name].check(val)) is not None:
+            problems.add(f"{path}.{name}: {message}")
+
+
+def _system_options(path: str, spec: dict, problems: _Problems, apps: Apps) -> None:
+    """A system's options in the merged config, against the core it runs on. One that another core has is unused, not an
+    error (reap.config.options.unused_options), as is any on a system that isn't on RetroArch; a name no core has is refused."""
+    core = running_core(spec)
+    options = options_of(core, apps)
+    for name, value in spec["options"].items():
+        if name in options:
+            if (message := options[name].check(value)) is not None:
+                problems.add(f"{path}.{name}: {message}")
+        elif owner(name, apps) is None:
+            if core is None:
+                every = [each for one in apps.cores() for each in options_of(one, apps)]
+                problems.add(f"{path}: `{name}` isn't an option of any core reap knows{_hint(name, every)}")
+            else:
+                problems.add(f"{path}: {no_options(core, apps) or _no_such_option(name, core, options, apps)}")
 
 
 def _check_data_folder(value, here, app, problems, apps) -> None:
@@ -505,11 +553,14 @@ def validate_resolved(
     *,
     pack: Callable[[], ShaderFacts | None] | None = None,
     names: Collection[str] = (),
+    stored: Apps | None = None,
 ) -> None:
-    """Check one device's merged config. `settings` is the settings list; None means the shipped one. `names` are the
+    """Check one device's merged config. `settings` is the settings list, and `stored` holds the cores' facts that a system's
+    options are checked against; None means the shipped ones. `names` are the
     looks of the table of shader names to check against the shader facts, which `pack` loads: those one of your tiers
     touches. The built-in table is the same on every run, so a test checks it, not each run."""
     settings = load_settings() if settings is None else settings
+    stored = Apps(settings=settings) if stored is None else stored
     problems = _Problems(where)
     table = values.get("shaders") or {}
     for name, entry in table.items():
@@ -535,8 +586,12 @@ def validate_resolved(
             core = spec.get("core")
             if not core:
                 problems.add(f"systems.{system}: RetroArch needs a `core`")
+                continue  # with no core, or no such core, nothing can say which options it has
             elif core not in cores:
                 problems.add(f"systems.{system}.core: `{core}` is not a core{_hint(core, cores)}")
+                continue
+        if spec.get("options"):
+            _system_options(f"systems.{system}.options", spec, problems, stored)
     for key, spec in apps.items():
         if not {"pack_id", "source", "package"} & spec.keys():  # a package alone: from extra-apks/ only
             problems.add(f"apps.{key}: needs a pack_id, a source, or a package (for an app that comes only from extra-apks/)")
diff --git a/tests/test_core_options.py b/tests/test_core_options.py
new file mode 100644
index 0000000..3d2aa2b
--- /dev/null
+++ b/tests/test_core_options.py
@@ -0,0 +1,167 @@
+"""The cores' own options in a config (docs/topics/settings.md#a-cores-options): the checks on each tier and on the merged config,
+and `reap config show`. Made-up cores, but where a command loads the shipped facts."""
+
+import io
+from dataclasses import replace
+
+import pytest
+
+from reap import cli
+from reap.appdata import Apps, CoreSource, StoredCore, save_core
+from reap.config.options import unused_options
+from reap.config.resolve import resolve
+from reap.config.show import render
+from reap.config.user import load_user
+from reap.config.validate import validate_layer
+from reap.errors import ConfigError
+from tests.fakes import FakeAdb, FakeDevice
+from tests.test_core_option_values import MGBA, SNES9X
+from tests.test_resolve import BUILTIN, thor
+
+IDS = set(BUILTIN.defaults["systems"])
+
+
+@pytest.fixture
+def apps(tmp_path):
+    for core, options in (("snes9x", SNES9X), ("mgba", MGBA), ("fbneo", None)):
+        save_core(tmp_path / "cores", StoredCore(core, CoreSource("u", "master", "c"), core, {}, options))
+    return Apps(tmp_path / "apps", BUILTIN.settings)
+
+
+@pytest.fixture
+def builtin(apps):
+    cores = {core: {"builds": [{"id": core}]} for core in ("snes9x", "mgba", "fbneo")}
+    return replace(BUILTIN, defaults={**BUILTIN.defaults, "cores": cores}, apps=apps)
+
+
+def problems(data, apps):
+    with pytest.raises(ConfigError) as info:
+        validate_layer(data, "config.yaml", user=True, system_ids=IDS, apps=apps)
+    return str(info.value)
+
+
+def refused(builtin, user):
+    with pytest.raises(ConfigError) as info:
+        resolve(builtin, user, thor())
+    return str(info.value)
+
+
+# A tier
+
+
+def test_a_cores_options_are_checked_in_every_tier(apps):
+    good = {"options": {"snes9x_blend": False, "snes9x_speed": 60}}
+    validate_layer({"cores": {"snes9x": good}, "profiles": [{"name": "a", "match": {"model": "M"}, "cores": {"snes9x": good}}]},
+                   "config.yaml", user=True, system_ids=IDS, apps=apps)
+    message = problems({"cores": {"snes9x": {"options": {"snes9x_blnd": "blur", "snes9x_blend": "x", "mgba_gb": True}}},
+                        "profiles": [{"name": "a", "match": {"model": "M"}, "cores": {"mgba": {"options": {"mgba_gb": 1}}}}]}, apps)
+    assert "cores.snes9x.options: `snes9x_blnd` isn't an option of `snes9x` (did you mean `snes9x_blend`?)" in message
+    assert "cores.snes9x.options.snes9x_blend: expected one of" in message
+    assert "cores.snes9x.options: `mgba_gb` isn't an option of `snes9x`; it is one of `mgba`'s" in message
+    assert "profiles[0].cores.mgba.options.mgba_gb: expected one of" in message
+
+
+def test_a_core_reap_knows_no_options_of_is_refused_with_why(apps):
+    validate_layer({"cores": {"fbneo": {"options": {}}, "snes9": {"options": {}}}}, "config.yaml", user=True, system_ids=IDS, apps=apps)
+    message = problems({"cores": {"fbneo": {"options": {"a": "b"}}, "snes9": {"options": {"a": "b"}}}}, apps)
+    assert "cores.fbneo.options: reap doesn't know `fbneo`'s options: the core builds its list of them as it runs" in message
+    assert "cores.snes9.options: reap has no facts of a core `snes9`, so it knows none of its options (did you mean `snes9x`?)" in message
+
+
+@pytest.mark.parametrize("kind, name", [("cores", "snes9x"), ("systems", "nintendo_snes")])
+def test_options_are_a_map_of_names_to_plain_values(apps, kind, name):
+    assert f"{kind}.{name}.options: expected a map" in problems({kind: {name: {"options": "x"}}}, apps)
+    message = problems({kind: {name: {"options": {"snes9x_blend": ["blur"], "snes9x_aspect": None, 60: "x"}}}}, apps)
+    assert f"{kind}.{name}.options.snes9x_blend: expected text, a number, or true or false" in message
+    assert f"{kind}.{name}.options.snes9x_aspect: expected text, a number, or true or false" in message
+    assert f"{kind}.{name}.options: names must be text; quote `60`" in message
+
+
+def test_a_systems_options_wait_for_the_tiers_to_merge(apps):  # its core may come from another one
+    validate_layer({"systems": {"nintendo_snes": {"options": {"nobodys": "x"}}}}, "config.yaml", user=True, system_ids=IDS, apps=apps)
+
+
+# The merged config
+
+
+def test_both_maps_merge_through_the_tiers_and_hold_the_cores_own_words(builtin):
+    user = {
+        "cores": {"snes9x": {"options": {"snes9x_blend": "merge", "snes9x_speed": 1}}},
+        "systems": {"nintendo_snes": {"options": {"snes9x_blend": "blur"}}},
+        "profiles": [{"name": "t", "match": {"model": "TestThor"}, "cores": {"snes9x": {"options": {"snes9x_blend": False}}},
+                      "systems": {"nintendo_snes": {"options": {"snes9x_speed": 60}}}}],
+    }
+    resolved = resolve(builtin, user, thor())
+    assert resolved.values["cores"]["snes9x"]["options"] == {"snes9x_blend": "disabled", "snes9x_speed": "1.0"}
+    assert resolved.values["systems"]["nintendo_snes"]["options"] == {"snes9x_blend": "blur", "snes9x_speed": "60"}
+    assert resolved.sources[("cores", "snes9x", "options", "snes9x_blend")] == 'config.yaml profile "t" (model)'
+    assert resolved.sources[("cores", "snes9x", "options", "snes9x_speed")] == "config.yaml top level"
+    assert user["cores"]["snes9x"]["options"]["snes9x_speed"] == 1  # the config you wrote isn't changed
+    assert unused_options(resolved.values, builtin.apps) == {}
+
+
+def test_a_systems_options_are_checked_against_the_core_the_tiers_give_it(builtin):
+    systems = {"nintendo_snes": {"options": {"snes9x_blend": "x", "snes9x_blnd": "blur"}}}
+    message = refused(builtin, {"systems": systems})
+    assert "systems.nintendo_snes.options.snes9x_blend: expected one of disabled, merge, blur, not 'x'" in message
+    assert "systems.nintendo_snes.options: `snes9x_blnd` isn't an option of `snes9x` (did you mean `snes9x_blend`?)" in message
+
+
+@pytest.mark.parametrize("switch, why", [
+    ({"core": "mgba"}, "it is an option of snes9x, and the system runs on mgba"),
+    ({"core": "fbneo"}, "it is an option of snes9x, and the system runs on fbneo"),
+    ({"emulator": "azahar"}, "it is an option of snes9x, and the system runs in azahar, not RetroArch"),
+])
+def test_an_option_of_a_core_the_system_no_longer_runs_on_is_unused(builtin, switch, why):
+    profile = {"name": "t", "match": {"model": "TestThor"}, "systems": {"nintendo_snes": switch}}
+    user = {"systems": {"nintendo_snes": {"options": {"snes9x_blend": "not a choice"}}}, "profiles": [profile]}
+    resolved = resolve(builtin, user, thor())
+    path = ("systems", "nintendo_snes", "options", "snes9x_blend")
+    unused = unused_options(resolved.values, builtin.apps)
+    assert unused == {path: why}
+    (row,) = [line for line in render(resolved, unused=unused).splitlines() if line.startswith("systems.nintendo_snes.options")]
+    assert " ".join(row.split()[1:]) == "not a choice (unused) config.yaml top level"
+
+
+@pytest.mark.parametrize("switch, why", [
+    ({}, "`nobodys` isn't an option of `snes9x`"),
+    ({"core": "fbneo"}, "reap doesn't know `fbneo`'s options"),
+    ({"emulator": "azahar"}, "`nobodys` isn't an option of any core reap knows"),
+])
+def test_a_name_no_core_has_is_refused_wherever_the_system_runs(builtin, switch, why):
+    message = refused(builtin, {"systems": {"nintendo_snes": {**switch, "options": {"nobodys": "x"}}}})
+    assert f"systems.nintendo_snes.options: {why}" in message
+
+
+def test_a_misspelt_name_gets_the_closest_of_every_core_where_the_system_has_none(builtin):
+    message = refused(builtin, {"systems": {"nintendo_snes": {"emulator": "azahar", "options": {"mgba_cart": "x"}}}})
+    assert "`mgba_cart` isn't an option of any core reap knows (did you mean `mgba_carts`?)" in message
+
+
+@pytest.mark.parametrize("core, why", [("snes9y", "`snes9y` is not a core (did you mean `snes9x`?)"), ("", "RetroArch needs a `core`")])
+def test_a_wrong_core_is_the_only_thing_said_of_its_system(builtin, core, why):
+    message = refused(builtin, {"systems": {"nintendo_snes": {"core": core, "options": {"nobodys": "x"}}}})
+    assert why in message and "options" not in message
+
+
+# The config file and `reap config show`
+
+
+def test_config_show_gives_each_option_with_its_tier(tmp_path):
+    (tmp_path / "config.yaml").write_text(
+        "cores: {gambatte: {options: {gambatte_gb_colorization: off}}}\n"
+        "systems: {sega_game_gear: {options: {genesis_plus_gx_lcd_filter: on, gambatte_gb_colorization: internal}}}\n", encoding="utf-8")
+    out = io.StringIO()
+    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out) == 0
+    rows = {line.split()[0]: " ".join(line.split()[1:]) for line in out.getvalue().splitlines()}
+    assert rows["cores.gambatte.options.gambatte_gb_colorization"] == "disabled config.yaml top level"
+    assert rows["systems.sega_game_gear.options.genesis_plus_gx_lcd_filter"] == "enabled config.yaml top level"
+    assert rows["systems.sega_game_gear.options.gambatte_gb_colorization"] == "internal (unused) config.yaml top level"
+
+
+def test_a_config_file_with_options_loads(tmp_path, apps):
+    (tmp_path / "config.yaml").write_text("cores: {snes9x: {options: {snes9x_blend: no, snes9x_aspect: '4:3', snes9x_speed: 2}}}\n", encoding="utf-8")
+    load_user(tmp_path / "config.yaml", IDS, apps=apps)
+    (tmp_path / "config.yaml").write_text("cores: {snes9x: {options: {snes9x_aspect: 4:3}}}\n", encoding="utf-8")
+    with pytest.raises(ConfigError, match="not 243; YAML reads .* or 4:3 as a number.*quote it"):
+        load_user(tmp_path / "config.yaml", IDS, apps=apps)
diff --git a/tests/test_validate.py b/tests/test_validate.py
index def9bd9..dcae8bc 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -357,12 +357,6 @@ def test_a_scoped_file_takes_no_raw_keys(apps):
     assert "apps.retroarch.raw: unknown key `gamelist.xml`" in message
 
 
-def test_core_options_arent_read_yet(apps):
-    message = problems({"cores": {"snes9x": {"options": {"snes9x_overclock": "100%"}}}}, apps=apps)
-    assert "cores.snes9x.options: core options aren't read yet (the core's stored facts hold none), so cores take no options yet" in message
-    assert "cores.snes9x.options: expected a map" in problems({"cores": {"snes9x": {"options": "x"}}}, apps=apps)
-
-
 def test_data_folder_only_where_the_app_lets_it_move(apps):
     validate_layer({"apps": {"ppsspp": {"data_folder": "Emulators/PSPGames"}}}, "config.yaml", user=True, system_ids=IDS, apps=apps)
     message = problems({"apps": {"retroarch": {"data_folder": "Emulators/RetroArch"}, "ppsspp": {"data_folder": 3},
````

- [x] **Step 3: Run `uv run pytest -q tests/test_core_options.py tests/test_validate.py`.** Expected: PASS. Then the whole suite on both Pythons (Global Constraints). Expected: no failure.
- [x] **Step 4: Commit:** `git add src/reap/config src/reap/commands/config_show.py tests/test_core_options.py tests/test_validate.py` and `git commit -m "core options: a core's and a system's in the config, checked and shown"`

### Task 3: `reap config options <core>`

**Files:** Rename `src/reap/commands/config_show.py` to `config.py` (`git mv`) and modify it. Modify `src/reap/cli.py`, `src/reap/config/options.py`. Create `tests/test_config_options.py`

**Interfaces:**
- Consumes: `no_options`, `options_of` (Task 2), `typed` (Task 1)
- Produces: `listing(core, options) -> str`

- [x] **Step 1: Apply the test files of the diff below,** then run `uv run pytest -q tests/test_config_options.py tests/test_config_show.py tests/test_cli.py`. Expected: FAIL, `listing` can't be imported
- [x] **Step 2: Apply the rest of the diff**

````diff
diff --git a/src/reap/cli.py b/src/reap/cli.py
index a31ace3..bacc645 100644
--- a/src/reap/cli.py
+++ b/src/reap/cli.py
@@ -18,11 +18,11 @@ Run = Callable[[Context, argparse.Namespace], int]
 
 def commands() -> dict[str, tuple[AddParser, Run]]:
     """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
-    from reap.commands import by_hand, config_show, devices, doctor, pack, plan_apply
+    from reap.commands import by_hand, config, devices, doctor, pack, plan_apply
 
     return {
         "devices": (devices.add_parser, devices.run),
-        "config": (config_show.add_parser, config_show.run),
+        "config": (config.add_parser, config.run),
         "doctor": (doctor.add_parser, doctor.run),
         "plan": (plan_apply.add_plan_parser, plan_apply.run_plan),
         "apply": (plan_apply.add_apply_parser, plan_apply.run_apply),
@@ -84,6 +84,8 @@ def main(
         http = Http()
     elif not isinstance(http, Http):
         http = Http(transport=http)
+    if out is None and hasattr(sys.stdout, "reconfigure"):
+        sys.stdout.reconfigure(errors="replace")  # a `?` for a character that Windows's code page lacks, where output is piped
     ctx = Context(
         workspace=Workspace((args.workspace or Path.cwd()).resolve()),
         adb=adb,
diff --git a/src/reap/commands/config_show.py b/src/reap/commands/config.py
similarity index 57%
rename from src/reap/commands/config_show.py
rename to src/reap/commands/config.py
index 1473e73..b0f28c4 100644
--- a/src/reap/commands/config_show.py
+++ b/src/reap/commands/config.py
@@ -1,23 +1,41 @@
-"""`reap config show` (docs/topics/cli.md#commands)."""
+"""`reap config show` and `reap config options` (docs/topics/cli.md#commands)."""
 
 from __future__ import annotations
 
+from reap.appdata import Apps
 from reap.commands.common import add_device_options, load_configs, select
-from reap.config.options import unused_options
+from reap.config.options import listing, options_of, unused_options
 from reap.config.resolve import resolve
 from reap.config.settings import secret_paths
 from reap.config.show import render
+from reap.config.validate import no_options
+from reap.errors import ConfigError
 from reap.settings.rules import answers
 
 
 def add_parser(sub) -> None:
-    config = sub.add_parser("config", help="inspect the merged config")
+    config = sub.add_parser("config", help="inspect the merged config, or list a core's options")
     actions = config.add_subparsers(dest="config_command", required=True, metavar="ACTION")
     show = actions.add_parser("show", help="print a device's merged config and where each value came from")
     add_device_options(show, allow_all=False)
+    options = actions.add_parser("options", help="list a RetroArch core's own options, their choices and their defaults")
+    options.add_argument("core", metavar="CORE", help="a core's name, as under `cores`")
 
 
 def run(ctx, args) -> int:
+    return _options(ctx, args.core) if args.config_command == "options" else _show(ctx, args)
+
+
+def _options(ctx, core: str) -> int:
+    """No device and no config.yaml is read, so a config with a mistake in it doesn't stop you looking one up."""
+    apps = Apps()
+    if (why := no_options(core, apps)) is not None:
+        raise ConfigError(why)
+    print(listing(core, options_of(core, apps)), file=ctx.out)
+    return 0
+
+
+def _show(ctx, args) -> int:
     builtin, user = load_configs(ctx)
     (chosen,) = select(ctx, builtin, user, args.device, False)
     resolved = resolve(builtin, user, chosen.facts)
diff --git a/src/reap/config/options.py b/src/reap/config/options.py
index 410f8d2..ffcd5e3 100644
--- a/src/reap/config/options.py
+++ b/src/reap/config/options.py
@@ -1,5 +1,5 @@
 """The cores' own options in a merged config (docs/topics/settings.md#a-cores-options): which core has one, which of a
-system's are unused, and each value as its core's own word."""
+system's are unused, each value as its core's own word, and the text of `reap config options`."""
 
 from __future__ import annotations
 
@@ -55,3 +55,23 @@ def settle(values: dict[str, Any], apps: Apps) -> None:
             option = options_of(key if kind == "cores" else running_core(spec), apps).get(name)
             if option is not None:
                 spec["options"][name] = option.choice(value)
+
+
+def _choices(option: CoreOption) -> str:
+    listed = [
+        option.typed(name) + (f" ({label})" if label is not None and label.casefold() != name.casefold() else "")
+        for name, label in option.values
+    ]
+    if option.open:
+        listed.append("any text: the core makes its list when it runs")
+    return ", ".join(listed)
+
+
+def listing(core: str, options: dict[str, CoreOption]) -> str:
+    """The text of `reap config options <core>`: each option's name, the menu's name for it, its choices as you'd type them,
+    each with the menu's word where that is another, and its default."""
+    count = f"{len(options)} option{'' if len(options) == 1 else 's'}"
+    lines = [f"{core}: {count}, set under cores.{core}.options, or systems.<system>.options for one system that runs on it"]
+    for name, option in sorted(options.items()):
+        lines += ["", name, f"  menu     {option.label}", f"  choices  {_choices(option)}", f"  default  {option.typed(option.default)}"]
+    return "\n".join(lines)
diff --git a/tests/test_config_options.py b/tests/test_config_options.py
new file mode 100644
index 0000000..f93d598
--- /dev/null
+++ b/tests/test_config_options.py
@@ -0,0 +1,39 @@
+"""`reap config options` (docs/topics/cli.md#commands): a core's options, with no device and whatever config.yaml holds."""
+
+import io
+import os
+import subprocess
+import sys
+
+from reap import cli
+from reap.appdata import Apps
+from reap.config.options import listing
+from tests.fakes import FakeAdb
+from tests.test_core_option_values import MGBA, SNES9X
+
+
+def test_the_listing_gives_a_name_the_menus_words_the_choices_and_the_default():
+    lines = listing("mix", {**SNES9X, **MGBA}).splitlines()
+    assert lines[0].startswith("mix: 5 options, set under cores.mix.options, or systems.<system>.options")
+    at = lines.index("snes9x_blend")
+    assert lines[at + 1:at + 4] == ["  menu     Label", "  choices  disabled, merge, blur (Smoothed)", "  default  disabled"]
+    at = lines.index("mgba_carts")
+    assert lines[at + 2:at + 4] == ["  choices  any text: the core makes its list when it runs", "  default  none"]
+    at = lines.index("snes9x_aspect")
+    assert lines[at + 2:at + 4] == ["  choices  '4:3', auto, '8:7'", "  default  '4:3'"]
+
+
+def test_config_options_needs_no_device_and_no_good_config(tmp_path):
+    (tmp_path / "config.yaml").write_text("cores: {gambatte: {options: {typo: x}}}\n", encoding="utf-8")
+    out, err = io.StringIO(), io.StringIO()
+    assert cli.main(["--workspace", str(tmp_path), "config", "options", "gambatte"], adb=FakeAdb([]), out=out, err=err) == 0
+    assert set(Apps().core("gambatte").options) <= set(out.getvalue().splitlines())
+    for core, why in (("gambate", "did you mean `gambatte`?"), ("fbneo", "reap doesn't know `fbneo`'s options")):
+        assert cli.main(["--workspace", str(tmp_path), "config", "options", core], adb=FakeAdb([]), out=out, err=err) == 1
+        assert why in err.getvalue()
+
+
+def test_a_character_the_terminals_code_page_lacks_stops_nothing():  # mGBA has an arrow in a choice; a pipe on Windows is cp1252
+    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
+    done = subprocess.run([sys.executable, "-m", "reap", "config", "options", "mgba"], env=env, capture_output=True)
+    assert (done.returncode, done.stderr) == (0, b"") and b"mgba_skip_bios" in done.stdout
````

- [x] **Step 3: Run `uv run pytest -q tests/test_config_options.py tests/test_config_show.py tests/test_cli.py`.** Expected: PASS. Then the whole suite on both Pythons (Global Constraints). Expected: no failure.
- [x] **Step 4: Commit:** `git add src/reap/commands src/reap/cli.py src/reap/config/options.py tests/test_config_options.py` and `git commit -m "reap config options: a core's options, their choices and their defaults"`

### Task 4: What `plan` says

**Files:** Modify `src/reap/settings/step.py`, `tests/test_settings_step.py`

**Interfaces:**
- Consumes: `names_any`, `unused_options` (Task 2)
- Produces: the notes `docs/topics/writing.md` describes

- [x] **Step 1: Apply the test files of the diff below,** then run `uv run pytest -q tests/test_settings_step.py -k core_options`. Expected: FAIL, no such note
- [x] **Step 2: Apply the rest of the diff**

````diff
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index e02a1ed..8f31e93 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -17,6 +17,7 @@ from reap.appdata import (
     Apps, Arrangement, Controller, Facts, Key, Mapping, Setting, StoredScan, controller_from, find_key, raw_text, same_value, text,
     written_copies,
 )
+from reap.config.options import names_any, unused_options
 from reap.config.settings import effective
 from reap.device.adb import DeviceLike, MissingFile
 from reap.device.facts import PackageInfo, package_info, uri_grants
@@ -77,6 +78,15 @@ def _build_notes(key: str, mapping: Mapping, stored: StoredScan | None, info: Pa
     return notes
 
 
+def _option_notes(run: DeviceRun, apps: Apps) -> list[str]:
+    """What `plan` says of the config's core options: that none is written yet, and each of yours that does nothing."""
+    if not names_any(run.values):
+        return []
+    notes = ["reap doesn't write core options yet, so `apply` does nothing with the ones in your config"]
+    unused = unused_options(run.values, apps)
+    return notes + [f"{'.'.join(path)} is unused: {why}" for path, why in unused.items() if path in run.resolved.yours]
+
+
 def _access(run: DeviceRun, app_plan: AppPlan, grants: list[Grant], info: PackageInfo | None, predicted: bool) -> Access:
     """`plan` predicts from the APK and the grants planned or already in place (an app op already allowed isn't
     planned again); `apply` reads the device, after the apps and grants steps have run."""
@@ -327,6 +337,7 @@ class SettingsStep:
         notes = [note for note in (mode_plan.note, arrangement_for(controller, mode)[1]) if note]
         if screen_of(run.values) is None:
             notes.append("no screen facts for this model: nothing that depends on the screen is worked out")
+        notes += _option_notes(run, self.apps)
         problems: list[str] = []
         works: list[AppWork] = []
         apps: AppsPlan = earlier["apps"].data
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 8387b52..05b5c36 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -158,6 +158,32 @@ def test_plan_lists_the_mode_each_hotkey_the_face_binds_and_the_saves_key(nova):
     assert plan.lines[-1] == "  warning          writing settings closes retroarch: save any game in progress first"
 
 
+def test_plan_says_core_options_are_not_written_yet_and_which_of_yours_are_unused(tmp_path):
+    ra = [planned(tmp_path, "retroarch", RETROARCH)]
+
+    def option_plan(name, config):
+        dev = nova_device()
+        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
+        dev.remote_files[CFG_PATH] = CFG
+        b = bench(tmp_path / name, dev, ra, config=config)
+        return b, b.step.plan(b.run, b.earlier)
+
+    _bench, without = option_plan("without", SNES)
+    b, plan = option_plan("with", "cores: {snes9x: {options: {snes9x_blargg: rgb}}}\n"
+                                  "systems: {nintendo_snes: {enabled: true, options: {snes9x_region: pal, mgba_frameskip: auto}}}\n")
+    said = [note for note in plan.notes if note not in without.notes]
+    assert said == [
+        "reap doesn't write core options yet, so `apply` does nothing with the ones in your config",
+        "systems.nintendo_snes.options.mgba_frameskip is unused: it is an option of mgba, and the system runs on snes9x",
+    ]
+    assert plan.lines == without.lines  # and lists nothing to write for them
+    for name, config in (("core", "cores: {snes9x: {options: {snes9x_blargg: rgb}}}\n" + SNES),
+                         ("system", "systems: {nintendo_snes: {enabled: true, options: {snes9x_region: pal}}}\n")):
+        assert [note for note in option_plan(name, config)[1].notes if note not in without.notes] == said[:1]  # either map alone
+    b.run.resolved = replace(b.run.resolved, yours=frozenset())
+    assert not any("is unused" in note for note in b.step.plan(b.run, b.earlier).notes)  # a built-in value's isn't yours to mend
+
+
 def test_an_sd_card_storage_moves_your_folders_not_the_apps_own(tmp_path):
     dev = nova_device()
     install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE), requested=(READ, WRITE, MANAGE))
````

- [x] **Step 3: Run `uv run pytest -q tests/test_settings_step.py -k core_options`.** Expected: PASS. Then the whole suite on both Pythons (Global Constraints). Expected: no failure.
- [x] **Step 4: Commit:** `git add src/reap/settings/step.py tests/test_settings_step.py` and `git commit -m "plan: core options aren't written yet, and which of yours are unused"`

### Task 5: The real commands, and the record

- [x] **Step 1:** `reap config options gambatte`, `vice_x64sc` and `fbneo`, and `reap config show` on a config that names options, a simulated device standing
  in for a handheld. Then `reap plan` on that config against the simulated device, over the network. Write down what each said.
- [x] **Step 2:** a fresh independent review of the branch; fix what it finds.
- [x] **Step 3:** `tasks/backlog.md`: the line for piece 3 (`_check_options`) goes; the line of the seven pieces says this one is built; one line for each leftover.
- [x] **Step 4:** the task file's status, stamp and progress; commit; one message to the orchestration session.

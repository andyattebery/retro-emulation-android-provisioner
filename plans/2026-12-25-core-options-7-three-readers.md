# Core Options, Piece 7, a Reader Each for FinalBurn Neo, MAME 2003-Plus and NeoCD: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. Each implementer commits its own task on this branch.

**Goal:** `reap-scan cores` reads and stores the options of all 24 cores, and says which keys fbneo and mame2003_plus make as they run.

**Architecture:** `reap.scan.assembled` reads the function that puts a core's list together, a statement at a time, over the parts
`reap.scan.coreoptions` reads a list with. What a person judged of each core is in its `Options`, tied to lines of its source. A core's stored
facts gain `made_keys`, the families of keys no source lists.

**Tech Stack:** Python ≥ 3.11, pytest, `git` 2.45+ (maintainers only).

**Spec:** `plans/2026-12-25-core-options-design.md`, "The three cores with a reader of their own", "Choices the core makes when it runs", and piece
7 of "The pieces".

**Not in this plan:** pieces 3 to 6. The config's refusal itself, which piece 3 is building in `src/reap/config/`; this gives it the list.

**Status:** run 2026-12-26, all six tasks; the record is `tasks/2026-12-25-core-options-three-readers.md`. The blocks below are what Tasks 2 to 5 built. The review's fixes
came after them (`31eb6ca`, `945d831`) and changed `assembled.py`, `coreoptions.py`, `corespecs.py` and their tests, so for the code read the branch.

**Before the run:** the code below was run in a scratch copy at `ec02024`.

- 37 options of fbneo, 43 of mame2003_plus and 8 of neocd, the label, choices and default of each the same as clang gives for the same functions
  compiled and run. (`neocd_bios` has none to compare.)
- Every one of the 88 names is in its built core, and none of the names the build was judged to leave out is.
- The scan of all 24 cores ends clean, and a second one says No change for the three.
- 77 plausible upstream edits replayed on the real sources: each stops the scan, or is read as the compiler would read it.
- 284 deliberate breakages of `assembled.py`: the tests catch all but one, a guard against asking git for no text at all.
- The suite passes after each task: 3032, 3035, 3101 and 3102, 1 skipped each.

**Pre-flight, 2026-12-26,** by a fresh agent on a copy of its own: every block applied, no wrong option and no wrong build judgement today, and four Critical,
three Important and nine Minor findings, nearly all of upstream edits the scan would have read wrong in silence. Fixed below:

- a text or a list the core sets again as it runs was read as fixed, in the reader of the 21 other cores too;
- one `known` pattern ran over statements put between its lines;
- a second list sent from the same file wasn't seen;
- a key put beside a family's, in its loop or where its keys are built, wasn't seen, and one of the lines that builds DIP switches' keys was held by nothing;
- mame2003_plus's list could be changed through the pointer it's sent by; a chained assignment through a field reap doesn't store changed one it does; and
  another file could change a struct that isn't `static`.

Not taken: a check of the built core for any text that starts as the core's keys do and is no option reap knows. It would back all this up, but it changes the check
piece 2 built and the design approved, so it's a backlog line. An option no game gets (`if (false)` around its statement) goes on being stored, which does no
harm; the docs say so.

## What the three cores do

```
 fbneo          static struct var_fbneo_x = {…}  ─► set_environment():  var_fbneo_x.values[1].value = RETRO_…  (a text in RetroArch's language)
                                                                         vars_systems.push_back(&var_fbneo_x)   (some under a condition of the game's)
                                                                         loops: DIP switches, cheats, patches, RomData; a call: PGM2 cards
 mame2003_plus  static struct option_def_x = {…}  ─► init_core_options(): default_options[OPT_X] = option_def_x  (the order is an enum's)
                                                                         a loop: eight clock scales, keyed by the game's name
                                                     set_variables():     passes over the ones the game hasn't
 neocd                                               buildCoreOptionsV2(): fillBasicOption(option, KEY, "Label", category, default, CHOICES)
                                                                         fillBiosOption(option): the BIOS files on the device
```

- **The language table replaces a choice of seven fbneo options,** which the design left open: `fbneo-diagnostic-input`,
  `fbneo-fm-interpolation`, `fbneo-frameskip-type`, `fbneo-lightgun-crosshair-emulation`, `fbneo-memcard-mode`, `fbneo-sample-interpolation`,
  `fbneo-vertical-mode`. It replaces the default of the first two, the crosshair's and the sample interpolation's.
- **A new gate since the earlier read:** `ENABLE_RECOMPILER_FRAMEWORK`, which the desktop build of fbneo sets and Android's doesn't. The built core
  has no `fbneo-recompiler-framework`.
- **An empty slot would end mame2003_plus's list early.** RetroArch stops at the first option with no key, so a slot nothing fills hides every
  option after it. The reader checks each slot of the enum.

## How it works

```
 the Spec's Options ─► read_assembled ─► _sweep (no other file sends options) ─► _Build (the #ifs, the names)
   assembled: Structs | Calls               │
   families                                 ├─ _Function.statements()     the statements of the one function, with the blocks each is in
   filled, flags, passed                    ├─ _Reader.apart()           a family's loop │ the rest, less the `known` lines
                                            ├─ _Structs │ _Calls         each statement that names an option is a form it knows, or it stops
                                            ├─ _Reader.elsewhere()       no other line of the file touches an option
                                            ├─ _Reader._others()         nor another file, one that isn't static
                                            └─ Found.add … .reading()    shared with read_options: choices, default, the names left out
                                                     │
                                                     ▼
                            OptionsReading: options, where, left_out, made_keys ─► the check against the built core ─► the stored facts
```

## Decided here, each small

- **`made_keys` is a field of the stored facts,** a map from a pattern to what the core makes one for. The refusal has to come from the `Spec`'s list,
  and `reap.config` may not import `reap.scan`. It says what the core does, as `open` does; the words of a refusal are the config's.
- **Left out for a core with none,** so 22 files don't change.
- **`default` may be `null`, on an `open` option only.** `neocd_bios` starts at the first BIOS file found on the device. Any text there would be made up.
- **An option whose menu words alone come from the language table isn't open.** What's written to the file is the choice, not the word beside it.
- **One module for the three,** by the two ways a list is put together, and nothing in it names a core.
- **A name set again is a stop in every reader,** not only the new ones: `_Build.set_once`. The 21 other cores set none again today.
- **`known` lists the lines that name the list and change no option.** The other way, a reader that ignores what it doesn't know, would lose an
  option silently.
- **`mame2003-plus_*cpu_clock_scale*` also takes `mame2003-plus_cpu_clock_scale`,** the key older builds had, and no build has now.
- **`Spec.options` may still be `None`,** for a core added before its options can be read. No core is. The report's line for it no longer speaks of a
  reader to come.

## Global Constraints

- Docs change before code. `docs/` holds current facts only: no history, no dates of change, no "superseded".
- No `format` number changes. No golden, snapshot or expected-output test. No test needs the network.
- `src/reap/config/`, `src/reap/commands/`, `docs/topics/configuration.md`, `docs/topics/cli.md` and `docs/topics/settings.md` aren't touched: piece 3 is being built there.
- A reader never guesses: what it can't read is a `ScanError` naming the file and line.
- Downloads go under `var/`, never committed. Nothing personal in `tasks/` or `plans/`. No device.
- Git: `git add` the named files and `git commit -m "<subject>"` on this branch only. A subject line only: no body, no trailers.
  Never push, merge, rebase, reset or stash.
- Tests: the whole suite before each commit, split over processes: `uv run --isolated --python 3.13 --with pytest-xdist pytest -q -n 4`, and the same with
  `--python 3.11`, both at once.

## Review Focus

1. An option changed where the reader doesn't look, such as a default set for one game in another function: a stop (Task 4,
   `test_what_happens_to_the_options_elsewhere…`).
2. A slot left empty, so that RetroArch gets half the list: a stop (Task 4, `test_a_slot_with_no_option_ends_the_list…`).
3. A new family of keys, or a key of its own in a family's loop: a stop, not silence (Task 4, `test_a_familys_loop_is_passed_over…`).
4. RetroArch in Chinese: the option is open, so a config may name the Chinese choice (Task 4, `test_a_text_the_core_replaces…`).
5. A device with no BIOS file for NeoCD: `neocd_bios` has no default, and no choice is made up (Tasks 2 and 4, `test_the_keys_a_core_makes…`,
   `test_each_call_that_fills…`).

---

### Task 1: The docs

**Files:** `docs/spec.md`, `docs/topics/scanning.md`, `docs/architecture.md`

**Interfaces:** Produces the anchors `docs/topics/scanning.md#a-core-that-puts-its-list-together` and `#keys-made-when-the-core-runs`.

- [x] **Step 1: Commit** `docs: a reader each for FinalBurn Neo, MAME 2003-Plus and NeoCD, and the keys a core makes as it runs` (`23d2814`)

### Task 2: The stored facts hold the keys a core makes, and an open option with no default

**Files:** Modify `src/reap/appdata/cores.py`. Test: `tests/test_appdata.py`

**Interfaces:** Produces `StoredCore.made_keys: dict[str, str]` (default empty), `StoredCore.made_key(key: str) -> str | None`, and
`CoreOption.default: str | None`, None only where `open`.

- [x] **Step 1: Apply the tests**

````diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 45bfc7b..e912e0c 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -1485,4 +1485,34 @@ def test_a_cores_options_round_trip_one_per_line(tmp_path):
 
 
+def test_the_keys_a_core_makes_as_it_runs_are_held_by_their_patterns(tmp_path):
+    source, option = CoreSource("u", "master", "c"), {"arcade_bios": CoreOption("BIOS", None, (), open=True)}
+    core = StoredCore("arcade", source, "Arcade", {}, option, {"arcade_*clock*": "each CPU", "arcade_cheat-*": "each cheat"})
+    save_core(tmp_path, core)
+    assert load_core(tmp_path, "arcade") == core
+    assert dump_core(core).endswith(
+        '  "options": {\n'
+        '    "arcade_bios": {"label": "BIOS", "default": null, "values": [], "open": true}\n'
+        "  },\n"
+        '  "made_keys": {\n'
+        '    "arcade_*clock*": "each CPU",\n'
+        '    "arcade_cheat-*": "each cheat"\n'
+        "  }\n}\n"
+    )
+    assert core.made_key("arcade_cheat-1-game") == "each cheat" and core.made_key("arcade_game_clock_2") == "each CPU"
+    assert core.made_key("arcade_bios") is None and core.made_key("Arcade_cheat-1") is None and SNES9X.made_key("a") is None
+    for made, message in {
+        "*": "a pattern is the start of a key and a *, not '*'", "arcade_cheat": "a pattern is the start of a key and a *", "arcade_[ab]*": "a pattern is the start",
+        "arcade_b*": "options.arcade_bios is one of made_keys too",
+    }.items():
+        with pytest.raises(ValueError, match=re.escape(message)):
+            StoredCore("arcade", source, "Arcade", {}, option, {made: "each"})
+    with pytest.raises(ValueError, match=re.escape("made_keys.arcade_x* is non-empty text")):
+        StoredCore("arcade", source, "Arcade", {}, option, {"arcade_x*": ""})
+    with pytest.raises(ValueError, match="made_keys is a map of patterns"):
+        StoredCore("arcade", source, "Arcade", {}, option, ["arcade_x*"])
+    with pytest.raises(ValueError, match="made_keys is for a core whose options are read"):
+        StoredCore("arcade", source, "Arcade", {}, None, {"arcade_x*": "each"})
+
+
 @pytest.mark.parametrize("option, message", [
     (("", "a", (("a", None), ("b", None))), "label is non-empty text"),
@@ -1493,4 +1523,5 @@ def test_a_cores_options_round_trip_one_per_line(tmp_path):
     (("A", "a", (("a", 1), ("b", None))), "a choice is its value and its label, or null"),
     (("A", "a", (), "yes"), "open is true or left out"),
+    (("A", "", (), True), "default is non-empty text"),
 ])
 def test_an_option_reap_could_not_go_by_is_refused(option, message):
````

- [x] **Step 2: Run** `pytest -q tests/test_appdata.py`. Expected: FAIL, `made_keys` isn't a field.
- [x] **Step 3: Apply the code**

````diff
diff --git a/src/reap/appdata/cores.py b/src/reap/appdata/cores.py
index c5049b9..2ce2e37 100644
--- a/src/reap/appdata/cores.py
+++ b/src/reap/appdata/cores.py
@@ -5,5 +5,7 @@ from __future__ import annotations
 
 import json
+import re
 from dataclasses import dataclass, field
+from fnmatch import fnmatchcase
 from pathlib import Path
 from typing import Any
@@ -36,8 +38,8 @@ class CoreOption:
     not the shorter one shown under a category. `values` holds its choices in the core's order, each with the menu's word
     for it, or None. `default` is the choice RetroArch starts at. `open` says the core makes its choices when it runs, so
-    `values` isn't the whole of them, and may hold none."""
+    `values` isn't the whole of them, and may hold none, and `default` is None where that is made then too."""
 
     label: str
-    default: str
+    default: str | None
     values: tuple[tuple[str, str | None], ...]
     open: bool = False
@@ -45,7 +47,8 @@ class CoreOption:
     def __post_init__(self) -> None:
         _text_field("label", self.label)
-        _text_field("default", self.default)
         if not isinstance(self.open, bool):
             raise ValueError(f"open is true or left out, not {self.open!r}")
+        if self.default is not None or not self.open:
+            _text_field("default", self.default)
         for choice in self.values:
             if not (isinstance(choice, tuple) and len(choice) == 2 and isinstance(choice[0], str) and (choice[1] is None or isinstance(choice[1], str))):
@@ -75,5 +78,7 @@ class StoredCore:
     after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at, None for a system
     with no one size; a system with no entry wasn't read. `options` holds the core's own options by key, None for a core
-    whose options aren't read. `reap-scan cores accept` writes it, and Apps.core gives it to the settings step."""
+    whose options aren't read. `made_keys` holds the keys the core makes as it runs, which `options` can't: a pattern for each
+    family, where * stands for any text, with what the core makes one for. `reap-scan cores accept` writes it, and Apps.core
+    gives it to the settings step."""
 
     core: str
@@ -82,4 +87,5 @@ class StoredCore:
     native: dict[str, Native | None] = field(default_factory=dict)
     options: dict[str, CoreOption] | None = None
+    made_keys: dict[str, str] = field(default_factory=dict)
 
     def __post_init__(self) -> None:
@@ -91,5 +97,13 @@ class StoredCore:
             if native is not None and not isinstance(native, Native):
                 raise ValueError(f"native.{system} is a size and an aspect, or null, not {native!r}")
+        if not isinstance(self.made_keys, dict):
+            raise ValueError(f"made_keys is a map of patterns, not {self.made_keys!r}")
+        for pattern, one_for in self.made_keys.items():
+            if not isinstance(pattern, str) or not re.fullmatch(r"[^*?\[\]]+(?:\*[^*?\[\]]*)+", pattern):
+                raise ValueError(f"made_keys: a pattern is the start of a key and a *, not {pattern!r}")
+            _text_field(f"made_keys.{pattern}", one_for)
         if self.options is None:
+            if self.made_keys:
+                raise ValueError("made_keys is for a core whose options are read")
             return
         if not isinstance(self.options, dict) or not self.options:
@@ -100,14 +114,23 @@ class StoredCore:
             if not isinstance(option, CoreOption):
                 raise ValueError(f"options.{key} is an option, not {option!r}")
+            if self.made_key(key):
+                raise ValueError(f"options.{key} is one of made_keys too")
+
+    def made_key(self, key: str) -> str | None:
+        """What the core makes this key one for, where it's a key it makes as it runs; else None."""
+        return next((one_for for pattern, one_for in self.made_keys.items() if fnmatchcase(key, pattern)), None)
 
 
 def dump_core(s: StoredCore) -> str:
     """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, native (one system per line),
-    options (one per line)."""
+    options (one per line), and made_keys (one per line) where the core makes any."""
     source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
     systems = [f"{_json(system)}: {_json(native_json(native))}" for system, native in sorted(s.native.items())]
     native = ['  "native": {', *_lines(systems), "  },"] if systems else ['  "native": {},']
     listed = [f"{_json(key)}: {_json(option_json(option))}" for key, option in sorted(s.options.items())] if s.options else []
+    made = [f"{_json(pattern)}: {_json(one_for)}" for pattern, one_for in sorted(s.made_keys.items())]
     options = ['  "options": {', *_lines(listed), "  }"] if listed else ['  "options": null']
+    if made:
+        options = [*options[:-1], f"{options[-1]},", '  "made_keys": {', *_lines(made), "  }"]
     lines = [
         "{",
@@ -143,5 +166,5 @@ def load_core(cores_dir: Path, core: str) -> StoredCore | None:
         if data.get("format") != CORE_FORMAT:
             raise ValueError(f"format {data.get('format')!r} isn't {CORE_FORMAT}; accept the core again")
-        _record(data, "", ("format", "core", "source", "library_name", "native", "options"))
+        _record(data, "", ("format", "core", "source", "library_name", "native", "options"), ("made_keys",))
         source = CoreSource(**_record(data["source"], "source", ("repository", "branch", "commit")))
         if not isinstance(data["native"], dict):
@@ -151,5 +174,5 @@ def load_core(cores_dir: Path, core: str) -> StoredCore | None:
         if isinstance(options, dict):
             options = {key: _option_from(value, f"options.{key}") for key, value in options.items()}
-        stored = StoredCore(data["core"], source, data["library_name"], native, options)
+        stored = StoredCore(data["core"], source, data["library_name"], native, options, data.get("made_keys", {}))
     except ValueError as exc:
         raise ConfigError(f"{path}: {exc}") from exc
````

- [x] **Step 4: Run** the same. Expected: PASS. Then the whole suite.
- [x] **Step 5: Commit** `core facts: the keys a core makes as it runs, and an open option with no default`

### Task 3: What the readers share

**Files:** Modify `src/reap/scan/coreoptions.py`, `src/reap/scan/cores.py`, `src/reap/scan/cli.py`. Test: `tests/test_scan_coreoptions.py`, `tests/test_scan_cli.py`,
`tests/test_scan_cores.py`

**Interfaces:**
- Consumes: Task 2's `made_keys`.
- Produces, in `reap.scan.coreoptions`: `Family(one_for, rests_on)`, `Texts(file, name, used, rests_on)`, `Structs(function, adds, lists, known, slots=None, texts=None)`,
  `Calls(function, fills, option, adds, lists, known)`, `Open(…, makes_default=False)`, `Options(…, assembled=None, families={})`, `OptionsReading.made_keys`,
  `Found(tree, options)` with `add(key, label, declared, values, at, worded=False)` and `reading(start, rows) -> OptionsReading`,
  `Options.passes(path) -> bool`, `_Build.after(source, offset) -> (line, tokens)`, `_Build.set_once(name, where)`, and
  `_array(tree, options, file, name) -> (line, tokens)`.

What `read_options` gives for the 21 cores doesn't change: the code that settles an option moves into `Found`.

- [x] **Step 1: Apply the tests**

````diff
diff --git a/tests/test_scan_cli.py b/tests/test_scan_cli.py
index aef0499..2a1d4d5 100644
--- a/tests/test_scan_cli.py
+++ b/tests/test_scan_cli.py
@@ -21,5 +21,5 @@ from reap.scan import models
 from reap.scan.apps.native import Frame, PerGame, Read, Stated
 from reap.scan.cli import NOT_READ, main
-from reap.scan.coreoptions import Options, Unset
+from reap.scan.coreoptions import Family, Options, Unset
 from reap.scan.cores import Spec
 from reap.scan.release import highest_tag
@@ -737,4 +737,12 @@ def test_cores_scan_and_accept_carry_the_options(tmp_path):
 
 
+def test_accept_stores_the_keys_the_core_makes_as_it_runs(tmp_path):
+    spec = replace(CORE, options=Options("options.h", families={"app_dip_*": Family("each switch", (("options.h", "^environ_cb"),))}))
+    run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=buildbot(BUILT))
+    assert load_core(tmp_path / "data" / "cores", "app").made_keys == {"app_dip_*": "each switch"}
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec, web=buildbot(BUILT))
+    assert code == 0 and out.endswith("(master-)\n  No change.\n")
+
+
 def test_options_that_cant_be_read_stop_accept_and_leave_the_rest_of_the_report(tmp_path):
     spec = replace(CORE, options=Options("options.h"))
diff --git a/tests/test_scan_coreoptions.py b/tests/test_scan_coreoptions.py
index 3166415..54392c8 100644
--- a/tests/test_scan_coreoptions.py
+++ b/tests/test_scan_coreoptions.py
@@ -222,4 +222,13 @@ def test_a_constant_counts_where_the_build_compiles_it_and_two_are_a_scanner_pro
 
 
+def test_a_constant_set_again_as_the_core_runs_is_a_scanner_problem():
+    uses = file(row(default="START"), above='static const char *START = "off";\n')
+    assert read(uses + 'if (START == x) y.START = "on"; z->START = "on"; // START = "on"\n').options["core_a"].default == "off"
+    for line in ('START = "on";', 'if (x) START = "on";', 'else START = "on";', 'x = START = "on";', '*START = x;', "START[0] = x;"):
+        problem(r"options.h:6: START is set again on line \d+ of options.h, so what it stands for as the core runs has to be read", uses + f"void f(void)\n{{\n   {line}\n}}\n")
+    other = uses.replace('"off";\n', '"off";\n#else\nstatic const char *START = "on";\n#endif\n', 1).replace("static const", "#ifndef PSP\nstatic const", 1)
+    assert read(other, {"Android.mk": "\n"}, flags={"PSP": Unset(("Android.mk",))}).options["core_a"].default == "off"  # declared again, in another branch
+
+
 def test_a_source_file_that_sets_a_name_the_build_files_settle_is_a_scanner_problem():
     text, files = file(row()), {**JNI, "core.cpp": "int a;\r\n#  define PSP\r\n#include \"options.h\"\r\n", "other.h": "#undef HAVE_NET\n"}
diff --git a/tests/test_scan_cores.py b/tests/test_scan_cores.py
index dfe7633..fe45843 100644
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -172,4 +172,13 @@ def test_compare_reports_the_options_that_differ_and_never_as_broken():
 
 
+def test_a_family_of_keys_that_comes_goes_or_changes_is_reported():
+    release, option = Release("master", "refs/heads/master", "1234567890"), {"a": CoreOption("A", "x", (("x", None), ("y", None)))}
+    stored = StoredCore("app", CoreSource("u", "master", "abcdef0123"), "App", {}, option, {"a-cheat-*": "each cheat", "a-dip-*": "each switch"})
+    read = OptionsReading(option, {"a": "o.h:4"}, made_keys={"a-cheat-*": "each cheat of the game", "a-ips-*": "each patch"})
+    report = compare("app", release, stored, "App", "l.c:4", {}, read)
+    assert report.new == ["keys a-ips-*, one for each patch"] and report.gone == ["keys a-dip-* (was one for each switch)"]
+    assert report.changed == ["keys a-cheat-*: one for each cheat -> one for each cheat of the game"]
+
+
 def test_every_spec_says_where_its_options_are_but_those_with_a_reader_to_come():
     assert {core for core, spec in SPECS.items() if spec.options is None} == {"fbneo", "mame2003_plus", "neocd"}
````

- [x] **Step 2: Run** `pytest -q tests/test_scan_cli.py tests/test_scan_cores.py tests/test_scan_coreoptions.py`. Expected: FAIL, no `Family`, no `made_keys`,
  and a constant set again raises nothing.
- [x] **Step 3: Apply the code**

````diff
diff --git a/src/reap/scan/cli.py b/src/reap/scan/cli.py
index 08fdc2c..4bf21c3 100644
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -320,6 +320,6 @@ def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, built: Bui
     if checked.problem:
         raise ScanError(checked.problem)
-    options = read.options if read else None
-    appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name, native, options))
+    options, made_keys = (read.options, read.made_keys) if read else (None, {})
+    appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name, native, options, made_keys))
     counts = " and ".join(_count(len(facts), word) for facts, word in ((native, "system"), (options, "option")) if facts)
     print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}{f', with {counts}' if counts else ''}", file=out)
diff --git a/src/reap/scan/coreoptions.py b/src/reap/scan/coreoptions.py
index 0247f17..52c5fab 100644
--- a/src/reap/scan/coreoptions.py
+++ b/src/reap/scan/coreoptions.py
@@ -1,6 +1,7 @@
 """A RetroArch core's own options, read from its source as its Android arm64 build declares them
-(docs/topics/scanning.md#a-cores-options). One reader serves every core whose options are one list in the source, driven
-by the Options of its Spec (reap.scan.corespecs): the file the list is in, the headers it takes text from, and what the
-build defines. What it read is then looked for in the built core, by reap.scan.builtcore.
+(docs/topics/scanning.md#a-cores-options). One reader, read_options, serves every core whose options are one list in the
+source, driven by the Options of its Spec (reap.scan.corespecs): the file the list is in, the headers it takes text from, and
+what the build defines. A core that puts its list together as it runs is read by reap.scan.assembled, over the same parts.
+What was read is then looked for in the built core, by reap.scan.builtcore.
 
 The list is the one RetroArch takes, chosen by its C type. It's read as a compiler would: the lines the build compiles,
@@ -13,4 +14,5 @@ import re
 from collections.abc import Iterable, Iterator
 from dataclasses import dataclass, field
+from fnmatch import fnmatchcase
 
 from reap.appdata import CoreOption
@@ -53,8 +55,59 @@ class Table:
 class Open:
     """The core makes the option's choices when it runs, from what its source can't say. `always` holds those the lines
-    of `rests_on` add whatever it finds, each with its label."""
+    of `rests_on` add whatever it finds, each with its label. `makes_default` says it makes the default then too."""
 
     rests_on: tuple[Pin, ...]
     always: tuple[tuple[str, str | None], ...] = ()
+    makes_default: bool = False
+
+
+@dataclass(frozen=True)
+class Family:
+    """Keys the core makes as it runs, `one_for` each of something its source can't list. `rests_on` names the lines that
+    build them, and those that put them in the core's list."""
+
+    one_for: str
+    rests_on: tuple[Pin, ...]
+
+
+@dataclass(frozen=True)
+class Texts:
+    """A table of the menu's texts, a row for each language, that the core copies one of into the array `used` as it starts:
+    the array `name` in `file`, whose first row is English. `rests_on` names the lines that copy it."""
+
+    file: str
+    name: str
+    used: str
+    rests_on: tuple[Pin, ...]
+
+
+@dataclass(frozen=True)
+class Structs:
+    """A core that keeps a struct for each option and puts them in its list as it starts. `function` does that, by a
+    statement `adds` matches, its marks a space apart: its group `struct` is the struct's name, and `slot`, where there is
+    one, a name of the enum `slots`, (header, name), that orders the list. `lists` are the names the list goes by. `known`
+    are the other lines that name the list or a struct, and change no option. `texts` is the table some of an option's texts
+    are replaced from."""
+
+    function: str
+    adds: str
+    lists: tuple[str, ...]
+    known: tuple[Pin, ...]
+    slots: tuple[str, str] | None = None
+    texts: Texts | None = None
+
+
+@dataclass(frozen=True)
+class Calls:
+    """A core that fills one struct again for each option, and copies it into its list. `function` does that: by a call of
+    `fills` with the struct `option`, the key, the label, the category, the default and the list of choices, or of a function
+    of the option's own, then by a statement `adds` matches, its marks a space apart. `lists`, `known` as in Structs."""
+
+    function: str
+    fills: str
+    option: str
+    adds: str
+    lists: tuple[str, ...]
+    known: tuple[Pin, ...]
 
 
@@ -66,5 +119,7 @@ class Options:
     ending in * stands for every option it starts. `passed` names each other file the sweep would stop on, or its
     folder (ending in /), with why it doesn't count. `by_name` holds each option the build doesn't declare whose name the
-    core still asks RetroArch for, so that the built core holds it, with the lines that ask."""
+    core still asks RetroArch for, so that the built core holds it, with the lines that ask. `assembled` says how a core with
+    no list in its source puts one together. `families` holds the keys the core makes as it runs, which aren't read: by a
+    pattern, where * stands for any text."""
 
     file: str
@@ -74,4 +129,10 @@ class Options:
     passed: dict[str, str] = field(default_factory=dict)
     by_name: dict[str, tuple[Pin, ...]] = field(default_factory=dict)
+    assembled: Structs | Calls | None = None
+    families: dict[str, Family] = field(default_factory=dict)
+
+    def passes(self, path: str) -> bool:
+        """Whether `passed` names a file, or a folder it's in."""
+        return any(path.startswith(passed) if passed.endswith("/") else path == passed for passed in self.passed)
 
 
@@ -81,5 +142,5 @@ class OptionsReading:
     option's choices, or is left out, so that RetroArch starts them at the first. `left_out` gives the path:line of each
     option the list has and the build doesn't declare, but for those of the Options' `by_name`, and `unread` that of each
-    row the build leaves out whose key can't be read."""
+    row the build leaves out whose key can't be read. `made_keys` gives each of the Options' `families` what it's one for."""
 
     options: dict[str, CoreOption]
@@ -88,4 +149,5 @@ class OptionsReading:
     left_out: dict[str, str] = field(default_factory=dict)
     unread: tuple[str, ...] = ()
+    made_keys: dict[str, str] = field(default_factory=dict)
 
 
@@ -111,5 +173,5 @@ def _sweep(tree: Tree, options: Options) -> set[str]:
     marked = {path for path, line in tree.lines_holding((_SENDS, *options.flags), _C_FILES) if _SENDS in line or (path not in read and own_define.match(line))}
     for path in sorted(marked):
-        if any(path.startswith(passed) if passed.endswith("/") else path == passed for passed in options.passed):
+        if options.passes(path):
             continue
         code = _OWN_DEFINE.sub(lambda found: " " * len(found[0]), code_only(tree.read(path)))
@@ -163,5 +225,6 @@ class _Source:
         self.lines = without_comments(text.replace("\r\n", "\n").split("\n"), file)
         self.text = "\n".join(self.lines)
-        for number, (line, code) in enumerate(zip(self.lines, code_only(self.text).split("\n")), 1):
+        self.code = code_only(self.text)
+        for number, (line, code) in enumerate(zip(self.lines, self.code.split("\n")), 1):
             if line.endswith("\\") and not code.endswith("\\"):  # C takes the next line into it too
                 raise ScanError(f"{file}:{number}: a // comment or a text that goes on past a backslash at the line's end, which this reader doesn't follow")
@@ -255,4 +318,12 @@ class _Build:
         return None
 
+    def after(self, source: int, offset: int) -> tuple[int, Iterator[_Token]]:
+        """The tokens the build compiles from an offset in a source's text on, and the line that is on."""
+        text, file = self.sources[source].text, self.sources[source].file
+        start, column = text.count("\n", 0, offset) + 1, offset - (text.rfind("\n", 0, offset) + 1)
+        lines = self.sources[source].lines
+        walk = compiled(lines, start - 1, len(lines) - 1, lambda expression, number: self.holds(source, expression, number), file, follows_file=True)
+        return start, self.tokens((number, line[column:] if number == start else line) for number, line in walk)
+
     def tokens(self, lines: Iterable[tuple[int, str]]) -> Iterator[_Token]:
         """The tokens of some lines of the options file."""
@@ -281,4 +352,5 @@ class _Build:
         elif define.body is not None:
             return define.body
+        self.set_once(name, where)
         constant = re.compile(
             rf'^[ \t]*(?:(?:static|constexpr|inline|const)\s+)*char\s*(?:const\s*)?(?:\*\s*(?:(?:const|constexpr)\s+)?{name}|{name}\s*\[\s*\])\s*=\s*("(?:\\.|[^"\\\n])*")\s*;',
@@ -294,4 +366,12 @@ class _Build:
 
 
+    def set_once(self, name: str, where: str) -> None:
+        """A name is set where it's declared and nowhere else. One set again as the core runs stands for more than that text or list."""
+        for source in self.sources:
+            for found in re.finditer(rf"^(.*?)(?<![\w.>]){name}\s*(?:\[[^\]\n]*\]\s*)*=(?!=)", source.code, re.MULTILINE):
+                if re.fullmatch(r"\s*(?!else\b)(?:\w+[\s*]+)+", found[1]) is None:  # else the type it's declared with
+                    raise ScanError(f"{where}: {name} is set again on line {source.code.count(chr(10), 0, found.start(1)) + 1} of {source.file}, so what it stands for as the core runs has to be read")
+
+
 def _absent(tree: Tree, file: str, name: str) -> None:
     """A build file that doesn't hold a name, on its own or as -DNAME."""
@@ -372,7 +452,6 @@ def read_options(tree: Tree, options: Options) -> OptionsReading:
 
     tokens = build.spelled_out(build.tokens(listed()))
-    read: dict[str, CoreOption] = {}
-    where: dict[str, str] = {}
-    first_choice, filled, ended = [], set(), 0
+    found = Found(tree, options)
+    ended = 0
     for row in _braced(tokens, options.file, start):
         at = f"{options.file}:{row.line}"
@@ -384,14 +463,32 @@ def read_options(tree: Tree, options: Options) -> OptionsReading:
             ended = row.line
             continue
-        key, label, declared, values = _row(row.value, _LAYOUTS[kind], at)
-        if key in read:
-            raise ScanError(f"{at}: {key} is declared twice, first at {where[key]}")
+        found.add(*_row(row.value, _LAYOUTS[kind], at), at)
+    return found.reading(start, _keys(build, start, column, end))
+
+
+class Found:
+    """The options of a core as a reader finds them, each settled as it's added: its choices, by the Options' `filled` where the
+    core makes them, and the default RetroArch starts at."""
+
+    def __init__(self, tree: Tree, options: Options) -> None:
+        self._tree, self._options = tree, options
+        self._read: dict[str, CoreOption] = {}
+        self._where: dict[str, str] = {}
+        self._first_choice: list[str] = []
+        self._filled: set[str] = set()
+
+    def add(self, key: str, label: str, declared: str | None, values: list[tuple[str, str | None]], at: str, worded: bool = False) -> None:
+        """An option as the source declares it, at a path:line. `worded` says some of its choices, or its default, are in the
+        language RetroArch is set to, so that `values`, the English ones, aren't the whole of them."""
+        options = self._options
+        if key in self._read:
+            raise ScanError(f"{at}: {key} is declared twice, first at {self._where[key]}")
         names = [name for name in options.filled if (key.startswith(name[:-1]) if name.endswith("*") else key == name)]
-        filled.update(names)
+        self._filled.update(names)
         fill = options.filled[names[0]] if names else None
         if fill is not None:
-            held(tree, f"{key}'s choices", fill.rests_on, _FIX)
+            held(self._tree, f"{key}'s choices", fill.rests_on, _FIX)
         if isinstance(fill, Table):
-            values = _table(tree, options, fill)
+            values = _table(self._tree, options, fill)
         elif isinstance(fill, Open):
             values = [*fill.always, *(choice for choice in values if choice not in fill.always)]
@@ -400,34 +497,48 @@ def read_options(tree: Tree, options: Options) -> OptionsReading:
         chosen = [value for value, _label in values]
         default = declared
-        if declared not in chosen and not (isinstance(fill, Open) and declared):  # an open list may gain the default as the core runs
+        if isinstance(fill, Open) and fill.makes_default:
+            if declared:
+                raise ScanError(f"{at}: {key} is declared with the default {declared!r}, and the core's Options says the core makes it as it runs")
+            default = None
+        elif declared not in chosen and not (isinstance(fill, Open) and declared):  # an open list may gain the default as the core runs
             if not chosen:
                 raise ScanError(f"{at}: {key} has no default and no choice to start at")
             default = chosen[0]
             if declared or fill is None:  # a list the core fills may well declare none
-                first_choice.append(key)
+                self._first_choice.append(key)
         try:
-            read[key] = CoreOption(label, default, tuple(values), isinstance(fill, Open))
+            self._read[key] = CoreOption(label, default, tuple(values), worded or isinstance(fill, Open))
         except ValueError as exc:
             raise ScanError(f"{at}: {key}: {exc}") from exc
-        where[key] = at
-    if not read:
-        raise ScanError(f"{options.file}:{start}: the list holds no option")
-    if unused := options.filled.keys() - filled:
-        raise ScanError(f"{options.file}: declares no {', '.join(sorted(unused))}, which the core's Options says how the core fills")
-    keys: dict[str, int] = {}
-    unread: dict[str, None] = {}
-    for key, number in _keys(build, start, column, end):
-        if key is None:
-            unread[f"{options.file}:{number}"] = None
-        else:
-            keys[key] = number
-    if lost := read.keys() - keys.keys():
-        raise ScanError(f"{options.file}:{start}: {', '.join(sorted(lost))} not found again among the list's rows in every branch: teach _keys the row's form")
-    left_out = {key: f"{options.file}:{number}" for key, number in keys.items() if key not in read}
-    for key, pins in options.by_name.items():
-        held(tree, f"{key} being asked for by name", pins, "find whether the core still asks for it, and fix the core's Options")
-        if left_out.pop(key, None) is None:
-            raise ScanError(f"{options.file}: {key}, which the core's Options says the build doesn't declare, {f'is declared at {where[key]}' if key in read else 'is in no row of the list: the row has gone, or the start of every key is read wrong'}")
-    return OptionsReading(read, where, tuple(sorted(first_choice)), left_out, tuple(unread))
+        self._where[key] = at
+
+    def reading(self, start: int, rows: Iterable[tuple[str | None, int]]) -> OptionsReading:
+        """What was read, once it's held against `rows`: the key and line of each row the source has, whether the build
+        compiles it or not, with None for a key that can't be read. `start` is the line the options begin at."""
+        options, read, where = self._options, self._read, self._where
+        if not read:
+            raise ScanError(f"{options.file}:{start}: the list holds no option")
+        if unused := options.filled.keys() - self._filled:
+            raise ScanError(f"{options.file}: declares no {', '.join(sorted(unused))}, which the core's Options says how the core fills")
+        keys: dict[str, int] = {}
+        unread: dict[str, None] = {}
+        for key, number in rows:
+            if key is None:
+                unread[f"{options.file}:{number}"] = None
+            else:
+                keys[key] = number
+        if lost := read.keys() - keys.keys():
+            raise ScanError(f"{options.file}:{start}: {', '.join(sorted(lost))} not found again among the list's rows in every branch: teach _keys the row's form")
+        left_out = {key: f"{options.file}:{number}" for key, number in keys.items() if key not in read}
+        for key, pins in options.by_name.items():
+            held(self._tree, f"{key} being asked for by name", pins, "find whether the core still asks for it, and fix the core's Options")
+            if left_out.pop(key, None) is None:
+                raise ScanError(f"{options.file}: {key}, which the core's Options says the build doesn't declare, {f'is declared at {where[key]}' if key in read else 'is in no row of the list: the row has gone, or the start of every key is read wrong'}")
+        for pattern, family in options.families.items():
+            held(self._tree, f"the keys {pattern}", family.rests_on, "read how the core makes those keys now, and fix the core's Options")
+            if one := next((key for key in read if fnmatchcase(key, pattern)), None):
+                raise ScanError(f"{where[one]}: {one} is one of the keys {pattern}, which the core's Options says the core makes as it runs")
+        made = {pattern: family.one_for for pattern, family in options.families.items()}
+        return OptionsReading(read, where, tuple(sorted(self._first_choice)), left_out, tuple(unread), made)
 
 
@@ -579,17 +690,8 @@ def _choices(listed: list[_Field], key: str, at: str) -> list[tuple[str, str | N
 def _table(tree: Tree, options: Options, table: Table) -> list[tuple[str, str | None]]:
     """The first text of each row of a table, as the choices the core makes of it."""
-    build = _Build(tree, Options(table.file, flags=options.flags))
-    source = build.sources[0]
-    heads = list(re.finditer(rf"^[^\n;/#]*\b{re.escape(table.name)}\s*\[[^\]\n]*\]\s*=\s*\{{", source.text, re.MULTILINE))
-    if len(heads) != 1:
-        raise ScanError(f"{table.file}: declares {len(heads)} tables {table.name}, not one")
-    end = heads[0].end()
-    start, column = source.text.count("\n", 0, end) + 1, end - (source.text.rfind("\n", 0, end) + 1)
-    walk = compiled(source.lines, start - 1, len(source.lines) - 1, lambda expression, number: build.holds(0, expression, number), table.file, follows_file=True)
-    if not build.compiles(0, source.text.count("\n", 0, heads[0].start()) + 1):
-        raise ScanError(f"{table.file}:{start}: the build doesn't compile the table {table.name}")
+    start, tokens = _array(tree, options, table.file, table.name)
     values: list[tuple[str, str | None]] = []
     depth, row = 0, None  # `row`: the first text of the row that is open, None once it is whole
-    for token in build.tokens((number, line[column:] if number == start else line) for number, line in walk):
+    for token in tokens:
         where = f"{table.file}:{token.line}"
         if row is not None and token.kind == "text":
@@ -608,2 +710,16 @@ def _table(tree: Tree, options: Options, table: Table) -> list[tuple[str, str |
             return values
     raise ScanError(f"{table.file}:{start}: the table {table.name} never ends")
+
+
+def _array(tree: Tree, options: Options, file: str, name: str) -> tuple[int, Iterator[_Token]]:
+    """The one array `name` of a file, as the build compiles it: the line its list starts on, and the tokens after the opening
+    brace, on past the list's end."""
+    build = _Build(tree, Options(file, flags=options.flags))
+    source = build.sources[0]
+    heads = list(re.finditer(rf"^[^\n;/#]*\b{re.escape(name)}(?:\s*\[[^\]\n]*\])+\s*=\s*\{{", source.text, re.MULTILINE))
+    if len(heads) != 1:
+        raise ScanError(f"{file}: declares {len(heads)} tables {name}, not one")
+    build.set_once(re.escape(name), file)
+    if not build.compiles(0, source.text.count("\n", 0, heads[0].start()) + 1):
+        raise ScanError(f"{file}:{source.text.count(chr(10), 0, heads[0].end()) + 1}: the build doesn't compile the table {name}")
+    return build.after(0, heads[0].end())
diff --git a/src/reap/scan/cores.py b/src/reap/scan/cores.py
index 8b4b944..683e127 100644
--- a/src/reap/scan/cores.py
+++ b/src/reap/scan/cores.py
@@ -19,5 +19,5 @@ from collections.abc import Mapping
 from dataclasses import dataclass, field
 
-from reap.appdata import CoreOption, StoredCore, option_json
+from reap.appdata import StoredCore, option_json
 from reap.errors import ScanError
 from reap.scan.apps.cpp import find, strip_comment
@@ -168,5 +168,5 @@ def compare(
         _compare_natives(report, stored, natives)
     if read is not None:
-        _compare_options(report, stored.options, read)
+        _compare_options(report, stored, read)
     return report
 
@@ -183,5 +183,6 @@ def _compare_natives(report: CoreReport, stored: StoredCore, natives: Mapping[st
 
 
-def _compare_options(report: CoreReport, stored: Mapping[str, CoreOption] | None, read: OptionsReading) -> None:
+def _compare_options(report: CoreReport, facts: StoredCore, read: OptionsReading) -> None:
+    stored = facts.options
     if stored is None:
         report.changed.append(f"options: none stored -> {_count(len(read.options), 'option')} ({next(iter(read.where.values()))})")
@@ -199,4 +200,12 @@ def _compare_options(report: CoreReport, stored: Mapping[str, CoreOption] | None
         if fields:
             report.changed.append(f"option {key}: {', '.join(fields)} ({read.where[key]})")
+    for pattern in sorted(read.made_keys.keys() | facts.made_keys.keys()):
+        old, new = facts.made_keys.get(pattern), read.made_keys.get(pattern)
+        if old is None:
+            report.new.append(f"keys {pattern}, one for {new}")
+        elif new is None:
+            report.gone.append(f"keys {pattern} (was one for {old})")
+        elif old != new:
+            report.changed.append(f"keys {pattern}: one for {old} -> one for {new}")
 
 
````

- [x] **Step 4: Run** the same. Expected: PASS. Then the whole suite.
- [x] **Step 5: Commit** `core options reader: the parts a reader of an assembled list shares, and the families of keys a core makes`

### Task 4: The reader of a list put together

**Files:** Create `src/reap/scan/assembled.py`. Modify `src/reap/scan/cores.py`. Test: `tests/test_scan_assembled.py`, `tests/test_scan_cli.py`

**Interfaces:**
- Consumes: Task 3's names.
- Produces: `read_assembled(tree: Tree, options: Options) -> OptionsReading`, which `reap.scan.cores.options` calls where `spec.options.assembled` is set.

- [x] **Step 1: Write the tests,** `tests/test_scan_assembled.py`

````python
import re

import pytest

from reap.appdata import CoreOption
from reap.errors import ScanError
from reap.scan.assembled import read_assembled
from reap.scan.coreoptions import Calls, Family, Open, Options, Structs, Texts, Unset
from reap.scan.tree import DictTree

SEND = "environ_cb(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &options_us);"
OFF_ON = (("off", None), ("on", None))


def struct(name, key=None, default='"off"', label='"Label"', values='{ "off", NULL }, { "on", NULL }, { NULL, NULL }'):
    key = f'"core-{name}"' if key is None else key
    return f"static struct retro_core_option_v2_definition var_{name} = {{\n{key}, {label}, NULL, \"{{ help; }}\", NULL, NULL,\n{{ {values} }},\n{default}\n}};\n"


def scan(files, options):
    return read_assembled(DictTree(files), options)


# --- structs pushed onto a list, as FinalBurn Neo has them --------------------------------------------

PUSHED = Structs(
    "set_environment",
    r"list \. push_back \( & (?P<struct>\w+) \)",
    lists=("list", "defs"),
    known=(("core.cpp", r"^std::vector<const option\*> list;$"), ("core.cpp", r"^defs\[i\] = \*list\[i\];$")),
    texts=Texts("text.cpp", "all_texts", "pText", (("text.cpp", r"^pText\[i\] = all_texts\[language\]\[i\];$"),)),
)
DIPS = {"core-dip-*": Family("each switch", (("dips.cpp", r'^key = "core-dip-" << name;$'), ("core.cpp", r"^defs\[n\]\.key = dips\[d\]\.name;$")))}
TEXT_H = '#define T_ONE pText[  0]\n#define T_TWO pText[1]\n#define T_LIKE_TWO T_TWO\n#define T_PLAIN "Plain"\n#define T_LOOP T_POOL\n#define T_POOL T_LOOP\n#define T_EMPTY\n'
TEXT_CPP = 'static const char* all_texts[2][2] = {\n{\n"one", // the first\n"t" "wo",\n},\n{ "\\u4e00", "\\u4e8c" }\n};\npText[i] = all_texts[language][i];\n'
LOOP = "for (int d = 0; d < dips.size(); d++)\n{\ndefs[n].category = 0;\ndefs[n].key = dips[d].name;\nfor (int v = 0; v < 4; v++)\n{\ndefs[n].values[v].value = 0;\n}\nn++;\n}\n"


def pushing(*names):
    return "".join(f"list.push_back(&var_{name});\n" for name in names)


def pushed(body, structs=struct("a") + struct("b"), loop=LOOP, end=SEND, below="", **files):
    text = f"{structs}\nvoid set_environment()\n{{\nstd::vector<const option*> list;\n{body}defs[i] = *list[i];\n{loop}{end}\nif (version < 2) {{ free(defs); }}\n}}\n{below}"
    return {"core.cpp": text, "text.h": TEXT_H, "text.cpp": TEXT_CPP, "dips.cpp": 'key = "core-dip-" << name;\n', "Android.mk": "\n", **files}


def pushed_options(**how):
    return Options("core.cpp", **{"headers": ("text.h",), "flags": {"DEBUG": Unset(("Android.mk",))}, "assembled": PUSHED, "families": DIPS, **how})


def read_pushed(body, options=None, **given):
    return scan(pushed(body, **given), options or pushed_options())


def pushed_problem(message, body, options=None, **given):
    with pytest.raises(ScanError, match=message):
        read_pushed(body, options, **given)


def test_each_struct_put_in_the_list_is_an_option_under_a_condition_or_not():
    found = read_pushed(pushing("a") + "if (game.has_b)\n{\nif (more)\n{\n" + pushing("b") + "}\n}\nelse\n{\nlog();\n}\n")
    assert found.options == {"core-a": CoreOption("Label", "off", OFF_ON), "core-b": CoreOption("Label", "off", OFF_ON)}
    assert found.where == {"core-a": "core.cpp:1", "core-b": "core.cpp:6"} and found.left_out == {} and found.unread == ()
    assert found.made_keys == {"core-dip-*": "each switch"}


def test_a_text_the_core_replaces_is_the_tables_english_one_and_its_option_is_open():
    found = read_pushed(
        "var_a.desc = T_ONE;\nvar_a.info = T_NOWHERE;\nvar_a.values[1].value = T_LIKE_TWO;\nvar_a.default_value = T_TWO;\n" + pushing("a")
        + 'if (x)\n{\nvar_b.desc = T_PLAIN;\nvar_b.values[ 0].label = T_ONE;\nvar_b.values[1].label = NULL "";\nvar_b.default_value = "on";\n'.replace(' NULL "";', ' "On" "!";') + pushing("b") + "}\n"
    ).options
    assert found["core-a"] == CoreOption("one", "two", (("off", None), ("two", None)), open=True)
    assert found["core-b"] == CoreOption("Plain", "on", (("off", "one"), ("on", "On!")))  # a menu's word alone leaves the choices known


@pytest.mark.parametrize("change, default", [("values[1].value", "off"), ("default_value", "off")])
def test_a_choice_or_a_default_from_the_table_is_enough_to_open_an_option(change, default):
    option = read_pushed(f"var_a.{change} = T_ONE;\n" + pushing("a"), structs=struct("a", values='{ "off", NULL }, { "one", NULL }')).options["core-a"]
    assert option.open and option.default == ("one" if change == "default_value" else default)


def test_a_struct_the_build_leaves_out_or_never_sends_is_left_out_with_its_line():
    structs = struct("a") + "#ifdef DEBUG\n" + struct("b") + "#endif\n" + struct("c")
    found = read_pushed(pushing("a") + "#ifdef DEBUG\n" + pushing("b") + "#endif\n", structs=structs)
    assert list(found.options) == ["core-a"] and found.left_out == {"core-b": "core.cpp:8", "core-c": "core.cpp:14"}
    pushed_problem("core.cpp:.*: puts var_b in the list, and no struct of that name is compiled", pushing("a", "b"), structs=structs)
    both = "#ifdef DEBUG\n" + struct("a", '"core-debug"') + "#else\n" + struct("a") + "#endif\n"
    found = read_pushed(pushing("a"), structs=both)
    assert list(found.options) == ["core-a"] and found.left_out == {"core-debug": "core.cpp:3"}


@pytest.mark.parametrize("body, message", [
    ("list.emplace_back(&var_a);\n", r"core.cpp:15: `list \. emplace_back \( & var_a \)` in set_environment, which this reader doesn't follow"),
    ("var_a.info = var_a.desc = T_ONE;\n", "`var_a . info = var_a . desc = T_ONE` in set_environment, which"),
    ("if (x) list.push_back(&var_a);\n", r"`if \( x \) list \. push_back \( & var_a \)` in set_environment, which"),
    ("push_more(list);\n", "`push_more \\( list \\)` in set_environment, which"),
    ("tweak(&var_a);\n", "`tweak \\( & var_a \\)` in set_environment, which"),
    ("if (list.size())\n{\nx();\n}\n", "`if \\( list . size \\( \\) \\)` in set_environment, which"),
    ('var_a.key = "x";\n', "which this reader doesn't follow"),
    ('var_a.values[i].value = "x";\n', "which this reader doesn't follow"),
    ('var_a.values = "x";\n', "which this reader doesn't follow"),
    ('var_a.desc[0] = "x";\n', "which this reader doesn't follow"),
    ('defs[0].default_value = "x";\n', "which this reader doesn't follow"),
    (pushing("a", "a"), "puts var_a in the list twice, first on line 15"),
    ("for (;;)\n{\n" + pushing("a") + "}\n", "puts var_a in the list in a loop"),
    (pushing("a") + 'var_a.desc = "x";\n', "core.cpp:16: changes var_a once it's in the list"),
    ('if (x)\n{\nvar_a.desc = "x";\n}\n' + pushing("a"), "core.cpp:17: changes core-a under a condition of its own"),
    ('while (x)\n{\nvar_a.desc = "x";\n}\n' + pushing("a"), "changes core-a under a condition of its own"),
    ('var_a.values[2].value = "x";\n' + pushing("a"), "changes choice 2 of core-a, which has 2"),
    ("var_a.desc = NULL;\n" + pushing("a"), "sets core-a's desc to no text"),
    ("var_a.desc = f();\n" + pushing("a"), "core.cpp:15: f has no text this reader finds"),
    ('var_a.desc = NULL "x";\n' + pushing("a"), "can't read the text here"),
    ("var_a.desc = T_EMPTY;\n" + pushing("a"), "can't read the text here"),
    ("var_a.desc = pText[0][1];\n" + pushing("a"), "pText has no text this reader finds"),
    ("var_a.desc = 3;\n" + pushing("a"), "core.cpp:15: can't read the text here"),
    ("var_a.desc = T_LOOP;\n" + pushing("a"), "stands for itself"),
    ("var_a.desc = pText[9];\n" + pushing("a"), "core.cpp:15: the first row of all_texts has no text 9"),
    (pushing("a") + "return;\n", "core.cpp:16: set_environment ends here for every game"),
    ("x = '}';\n" + pushing("a"), "core.cpp:15: a character in set_environment"),
    ("if (x)\n{\ny()\n}\n" + pushing("a"), "a statement of set_environment with no end"),
])
def test_a_statement_about_an_option_the_reader_doesnt_know_is_a_scanner_problem(body, message):
    pushed_problem(message, body)


def test_the_functions_own_blocks_lists_and_returns_are_followed():
    body = 'static struct category cats[] =\n{\n{ "a", "A" },\n{ 0 },\n};\nfor (;;) x();\n{\n' + pushing("a") + "}\nif (x)\n{\nreturn;\n}\n" + pushing("b")
    assert list(read_pushed(body).options) == ["core-a", "core-b"]
    sends_first = f"void s()\n{{\n{SEND}\n}}\n" + struct("a")
    pushed_problem("core.cpp: set_environment never ends", pushing("a") + "if (x)\n{\n#ifdef DEBUG\n}\n#endif\n", structs=sends_first, end="")


def test_a_family_may_be_added_by_a_call_and_a_loop_that_gives_no_key_isnt_followed():
    cards = {"core-card-*": Family("each card", (("core.cpp", r"^add_cards\(list\);$"),)), **DIPS}
    assert set(read_pushed(pushing("a") + "add_cards(list);\n", pushed_options(families=cards)).made_keys) == {"core-card-*", "core-dip-*"}
    pushed_problem("`for \\( ; ; \\)` in set_environment|`add_cards \\( list \\)` in set_environment", pushing("a") + "for (;;)\n{\nadd_cards(list);\n}\n", pushed_options(families=cards))


def test_a_line_listed_for_another_file_accounts_for_none_of_this_ones():
    how = Structs(PUSHED.function, PUSHED.adds, PUSHED.lists, (*PUSHED.known, ("dips.cpp", r"^push_more\(list\);$")))
    dips = {"dips.cpp": 'key = "core-dip-" << name;\npush_more(list);\n'}
    assert read_pushed(pushing("a"), pushed_options(assembled=how), **dips).options
    pushed_problem("`push_more \\( list \\)` in set_environment", pushing("a") + "push_more(list);\n", pushed_options(assembled=how), **dips)
    pushed_problem("pText has no text this reader finds", "var_a.desc = T_ONE;\n" + pushing("a"), pushed_options(assembled=how), **dips)  # no table is named


def test_what_happens_to_the_options_elsewhere_in_the_file_is_a_scanner_problem():
    ask = "void check()\n{\nvar.key = var_a.key;\nask(var_b.key);\n/* var_a.desc */\n}\n"
    assert read_pushed(pushing("a", "b"), below=ask).options
    for line, name in {'var_a.default_value = "on";': "var_a", "var_b.key = 0;": "var_b", "x = &var_a;": "var_a", "list.clear();": "list"}.items():
        pushed_problem(f"core.cpp:.*: names {name} outside set_environment", pushing("a", "b"), below=f"void later()\n{{\n{line}\n}}\n")
    pushed_problem("names var_a outside set_environment", pushing("a"), end=f'{SEND}\nvar_a.desc = "x";')
    pushed_problem("'.*', which the core's list of options rests on, matches nothing", pushing("a").replace("list.", "x.") + "list = 0;\n", options=pushed_options(assembled=Structs("set_environment", "x", ("list",), (("core.cpp", "^nowhere$"),))))


def test_a_familys_loop_is_passed_over_and_touches_nothing_else():
    for line in ('defs[0].default_value = "x";', 'var_a.default_value = "x";', "defs[n] = var_z;", "swap(defs);"):
        pushed_problem("in set_environment, which this reader doesn't follow", pushing("a"), loop=LOOP.replace("n++;", f"{line}\nn++;"))
    for line in ('defs[n].key = "core-fixed";', 'if (x) defs[n].key = "core-fixed";'):  # a key that is none of the family's
        pushed_problem("in set_environment, which this reader doesn't follow", pushing("a"), loop=LOOP.replace("n++;", f"{line}\nn++;"))
    assert read_pushed(pushing("a"), loop=LOOP.replace("n++;", "if (defs[n].key == 0) x();\nn++;")).options
    another = LOOP.replace("dips", "cards")
    pushed_problem(r"`defs \[ n \] . category = 0` in set_environment, which", pushing("a"), loop=LOOP + another)
    pushed_problem("'.*', which the keys core-dip-\\* rests on, matches nothing: read how the core makes those keys now", pushing("a"), **{"dips.cpp": ""})
    pushed_problem("core.cpp:1: core-dip-a is one of the keys core-dip-\\*", pushing("a"), structs=struct("a", '"core-dip-a"'))


def test_the_function_is_the_one_the_build_compiles_and_ends_at_the_call_that_sends_the_list():
    body = pushing("a")
    text = pushed(body)["core.cpp"]
    for change, message in {
        text.replace("void set_environment()", "void set_environments()"): "core.cpp: defines 0 functions set_environment, not one",
        text + "void set_environment()\n{\n}\n": "core.cpp: defines 2 functions set_environment, not one",
        text.replace("}\n}\n", "}\n"): "a brace that is never closed",
        text.replace("SET_CORE_OPTIONS_V2,", "SET_VARIABLES,"): "core.cpp: sends no list of retro_core_option_v2_definition now",
    }.items():
        pushed_problem(message, body, **{"core.cpp": change})
    twice = text + "#ifdef DEBUG\nvoid set_environment()\n{\n}\n#endif\nbool f()\n{\nif (set_environment()) {\n}\n}\n"
    assert read_pushed(body, **{"core.cpp": twice}).options
    pushed_problem("asks for WHATEVER, which nothing settles", "#ifdef WHATEVER\n" + body + "#endif\n")
    assert read_pushed(body + "#if 0\nlist.sort();\n#endif\n").options
    own = "#define HAS_B\n" + struct("a") + "#ifdef HAS_B\n" + struct("b") + "#endif\n"  # a name the file itself defines
    assert set(read_pushed(pushing("a") + "#ifdef HAS_B\n" + pushing("b") + "#endif\n", structs=own).options) == {"core-a", "core-b"}


def test_a_second_list_sent_from_the_file_is_a_scanner_problem():
    pushed_problem("core.cpp:.*: sends options a second time, and the reader reads one list", pushing("a"), below=f"void early()\n{{\n{SEND}\n}}\n")
    assert read_pushed(pushing("a"), below="env(RETRO_ENVIRONMENT_SET_VARIABLES, v); // RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2\n").options  # for an older RetroArch


def test_a_list_or_a_struct_every_file_can_change_is_looked_for_in_the_others():
    shared = "struct retro_core_options_v2 sent = {\ncats,\nrows\n};\n"
    how = Structs(PUSHED.function, PUSHED.adds, (*PUSHED.lists, "sent"), (*PUSHED.known, ("core.cpp", r"struct retro_core_options_v2 sent = \{$")))
    other = {"other.c": "// sent, var_a\nabsent();\nsent.definitions[0].desc = 0;\n", "docs.md": "sent"}
    pushed_problem("other.c: names sent, which core.cpp declares for every file", pushing("a"), pushed_options(assembled=how), structs=shared + struct("a"), **other)
    assert read_pushed(pushing("a"), pushed_options(assembled=how), structs="static " + shared + struct("a"), **other).options
    for passed in ("other.c", "other"):
        files = {"other/x.c" if passed == "other" else "other.c": other["other.c"]}
        assert read_pushed(pushing("a"), pushed_options(assembled=how, passed={passed if passed == "other.c" else "other/": "why"}), structs=shared + struct("a"), **files).options
    open_struct = struct("a").removeprefix("static ")
    pushed_problem("other.c: names var_a, which core.cpp declares for every file", pushing("a"), structs=open_struct, **{"other.c": "extern struct x var_a;\n"})
    assert read_pushed(pushing("a"), structs=open_struct, **{"other.c": "var_ab = 0;\n"}).options


def test_a_struct_that_isnt_an_option_in_the_v2_form_is_a_scanner_problem():
    pushed_problem("core.cpp:12: the list holds no option", "")
    pushed_problem("var_a has no key, and is put in the list", pushing("a", "b"), structs=struct("a", "NULL") + struct("b"))
    pushed_problem("core.cpp:1: a row of 6 fields, not 8", pushing("a"), structs=struct("a").replace("NULL, NULL,\n", "\n"))
    pushed_problem("core.cpp:6: var_a is defined twice, first on line 1", pushing("a"), structs=struct("a") * 2)
    pushed_problem("core.cpp:1: core-a has one choice", pushing("a"), structs=struct("a", values='{ "off", NULL }'))
    pushed_problem("core-a is declared twice, first at core.cpp:1", pushing("a", "b"), structs=struct("a") + struct("b", '"core-a"'))
    pushed_problem("core.cpp: defines no retro_core_option_v2_definition the build compiles", "", structs="#ifdef DEBUG\n" + struct("a") + "#endif\n")
    assert read_pushed(pushing("a"), structs=struct("a", default='"none"')).first_choice == ("core-a",)


def test_the_table_of_texts_starts_with_a_row_and_is_copied_by_the_lines_given():
    change = "var_a.desc = T_ONE;\n" + pushing("a")
    pushed_problem("text.cpp:1: all_texts doesn't start with a row of texts", change, **{"text.cpp": TEXT_CPP.replace("{\n{", "{\n0, {")})
    pushed_problem("which the language of the menu's texts rests on, matches nothing", change, **{"text.cpp": TEXT_CPP.replace("[language]", "[0]")})
    pushed_problem("text.cpp: declares 0 tables all_texts, not one", change, **{"text.cpp": "pText[i] = all_texts[language][i];\n"})


# --- structs put in the slots of an enum, as MAME 2003-Plus has them -----------------------------------

SLOTS = Structs(
    "init_options",
    r"defaults \[ (?P<slot>\w+) \] = (?P<struct>\w+)",
    lists=("defaults",),
    slots=("core.h", "SLOTS"),
    known=(("core.c", r"^sent\[n\] = defaults\[i\];$"),),
)
CORE_H = '#ifdef __cplusplus\nextern "C" {\n#endif\n#define NAME "core"\n#define CPUS 2 /* most */\nenum SLOTS /* the order */\n{\n  OPT_A = 0,\n  OPT_CLOCK, /* CPU 1 */\n  OPT_CLOCK_2,\n#if (HAS_X || HAS_Y)\n  OPT_X,\n#endif\n  OPT_B,\n  OPT_end /* last */\n};\n'
CLOCK_LOOP = "for(cpu = 0; cpu < CPUS; cpu++)\n{\ndefaults[OPT_CLOCK + cpu] = var_clock;\ndefaults[OPT_CLOCK + cpu].key = keys[cpu];\n}\n"
FILLS = "defaults[OPT_A] = var_a;\n" + CLOCK_LOOP + "#if (HAS_X || HAS_Y)\ndefaults[OPT_X] = var_x;\n#endif\ndefaults[OPT_B] = var_b;\ndefaults[OPT_end] = var_null;\n"
STRUCTS = struct("a", 'NAME"_a"') + struct("b", 'NAME "_b"') + struct("clock", 'NAME"_clock"') + struct("x", 'NAME"_x"') + struct("null", "NULL")


def slotted(fills=FILLS, structs=STRUCTS, header=CORE_H, below="", clocks=r"OPT_CLOCK \+ cpu"):
    families = {"core_*clock*": Family("each CPU", (("core.c", rf"^defaults\[{clocks}\]\.key = keys\[cpu\];$"),))}
    return scan(
        {"core.c": f"{structs}void init_options(void)\n{{\nint cpu;\n{fills}send();\n}}\nvoid send(void)\n{{\nsent[n] = defaults[i];\n{SEND}\n}}\n{below}", "core.h": header, "Android.mk": "\n"},
        Options("core.c", headers=("core.h",), flags={name: Unset(("Android.mk",)) for name in ("HAS_X", "HAS_Y")}, assembled=SLOTS, families=families),
    )


def slotted_problem(message, **given):
    with pytest.raises(ScanError, match=message):
        slotted(**given)


def test_each_struct_in_a_slot_with_a_key_of_its_own_is_an_option():
    found = slotted()
    assert found.options == {"core_a": CoreOption("Label", "off", OFF_ON), "core_b": CoreOption("Label", "off", OFF_ON)}
    assert found.left_out == {"core_x": "core.c:17"}  # and nothing of the clock's, whose own key is never sent
    assert found.made_keys == {"core_*clock*": "each CPU"}
    assert slotted(fills=FILLS.replace("CPUS", "2"), structs=STRUCTS.replace(struct("null", "NULL"), "static struct retro_core_option_v2_definition var_null = {};\n")).options == found.options
    assert slotted(fills='var_a.default_value = "on";\n' + FILLS).options["core_a"].default == "on"


def test_a_slot_with_no_option_ends_the_list_so_it_is_a_scanner_problem():
    slotted_problem("core.c: nothing fills the slot OPT_B of SLOTS, and the list RetroArch gets ends at an empty one", fills=FILLS.replace("defaults[OPT_B] = var_b;\n", ""))
    slotted_problem("nothing fills the slot OPT_X of SLOTS", header=CORE_H.replace("#if (HAS_X || HAS_Y)\n  OPT_X,\n#endif\n", "OPT_X,\n"))
    slotted_problem("nothing fills the slot OPT_CLOCK_3 of SLOTS", header=CORE_H.replace("OPT_CLOCK_2,", "OPT_CLOCK_2,\nOPT_CLOCK_3,"))
    slotted_problem("core.c:.*: fills the slot OPT_B, which has var_b", header=CORE_H.replace("CPUS 2", "CPUS 3"))
    slotted_problem("fills the slot OPT_B only under a condition", fills=FILLS.replace("defaults[OPT_B] = var_b;", "if (x)\n{\ndefaults[OPT_B] = var_b;\n}"))
    slotted_problem("fills the slot OPT_A again, which had var_a", fills=FILLS.replace("[OPT_B]", "[OPT_A]"))
    slotted_problem("fills OPT_NEW, which SLOTS in core.h doesn't list", fills=FILLS + "defaults[OPT_NEW] = var_x;\n")
    slotted_problem("the slots of SLOTS with no option are filled by none, and the last alone, OPT_end, should be", fills=FILLS.replace("var_null", "var_x"))
    slotted_problem("filled by var_none, var_null, and the last alone", structs=STRUCTS + struct("none", "NULL"), fills=FILLS.replace("= var_b", "= var_none"))


def test_an_enum_or_a_loop_the_reader_cant_follow_is_a_scanner_problem():
    slotted_problem("core.h:6: the slots of SLOTS aren't numbered one after another", header=CORE_H.replace("OPT_B,", "OPT_B = 9,"))
    slotted_problem("core.h: has 0 enums SLOTS, not one", header=CORE_H.replace("enum SLOTS", "enum SLOT"))
    for define in ("CPUS MAX_CPU", "CPU 2", "CPUS 2\n#undef CPUS"):
        slotted_problem("can't read CPUS, how many slots this fills", header=CORE_H.replace("CPUS 2", define))
    for place in ("cpu", "OPT_NOPE + cpu"):
        slotted_problem("in init_options, which this reader doesn't follow", fills=FILLS.replace("OPT_CLOCK + cpu", place), clocks=re.escape(place))
    for old, new in {"cpu = 0;": "cpu = 1;", "[OPT_CLOCK + cpu] = var_clock": "[OPT_CLOCK + cpu] = var_unknown"}.items():
        slotted_problem("in init_options, which this reader doesn't follow", fills=FILLS.replace(old, new))
    slotted_problem("in init_options, which this reader doesn't follow", fills=FILLS.replace("keys[cpu];\n", "keys[cpu];\ndefaults[OPT_A].desc = 0;\n"))
    slotted_problem("in init_options, which this reader doesn't follow", fills="if (x)\n{\n" + CLOCK_LOOP + "}\n" + FILLS.replace(CLOCK_LOOP, ""))
    slotted_problem("names defaults outside init_options", below='void per_game(void)\n{\ndefaults[OPT_A].default_value = "on";\n}\n')
    assert slotted(below="void ask(void)\n{\nvar.key = defaults[index].key;\n}\n").options


# --- one struct filled again for each option, as NeoCD has it -----------------------------------------

FILLED = Calls(
    "build", "fill", "option", r"list \. push \( option \)", lists=("list",),
    known=(("core.cpp", r"^list\.clear\(\);\ndefinition option;$"), ("core.cpp", r"^list\.push\(definition\{\}\);$"), ("core.cpp", r"^void fill\(definition& option, .*\)$")),
)
CONSTANTS = 'static constexpr const char* KEY_A = "core_a";\nstatic constexpr const char* ON = "On";\nstatic const char* const ON_OFF[] = { ON, "Off", NULL };\n'
BIOS = 'void fillBios(definition& option)\n{\noption = definition{};\noption.key = "core_bios";\noption.desc = "BIOS";\noption.values[0].value = files[0];\n}\n'
CALLS = 'fill(option, KEY_A, "A", "video", ON, ON_OFF);\nlist.push(option);\nif (!files.empty())\n{\nfillBios(option);\nlist.push(option);\n}\n'


def called(calls=CALLS, constants=CONSTANTS, bios=BIOS, below="", **options):
    text = f"{constants}void fill(definition& option, const char* key)\n{{\noption.key = key;\n}}\n{bios}void build()\n{{\nlist.clear();\ndefinition option;\n{calls}list.push(definition{{}});\n}}\n{below}void init()\n{{\n{SEND}\n}}\n"
    filled = {"core_bios": Open((("core.cpp", r"^option\.values\[0\]\.value = files\[0\];$"),), makes_default=True)}
    return scan({"core.cpp": text, "Android.mk": "\n"}, Options("core.cpp", **{"flags": {"X": Unset(("Android.mk",))}, "filled": filled, "assembled": FILLED, **options}))


def called_problem(message, *calls, **given):
    with pytest.raises(ScanError, match=message):
        called(*calls, **given)


def test_each_call_that_fills_the_struct_is_an_option_with_the_constants_it_names():
    found = called()
    assert found.options == {
        "core_a": CoreOption("A", "On", (("On", "On"), ("Off", "Off"))),
        "core_bios": CoreOption("BIOS", None, (), open=True),  # its choices and its default are the files on the device
    }
    assert found.where == {"core_a": "core.cpp:19", "core_bios": "core.cpp:23"} and found.left_out == {} and found.unread == ()


def test_a_call_the_build_leaves_out_is_named_by_its_line():
    found = called(CALLS + '#ifdef X\nfill(option, "core_x", "X", "video", ON, ON_OFF);\nlist.push(option);\n#endif\n')
    assert "core_x" not in found.options and found.unread == ("core.cpp:27",)
    assert called(below="void again(definition& option)\n{\nfillBios(option);\n}\n").unread == ()  # none of the list's


@pytest.mark.parametrize("old, new, message", [
    ("list.push(option);\nif", "if", "core.cpp:22: fills option again before core_a is in the list"),
    ("list.push(option);\n}", "}", "core.cpp:23: fills option with core_bios, and never puts it in the list"),
    ("list.push(option);\nif", "list.push(option);\nlist.push(option);\nif", "core.cpp:21: puts option in the list, and nothing fills it just before"),
    ("list.push(option);\nif", "if (x)\n{\nlist.push(option);\n}\nif", "puts option in the list, and nothing fills it just before"),
    ("list.push(option);\nif", 'option.default_value = "Off";\nlist.push(option);\nif', "`option . default_value = \"Off\"` in build, which this reader doesn't follow"),
    ("list.push(option);\nif", "list.push(option);\nlist.pop();\nif", "`list . pop \\( \\)` in build, which this reader doesn't follow"),
    ("if (!files.empty())", "for (auto& f : files)", "core.cpp:23: names the options in a loop"),
    ("KEY_A", "KEY_B", "KEY_B has no text this reader finds"),
    ("KEY_A", "NULL", "core.cpp:19: an option with no key"),
    ('"A"', "NULL", "core.cpp:19: an option with no label"),
    (", ON_OFF", "", "in build, which this reader doesn't follow"),
    ("ON_OFF", "make(ON, OFF)", "in build, which this reader doesn't follow"),
    ("ON_OFF", "LISTS[0]", "in build, which this reader doesn't follow"),
    ("ON_OFF", "OFF_ON", "core.cpp: declares 0 tables OFF_ON, not one"),
    ("fillBios", "fillFont", "core.cpp: defines 0 functions fillFont, not one"),
])
def test_a_call_the_reader_doesnt_know_is_a_scanner_problem(old, new, message):
    assert old in CALLS
    called_problem(message, CALLS.replace(old, new))


def test_a_list_or_a_function_of_an_options_own_the_reader_cant_follow_is_a_scanner_problem():
    called_problem("core.cpp:3: ON_OFF isn't a list of texts that ends in NULL", constants=CONSTANTS.replace(", NULL", ""))
    for old, new in {"{ ON,": "{ NULL,", '"Off"': '""', "ON, ": "{ ON }, ", 'ON, "Off", NULL ': ""}.items():
        called_problem("core.cpp:3: ON_OFF isn't a list of texts that ends in NULL", constants=CONSTANTS.replace(old, new))
    called_problem("fillBios sets the option's key twice", bios=BIOS.replace("option.desc", "option.key"))
    called_problem("fillBios sets the option's desc under a condition", bios=BIOS.replace('option.desc = "BIOS";', 'if (x)\n{\noption.desc = "BIOS";\n}'))
    for line in ('option.key = "core_bios";\n', 'option.desc = "BIOS";\n'):
        called_problem("fillBios gives an option no key or no label this reader finds", bios=BIOS.replace(line, ""))
    called_problem("core_bios's choices are made by fillBios: find how, and add it to `filled`", filled={})
    called_problem("core_bios's choices rests on, matches nothing", bios=BIOS.replace("files[0]", "names[0]"))
    called_problem("core.cpp: ON_OFF is set again on line 19 of core.cpp", 'ON_OFF[0] = "Auto";\n' + CALLS)
    called_problem("names list outside build", below="void later()\n{\nlist.clear();\n}\n")


def test_an_option_whose_default_the_core_makes_may_not_declare_one():
    filled = {"core_a": Open((("core.cpp", "^list.push\\(definition"),), makes_default=True), "core_bios": Open((("core.cpp", "^list.push\\(definition"),))}
    called_problem("core_a is declared with the default 'On', and the core's Options says the core makes it as it runs", filled=filled)
    called_problem("core_bios has no default and no choice to start at", filled={"core_bios": filled["core_bios"]})
````

and in `tests/test_scan_cli.py`:

````diff
diff --git a/tests/test_scan_cli.py b/tests/test_scan_cli.py
index 2a1d4d5..82c8904 100644
--- a/tests/test_scan_cli.py
+++ b/tests/test_scan_cli.py
@@ -21,5 +21,5 @@ from reap.scan import models
 from reap.scan.apps.native import Frame, PerGame, Read, Stated
 from reap.scan.cli import NOT_READ, main
-from reap.scan.coreoptions import Family, Options, Unset
+from reap.scan.coreoptions import Family, Options, Structs, Unset
 from reap.scan.cores import Spec
 from reap.scan.release import highest_tag
@@ -737,4 +737,15 @@ def test_cores_scan_and_accept_carry_the_options(tmp_path):
 
 
+def test_a_core_that_puts_its_list_together_is_read_by_the_reader_for_it(tmp_path):
+    source = (
+        'static struct retro_core_option_v2_definition opt = { "app_a", "Label", NULL, NULL, NULL, NULL, { { "off", NULL }, { "on", NULL } }, "off" };\n'
+        "void build(void)\n{\nadd(&opt);\nsend(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &list);\n}\n"
+    )
+    cache = BranchCache({"master": {**core_source("App"), "options.c": source}})
+    how = Structs("build", r"add \( & (?P<struct>\w+) \)", ("list",), (("options.c", "^send"),))
+    code, out, _err = run_cores(tmp_path, cache, "accept", "app", spec=replace(CORE, options=Options("options.c", assembled=how)), web=buildbot(BUILT))
+    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 1 option\n'
+
+
 def test_accept_stores_the_keys_the_core_makes_as_it_runs(tmp_path):
     spec = replace(CORE, options=Options("options.h", families={"app_dip_*": Family("each switch", (("options.h", "^environ_cb"),))}))
````

- [x] **Step 2: Run** `pytest -q tests/test_scan_assembled.py tests/test_scan_cli.py`. Expected: FAIL, `No module named 'reap.scan.assembled'`.
- [x] **Step 3: Write the code,** `src/reap/scan/assembled.py`

````python
"""The readers of a core that puts its list of options together as it runs, where reap.scan.coreoptions reads one that's
written out (docs/topics/scanning.md#a-core-that-puts-its-list-together). FinalBurn Neo and MAME 2003-Plus keep a struct for each
option (Structs), and NeoCD fills one struct again for each (Calls).

Each reads the function that does it, statement by statement, over the parts that read a list: the lines the build compiles, C's
texts, names replaced by their text. An option put in under a condition of the game's is an option like any other. A statement that
names the list, or an option's struct, and is none of the forms the reader knows is a ScanError, unless the core's Options lists
it: so is such a line anywhere else in the file."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from reap.errors import ScanError
from reap.scan.apps.cpp import code_only, enum, strip_comment
from reap.scan.apps.native import Pin, _plain, held
from reap.scan.coreoptions import (
    _C_FILES, _DIRECTIVE, _FIX, _LAYOUTS, Calls, Found, Options, OptionsReading, Structs, Texts, _array, _braced, _Build, _Field, _keys, _row, _sweep, _Token, _tokens,
    _unescaped,
)
from reap.scan.tree import Tree

_TYPE = "retro_core_option_v2_definition"  # the newest type RetroArch takes, and the one these cores fill
_OUTER = "retro_core_options_v2"  # what holds a list of them, and is sent
_SEND = "RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2"
_REPEATS = re.compile(r"(?:for|while|do|switch)(?!\w)")
_NOT_READ = ("info", "desc_categorized", "info_categorized", "category_key")  # the fields of an option reap doesn't store


def read_assembled(tree: Tree, options: Options) -> OptionsReading:
    """The core's options, from the function that puts its list together."""
    how, calls, build = options.assembled, _sweep(tree, options), _Build(tree, options)
    if "CORE_OPTIONS_V2" not in calls:
        raise ScanError(f"{options.file}: sends no list of {_TYPE} now: find what it sends, and fix the core's Options")
    if sent := [number for number, line in enumerate(build.sources[-1].code.split("\n"), 1) if _SEND in line][1:]:
        raise ScanError(f"{options.file}:{sent[0]}: sends options a second time, and the reader reads one list: find which one RetroArch keeps")
    held(tree, "the core's list of options", how.known, _FIX)
    reader = _Structs(tree, options, build) if isinstance(how, Structs) else _Calls(tree, options, build)
    return reader.read()


# --- A function's statements --------------------------------------------------------------------------


@dataclass(frozen=True)
class _Statement:
    """A statement of a function, or what opens one of its blocks (`if ( x )`): `text` holds its marks a space apart. `blocks` are
    those it's in, the outermost first, each its number and what opens it."""

    tokens: tuple[_Token, ...]
    blocks: tuple[tuple[int, str], ...]

    @property
    def text(self) -> str:
        return " ".join(f'"{token.text}"' if token.kind == "text" else token.text for token in self.tokens)

    @property
    def lines(self) -> range:
        return range(self.tokens[0].line, self.tokens[-1].line + 1)

    @property
    def repeats(self) -> tuple[int, ...]:
        """The loops and switches it's in."""
        return tuple(number for number, opens in self.blocks if _REPEATS.match(opens))


class _Function:
    """A function of the options file, by its one definition the build compiles."""

    def __init__(self, build: _Build, name: str) -> None:
        source = build.sources[-1]
        heads = [
            head for head in re.finditer(rf"^\w[^\n;#=/(]*\b{re.escape(name)}\s*\([^;{{}}]*\)\s*\{{", source.text, re.MULTILINE)
            if build.compiles(len(build.sources) - 1, source.text.count("\n", 0, head.end()) + 1)
        ]
        if len(heads) != 1:
            raise ScanError(f"{source.file}: defines {len(heads)} functions {name}, not one: {_FIX}")
        self.name, self._build, self._offset = name, build, heads[0].end()
        self.lines = range(source.text.count("\n", 0, heads[0].start()) + 1, _closed(source.text, self._offset - 1, source.file) + 1)

    def statements(self) -> list[_Statement]:
        """Its statements in order, down to the one that sends the list, where it has one."""
        file = self._build.sources[-1].file
        found: list[_Statement] = []
        open_: list[_Token] = []  # the statement being read
        blocks: list[tuple[int, str]] = []
        opened = 0  # the blocks opened so far, for their numbers
        deep = 0  # the brackets open in it, and an initialiser's braces
        for token in self._build.after(len(self._build.sources) - 1, self._offset)[1]:
            at = f"{file}:{token.line}"
            if token.kind == "'":
                raise ScanError(f"{at}: a character in {self.name}, which this reader doesn't follow")
            if deep == 0 and token.kind in (";", "}", "{") and not (open_ and open_[-1].kind == "="):
                if open_:
                    found.append(_Statement(tuple(open_), tuple(blocks)))
                    if _SEND in found[-1].text:
                        return found
                if token.kind == "{":
                    opened += 1
                    blocks.append((opened, found[-1].text if open_ else ""))
                elif token.kind == "}":
                    if open_:
                        raise ScanError(f"{at}: a statement of {self.name} with no end")
                    if not blocks:
                        return found
                    blocks.pop()
                open_ = []
                continue
            open_.append(token)
            deep += 1 if token.kind in ("(", "[", "{") else -1 if token.kind in (")", "]", "}") else 0
        raise ScanError(f"{file}: {self.name} never ends")


def _closed(text: str, offset: int, file: str) -> int:
    """The line the brace at an offset is closed on, whatever the build compiles."""
    code, deep = code_only(text), 0
    for brace in re.compile(r"[{}]").finditer(code, offset):
        deep += 1 if brace[0] == "{" else -1
        if deep == 0:
            return code.count("\n", 0, brace.start()) + 1
    raise ScanError(f"{file}:{code.count(chr(10), 0, offset) + 1}: a brace that is never closed")


# --- What both readers do -----------------------------------------------------------------------------


class _Reader:
    """A core's options file, the function that puts the list together, and the lines of it the Options accounts for."""

    def __init__(self, tree: Tree, options: Options, build: _Build) -> None:
        self.tree, self.options, self.build = tree, options, build
        self.file, self.source = options.file, build.sources[-1]
        self.found = Found(tree, options)
        self.function = _Function(build, options.assembled.function)
        self.statements = self.function.statements()
        self.known = self._lines(options.assembled.known)
        self.families = self._lines(pin for family in options.families.values() for pin in family.rests_on)
        self._others(options.assembled.lists)

    def _lines(self, pins: Iterable[Pin]) -> set[int]:
        """The lines of the options file its pins match."""
        text = _plain(self.tree.read(self.file))
        lines: set[int] = set()
        for file, pattern in pins:
            for match in re.finditer(pattern, text, re.MULTILINE) if file == self.file else ():
                start = match.end() - len(match[0].lstrip())
                lines.update(range(text.count("\n", 0, start) + 1, text.count("\n", 0, match.end()) + 2))
        return lines

    def apart(self) -> tuple[list[_Statement], list[_Statement]]:
        """The function's statements that make a family's keys, whole loops at a time, and the rest, less those the Options
        lists as known."""
        loops = {statement.repeats[0] for statement in self.statements if statement.repeats and self.families & set(statement.lines)}
        made = [statement for statement in self.statements if loops & set(statement.repeats[:1])]
        rest = [
            statement for statement in self.statements
            if statement not in made and not (self.families | self.known) & set(statement.lines)
        ]
        for statement in rest:
            if not statement.blocks and statement.tokens[0].text in ("return", "goto"):
                raise ScanError(f"{self.at(statement)}: {self.function.name} ends here for every game, before it has sent its list or come to its end")
        return made, rest

    def at(self, statement: _Statement) -> str:
        return f"{self.file}:{statement.tokens[0].line}"

    def unread(self, statement: _Statement) -> ScanError:
        return ScanError(f"{self.at(statement)}: `{statement.text[:100]}` in {self.function.name}, which this reader doesn't follow: find what it does to the options, and teach the reader or list it in `known` in the core's Options")

    def elsewhere(self, names: Iterable[str], but: set[int]) -> None:
        """No other line of the file names the list or an option's struct, but for those the Options lists and those that only ask
        for a key: what it did to an option wouldn't show. `but` holds the lines read, and those of the structs themselves."""
        naming = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, sorted(names)))})(?!\w)(?!(?:\s*\[\w+\])?\.key\s*[;,)])")
        for number, line in enumerate(code_only(self.source.text).split("\n"), 1):
            if (found := naming.search(line)) and number not in but | self.known | self.families:
                raise ScanError(f"{self.file}:{number}: names {found[1]} outside {self.function.name}: find what it does to the options, and list it in `known` in the core's Options, or teach the reader")

    def _others(self, names: Iterable[str]) -> None:
        """No other file of the core's names a list or a struct of this one's that isn't `static`, and so is every file's to change."""
        types = rf"(?:struct\s+)?(?:{_TYPE}|{_OUTER})"
        shared = [
            name for name in dict.fromkeys((*names, *re.findall(rf"^(?:const\s+)?{types}\s+(\w+)\s*=", self.source.code, re.MULTILINE)))
            if re.search(rf"^(?!static\b)\w[\w \t]*[ \t*]{re.escape(name)}\s*(?:\[[^\]\n]*\]\s*)*[=;]", self.source.code, re.MULTILINE)
        ]
        for path, line in self.tree.lines_holding(shared, _C_FILES) if shared else ():
            if path != self.file and not self.options.passes(path) and (found := re.search(rf"(?<!\w)({'|'.join(map(re.escape, shared))})(?!\w)", strip_comment(line))):
                raise ScanError(f"{path}: names {found[1]}, which {self.file} declares for every file: find what it does to the options, and pass it over in the core's Options with why, or teach the reader")

    def text(self, tokens: Iterable[_Token], table: _Menu | None = None) -> tuple[str | None, bool]:
        """What an expression gives, a text or None for NULL, and whether it comes from the table of the menu's texts."""
        tokens = list(tokens)
        line = tokens[0].line
        at, names = f"{self.file}:{line}", []
        while len(tokens) == 1 and tokens[0].kind == "name":
            if tokens[0].text in names:
                raise ScanError(f"{at}: {tokens[0].text} stands for itself")
            names.append(tokens[0].text)
            tokens = list(_tokens(self.build._text(names[-1], line, at), line))
        if table and (found := re.fullmatch(rf"{re.escape(table.used)} \[ (\d+) \]", " ".join(token.text for token in tokens))):
            return table.text(int(found[1]), at), True
        tokens = list(self.build.spelled_out(tokens))
        if len(tokens) == 1 and tokens[0].kind == "null":
            return None, False
        if not tokens or any(token.kind != "text" for token in tokens):
            raise ScanError(f"{at}: can't read the text here")
        return "".join(_unescaped(token.text, at) for token in tokens), False


class _Menu:
    """The English row of a core's table of texts."""

    def __init__(self, tree: Tree, options: Options, texts: Texts) -> None:
        held(tree, "the language of the menu's texts", texts.rests_on, _FIX)
        self.used, self._name = texts.used, texts.name
        start, tokens = _array(tree, options, texts.file, texts.name)
        if (first := next(tokens, None)) is None or first.kind != "{":
            raise ScanError(f"{texts.file}:{start}: {texts.name} doesn't start with a row of texts")
        self._row = _braced(tokens, texts.file, first.line)

    def text(self, index: int, at: str) -> str:
        found = self._row[index].value if index < len(self._row) else None
        if not isinstance(found, str):
            raise ScanError(f"{at}: the first row of {self._name} has no text {index}")
        return found


# --- A struct for each option -------------------------------------------------------------------------


@dataclass(frozen=True)
class _Change:
    """A field of a struct set before it's put in the list."""

    statement: _Statement
    field: str  # desc, default_value, or a choice's value or label
    choice: int | None  # which of the values, for one of theirs
    tokens: tuple[_Token, ...]


class _Structs(_Reader):
    def read(self) -> OptionsReading:
        how: Structs = self.options.assembled
        heads = list(re.finditer(rf"^[ \t]*(?:(?:static|const)\s+)*(?:struct\s+)?{_TYPE}\s+(\w+)\s*=\s*\{{", self.source.text, re.MULTILINE))
        starts = {head: self.source.text.count("\n", 0, head.end()) + 1 for head in heads}
        structs = {}
        for head in heads:
            if self.build.compiles(len(self.build.sources) - 1, starts[head]):
                if head[1] in structs:
                    raise ScanError(f"{self.file}:{starts[head]}: {head[1]} is defined twice, first on line {starts[structs[head[1]]]}")
                structs[head[1]] = head
        if not structs:
            raise ScanError(f"{self.file}: defines no {_TYPE} the build compiles: {_FIX}")
        names = {head[1] for head in heads}
        named = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, sorted(names | set(how.lists))))})(?!\w)")
        sets = re.compile(
            rf"({'|'.join(map(re.escape, sorted(names)))}) \. (?:(?:{'|'.join(_NOT_READ)})|(desc|default_value)|values \[ (\d+) \] \. (value|label)) = (.+)"
        )
        table = _Menu(self.tree, self.options, how.texts) if how.texts else None

        made, rest = self.apart()
        copies = self._made(made, named, names)
        changes: dict[str, list[_Change]] = {}
        added: dict[str, _Statement] = {}
        slots: dict[str, str] = {}
        for statement in rest:
            if named.search(statement.text) is None:
                continue
            if adds := re.fullmatch(how.adds, statement.text):
                name = adds["struct"]
                if name not in structs:
                    raise ScanError(f"{self.at(statement)}: puts {name} in the list, and no struct of that name is compiled")
                if name in added or statement.repeats:
                    raise ScanError(f"{self.at(statement)}: puts {name} in the list {f'twice, first on line {added[name].lines[0]}' if name in added else 'in a loop'}")
                added[name] = statement
                if how.slots:
                    if statement.blocks:
                        raise ScanError(f"{self.at(statement)}: fills the slot {adds['slot']} only under a condition: the list RetroArch gets ends at an empty one")
                    if adds["slot"] in slots:
                        raise ScanError(f"{self.at(statement)}: fills the slot {adds['slot']} again, which had {slots[adds['slot']]}")
                    slots[adds["slot"]] = name
            elif (found := sets.fullmatch(statement.text)) and named.search(found[5]) is None:  # `a.info = a.desc = …` sets two
                name, field, choice, part, _given = found.groups()
                if not (field or part):
                    continue
                if name in added:
                    raise ScanError(f"{self.at(statement)}: changes {name} once it's in the list")
                equals = next(index for index, token in enumerate(statement.tokens) if token.kind == "=")
                changes.setdefault(name, []).append(_Change(statement, field or part, int(choice) if choice else None, statement.tokens[equals + 1:]))
            else:
                raise self.unread(statement)

        ends = [self._option(structs[name], starts[structs[name]], statement, changes.get(name, ()), table) for name, statement in added.items()]
        if how.slots:
            self._full(how.slots, slots, copies, [name for name, end in zip(added, ends) if end])
        elif any(ends):
            raise ScanError(f"{self.file}: {', '.join(name for name, end in zip(added, ends) if end)} has no key, and is put in the list, which RetroArch then takes to end there")
        last = self.statements[-1].lines[-1]
        own = {number for head in heads for number in range(self.source.text.count("\n", 0, head.start()) + 1, starts[head] + 1)}
        self.elsewhere(names, own | set(range(self.function.lines[0], last + 1)))
        self.elsewhere(how.lists, own | set(self.function.lines))
        templates = {name for _statement, _index, name in copies}  # whose own key is never sent
        rows = [row for head in heads if head[1] not in templates for row in self._rows(head)]
        return self.found.reading(self.function.lines[0], rows)

    def _made(self, made: list[_Statement], named: re.Pattern[str], names: set[str]) -> list[tuple[_Statement, str, str]]:
        """The structs the families' loops copy into the list, each with its statement and place in the list. A loop touches no
        place but the one it gives a key, gives it no key but a family's, and names no struct but one it copies there."""
        lists = "|".join(map(re.escape, self.options.assembled.lists))
        places = {statement.repeats[0]: key[1] for statement in made if (key := re.fullmatch(rf"(?:{lists}) \[ ([^\[\]]+) \] \. key = .+", statement.text))}
        copies = []
        for statement in made:
            place = places.get(statement.repeats[0])
            if place is None:
                raise self.unread(statement)
            here = rf"(?:{lists}) \[ {re.escape(place)} \]"
            if copy := re.fullmatch(rf"{here} = (\w+)", statement.text):
                if copy[1] not in names:
                    raise self.unread(statement)
                copies.append((statement, place, copy[1]))
            elif named.search(re.sub(here, "", statement.text)) or (re.search(r"\. key =(?! =)", statement.text) and not self.families & set(statement.lines)):
                raise self.unread(statement)
        return copies

    def _rows(self, head: re.Match[str]) -> Iterator[tuple[str | None, int]]:
        """The key of a struct, whether the build compiles it or not, by each branch of the conditions in it."""
        brace = head.end() - 1
        text = self.source.text
        yield from _keys(self.build, text.count("\n", 0, brace) + 1, brace - (text.rfind("\n", 0, brace) + 1), _closed(text, brace, self.file))

    def _option(self, head: re.Match[str], start: int, added: _Statement, changes: Iterable[_Change], table: _Menu | None) -> bool:
        """The option a struct declares, with what the function changes in it. True for one with no key, which ends a list."""
        at = f"{self.file}:{start}"
        fields: list[_Field] = _braced(self.build.spelled_out(self.build.after(len(self.build.sources) - 1, head.end())[1]), self.file, start)
        if not fields or fields[0].value is None:
            return True
        key, label, default, values = _row(fields, _LAYOUTS[_TYPE], at)
        worded = False
        for change in changes:
            where = self.at(change.statement)
            if change.statement.blocks != added.blocks[:len(change.statement.blocks)]:
                raise ScanError(f"{where}: changes {key} under a condition of its own")
            text, from_table = self.text(change.tokens, table)
            if change.choice is None:
                label, default = (text, default) if change.field == "desc" else (label, text)
            elif change.choice >= len(values):
                raise ScanError(f"{where}: changes choice {change.choice} of {key}, which has {len(values)}")
            else:
                value, word = values[change.choice]
                values[change.choice] = (text, word) if change.field == "value" else (value, text)
            if from_table and change.field in ("value", "default_value"):
                worded = True
            if not text:
                raise ScanError(f"{where}: sets {key}'s {change.field} to no text")
        self.found.add(key, label, default, values, at, worded)
        return False

    def _full(self, enumerated: tuple[str, str], slots: dict[str, str], copies: list[tuple[_Statement, str, str]], ends: list[str]) -> None:
        """Every slot of the list has an option, or a key the core makes, and the last alone has none: RetroArch takes the list to
        end at the first without."""
        header, name = enumerated
        order = self._order(header, name)
        filled = dict(slots)
        for statement, place, struct in copies:
            loop = re.fullmatch(r"(\w+) \+ (\w+)", place)
            opens = loop and re.fullmatch(rf"for \( {loop[2]} = 0 ; {loop[2]} < (\w+) ; {loop[2]} \+ \+ \)", statement.blocks[-1][1])
            if not opens or len(statement.blocks) > 1 or loop[1] not in order:
                raise self.unread(statement)
            define = self.build._defined(len(self.build.sources) - 1, opens[1], statement.lines[0])
            count = define.body or "" if define else opens[1]
            if not count.isdecimal():
                raise ScanError(f"{self.at(statement)}: can't read {opens[1]}, how many slots this fills")
            for slot in order[order.index(loop[1]):][:int(count)]:
                if slot in filled:
                    raise ScanError(f"{self.at(statement)}: fills the slot {slot}, which has {filled[slot]}")
                filled[slot] = struct
        if strange := filled.keys() - set(order):
            raise ScanError(f"{self.file}: fills {', '.join(sorted(strange))}, which {name} in {header} doesn't list")
        if empty := [slot for slot in order if slot not in filled]:
            raise ScanError(f"{self.file}: nothing fills the slot {', '.join(empty)} of {name}, and the list RetroArch gets ends at an empty one")
        if ends != [filled[order[-1]]]:
            raise ScanError(f"{self.file}: the slots of {name} with no option are filled by {', '.join(ends) or 'none'}, and the last alone, {order[-1]}, should be")

    def _order(self, header: str, name: str) -> list[str]:
        """The names of an enum in a header, as the build compiles it, in order."""
        index = self.options.headers.index(header)
        source = self.build.sources[index]
        heads = list(re.finditer(rf"^[ \t]*enum\s+{re.escape(name)}\s*\{{", source.text, re.MULTILINE))
        if len(heads) != 1:
            raise ScanError(f"{header}: has {len(heads)} enums {name}, not one")
        first, last = source.text.count("\n", 0, heads[0].start()) + 1, _closed(source.text, heads[0].end() - 1, header)
        order = enum([
            line if first <= number <= last and _DIRECTIVE.match(line) is None and self.build.compiles(index, number) else ""
            for number, line in enumerate(source.lines, 1)
        ], name, header)
        if [number for _slot, number in order] != list(range(len(order))):
            raise ScanError(f"{header}:{first}: the slots of {name} aren't numbered one after another")
        return [slot for slot, _number in order]


# --- One struct, filled again for each option ---------------------------------------------------------


class _Calls(_Reader):
    def read(self) -> OptionsReading:
        how: Calls = self.options.assembled
        named = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, (how.option, *how.lists)))})(?!\w)")
        fills = re.compile(rf"(\w+) \( {re.escape(how.option)}(?: ,.*)? \)")
        rows: list[tuple[str | None, int]] = []
        filled: tuple[_Statement, str, str, str | None, list[tuple[str, str | None]]] | None = None
        _made, rest = self.apart()
        for statement in rest:
            if named.search(statement.text) is None:
                continue
            if statement.repeats:
                raise ScanError(f"{self.at(statement)}: names the options in a loop")
            if call := fills.fullmatch(statement.text):
                if filled:
                    raise ScanError(f"{self.at(statement)}: fills {how.option} again before {filled[1]} is in the list")
                filled = (statement, *(self._given(statement) if call[1] == how.fills else self._own(call[1], statement)))
                rows.append((filled[1], statement.lines[0]))
            elif re.fullmatch(how.adds, statement.text):
                if filled is None or filled[0].blocks != statement.blocks:
                    raise ScanError(f"{self.at(statement)}: puts {how.option} in the list, and nothing fills it just before")
                self.found.add(*filled[1:], self.at(filled[0]))
                filled = None
            else:
                raise self.unread(statement)
        if filled:
            raise ScanError(f"{self.at(filled[0])}: fills {how.option} with {filled[1]}, and never puts it in the list")
        self.elsewhere(how.lists, set(self.function.lines))
        read = {line for _key, line in rows}
        code = code_only(self.source.text)
        for call in re.finditer(rf"(?<![.\w])(\w+)\s*\(\s*{re.escape(how.option)}\s*[,)]", code):
            number = code.count("\n", 0, call.start()) + 1
            if number not in read and number in self.function.lines:
                rows.append((None, number))  # a branch the build leaves out
        return self.found.reading(self.function.lines[0], rows)

    def _given(self, statement: _Statement) -> tuple[str, str, str | None, list[tuple[str, str | None]]]:
        """The key, label, default and choices of a call that gives them all."""
        given: list[list[_Token]] = [[]]
        for token in statement.tokens[2:-1]:
            if token.kind == ",":
                given.append([])
            else:
                given[-1].append(token)
        if len(given) != 6 or len(given[5]) != 1:
            raise self.unread(statement)
        (key, _), (label, _), (default, _) = (self.text(given[index]) for index in (1, 2, 4))
        name, at = given[5][0].text, self.at(statement)
        start, tokens = _array(self.tree, self.options, self.file, name)
        texts = [item.value for item in _braced(self.build.spelled_out(tokens), self.file, start)]
        if not texts or texts[-1] is not None or not all(isinstance(text, str) and text for text in texts[:-1]):
            raise ScanError(f"{self.file}:{start}: {name} isn't a list of texts that ends in NULL")
        if not key or not label:
            raise ScanError(f"{at}: an option with no {'label' if key else 'key'}")
        return key, label, default, [(text, text) for text in texts[:-1]]  # each is its own label, as `known` holds it to

    def _own(self, name: str, statement: _Statement) -> tuple[str, str, None, list[tuple[str, str | None]]]:
        """The key and label of an option a function of its own fills. Its choices are the Options' `filled`'s."""
        option = re.escape(self.options.assembled.option)
        given: dict[str, str | None] = {}
        for part in _Function(self.build, name).statements():
            if found := re.fullmatch(rf"{option} \. (key|desc) = .+", part.text):
                if found[1] in given or part.blocks:
                    raise ScanError(f"{self.at(part)}: {name} sets the option's {found[1]} {'twice' if found[1] in given else 'under a condition'}")
                given[found[1]], _ = self.text(part.tokens[4:])
        if not given.get("key") or not given.get("desc"):
            raise ScanError(f"{self.at(statement)}: {name} gives an option no key or no label this reader finds")
        if given["key"] not in self.options.filled:
            raise ScanError(f"{self.at(statement)}: {given['key']}'s choices are made by {name}: find how, and add it to `filled` in the core's Options")
        return given["key"], given["desc"], None, []
````

and in `src/reap/scan/cores.py`:

````diff
diff --git a/src/reap/scan/cores.py b/src/reap/scan/cores.py
index 683e127..c25701c 100644
--- a/src/reap/scan/cores.py
+++ b/src/reap/scan/cores.py
@@ -6,5 +6,5 @@ retro_get_system_info, and only the core's source says what it is. One reader se
 Spec: the file that holds retro_get_system_info, and where the name's value lives when the assignment doesn't spell it
 out: a macro read from another file, or a value the build passes with -D. reap.scan.apps.native reads the frames, and
-reap.scan.coreoptions the options. The
+reap.scan.coreoptions the options, or reap.scan.assembled those of a core that puts its list together as it runs. The
 Specs are in reap.scan.corespecs: the names' were seeded from the earlier project's facts and checked against each
 repository. A missing file, a macro that matches nothing, or a line that matches nothing or two places is a ScanError
@@ -23,4 +23,5 @@ from reap.errors import ScanError
 from reap.scan.apps.cpp import find, strip_comment
 from reap.scan.apps.native import Reading
+from reap.scan.assembled import read_assembled
 from reap.scan.compare import Report, _count, native_diff, native_text
 from reap.scan.coreoptions import OptionsReading, read_options
@@ -122,5 +123,7 @@ def _json(value: str) -> str:
 def options(tree: Tree, spec: Spec) -> OptionsReading | None:
     """The core's own options, or None for a core whose Spec says no reader reads them yet."""
-    return None if spec.options is None else read_options(tree, spec.options)
+    if spec.options is None:
+        return None
+    return (read_assembled if spec.options.assembled else read_options)(tree, spec.options)
 
 
````

- [x] **Step 4: Run** the same and `tests/test_architecture.py`. Expected: PASS. Then the whole suite.
- [x] **Step 5: Commit** `core options: a reader for a core that puts its list together as it runs`

### Task 5: The three cores

**Files:** Modify `src/reap/scan/corespecs.py`, `src/reap/scan/cli.py`, `src/reap/data/cores/{fbneo,mame2003_plus,neocd}.scan.json` (by `accept` alone).
Test: `tests/test_scan_cores.py`, `tests/test_scan_assembled.py`

**Interfaces:** Consumes Tasks 3 and 4. Produces an `Options` for every `Spec`.

- [x] **Step 1: Apply the tests**

````diff
diff --git a/tests/test_scan_assembled.py b/tests/test_scan_assembled.py
index 2f702a4..2140f6f 100644
--- a/tests/test_scan_assembled.py
+++ b/tests/test_scan_assembled.py
@@ -363,2 +363,13 @@ def test_an_option_whose_default_the_core_makes_may_not_declare_one():
     called_problem("core_a is declared with the default 'On', and the core's Options says the core makes it as it runs", filled=filled)
     called_problem("core_bios has no default and no choice to start at", filled={"core_bios": filled["core_bios"]})
+
+
+def test_the_patterns_of_the_specs_compile():
+    from reap.scan.corespecs import SPECS
+
+    held = {core: spec.options for core, spec in SPECS.items() if spec.options.assembled}
+    assert held
+    for core, options in held.items():
+        re.compile(options.assembled.adds)
+        for _file, pattern in (*options.assembled.known, *(pin for family in options.families.values() for pin in family.rests_on)):
+            re.compile(pattern)
diff --git a/tests/test_scan_cores.py b/tests/test_scan_cores.py
index fe45843..df86a0c 100644
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -181,13 +181,13 @@ def test_a_family_of_keys_that_comes_goes_or_changes_is_reported():
 
 
-def test_every_spec_says_where_its_options_are_but_those_with_a_reader_to_come():
-    assert {core for core, spec in SPECS.items() if spec.options is None} == {"fbneo", "mame2003_plus", "neocd"}
+def test_every_spec_says_where_its_options_are():
     for core, spec in SPECS.items():
-        for name, flag in (spec.options.flags if spec.options else {}).items():
+        assert spec.options is not None, core
+        for name, flag in spec.options.flags.items():
             assert flag.rests_on or (isinstance(flag, Unset) and flag.absent_from), (core, name)  # held to a build file
             for file, pattern in flag.rests_on:
                 assert file and re.compile(pattern), (core, name)
             assert not isinstance(flag, Set) or flag.value, (core, name)
-        for name, why in (spec.options.passed if spec.options else {}).items():
+        for name, why in spec.options.passed.items():
             assert name and why, (core, name)
 
````

- [x] **Step 2: Run** `pytest -q tests/test_scan_cores.py tests/test_scan_assembled.py`. Expected: FAIL, fbneo's `Spec` has no options.
- [x] **Step 3: Apply the code**

````diff
diff --git a/src/reap/scan/cli.py b/src/reap/scan/cli.py
index 4bf21c3..db9d714 100644
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -27,5 +27,5 @@ from reap.scan.tree import GitTree
 from reap.workspace import Workspace
 
-NOT_READ = "Its options aren't read: it builds its list as it runs, which needs a reader of its own."
+NOT_READ = "Its options aren't read: its Spec doesn't say where they are."
 _SHOWN = 40  # diff lines shown when a reviewed scan doesn't reproduce its stored scan
 
diff --git a/src/reap/scan/corespecs.py b/src/reap/scan/corespecs.py
index d9680b0..dbfcd44 100644
--- a/src/reap/scan/corespecs.py
+++ b/src/reap/scan/corespecs.py
@@ -9,5 +9,5 @@ from dataclasses import dataclass, field
 
 from reap.scan.apps.native import Frame, PerGame, Pin, Read, Stated
-from reap.scan.coreoptions import Open, Options, Set, Table, Unset
+from reap.scan.coreoptions import Calls, Family, Open, Options, Set, Structs, Table, Texts, Unset
 
 
@@ -542,4 +542,153 @@ _SATURN_SET = Options(
 )
 
+# The three cores that put their list together as they run (reap.scan.assembled).
+_FBNEO = "src/burner/libretro/"
+_FBNEO_FILE = f"{_FBNEO}retro_common.cpp"
+_FBNEO_JNI = f"{_FBNEO}jni/Android.mk"
+_FBNEO_MAKE = f"{_FBNEO}Makefile.all"
+_FBNEO_BUILD = (f"{_FBNEO}jni/Application.mk", f"{_FBNEO}Makefile.common", ".gitlab-ci.yml")
+
+
+def _only(file: str, sets: str, lines: tuple[str, ...]) -> Pin:
+    """The pin of lines that are all of a file's that match `sets`, in order. Each is a regex of a whole line."""
+    return file, r"\A" + "".join(rf"(?:(?!{sets})[\s\S])*?^{line}$" for line in lines) + rf"(?![\s\S]*(?:{sets}))"
+
+
+def _fbneo_family(one_for: str, options: str, *built: Pin) -> Family:
+    """A family of keys: the lines that build them, and the one that puts each in the list, from the array `options`."""
+    return Family(one_for, (*built, (_FBNEO_FILE, rf"^\t\toption_defs_us\[idx_var\]\.key\s+= {options}_core_options\[\w+\]\.option_name\.c_str\(\);")))
+
+
+_FBNEO_SET = Options(
+    _FBNEO_FILE,
+    headers=("src/burn/burn.h", f"{_FBNEO}retro_string.h", f"{_FBNEO}retro_common.h"),
+    flags={
+        "SUPPORT_SPLIT_DRIVER": Unset((_FBNEO_JNI, _FBNEO_MAKE, *_FBNEO_BUILD)),  # a core of one maker's games alone has it
+        "FBNEO_DEBUG": Unset((_FBNEO_JNI, _FBNEO_MAKE, *_FBNEO_BUILD)),
+        "ENABLE_RECOMPILER_FRAMEWORK": Unset((_FBNEO_JNI, *_FBNEO_BUILD), (  # the desktop Makefile sets it
+            (_FBNEO_MAKE, r"\A(?![\s\S]*^\s*ENABLE_RECOMPILER_FRAMEWORK\s*[:?]?=)[\s\S]*?^ifeq \(\$\(ENABLE_RECOMPILER_FRAMEWORK\), 1\)\n(?:(?!endif).*\n)*?\s*FBNEO_DEFINES \+= -DENABLE_RECOMPILER_FRAMEWORK "),
+        )),
+        "USE_CYCLONE": Unset(_FBNEO_BUILD, (
+            (_FBNEO_JNI, r"^USE_CYCLONE\s*:= 0$"),
+            (_FBNEO_JNI, r"^ifeq \(\$\(TARGET_ARCH_ABI\),armeabi-v7a\)\n(?:(?!endif).*\n)*?\s*USE_CYCLONE\s*:= 1$" + _last("USE_CYCLONE")),  # the 32-bit build's
+            (_FBNEO_MAKE, r"\A(?![\s\S]*^\s*USE_CYCLONE\s*[:?]?=)[\s\S]*?^ifeq \(\$\(USE_CYCLONE\), 1\)\n\s*FBNEO_DEFINES\s*\+= -DUSE_CYCLONE$"),
+        )),
+    },
+    passed={f"{_FBNEO}libretro-common/samples/": _SAMPLES},
+    assembled=Structs(
+        "set_environment",
+        r"vars_systems \. push_back \( & (?P<struct>\w+) \)",
+        lists=("vars_systems", "option_defs_us", "options_us"),
+        known=(
+            (_FBNEO_FILE, r"^\tstd::vector<const retro_core_option_v2_definition\*> vars_systems;\n\tstruct retro_core_option_v2_definition \*option_defs_us;$"),
+            (_FBNEO_FILE, r"^\tint nbr_vars     = vars_systems\.size\(\);$"),
+            (_FBNEO_FILE, r"^\toption_defs_us = \(struct retro_core_option_v2_definition\*\)calloc\(.*\);$"),
+            (_FBNEO_FILE, r"^\tfor \(int i = 0; i < nbr_vars; i\+\+, idx_var\+\+\)\n\t\{\n\t\toption_defs_us\[idx_var\] = \*vars_systems\[i\];\n\t\}$"),
+            (_FBNEO_FILE, r"^\toption_defs_us\[idx_var\] = var_empty;$"),
+            (_FBNEO_FILE, r"^\tstruct retro_core_options_v2 options_us = \{\n\t\toption_cats_us,\n\t\toption_defs_us\n\t\};$"),
+            (_FBNEO_FILE, r"^\t\tenviron_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &options_us\);$"),
+        ),
+        texts=Texts(f"{_FBNEO}retro_string.cpp", "multi_language_strings", "pSelLangStr", (
+            (f"{_FBNEO}retro_string.cpp", r"^\t\tdefault:\n\t\t\tnLangcode = 0; break;$"),
+            (f"{_FBNEO}retro_string.cpp", r"^\t\tpSelLangStr\[i\] = multi_language_strings\[nLangcode\]\[i\];$(?![\s\S]*pSelLangStr\[)"),
+        )),
+    ),
+    families={
+        "fbneo-dipswitch-*": _fbneo_family(
+            "each DIP switch of the game", "dipswitch",
+            _only(f"{_FBNEO}libretro.cpp", r"dip_option->option_name\s*=", (
+                r'\s*dip_option->option_name = SSTR\( "fbneo-dipswitch-" << drvname << "-" << option_name\.c_str\(\) \);',
+                r'\s*dip_option->option_name = SSTR\( "fbneo-dipswitch-" << drvname << "-" << option_name\.c_str\(\) << "_" << dup_nbr \);',  # a second switch of the same name
+            )),
+        ),
+        "fbneo-cheat-*": _fbneo_family(
+            "each cheat of the game", "cheat",
+            _only(f"{_FBNEO}libretro.cpp", r"cheat_option->option_name\s*=", (r'\s*cheat_option->option_name = SSTR\( "fbneo-cheat-" << num << "-" << drvname << "-" << option_name\.c_str\(\) \);',)),
+        ),
+        "fbneo-ips-*": _fbneo_family(
+            "each IPS patch found for the game", "ips", _only(f"{_FBNEO}ips_manager.cpp", r"printf\w*\(szKey|->option_name\s*=", (
+                r'\s*sprintf\(szKey, "fbneo-ips-%s-%d", pszDrvName, nRet\);', r"\s*ips_option->option_name\s*= szKey;",
+            )),
+        ),
+        "fbneo-romdata-*": _fbneo_family(
+            "each RomData file found for the game", "romdata", _only(f"{_FBNEO}romdata.cpp", r"printf\w*\(szKey|->option_name\s*=", (
+                r'\s*snprintf_nowarn\(szKey, 100 - 1, "fbneo-romdata-%s-%d", pszDrvName, nRet\);', r"\s*romdata_option->option_name\s*= szKey;",
+            )),
+        ),
+        "fbneo-pgm2-ic-p*": Family("each memory card slot of a PGM2 game", (
+            (f"{_FBNEO}retro_pgm2_cards.cpp", r'^\s*snprintf\(key, sizeof\(key\), "fbneo-pgm2-ic-p%d", slot \+ 1\);\n\s*s_opt_key_str\[slot\]\.assign\(key\);$'),
+            (f"{_FBNEO}retro_pgm2_cards.cpp", r"^void retro_pgm2_cards_push_options\(.*& vars_systems\)\n\{\n[^{}]*\n\n"  # which adds the slots' and no other
+                                              r"\tfor \(int s = 0; s < s_pgm2_card_option_slots && s < 4; s\+\+\)\n\t\tvars_systems\.push_back\(&s_opt_def\[s\]\);\n\}(?![\s\S]*vars_systems)"),
+            (_FBNEO_FILE, r"^\tretro_pgm2_cards_push_options\(vars_systems\);$"),
+        )),
+    },
+)
+
+_MAME = "src/mame2003/core_options.c"
+_MAME_HEADER = "src/mame2003/mame2003.h"
+_MAME_SET = Options(
+    _MAME,
+    headers=(_MAME_HEADER,),  # APPNAME, the start of every key, and the order of the list
+    flags={
+        **{f"HAS_{name}": Unset(("jni/Android.mk", "jni/Application.mk", ".gitlab-ci.yml"), (
+            ("Makefile.common", rf"\A(?![\s\S]*^\s*USE_{name}\s*[:?]?=)[\s\S]*?^ifeq \(\$\(USE_{name}\), 1\)\n\s*CPUDEFS \+= -DHAS_{name}=1$"),  # which the desktop Makefile alone sets
+            ("jni/Android.mk", rf"\A(?![\s\S]*USE_{name})[\s\S]*?^include \$\(ROOT_DIR\)/Makefile\.common$"),
+        )) for name in ("CYCLONE", "DRZ80")},
+        **_unset(("jni/Android.mk", "jni/Application.mk", "Makefile.common", ".gitlab-ci.yml"), "__IOS__"),
+    },
+    passed={"src/libretro-common/samples/": _SAMPLES},
+    assembled=Structs(
+        "init_core_options",
+        r"default_options \[ (?P<slot>\w+) \] = (?P<struct>\w+)",
+        lists=("default_options", "effective_defaults", "options_us", "core_options_us"),
+        slots=(_MAME_HEADER, "CORE_OPTIONS"),
+        known=(
+            (_MAME, r"^static struct retro_core_option_v2_definition  default_options\[OPT_end \+ 1\];.*\nstatic struct retro_core_option_v2_definition  effective_defaults\[OPT_end \+ 1\];$"),
+            (_MAME, r"^struct retro_core_options_v2 options_us = \{\n   option_cats_us,\n   effective_defaults\n\};$"),
+            # the options a game doesn't have are passed over, the rest sent as they are
+            (_MAME, r"^    effective_defaults\[effective_options_count\] = default_options\[option_index\];\n    effective_options_count\+\+;$"),
+            (_MAME, r"^  determine_core_options_version\( &options_us \);$"),
+            (_MAME, r"^static void   determine_core_options_version\(struct retro_core_options_v2 \*core_options_us\);$"),
+            (_MAME, r"^static void determine_core_options_version\(struct retro_core_options_v2 \*core_options_us\)$"),
+            (_MAME, r"^      environ_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2,\n            core_options_us\);$"),
+            (_MAME, r"^            \*option_defs_us            = core_options_us->definitions;$"),  # for a RetroArch that takes no v2 list
+        ),
+    ),
+    families={"mame2003-plus_*cpu_clock_scale*": Family("each CPU of the game, by the game's name", (
+        (_MAME, r"^    default_options\[OPT_CPU_CLOCK_SCALE \+ cpu\]\.key  = cpu_clock_scale_keys\[cpu\];$"),
+        (_MAME, r'^    if\(cpu == 0\)\n      sprintf\(cpu_clock_scale_keys\[cpu\], APPNAME"_%\.16s_cpu_clock_scale", game_driver->name\);\n'
+                r'    else\n      sprintf\(cpu_clock_scale_keys\[cpu\], APPNAME"_%\.16s_cpu_clock_scale_%d", game_driver->name, cpu \+ 1\);\n  \}$(?![\s\S]*\(cpu_clock_scale_keys)'),
+    ))},
+)
+
+_NEOCD_FILL = (  # what each of the call's texts is, and that a choice is its own label
+    r"^static void fillBasicOption\(retro_core_option_v2_definition& option,\s*const char\* key,\s*const char\* desc,\s*const char\* categoryKey,"
+    r"\s*const char\* defaultValue,\s*const char\* const\* values\)\n\{\n"
+    r"    option = retro_core_option_v2_definition\{\};\n    option\.key = key;\n    option\.desc = desc;\n    option\.desc_categorized = desc;\n    option\.category_key = categoryKey;\n\n"
+    r"    const size_t maxValues = RETRO_NUM_CORE_OPTION_VALUES_MAX - 1;\n    size_t count = 0;\n\n    while \(count < maxValues && values\[count\]\)\n    \{\n"
+    r"        option\.values\[count\]\.value = values\[count\];\n        option\.values\[count\]\.label = values\[count\];\n        \+\+count;\n    \}\n\n"
+    r"    option\.values\[count\]\.value = NULL;\n    option\.values\[count\]\.label = NULL;\n    option\.default_value = defaultValue;\n\}$"
+)
+_NEOCD_SET = Options(
+    _NEOCD_OPTIONS,
+    filled={"neocd_bios": Open((  # each BIOS file on the device, the first of them the default
+        (_NEOCD_OPTIONS, r"^        const char\* desc = globals\.biosList\[i\]\.description\.c_str\(\);\n        option\.values\[i\]\.value = desc;$"),
+        (_NEOCD_OPTIONS, r"^    option\.default_value = count \? option\.values\[0\]\.value : NULL;$"),
+    ), makes_default=True)},
+    assembled=Calls(
+        "buildCoreOptionsV2", "fillBasicOption", "option",
+        r"coreOptionDefinitions \. emplace_back \( option \)",
+        lists=("coreOptionDefinitions", "coreOptionsV2"),
+        known=(
+            (_NEOCD_OPTIONS, r"^static std::vector<retro_core_option_v2_definition> coreOptionDefinitions;$"),
+            (_NEOCD_OPTIONS, r"^static retro_core_options_v2 coreOptionsV2 = \{ coreOptionCategories, nullptr \};$"),
+            (_NEOCD_OPTIONS, _NEOCD_FILL),
+            (_NEOCD_OPTIONS, r"^    coreOptionDefinitions\.clear\(\);\n    coreOptionDefinitions\.reserve\(\d+\);\n\n    retro_core_option_v2_definition option;$"),
+            (_NEOCD_OPTIONS, r"^    coreOptionDefinitions\.emplace_back\(retro_core_option_v2_definition\{\}\);\n    coreOptionsV2\.definitions = coreOptionDefinitions\.data\(\);$"),
+            (_NEOCD_OPTIONS, r"^        buildCoreOptionsV2\(\);\n        setOptions = libretro\.environment\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &coreOptionsV2\);$"),
+        ),
+    ),
+)
+
 # reap's 24 cores (defaults.yaml's). The branch is the one libretro-super's Android recipe builds; a5200 and picodrive
 # aren't in that recipe, so theirs is the default branch, which their own CI builds for Android.
@@ -575,4 +724,5 @@ SPECS: dict[str, Spec] = {
             PerGame((("src/burner/libretro/libretro.cpp", r"^\s*BurnDrvGetFullSize\(&nGameWidth, &nGameHeight\);\s*SetRotation\(\);"),)),
         ),
+        options=_FBNEO_SET,
     ),
     "gambatte": Spec(
@@ -610,4 +760,5 @@ SPECS: dict[str, Spec] = {
         "https://github.com/libretro/mame2003-plus-libretro.git", "master", "src/mame2003/mame2003.c",
         native={"arcade_mame2003plus": PerGame((("src/mame2003/video.c", r"^\s*vis_width = visible_area\.max_x - visible_area\.min_x \+ 1;"),))},
+        options=_MAME_SET,
     ),
     "mednafen_ngp": Spec(
@@ -705,4 +856,5 @@ SPECS: dict[str, Spec] = {
             )),
         )},
+        options=_NEOCD_SET,
     ),
     "picodrive": Spec(
````

- [x] **Step 4: Run** the same. Expected: PASS.
- [x] **Step 5: Scan and accept,** the three at once, over the network:
  `for c in fbneo mame2003_plus neocd; do uv run --isolated --python 3.13 reap-scan cores accept $c & done; wait`. Expected: 37, 43 and 8 options (a commit made upstream
  since may change them: read what changed). `git diff -- src/reap/data` shows those three files alone, with `made_keys` in the first two. Then
  `reap-scan cores scan fbneo mame2003_plus neocd`. Expected: No change for each, exit 0.
- [x] **Step 6: Run** the whole suite on both Pythons, and commit `reap-scan cores: the options of FinalBurn Neo, MAME 2003-Plus and NeoCD`

### Task 6: The scan, the review and the record

**Files:** `tasks/backlog.md`, `tasks/2026-12-25-core-options-three-readers.md`, this plan's Status

- [x] **Step 1: Scan all 24 cores** over the network, in five groups at once. Expected: exit 0, no scanner problem, and no core said to be unread.
- [x] **Step 2: Replay the upstream edits, the comparison with clang and the deliberate breakages** on the final code. The session that runs this plan has
  the scripts; they aren't committed, and no implementer needs them.
- [x] **Step 3: An independent review** of the branch by a fresh Opus agent, and its fixes.
- [x] **Step 4: The suite** on 3.13 and 3.11.
- [x] **Step 5: The backlog and the task file.** Settle piece 7's part of the lines that name it (400, 493), and correct those whose counts change (262, 1020, 1023,
  1033); one line for each leftover, where this meets piece 3's branch among them.
- [x] **Step 6: Commit** `core options piece 7 record: the run, and the backlog lines it settles and leaves`

# Core Options, Piece 5, Frame Sizes That Know Their Options: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. The implementer commits each task on this branch.

**Goal:** Whole-number scaling never goes by a frame size an option has changed, whether the option was set in the config or in RetroArch's menu.

**Architecture:** Each `Frame` in the cores' `Spec`s lists the options it was read at (`at`), the scan holds each to the default it reads itself, and
`data/cores/<core>.scan.json` stores the list with the size. In the settings step the cores' options are worked out before the per-core and per-system
settings, and `CoreOptions.unsized` says, for a system, which of those options has another value in the file its games use. The rule then has no
size, as for a system reap's facts have none for.

**Tech Stack:** Python ≥ 3.11, pytest.

**Spec:** `plans/2026-12-25-core-options-design.md`, "A frame size that depends on an option", and row 5 of the piece table. The docs are already written on
this branch (`docs/topics/scanning.md`, "Native sizes"; `docs/topics/settings.md`, "Values reap works out"; `docs/topics/writing.md`).

**Status:** run 2026-12-26; the record is `tasks/2026-12-26-core-options-frame-sizes.md`. The blocks below are what Tasks 1 and 2 built (`f757712`, `4138507`). The review's fixes after them changed
`options.py`, its tests and the docs, so for the code read the branch.

**Pre-flight, 2026-12-26,** by a fresh agent on a copy of its own: every patch applied and every count came as written. Nothing Critical, three Important, four Minor:

- One file for every core that can't be read left only the first system without a size; the next core read it as empty. Fixed, with a test of two cores.
- No test held two lines: a system's own file as the run leaves it, and a switch the same run changes. Both have one now.
- The note named the one file by reap's own word for it; it gives the file's name now. Two sentences in the docs, fixed.
- A value that is none of the option's choices counts as a change, though RetroArch starts such an option at its default. Kept: a newer core may have that choice and draw another size
  with it, and the design has no size for any other value.
- Pokémon Mini with `global_core_options` on: its core's options file is also its folder's, which RetroArch still reads then, and reap goes by the one file. In the backlog.

It compared the new lists with the old patterns, 118 pairs of an option and a value over 36 systems: none lost, none added. 600 random setups with no size option changed gave the same plan, files and
record as the old code. Its random sequences, about 5,500 applies with values a core has, dropped ones and unreadable files, failed only by the findings above. Of 49 deliberate breakages 13 went
unnoticed; the ones that matter to a user are the two lines above and a problem no test reaches ("nowhere reap can see").

**The backlog lines that touch these files** (`tasks/backlog.md` at `b0810ef`), from the pre-flight:

- Settled: 525 (the note under `aspect: stretch`), and piece 5 in 492.
- Kept, about sizes or options: 170, 395, 435, 499, 507, 523, 845, 847, 850, 1019 to 1025, 1044, 1057, 1069, 1072.
- Of the same files, on other matters: 128, 131, 143, 152, 276, 372, 376, 384, 412, 441, 544, 562 to 572, 581, 786, 796, 898, 946, 989, 1016, 1064, 1075.

## Global constraints

- Docs hold current facts only. No stored-file `format` number changes. No golden or expected-output test files.
- Nothing in `reap.settings` names an app or a core; the places come from the stored scan.
- A commit message is a subject line only, with no trailers.
- Not in this plan: which frame an option's value gives (piece 6). A changed option always means no size.
- Tests need no network. The suite on both Pythons before it is called done: `uv run --isolated --python 3.13 pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`.

## The pieces, for a reader

| piece | what it does |
|---|---|
| `Frame.at`, `PerGame.at` (`scan/apps/native.py`) | the options a frame goes by, each with the value it was read at. They replace the patterns over each core's options file, which had five forms |
| `off_default` (`scan/cores.py`) | one problem for each such option that has another default now, or is gone; `scan` fails on it and `accept` refuses |
| `CoreFrame` (`appdata/cores.py`) | what is stored: the size and shape, or neither, and `at` |
| `CoreOptions` (`settings/options.py`) | piece 4's class, now worked out before the per-core and per-system settings, and put into the app's work after them, where it was |
| `CoreOptions.unsized` | why a system has no size here, or None |
| `_frame` (`settings/scoped.py`) | asks `unsized` only where a rule goes by the size, so no options file is read otherwise |

A stored frame, before and after:

```json
"sega_game_gear": {"size": [160, 144], "aspect": 1.333}
"sega_game_gear": {"size": [160, 144], "aspect": 1.333, "at": {"genesis_plus_gx_aspect_ratio": "auto", "genesis_plus_gx_blargg_ntsc_filter": "disabled", "genesis_plus_gx_gg_extra": "disabled", "genesis_plus_gx_overscan": "disabled", "genesis_plus_gx_system_hw": "auto"}}
```

**Which value counts for a system,** in this order: what reap will have written or left for the option in the system's file; the system's file on the device;
the same two for its core's file; RetroArch's one file for every core; the core's default. A file the app doesn't read here (`game_specific_options`
off, `global_core_options` on) is passed over. The first file that is there ends the search: a line it lacks is the default.

## Review Focus

- An option reap leaves as you changed it on the device: the game draws by the device's value, so the size goes by it, not by the config's.
- A core none of whose options the config names: its options files are read all the same.
- An options file reap can't read, that only the size asks for: no size and a note, and the plan doesn't fail.
- A setting that needs no size (a share of 0, a stretched picture, whole-number scaling off): no note, and for the last no options file read.
- A system that shares its core's file (Pokémon Mini), and one whose games each have their own size (the Saturn).

Each has a test in Task 2.

---

### Task 1: The options a frame was read at, scanned and stored

**Files:**
- Modify: `src/reap/appdata/cores.py`, `src/reap/appdata/__init__.py`, `src/reap/scan/apps/native.py`, `src/reap/scan/cores.py`, `src/reap/scan/cli.py`,
  `src/reap/scan/corespecs.py`, `src/reap/settings/scoped.py` (one line, for the stored shape)
- Generate: 18 of `src/reap/data/cores/*.scan.json`, by `accept`
- Test: `tests/test_appdata.py`, `tests/test_builtin_data.py`, `tests/test_scan_cli.py`, `tests/test_scan_cores.py`, `tests/test_scan_native.py`

**Interfaces:**
- Produces: `CoreFrame(native: Native | None = None, at: dict[str, str] = {})`, exported by `reap.appdata`; `StoredCore.native: dict[str, CoreFrame]`;
  `Frame(..., at={})`, `PerGame(rests_on, at={})`, `Reading(native, where, at={})`; `off_default(core, natives, read) -> list[str]`

The blocks of this plan are patches. This takes one out by its name, for `git apply`:

```bash
python3 -c 'import re,sys; print(re.search(rf"<!-- patch:{sys.argv[2]} -->\n````diff\n(.*?)\n````", open(sys.argv[1]).read(), re.S)[1])' plans/2026-12-26-core-options-5-frame-sizes.md 1-tests | git apply
```

- [ ] **Step 1: Apply the tests** (patch `1-tests`)

<!-- patch:1-tests -->
````diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 6ace2fd..a6f4c46 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -16,7 +16,7 @@ from reap.appdata import (
     Carried,
     Chords,
     Command,
-    CoreOption,
+    CoreFrame, CoreOption,
     CoreSource,
     Emulator,
     FirstRun,
@@ -1461,7 +1461,7 @@ def test_an_unreadable_folders_file_is_a_config_error_naming_it(tmp_path, body,
         load_folders(tmp_path)
 
 
-SNES9X = StoredCore("snes9x", CoreSource("https://github.com/libretro/snes9x.git", "master", "0123456789abcdef"), "Snes9x", {"nintendo_snes": Native((256, 224), 4 / 3), "arcade": None})
+SNES9X = StoredCore("snes9x", CoreSource("https://github.com/libretro/snes9x.git", "master", "0123456789abcdef"), "Snes9x", {"nintendo_snes": CoreFrame(Native((256, 224), 4 / 3)), "arcade": CoreFrame()})
 
 
 def test_stored_core_round_trips_and_refuses_a_hand_edit(tmp_path):
@@ -1491,13 +1491,37 @@ def test_stored_core_round_trips_and_refuses_a_hand_edit(tmp_path):
             StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", options=options)
     with pytest.raises(ValueError, match="library_name is non-empty text"):
         StoredCore("snes9x", CoreSource("u", "master", "c"), "")
-    with pytest.raises(ValueError, match="native.nintendo_snes is a size and an aspect, or null, not 224"):
+    with pytest.raises(ValueError, match="native.nintendo_snes is a frame, not 224"):
         StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"nintendo_snes": 224})
     with pytest.raises(ValueError, match="native: a system id is non-empty text, not ''"):
-        StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"": None})
+        StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"": CoreFrame()})
     assert '  "native": {},\n' in dump_core(StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x"))
 
 
+def test_a_frame_holds_the_options_it_was_read_at_each_at_its_default(tmp_path):
+    source, off_on = CoreSource("u", "master", "c"), (("off", None), ("on", None))
+    options = {"gx_overscan": CoreOption("Borders", "off", off_on), "gx_aspect": CoreOption("Aspect", "off", off_on)}
+    at = {"gx_overscan": "off", "gx_aspect": "off"}
+    core = StoredCore("gx", source, "GX", {"md": CoreFrame(Native((320, 224), 1.306), at), "saturn": CoreFrame(None, {"gx_aspect": "off"})}, options)
+    save_core(tmp_path, core)
+    assert load_core(tmp_path, "gx") == core
+    assert (
+        '    "md": {"size": [320, 224], "aspect": 1.306, "at": {"gx_aspect": "off", "gx_overscan": "off"}},\n'
+        '    "saturn": {"size": null, "aspect": null, "at": {"gx_aspect": "off"}}\n'
+    ) in dump_core(core)
+    for wrong in ({"gx_overscan": "on"}, {"gx_border": "off"}):  # another value than the default, and no option of the core's
+        with pytest.raises(ValueError, match=r"native\.md\.at: 'o\w+' isn't the default of an option gx_"):
+            StoredCore("gx", source, "GX", {"md": CoreFrame(None, wrong)}, options)
+    with pytest.raises(ValueError, match="a frame's at is for a core whose options are read"):
+        StoredCore("gx", source, "GX", {"md": CoreFrame(None, at)})
+    with pytest.raises(ValueError, match="at is a map of options, each with its value"):
+        CoreFrame(None, {"gx_overscan": True})
+    text = (tmp_path / "gx.scan.json").read_text()
+    (tmp_path / "gx.scan.json").write_text(text.replace('{"size": null, "aspect": null,', '{"size": null, "aspect": 1.3,'))
+    with pytest.raises(ConfigError, match=r"native\.saturn: size is a width and a height"):
+        load_core(tmp_path, "gx")
+
+
 def test_a_cores_options_round_trip_one_per_line(tmp_path):
     options = {
         "snes9x_region": CoreOption("Console Region", "auto", (("auto", "Auto"), ("ntsc", None))),
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 9bbb6e9..f18bb24 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -169,7 +169,11 @@ def test_a_nova_gets_its_own_shader_numbers():
 
 def test_every_core_s_facts_hold_the_frames_its_spec_reads():
     apps = load_builtin().apps
-    natives = {core: apps.core(core).native for core in SPECS}
+    frames = {core: apps.core(core).native for core in SPECS}
+    assert {core: {system: frame.at for system, frame in each.items()} for core, each in frames.items()} == {
+        core: {system: frame.at for system, frame in spec.native.items()} for core, spec in SPECS.items()
+    }
+    natives = {core: {system: frame.native for system, frame in each.items()} for core, each in frames.items()}
     assert {core: set(native) for core, native in natives.items()} == {core: set(spec.native) for core, spec in SPECS.items()}
     assert {system for native in natives.values() for system, frame in native.items() if frame is None} == {
         system for spec in SPECS.values() for system, frame in spec.native.items() if isinstance(frame, PerGame)
diff --git a/tests/test_scan_cli.py b/tests/test_scan_cli.py
index 82c8904..17e1cfa 100644
--- a/tests/test_scan_cli.py
+++ b/tests/test_scan_cli.py
@@ -10,7 +10,7 @@ from dataclasses import replace
 import pytest
 
 from reap.appdata import (
-    Alternative, Build, Facts, Place, Native, Reviewed, Scan, Key, Source, StoredScan, System, data_dir, dump_model, load_core, load_folders,
+    Alternative, Build, CoreFrame, Facts, Place, Native, Reviewed, Scan, Key, Source, StoredScan, System, data_dir, dump_model, load_core, load_folders,
     load_mapping, load_model, load_stored, place_item, key_item, save_model, save_stored,
 )
 from reap.appdata import load_shaders, resolve_preset
@@ -677,7 +677,7 @@ def test_cores_scan_and_accept_carry_the_frames(tmp_path):
     assert code == 0 and out.endswith('  No stored facts yet: library_name "App", with 2 systems. Accept to store them.\n' + UNREAD)
     code, out, _err = run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
     assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 2 systems\n' + UNREAD
-    assert load_core(tmp_path / "data" / "cores", "app").native == {"arcade": None, "gb": Native((160, 144), 1.111)}
+    assert load_core(tmp_path / "data" / "cores", "app").native == {"arcade": CoreFrame(), "gb": CoreFrame(Native((160, 144), 1.111))}
     code, out, _err = run_cores(tmp_path, drawing(160), "scan", spec=DRAWS)
     assert code == 0 and out.endswith("  No change.\n" + UNREAD)
 
@@ -691,7 +691,7 @@ def test_cores_scan_reports_a_changed_size_and_a_line_that_matches_nothing(tmp_p
     assert code == 1 and "  Scanner problem (1):\n    video.c: 'aspect = W / H;', which gb aspect rests on, matches nothing" in out
     code, _out, err = run_cores(tmp_path, drawing(160, aspect="4.0 / 3.0"), "accept", "app", spec=DRAWS)
     assert code == 1 and "which gb aspect rests on" in err
-    assert load_core(tmp_path / "data" / "cores", "app").native["gb"] == Native((160, 144), 1.111)  # the stored facts stand
+    assert load_core(tmp_path / "data" / "cores", "app").native["gb"].native == Native((160, 144), 1.111)  # the stored facts stand
 
 
 def test_cores_scan_reports_a_changed_library_name_beside_a_frame_it_cant_read(tmp_path):
@@ -736,6 +736,22 @@ def test_cores_scan_and_accept_carry_the_options(tmp_path):
     assert out.endswith('  Gone (1):\n    option app_b (was "Label")\n  Changed (1):\n    option app_a: default "off" -> "on" (options.h:2)\n')
 
 
+def test_a_frame_read_at_an_options_default_stops_the_scan_once_the_default_is_another(tmp_path):
+    frame = Frame(*(Stated(value, (("libretro.c", "library_name = "),)) for value in (160, 144, 160 / 144)), at={"app_a": "off"})
+    spec = replace(CORE, options=Options("options.h"), native={"gb": frame})
+    code, _out, _err = run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec, web=buildbot(BUILT))
+    accepted = load_core(tmp_path / "data" / "cores", "app")
+    assert code == 0 and accepted.native == {"gb": CoreFrame(Native((160, 144), 1.111), {"app_a": "off"})}
+    now = with_options("app_a", default="on")
+    code, out, _err = run_cores(tmp_path, now, "scan", spec=spec, web=buildbot(BUILT))
+    said = 'the size app draws gb at is the one with app_a at "off", and its default is "on" now (options.h:2)'
+    assert code == 1 and said in out and '  Changed (1):\n    option app_a: default "off" -> "on"' in out  # and nothing of the frame
+    code, _out, err = run_cores(tmp_path, now, "accept", "app", spec=spec, web=buildbot(BUILT))
+    assert code == 1 and said in err and load_core(tmp_path / "data" / "cores", "app") == accepted
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_a"), "scan", spec=spec, web=buildbot(BUILT))
+    assert code == 1 and "the size" not in out and "native" not in out  # the options can't be read: the frame is compared, with none
+
+
 def test_a_core_that_puts_its_list_together_is_read_by_the_reader_for_it(tmp_path):
     source = (
         'static struct retro_core_option_v2_definition opt = { "app_a", "Label", NULL, NULL, NULL, NULL, { { "off", NULL }, { "on", NULL } }, "off" };\n'
diff --git a/tests/test_scan_cores.py b/tests/test_scan_cores.py
index df86a0c..0bcbccc 100644
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -3,12 +3,12 @@ import re
 import pytest
 import yaml
 
-from reap.appdata import Apps, CoreOption, CoreSource, Native, StoredCore, data_dir
+from reap.appdata import Apps, CoreFrame, CoreOption, CoreSource, Native, StoredCore, data_dir
 from reap.errors import ScanError
 from reap.scan.apps.native import Frame, PerGame, Read, Reading
 from reap.scan.coreoptions import OptionsReading, Set, Unset
-from reap.scan.cores import SPECS, Spec, compare, library_name, newest
-from reap.scan.corespecs import _default, _within
+from reap.scan.cores import SPECS, Spec, compare, library_name, newest, off_default
+from reap.scan.corespecs import _within
 from reap.scan.release import Release
 from reap.scan.tree import DictTree
 
@@ -124,7 +124,7 @@ def test_compare_reports_a_frame_that_reads_differently_and_never_as_broken():
     assert compare("gx", release, None, "GX", "l.c:4", now).render().endswith(
         '  No stored facts yet: library_name "GX", with 3 systems. Accept to store them.'
     )
-    stored = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {"sega_cd": None, "sega_genesis": Native((320, 224), 1.306), "sega_saturn": None})
+    stored = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {"sega_cd": CoreFrame(), "sega_genesis": CoreFrame(Native((320, 224), 1.306)), "sega_saturn": CoreFrame()})
     report = compare("gx", release, stored, "GX", "l.c:4", now)
     assert report.new == ["native arcade: null (video.c:66)"]
     assert report.gone == ["native sega_cd (was null)"]
@@ -133,13 +133,36 @@ def test_compare_reports_a_frame_that_reads_differently_and_never_as_broken():
         "native sega_saturn: null -> size [320, 240], aspect 1.333 (libretro.c:46)",
     ]
     assert not report.failed
-    same = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {system: reading.native for system, reading in now.items()})
+    same = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {system: CoreFrame(reading.native) for system, reading in now.items()})
     assert compare("gx", release, same, "GX", "l.c:4", now).render().endswith("  No change.")
     assert compare("gx", release, same, "GX", "l.c:4", now | {"sega_saturn": Reading(None, "libretro.c:50")}).changed == [
         "native sega_saturn: size [320, 240], aspect 1.333 -> null (libretro.c:50)"
     ]
 
 
+def test_compare_reports_the_options_a_frame_was_read_at():
+    release, source = Release("master", "refs/heads/master", "1234567890"), CoreSource("u", "master", "abcdef0123")
+    size, options = Native((320, 224), 1.306), {name: CoreOption("L", "off", (("off", None), ("on", None))) for name in ("a_border", "a_turn")}
+    now = {"gb": Reading(size, "l.c:9", {"a_turn": "off", "a_border": "off"}), "saturn": Reading(None, "l.c:4", {"a_turn": "off"})}
+    stored = StoredCore("a", source, "A", {"gb": CoreFrame(size, {"a_turn": "off"}), "nes": CoreFrame(size, {"a_turn": "off"})}, options)
+    report = compare("a", release, stored, "A", "l.c:1", now)
+    assert report.changed == ['native gb: at {"a_turn": "off"} -> {"a_border": "off", "a_turn": "off"} (l.c:9)']
+    assert report.new == ['native saturn: null, at {"a_turn": "off"} (l.c:4)']
+    assert report.gone == ['native nes (was size [320, 224], aspect 1.306, at {"a_turn": "off"})']
+
+
+def test_a_frame_whose_option_isnt_at_the_value_it_was_read_at_is_a_problem_once_for_each_option():
+    crop, turn = CoreOption("Crop", "on", (("off", None), ("on", None))), CoreOption("Turn", "off", (("off", None), ("on", None)))
+    read = OptionsReading({"a_crop": crop, "a_turn": turn}, {"a_crop": "o.h:4", "a_turn": "o.h:9"})
+    size = Native((320, 224), 1.306)
+    natives = {"nes": Reading(size, "l.c:9", {"a_crop": "off", "a_turn": "off"}), "gb": Reading(size, "l.c:9", {"a_crop": "off", "a_gone": "x"})}
+    assert off_default("a", natives, read) == [
+        'the size a draws gb, nes at is the one with a_crop at "off", and its default is "on" now (o.h:4): read the size again, and fix its Frame and the Frame\'s `at`',
+        'the size a draws gb at is the one with a_gone at "x", and the core has no such option now: read the size again, and fix its Frame and the Frame\'s `at`',
+    ]
+    assert off_default("a", {"nes": Reading(size, "l.c:9", {"a_turn": "off"})}, read) == []
+
+
 def test_compare_reports_the_options_that_differ_and_never_as_broken():
     release = Release("master", "refs/heads/master", "1234567890")
     source = CoreSource("u", "master", "abcdef0123")
@@ -237,33 +260,6 @@ def test_every_aspect_names_the_line_that_reports_it():  # else a core that come
     assert [at for at, frame in frames.items() if not names_it(frame.aspect)] == []
 
 
-@pytest.mark.parametrize("last_row", ["         { NULL, NULL },\n", ""], ids=["closed", "open"])  # Genesis Plus GX leaves one open
-def test_an_options_default_is_its_own_not_a_later_options(last_row):
-    source = "".join(
-        f'   {{\n      "{key}",\n      "Label",\n      {{\n         {{ "disabled", NULL }},\n         {{ "enabled", NULL }},\n{last_row}      }},\n      "{default}"\n   }},\n'
-        for key, default in (("core_filter", "disabled"), ("core_crop", "enabled"))
-    )
-
-    def reads(key, value):
-        file, pattern = _default("o.h", key, value)
-        return file == "o.h" and re.search(pattern, source, re.MULTILINE) is not None
-
-    assert reads("core_filter", "disabled") and reads("core_crop", "enabled")
-    assert not reads("core_filter", "enabled")  # the crop's, further on
-    assert not reads("core_crop", "disabled")
-
-
-def test_an_options_default_is_the_one_in_the_table_named():  # blueMSX lists its options twice
-    option = '   {{\n      "core_crop",\n      {{\n         {{ "disabled", NULL }},\n      }},\n      "{}"\n   }},\n'
-    source = "".join(f"struct option {table}[] = {{\n{option.format(default)}}};\n" for table, default in (("defs_v2", "enabled"), ("defs_v1", "disabled")))
-
-    def reads(value, table):
-        return re.search(_default("o.h", "core_crop", value, table=table)[1], source, re.MULTILINE) is not None
-
-    assert reads("enabled", "defs_v2") and reads("disabled", "defs_v1")
-    assert not reads("disabled", "defs_v2") and not reads("enabled", "defs_v1")  # the other table's
-
-
 def test_a_functions_line_is_its_own_and_none_where_it_has_the_line_twice():  # of two, the one that counts could change unseen
     source = "void draw(void)\n{\n   if (wide)\n   {\n      w = 320;\n   }\n   h = 224;\n}\n\nvoid turn(void)\n{\n   w = 256;\n   h = 224;\n   h = 224;\n}\n"
 
diff --git a/tests/test_scan_native.py b/tests/test_scan_native.py
index e8e3e88..69a7add 100644
--- a/tests/test_scan_native.py
+++ b/tests/test_scan_native.py
@@ -89,6 +89,11 @@ def test_a_per_game_system_has_none_while_its_line_holds():
         read(per_game, SOURCE.replace("160", "320"))
 
 
+def test_a_frames_options_go_with_what_was_read():
+    assert read(Frame(WIDTH, HEIGHT, SHAPE, at={"a_turn": "off"})).at == {"a_turn": "off"} and read(Frame(WIDTH, HEIGHT, SHAPE)).at == {}
+    assert read(PerGame((("l.c", r"^#define WIDTH 160$"),), at={"a_size": "own"})) == Reading(None, "l.c:2", {"a_size": "own"})
+
+
 def test_a_stated_value_or_a_per_game_system_with_no_line_is_a_scanner_problem():  # nothing would check it
     with pytest.raises(ScanError, match="lynx width names no line it rests on"):
         read(Frame(Stated(160, ()), HEIGHT, SHAPE))
````
<!-- /patch:1-tests -->

- [ ] **Step 2: See them fail.** Run: `uv run --isolated --python 3.13 pytest -q tests/test_scan_cores.py`. Expected: an ImportError for `CoreFrame`.

- [ ] **Step 3: Apply the code** (patch `1-code`)

<!-- patch:1-code -->
````diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index affc292..9ccb54f 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -31,7 +31,7 @@ from reap.appdata.controller import (
     controller_from,
     controller_json,
 )
-from reap.appdata.cores import CORE_FORMAT, CoreOption, CoreSource, StoredCore, dump_core, load_core, option_json, save_core
+from reap.appdata.cores import CORE_FORMAT, CoreFrame, CoreOption, CoreSource, StoredCore, dump_core, load_core, option_json, save_core
 from reap.appdata.folders import FOLDERS_FORMAT, Folders, dump_folders, load_folders, save_folders
 from reap.appdata.mapping import (
     BIND_ROUTES,
diff --git a/src/reap/appdata/cores.py b/src/reap/appdata/cores.py
index 9530b6b..cf5c5b8 100644
--- a/src/reap/appdata/cores.py
+++ b/src/reap/appdata/cores.py
@@ -1,5 +1,5 @@
-"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name, the frame it draws each system at and its
-own options, written and refused the way the stored scan is."""
+"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name, the frame it draws each system at, with the
+options that size was read at, and its own options, written and refused the way the stored scan is."""
 
 from __future__ import annotations
 
@@ -155,11 +155,41 @@ def _option_from(data: Any, path: str) -> CoreOption:
     return _built(path, CoreOption, data["label"], data["default"], tuple(tuple(choice) for choice in data["values"]), data.get("open", False))
 
 
+@dataclass(frozen=True)
+class CoreFrame:
+    """The frame a core draws one system at: its size and aspect, None for a system with no one size, and `at`, each option it goes
+    by with the value it was read at, which is the option's default. With another value the core draws a size reap doesn't know."""
+
+    native: Native | None = None
+    at: dict[str, str] = field(default_factory=dict)
+
+    def __post_init__(self) -> None:
+        if self.native is not None and not isinstance(self.native, Native):
+            raise ValueError(f"a frame is a size and an aspect, or null, not {self.native!r}")
+        if not isinstance(self.at, dict) or not all(isinstance(text, str) and text for each in self.at.items() for text in each):
+            raise ValueError(f"at is a map of options, each with its value, not {self.at!r}")
+
+
+def frame_json(frame: CoreFrame) -> dict[str, Any] | None:
+    """A frame that goes by no option is its size alone, null for none."""
+    if not frame.at:
+        return native_json(frame.native)
+    return {**(native_json(frame.native) or {"size": None, "aspect": None}), "at": dict(sorted(frame.at.items()))}
+
+
+def _frame_from(data: Any, path: str) -> CoreFrame:
+    if not isinstance(data, dict) or "at" not in data:
+        return CoreFrame(native_from(data, path))
+    _record(data, path, ("size", "aspect", "at"))
+    size = None if data["size"] is None and data["aspect"] is None else {"size": data["size"], "aspect": data["aspect"]}
+    return _built(path, CoreFrame, native_from(size, path), data["at"])
+
+
 @dataclass(frozen=True)
 class StoredCore:
     """A core's stored facts: its library_name, which RetroArch names the core's config, remap and options folders
-    after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at, None for a system
-    with no one size; a system with no entry wasn't read. `options` holds the core's own options by key, None for a core
+    after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at; a system with no entry
+    wasn't read. `options` holds the core's own options by key, None for a core
     whose options aren't read. `made_keys` holds the keys the core makes as it runs, which `options` can't: a pattern for each
     family, where * stands for any text, with what the core makes one for. `reap-scan cores accept` writes it, and Apps.core
     gives it to the settings step."""
@@ -167,18 +197,18 @@ class StoredCore:
     core: str
     source: CoreSource
     library_name: str
-    native: dict[str, Native | None] = field(default_factory=dict)
+    native: dict[str, CoreFrame] = field(default_factory=dict)
     options: dict[str, CoreOption] | None = None
     made_keys: dict[str, str] = field(default_factory=dict)
 
     def __post_init__(self) -> None:
         _text_field("core", self.core)
         _text_field("library_name", self.library_name)
-        for system, native in self.native.items():
+        for system, frame in self.native.items():
             if not isinstance(system, str) or not system:
                 raise ValueError(f"native: a system id is non-empty text, not {system!r}")
-            if native is not None and not isinstance(native, Native):
-                raise ValueError(f"native.{system} is a size and an aspect, or null, not {native!r}")
+            if not isinstance(frame, CoreFrame):
+                raise ValueError(f"native.{system} is a frame, not {frame!r}")
         if not isinstance(self.made_keys, dict):
             raise ValueError(f"made_keys is a map of patterns, not {self.made_keys!r}")
         for pattern, one_for in self.made_keys.items():
@@ -188,6 +218,8 @@ class StoredCore:
         if self.options is None:
             if self.made_keys:
                 raise ValueError("made_keys is for a core whose options are read")
+            if any(frame.at for frame in self.native.values()):
+                raise ValueError("a frame's at is for a core whose options are read")
             return
         if not isinstance(self.options, dict) or not self.options:
             raise ValueError(f"options is a map of the core's options, or null when they aren't read, not {self.options!r}")
@@ -198,6 +230,10 @@ class StoredCore:
                 raise ValueError(f"options.{key} is an option, not {option!r}")
             if self.made_key(key):
                 raise ValueError(f"options.{key} is one of made_keys too")
+        for system, frame in self.native.items():
+            for key, value in frame.at.items():
+                if key not in self.options or self.options[key].default != value:
+                    raise ValueError(f"native.{system}.at: {value!r} isn't the default of an option {key}")
 
     def made_key(self, key: str) -> str | None:
         """What the core makes this key one for, where it's a key it makes as it runs; else None."""
@@ -208,7 +244,7 @@ def dump_core(s: StoredCore) -> str:
     """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, native (one system per line),
     options (one per line), and made_keys (one per line) where the core makes any."""
     source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
-    systems = [f"{_json(system)}: {_json(native_json(native))}" for system, native in sorted(s.native.items())]
+    systems = [f"{_json(system)}: {_json(frame_json(frame))}" for system, frame in sorted(s.native.items())]
     native = ['  "native": {', *_lines(systems), "  },"] if systems else ['  "native": {},']
     listed = [f"{_json(key)}: {_json(option_json(option))}" for key, option in sorted(s.options.items())] if s.options else []
     made = [f"{_json(pattern)}: {_json(one_for)}" for pattern, one_for in sorted(s.made_keys.items())]
@@ -252,7 +288,7 @@ def load_core(cores_dir: Path, core: str) -> StoredCore | None:
         source = CoreSource(**_record(data["source"], "source", ("repository", "branch", "commit")))
         if not isinstance(data["native"], dict):
             raise ValueError(f"native: expected a map, not {data['native']!r}")
-        native = {system: native_from(value, f"native.{system}") for system, value in data["native"].items()}
+        native = {system: _frame_from(value, f"native.{system}") for system, value in data["native"].items()}
         options = data["options"]
         if isinstance(options, dict):
             options = {key: _option_from(value, f"options.{key}") for key, value in options.items()}
diff --git a/src/reap/scan/apps/native.py b/src/reap/scan/apps/native.py
index 7416b31..04e8951 100644
--- a/src/reap/scan/apps/native.py
+++ b/src/reap/scan/apps/native.py
@@ -4,13 +4,14 @@ scanners, driven by a Frame, which says where each number is.
 A number is given one of two ways. Read: the source spells it out, and a pattern finds it. Stated: the source works it
 out as it runs, so the Frame states the value. Either names the lines it rests on, each a pattern that must match once:
 a Stated one has to, a Read one where its own line doesn't show that the frame is that size. A system with no one size
-has none, and PerGame names the lines that say so."""
+has none, and PerGame names the lines that say so. A core's frame that goes by the core's own options names each in `at`,
+with the value it was read at."""
 
 from __future__ import annotations
 
 import re
 from collections.abc import Iterable, Mapping
-from dataclasses import dataclass
+from dataclasses import dataclass, field
 from functools import lru_cache
 
 from reap.appdata import Key, Native, key_item
@@ -44,22 +45,25 @@ class Frame:
     width: Read | Stated
     height: Read | Stated
     aspect: Read | Stated
+    at: dict[str, str] = field(default_factory=dict)  # a core's options it goes by, each with its default
 
 
 @dataclass(frozen=True)
 class PerGame:
-    """No one size: each game has its own. `rests_on` names the lines that take it from the game."""
+    """No one size: each game has its own. `rests_on` names the lines that take it from the game, and `at` is a Frame's."""
 
     rests_on: tuple[Pin, ...]
+    at: dict[str, str] = field(default_factory=dict)
 
 
 @dataclass(frozen=True)
 class Reading:
     """What was read, None for a PerGame, with the path:line of each number for the report. A stated one's, and a
-    PerGame's, is the first of the lines it rests on."""
+    PerGame's, is the first of the lines it rests on. `at` is the Frame's or the PerGame's."""
 
     native: Native | None
     where: str
+    at: dict[str, str] = field(default_factory=dict)
 
 
 def read_natives(tree: Tree, frames: Mapping[str, Frame | PerGame]) -> dict[str, Reading]:
@@ -100,7 +104,7 @@ def _files(frame: Frame | PerGame) -> set[str]:
 
 def _reading(tree: Tree, name: str, frame: Frame | PerGame) -> Reading:
     if isinstance(frame, PerGame):
-        return Reading(None, held(tree, name, frame.rests_on))
+        return Reading(None, held(tree, name, frame.rests_on), frame.at)
     width, width_at = _value(tree, f"{name} width", frame.width)
     height, height_at = _value(tree, f"{name} height", frame.height)
     aspect, aspect_at = _value(tree, f"{name} aspect", frame.aspect)
@@ -108,7 +112,7 @@ def _reading(tree: Tree, name: str, frame: Frame | PerGame) -> Reading:
         native = Native((_whole(width), _whole(height)), aspect)
     except ValueError as exc:
         raise ScanError(f"{name}: {exc}") from exc
-    return Reading(native, ", ".join(dict.fromkeys((width_at, height_at, aspect_at))))
+    return Reading(native, ", ".join(dict.fromkeys((width_at, height_at, aspect_at))), frame.at)
 
 
 def _value(tree: Tree, what: str, number: Read | Stated) -> tuple[float, str]:
diff --git a/src/reap/scan/cli.py b/src/reap/scan/cli.py
index db9d714..2d8aa5b 100644
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -290,6 +290,10 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, buil
                 read = cores.options(tree, spec)
             except ScanError as exc:
                 problems.append(str(exc))
+            else:
+                if natives is not None and (off_default := cores.off_default(core, natives, read)):
+                    problems += off_default
+                    natives = None
             report = cores.compare(core, release, stored, name, where, natives, read)
             checked = _against_built(core, spec, read, cache, built, commit)
             report.problems += problems + ([checked.problem] if checked.problem else [])
@@ -314,8 +318,11 @@ def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, built: Bui
     commit = cache.fetch(spec.repository, release.ref, release.commit)
     tree = GitTree(cache, spec.repository, commit)
     name, _where = cores.library_name(tree, spec)
-    native = {system: reading.native for system, reading in read_natives(tree, spec.native).items()}
+    natives = read_natives(tree, spec.native)
     read = cores.options(tree, spec)
+    if off_default := cores.off_default(core, natives, read):
+        raise ScanError("; ".join(off_default))
+    native = {system: appdata.CoreFrame(reading.native, reading.at) for system, reading in natives.items()}
     checked = _against_built(core, spec, read, cache, built, commit)
     if checked.problem:
         raise ScanError(checked.problem)
diff --git a/src/reap/scan/cores.py b/src/reap/scan/cores.py
index c25701c..8fc1bca 100644
--- a/src/reap/scan/cores.py
+++ b/src/reap/scan/cores.py
@@ -18,7 +18,7 @@ import re
 from collections.abc import Mapping
 from dataclasses import dataclass, field
 
-from reap.appdata import StoredCore, option_json
+from reap.appdata import CoreFrame, StoredCore, option_json
 from reap.errors import ScanError
 from reap.scan.apps.cpp import find, strip_comment
 from reap.scan.apps.native import Reading
@@ -116,7 +116,7 @@ def _macro(tree: Tree, spec: Spec, where: str) -> str:
     return found.group(1)
 
 
-def _json(value: str) -> str:
+def _json(value: str | dict[str, str] | None) -> str:
     return json.dumps(value, ensure_ascii=False)
 
 
@@ -127,6 +127,24 @@ def options(tree: Tree, spec: Spec) -> OptionsReading | None:
     return (read_assembled if spec.options.assembled else read_options)(tree, spec.options)
 
 
+def off_default(core: str, natives: Mapping[str, Reading], read: OptionsReading | None) -> list[str]:
+    """What is wrong with the options the frames were read at, one line for each option: each has to be one of the core's, at its
+    default. With another default, or the option gone, the core draws another size than the Spec says, and nothing else would show
+    it."""
+    systems: dict[tuple[str, str], list[str]] = {}
+    for system, reading in natives.items():
+        for option in reading.at.items():
+            systems.setdefault(option, []).append(system)
+    options = read.options if read is not None else {}
+    problems = []
+    for (key, value), drawn in sorted(systems.items()):
+        if key in options and options[key].default == value:
+            continue
+        now = f"its default is {_json(options[key].default)} now ({read.where[key]})" if key in options else "the core has no such option now"
+        problems.append(f"the size {core} draws {', '.join(sorted(drawn))} at is the one with {key} at {_json(value)}, and {now}: read the size again, and fix its Frame and the Frame's `at`")
+    return problems
+
+
 @dataclass
 class CoreReport(Report):
     """A core's report: against the stored facts' commit, since a branch's name stays while its head moves. `notes` are
@@ -176,13 +194,24 @@ def compare(
 
 def _compare_natives(report: CoreReport, stored: StoredCore, natives: Mapping[str, Reading]) -> None:
     for system in sorted(natives.keys() - stored.native.keys()):
-        report.new.append(f"native {system}: {native_text(natives[system].native)} ({natives[system].where})")
+        report.new.append(f"native {system}: {_frame_text(natives[system])} ({natives[system].where})")
     for system in sorted(stored.native.keys() - natives.keys()):
-        report.gone.append(f"native {system} (was {native_text(stored.native[system])})")
+        report.gone.append(f"native {system} (was {_frame_text(stored.native[system])})")
     for system in sorted(natives.keys() & stored.native.keys()):
         before, now = stored.native[system], natives[system]
-        if before != now.native:
-            report.changed.append(f"native {system}: {native_diff(before, now.native)} ({now.where})")
+        differs = [native_diff(before.native, now.native)] if before.native != now.native else []
+        if before.at != now.at:
+            differs.append(f"at {_at(before.at)} -> {_at(now.at)}")
+        if differs:
+            report.changed.append(f"native {system}: {', '.join(differs)} ({now.where})")
+
+
+def _at(options: Mapping[str, str]) -> str:
+    return _json(dict(sorted(options.items())))
+
+
+def _frame_text(frame: CoreFrame | Reading) -> str:
+    return native_text(frame.native) + (f", at {_at(frame.at)}" if frame.at else "")
 
 
 def _compare_options(report: CoreReport, facts: StoredCore, read: OptionsReading) -> None:
diff --git a/src/reap/scan/corespecs.py b/src/reap/scan/corespecs.py
index d126eac..f7e06d9 100644
--- a/src/reap/scan/corespecs.py
+++ b/src/reap/scan/corespecs.py
@@ -18,7 +18,7 @@ class Spec:
     one identifier or a call, and beats a same-file #define, which a subset build may redefine (FBNeo's APP_TITLE).
     `defines` holds a value the build passes with -D (VICE's CORE_NAME), and beats a same-file #define, such as an
     #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is. `native` holds, for
-    each of reap's systems the core may run, how the frame it draws while a game runs is read. `options` says where the core's
+    each of reap's systems the core may run, how the frame it draws while a game runs is read, and at which options. `options` says where the core's
     own options are read, None for a core whose options no reader reads yet. `build` is the buildbot's name for the build
     they're checked against, the first of the core's builds in defaults.yaml, where it isn't the core's own key, and
     `names_commit` whether that build's version holds the start of the commit it was built from."""
@@ -34,14 +34,6 @@ class Spec:
     names_commit: bool = True
 
 
-def _default(file: str, key: str, value: str, table: str = "") -> Pin:
-    """The pin of a core option's default: the text after the option's list of values, which ends at the first line that
-    is a `},` alone. `value` is a regex. The search can't run on into another option's list. `table` names the array to
-    look in, where a file lists its options twice."""
-    start = rf"{table}\[\] = \{{(?:(?!^\}};)[\s\S])*" if table else ""
-    return file, rf'{start}"{re.escape(key)}",(?:(?!^\s*\}},$)[\s\S])*^\s*\}},\s*"{value}"'
-
-
 def _within(file: str, function: str, line: str) -> Pin:
     """The pin of a line in one function, for a line the file has in others too. `function` and `line` are regexes: `function`
     from the start of its definition, `line` from after its indent. The function ends at the first line that is a `}` with no
@@ -51,19 +43,16 @@ def _within(file: str, function: str, line: str) -> Pin:
 
 
 # What the numbers rest on: the lines a running game goes through, from what sets a size to the call that hands the frame to
-# RetroArch, or to the line that reports the aspect, and the default of each option that changes it. A size never rests on
-# what a core only reports before its first frame, but for the Jaguar's. Where a file has a line twice, its pattern takes in
-# lines above or below it too, so that it meets one place.
+# RetroArch, or to the line that reports the aspect. A size never rests on what a core only reports before its first frame, but
+# for the Jaguar's. Where a file has a line twice, its pattern takes in lines above or below it too, so that it meets one place.
+# A frame's `at` holds each option that changes it, at the default it was read at.
 
 _A5200 = "libretro/libretro.c"
 _A5200_OUT = ((_A5200, r"^\s*video_cb\(dst, A5200_VIDEO_WIDTH, A5200_VIDEO_HEIGHT, pitch\);"),)
 
-_BLUEMSX_OPTIONS = ("libretro_core_options.h", "option_defs_us_v2")  # of its two lists, the one RetroArch takes
 _BLUEMSX_OUT = (
     ("libretro.c", r"^\s*video_cb\(image_buffer, image_buffer_current_width, image_buffer_height,"),
     ("libretro.c", r'^\s*bool newval = \(!strcmp\(var\.value, "disabled"\)\);'),
-    _default(_BLUEMSX_OPTIONS[0], "bluemsx_overscan", "disabled", table=_BLUEMSX_OPTIONS[1]),
-    _default(_BLUEMSX_OPTIONS[0], "bluemsx_msxtype", "Auto", table=_BLUEMSX_OPTIONS[1]),
 )
 
 _GAMBATTE = "libgambatte/libretro/libretro.cpp"
@@ -81,20 +70,16 @@ _GAMBATTE_GAME_BOY = Frame(
 # Genesis Plus GX: an analogue console's pixels are as wide as the TV's sample rate over the VDP's dot clock makes them.
 _GX = "libretro/libretro.c"
 _GX_OPTIONS = "libretro/libretro_core_options.h"
-_GX_OVERSCAN = _default(_GX_OPTIONS, "genesis_plus_gx_overscan", "disabled")
 _GX_OUT = (
     (_GX, r"^\s*vwidth  = bitmap\.viewport\.w \+ \(bitmap\.viewport\.x \* 2\);"),
     (_GX, r"^\s*vheight = bitmap\.viewport\.h \+ \(bitmap\.viewport\.y \* 2\);"),
     (_GX, r"^\s*video_cb\(bitmap\.data \+ bmdoffset, vwidth - vwoffset, vheight, 720 \* 2\);"),
-    _GX_OVERSCAN,
-    _default(_GX_OPTIONS, "genesis_plus_gx_blargg_ntsc_filter", "disabled"),
 )
 _GX_AUTO_ASPECT = (  # what the aspect option's `auto` does, the Game Gear's own rule and else the formula under it, and what reports it
     (_GX, r"^\s*if \(config\.aspect_ratio == 0\)\s*\{\s*if \(\(system_hw == SYSTEM_GG \|\| system_hw == SYSTEM_GGMS\) && config\.overscan == 0 && config\.gg_extra == 0\)\s*"
           r"return \(6\.0 / 5\.0\) \* \(\(double\)vwidth / \(double\)vheight\);\s*\}\s*is_h40  = bitmap\.viewport\.w == 320;"),
     (_GX, r"^\s*vaspect_ratio = calculate_display_aspect_ratio\(\);"),
     (_GX, r"^\s*info->geometry\.aspect_ratio  = vaspect_ratio;"),
-    _default(_GX_OPTIONS, "genesis_plus_gx_aspect_ratio", "auto"),
 )
 _GX_ASPECT = (
     *_GX_AUTO_ASPECT,
@@ -102,9 +87,11 @@ _GX_ASPECT = (
     (_GX, r"^\s*videosamplerate = vdp_pal \? 14750000\.0 : 135000000\.0 / 11\.0;"),
     (_GX, r"^\s*return \(videosamplerate / dotrate\) \* \(\(double\)\(vwidth - vwoffset\) / \(\(double\)vheight \* 2\.0\)\);"),
     ("core/system.h", r"^#define MCLOCK_NTSC 53693175$"),
-    _default(_GX_OPTIONS, "genesis_plus_gx_region_detect", "auto"),
-    _default(_GX_OPTIONS, "genesis_plus_gx_vdp_mode", "auto"),
 )
+_GX_AT = {  # every console's; the Game Gear's aspect goes by neither the region nor the VDP's mode
+    "genesis_plus_gx_aspect_ratio": "auto", "genesis_plus_gx_blargg_ntsc_filter": "disabled", "genesis_plus_gx_overscan": "disabled",
+}
+_GX_TV_AT = {**_GX_AT, "genesis_plus_gx_region_detect": "auto", "genesis_plus_gx_vdp_mode": "auto"}
 
 
 def _gx_viewport(line: str) -> tuple[Pin, ...]:
@@ -119,23 +106,25 @@ _GX_16_BIT = Frame(  # the 320-wide mode; the 256-wide one has the same height a
         ("core/vdp_ctrl.c", r"^\s*max_sprite_pixels = 320;"),
         ("core/vdp_ctrl.c", r"^\s*if \(v_counter >= bitmap\.viewport\.h\)\s*\{\s*bitmap\.viewport\.w = max_sprite_pixels;"),
     )),
-    Stated(224, (*_gx_viewport(r"h = 224;"), *_GX_OUT, _default(_GX_OPTIONS, "genesis_plus_gx_render", "single field"))),
+    Stated(224, (*_gx_viewport(r"h = 224;"), *_GX_OUT)),
     Stated((135000000 / 11) / (53693175 / 8) * 320 / (224 * 2), _GX_ASPECT),
+    at={**_GX_TV_AT, "genesis_plus_gx_render": "single field"},
 )
 _GX_AT_RESET = (
     ("core/vdp_ctrl.c", r"^\s*bitmap\.viewport\.w\s+= 256;\s*bitmap\.viewport\.h\s+= 192;"),
-    _default(_GX_OPTIONS, "genesis_plus_gx_system_hw", "auto"),  # with a console set, every 8-bit game is drawn as that one would draw it
 )
+_GX_ANY_8_BIT = {"genesis_plus_gx_system_hw": "auto"}  # with a console set, every 8-bit game is drawn as that one would draw it
 _GX_8_BIT = Frame(  # a Master System game in its 224-line mode is 256x224, so 1.306
-    Stated(256, (*_GX_AT_RESET, *_GX_OUT, _default(_GX_OPTIONS, "genesis_plus_gx_left_border", "disabled"))),
+    Stated(256, (*_GX_AT_RESET, *_GX_OUT)),
     Stated(192, (*_GX_AT_RESET, *_GX_OUT)),
     Stated((135000000 / 11) / (53693175 / 10) * 256 / (192 * 2), _GX_ASPECT),
+    at={**_GX_TV_AT, **_GX_ANY_8_BIT, "genesis_plus_gx_left_border": "disabled"},
 )
-_GX_GG_EXTRA = _default(_GX_OPTIONS, "genesis_plus_gx_gg_extra", "disabled")
 _GX_GAME_GEAR = Frame(  # a cartridge in the console's Master System mode is 256x192, so 1.6
-    Stated(256 - 2 * 48, (*_GX_AT_RESET, (_GX, r"^\s*bitmap\.viewport\.x = \(config\.overscan & 2\) \? 14 : -48;"), *_GX_OUT, _GX_GG_EXTRA)),
-    Stated(192 - 2 * 24, (*_GX_AT_RESET, ("core/vdp_ctrl.c", r"^\s*bitmap\.viewport\.y = \(config\.overscan & 1\) \? \(24 \* \(vdp_pal \+ 1\)\) : -24;"), *_GX_OUT, _GX_GG_EXTRA)),
-    Stated((6 / 5) * (160 / 144), (*_GX_AUTO_ASPECT, _GX_OVERSCAN, _GX_GG_EXTRA)),
+    Stated(256 - 2 * 48, (*_GX_AT_RESET, (_GX, r"^\s*bitmap\.viewport\.x = \(config\.overscan & 2\) \? 14 : -48;"), *_GX_OUT)),
+    Stated(192 - 2 * 24, (*_GX_AT_RESET, ("core/vdp_ctrl.c", r"^\s*bitmap\.viewport\.y = \(config\.overscan & 1\) \? \(24 \* \(vdp_pal \+ 1\)\) : -24;"), *_GX_OUT)),
+    Stated((6 / 5) * (160 / 144), _GX_AUTO_ASPECT),
+    at={**_GX_AT, **_GX_ANY_8_BIT, "genesis_plus_gx_gg_extra": "disabled"},
 )
 
 _HANDY = "libretro/libretro.cpp"
@@ -143,7 +132,6 @@ _HANDY_OUT = (
     (_HANDY, r"case MIKIE_NO_ROTATE:\s*lynx_width_next  = RETRO_LYNX_WIDTH;\s*lynx_height_next = RETRO_LYNX_HEIGHT;"),
     (_HANDY, r"^\s*lynx_rotate\(\);\s*lynx_width  = lynx_width_next;\s*lynx_height = lynx_height_next;"),
     (_HANDY, r"^\s*video_cb\(framebuffer, lynx_width, lynx_height,"),
-    _default("libretro/libretro_core_options.h", "handy_rot", "Auto"),
 )
 
 _NEO_GEO_POCKET_OUT = (
@@ -167,29 +155,29 @@ _PCE_FAST = "mednafen/pce_fast/vdc.c"
 _PCE_FAST_OUT = ("libretro.c", r"^\s*video_cb\(surf->pixels \+ surf->pitch \* spec\.DisplayRect\.y,\s*video_width, video_height,")
 _PC_ENGINE = Frame(  # the 256-wide mode; the 352- and 512-wide ones have the same height and aspect
     Stated(256, ((_PCE_FAST, _PCE_WIDTHS), (_PCE_FAST, _PCE_WIDTH), _PCE_FAST_OUT)),
-    Stated(242 - 3 + 1, ((_PCE_FAST, _PCE_HEIGHT), _default(_PCE_OPTIONS, "pce_fast_initial_scanline", "3"), _default(_PCE_OPTIONS, "pce_fast_last_scanline", "242"), _PCE_FAST_OUT)),
+    Stated(242 - 3 + 1, ((_PCE_FAST, _PCE_HEIGHT), _PCE_FAST_OUT)),
     Stated((6 / 5) * (243 / 240), (
         ("libretro.c", r"^\s*system_av_info\.geometry\.aspect_ratio = MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \* \(\(float\) MEDNAFEN_CORE_GEOMETRY_BASE_H / height\);"),
         ("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \(6\.0 / 5\.0\)$"),
         ("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_BASE_H 243$"),
     )),
+    at={"pce_fast_initial_scanline": "3", "pce_fast_last_scanline": "242"},
 )
 _SUPERGRAFX = "mednafen/pce_fast/vdc.cpp"
 _SUPERGRAFX_OUT = ("libretro.cpp", r"^\s*video_cb\(surf->pixels16 \+ surf->pitchinpix \* spec\.DisplayRect\.y, width, height,")
-_SUPERGRAFX_HEIGHT = Stated(242 - 3 + 1, (
-    (_SUPERGRAFX, _PCE_HEIGHT), _default(_PCE_OPTIONS, "sgx_initial_scanline", "3"), _default(_PCE_OPTIONS, "sgx_last_scanline", "242"), _SUPERGRAFX_OUT,
-))
+_SUPERGRAFX_HEIGHT = Stated(242 - 3 + 1, ((_SUPERGRAFX, _PCE_HEIGHT), _SUPERGRAFX_OUT))
 _SUPERGRAFX_ASPECT = (
     ("libretro.cpp", r"exact_par_per_freq\[\] = \{ 8\.0f / 7\.0f, 6\.0f / 7\.0f, 4\.0f / 7\.0f \};"),
     ("libretro.cpp", r"^\s*par = exact_par_per_freq\[vce\.dot_clock\];"),
     ("libretro.cpp", r"^\s*return \(float\)width \* par / \(float\)height;"),
     ("libretro.cpp", r"^\s*system_av_info\.geometry\.aspect_ratio = get_aspect_ratio\(width, height\);"),
-    _default(_PCE_OPTIONS, "sgx_aspect_ratio", "auto"),
 )
+_SUPERGRAFX_AT = {"sgx_aspect_ratio": "auto", "sgx_initial_scanline": "3", "sgx_last_scanline": "242"}
 _SUPERGRAFX_PC_ENGINE = Frame(  # the 256-wide mode, as in the PC Engine's own core; the 352-wide one is 1.257
     Stated(256, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _SUPERGRAFX_OUT)),
     _SUPERGRAFX_HEIGHT,
     Stated(256 * (8 / 7) / 240, _SUPERGRAFX_ASPECT),
+    at=_SUPERGRAFX_AT,
 )
 
 _VIRTUAL_BOY_OUT = (  # vb_vr is on by default, and draws the eyes side by side only on a headset or a stereo display
@@ -197,67 +185,59 @@ _VIRTUAL_BOY_OUT = (  # vb_vr is on by default, and draws the eyes side by side
     ("libretro.cpp", r"^#if defined\(WANT_32BPP\)\s*const uint32_t \*pix = surf\.pixels;\s*video_cb\(pix, width, height,"),  # the Android build's
     ("libretro.cpp", r'^\s*VB3DMode\s+= stereo_screen \? VB3DMODE_SIDEBYSIDE : MDFN_GetSettingUI\("vb\.3dmode"\);'),
     ("libretro_vr.cpp", r"^\s*set_stereo_map\(vr_option != VB_VR_OFF && \(status & both\) == both\);"),
-    _default("libretro_core_options.h", "vb_3dmode", "anaglyph"),
 )
 
 _MESEN_OPTIONS = "Libretro/libretro_core_options.h"
-_MESEN_OUT = (  # with the filter on, the frame is another size, and a turned screen swaps the two
-    ("Core/VideoRenderer.cpp", r"^\s*_sendFrame\(frameBuffer, width, height,"),
-    _default(_MESEN_OPTIONS, "mesen_ntsc_filter", "Disabled"),
-    _default(_MESEN_OPTIONS, "mesen_screenrotation", "None"),
-)
-_MESEN_ACROSS = tuple(_default(_MESEN_OPTIONS, f"mesen_overscan_{side}", "None") for side in ("left", "right"))
-_MESEN_DOWN = tuple(_default(_MESEN_OPTIONS, f"mesen_overscan_{side}", "None") for side in ("up", "down"))
+_MESEN_OUT = ("Core/VideoRenderer.cpp", r"^\s*_sendFrame\(frameBuffer, width, height,")
 _MESEN = Frame(
-    Stated(256, (("Core/EmulationSettings.h", r"^\s*return 256 - Left - Right;"), *_MESEN_ACROSS, *_MESEN_OUT)),
-    Stated(240, (("Core/EmulationSettings.h", r"^\s*return 240 - Top - Bottom;"), *_MESEN_DOWN, *_MESEN_OUT)),
+    Stated(256, (("Core/EmulationSettings.h", r"^\s*return 256 - Left - Right;"), _MESEN_OUT)),
+    Stated(240, (("Core/EmulationSettings.h", r"^\s*return 240 - Top - Bottom;"), _MESEN_OUT)),
     Stated(128 / 105, (
         ("Core/EmulationSettings.cpp", r"\(model == NesModel::PAL \|\| model == NesModel::Dendy\) \? \(9440000\.0 / 6384411\.0\) : \(128\.0 / 105\.0\);"),
         ("Core/VideoRenderer.h", r"^\s*ratio \*= \(float\)_console->GetSettings\(\)->GetOverscanDimensions\(\)\.GetScreenWidth\(\) / _console->GetSettings\(\)->GetOverscanDimensions\(\)\.GetScreenHeight\(\) / 256 \* 240;"),
         ("Core/VideoRenderer.h", r"^\s*info\.geometry\.aspect_ratio = ratio;"),
-        _default(_MESEN_OPTIONS, "mesen_aspect_ratio", "Auto"),
-        _default(_MESEN_OPTIONS, "mesen_region", "Auto"),
-        _default(_MESEN_OPTIONS, "mesen_screenrotation", "None"),
-        *_MESEN_ACROSS, *_MESEN_DOWN,
     )),
+    at={  # with the filter on, the frame is another size, and a turned screen swaps the two
+        "mesen_aspect_ratio": "Auto", "mesen_ntsc_filter": "Disabled", "mesen_region": "Auto", "mesen_screenrotation": "None",
+        **{f"mesen_overscan_{side}": "None" for side in ("down", "left", "right", "up")},
+    },
 )
 
-# Mesen-S lists each option's values in one string, the default first.
 _MESEN_S = "Libretro/libretro.cpp"
 _MESEN_S_RENDERER = "Libretro/LibretroRenderer.h"
-_MESEN_S_OUT = ((_MESEN_S_RENDERER, r"^\s*_sendFrame\(frameBuffer, width, height,"), (_MESEN_S, r'\{ MesenNtscFilter, "NTSC filter; Disabled\|'))
-_MESEN_S_OVERSCAN = ((_MESEN_S, r'\{ MesenOverscanVertical, "Vertical Overscan; None\|'), (_MESEN_S, r'\{ MesenOverscanHorizontal, "Horizontal Overscan; None\|'))
+_MESEN_S_OUT = (_MESEN_S_RENDERER, r"^\s*_sendFrame\(frameBuffer, width, height,")
 _MESEN_S_ASPECT = (
     (_MESEN_S_RENDERER, r"^\s*int width = \(256 - overscan\.Left - overscan\.Right\);\s*int height = \(239 - overscan\.Top - overscan\.Bottom\);"),
     (_MESEN_S_RENDERER, r"^\s*bool usePar = .*aspect == VideoAspectRatio::Auto;\s*if\(usePar\) \{\s*info\.geometry\.aspect_ratio = \(float\)\(width \* aspectRatio / height\);"),
     ("Core/EmuSettings.cpp", r"case VideoAspectRatio::Auto: return region == ConsoleRegion::Pal \? \(11\.0 / 8\.0\) : \(8\.0 / 7\.0\);"),
-    (_MESEN_S, r'\{ MesenAspectRatio, "Aspect Ratio; Auto\|'),
-    (_MESEN_S, r'\{ MesenRegion, "Region; Auto\|'),
 )
+_MESEN_S_AT = {"mesen-s_aspect_ratio": "Auto", "mesen-s_ntsc_filter": "Disabled", "mesen-s_region": "Auto"}
+_MESEN_S_SNES_AT = {**_MESEN_S_AT, "mesen-s_overscan_horizontal": "None", "mesen-s_overscan_vertical": "None"}
+_MESEN_S_GB_MODEL = {"mesen-s_gbmodel": "Auto"}
 _MESEN_S_SNES = Frame(  # a game in a hi-res mode draws twice both, at the same aspect
-    Stated(256, (("Core/Ppu.cpp", r"^\s*uint16_t width = _useHighResOutput \? 512 : 256;"), *_MESEN_S_OUT, *_MESEN_S_OVERSCAN)),
-    Stated(239, (("Core/Ppu.cpp", r"^\s*uint16_t height = _useHighResOutput \? 478 : 239;"), *_MESEN_S_OUT, *_MESEN_S_OVERSCAN)),
-    Stated(256 * (8 / 7) / 239, (*_MESEN_S_ASPECT, *_MESEN_S_OVERSCAN)),
+    Stated(256, (("Core/Ppu.cpp", r"^\s*uint16_t width = _useHighResOutput \? 512 : 256;"), _MESEN_S_OUT)),
+    Stated(239, (("Core/Ppu.cpp", r"^\s*uint16_t height = _useHighResOutput \? 478 : 239;"), _MESEN_S_OUT)),
+    Stated(256 * (8 / 7) / 239, _MESEN_S_ASPECT),
+    at=_MESEN_S_SNES_AT,
 )
-_MESEN_S_MODEL = (_MESEN_S, r'\{ MesenGbModel, "Game Boy Model; Auto\|')
 _MESEN_S_AS_SUPER_GAME_BOY = (  # what makes a game without colour a Super Game Boy one
-    _MESEN_S_MODEL,
-    ("Core/Gameboy.cpp", r"model = GameboyModel::GameboyColor;\s*\} else \{\s*model = GameboyModel::SuperGameboy;"),
+    "Core/Gameboy.cpp", r"model = GameboyModel::GameboyColor;\s*\} else \{\s*model = GameboyModel::SuperGameboy;",
 )
 _MESEN_S_SUPER_GAME_BOY = Frame(*(  # the SNES's frame, with the Super Game Boy's BIOS in place; without it, a Game Boy's 160x144
-    Stated(number.value, (*number.rests_on, *_MESEN_S_AS_SUPER_GAME_BOY)) for number in (_MESEN_S_SNES.width, _MESEN_S_SNES.height, _MESEN_S_SNES.aspect)
-))
+    Stated(number.value, (*number.rests_on, _MESEN_S_AS_SUPER_GAME_BOY)) for number in (_MESEN_S_SNES.width, _MESEN_S_SNES.height, _MESEN_S_SNES.aspect)
+), at={**_MESEN_S_SNES_AT, **_MESEN_S_GB_MODEL})
 _MESEN_S_SIDES = ("Core/EmuSettings.cpp", r"if\(CheckFlag\(EmulationFlags::GameboyMode\)\) \{\s*overscan\.Left = 0;\s*overscan\.Right = 256 - 160;\s*overscan\.Top = 0;\s*overscan\.Bottom = 239 - 144;")
 _MESEN_S_CUT = (  # a Game Boy's picture, drawn at the corner of a 256x239 one and cut out of it
     _MESEN_S_SIDES,
     ("Core/GbPpu.cpp", r"UpdateFrameSync\(_currentBuffer, 256, 239, _state\.FrameCount, false\);"),
     ("Core/BaseVideoFilter.cpp", r"^\s*frameInfo\.Width -= overscan\.Left \* overscanMultiplier \+ overscan\.Right \* overscanMultiplier;\s*frameInfo\.Height -= overscan\.Top \* overscanMultiplier \+ overscan\.Bottom \* overscanMultiplier;"),
-    *_MESEN_S_OUT, _MESEN_S_MODEL,
+    _MESEN_S_OUT,
 )
 _MESEN_S_GAME_BOY = Frame(  # where the Super Game Boy's BIOS is there, a game without colour gets that system's frame
     Stated(256 - (256 - 160), _MESEN_S_CUT),
     Stated(239 - (239 - 144), _MESEN_S_CUT),
-    Stated(160 * (8 / 7) / 144, (*_MESEN_S_ASPECT, _MESEN_S_SIDES, _MESEN_S_MODEL)),
+    Stated(160 * (8 / 7) / 144, (*_MESEN_S_ASPECT, _MESEN_S_SIDES)),
+    at={**_MESEN_S_AT, **_MESEN_S_GB_MODEL},
 )
 
 _MGBA = "src/platform/libretro/libretro.c"
@@ -272,25 +252,26 @@ _MGBA_BORDER = (  # which of the two sizes a Game Boy game gets
 _MGBA_ASPECT = (_MGBA, r"^\s*info->geometry\.aspect_ratio = width / \(double\) height;")
 _GBA_VIDEO = "include/mgba/gba/interface.h"
 _GB_VIDEO = "include/mgba/internal/gb/video.h"
-_MGBA_MODEL = _default(_MGBA_OPTIONS, "mgba_gb_model", "Autodetect")
+_MGBA_AT = {"mgba_gb_model": "Autodetect"}
 _MGBA_GAME_BOY = Frame(  # a game without colour that has Super Game Boy features gets a border, so that system's frame
     Read(_GB_VIDEO, r"^\s*GB_VIDEO_HORIZONTAL_PIXELS = (\d+),", _MGBA_BORDER),
     Read(_GB_VIDEO, r"^\s*GB_VIDEO_VERTICAL_PIXELS = (\d+),", _MGBA_BORDER),
     Stated(160 / 144, (
-        _MGBA_ASPECT, (_GB_VIDEO, r"^\s*GB_VIDEO_HORIZONTAL_PIXELS = 160,"), (_GB_VIDEO, r"^\s*GB_VIDEO_VERTICAL_PIXELS = 144,"), _MGBA_MODEL,
+        _MGBA_ASPECT, (_GB_VIDEO, r"^\s*GB_VIDEO_HORIZONTAL_PIXELS = 160,"), (_GB_VIDEO, r"^\s*GB_VIDEO_VERTICAL_PIXELS = 144,"),
     )),
+    at=_MGBA_AT,
 )
 
 _N64_OPTIONS = "libretro/libretro_core_options.h"
+_N64_SIZED_BY = r'^\s*retro_screen_aspect = 4\.0 / 3\.0;\s*screen_size_key = CORE_NAME "-43screensize";'
 _N64_OUT = (
     ("libretro/libretro.c", r'^\s*sscanf\(var\.value, "%dx%d", &retro_screen_width, &retro_screen_height\);'),
     ("libretro/libretro.c", r"^\s*video_cb\(RETRO_HW_FRAME_BUFFER_VALID, retro_screen_width, retro_screen_height, 0\);"),
-    _default(_N64_OPTIONS, "-aspect", "4:3"),  # another aspect takes its size from another option
-    _default(_N64_OPTIONS, "-rdp-plugin", "gliden64"),  # ParaLLEl-RDP sizes its own frames
+    ("libretro/libretro.c", _N64_SIZED_BY),
 )
 
 _NEOCD_OPTIONS = "src/libretro_variables.cpp"
-_NEOCD_WIDTH = (("src/video.h", r"FRAMEBUFFER_WIDTH = 320;"), (_NEOCD_OPTIONS, r'CATEGORY_VIDEO, "8", VALUES_OVERSCAN_H\);'))
+_NEOCD_WIDTH = ("src/video.h", r"FRAMEBUFFER_WIDTH = 320;")
 _NEOCD_OUT = (("src/libretro.cpp", r"^\s*Video::FRAMEBUFFER_WIDTH - \(globals\.overscanH \* 2\),\s*Video::FRAMEBUFFER_HEIGHT,"),)
 
 _PICO = "platform/libretro/libretro.c"
@@ -305,20 +286,20 @@ _PICO_ASPECT = (  # square pixels, the aspect option's default
     (_PICO, r"^\s*common_width = vout_width;\s*if \(vout_aspect != 0\)\s*common_width = vout_aspect \* tv_height;"),
     (_PICO, r"^\s*info->geometry\.aspect_ratio = common_width / vout_height;"),
     (_PICO, r"^static const float VOUT_PAR = 0\.0;"),
-    _default(_PICO_OPTIONS, "picodrive_aspect", "PAR"),
 )
+_PICO_AT = {"picodrive_aspect": "PAR"}
+_PICO_8_BIT_AT = {**_PICO_AT, "picodrive_smstype": "Auto"}  # with a console set, that one's frame for both's games
 _PICO_16_BIT = Frame(  # a Genesis or Sega CD game in the 256-wide mode is 1.143; a 32X one is always 320 wide
     Read("pico/draw.c", r"^\s*int loffs = \d+, lines = \d+, coffs = \d+, columns = (\d+);", _PICO_OUT),
     Read("pico/draw.c", r"^\s*int loffs = \d+, lines = (\d+), coffs = \d+, columns = \d+;", _PICO_OUT),
     Stated(320 / 224, (*_PICO_ASPECT, ("pico/draw.c", r"^\s*int loffs = 8, lines = 224, coffs = 0, columns = 320;"))),
+    at=_PICO_AT,
 )
-_PICO_8_BIT = _default(_PICO_OPTIONS, "picodrive_smstype", "Auto")  # with it set, one console's frame for both's games
 
 _POKEMINI = "libretro/libretro.c"
 _POKEMINI_OUT = (
     (_POKEMINI, r"^\s*video_cb\(video_buffer, video_width, video_height,"),
     (_POKEMINI, r"^\s*video_scale = 4;"),
-    ("libretro/libretro_core_options.h", r'"pokemini_video_scale",[\s\S]*?#else\s*"4x"\s*#endif'),
 )
 _POKEMINI_WIDTH, _POKEMINI_HEIGHT = (_POKEMINI, r"^#define PM_SCEEN_WIDTH\s+96$"), (_POKEMINI, r"^#define PM_SCEEN_HEIGHT\s+64$")
 
@@ -326,10 +307,8 @@ _PROSYSTEM = "core/libretro.c"
 _PROSYSTEM_OUT = (("core/Region.c", r"^static const rect REGION_VISIBLE_AREA_NTSC = \{0, 26, 319, 248\};"), (_PROSYSTEM, r"^\s*video_cb\(videoBuffer, videoWidth, videoHeight,"))
 
 _SNES9X = "libretro/libretro.cpp"
-_SNES9X_OPTIONS = "libretro/libretro_core_options.h"
 _SNES9X_OUT = (
     (_SNES9X, r"^\s*else\s*\{\s*video_cb\(GFX\.Screen \+ \(\(int\)\(GFX\.Pitch >> 1\) \* overscan_offset\), width, height, GFX\.Pitch\);"),
-    _default(_SNES9X_OPTIONS, "snes9x_mode7_hires", "disabled"),
 )
 _SNES9X_LINES = (  # set at reset, and again when the game writes the register that could ask for 239
     _within("ppu.cpp", r"void S9xSoftResetPPU \(void\)", r"PPU\.ScreenHeight = SNES_HEIGHT;"),
@@ -338,28 +317,21 @@ _SNES9X_LINES = (  # set at reset, and again when the game writes the register t
 
 _STELLA = "src/os/libretro/libretro.cxx"
 _STELLA_HEADER = "src/os/libretro/StellaLIBRETRO.hxx"
-_STELLA_ACROSS = _default(_STELLA, "stella_crop_hoverscan", "disabled")
 _STELLA_LINES = (  # an NTSC game's lines, with nothing cropped
     ("src/emucore/tia/frame-manager/FrameManager.hxx", r"^\s*baseHeightNTSC = 228,"),
     ("src/os/libretro/StellaLIBRETRO.cxx", r'^\s*settings\.setValue\("tia\.vsizeadjust", 0\);'),
-    _default(_STELLA, "stella_crop_voverscan", "0"),
-    _default(_STELLA, "stella_console", "auto"),
 )
 
 _VICE = "libretro/libretro-core.c"
 _VICE_CANVAS = "vice/src/video/video-canvas.c"
 _VICE_TIMING = "vice/src/viciisc/vicii-timing.h"
-_VICE_MODEL = _default(_VICE, "vice_c64_model", "C64 PAL auto")
 _VICE_OUT = (
     (_VICE, r"^\s*video_cb\(retro_bmp \+ retro_bmp_offset, retrow_crop, retroh_crop,"),
     ("vice/src/viciisc/vicii-resources.c", r'\{ "VICIIBorderMode", VICII_NORMAL_BORDERS,'),
-    _VICE_MODEL,
-    _default(_VICE, "vice_crop", "disabled"),
 )
 
 _JAGUAR = "libretro.c"
 _JAGUAR_OPTIONS = "libretro_core_options.h"
-_JAGUAR_SCALE = _default(_JAGUAR_OPTIONS, "virtualjaguar_internal_resolution", "1x")
 
 # What each core's Android arm64 build defines of the names its options file asks about. A build is its jni/Android.mk (mGBA's
 # is its CMakeLists.txt), the makefiles that includes, and the variables its .gitlab-ci.yml passes.
@@ -726,8 +698,9 @@ SPECS: dict[str, Spec] = {
                 ("libretro.c", r"^\s*width  = use_overscan \? 272 : \(272 - 16\);\s*height = use_overscan \? 240 : "),
                 *_BLUEMSX_OUT[1:],
             )),
+            at={"bluemsx_msxtype": "Auto", "bluemsx_overscan": "disabled"},
         )),
-        options=Options(_BLUEMSX_OPTIONS[0]),
+        options=Options("libretro_core_options.h"),
     ),
     "fbneo": Spec(
         "https://github.com/libretro/FBNeo.git", "master", "src/burner/libretro/libretro.cpp",
@@ -762,6 +735,7 @@ SPECS: dict[str, Spec] = {
                 (_HANDY, r"^#define RETRO_LYNX_WIDTH\s+160$"),
                 (_HANDY, r"^#define RETRO_LYNX_HEIGHT\s+102$"),
             )),
+            at={"handy_rot": "Auto"},
         )},
         options=Options(
             "libretro/libretro_core_options.h",
@@ -789,9 +763,10 @@ SPECS: dict[str, Spec] = {
         "https://github.com/libretro/beetle-supergrafx-libretro.git", "master", "libretro.cpp",
         native={
             "nec_supergrafx": Frame(  # the 352-wide mode, which Daimakaimura's 320 columns take; the others are 1.219
-                Stated(352, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _default(_PCE_OPTIONS, "sgx_hoverscan", "352"), _SUPERGRAFX_OUT)),
+                Stated(352, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _SUPERGRAFX_OUT)),
                 _SUPERGRAFX_HEIGHT,
                 Stated(352 * (6 / 7) / 240, _SUPERGRAFX_ASPECT),
+                at={**_SUPERGRAFX_AT, "sgx_hoverscan": "352"},
             ),
             "nec_turbografx_16": _SUPERGRAFX_PC_ENGINE, "nec_turbografx_cd": _SUPERGRAFX_PC_ENGINE,
         },
@@ -803,6 +778,7 @@ SPECS: dict[str, Spec] = {
             Stated(384, _VIRTUAL_BOY_OUT),
             Stated(224, _VIRTUAL_BOY_OUT),
             Stated(384 / 224, (("libretro.cpp", r"^\s*info\.geometry\.aspect_ratio = \(float\) width / \(float\) height;"), *_VIRTUAL_BOY_OUT)),
+            at={"vb_3dmode": "anaglyph"},
         )},
         options=_VB_SET,
     ),
@@ -835,10 +811,10 @@ SPECS: dict[str, Spec] = {
                 Read(_GB_VIDEO, r"^\s*SGB_VIDEO_HORIZONTAL_PIXELS = (\d+),", _MGBA_BORDER),
                 Read(_GB_VIDEO, r"^\s*SGB_VIDEO_VERTICAL_PIXELS = (\d+),", _MGBA_BORDER),
                 Stated(256 / 224, (
-                    _MGBA_ASPECT, (_GB_VIDEO, r"^\s*SGB_VIDEO_HORIZONTAL_PIXELS = 256,"), (_GB_VIDEO, r"^\s*SGB_VIDEO_VERTICAL_PIXELS = 224,"), _MGBA_MODEL,
-                    _default(_MGBA_OPTIONS, "mgba_sgb_borders", "ON"),
+                    _MGBA_ASPECT, (_GB_VIDEO, r"^\s*SGB_VIDEO_HORIZONTAL_PIXELS = 256,"), (_GB_VIDEO, r"^\s*SGB_VIDEO_VERTICAL_PIXELS = 224,"),
                     ("src/gb/gb.c", r"cart->sgb == 0x03 && cart->oldLicensee == 0x33\) \{\s*gb->model = GB_MODEL_SGB;"),
                 )),
+                at={**_MGBA_AT, "mgba_sgb_borders": "ON"},
             ),
         },
         options=_MGBA_SET,
@@ -846,13 +822,12 @@ SPECS: dict[str, Spec] = {
     "mupen64plus_next": Spec(
         "https://github.com/libretro/mupen64plus-libretro-nx.git", "develop", "libretro/libretro.c",
         native={"nintendo_64": Frame(  # the size the core renders at, an option, not the console's 240 lines
-            Read(*_default(_N64_OPTIONS, "-43screensize", r"(\d+)x\d+"), _N64_OUT),
-            Read(*_default(_N64_OPTIONS, "-43screensize", r"\d+x(\d+)"), _N64_OUT),
-            Stated(4 / 3, (
-                ("libretro/libretro.c", r'^\s*retro_screen_aspect = 4\.0 / 3\.0;\s*screen_size_key = CORE_NAME "-43screensize";'),
-                ("libretro/libretro.c", r"^\s*info->geometry\.aspect_ratio = retro_screen_aspect;"),
-                _default(_N64_OPTIONS, "-aspect", "4:3"),
-            )),
+            Stated(640, _N64_OUT),
+            Stated(480, _N64_OUT),
+            Stated(4 / 3, (("libretro/libretro.c", _N64_SIZED_BY), ("libretro/libretro.c", r"^\s*info->geometry\.aspect_ratio = retro_screen_aspect;"))),
+            at={  # another aspect takes its size from another option, and ParaLLEl-RDP sizes its own frames
+                "mupen64plus-43screensize": "640x480", "mupen64plus-aspect": "4:3", "mupen64plus-rdp-plugin": "gliden64",
+            },
         )},
         options=_N64_SET,
         build="mupen64plus_next_gles3",
@@ -860,14 +835,14 @@ SPECS: dict[str, Spec] = {
     "neocd": Spec(
         "https://github.com/libretro/neocd_libretro.git", "master", "src/libretro.cpp",
         native={"snk_neo_geo_cd": Frame(
-            Stated(320 - 2 * 8, (*_NEOCD_OUT, *_NEOCD_WIDTH)),
+            Stated(320 - 2 * 8, (*_NEOCD_OUT, _NEOCD_WIDTH)),
             Read("src/video.h", r"FRAMEBUFFER_HEIGHT = (\d+);", _NEOCD_OUT),
             Stated((320 - 2 * 8) / 224, (  # square pixels, the aspect option's default
                 ("src/libretro.cpp", r"^\s*const auto effectiveWidth = Video::FRAMEBUFFER_WIDTH - \(globals\.overscanH \* 2\);"),
                 ("src/libretro.cpp", r"^\s*info->geometry\.aspect_ratio = effectiveWidth / static_cast<float>\(Video::FRAMEBUFFER_HEIGHT\);"),
-                (_NEOCD_OPTIONS, r"CATEGORY_VIDEO, VALUE_1_1_PAR, VALUES_ASPECT_RATIO\);"),
-                *_NEOCD_WIDTH, ("src/video.h", r"FRAMEBUFFER_HEIGHT = 224;"),
+                _NEOCD_WIDTH, ("src/video.h", r"FRAMEBUFFER_HEIGHT = 224;"),
             )),
+            at={"neocd_aspect_ratio": "1:1 PAR", "neocd_overscan_h": "8"},
         )},
         options=_NEOCD_SET,
     ),
@@ -878,13 +853,15 @@ SPECS: dict[str, Spec] = {
             "sega_game_gear": Frame(  # a cartridge in the console's Master System mode is 256x192, so 1.333
                 Read("pico/mode4.c", r"^\s*loffs = 48;\s*lines = \d+;\s*columns = (\d+);", _PICO_OUT),
                 Read("pico/mode4.c", r"^\s*loffs = 48;\s*lines = (\d+);\s*columns = \d+;", _PICO_OUT),
-                Stated(160 / 144, (*_PICO_ASPECT, _PICO_8_BIT, ("pico/mode4.c", r"^\s*lines = 144;\s*columns = 160;"), (_PICO, r"\|POPT_EN_GG_LCD$"))),
+                Stated(160 / 144, (*_PICO_ASPECT, ("pico/mode4.c", r"^\s*lines = 144;\s*columns = 160;"), (_PICO, r"\|POPT_EN_GG_LCD$"))),
+                at=_PICO_8_BIT_AT,
             ),
             "sega_master_system": Frame(  # a game that shows its left column. The console starts with it blank, which is 248 wide, so
                 # 1.292. The 224-line mode is 256x224, so 1.143
                 Read("pico/mode4.c", r"^\s*int lines = \d+, columns = (\d+), loffs, coffs;", _PICO_OUT),
                 Read("pico/mode4.c", r"^\s*int lines = (\d+), columns = \d+, loffs, coffs;", _PICO_OUT),
-                Stated(256 / 192, (*_PICO_ASPECT, _PICO_8_BIT, ("pico/mode4.c", r"^\s*int lines = 192, columns = 256, loffs, coffs;"))),
+                Stated(256 / 192, (*_PICO_ASPECT, ("pico/mode4.c", r"^\s*int lines = 192, columns = 256, loffs, coffs;"))),
+                at=_PICO_8_BIT_AT,
             ),
         },
         options=_PICO_SET,
@@ -895,6 +872,7 @@ SPECS: dict[str, Spec] = {
             Stated(96 * 4, ((_POKEMINI, r"^\s*video_width = PM_SCEEN_WIDTH \* video_scale;"), _POKEMINI_WIDTH, *_POKEMINI_OUT)),
             Stated(64 * 4, ((_POKEMINI, r"^\s*video_height = PM_SCEEN_HEIGHT \* video_scale;"), _POKEMINI_HEIGHT, *_POKEMINI_OUT)),
             Stated(96 / 64, ((_POKEMINI, r"^\s*info->geometry\.aspect_ratio = \(float\)video_width / \(float\)video_height;"), _POKEMINI_WIDTH, _POKEMINI_HEIGHT)),
+            at={"pokemini_video_scale": "4x"},
         )},
         options=Options("libretro/libretro_core_options.h", flags=_unset(("jni/Android.mk", "jni/Application.mk", "build/Makefile.common"), "_3DS")),
         names_commit=False,
@@ -911,19 +889,19 @@ SPECS: dict[str, Spec] = {
     "snes9x": Spec(
         "https://github.com/libretro/snes9x.git", "master", _SNES9X,
         native={"nintendo_snes": Frame(  # a game in a hi-res mode draws 512 wide, and 448 high where it interlaces, at the same aspect
-            Stated(256, (("snes9x.h", r"^#define SNES_WIDTH\s+256$"), ("gfx.cpp", r"^\s*IPPU\.RenderedScreenWidth = SNES_WIDTH \* width_factor;"), *_SNES9X_OUT, _default(_SNES9X_OPTIONS, "snes9x_blargg", "disabled"))),
+            Stated(256, (("snes9x.h", r"^#define SNES_WIDTH\s+256$"), ("gfx.cpp", r"^\s*IPPU\.RenderedScreenWidth = SNES_WIDTH \* width_factor;"), *_SNES9X_OUT)),
             Stated(224, (
                 ("snes9x.h", r"^#define SNES_HEIGHT\s+224$"), *_SNES9X_LINES, ("gfx.cpp", r"^\s*IPPU\.RenderedScreenHeight = PPU\.ScreenHeight;"),
-                *_SNES9X_OUT, _default(_SNES9X_OPTIONS, "snes9x_overscan", "enabled"),
+                *_SNES9X_OUT,
             )),
             Stated(4 / 3, (
                 (_SNES9X, r"^#define SNES_4_3 4\.0f / 3\.0f$"),
                 (_SNES9X, r"^\s*if \(aspect_ratio_mode == ASPECT_RATIO_4_3\)\s*\{\s*return SNES_4_3;"),
                 (_SNES9X, r"^\s*info->geometry\.aspect_ratio = get_aspect_ratio\(width, height\);"),
-                _default(_SNES9X_OPTIONS, "snes9x_aspect", "4:3"),
             )),
+            at={"snes9x_aspect": "4:3", "snes9x_blargg": "disabled", "snes9x_mode7_hires": "disabled", "snes9x_overscan": "enabled"},
         )},
-        options=Options(_SNES9X_OPTIONS),
+        options=Options("libretro/libretro_core_options.h"),
     ),
     "stella": Spec(
         "https://github.com/stella-emu/stella.git", "master", _STELLA,
@@ -934,16 +912,17 @@ SPECS: dict[str, Spec] = {
                 ("src/emucore/tia/TIA.hxx", r"width\(\) const \{ return TIAConstants::H_PIXEL; \}"),
                 (_STELLA_HEADER, r"return getVideoZoom\(\) == 1 \? myOSystem->console\(\)\.tia\(\)\.width\(\) : getVideoWidthMax\(\);"),
                 (_STELLA, r"^\s*stella\.getVideoWidth\(\) - crop_left,"),
-                _default(_STELLA, "stella_filter", "disabled"),  # with a TV effect on, the frame is another width
-                _STELLA_ACROSS,
             )),
             Stated(228, ((_STELLA, r"^\s*stella\.getVideoHeight\(\) - crop_top \* 2,"), *_STELLA_LINES)),
             Stated((6.1363635 / 3.579545454) / 2 * (160 * 2) / 228, (
                 (_STELLA, r"^\s*info->geometry\.aspect_ratio = stella\.getVideoAspectPar\(.*\) \*\s*\(float\)\(160 - crop_width\) \* 2 / \(float\)\(stella\.getVideoHeight\(\) - \(crop_top \* 2\)\);"),
                 ("src/os/libretro/StellaLIBRETRO.cxx", r"^\s*par = \(6\.1363635F / 3\.579545454F\) / 2\.0;"),
-                _default(_STELLA, "stella_ntsc_aspect", "par"),
-                _STELLA_ACROSS, *_STELLA_LINES,
+                *_STELLA_LINES,
             )),
+            at={  # with a TV effect on, the frame is another width
+                "stella_console": "auto", "stella_crop_hoverscan": "disabled", "stella_crop_voverscan": "0", "stella_filter": "disabled",
+                "stella_ntsc_aspect": "par",
+            },
         )},
         options=Options(_STELLA),
     ),
@@ -969,8 +948,8 @@ SPECS: dict[str, Spec] = {
                 (_VICE, r"^\s*ar = \(\(float\)width / \(float\)height\) \* par;\n#elif defined\(__XVIC__\)$"),  # x64sc's branch
                 (_VICE, r"case RETRO_REGION_PAL:\s*par = 0\.93650794f;"),
                 (_VICE, r"^\s*info->geometry\.aspect_ratio = retro_get_aspect_ratio\(retrow, retroh, false\);"),  # update_geometry's is sent only once a crop is picked
-                _default(_VICE, "vice_aspect_ratio", "auto"), _VICE_MODEL,
             )),
+            at={"vice_aspect_ratio": "auto", "vice_c64_model": "C64 PAL auto", "vice_crop": "disabled"},
         )},
         options=_VICE_SET,
     ),
@@ -978,21 +957,21 @@ SPECS: dict[str, Spec] = {
         "https://github.com/libretro/virtualjaguar-libretro.git", "master", _JAGUAR,
         native={"atari_jaguar": Frame(  # the exception to PerGame: each game sets its own size, none of them 320 wide, and this is what
             # the core starts at, or twice this in the few games it doubles by default
-            Stated(320, ((_JAGUAR, r"^\s*game_width\s+= 320 \* shadowHiresN;"), _JAGUAR_SCALE)),
-            Stated(240, ((_JAGUAR, r"^\s*game_height\s+= 240 \* shadowHiresN;"), _JAGUAR_SCALE)),
+            Stated(320, ((_JAGUAR, r"^\s*game_width\s+= 320 \* shadowHiresN;"),)),
+            Stated(240, ((_JAGUAR, r"^\s*game_height\s+= 240 \* shadowHiresN;"),)),
             Stated(4 / 3, (
                 (_JAGUAR, r"info->geometry\.aspect_ratio = widescreen_enabled \? \(16\.0 / 9\.0\)\s*: \(4\.0 / 3\.0\);"),
-                _default(_JAGUAR_OPTIONS, "virtualjaguar_widescreen", "disabled"),
             )),
+            at={"virtualjaguar_internal_resolution": "1x", "virtualjaguar_widescreen": "disabled"},
         )},
         options=_JAGUAR_SET,
     ),
     "yabasanshiro": Spec(
         "https://github.com/libretro/yabause.git", "yabasanshiro", "yabause/src/libretro/libretro.c",
-        native={"sega_saturn": PerGame((  # but for its 720p, 1080p and 4k options, which are one size for every game
-            ("yabause/src/libretro/libretro.c", r"^\s*VIDCore->GetNativeResolution\(&game_width, &game_height, &game_interlace\);"),
-            ("yabause/src/libretro/libretro.c", r'"Resolution Mode \(restart\); original\|'),
-        ))},
+        native={"sega_saturn": PerGame(  # but for its 720p, 1080p and 4k options, which are one size for every game
+            (("yabause/src/libretro/libretro.c", r"^\s*VIDCore->GetNativeResolution\(&game_width, &game_height, &game_interlace\);"),),
+            at={"yabasanshiro_resolution_mode": "original"},
+        )},
         options=_SATURN_SET,
     ),
 }
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
index 31d707f..4541840 100644
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -151,7 +151,7 @@ def _frame(stored: StoredCore, core: str, system: str, screen: Screen | None) ->
     read, which isn't the same as a system with no one size."""
     if system not in stored.native:
         return Fit(screen, missing=f"the size {core} draws {system} at isn't known")
-    native = stored.native[system]
+    native = stored.native[system].native
     return Fit(screen, native, per_game=native is None)
 
 
````
<!-- /patch:1-code -->

- [ ] **Step 4: Store the lists.** Needs the network, and `var/sources` keeps what it fetches. For each of `bluemsx genesis_plus_gx handy mednafen_pce_fast
  mednafen_supergrafx mednafen_vb mesen mesen-s mgba mupen64plus_next neocd picodrive pokemini snes9x stella vice_x64sc virtualjaguar yabasanshiro`:
  `uv run --isolated --python 3.13 reap-scan cores accept <core>`. Then `uv run --isolated --python 3.13 reap-scan cores scan`: `No change` 24 times, exit 0.
  `git diff src/reap/data` shows each `native` line gain its `at` and no size or aspect change. A core whose branch has moved may show more: look at what, and say so.

- [ ] **Step 5: Run the suite on both Pythons.** Expected: all pass. (Before step 4, `test_every_core_s_facts_hold_the_frames_its_spec_reads` fails.)

- [ ] **Step 6: Commit** `git add src tests` as `core options 5: a core's frame lists the options it was read at, held to the options the same scan reads`

### Task 2: Whole steps are off where an option isn't as the size was read

**Files:**
- Modify: `src/reap/settings/options.py`, `src/reap/settings/scoped.py`, `src/reap/settings/step.py`, `src/reap/settings/wanted.py`
- Test: `tests/test_settings_frames.py` (new)

**Interfaces:**
- Consumes: `StoredCore.native[system].at` from Task 1
- Produces: `core_options(...) -> CoreOptions`, with `unsized(stored, system, scoped) -> str | None` and `add_to(work)`

- [ ] **Step 1: Apply the tests** (patch `2-tests`)

<!-- patch:2-tests -->
````diff
diff --git a/tests/test_settings_frames.py b/tests/test_settings_frames.py
new file mode 100644
index 0000000..59cd46a
--- /dev/null
+++ b/tests/test_settings_frames.py
@@ -0,0 +1,179 @@
+"""Whole-number scaling where a core's own options decide the size it draws at (docs/topics/settings.md#values-reap-works-out), through
+the settings step: a made-up handheld with a 1920x1080 screen, where seven steps of a Game Gear's picture reach 93.3% of it."""
+
+import re
+
+import pytest
+
+from reap.errors import DeviceError
+from reap.settings.step import SettingsStep
+from tests.test_settings_options import (
+    APPS, CFG, CFG_PATH, CONFIG, GAME_GEAR, GENESIS, NONE, ONE_FILE, READ, RETROARCH, WRITE, bench, install, lines, nova_device, opt, planned,
+)
+
+GG = f"{CONFIG}/Genesis Plus GX/gamegear.cfg"
+OVERSCAN, TINT = "genesis_plus_gx_overscan", "genesis_plus_gx_lcd_filter"
+ON = ("Genesis Plus GX/gamegear.cfg", "'true'   (7x is 93.3% of the screen)")
+UNKNOWN = "the size genesis_plus_gx draws sega_game_gear at isn't known"
+FULL = f"{UNKNOWN} with {OVERSCAN} at 'full'"
+OVERRIDES = b'auto_overrides_enable = "true"\n'
+
+
+def game_gear(own="", core="", settings=""):
+    """A Game Gear alone, with options for it (`own`) and for its core, and settings of its own."""
+    system = f"enabled: true, options: {{{own}}}, settings: {{display: {{{settings}}}}}"
+    return NONE + f"systems: {{sega_game_gear: {{{system}}}}}\ncores: {{genesis_plus_gx: {{options: {{{core}}}}}}}\n"
+
+
+def handheld(tmp_path, config, files=None, cfg=b"", dev=None, held=(1920, 1080)):
+    if dev is None:
+        dev = nova_device()
+        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
+        dev.remote_files[CFG_PATH] = CFG + OVERRIDES + cfg
+        dev.remote_dirs.add(CONFIG)
+    dev.remote_files.update(files or {})
+    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config=config, step=SettingsStep(apps=APPS), held=held)
+
+
+def whole(plan):
+    """The plan's lines for RetroArch's whole-number key: each file, and what follows the change."""
+    found = [re.match(r"  set +retroarch +(\S.*\.cfg) +video_scale_integer .* -> (.*)", line) for line in plan.lines]
+    return [each.groups() for each in found if each]
+
+
+def plan_of(b):
+    return b.step.plan(b.run, b.earlier)
+
+
+def said(plan):
+    return [note for note in plan.notes if "display.integer_scale" in note]
+
+
+def note(text, system="sega_game_gear"):
+    return [f"retroarch (systems.{system}) display.integer_scale: {text}"]
+
+
+def test_whole_steps_are_on_where_every_option_is_as_the_size_was_read(tmp_path):
+    for index, (config, files) in enumerate([
+        (game_gear(), {}),
+        (game_gear(), {GENESIS: opt(**{OVERSCAN: "disabled", TINT: "enabled"})}),  # an option that changes no size is no matter
+        (game_gear(own=f"{TINT}: enabled", core=f"{OVERSCAN}: disabled"), {}),
+        (game_gear(own=f"{OVERSCAN}: disabled"), {GENESIS: opt(**{OVERSCAN: "full"})}),  # the wanted value, over the device's
+    ]):
+        plan = plan_of(handheld(tmp_path / str(index), config, files))
+        assert (whole(plan), said(plan)) == ([ON], []), index
+
+
+@pytest.mark.parametrize("own, core", [(f"{OVERSCAN}: full", ""), ("", f"{OVERSCAN}: full"), (f"{OVERSCAN}: full", f"{OVERSCAN}: left/right")])
+def test_an_option_in_the_config_leaves_the_system_with_no_size_and_a_second_plan_says_only_so(tmp_path, own, core):
+    files = {GG: b'video_scale_integer = "true"\n'}  # from before the option was named
+    b = handheld(tmp_path, game_gear(own, core), files)
+    plan = plan_of(b)
+    assert whole(plan) == [("Genesis Plus GX/gamegear.cfg", f"'false'   ({FULL})")] and said(plan) == note(FULL)
+    b.step.apply(b.run, plan, b.earlier)
+    b.run.state.save()
+    assert b.dev.remote_files[GG] == b'video_scale_integer = "false"\n'
+    plan = plan_of(handheld(tmp_path, game_gear(own, core), dev=b.dev))
+    assert (whole(plan), lines(plan), said(plan)) == ([], [], note(FULL)) and not plan.changes
+
+
+@pytest.mark.parametrize("files, cfg, found", [
+    ({GENESIS: opt(**{OVERSCAN: "full"})}, b"", FULL),
+    ({GAME_GEAR: opt(**{OVERSCAN: "full"}), GENESIS: opt(**{OVERSCAN: "disabled"})}, b"", FULL),
+    ({GAME_GEAR: b"", GENESIS: opt(**{OVERSCAN: "full"})}, b"", None),  # RetroArch reads the first file alone, and a line it lacks is the default
+    ({GAME_GEAR: opt(**{OVERSCAN: "full"})}, b'game_specific_options = "false"\n', None),
+    ({ONE_FILE: opt(**{OVERSCAN: "full"})}, b"", FULL),  # what a core's first file starts from
+    ({ONE_FILE: opt(**{OVERSCAN: "full"}), GENESIS: b""}, b"", None),
+    ({ONE_FILE: opt(**{OVERSCAN: "full"}), GENESIS: b""}, b'global_core_options = "true"\n', FULL),
+    ({GAME_GEAR: opt(**{OVERSCAN: "full", "genesis_plus_gx_gg_extra": "enabled"})}, b"", f"{UNKNOWN} with genesis_plus_gx_gg_extra at 'enabled' and {OVERSCAN} at 'full'"),
+])
+def test_an_option_set_in_retroarchs_menu_counts_the_same_from_the_file_its_games_use(tmp_path, files, cfg, found):
+    plan = plan_of(handheld(tmp_path, game_gear(), files, cfg))
+    assert (whole(plan), said(plan)) == (([], note(found)) if found else ([ON], []))
+    assert lines(plan) == [] and not plan.failed
+
+
+def test_an_option_reap_leaves_or_doesnt_write_counts_as_the_device_has_it(tmp_path):
+    config = game_gear(core=f"{OVERSCAN}: disabled")
+    b = handheld(tmp_path, config)
+    b.step.apply(b.run, plan_of(b), b.earlier)
+    b.run.state.save()
+    plan = plan_of(handheld(tmp_path, config, {GENESIS: opt(**{OVERSCAN: "full"})}, dev=b.dev))
+    assert "was changed on the device ('full'" in " ".join(plan.notes) and said(plan) == note(FULL)
+    plan = plan_of(handheld(tmp_path / "one", game_gear(core=f"{OVERSCAN}: full"), cfg=b'global_core_options = "true"\n'))
+    assert (whole(plan), said(plan)) == ([ON], [])  # reap writes no option there
+
+
+@pytest.mark.parametrize("held, wanted, found", [("disabled", "full", FULL), ("full", "disabled", None)])
+def test_a_systems_own_file_counts_as_this_run_leaves_it(tmp_path, held, wanted, found):
+    config, files = game_gear(own=f"{OVERSCAN}: {wanted}"), {GAME_GEAR: opt(**{OVERSCAN: held})}
+    b = handheld(tmp_path, config, files)
+    plan = plan_of(b)
+    assert (whole(plan), said(plan)) == (([], note(found)) if found else ([ON], []))
+    b.step.apply(b.run, plan, b.earlier)
+    b.run.state.save()
+    plan = plan_of(handheld(tmp_path, config, dev=b.dev))
+    assert (whole(plan), lines(plan), said(plan)) == ([], [], note(found) if found else []) and not plan.changes
+
+
+@pytest.mark.parametrize("switch, now, yours, path", [("global_core_options", "true", "false", GENESIS), ("game_specific_options", "false", "true", GAME_GEAR)])
+def test_a_switch_this_run_changes_decides_which_file_counts(tmp_path, switch, now, yours, path):
+    config = game_gear() + f"apps: {{retroarch: {{raw: {{retroarch.cfg: {{{switch}: {yours}}}}}}}}}\n"
+    plan = plan_of(handheld(tmp_path, config, {path: opt(**{OVERSCAN: "full"})}, f'{switch} = "{now}"\n'.encode()))
+    assert (whole(plan), said(plan)) == ([], note(FULL))
+
+
+def test_each_system_on_a_core_goes_by_the_options_its_own_size_was_read_at(tmp_path):
+    config = NONE + "systems: {sega_game_gear: {enabled: true}, sega_genesis: {enabled: true}, sega_master_system: {enabled: true}}\n"
+    b = handheld(tmp_path, config, {GENESIS: opt(genesis_plus_gx_gg_extra="enabled", genesis_plus_gx_left_border="left border")})
+    assert said(plan_of(b)) == note(f"{UNKNOWN} with genesis_plus_gx_gg_extra at 'enabled'") + note(
+        "the size genesis_plus_gx draws sega_master_system at isn't known with genesis_plus_gx_left_border at 'left border'", "sega_master_system")
+
+
+def test_a_system_that_shares_its_cores_file_goes_by_that_file(tmp_path):
+    path, scale = f"{CONFIG}/PokeMini/PokeMini.opt", "pokemini_video_scale"
+    config = NONE + "systems: {nintendo_pokemon_mini: {enabled: true, options: {%s}}}\n"
+    for index, (own, files) in enumerate([(f"{scale}: 5x", {}), ("", {path: opt(**{scale: "5x"})})]):
+        plan = plan_of(handheld(tmp_path / str(index), config % own, files))
+        assert whole(plan) == [] and said(plan) == note(
+            f"the size pokemini draws nintendo_pokemon_mini at isn't known with {scale} at '5x'", "nintendo_pokemon_mini")
+
+
+def test_a_system_with_no_one_size_says_so_only_where_an_option_gives_it_another(tmp_path):
+    path, mode = f"{CONFIG}/YabaSanshiro/YabaSanshiro.opt", "yabasanshiro_resolution_mode"
+    config = NONE + "systems: {sega_saturn: {enabled: true}}\n"
+    assert said(plan_of(handheld(tmp_path / "own", config))) == []
+    assert said(plan_of(handheld(tmp_path / "set", config, {path: opt(**{mode: "1080p"})}))) == note(
+        f"the size yabasanshiro draws sega_saturn at isn't known with {mode} at '1080p'", "sega_saturn")
+
+
+@pytest.mark.parametrize("settings", ["integer_scale_share: 0", "aspect: stretch", "integer_scale: false"])
+def test_where_no_size_is_needed_nothing_is_said_of_one(tmp_path, settings):
+    plan = plan_of(handheld(tmp_path, game_gear(core=f"{OVERSCAN}: full", settings=settings)))
+    assert said(plan) == [] and [change for _file, change in whole(plan)] == (["'true'   (a share of 0 is always)"] if "share" in settings else [])
+
+
+@pytest.mark.parametrize("settings, held", [("integer_scale: false", (1920, 1080)), ("", None)])
+def test_no_options_file_is_read_where_nothing_goes_by_a_size(tmp_path, settings, held):
+    b = handheld(tmp_path, game_gear(settings=settings), {GENESIS: opt(**{OVERSCAN: "full"})}, held=held)
+    plan_of(b)
+    assert not any(path.endswith(".opt") or path == ONE_FILE for path in b.dev.reads)
+
+
+@pytest.mark.parametrize("path, shown", [(GENESIS, "Genesis Plus GX/Genesis Plus GX.opt"), (GAME_GEAR, "Genesis Plus GX/gamegear.opt"), (ONE_FILE, "retroarch-core-options.cfg")])
+def test_an_options_file_reap_cant_read_leaves_no_size_and_fails_nothing_of_its_own(tmp_path, monkeypatch, path, shown):
+    config = game_gear().replace("systems: {", "systems: {atari_lynx: {enabled: true}, ")
+    b = handheld(tmp_path, config, {path: b"x"})
+    read = b.dev.read
+    monkeypatch.setattr(b.dev, "read", lambda remote: (_ for _ in ()).throw(DeviceError("denied")) if remote == path else read(remote))
+    plan = plan_of(b)
+    lynx = note(f"the size handy draws atari_lynx at isn't known: reap can't read {shown}", "atari_lynx") if path == ONE_FILE else []
+    assert sorted(said(plan)) == sorted(lynx + note(f"{UNKNOWN}: reap can't read {shown}")) and not plan.failed
+    assert [file for file, _why in whole(plan)] == ([] if lynx else ["Handy/atarilynx.cfg"])  # another core's file is no matter
+
+
+def test_before_retroarchs_first_run_nothing_is_said_of_a_size(tmp_path):
+    b = handheld(tmp_path, game_gear(core=f"{OVERSCAN}: full"))
+    del b.dev.remote_files[CFG_PATH]
+    plan = plan_of(b)
+    assert said(plan) == [] and sum("follow on a later run" in each for each in plan.notes) == 1
````
<!-- /patch:2-tests -->

- [ ] **Step 2: See them fail.** Run: `uv run --isolated --python 3.13 pytest -q tests/test_settings_frames.py`. Expected: the tests that turn an option on fail, with
  whole steps still on.

- [ ] **Step 3: Apply the code** (patch `2-code`)

<!-- patch:2-code -->
````diff
diff --git a/src/reap/settings/options.py b/src/reap/settings/options.py
index 793d11d..0f8c64b 100644
--- a/src/reap/settings/options.py
+++ b/src/reap/settings/options.py
@@ -1,15 +1,16 @@
 """A core's own options in RetroArch's options files (docs/topics/writing.md#retroarchs-core-options-files), for the settings
 step: the core's file, and one for a system that wants another value than its core's file gives it. The app reads one of its options
 files and no more, so each carries everything wanted at its level. An option you changed on the device since is left, with a
-note. Which files they are comes from the stored scan's places that take their keys from the cores: nothing here names an app."""
+note. What a system's games then get also says whether their core still draws the frame reap knows (`CoreOptions.unsized`). Which files
+they are comes from the stored scan's places that take their keys from the cores: nothing here names an app."""
 
 from __future__ import annotations
 
 import posixpath
 from collections.abc import Callable
-from dataclasses import dataclass, field
+from dataclasses import dataclass, field, replace
 
-from reap.appdata import Apps, CoreOption, StoredCore
+from reap.appdata import Apps, Condition, CoreOption, StoredCore
 from reap.config.settings import InEffect, effective_options
 from reap.run import DeviceRun
 from reap.settings.files import AppWork, FileWork, OptionsFile, Reads, shown_name
@@ -83,15 +84,25 @@ def _left(what: str, now: str | None, option: CoreOption, wanted: InEffect, type
     return f"{what} is {held} on the device ({gives} {wanted.value!r}); reap leaves it"
 
 
-class _Options:
-    """One app's options files in one run. `roms` is your ROM folder as `plan` names it, None where it is `none`."""
+class _Unread(Exception):
+    """An options file that is there and that reap can't read, by its shown name."""
+
+
+class CoreOptions:
+    """One app's options files in one run. `roms` is your ROM folder as `plan` names it, None where it is `none`. `work` holds what they
+    come to, until `add_to` puts it with the rest of the app's."""
 
     def __init__(self, run: DeviceRun, reads: Reads, work: AppWork, roms: str | None):
-        self.reads, self.work, self.roms = reads, work, roms
+        self.reads, self.roms = reads, roms
+        self.work = replace(work, files=[], notes=[], problems=[], recorded={}, in_effect={}, right=set())
         self.places = {place.scope: name for name, place in reads.facts.places.items() if place.keys_from == "cores"}
         self.recorded = run.state.options_recorded(work.key, work.first_install_time)
         self.given = {(change.file, change.key): change.value for change in work.raw}  # written before these files are
         self.kept_out: list[str] = []  # the systems that want a value of their own where the app reads no file per folder
+        self.waits = False  # whether the app's own files aren't there yet, so none of these is looked at
+        self.off: dict[str, tuple[Condition, str]] = {}  # each scope whose files the app doesn't read here: the key that says so, and its value
+        self.one_unread = False  # whether the one file for every core is there and can't be read, once a size has asked for it
+        self.comes_to: dict[Scoped, dict[str, str | None]] = {}  # what each option in effect comes to at a level, once reap is done
 
     def _note(self, text: str) -> None:
         self.work.notes.append(f"{self.work.key}: {text}")
@@ -119,14 +130,18 @@ class _Options:
         there = scope == "core" or doc is not None or broken
         self.work.in_effect[path] = frozenset(name for name, each in level.effects.items() if there or each.where.startswith("systems."))
 
+    def _one_file_path(self) -> tuple[str | None, dict[tuple[str, tuple[str, ...]], str]]:
+        """Where the one file for every core is while it's in use, and the values it's in use under."""
+        met = {(c.file, c.key): c.is_ for c in conditions(self.reads.ctx, self.places[None])}
+        return self.reads.located(self.places[None], None, met).path, met
+
     def _one_file(self, stored: StoredCore) -> _Start | None:
         """What the app would start a core's first file from: that core's options in its one file for every core, where the
         device has one. None where that is there and can't be read, which is its own problem."""
         place = self.places.get(None)
         if place is None:
             return _Start()
-        met = {(c.file, c.key): c.is_ for c in conditions(self.reads.ctx, place)}  # where it is while in use
-        path = self.reads.located(place, None, met).path
+        path, met = self._one_file_path()
         doc = self.reads.document(place, None, met) if path is not None else None
         if place in self.reads.problems:
             return None
@@ -211,6 +226,7 @@ class _Options:
             settled = self._settle(first.effects, stored.options, shown, start.get,
                                    lambda name, typed: record.known(start.get, typed).get(name), lambda each: each.yours)
             self.work.notes += settled.notes
+            self.comes_to[first.scoped] = settled.gives
             new = f"starts from {start.shown}" if doc is None and start.doc is not None else ""
             self._add("core", first, path, doc is not None, stored.options, settled.write, settled.keep, start.get, start, new=new)
 
@@ -265,6 +281,7 @@ class _Options:
             settled = self._settle(level.effects, stored.options, shown, has, lambda name, typed: record.known(has, typed).get(name),
                                    lambda each: each.yours and (record.made or each.where.startswith("systems.")))
             self.work.notes += settled.notes
+            self.comes_to[level.scoped] = settled.gives
             self._add("content_folder", level, path, True, stored.options, settled.write, settled.keep, has)
             return
         if broken or start is None:  # start: the core's own file can't be read, so nothing says what this one starts as
@@ -273,6 +290,7 @@ class _Options:
         # what was right with no file of its own is on record so; a file that held it, the system's or its core's, may be gone since
         own = self._own(level, stored, gives, core, core_shown, record.values if cores and not record.there else {})
         self.work.notes += own.notes
+        self.comes_to[level.scoped] = own.gives  # any other option is as its core's file gives it
         if not own.write:
             self._add("content_folder", level, path, False, stored.options, {}, own.keep, start.get)
             return
@@ -305,6 +323,68 @@ class _Options:
         for other in others:
             self._note(f"{other} is the options file for the games it covers; reap leaves it")
 
+    def unsized(self, stored: StoredCore, system: str, scoped: Scoped) -> str | None:
+        """Why the frame reap has for a system isn't the one its core draws here, as the end of `the size … isn't known`: an option it
+        goes by (`CoreFrame.at`) has another value than it was read at, in the file its games use once reap is done. `scoped` is the
+        system's file. None where each is as it was read, and where these files aren't looked at yet."""
+        if self.waits:
+            return None
+        try:
+            values = {name: self._value(stored, scoped, name) for name in stored.native[system].at}
+        except _Unread as exc:
+            return f": reap can't read {exc}"
+        changed = [f"{name} at {value!r}" for name, value in values.items() if value != stored.native[system].at[name]]
+        return f" with {join_and(changed)}" if changed else None
+
+    def _value(self, stored: StoredCore, scoped: Scoped, name: str) -> str | None:
+        """An option's value for a system's games once reap is done: from the first of the system's file and its core's that the app
+        reads here and that is there, else from the one file for every core, else the core's default."""
+        core = Scoped(library_name=scoped.library_name)
+        for scope, each in (("content_folder", scoped), ("core", core)) if scoped != core else (("core", core),):
+            if scope not in self.places or scope in self.off:
+                continue
+            if name in self.comes_to.get(each, {}):
+                return self.comes_to[each][name]
+            if (doc := self._there(scope, each)) is not None:
+                return self._or_default(stored, name, doc.get((name,)))
+        known = set(self.reads.problems)
+        if self.one_unread or (start := self._one_file(stored)) is None:
+            self.one_unread = True  # it's read once, so the next core would find no file and no problem
+            self._not_needed(self.places[None], known)
+            raise _Unread(posixpath.basename(self._one_file_path()[0]))
+        return self._or_default(stored, name, start.get(name))
+
+    @staticmethod
+    def _or_default(stored: StoredCore, name: str, held: str | None) -> str | None:
+        return held if held is not None else stored.options[name].default
+
+    def _there(self, scope: str, scoped: Scoped) -> Document | None:
+        """A level's file, None where it isn't there: its folder is asked for first, since most cores have none yet."""
+        path = self.reads.located(self.places[scope], scoped, self.given).path
+        if path is None or not self.reads.exists(posixpath.dirname(path)) or not self.reads.exists(path):
+            return None
+        known = set(self.reads.problems)
+        doc, _broken = self._document(scope, scoped, path)
+        if doc is None:
+            shown = shown_name(self.places[scope], path, scoped)
+            self._not_needed(shown, known)
+            raise _Unread(shown)
+        return doc
+
+    def _not_needed(self, shown: str, known: set[str]) -> None:
+        """A file only a frame's size asks for: one reap can't read is no problem of its work, unless it was `known` as one."""
+        if shown not in known:
+            self.reads.problems.pop(shown, None)
+
+    def add_to(self, work: AppWork) -> None:
+        """What these files come to, put after what is there of the app's work."""
+        work.files += self.work.files
+        work.notes += self.work.notes
+        work.problems += self.work.problems
+        work.recorded.update(self.work.recorded)
+        work.in_effect.update(self.work.in_effect)
+        work.right |= self.work.right
+
 
 def _levels(apps: Apps, run: DeviceRun, core: str, stored: StoredCore, systems: list[str]) -> list[_Level]:
     """A core's level, then each of its systems' that has a folder. A system whose folder has the core's own name shares the
@@ -320,13 +400,14 @@ def _levels(apps: Apps, run: DeviceRun, core: str, stored: StoredCore, systems:
     return [level(shares), *(level(system, folders[system]) for system in known if system != shares)]
 
 
-def core_options(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, missing: bool, roms: str | None) -> None:
-    """The app's options files into its work (docs/topics/writing.md#retroarchs-core-options-files). `missing`: one of the app's own
-    files isn't there yet, so none of these is made."""
-    options = _Options(run, reads, work, roms)
+def core_options(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, missing: bool, roms: str | None) -> CoreOptions:
+    """The app's options files (docs/topics/writing.md#retroarchs-core-options-files). `missing`: one of the app's own files isn't
+    there yet, so none of these is made."""
+    options = CoreOptions(run, reads, work, roms)
+    work = options.work
     core_place = options.places.get("core")
     if core_place is None:
-        return
+        return options
     systems = _runs(run.values, work.key)
     known: list[tuple[StoredCore, list[_Level]]] = []
     for core in _cores(systems):
@@ -336,25 +417,30 @@ def core_options(apps: Apps, run: DeviceRun, reads: Reads, work: AppWork, missin
         known.append((stored, _levels(apps, run, core, stored, [system for system, spec in systems if spec.get("core") == core])))
     wanted = [(stored, levels) for stored, levels in known if any(level.effects for level in levels)]
     if missing or any(reads.document(condition.file) is None for condition in conditions(reads.ctx, core_place)):
+        options.waits = True
         if any(each.value != stored.options[name].default for stored, levels in wanted for level in levels
                for name, each in level.effects.items()):
             work.notes.append(f"{work.key}: {LATER}")
-        return
-    off = switched_off(reads.ctx, core_place, options.given)
-    if off is not None and wanted:
+        return options
+    for scope in ("core", "content_folder"):
+        if scope in options.places and (switch := switched_off(reads.ctx, options.places[scope], options.given)) is not None:
+            options.off[scope] = switch
+    if "core" in options.off and wanted:
+        condition, value = options.off["core"]
         names = dict.fromkeys(
             each.where.split(".")[1] for _stored, levels in wanted for level in levels for each in level.effects.values()
         )
-        work.notes.append(f"{work.key}: {'/'.join(off[0].key)} is {off[1]}, so the options for {join_and(list(names))} aren't written:"
+        work.notes.append(f"{work.key}: {'/'.join(condition.key)} is {value}, so the options for {join_and(list(names))} aren't written:"
                           " reap doesn't write the one file that then holds every core's")
-        return
-    folders_off = switched_off(reads.ctx, options.places["content_folder"], options.given) if "content_folder" in options.places else None
+        return options
+    folders_off = "content_folder" in options.off
     for _stored, levels in known:
         for level in levels:
             options.names(level)
     for stored, levels in wanted:
-        options.core(stored, levels, folders_off is not None)
+        options.core(stored, levels, folders_off)
     if options.kept_out:
-        condition, value = folders_off
+        condition, value = options.off["content_folder"]
         work.notes.append(f"{work.key}: {'/'.join(condition.key)} is {value}, so {join_and(options.kept_out)} can't have options of"
                           f" {'its' if len(options.kept_out) == 1 else 'their'} own: the core's apply")
+    return options
diff --git a/src/reap/settings/scoped.py b/src/reap/settings/scoped.py
index 4541840..882f261 100644
--- a/src/reap/settings/scoped.py
+++ b/src/reap/settings/scoped.py
@@ -22,6 +22,8 @@ from reap.settings.wanted import (
     Instruction, KeyChange, Note, Scoped, app_wanted, frontend_changes, rescope, your_folder,
 )
 
+Unsized = Callable[[StoredCore, str, Scoped], str | None]  # reap.settings.options.CoreOptions.unsized
+
 # A core's and a system's files in a layered stack (writing.md#es-de-and-retroarchs-cores): which ones, from the config
 # and the facts alone, with no device call.
 
@@ -146,13 +148,16 @@ def _with_settings(
     )
 
 
-def _frame(stored: StoredCore, core: str, system: str, screen: Screen | None) -> Fit:
+def _frame(stored: StoredCore, core: str, system: str, screen: Screen, scoped: Scoped, unsized: Unsized) -> Fit:
     """What the rules go by for one system: the frame its core draws it at. A pair reap's facts have no entry for wasn't
-    read, which isn't the same as a system with no one size."""
+    read, which isn't the same as a system with no one size. Nor is the frame known where an option it goes by has another
+    value than it was read at, which `unsized` says."""
     if system not in stored.native:
         return Fit(screen, missing=f"the size {core} draws {system} at isn't known")
-    native = stored.native[system].native
-    return Fit(screen, native, per_game=native is None)
+    frame = stored.native[system]
+    if frame.at and (why := unsized(stored, system, scoped)) is not None:
+        return Fit(screen, missing=f"the size {core} draws {system} at isn't known{why}")
+    return Fit(screen, frame.native, per_game=frame.native is None)
 
 
 @dataclass(frozen=True)
@@ -209,7 +214,7 @@ def _own_missing(reads: Reads, wanted: list[KeyChange | Instruction | Note], pen
 def _scoped(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
     wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
-    pending: dict[str, str], looks: Looks | None = None,
+    pending: dict[str, str], unsized: Unsized, looks: Looks | None = None,
 ) -> list[KeyChange | Note]:
     """The app's changes in the files of its scoped places, one file per scope value
     (docs/topics/writing.md#es-de-and-retroarchs-cores): a frontend's emulator for each enabled system, and the
@@ -217,7 +222,8 @@ def _scoped(
     isn't there yet, none: a scoped file is created only once the app's first run has made its own files. Then a
     change that would be written (one whose value differs from what applies without the file) gives one note in
     place of the work, its notes included; with none such, the work's notes stand alone. An own file inside a
-    `pending` place isn't asked for: it's neither read nor written until you pick it. `looks` is the app's looks, for
+    `pending` place isn't asked for: it's neither read nor written until you pick it. `unsized` says why a core's options
+    leave a system with no frame to go by (reap.settings.options). `looks` is the app's looks, for
     one whose mapping has a shader block: each level's switch goes into that level's changes, and its presets are
     gathered there (reap.settings.shaders)."""
     key, mapping = work.key, work.mapping
@@ -225,7 +231,7 @@ def _scoped(
     got: list[KeyChange | Note] = []
     if mapping.emulator is not None:
         got += _frontend(apps, run, key, mapping)
-    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, screen, look=not missing, looks=looks)
+    got += _layered(apps, settings, run, reads, work, wanted, arrangement, storage, screen, unsized, look=not missing, looks=looks)
     if not missing:
         return got
     shaders = looks is not None and looks.wants()
@@ -239,7 +245,7 @@ def _scoped(
 def _layered(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, reads: Reads, work: AppWork,
     wanted: list[KeyChange | Instruction | Note], arrangement: Arrangement | None, storage: str, screen: Screen | None,
-    look: bool, looks: Looks | None = None,
+    unsized: Unsized, look: bool, looks: Looks | None = None,
 ) -> list[KeyChange | Note]:
     """The cores' and systems' settings in a layered stack: for each core of the enabled systems the app runs, the
     file of its `core` place, then each of its systems' files of the `content_folder` place, both the `stack` places
@@ -269,7 +275,7 @@ def _layered(
             continue
         source = facts.places[core_place].keys_from
         levels, no_folder = _levels(apps, settings, run, work, core, stored, on_core, folder_place is not None,
-                                    _below(wanted, source), arrangement, storage, screen)
+                                    _below(wanted, source), arrangement, storage, screen, unsized)
         located = reads.located(core_place, Scoped(library_name=stored.library_name))
         if located.path is None and located.how == "unknown" and off is not None:
             def holds(key_path: tuple[str, ...], value: str) -> bool:  # none of these files is read: the app's own is what applies
@@ -374,7 +380,7 @@ def _holds_in(reads: Reads, place: str, scoped: Scoped, key: tuple[str, ...], th
 def _levels(
     apps: Apps, settings: dict[str, Setting], run: DeviceRun, work: AppWork, core: str, stored: StoredCore,
     systems: list[tuple[str, dict]], per_folder: bool, app_below: dict[tuple[str, tuple[str, ...]], str],
-    arrangement: Arrangement | None, storage: str, screen: Screen | None,
+    arrangement: Arrangement | None, storage: str, screen: Screen | None, unsized: Unsized,
 ) -> tuple[list[_Level], list[Note]]:
     """What reap wants in one core's files, from the config and the facts alone: the core's level first, over the app's
     wanted values (`app_below`), then, for an app with a file `per_folder`, each of its `systems`' over the core's. A
@@ -386,7 +392,10 @@ def _levels(
 
     def level(system: str | None, below: dict[tuple[str, tuple[str, ...]], str], scoped: Scoped) -> _Level:
         effects = effective(run.resolved, settings, app=key, core=core, system=system)
-        fit = Fit(screen) if system is None else _frame(stored, core, system, screen)
+        ruled = any(settings[name].rule_for(each.value) is not None for name, each in effects.items() if name in work.mapping.settings)
+        fit = Fit(screen)
+        if system is not None and screen is not None and ruled:  # else nothing goes by the frame, and no options file is read for it
+            fit = _frame(stored, core, system, screen, scoped, unsized)
         changes = app_wanted(key, work.mapping, apps.stored(key), settings, effects, arrangement, storage=storage, fit=fit,
                              raw=work.raw, level=True)
         name, label = (core, f"cores.{core}") if system is None else (system, f"systems.{system}")
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index f5e1b53..e0881d8 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -455,18 +455,19 @@ class SettingsStep:
                 replace(item, label=labels.get(item.ref, item.label)) if isinstance(item, Instruction) else item for item in wanted
             ]
             wanted += _system_files(run, reads, work, yours, rom_folders)
+            missing = _own_missing(reads, wanted, pending)
+            shown_roms = _plain(whole).removeprefix(f"{_plain(storage)}/") if whole is not None else None
+            options = core_options(self.apps, run, reads, work, missing, shown_roms)  # first: the frame a core draws goes by them
             looks = begin(self.apps, run, reads, work, info)  # an app that takes a look from its own shader pack
             if looks is not None:
                 wanted += looks.for_app(effects, wanted)
             scoped = _scoped(
-                self.apps, self.settings, run, reads, work, wanted, arrangement, storage, fit.screen, pending, looks,
+                self.apps, self.settings, run, reads, work, wanted, arrangement, storage, fit.screen, pending, options.unsized, looks,
             )
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
-            missing = _own_missing(reads, wanted, pending)
             wanted += scoped
             self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending)
-            shown_roms = _plain(whole).removeprefix(f"{_plain(storage)}/") if whole is not None else None
-            core_options(self.apps, run, reads, work, missing, shown_roms)
+            options.add_to(work)
             work.later = f"{key}: {LATER}" in work.notes
             wanted = _read_back(reads, stored.facts, wanted)
             work.notes += [
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index b5e9a04..31b9b67 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -494,7 +494,7 @@ def app_wanted(
             continue
         if (rule := settings[name].rule_for(value)) is not None:
             derived = work_out(rule, for_route(fit, route, stored), _values(effective))
-            if fit.missing is not None and fit.screen is not None and not derived.value:  # one that needed no size is no guess
+            if fit.missing is not None and fit.screen is not None and (derived.value is None or derived.why == fit.missing):  # none where no size was needed
                 got.append(Note(f"{app} {name}: {fit.missing}"))
             if derived.value is None:
                 continue
````
<!-- /patch:2-code -->

- [ ] **Step 4: Run the suite on both Pythons.** Expected: all pass.

- [ ] **Step 5: Commit** `git add src tests` as `core options 5: whole steps are off where an option has another value than the size was read at`

### Task 3: The command line, the backlog and the record

- [ ] `reap plan` and `reap apply --yes` on the tests' simulated RP5: with an option in the config, then with it only in the device's file.
- [ ] `tasks/backlog.md`: the design's line loses piece 5; leftovers go in, one line each.
- [ ] `tasks/2026-12-26-core-options-frame-sizes.md`: what was run and seen.

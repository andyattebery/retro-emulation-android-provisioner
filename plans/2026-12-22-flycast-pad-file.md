# Flycast's pad file (stage 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** reap writes Flycast's five hotkeys and four face buttons into the file Flycast keeps for the pad, in place of stage 1's six by-hand lines.

**Architecture:** a new format handler reads and writes the pad's file by action; a new encoder writes a slot or a chord as Flycast's inputs; a place's path may hold the pad's name. The scanner adds the file and its 46 actions, and the mapping routes to them. reap never makes the file: Flycast does, at the pad's first press.

**Tech Stack:** Python 3.11+, no new dependency.

**Spec:** `plans/2026-12-22-flycast-scanner-design.md` (approved 2026-12-22; its stage 2 parts). The facts are in `tasks/2026-12-22-flycast-research.md`, section H.

## Global Constraints

- **Builds on Flycast's stage 1.** The diffs below were made and run on `633f0ab`, which has Dolphin's scanner.
- **No `format` bump:** two vocabulary values are added, as `cbab628` did. Stop if one turns out to be needed.
- The stored scan's release stays `v2.7`, commit `5aa091fde632fb332c8d8c34e280d62dc951954c`.
- Commit on your own branch, a subject line only. Run nothing that touches a device.
- `docs/spec.md`'s Status and counts are the orchestrator's; stage 2's sentence is in the task file, "Sentences for the orchestrator".
- Before the last commit, both suites: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.

## What this changes in shared code

For the system-files thread, which plans changes in the same two places:

| where | exactly what changes |
|---|---|
| `places.AppContext` | one new last field, `controller: str \| None = None`: the pad's name in the arrangement the binds use. It has a default, so no other caller changes |
| `SettingsStep._reads` | one new last parameter, `arrangement: Arrangement \| None`, and one new line in the `AppContext(...)` call, `controller=arrangement.pad.name if arrangement is not None else None`. `_work`, its only caller, passes the arrangement it already has |
| `places._path` | takes `ctx` first; fills `{controller}` in an unscoped path. Its two callers, `_candidates` and `_locate`, pass it |
| `places._locate` | returns a new `how`, `unnamed`, for a file named after a pad reap has no usable name for. Nothing else returns it, and only `_files` tests for it |
| `places.named_after_pad(place)` | new, public |
| `SettingsStep._files` | one new branch: `unnamed` adds no problem, since the note says why |
| `SettingsStep._write_files` | the "doesn't exist yet" text gains "press any button on the pad" for a file named after the pad, so for any app's missing file it now looks up the place in the stored facts. The launch, the wait and the folders aren't touched |
| `wanted.app_wanted` | its result goes through the new `_one_action_each`, which changes nothing for a format outside `ONE_ACTION_FORMATS`. And in any app that takes chords, a hotkey on the modifier's own button is left out with a note: its key is written as `none` is, and a by-hand one is listed as `none`. Before, under `modifier: start`, PPSSPP was given `10-108:10-108` for Exit, WatermelonDS's instruction said `start + start`, and ARMSX2's was of the same kind; Task 2 has a test for each of the three |
| `formats`, `encoders` | `FORMATS_HANDLED`, `_HANDLERS` and `HANDLERS` each gain an entry; new `FLYCAST_HATS` |
| `appdata` | `FORMATS`, `_LINE_FORMATS` and `ENCODERS` each gain a name; new `ONE_ACTION_FORMATS` |

`move`, `_wanted`, `_by`, `system_files`, `_apply_app` and `Scoped.fill` don't change. `Scoped.fill` still refuses `{controller}`, so RetroArch's remaps stay unwritten.

## Where this differs from the design

- **"Press any button" follows the path, not `binds.file`.** A file is named after the pad when its path says so; one test serves both the text and `unnamed`.
- **One input, one action, which the design left open.** Flycast drops one of two binds that want the same input when it next saves, and each later `plan` would list it again. So the first gets the input, a hotkey before a bind, and the other is unbound, with a note: `flycast bind west: hotkeys.menu has that button`.
- **A hotkey on the modifier's own button** is unbound, with a note, in every app that takes chords. Written as `108,108`, Flycast reads Start alone, and Start would quit it.
- **What a note leaves out is unbound, never left as it was.** An earlier run's Exit on Start alone, or Flycast's own Menu on Select alone, would otherwise still work.
- **The handler refuses more than another version:** any file edited by hand into something Flycast reads another way (carriage returns, a byte order mark, a comment after a section's name, a chord in `[digital]`).
- **The scanner needs each line the pad's file rests on:** how it's named, read and written, and how a hat axis becomes a d-pad key (`PAD_LINES`). A release that changes one without a new version number stops the scan.
- **`Dreamcast.MappingsPath`** is read before the home folder, and Flycast hides its row on Android. The scanner stops if a release shows it, or names it in another file.
- **A pad with no usable name** gets a note. The design said "sanitise or refuse"; no model's pad needs it, so reap refuses.

## Changed by the reviews of the build

The diffs below are the plan as run (`778e0e3` to `36aa2c5`). Two fresh reviews of it changed this afterwards:

- **A chord on a trigger that sends a key and an axis** (the Nova's and the Pocket DMG's). The design wrote the axis, since the axis might come first. The Nova's recorded pulls (`var/probes/rp-nova-2026-10-20`, and the aborted run beside it) show the key first, five times of five. Flycast counts every input that is down and wants a chord's two one right after the other, so `109,22+` would never have fired there. Now a trigger held as the modifier is its axis, and one pressed after a modifier is its key: `109,105`, `23+,99`. Alone it's still the axis. A form with all three inputs in any order was built and dropped: with R2 held in a game, pressing Select turned fast-forward on.
- **By hand, a hotkey on the modifier's own button** is listed as `none`. A note alone left an earlier `Exit game = start` in place, and it wasn't listed again later.
- **The scanner needs the line that saves the pad's file** as the pad connects.

## Known limits

- Flycast reads a pad's per-game, `_arcade` and descriptor files before or instead of the one reap writes. reap doesn't look at them.
- A real Xbox pad paired with the RP5 has the built-in pad's name, so the two share the file.
- `Dreamcast.MappingsPath` set by editing `emu.cfg` moves the file, and reap doesn't follow it.
- In a file edited by hand, a later bind on one of reap's inputs (`96:btn_d`, `120:axis_btn_a`) wins in Flycast, and reap doesn't see it. Flycast itself never writes one. Nor does reap see a chord of one axis both ways (`1-,1+`).
- The scanner doesn't see Flycast change how it treats a missing number, or a second player's names in one section only.

## Settled: which buttons reap owns

reap owns the four face buttons and the five hotkeys, as the approved design says, and not Start, L1, R1, L2 or R2 (the orchestrator's ruling, 2026-12-22; the user wasn't asked again).

- **What that leaves:** under `modifier: none` the hotkeys take Start, L1, R1 and R2 from the game, and Flycast deletes those game binds if you then change anything on its controller screens. Back under a modifier, reap restores X, and those four stay unbound until you map them in Flycast. A note says what `none` takes: `flycast: under hotkeys.modifier: none, a hotkey's button does nothing else in flycast`.
- **Why:** owning them would undo, on every run, any remap of them you make in Flycast, and the failure takes three unusual steps.
- **Cost if wrong:** five more names in the mapping's `binds.slots`, and their tests.

## Review Focus

1. **A pad file edited by hand.** Expected: read as Flycast reads it, or refused with the reason; never half-read. Task 1.
2. **An action bound in two sections at once.** Expected: listed as a change once, then settled. Task 1.
3. **`controls.layout: nintendo` or the `retro` arrangement together with `modifier: none`.** Expected: the bind left out is the one on the hotkey's button, not the one of the same name. Task 2.
4. **A second pad's or player's binds in the same file** (`btn_a1`). Expected: kept, and never taken for player one's. Task 1.
5. **The app closed by `apply` saves its own file as it closes.** Expected: reap reads the file after closing it, so nothing of Flycast's is lost. `rewrite` already does.

## Applying a diff

Each code step is a diff against the tree the task before it left. Save it and run `git apply --index <file>`. If one doesn't apply, `main` has moved: read the hunk and make the same change by hand, and say so in the ledger.

---

### Task 1: the `flycast_mapping` format

**Files:**
- Modify: `src/reap/settings/formats.py`, `src/reap/appdata/scan.py` (`FORMATS`, `_LINE_FORMATS`)
- Modify: `docs/topics/writing.md` (Encoders and formats), `docs/topics/scanning.md` (Places), `docs/architecture.md` (the `formats.py` row)
- Test: `tests/test_settings_formats.py`

**Interfaces:**
- Produces: `parse("flycast_mapping", data) -> Document` whose keys are one-name paths, `("btn_menu",)`, and whose values are `99`, `18+` or `109,99`. `set(key, "")` unbinds.

- [ ] **Step 1: Write the failing tests**

```diff
diff --git a/tests/test_settings_formats.py b/tests/test_settings_formats.py
index 709ab76..081a9dd 100644
--- a/tests/test_settings_formats.py
+++ b/tests/test_settings_formats.py
@@ -131,6 +131,123 @@ def test_gamelist_reads_only_its_one_key():
     assert doc.get(("name",)) is None and doc.get(("alternativeEmulator",)) is None
 
 
+PAD_MAP = b"""\
+[analog]
+bind0 = 0-:btn_analog_left
+bind1 = 18+:btn_trigger_right
+
+[combo]
+bind0 = 109,102:btn_jump_state:0
+
+[digital]
+bind0 = 96:btn_a
+bind1 = 97:btn_b
+bind2 = 109:btn_menu
+bind3 = 99:btn_x
+bind4 = 96:btn_a1
+
+[emulator]
+dead_zone = 10
+mapping_name = Default
+triggers = 17,18
+version = 4
+
+"""
+
+
+def pad_map(**changes):
+    """The pad's file after each action in `changes` is set, read back as Flycast would: {action: its inputs}."""
+    doc = parse("flycast_mapping", PAD_MAP)
+    for action, value in changes.items():
+        doc.set((action,), value)
+    back = parse("flycast_mapping", doc.render())
+    assert back.render() == doc.render()
+    return doc.render().decode(), {key[0]: back.get(key) for key in back.keys()}
+
+
+def test_a_pads_file_is_read_by_action_and_kept_byte_for_byte():
+    text, binds = pad_map()
+    assert text.encode() == PAD_MAP and pad_map(btn_menu="109", btn_jump_state="109,102")[0] == text
+    assert binds == {
+        "btn_a": "96", "btn_b": "97", "btn_menu": "109", "btn_x": "99", "btn_a1": "96",  # btn_a1: the second player's A
+        "btn_analog_left": "0-", "btn_trigger_right": "18+", "btn_jump_state": "109,102",
+    }
+    assert parse("flycast_mapping", PAD_MAP).get(("btn_escape",)) is None
+
+
+def test_a_value_goes_to_the_section_of_its_form_and_no_number_is_missing():
+    text, binds = pad_map(btn_menu="109,99", btn_fforward="22+", btn_x="100")
+    assert "[digital]\nbind0 = 96:btn_a\nbind1 = 97:btn_b\nbind2 = 96:btn_a1\nbind3 = 100:btn_x\n\n[emulator]\n" in text
+    assert "[combo]\nbind0 = 109,102:btn_jump_state:0\nbind1 = 109,99:btn_menu:1\n" in text  # 1: pressed in that order
+    assert "bind1 = 18+:btn_trigger_right\nbind2 = 22+:btn_fforward\n" in text
+    assert (binds["btn_menu"], binds["btn_fforward"], binds["btn_x"]) == ("109,99", "22+", "100")
+    assert text.endswith("dead_zone = 10\nmapping_name = Default\ntriggers = 17,18\nversion = 4\n\n")
+
+
+def test_a_written_bind_comes_last_in_its_section():  # of two binds on one input, Flycast keeps the later
+    assert pad_map(btn_menu="99")[0].index("99:btn_x") < pad_map(btn_menu="99")[0].index("99:btn_menu")
+    assert "bind3 = 97:btn_a\nbind4 = 96:btn_b\n" in pad_map(btn_a="97", btn_b="96")[0]
+
+
+def test_a_combo_keeps_whether_its_order_counts():
+    assert "bind0 = 109,103:btn_jump_state:0\n" in pad_map(btn_jump_state="109,103")[0]
+
+
+def test_an_action_is_unbound_by_taking_its_binds_out():
+    text, binds = pad_map(btn_menu="", btn_jump_state="", btn_escape="")
+    assert "btn_menu" not in binds and "btn_jump_state" not in binds and "btn_escape" not in text
+    assert "bind2 = 99:btn_x\nbind3 = 96:btn_a1\n" in text and "[combo]\n\n" in text
+
+
+def test_a_section_the_pads_file_lacks_is_added():
+    doc = parse("flycast_mapping", b"[emulator]\nversion = 4\n")
+    doc.set(("btn_menu",), "109,99")
+    assert doc.render() == b"[emulator]\nversion = 4\n\n[combo]\nbind0 = 109,99:btn_menu:1\n"
+
+
+def test_an_action_bound_twice_reads_as_both_and_is_written_once():
+    twice = PAD_MAP.replace(b"bind1 = 18+:btn_trigger_right", b"bind1 = 18+:btn_menu")
+    doc = parse("flycast_mapping", twice)
+    assert doc.get(("btn_menu",)) == "109 and 18+"
+    doc.set(("btn_menu",), "109")
+    assert doc.get(("btn_menu",)) == "109" and b"18+" not in doc.render()
+
+
+@pytest.mark.parametrize(
+    ("old", "new", "why"),
+    [
+        (b"version = 4", b"version = 3", "the file is version 3; reap follows version 4"),
+        (b"version = 4", b"", "the file is version unknown; reap follows version 4"),
+        (b"bind1 = 97:btn_b\n", b"", r"the numbers in \[digital\] have a gap, and Flycast reads no further"),
+        (b"bind1 = 97:btn_b", b"bind0 = 97:btn_b", "can't follow line 10: bind0 = 97:btn_b"),
+        (b"bind1 = 97:btn_b", b"bind1 = A:btn_b", "can't follow line 10: bind1 = A:btn_b"),
+        (b"bind1 = 97:btn_b", b"other = 97:btn_b", "can't follow line 10: other = 97:btn_b"),
+        (b"bind1 = 97:btn_b", b"bind1 =", "can't follow line 10: bind1 ="),
+        # what Flycast itself reads another way, or not at all
+        (b"bind1 = 97:btn_b", b"bind01 = 97:btn_b", "can't follow line 10: bind01 = 97:btn_b"),
+        (b"bind1 = 97:btn_b", b"\x0bbind1 = 97:btn_b", "can't follow line 10: \x0bbind1 = 97:btn_b"),
+        (b"bind1 = 97:btn_b", b"bind1 = 97:btn_b:1", "can't follow line 10: bind1 = 97:btn_b:1"),
+        (b"bind1 = 97:btn_b", b"bind1 = 109,99:btn_menu", "can't follow line 10: bind1 = 109,99:btn_menu"),
+        (b"bind1 = 97:btn_b", b"bind1 = 18+:btn_b", r"can't follow line 10: bind1 = 18\+:btn_b"),
+        (b"bind1 = 18+:btn_trigger_right", b"bind1 = 109:btn_menu", "can't follow line 3: bind1 = 109:btn_menu"),
+        (b"bind0 = 109,102:btn_jump_state:0", b"bind0 = 109:btn_jump_state:0", "can't follow line 6: bind0 = 109:btn_jump_state:0"),
+        (b"bind0 = 109,102:btn_jump_state:0", b"bind0 = 109,109:btn_jump_state:0", "can't follow line 6: bind0 = 109,109:btn_jump_state:0"),
+        (b"[combo]", b"[combo] ; mine", r"can't follow line 5: \[combo\] ; mine"),
+        (b"\n", b"\r\n", "the file has carriage returns, and Flycast takes them for part of a name"),
+        (b"[analog]", b"\xef\xbb\xbf[analog]", "the file starts with a byte order mark, and Flycast loses the section after it"),
+    ],
+)
+def test_a_pads_file_reap_cant_follow_is_refused(old, new, why):
+    with pytest.raises(FormatError, match=f"^flycast_mapping: {why}$"):
+        parse("flycast_mapping", PAD_MAP.replace(old, new))
+
+
+def test_only_inputs_are_written_to_a_pads_file():
+    for value in ("Button A", "109,", "109:btn_menu", "+"):
+        with pytest.raises(FormatError, match="isn't an input, or inputs joined by commas$"):
+            parse("flycast_mapping", PAD_MAP).set(("btn_a",), value)
+
+
 def test_only_cr_and_lf_end_a_line():
     # str.splitlines would also end one at \v, \f, \x1c-\x1e, \x85 and the Unicode line and paragraph separators
     value = "a\x0b\x0c\x1c\x1d\x1e\x85\N{LINE SEPARATOR}\N{PARAGRAPH SEPARATOR}b"
@@ -141,7 +258,7 @@ def test_only_cr_and_lf_end_a_line():
 
 
 def test_set_refuses_a_value_with_a_line_break():
-    for format, data, key in (("retroarch_cfg", CFG, ("video_driver",)), ("ini", INI, ("General", "FirstRun")), ("es_settings_xml", ES, ("MediaDirectory",)), ("es_gamelist_xml", GAMELIST, LABEL)):
+    for format, data, key in (("retroarch_cfg", CFG, ("video_driver",)), ("ini", INI, ("General", "FirstRun")), ("es_settings_xml", ES, ("MediaDirectory",)), ("es_gamelist_xml", GAMELIST, LABEL), ("flycast_mapping", PAD_MAP, ("btn_a",))):
         for value in ("a\nb", "a\rb"):
             with pytest.raises(FormatError, match=f"^{format}: .* can't hold a line break"):
                 parse(format, data).set(key, value)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_settings_formats.py`
Expected: 27 failed, 26 passed; the new ones with `flycast_mapping: no handler for this format`.

- [ ] **Step 3: Write the handler, and the docs with it**

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 60f9035..4e20252 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -105,7 +105,7 @@ pack release ──────fetch──────────────
 | `cores/step.py` | `CoresStep` | [Steps](#steps) |
 | `obtainium/link.py` | the pack as one deep link, and sending it from a staged script | [obtainium.md](topics/obtainium.md#import) |
 | `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
-| `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
+| `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
 | `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
 | `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM folder its systems' own; `join_and`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it); `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 812979c..92c1e24 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -151,8 +151,9 @@ Each place has a `kind`, `folder` or `file`. A file that holds keys also has its
 `ini`, `xml`, `yaml`, `toml`, `json`, `preferences` (private SharedPreferences, each key in the element
 Android uses: `boolean`, `float`, `int`, `long`, `string` or `set`, reap's `int` covering a `long`; or a
 DataStore file; the encoder owns the element), `es_settings_xml` (ES-DE's settings: one element per key
-named after its type, with `name` and `value` attributes and no root element) or `es_gamelist_xml` (ES-DE's
-gamelist: an element beside the `gameList` root), and `keys_from`, which is `own` unless the file takes keys
+named after its type, with `name` and `value` attributes and no root element), `es_gamelist_xml` (ES-DE's
+gamelist: an element beside the `gameList` root) or `flycast_mapping` (Flycast's file for one pad, whose own keys
+only count its binds, so a key here is the action a bind names, `btn_menu`), and `keys_from`, which is `own` unless the file takes keys
 listed elsewhere, as most files per core, folder, game or system do (below); such a file also says which of
 those keys it `takes`. A file the app has you pick one at a time, such as Xemu's BIOS image, is a `file`
 with no format and no `keys_from`. A config file may also say whether the app keeps the lines it doesn't
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 15c5062..dc891c9 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -632,11 +632,11 @@ isn't a failure, so the run's exit code doesn't change.
 
 ## Encoders and formats
 
-- **Format handlers** read a file, change named keys, and write it back. Four are built, for the files
+- **Format handlers** read a file, change named keys, and write it back. Five are built, for the files
   the shipped mappings write:
   - `retroarch_cfg`, RetroArch's cfg, its overrides included;
-  - `ini`, PPSSPP's `ppsspp.ini` and `controls.ini` and Dolphin's `GCPadNew.ini`, and the format of Eden's, Flycast's,
-    Azahar's and ARMSX2's files;
+  - `ini`, PPSSPP's `ppsspp.ini` and `controls.ini` and Dolphin's `GCPadNew.ini`, and the format of Eden's, Azahar's and
+    ARMSX2's files and of Flycast's `emu.cfg`;
   - `es_settings_xml`, ES-DE's settings file, which has no root element and one element per key named after
     its type;
   - `es_gamelist_xml`, ES-DE's gamelist for one system, which holds one key reap reads,
@@ -646,7 +646,13 @@ isn't a failure, so the run's exit code doesn't change.
     the element before its `<gameList>` line; an empty one becomes what ES-DE writes for a system with no
     games, less the `launchOnOtherScreen` ES-DE adds on its next save: the XML declaration, the element and an
     empty `<gameList />`. A gamelist with neither a label nor a `<gameList>`, which ES-DE refuses, fails when
-    it's written.
+    it's written;
+  - `flycast_mapping`, Flycast's file for one pad, an INI file whose keys only count: `bind0 = 109,99:btn_menu:1`. reap
+    reads it by action. A value goes to the section its form belongs to, `[digital]` for a keycode, `[analog]` for an
+    axis, `[combo]` for a chord; it goes last there, since Flycast gives an input two binds want to the later one, and
+    the section is numbered again from 0, since Flycast reads no further than a missing number. An action with no bind
+    is unbound. A file that isn't version 4 of the form is refused, and so is one edited by hand into something Flycast
+    reads another way than reap does, such as a chord in `[digital]` or a comment after a section's name.
 
   Each keeps every other line, line ending and byte as it was; a repeated key reads as its last occurrence
   and is written at every occurrence. The other formats wait for the apps that need them: `xml` (Cemu),
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index d9063e2..0bf6b45 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -22,7 +22,7 @@ FORMAT = 5
 
 KINDS = ("folder", "file")
 PURPOSES = ("data", "bios", "saves", "states", "roms", "firmware")
-FORMATS = ("retroarch_cfg", "ini", "xml", "yaml", "toml", "json", "preferences", "es_settings_xml", "es_gamelist_xml")
+FORMATS = ("retroarch_cfg", "ini", "xml", "yaml", "toml", "json", "preferences", "es_settings_xml", "es_gamelist_xml", "flycast_mapping")
 BASES = ("app_external", "private", "shared", "beside_rom", "none")  # or the name of another place
 WHENS = ("always", "path_access", "key", "in_roms", "fallback")
 VOLUMES = ("primary", "removable")
@@ -628,7 +628,8 @@ def find_key(facts: Facts, file: str, key: tuple[str, ...]) -> Key | None:
 
 
 _HEX = re.compile(r"^(0x)?[0-9A-Fa-f]+$")
-_LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml")  # reap's handler keeps one key per line in each
+# reap's handler keeps one key per line in each
+_LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml", "flycast_mapping")
 
 
 def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | None:
diff --git a/src/reap/settings/formats.py b/src/reap/settings/formats.py
index cf30579..e2822a0 100644
--- a/src/reap/settings/formats.py
+++ b/src/reap/settings/formats.py
@@ -12,7 +12,7 @@ from xml.sax.saxutils import escape, unescape
 
 from reap.errors import ReapError
 
-FORMATS_HANDLED = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml")
+FORMATS_HANDLED = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml", "flycast_mapping")
 
 _BOM = "\ufeff"
 _LINE_END = re.compile(r"(\r\n|\r|\n)")  # only these: the apps read lines so, and the raw-value refusal matches
@@ -30,6 +30,10 @@ _GAMELIST_OPEN = re.compile(r"^\s*<alternativeEmulator>\s*$")
 _GAMELIST_LABEL = re.compile(r"^\s*<label>([^<]*)</label>\s*$")
 _GAMELIST_CLOSE = re.compile(r"^\s*</alternativeEmulator>\s*$")
 _GAMELIST_ROOT = re.compile(r"<gameList\b")
+_FLYCAST_FORMS = {  # what each section of a pad's file binds: a keycode, an axis and its way, several pressed together
+    "digital": re.compile(r"[0-9]+"), "analog": re.compile(r"[0-9]+[+-]"), "combo": re.compile(r"[0-9]+[+-]?(?:,[0-9]+[+-]?)+"),
+}
+_FLYCAST_BIND = re.compile(r"[ \t]*bind(0|[1-9]\d*)[ \t]*=[ \t]*([^:]*):(\w+)(:.*)?", re.ASCII)
 
 
 class FormatError(ReapError):
@@ -310,6 +314,88 @@ class _EsGamelistXml:
         return self._lines.render()
 
 
-_HANDLERS: dict[str, type[_Handler] | type[_EsGamelistXml]] = {
-    handler.format: handler for handler in (_RetroArchCfg, _Ini, _EsSettingsXml, _EsGamelistXml)
+class _FlycastMapping:
+    """flycast_mapping: Flycast's file for one pad, an INI file whose keys only count (`bind0 = 109,99:btn_menu:1`). A
+    key here is the action, `("btn_menu",)`, and its value the inputs bound to it: a keycode, `109`, in [digital]; an
+    axis and its way, `18+`, in [analog]; or several pressed together, `109,99`, in [combo]. An action bound twice
+    reads as both, joined by " and ", which no wanted value equals, so writing it leaves one.
+
+    Writing an action takes its binds out and adds the new one last in its section, since Flycast gives an input two
+    binds want to the later one; "" adds none. The section's binds are then numbered from 0, since Flycast reads no
+    further than a missing number. A combo ends in `:1`, its inputs pressed in that order, unless the action had one
+    that says otherwise. Every other line is kept. A form other than version 4 is refused, and so is a file edited by
+    hand into something Flycast reads another way than this does."""
+
+    format = "flycast_mapping"
+    _VERSION = "4"
+
+    def __init__(self, data: bytes):
+        self._ini = _Ini(data)
+        if b"\r" in data:
+            raise FormatError(f"{self.format}: the file has carriage returns, and Flycast takes them for part of a name")
+        if self._ini._lines.bom:
+            raise FormatError(f"{self.format}: the file starts with a byte order mark, and Flycast loses the section after it")
+        for number, (line, _ending) in enumerate(self._ini._lines.lines, 1):
+            if line.lstrip().startswith("[") and _INI_HEADER.match(line) is None:
+                raise FormatError(f"{self.format}: can't follow line {number}: {_shown(line)}")
+        version = self._ini.get(("emulator", "version"))
+        if version != self._VERSION:
+            raise FormatError(f"{self.format}: the file is version {version or 'unknown'}; reap follows version {self._VERSION}")
+        self._binds = {section: self._read(section) for section in _FLYCAST_FORMS}  # each (inputs, action, what follows)
+        self._changed: set[str] = set()
+
+    def _rows(self, section: str) -> list[int]:
+        """The lines of a section's binds."""
+        return [index for index, name, match in self._ini._rows() if match is not None and name == section]
+
+    def _read(self, section: str) -> list[tuple[str, str, str]]:
+        found: dict[int, tuple[str, str, str]] = {}
+        for index in self._rows(section):
+            line = self._ini._lines.lines[index][0]
+            bind = _FLYCAST_BIND.fullmatch(line)
+            follows = bind is not None and _FLYCAST_FORMS[section].fullmatch(bind[2]) and (section == "combo" or bind[4] is None)
+            if not follows or int(bind[1]) in found or len(set(bind[2].split(","))) != bind[2].count(",") + 1:
+                raise FormatError(f"{self.format}: can't follow line {index + 1}: {_shown(line)}")
+            found[int(bind[1])] = (bind[2], bind[3], bind[4] or "")
+        if set(found) != set(range(len(found))):
+            raise FormatError(f"{self.format}: the numbers in [{section}] have a gap, and Flycast reads no further")
+        return [found[number] for number in sorted(found)]
+
+    def get(self, key: tuple[str, ...]) -> str | None:
+        return " and ".join(inputs for binds in self._binds.values() for inputs, action, _rest in binds if (action,) == key) or None
+
+    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
+        if _LINE_END.search(value):
+            raise FormatError(f"{self.format}: the value for {'/'.join(key)} can't hold a line break")
+        wanted = next((section for section, form in _FLYCAST_FORMS.items() if form.fullmatch(value)), None)
+        if value and wanted is None:
+            raise FormatError(f"{self.format}: {_shown(value)} isn't an input, or inputs joined by commas")
+        if value == (self.get(key) or ""):
+            return
+        (action,) = key
+        for section, binds in self._binds.items():
+            kept = [bind for bind in binds if bind[1] != action]
+            if section == wanted:
+                old = next((rest for _inputs, bound, rest in binds if bound == action), ":1" if section == "combo" else "")
+                kept.append((value, action, old))
+            if kept != binds:
+                self._binds[section] = kept
+                self._changed.add(section)
+
+    def keys(self) -> list[tuple[str, ...]]:
+        return list(dict.fromkeys((action,) for binds in self._binds.values() for _inputs, action, _rest in binds))
+
+    def render(self) -> bytes:
+        for section in sorted(self._changed):
+            rows = self._rows(section)
+            for index in reversed(rows):
+                del self._ini._lines.lines[index]
+            for number, (inputs, action, rest) in enumerate(self._binds[section]):
+                self._ini.set((section, f"bind{number}"), f"{inputs}:{action}{rest}")
+        self._changed.clear()
+        return self._ini.render()
+
+
+_HANDLERS: dict[str, type[_Handler] | type[_EsGamelistXml] | type[_FlycastMapping]] = {
+    handler.format: handler for handler in (_RetroArchCfg, _Ini, _EsSettingsXml, _EsGamelistXml, _FlycastMapping)
 }
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest -q tests/test_settings_formats.py tests/test_docs_terms.py`
Expected: 54 passed.

- [ ] **Step 5: Commit**

```bash
git add src tests docs && git commit -m "flycast_mapping: a pad's file in Flycast, read and written by action"
```

### Task 2: the encoder, the pad's name in a path, and one action for an input

**Files:**
- Modify: `src/reap/settings/encoders.py`, `src/reap/settings/places.py`, `src/reap/settings/wanted.py`, `src/reap/appdata/mapping.py` (`ENCODERS`), `src/reap/appdata/scan.py` and `__init__.py` (`ONE_ACTION_FORMATS`)
- Modify: `docs/topics/scanning.md` (Encoders), `docs/topics/writing.md` (The other routes, Hotkeys, Controller binds), `docs/architecture.md`
- Test: `tests/test_settings_encoders.py`, `tests/test_settings_places.py`, `tests/test_settings_wanted.py`

**Interfaces:**
- Consumes: `encoders._axis_first(arrangement, slot) -> Signal`, in `main` since Dolphin's step changes.
- Produces: `encode("flycast_binding", slot, …, chord=…) -> str`; `AppContext.controller: str | None`; `places.named_after_pad(place) -> bool`; `Located.how == "unnamed"`; `appdata.ONE_ACTION_FORMATS`.

- [ ] **Step 1: Write the failing tests**

```diff
diff --git a/tests/test_settings_encoders.py b/tests/test_settings_encoders.py
index 328f06b..f3533a1 100644
--- a/tests/test_settings_encoders.py
+++ b/tests/test_settings_encoders.py
@@ -159,3 +159,28 @@ def test_dolphin_expression_writes_none_as_the_unbound_word_and_refuses_a_chord(
     assert dolphin("none", unbound="", chord="select") == ""
     with pytest.raises(Unencodable, match="^dolphin_expression can't write a two-button chord$"):
         dolphin("west", chord="select")
+
+
+def flycast(value, arrangement=RP5.arrangements["xbox"], **kwargs):
+    return encode("flycast_binding", value, **{"values": None, "unbound": "", "arrangement": arrangement, **kwargs})
+
+
+def test_flycast_binding_is_a_keycode_or_an_axis_and_the_modifier_comes_first():
+    assert flycast("south") == "96" and flycast("south", RP5.arrangements["retro"]) == "97" and flycast("r2") == "18+"
+    assert flycast("west", chord="select") == "109,99" and flycast("r2", chord="select") == "109,18+"
+    assert flycast("none", chord="select") == ""
+    with pytest.raises(Unencodable, match="no controller facts"):
+        flycast("west", None)
+
+
+def test_flycast_binding_writes_the_axis_of_a_trigger_that_sends_a_key_too():
+    assert flycast("r2", NOVA.arrangements["xbox"], chord="select") == "109,22+"
+    assert flycast("select", NOVA.arrangements["xbox"], chord="l2") == "23+,109"
+
+
+def test_flycast_binding_writes_a_hat_axis_as_the_dpad_key_flycast_turns_it_into():
+    slots = RP5.arrangements["xbox"].slots
+    assert [(slots[slot].axis, slots[slot].sign, flycast(slot)) for slot in ("up", "down", "left", "right")] == [
+        (16, "-", "19"), (16, "+", "20"), (15, "-", "21"), (15, "+", "22"),
+    ]
+    assert flycast("right_stick_right") == "11+"  # any other axis stays one
diff --git a/tests/test_settings_places.py b/tests/test_settings_places.py
index ed02c72..8be8791 100644
--- a/tests/test_settings_places.py
+++ b/tests/test_settings_places.py
@@ -4,7 +4,7 @@ import pytest
 
 from reap.access import LEGACY, SCOPED, Access
 from reap.appdata import Alternative, Apps, Build, Condition, Facts, Key, ListRule, Mover, Place, data_dir
-from reap.settings.places import AppContext, Located, absolute, locate, move, switched_off, system_files, volume_of
+from reap.settings.places import AppContext, Located, absolute, locate, move, named_after_pad, switched_off, system_files, volume_of
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped
 
 apps = Apps()
@@ -15,7 +15,7 @@ PPSSPP_MARKER = "PSP/SYSTEM/ppsspp.ini"
 
 
 def context(app, access=Access(SCOPED, False, False), *, facts=None, sdk=33, data_folder=None, folders=None,
-            read_key=None, grants=(), exists=(), last_found=None):
+            read_key=None, grants=(), exists=(), last_found=None, controller=None):
     """An AppContext for `app` on a made-up device: the shipped stored scan's facts unless `facts` is given; `exists`
     is the set of device paths that are there, and answers as FakeDevice.exists does: a path listed, or a folder
     holding one."""
@@ -25,7 +25,7 @@ def context(app, access=Access(SCOPED, False, False), *, facts=None, sdk=33, dat
         app=app, package=facts.build.package, facts=facts, access=access, device_sdk=sdk,
         data_folder=data_folder, folders=dict(folders or {}), read_key=read_key or (lambda file, key: None),
         grants=list(grants), exists=lambda path: path in there or any(p.startswith(path + "/") for p in there),
-        last_found=dict(last_found or {}),
+        last_found=dict(last_found or {}), controller=controller,
     )
 
 
@@ -286,6 +286,30 @@ def test_a_scoped_place_is_located_with_its_placeholders_filled():
         locate(ctx, "core_override")
 
 
+def test_a_file_named_after_the_pad_is_located_by_the_pads_name():
+    pads = made_up(
+        pad=Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "maps/Android_{controller}.cfg"),)),
+        cfg=Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.ini"),)),
+    )
+    assert [named_after_pad(pads.places[name]) for name in ("pad", "cfg")] == [True, False]
+    located = locate(context("example", facts=pads, controller="Xbox Wireless Controller"), "pad")
+    assert (located.path, located.how) == (f"{STORAGE}/Android/data/org.example.app/files/maps/Android_Xbox Wireless Controller.cfg", "at")
+    unknown = locate(context("example", facts=pads), "pad")
+    assert (unknown.path, unknown.how) == (None, "unnamed")
+    assert unknown.note == "example: pad is named after the pad, and there are no controller facts for this model"
+    for name in ("8BitDo/Pro", 'Pad "2"', "a:b"):  # each app puts a character of its own in these
+        odd = locate(context("example", facts=pads, controller=name), "pad")
+        assert (odd.path, odd.how) == (None, "unnamed") and odd.note.endswith("isn't a file name")
+    assert locate(context("example", facts=pads), "cfg").path is not None  # no pad in its name, none needed
+
+
+def test_a_scoped_place_never_takes_the_pads_name():  # RetroArch's remaps: still refused, so still never written
+    assert not named_after_pad(apps.stored("retroarch").facts.places["core_remap"])
+    ctx = retroarch_ctx(read_key=lambda file, key: "true", controller="Xbox Wireless Controller")
+    with pytest.raises(ValueError, match=r"no value for \{controller\}$"):
+        locate(ctx, "core_remap", scoped=Scoped(library_name="Snes9x"))
+
+
 def test_a_when_key_alternative_holds_on_the_stored_default_when_the_key_is_absent():  # Review Focus 2
     assert locate(retroarch_ctx(), "core_override", scoped=Scoped(library_name="Snes9x")).path is not None
     ctx = retroarch_ctx(read_key=lambda file, key: "false" if key == ("auto_overrides_enable",) else None)
diff --git a/tests/test_settings_wanted.py b/tests/test_settings_wanted.py
index af7119f..dce6e72 100644
--- a/tests/test_settings_wanted.py
+++ b/tests/test_settings_wanted.py
@@ -4,7 +4,9 @@ import re
 import pytest
 import yaml
 
-from reap.appdata import Apps, Binds, DeviceKey, Mapping, Route, data_dir, load_controller, load_settings
+from reap.appdata import (
+    Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Mapping, Place, Route, Source, StoredScan, data_dir, load_controller, load_settings,
+)
 from reap.config.builtin import load_builtin
 from reap.config.settings import effective
 from reap.settings.encoders import HANDLERS, Unencodable
@@ -251,6 +253,54 @@ def test_arrangement_for_the_dmg_in_retro_is_its_one_arrangement_with_a_note():
     assert note == "Pocket DMG has one arrangement, xbox; device.controller_mode: retro doesn't apply"
 
 
+NONE_COSTS = "fakeapp: under hotkeys.modifier: none, a hotkey's button does nothing else in fakeapp"
+
+
+def one_button(modifier, format="flycast_mapping", layout="xbox", **hotkeys):
+    """A made-up app that takes chords, its Menu (west) and Exit (start) hotkeys and two face buttons in one file."""
+    binds = Binds("pad", "flycast_binding", {"south": ["a"], "west": ["x"]})
+    routes = {f"hotkeys.{name}": Route("file", file="pad", key=(name,), encoder="flycast_binding") for name in ("menu", "exit")}
+    mapping = Mapping("fakeapp", None, routes, binds=binds, unbound="", chords=Chords(True, "v1"))
+    place = Place("file", format=format, keys_from="own", at=(Alternative("app_external", "pad.cfg"),))
+    stored = StoredScan("fakeapp", Source("r", "v1", "c"), Facts(Build("org.example", None, 34), "v1", {"pad": place}, None, ()))
+    values = eff(**{"hotkeys.modifier": modifier, "controls.layout": layout, **{f"hotkeys.{name}": slot for name, slot in hotkeys.items()}})
+    got = app_wanted("fakeapp", mapping, stored, settings, values, RP5.arrangements["xbox"])
+    return [(c.key[0], c.value) for c in got if isinstance(c, KeyChange)], [note for note in notes(got) if "no key" not in note]
+
+
+def test_an_input_that_can_have_one_action_goes_to_the_first_that_wants_it():
+    chords = [("menu", "109,99"), ("exit", "109,108")]
+    assert one_button("select") == ([*chords, ("a", "96"), ("x", "99")], [])
+    alone = [("menu", "99"), ("exit", "108")]
+    assert one_button("none") == ([*alone, ("a", "96"), ("x", "")], ["fakeapp bind west: hotkeys.menu has that button", NONE_COSTS])
+    assert one_button("none", layout="nintendo") == ([*alone, ("a", "97"), ("x", "100")], [NONE_COSTS])  # west's button moved
+    assert one_button("none", format="ini") == ([*alone, ("a", "96"), ("x", "99")], [])  # there, both may fire
+    assert one_button("select", exit="west") == ([chords[0], ("exit", ""), ("a", "96"), ("x", "99")], ["fakeapp hotkeys.exit: hotkeys.menu has that button"])
+    assert one_button("none", menu="none", exit="none") == ([("menu", ""), ("exit", ""), ("a", "96"), ("x", "99")], [])
+
+
+def test_a_chord_of_the_modifier_with_itself_is_a_note():  # the app would take it for the modifier alone
+    assert one_button("start") == ([("menu", "108,99"), ("exit", ""), ("a", "96"), ("x", "99")], ["fakeapp hotkeys.exit: start is the hotkey modifier itself"])
+
+
+@pytest.mark.parametrize(
+    ("app", "written"),
+    [
+        ("ppsspp", [""]),  # it was given 10-108:10-108; unbound, so an earlier run's Exit doesn't stay
+        ("watermelonds", []),  # by hand: the instruction said start + start, and there is none now
+        ("armsx2", []),
+    ],
+)
+def test_an_app_that_takes_chords_leaves_out_a_hotkey_on_the_modifiers_own_button(app, written):
+    def exits(modifier):
+        got = wanted(app, eff(**{"hotkeys.modifier": modifier}), RP5.arrangements["xbox"])
+        own = [item for item in got if not isinstance(item, Note) and item.label == "hotkeys.exit"]
+        return [item.value for item in own if isinstance(item, KeyChange)], len(own), [n for n in notes(got) if "hotkeys.exit" in n]
+
+    assert exits("start") == (written, len(written), [f"{app} hotkeys.exit: start is the hotkey modifier itself"])
+    assert exits("select")[1:] == (1, [])
+
+
 def test_arrangement_for_takes_the_mode_where_the_model_has_it():
     assert arrangement_for(NOVA, "retro") == (NOVA.arrangements["retro"], None)
     assert arrangement_for(DMG, "xbox") == (DMG.arrangements["xbox"], None)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_settings_encoders.py tests/test_settings_places.py tests/test_settings_wanted.py`
Expected: an error while collecting `test_settings_places.py`: `cannot import name 'named_after_pad'`.

- [ ] **Step 3: Write the code, and the docs with it**

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index 4e20252..8d2991f 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -106,9 +106,9 @@ pack release ──────fetch──────────────
 | `obtainium/link.py` | the pack as one deep link, and sending it from a staged script | [obtainium.md](topics/obtainium.md#import) |
 | `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
 | `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
-| `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
-| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM folder its systems' own; `join_and`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it); `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
+| `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `device_name`, `ppsspp_binding`, `dolphin_expression`, `flycast_binding`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
+| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the device key and the bind slots, swapped by `SWAP` for `controls.layout: nintendo`, each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s and `Note`s; a `by_hand` block's one instruction per setting, its ROM folder its systems' own; `join_and`, a list in words; `arrangement_for`, the arrangement the binds use; `absolute`, a `folders.*` value on the device; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
+| `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `volume_of`, `is_volume_root` | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
 | `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there; `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file created, then read back and compared with the bytes pushed; `FileWork`, one file's work, `AppWork`, one app's, which the step, `scoped` and `moving` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`); `_refusals`, the folders never moved from, since another place of any app uses them, one of your folders (`_yours`) is in them, or they are in or around a ROM folder (`_rom_roots`, `_roms_in`); `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 92c1e24..2870ffb 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -398,13 +398,17 @@ The vocabularies are closed in `reap.appdata`, as the stored scan's are:
   model, as a number; a position that sends only an axis there gets a note naming
   `reap-scan models probe --slots`), `device_name` (the pad's name on this model), `ppsspp_binding`
   (PPSSPP's `binding` form: `10-<keycode>` for the first pad, or `10-<4000 + axis*2, +1 if negative>` for an
-  axis direction; a hotkey with a modifier is the two joined by `:`) and `dolphin_expression` (Dolphin's bind
+  axis direction; a hotkey with a modifier is the two joined by `:`), `dolphin_expression` (Dolphin's bind
   expression, the control's name between backticks: `` `Button A` `` for a keycode, by Dolphin's own name for it, or
-  `` `Axis 17+` `` for an axis direction; a keycode reap has no name for gets a note).
+  `` `Axis 17+` `` for an axis direction; a keycode reap has no name for gets a note) and `flycast_binding`
+  (Flycast's inputs: a keycode, `99`, or an axis direction, `18+`; a hotkey with a modifier is the two joined by `,`.
+  Flycast turns the hat axes, 15 and 16, into the d-pad's keycodes, so for a d-pad on those it's the keycode).
   - **A slot that sends both a key and an axis,** as the Nova's and the Pocket DMG's triggers do: `dolphin_expression`
-    writes the axis, since a key can't say how far a trigger is pressed; `keycode` and `ppsspp_binding` write the key.
-  - **A button set to `none`:** `keycode`, `ppsspp_binding` and `dolphin_expression` write the line's `values` entry
-    for `none` where it has one, else the mapping's `unbound`.
+    writes the axis, since a key can't say how far a trigger is pressed, and so does `flycast_binding`, since Flycast
+    takes the two for two inputs and a chord on the key fails when the axis comes first; `keycode` and
+    `ppsspp_binding` write the key.
+  - **A button set to `none`:** `keycode`, `ppsspp_binding`, `dolphin_expression` and `flycast_binding` write the
+    line's `values` entry for `none` where it has one, else the mapping's `unbound`.
   - **A two-button chord:** an encoder that writes one button (`text`, `keycode`, `device_name`,
     `dolphin_expression`) refuses it with a note rather than writing the button alone.
 
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index dc891c9..00262ca 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -186,7 +186,8 @@ lasts only until the app next saves: reap writes it like any other key, and `pla
   through `uiautomator dump`, where the actions name what to look for. A setting reap can't see afterwards
   is reported as unverified.
 - **by hand:** reap tells you the value and where it is in the app, as `<setting>: <where> = <value>`
-  (for a hotkey on an app that takes chords, `<modifier> + <button>`), and records that it did.
+  (for a hotkey on an app that takes chords, `<modifier> + <button>`; on the modifier's own button, [a
+  note](#hotkeys) instead), and records that it did.
 - **every setting by hand:** an app whose mapping says `by_hand` (DuckStation, NetherSX2: no public source, no
   stored scan yet) gets no file read and no build check; `plan` lists each setting's value once, as
   `<setting> = <value>, <where>`, and records it as for a by-hand route. Its `folders.roms` names its systems' own
@@ -396,6 +397,15 @@ scan says whether it has a hotkey modifier, and its mapping whether it takes two
   an axis, where the encoder needs a keycode, or a model with no controller facts) gets one note, `<app>:
   <why>; its hotkeys aren't written without the modifier`, and none of the app's hotkeys are written: each
   action would fire on its button alone.
+- A hotkey on the modifier's own button, in an app that takes chords, is left out, with a note, `<app> <setting>:
+  <button> is the hotkey modifier itself`: a chord needs two buttons, and Flycast, for one, takes a button with itself
+  for that button alone.
+- **An app that gives an input one action,** as Flycast does, drops one of two that want the same input when it next
+  saves. The first in the mapping's order gets it, a hotkey before a bind, and the other is left out, with a note,
+  `<app> <setting>: <the first> has that button` (`<app> bind <slot>: …` for a bind). Under `hotkeys.modifier: none` that takes each
+  hotkey's button from the game, which one more note says.
+- A hotkey or a bind left out this way is unbound, as one set to `none` is: left as it was, a bind from an earlier run,
+  or one the app starts with, would still work.
 - A hotkey set to `none` is written as the app's own word for a button bound to nothing, the mapping's
   `unbound` ([scanning.md](scanning.md#appyaml-the-mapping)): `nul` for RetroArch. It's written like any other
   value, so a button bound on an earlier run is unbound, and the next `plan` reads it back and lists nothing.
@@ -445,6 +455,9 @@ How the step writes them:
   Dolphin's `Device`. reap writes it with the binds: the pad's name in the arrangement the mode sets, in the form the
   app has around it (`Android/1/Xbox Wireless Controller`). The app ignores every bind without that key, so where reap
   can't write it, it writes no bind, with a note.
+- **An app that keeps a file for each pad,** as Flycast does, has the pad's name in the file's path instead. On a model
+  with no controller facts, or a pad whose name holds a character no file name should, reap can't tell which file it is,
+  and says so in a note.
 
 A wrong full binding can leave an app with no input at all (Dolphin, for example, ties its binds to a
 device name), so `plan` lists every bind before `apply` writes it.
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 791f329..e009ce2 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -63,6 +63,7 @@ from reap.appdata.scan import (
     KINDS,
     LAYERINGS,
     MOVED_BY,
+    ONE_ACTION_FORMATS,
     PURPOSES,
     SCOPES,
     TAKES,
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index ed084fb..b518a0b 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -21,7 +21,7 @@ from reap.appdata.settings import Setting
 from reap.errors import ConfigError
 
 ROUTES = ("file", "import", "automation", "by_hand")
-ENCODERS = ("text", "keycode", "device_name", "ppsspp_binding", "dolphin_expression")
+ENCODERS = ("text", "keycode", "device_name", "ppsspp_binding", "dolphin_expression", "flycast_binding")
 FIRST_RUN = ("nothing", "tap", "pick")
 
 
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index 0bf6b45..36c207a 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -630,6 +630,7 @@ def find_key(facts: Facts, file: str, key: tuple[str, ...]) -> Key | None:
 _HEX = re.compile(r"^(0x)?[0-9A-Fa-f]+$")
 # reap's handler keeps one key per line in each
 _LINE_FORMATS = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml", "flycast_mapping")
+ONE_ACTION_FORMATS = ("flycast_mapping",)  # a file whose app gives an input one action: of two binds on it, one goes
 
 
 def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | None:
diff --git a/src/reap/settings/encoders.py b/src/reap/settings/encoders.py
index 6e34f20..22bcb79 100644
--- a/src/reap/settings/encoders.py
+++ b/src/reap/settings/encoders.py
@@ -18,6 +18,9 @@ DOLPHIN_KEYS = {
     96: "Button A", 97: "Button B", 99: "Button X", 100: "Button Y", 102: "Button L1", 103: "Button R1",
     104: "Button L2", 105: "Button R2", 106: "Button L3", 107: "Button R3", 108: "Start", 109: "Select",
 }
+# The keycodes Flycast turns the hat axes into before its binds see them, so a bind on the axis itself never fires:
+# onGenericMotionEvent in BaseGLActivity.java, at Flycast v2.7.
+FLYCAST_HATS = {(15, "-"): 21, (15, "+"): 22, (16, "-"): 19, (16, "+"): 20}
 
 _Values = tuple[tuple[str, str], ...] | None
 
@@ -55,7 +58,8 @@ def _signal(arrangement: Arrangement | None, slot: str) -> Signal:
 
 def _axis_first(arrangement: Arrangement | None, slot: str) -> Signal:
     """What `slot` sends, as its axis alone where it sends both a key and an axis (the Nova's and the Pocket DMG's
-    triggers): for an app that reads how far a trigger is pressed, which a key can't say."""
+    triggers): for an app that reads how far a trigger is pressed, which a key can't say, or that takes the two for two
+    inputs, so a chord on the key fails when the axis comes first."""
     signal = _signal(arrangement, slot)
     return replace(signal, key=None) if signal.axis is not None else signal
 
@@ -121,6 +125,25 @@ def _dolphin_expression(
     return f"`{DOLPHIN_KEYS[signal.key]}`"
 
 
+def _flycast_input(arrangement: Arrangement | None, slot: str) -> str:
+    """One slot as an input of Flycast's: a keycode, or an axis and the way it moves, `18+`."""
+    signal = _axis_first(arrangement, slot)
+    if signal.axis is None:
+        return str(signal.key)
+    hat = FLYCAST_HATS.get((signal.axis, signal.sign))
+    return str(hat) if hat is not None else f"{signal.axis}{signal.sign}"
+
+
+def _flycast_binding(
+    value: Any, *, values: _Values, unbound: str | None, arrangement: Arrangement | None, chord: str | None
+) -> str:
+    """One slot, or the modifier and the slot in the order they're pressed, `109,99`."""
+    if value == "none":
+        return _unbound(values, unbound)
+    held = f"{_flycast_input(arrangement, chord)}," if chord is not None else ""
+    return held + _flycast_input(arrangement, value)
+
+
 def _device_name(value: Any, *, arrangement: Arrangement | None, chord: str | None, **_: Any) -> str:
     _one_button("device_name", chord)
     if arrangement is None:
@@ -134,6 +157,7 @@ HANDLERS: dict[str, Callable[..., str]] = {
     "device_name": _device_name,
     "ppsspp_binding": _ppsspp_binding,
     "dolphin_expression": _dolphin_expression,
+    "flycast_binding": _flycast_binding,
 }
 
 
diff --git a/src/reap/settings/places.py b/src/reap/settings/places.py
index ed5c7bc..fcd26c0 100644
--- a/src/reap/settings/places.py
+++ b/src/reap/settings/places.py
@@ -31,12 +31,15 @@ _VOLUME_ROOT = r"(?:/storage/emulated/0|/sdcard|/storage/[0-9A-F]{4}-[0-9A-F]{4}
 # Android/data and Android/obb folders with everything under them (to confirm on a device in phase 6)
 _PICKER_REFUSES = re.compile(_VOLUME_ROOT + r"(?:/Download|/Android/(?:data|obb)(?:/.*)?)?")
 
+_CONTROLLER = "{controller}"  # in an unscoped file's path: the pad's name
+_NOT_IN_A_NAME = re.compile(r'[/\\:?*|"<>]')  # an app puts another character for one of these in a file's name, its own
+
 SYSTEM_PURPOSES = ("bios", "firmware")  # system files: never moved; placing them is a later revision (design decision 9)
 DATA_FOLDER = "data_folder"  # the label a data place's move is listed and recorded under
 
 __all__ = [  # absolute and join_and: reap.settings.wanted's
     "DATA_FOLDER", "PRIMARY", "SYSTEM_PURPOSES", "AppContext", "FolderMove", "Located", "absolute", "data_place",
-    "is_volume_root", "join_and", "locate", "move", "switched_off", "system_files", "volume_of", "within",
+    "is_volume_root", "join_and", "locate", "move", "named_after_pad", "switched_off", "system_files", "volume_of", "within",
 ]
 
 
@@ -61,8 +64,8 @@ class FolderMove:
 class Located:
     """Where a place is now: its `path` (None when reap can't tell) and `volume`, and `how` reap knows: `at` (its
     default here), `key` (a key's value, or a picked URI kept in a key), `grant` (Android's grant table), `marker` (its
-    marker in one folder reap knows about), `both` (its marker in two or more), `unknown`, or `private` (the app's own
-    storage, which adb can't reach). `note` is what `plan` says about it. `looked` holds the folders the marker search
+    marker in one folder reap knows about), `both` (its marker in two or more), `unknown`, `private` (the app's own
+    storage, which adb can't reach) or `unnamed` (a file named after the pad, whose name reap can't use). `note` is what `plan` says about it. `looked` holds the folders the marker search
     looked in, and `found` the folders it found the marker in for `both`, for this place or the place it's inside, so
     a place reap can't find can say where it looked or what it found. `scoped` names which of a scoped place's files
     it is."""
@@ -83,7 +86,8 @@ class AppContext:
     absolute; `data_folder` is the app's, absolute, when you set one. `read_key(file, key)` is the key's value in the
     file as reap read it, None when the file can't be read or lacks the key. `grants` are the folders Android's grant
     table holds for the app's uid; `exists` asks the device whether a path is there; `last_found` maps a place to the
-    folder where reap last found its marker (`state.json`)."""
+    folder where reap last found its marker (`state.json`). `controller` is the pad's name in the arrangement the binds
+    use, for a file named after it; None for a model with no controller facts."""
 
     app: str
     package: str
@@ -96,6 +100,7 @@ class AppContext:
     grants: list[str]
     exists: Callable[[str], bool]
     last_found: dict[str, str]
+    controller: str | None = None
 
 
 def volume_of(path: str) -> str:
@@ -150,9 +155,30 @@ def _under(base: str, path: str | None) -> str:
     return f"{base}/{path}" if path else base
 
 
-def _path(alternative: Alternative, scoped: Scoped | None) -> str | None:
-    """An alternative's path, with a scoped place's placeholders filled for one of its files."""
-    return scoped.fill(alternative.path) if scoped is not None and alternative.path else alternative.path
+def _path(ctx: AppContext, alternative: Alternative, scoped: Scoped | None) -> str | None:
+    """An alternative's path, with a scoped place's placeholders filled for one of its files, or the pad's name in an
+    unscoped one's."""
+    path = alternative.path
+    if path and scoped is not None:
+        return scoped.fill(path)
+    return path.replace(_CONTROLLER, ctx.controller) if path and ctx.controller is not None else path
+
+
+def named_after_pad(place: Place) -> bool:
+    """An unscoped file with the pad's name in its path (Flycast's `mappings/Android_{controller}.cfg`). The app makes
+    one as it first hears from the pad, not at its first start."""
+    return place.scope is None and any(_CONTROLLER in (alternative.path or "") for alternative in place.at)
+
+
+def _unnamed(ctx: AppContext, name: str, place: Place) -> str | None:
+    """Why reap can't name a file named after the pad, or None when it can or the file isn't."""
+    if not named_after_pad(place):
+        return None
+    if ctx.controller is None:
+        return f"{ctx.app}: {name} is named after the pad, and there are no controller facts for this model"
+    if _NOT_IN_A_NAME.search(ctx.controller):
+        return f"{ctx.app}: {name} is named after the pad, and {ctx.controller!r} isn't a file name"
+    return None
 
 
 def _under_data(ctx: AppContext, value: str, seen: frozenset[str]) -> str | None:
@@ -298,7 +324,7 @@ def _candidates(ctx: AppContext, name: str, place: Place, seen: frozenset[str],
     for alternative in place.at:
         if _holds(ctx, alternative) or _unknowable(ctx, alternative):
             base, _ = _base(ctx, alternative.base, seen)
-            folders.append(_under(base, _path(alternative, scoped)) if base is not None else None)
+            folders.append(_under(base, _path(ctx, alternative, scoped)) if base is not None else None)
     folders += [_base(ctx, m.to, seen)[0] for m in place.moved_by if m.by == "first_run" and m.to is not None]
     folders.append(ctx.last_found.get(name))
     return list(dict.fromkeys(folder for folder in folders if folder is not None))
@@ -354,6 +380,9 @@ def locate(
 
 def _locate(ctx: AppContext, name: str, _seen: frozenset[str], scoped: Scoped | None) -> Located:
     place = ctx.facts.places[name]
+    unnamed = _unnamed(ctx, name, place)
+    if unnamed is not None:
+        return Located(name, None, "primary", "unnamed", unnamed)
     seen = _seen | {name}
     for mover in place.moved_by:
         got = _read(ctx, place, mover, seen)
@@ -366,7 +395,7 @@ def _locate(ctx: AppContext, name: str, _seen: frozenset[str], scoped: Scoped |
             return Located(name, None, "primary", "private")
         base, inner = _base(ctx, alternative.base, seen)
         if base is not None:
-            path = _under(base, _path(alternative, scoped))
+            path = _under(base, _path(ctx, alternative, scoped))
             return Located(name, path, volume_of(path), "at")
     if _searches(ctx, place):
         return _search(ctx, name, place, seen, inner, scoped)
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index b2e9cd3..91428e9 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -6,10 +6,12 @@ controller facts in the arrangement device.controller_mode sets. Folders reach a
 from __future__ import annotations
 
 import re
-from dataclasses import dataclass
+from dataclasses import dataclass, replace
 from typing import Any, Iterator
 
-from reap.appdata import Arrangement, ByHand, Command, Controller, Facts, Mapping, Route, Setting, StoredScan, text
+from reap.appdata import (
+    ONE_ACTION_FORMATS, Arrangement, ByHand, Command, Controller, Facts, Mapping, Route, Setting, StoredScan, text,
+)
 from reap.settings.encoders import Unencodable, encode
 
 SWAP = {"south": "east", "east": "south", "west": "north", "north": "west"}  # controls.layout: nintendo, on binds
@@ -229,6 +231,31 @@ def _binds(app: str, mapping: Mapping, effective: _Effective, arrangement: Arran
     return got
 
 
+def _one_action_each(
+    app: str, mapping: Mapping, stored: StoredScan | None, items: list[KeyChange | Instruction | Note], modifier: str
+) -> list[KeyChange | Instruction | Note]:
+    """`items`, where the app gives an input one action (ONE_ACTION_FORMATS): the first that wants an input in such a
+    file gets it, a hotkey before a bind, and each other one is unbound, with a note. Were both written, the app would
+    drop one as it next saves, and a later plan would list it again; were the other left as it was, an earlier bind of
+    its would stay. Without a modifier a hotkey takes its button from the game, which one note says."""
+    places = stored.facts.places if stored is not None else {}
+    files = {name for name, place in places.items() if place.format in ONE_ACTION_FORMATS}
+    has: dict[tuple[str, str], str] = {}  # (file, input): what has it
+    got: list[KeyChange | Instruction | Note] = []
+    for item in items:
+        if isinstance(item, KeyChange) and item.file in files and item.value:
+            first = has.setdefault((item.file, item.value), item.label)
+            if first != item.label:
+                got.append(Note(f"{app} {item.label}: {first} has that button"))
+                if mapping.unbound is None:
+                    continue
+                item = replace(item, value=mapping.unbound)
+        got.append(item)
+    if modifier == "none" and any(_is_action(label) for label in has.values()):
+        got.append(Note(f"{app}: under hotkeys.modifier: none, a hotkey's button does nothing else in {app}"))
+    return got
+
+
 def app_wanted(
     app: str,
     mapping: Mapping,
@@ -265,10 +292,15 @@ def app_wanted(
                 cant_hold = True
             continue
         chord = mod if _is_action(name) and shape == "chords" and mod != "none" else None
+        if chord is not None and text(effective[name][0]) == chord:  # no chord: an app may read it as the button alone
+            got.append(Note(f"{app} {name}: {chord} is the hotkey modifier itself"))
+            if route.route == "file":  # unbound, or what an earlier run or the app itself bound would stay
+                got.append(_route(app, name, route, "none", mapping, arrangement, None))
+            continue
         got.append(_route(app, name, route, effective[name][0], mapping, arrangement, chord))
     got += _no_key_notes(app, mapping, settings, shape)
     got += _binds(app, mapping, effective, arrangement)
-    return got
+    return _one_action_each(app, mapping, stored, got, mod)
 
 
 def rescope(
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest -q tests/test_settings_encoders.py tests/test_settings_places.py tests/test_settings_wanted.py tests/test_docs_terms.py tests/test_architecture.py`
Expected: 103 passed.

- [ ] **Step 5: Commit**

```bash
git add src tests docs && git commit -m "flycast_binding, a file named after the pad, and one action for an input where the app takes one"
```

### Task 3: the scanner's pad file and its 46 actions

**Files:**
- Modify: `src/reap/scan/apps/flycast.py`, `docs/topics/scanning.md` (Places)
- Generate: `src/reap/data/apps/flycast.scan.json`
- Test: `tests/flycast_tree.py`, `tests/test_scan_flycast.py`

**Interfaces:**
- Consumes: the `flycast_mapping` format name from Task 1.
- Produces: `flycast.PAD_LINES`, the lines the file rests on, as `(file, a function's start or None, lines)`; the place `pad_map` (`flycast.PAD`) and its keys, one-name paths of type `binding`: the 38 of `button_list` and the 8 of `axis_list` Flycast writes.

- [ ] **Step 1: Write the failing tests**

```diff
diff --git a/tests/flycast_tree.py b/tests/flycast_tree.py
index 9411752..3ed7e1f 100644
--- a/tests/flycast_tree.py
+++ b/tests/flycast_tree.py
@@ -441,6 +441,7 @@ void gui_settings_general()
     		T("Folder where VMU (.bin) saves are stored"));
     manageSinglePath(T("Game Save Folder"), T("Select the game save folder"), config::SavePath,
     		T("Folder for game save data (e.g. arcade NVRAM)"));
+    managePathList(T("Controller Mapping Folders"), T("Select a controller mapping folder"), config::MappingsPath.get(),
 #endif
 }
 """
@@ -478,6 +479,100 @@ GAMEPAD = """\
 std::string GamepadDevice::make_mapping_filename(bool instance, int system, bool perGame /* = false */)
 {
 	std::string mapping_file = api_name() + "_" + name();
+	if (instance)
+		mapping_file += "-" + _unique_id;
+	if (perGame && !settings.content.gameId.empty())
+		mapping_file += "_" + settings.content.gameId;
+	if (system != DC_PLATFORM_DREAMCAST)
+		mapping_file += "_arcade";
+"""  + "".join(f"\tstd::replace(mapping_file.begin(), mapping_file.end(), '{char}', '-');\n" for char in ("/", "\\\\", ":", "?", "*", "|", '"', "<", ">")) + """\
+	mapping_file += ".cfg";
+
+	return mapping_file;
+}
+"""
+
+MAPPING_H = """\
+	static constexpr const int CURRENT_FILE_VERSION = 4;
+	int version = CURRENT_FILE_VERSION;
+"""
+
+MAPPING_CPP = """\
+static struct
+{
+	DreamcastKey id;
+	std::string section;
+	std::string option;
+}
+button_list[] =
+{
+	{ DC_BTN_A, "dreamcast", "btn_a" },
+	{ EMU_BTN_MENU, "emulator", "btn_menu" },
+	{ DC_AXIS_LT, "compat", "btn_trigger_left" },
+};
+
+static struct
+{
+	DreamcastKey id;
+	std::string section_inverted;
+}
+axis_list[] =
+{
+	// v3
+	{ DC_AXIS2_LEFT, "", "axis2_left", "", "" },
+	{ DC_AXIS_LT, "dreamcast", "axis_trigger_left",  "compat", "axis_trigger_left_inverted" },
+
+	// legacy (v2)
+	{ DC_AXIS2_LEFT, "dreamcast", "axis_right_x", "compat", "axis_right_x_inverted" },
+	{ DC_BTN_A, "compat", "axis_btn_a", "compat", "axis_btn_a_inverted" },
+};
+
+const char* InputMapping::InputDef::get_suffix() const
+{
+		return "+";
+		return "-";
+}
+
+std::string InputMapping::InputDef::to_str() const
+{
+	return std::to_string(code) + std::string(get_suffix());
+}
+
+void InputMapping::load(hostfs::File* fp)
+{
+	int bindIndex = 0;
+		std::string s = mf.get("digital", "bind" + std::to_string(bindIndex++), "");
+		if (key[key.size() - 1] >= '1' && key[key.size() - 1] <= '3')
+		std::string s = mf.get("analog", "bind" + std::to_string(bindIndex++), "");
+		bool positive = s[colon - 1] == '+';
+	if (version >= 4)
+			std::string s = mf.get("combo", "bind" + std::to_string(bindIndex++), "");
+			for (const std::string& inputStr : strSplit(codeStr, ','))
+			set_button(port, id, ButtonCombo{inputs, sequential});
+}
+
+bool InputMapping::set_button(u32 port, DreamcastKey id, const InputMapping::ButtonCombo& combo)
+{
+		if (combo.intersects(iter->first))
+}
+
+std::shared_ptr<InputMapping> InputMapping::LoadMapping(const std::string& name)
+{
+		path = get_readonly_config_path(std::string("mappings/") + name);
+}
+
+bool InputMapping::save(const std::string& name)
+{
+		path = get_writable_config_path(std::string("mappings/") + name);
+	int bindIndex = 0;
+				option = keyName + std::to_string(port);
+			mf.set("digital", "bind" + std::to_string(bindIndex), pair.first.inputs.begin()->to_str() + ":" + option);
+			mf.set("analog", "bind" + std::to_string(bindIndex),
+				std::to_string(pair.first.first) + (pair.first.second ? "+" : "-") + ":" + option);
+					codes += ",";
+				codes += inputDef.to_str();
+				"combo",
+				codes + ":" + option + ":" + std::to_string(pair.first.sequential ? 1 : 0));
 }
 """
 
@@ -512,6 +607,17 @@ public abstract class BaseGLActivity extends Activity {
         return dir.getAbsolutePath();
     }
 }
+
+    public boolean onGenericMotionEvent(MotionEvent event) {
+                if (range.getAxis() == MotionEvent.AXIS_HAT_X) {
+                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_LEFT, true);
+                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_RIGHT, true);
+                }
+                else if (range.getAxis() == MotionEvent.AXIS_HAT_Y) {
+                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_UP, true);
+                        rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_DOWN, true);
+                }
+    }
 """
 
 APPLICATION = """\
@@ -554,6 +660,10 @@ ANDROID_CPP = """\
 """
 
 ANDROID_PAD = """\
+		: GamepadDevice(maple_port, "Android"), android_id(id),
+	{
+		_name = name;
+	}
 	if (Arcade)
 	{
 		set_button(DC_BTN_A, AKEYCODE_BUTTON_A);
@@ -614,6 +724,8 @@ FILES = {
     flycast.GUI_H: GUI_H,
     flycast.NULLDC: NULLDC,
     flycast.GAMEPAD: GAMEPAD,
+    flycast.MAPPING_CPP: MAPPING_CPP,
+    flycast.MAPPING_H: MAPPING_H,
     flycast.CONFIG_JAVA: CONFIG_JAVA,
     flycast.ACTIVITY: ACTIVITY,
     flycast.APPLICATION: APPLICATION,
diff --git a/tests/test_scan_flycast.py b/tests/test_scan_flycast.py
index 6c413d1..c75de47 100644
--- a/tests/test_scan_flycast.py
+++ b/tests/test_scan_flycast.py
@@ -14,7 +14,7 @@ from tests.flycast_tree import FILES, edit, line_of, tree
 from tests.test_settings_step import STORAGE, TREE, bench, install, nova_device, planned
 from tests.test_settings_wanted import eff, notes, wanted
 
-CFG = flycast.CFG
+CFG, PAD = flycast.CFG, flycast.PAD
 PREFS = "com.flycast.emulator_preferences.xml"
 HOME = (Alternative("data", "data"),)
 
@@ -193,6 +193,53 @@ def test_saves_move_by_a_key_and_states_dont():
         flycast.scan(tree(**gone))
 
 
+def test_a_pads_file_and_the_actions_flycast_writes_in_it():
+    scan = flycast.scan(tree())
+    assert scan.facts.places[PAD] == Place(
+        "file", format="flycast_mapping", keys_from="own", keeps_foreign=False, at=(Alternative("data", "mappings/Android_{controller}.cfg"),),
+    )
+    # axis_trigger_left, axis_right_x and axis_btn_a are later names of inputs that have one: Flycast never writes them
+    assert {key: (k.type, k.default) for key, k in keys_of(scan, PAD).items()} == {
+        ("btn_a",): ("binding", None), ("btn_menu",): ("binding", None), ("btn_trigger_left",): ("binding", None), ("axis2_left",): ("binding", None),
+    }
+
+
+@pytest.mark.parametrize(
+    ("path", "old", "new", "message"),
+    [
+        (flycast.MAPPING_CPP, '"btn_menu" },', '"btn_menu", true },', None),
+        (flycast.MAPPING_CPP, '{ EMU_BTN_MENU, "emulator", "btn_menu" }', '{ EMU_BTN_MENU, SECTION, "btn_menu" }', r"mapping\.cpp:7: a row of button_list isn't an input, a section and a name"),
+        (flycast.MAPPING_CPP, '"btn_a" },', '"btn_a" }, { DC_BTN_C, "dreamcast", "btn_c" },', r"mapping\.cpp:7: a row of button_list isn't"),
+        (flycast.MAPPING_CPP, '\t{ EMU_BTN_MENU, "emulator", "btn_menu" },', '/*\n\t{ EMU_BTN_MENU, "emulator", "btn_menu" },\n*/', r"mapping\.cpp:7: a row of button_list isn't"),
+        (flycast.MAPPING_CPP, '{ DC_AXIS2_LEFT, "", "axis2_left"', '{ DC_AXIS2_LEFT, "", AXIS2_LEFT', r"mapping\.cpp:19: a row of axis_list isn't"),
+        # the row is hidden on Android; shown, its folder would be read before the home folder's
+        (flycast.SETTINGS_UI, 'managePathList(T("Controller Mapping Folders")', '#endif\n#if defined(__ANDROID__)\n    managePathList(T("Controller Mapping Folders")', r"settings_general\.cpp:\d+: shows the folder a pad's file is in"),
+        (flycast.NULLDC, "\t\tif (!config::open())", "\t\tconfig::MappingsPath.get().push_back(path);\n\t\tif (!config::open())", r"nullDC\.cpp:1: names MappingsPath"),
+        (flycast.GAMEPAD, '\tmapping_file += ".cfg";', '\tmapping_file += "_v5";\n\tmapping_file += ".cfg";', r"gamepad_device\.cpp: builds a pad's file name in 16 lines, not 15"),
+    ],
+)
+def test_a_pads_file_that_changed_is_a_scanner_problem(path, old, new, message):
+    if message is None:  # a longer row still says its input and its name
+        assert len(keys_of(flycast.scan(edit(path, old, new)), PAD)) == 4
+        return
+    with pytest.raises(ScanError, match=message):
+        flycast.scan(edit(path, old, new))
+
+
+def test_an_action_android_doesnt_have_is_no_key():
+    changed = edit(flycast.MAPPING_CPP, '\t{ EMU_BTN_MENU, "emulator", "btn_menu" },', '#ifndef __ANDROID__\n\t{ EMU_BTN_MENU, "emulator", "btn_menu" },\n#endif')
+    assert set(keys_of(flycast.scan(changed), PAD)) == {("btn_a",), ("btn_trigger_left",), ("axis2_left",)}
+
+
+@pytest.mark.parametrize(("path", "signature", "token"), [(path, signature, token) for path, signature, tokens in flycast.PAD_LINES for token in tokens])
+def test_every_line_a_pads_file_rests_on_is_needed(path, signature, token):
+    text = FILES[path]
+    at = text.index(token, text.index(signature) if signature else 0)  # some are in two functions: this one's
+    for gone in ("gone", f"// {token}"):
+        with pytest.raises(ScanError, match=re.escape(path)):
+            flycast.scan(tree(**{path: text[:at] + gone + text[at + len(token):]}))
+
+
 def test_build_version_and_input():
     scan = flycast.scan(tree())
     assert scan.facts.build == Build("com.flycast.emulator", None, 35)
@@ -245,7 +292,8 @@ def test_where_covers_every_fact():
     scan = flycast.scan(tree())
     expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
     assert set(scan.where) == expected
-    assert len(scan.facts.places) == 8
+    assert len(scan.facts.places) == 9
+    assert scan.where[key_item(PAD, ("btn_menu",))] == line_of(flycast.MAPPING_CPP, '"btn_menu"')
     assert scan.where[key_item(CFG, ("config", "aica.Volume"))] == line_of(OPTION_H, '"aica.Volume"')
     assert scan.where["input"] == line_of(flycast.ANDROID_PAD, "DC_BTN_X")  # the Dreamcast's map, not the arcade one
     assert scan.where[place_item("data")] == line_of(flycast.ACTIVITY, "getExternalFilesDir")
@@ -262,7 +310,6 @@ def test_where_covers_every_fact():
         (flycast.INI_H, "ss.precision(7);"),
         (flycast.INI_CPP, "set(curSection, entry, value);"),
         (flycast.STDCLASS, "return get_writable_data_path(settings.content.fileName);"),
-        (flycast.GAMEPAD, 'api_name() + "_" + name()'),
         (flycast.ANDROID_PAD, "set_button(DC_BTN_X, AKEYCODE_BUTTON_X);"),
         (flycast.NULLDC, "if (!config::open())"),
         (flycast.ANDROID_CPP, 'std::string data_path = path + "data/";'),
@@ -317,8 +364,8 @@ def test_newest_is_the_packs_pick_not_the_highest_tag(tmp_path):
 def test_the_shipped_facts():
     facts = Apps().stored("flycast").facts
     assert (facts.version, facts.build) == ("v2.7", Build("com.flycast.emulator", None, 35))
-    assert [sum(key.file == file for key in facts.keys) for file in (CFG, PREFS)] == [145, 1]
-    assert set(facts.places) == {"arcade_saves", "bios", "data", "roms", "states", "vmus", CFG, PREFS}
+    assert [sum(key.file == file for key in facts.keys) for file in (CFG, PREFS, PAD)] == [145, 1, 46]
+    assert set(facts.places) == {"arcade_saves", "bios", "data", "roms", "states", "vmus", CFG, PREFS, PAD}
     assert [entry.name for entry in facts.places["bios"].holds] == ["dc_boot.bin", "dc_bios.bin", "airlbios.zip", "awbios.zip", "f355bios.zip", "f355dlx.zip", "hod2bios.zip", "naomi.zip", "naomi2.zip", "segasp.zip"]
     assert not data_folder_moves(facts)  # so apps.flycast.data_folder is refused
 
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_flycast.py`
Expected: an error while collecting: `module 'reap.scan.apps.flycast' has no attribute 'MAPPING_CPP'`.

- [ ] **Step 3: Write the scanner's part, and the docs with it**

```diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 2870ffb..156de23 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -213,8 +213,8 @@ files. Such a place has:
 - a path that holds the scope's name: `{library_name}`; `{content_folder}`, the name of the folder a game
   is in; `{game}`, the game's file name without its extension, or `{game_id}`, an ID the app reads from
   the game; or `{system}`, a frontend's system name, which is also its folder under the ROM folder. A
-  `{controller}` folder, the pad's name, is added where the app sorts files by controller; nothing gives reap
-  that name. The settings step writes a scoped place only where it's a layered (`stack`) place of scope `core`
+  `{controller}` folder, the pad's name, is added where the app sorts files by controller; the settings step fills
+  it only in a file with no scope (below). The settings step writes a scoped place only where it's a layered (`stack`) place of scope `core`
   or `content_folder` that takes its keys from a file the mapping writes, or a frontend's `emulator` file
   ([writing.md](writing.md#es-de-and-retroarchs-cores)), so RetroArch's remaps (`first`, with keys of their
   own), its core options and every `game` place aren't written, whatever their paths hold;
@@ -384,6 +384,10 @@ per-core, per-folder and per-game overrides and PPSSPP's per-game files, take no
 file whose keys they take, and the settings step chooses the scoped file for a core's or a system's override
 ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)).
 
+**A file for each pad.** Flycast keeps a pad's hotkeys and binds in a file named after it. Such a place has no `scope`,
+and `{controller}` in its path, `mappings/Android_{controller}.cfg`: the settings step fills in the pad's name in the
+arrangement `device.controller_mode` sets ([The facts](#the-facts)), so it's one file on each device.
+
 The keys a mapping uses, which the scan's Broken check covers ([The app scan](#the-app-scan)), are every
 file route's key, every key of every bind slot, the device key, and the `emulator` block's key.
 
diff --git a/src/reap/scan/apps/flycast.py b/src/reap/scan/apps/flycast.py
index b613ea8..edd1f90 100644
--- a/src/reap/scan/apps/flycast.py
+++ b/src/reap/scan/apps/flycast.py
@@ -29,6 +29,7 @@ from reap.scan.tree import Tree
 SOURCE = "https://github.com/flyinghead/flycast.git"
 PACK_ID = "com.flycast.emulator"
 CFG = "emu.cfg"
+PAD = "pad_map"  # a pad's own file, named after it
 
 CFG_CPP = "core/cfg/cfg.cpp"
 INI_H = "core/cfg/ini.h"
@@ -45,6 +46,8 @@ GUI = "core/ui/gui.cpp"
 GUI_H = "core/ui/gui.h"
 NULLDC = "core/nullDC.cpp"
 GAMEPAD = "core/input/gamepad_device.cpp"
+MAPPING_CPP = "core/input/mapping.cpp"
+MAPPING_H = "core/input/mapping.h"
 STUDIO = "shell/android-studio/"
 JAVA = STUDIO + "flycast/src/main/java/com/flycast/emulator/"
 NATIVE = STUDIO + "flycast/src/main/jni/src/"
@@ -56,7 +59,7 @@ ANDROID_CPP = NATIVE + "Android.cpp"
 ANDROID_PAD = NATIVE + "android_gamepad.h"
 GRADLE = STUDIO + "flycast/build.gradle.kts"
 FILES = (
-    CFG_CPP, INI_H, INI_CPP, OSLIB, STDCLASS, NVMEM, EMULATOR_CPP, NAOMI_ROMS, NAOMI_CART, SETTINGS_UI, GUI, NULLDC, GAMEPAD,
+    CFG_CPP, INI_H, INI_CPP, OSLIB, STDCLASS, NVMEM, EMULATOR_CPP, NAOMI_ROMS, NAOMI_CART, SETTINGS_UI, GUI, NULLDC, GAMEPAD, MAPPING_CPP, MAPPING_H,
     CONFIG_JAVA, ACTIVITY, APPLICATION, STORAGE, ANDROID_CPP, ANDROID_PAD, GRADLE,
 )
 
@@ -76,9 +79,42 @@ _SECRET_LIKE = re.compile(r"(?i:token|pass|secret|login|auth|credential|cookie|a
 BEYOND = (
     "emu.cfg's per-game sections, [<game id>] with keys <section>.<name>: a game's value beats the global one",
     "emu.cfg's keys outside the options: [cheats], [input] maple_<pad>, [log], [vgamepad], the audio backends' sections, [naomi], [window], [record], HideCdromDrives, DCNetServer, vkPipelineCache",
-    "mappings/Android_<pad name>.cfg, the hotkeys and binds of each pad, with its per-game and _arcade variants",
+    "a pad's other files in mappings/: Android_<pad name>-<descriptor>.cfg, _<game id>.cfg and _arcade.cfg, each read in place of the pad's own",
 )
 
+PAD_NAME = "std::string GamepadDevice::make_mapping_filename("
+_PORT = "if (key[key.size() - 1] >= '1' && key[key.size() - 1] <= '3')"
+PAD_LINES = (  # (file, a function's start or None for the whole file, the lines it has to have)
+    (GAMEPAD, PAD_NAME, (
+        'std::string mapping_file = api_name() + "_" + name();', "if (instance)", "if (perGame && !settings.content.gameId.empty())",
+        "if (system != DC_PLATFORM_DREAMCAST)", 'mapping_file += ".cfg";',
+    )),
+    (ANDROID_PAD, None, ('GamepadDevice(maple_port, "Android")', "_name = name;")),
+    (MAPPING_H, None, ("CURRENT_FILE_VERSION = 4;",)),
+    (MAPPING_CPP, "std::shared_ptr<InputMapping> InputMapping::LoadMapping(", ('path = get_readonly_config_path(std::string("mappings/") + name);',)),
+    (MAPPING_CPP, "void InputMapping::load(hostfs::File* fp)", (
+        "int bindIndex = 0;", 'mf.get("digital", "bind" + std::to_string(bindIndex++), "");', _PORT,
+        'mf.get("analog", "bind" + std::to_string(bindIndex++), "");', "bool positive = s[colon - 1] == '+';",
+        "if (version >= 4)", "strSplit(codeStr, ',')", 'mf.get("combo", "bind" + std::to_string(bindIndex++), "");',
+        "set_button(port, id, ButtonCombo{inputs, sequential});",
+    )),
+    (MAPPING_CPP, "const char* InputMapping::InputDef::get_suffix() const", ('return "+";', 'return "-";')),
+    (MAPPING_CPP, "std::string InputMapping::InputDef::to_str() const", ("return std::to_string(code) + std::string(get_suffix());",)),
+    (MAPPING_CPP, "bool InputMapping::set_button(", ("if (combo.intersects(iter->first))",)),  # the later of two binds on an input wins
+    (MAPPING_CPP, "bool InputMapping::save(const std::string& name)", (
+        'path = get_writable_config_path(std::string("mappings/") + name);', "int bindIndex = 0;", "option = keyName + std::to_string(port);",
+        'mf.set("digital", "bind" + std::to_string(bindIndex), pair.first.inputs.begin()->to_str() + ":" + option);',
+        'mf.set("analog", "bind" + std::to_string(bindIndex),',
+        'std::to_string(pair.first.first) + (pair.first.second ? "+" : "-") + ":" + option);',
+        '"combo",', 'codes += ",";', "codes += inputDef.to_str();", 'codes + ":" + option + ":" + std::to_string(pair.first.sequential ? 1 : 0));',
+    )),
+    (ACTIVITY, None, (  # a hat axis reaches the binds as the d-pad's keycodes (FLYCAST_HATS)
+        "if (range.getAxis() == MotionEvent.AXIS_HAT_X) {", "else if (range.getAxis() == MotionEvent.AXIS_HAT_Y) {",
+        *(f"rc |= deviceManager.buttonEvent(event.getDeviceId(), KeyEvent.KEYCODE_DPAD_{way}, true);" for way in ("LEFT", "RIGHT", "UP", "DOWN")),
+    )),
+)
+MAPPINGS_PATH = frozenset({OPTION_CPP, OPTION_H, MAPPING_CPP, SETTINGS_UI})  # the files that name it; the last hides it on Android
+
 UNASKED = frozenset({"naomidev", "naomigd"})  # in the BIOS table, and asked for by no game
 
 SPEC = android.Spec(
@@ -97,6 +133,7 @@ SPEC = android.Spec(
 )
 LAYOUT = android.Layout(settings=STUDIO + "settings.gradle.kts")
 
+_ACTION = re.compile(r'^\s*\{ (\w+),\s*"\w*",\s*"(\w+)"')  # a row of button_list or axis_list: its input, a section, its name
 _SINGLE_FOLDER = re.compile(r"\bmanageSinglePath\(.*\bconfig::(\w+),")
 # A getter or a setter of any receiver, its name on the next line too; a resource (getString(R.string.x)) isn't one.
 _PREFERENCE_CALL = re.compile(r"\.(get|put)(?:String|Boolean|Int|Long|Float|StringSet)\(\s*(?!(?:\w+\.)*R\.\w+\.)([^,)]+)")
@@ -137,7 +174,7 @@ def scan(tree: Tree) -> Scan:
     _config_file(lines, places, where)
     _picked(lines, places, where)
     _saves_and_states(lines, options, places, where)
-    find(lines[GAMEPAD], 'std::string mapping_file = api_name() + "_" + name();', GAMEPAD, "a pad's file")
+    keys += _pad_map(lines, places, where)
     pad = find(lines[ANDROID_PAD], "set_button(DC_BTN_X, AKEYCODE_BUTTON_X);", ANDROID_PAD, "the Dreamcast's default map")
     where["input"] = f"{ANDROID_PAD}:{pad}"
     _native(tree, native)
@@ -237,15 +274,52 @@ def _home(lines: dict[str, list[str]], package: str, places: dict[str, Place], w
     return Key(prefs, (declared[0],), "path")
 
 
+def _pad_map(lines: dict[str, list[str]], places: dict[str, Place], where: dict[str, str]) -> list[Key]:
+    """The file Flycast keeps for one pad, and its keys: the action names Flycast writes there. It writes an action by the
+    first name it finds, in button_list and then in axis_list, so an action's later names aren't keys. PAD_LINES holds
+    the lines that say how the file is named, read and written, which reap's flycast_mapping handler and flycast_binding
+    encoder rest on."""
+    for file, signature, tokens in PAD_LINES:
+        context = "the d-pad's keys" if file == ACTIVITY else "a pad's file"
+        _need(_function(lines[file], signature, file) if signature else lines[file], tokens, file, context)
+    named = _function(lines[GAMEPAD], PAD_NAME, GAMEPAD)
+    count = sum(re.search(r"\bmapping_file\b", line) is not None for line in named)
+    if count != 15:  # the name, the four parts that may follow it, nine characters replaced, and the return
+        raise ScanError(f"{GAMEPAD}: builds a pad's file name in {count} lines, not 15")
+    for number, line in enumerate(compiled(lines[SETTINGS_UI], SETTINGS_UI, UI_DEFINED, UI_KNOWN), 1):
+        if "config::MappingsPath" in line:
+            raise ScanError(f"{SETTINGS_UI}:{number}: shows the folder a pad's file is in, so it may no longer be in the home folder")
+    places[PAD] = Place("file", format="flycast_mapping", keys_from="own", keeps_foreign=False, at=(Alternative("data", "mappings/Android_{controller}.cfg"),))
+    where[place_item(PAD)] = f"{GAMEPAD}:{find(lines[GAMEPAD], PAD_NAME, GAMEPAD, 'a pad file')}"
+    keys: list[Key] = []
+    seen: set[str] = set()
+    actions = compiled(lines[MAPPING_CPP], MAPPING_CPP, UI_DEFINED, UI_KNOWN)
+    for table in ("button_list[] =", "axis_list[] ="):
+        start = find(actions, table, MAPPING_CPP, "the actions")
+        end = next((n for n in range(start, len(actions)) if actions[n].startswith("};")), start)
+        rows = [(match, n) for n, line in enumerate(actions[start:end], start + 1) if (match := _ACTION.match(line))]
+        body = "\n".join(actions[start + 1 : end])
+        if not rows or len(rows) != body.count("{") or "/*" in body:
+            raise ScanError(f"{MAPPING_CPP}:{start}: a row of {table[:-4]} isn't an input, a section and a name, alone on its line")
+        for match, number in rows:
+            if match[1] not in seen:
+                seen.add(match[1])
+                keys.append(Key(PAD, (match[2],), "binding"))
+                where[key_item(PAD, (match[2],))] = f"{MAPPING_CPP}:{number}"
+    return keys
+
+
 def _native(tree: Tree, native: list[str]) -> None:
     """Every native file sets the home and data folders as often as SETTERS says, and only option.cpp defines an option, as
     far as one line shows either: a declaration split over two, or one through `auto`, isn't seen."""
     for path in native:
         found: list[int] = []
         for number, line in enumerate(tree.read(path).splitlines(), 1):
-            if not any(word in line for word in ("set_user_", "Option", "nboarding")):
+            if not any(word in line for word in ("set_user_", "Option", "nboarding", "MappingsPath")):
                 continue
             text = strip_comment(line)
+            if "MappingsPath" in text and path not in MAPPINGS_PATH:
+                raise ScanError(f"{path}:{number}: names MappingsPath, so a pad's file may no longer be in the home folder")
             found += [number] * len(_SETS_A_FOLDER.findall(text))
             defines = _DEFINES_AN_OPTION.search(text) or (path != OPTION_H and _OPTION_CLASS.search(text))
             if path != OPTION_CPP and defines:
```

- [ ] **Step 4: Run the tests; only the stored scan is missing**

Run: `uv run pytest -q tests/test_scan_flycast.py`
Expected: 1 failed, 123 passed: `test_the_shipped_facts`.

- [ ] **Step 5: Store the scan**

Run: `uv run reap-scan apps accept flycast`, then `git diff --stat src/reap/data/apps/flycast.scan.json`
Expected: `flycast: accepted v2.7 (5aa091f): 192 keys in 9 places`; the diff is 48 lines added and 1 removed: one place, 46 keys, and the old last key again with a comma after it. Any other change: stop.

- [ ] **Step 6: Run the tests, and check the scan reproduces**

Run: `uv run pytest -q tests/test_scan_flycast.py tests/test_docs_terms.py` and `uv run reap-scan apps scan flycast --reviewed`
Expected: 125 passed; `flycast v2.7: reproduces the stored scan`.

- [ ] **Step 7: Commit**

```bash
git add src tests docs && git commit -m "flycast scanner: the pad's file and its 46 actions"
```

### Task 4: the mapping writes the pad's file

**Files:**
- Modify: `src/reap/data/apps/flycast.yaml`, `src/reap/settings/step.py`
- Modify: `docs/topics/writing.md` (Files that don't exist yet), `docs/topics/scanning.md` (Starting facts), `docs/topics/devices.md` (checks 32 to 35, 38, 39), `tasks/backlog.md`
- Create: `tests/test_settings_flycast.py`
- Test: `tests/test_scan_flycast.py` (the by-hand test goes)

**Interfaces:**
- Consumes: everything above. `step._reads` gains the `arrangement` parameter.

- [ ] **Step 1: Write the failing tests**

```diff
diff --git a/tests/test_scan_flycast.py b/tests/test_scan_flycast.py
index c75de47..2e681e1 100644
--- a/tests/test_scan_flycast.py
+++ b/tests/test_scan_flycast.py
@@ -3,7 +3,7 @@ import re
 
 import pytest
 
-from reap.appdata import Alternative, Apps, BiosFile, Build, Input, Mover, Place, data_dir, data_folder_moves, key_item, load_controller, place_item
+from reap.appdata import Alternative, Apps, BiosFile, Build, Input, Mover, Place, data_folder_moves, key_item, place_item
 from reap.errors import ScanError
 from reap.net import Http
 from reap.pack.fetch import PACK_API
@@ -12,7 +12,6 @@ from reap.scan.apps.flycastoptions import OPTION_CPP, OPTION_H
 from tests.fakenet import FakeWeb
 from tests.flycast_tree import FILES, edit, line_of, tree
 from tests.test_settings_step import STORAGE, TREE, bench, install, nova_device, planned
-from tests.test_settings_wanted import eff, notes, wanted
 
 CFG, PAD = flycast.CFG, flycast.PAD
 PREFS = "com.flycast.emulator_preferences.xml"
@@ -370,21 +369,6 @@ def test_the_shipped_facts():
     assert not data_folder_moves(facts)  # so apps.flycast.data_folder is refused
 
 
-def test_the_shipped_mapping_lists_five_chords_and_the_layout_by_hand():
-    rp5 = load_controller(data_dir() / "models", "rp5").arrangements["xbox"]
-    got = wanted("flycast", eff(), rp5)
-    assert notes(got) == ["flycast hotkeys.show_fps: no key for it"]
-    menu = "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: "
-    assert [item.text for item in got if item.text not in notes(got)] == [
-        f"hotkeys.menu: {menu}Menu = select + west",
-        f"hotkeys.save_state: {menu}Save State = select + r1",
-        f"hotkeys.load_state: {menu}Load State = select + l1",
-        f"hotkeys.fast_forward: {menu}Fast-forward = select + r2",
-        f"hotkeys.exit: {menu}Exit = select + start",
-        f"controls.layout: {menu}A, B, X, Y = A on the south button, B east, X west, Y north",
-    ]
-
-
 def test_the_release_s_own_version_name_isnt_newer_than_the_mapping(tmp_path):
     def newer(name):
         dev = nova_device()
diff --git a/tests/test_settings_flycast.py b/tests/test_settings_flycast.py
new file mode 100644
index 0000000..bf946eb
--- /dev/null
+++ b/tests/test_settings_flycast.py
@@ -0,0 +1,177 @@
+"""Flycast's shipped facts through the settings step, on made-up devices: the whole path from its stored scan and
+mapping to the file its pad's hotkeys and face buttons are in. The step's rules have their own tests
+(test_settings_step.py, test_settings_wanted.py, test_settings_formats.py); these hold Flycast's data to them."""
+
+import pytest
+
+from reap.scan.apps import flycast
+from reap.settings.formats import parse
+from tests.fakes import device_props
+from tests.test_settings_step import NOVA, STORAGE, bench, install, nova_device, planned, set_lines
+
+HOME = f"{STORAGE}/Android/data/{flycast.PACK_ID}/files"
+XBOX, RETROID = "Xbox Wireless Controller", "Retroid Pocket Controller"
+RP5 = device_props(**{
+    "ro.serialno": "NOVA0001", "ro.product.manufacturer": "Retroid", "ro.product.model": "Retroid Pocket 5",
+    "ro.product.device": "kona", "ro.build.version.sdk": "33",
+})
+OTHER = device_props(**{"ro.serialno": "NOVA0001", "ro.product.model": "Another handheld", "ro.product.device": "other", "ro.build.version.sdk": "33"})
+CHORDS = {"btn_menu": "109,99", "btn_quick_save": "109,103", "btn_jump_state": "109,102", "btn_fforward": "109,18+", "btn_escape": "109,108"}
+# What Flycast v2.7 saves for the RP5's pad at its first press: its keys sorted as text, so bind10 comes before bind2.
+DEFAULT = b"""\
+[analog]
+bind0 = 0-:btn_analog_left
+bind1 = 0+:btn_analog_right
+bind2 = 1-:btn_analog_up
+bind3 = 1+:btn_analog_down
+bind4 = 11-:axis2_left
+bind5 = 11+:axis2_right
+bind6 = 14-:axis2_up
+bind7 = 14+:axis2_down
+bind8 = 17+:btn_trigger_left
+bind9 = 18+:btn_trigger_right
+
+[digital]
+bind0 = 19:btn_dpad1_up
+bind1 = 20:btn_dpad1_down
+bind10 = 108:btn_start
+bind11 = 109:btn_menu
+bind2 = 21:btn_dpad1_left
+bind3 = 22:btn_dpad1_right
+bind4 = 96:btn_a
+bind5 = 97:btn_b
+bind6 = 99:btn_x
+bind7 = 100:btn_y
+bind8 = 102:btn_z
+bind9 = 103:btn_c
+
+[emulator]
+dead_zone = 10
+mapping_name = Default
+rumble_power = 100
+saturation = 100
+triggers = 17,18
+version = 4
+
+"""
+
+
+def pad_file(name=XBOX):
+    return f"{HOME}/mappings/Android_{name}.cfg"
+
+
+def on(tmp_path, props=RP5, settings="", pads=(XBOX,), data=DEFAULT):
+    """The step with Flycast on the device, opened once, and a file for each pad in `pads` that it has heard from."""
+    dev = nova_device()
+    dev.props.update(props)
+    install(dev, flycast.PACK_ID, 35, "v2.7-1-g44e4c7b50")
+    dev.remote_files[f"{HOME}/emu.cfg"] = b""
+    dev.remote_files.update({pad_file(name): data for name in pads})
+    config = "systems: {sega_dreamcast: {enabled: true}}\n" + settings
+    return bench(tmp_path, dev, [planned(tmp_path, "flycast", flycast.PACK_ID, target_sdk=35, permissions=())], config=config)
+
+
+def wanted(plan):
+    """What the plan would write: {action: its inputs}."""
+    return {line.split("pad_map")[1].split()[0]: line.rpartition(" -> ")[2].strip("'") for line in set_lines(plan)}
+
+
+def written(b, name=XBOX):
+    doc = parse("flycast_mapping", b.dev.remote_files[pad_file(name)])
+    return {key[0]: doc.get(key) for key in doc.keys()}
+
+
+def apply(b):
+    plan = b.step.plan(b.run, b.earlier)
+    return [outcome for outcome in b.step.apply(b.run, plan, b.earlier) if "pad_map" in outcome.message]
+
+
+def test_the_five_chords_are_written_once_and_the_rest_is_kept(tmp_path):
+    b = on(tmp_path)
+    plan = b.step.plan(b.run, b.earlier)
+    assert wanted(plan) == CHORDS and plan.problems == []  # the default's face buttons are right on the RP5
+    assert [o.message for o in apply(b)] == ["flycast: wrote 5 keys in pad_map"]
+    before = parse("flycast_mapping", DEFAULT)
+    assert written(b) == {**{key[0]: before.get(key) for key in before.keys()}, **CHORDS}
+    assert set_lines(b.step.plan(b.run, b.earlier)) == []
+
+
+def test_before_the_pads_first_press_reap_asks_for_one_and_launches_nothing(tmp_path):
+    b = on(tmp_path, pads=())
+    plan = b.step.plan(b.run, b.earlier)
+    assert wanted(plan) == {**CHORDS, "btn_a": "96", "btn_b": "97", "btn_x": "99", "btn_y": "100"}
+    outcome, = apply(b)
+    assert outcome.pending and outcome.message == (
+        "flycast: pad_map doesn't exist yet; open flycast once, press any button on the pad and leave it, then run again"
+    )
+    assert not any(command.startswith("monkey") for command in b.dev.commands) and pad_file() not in b.dev.remote_files
+    b.dev.remote_files[pad_file()] = DEFAULT  # the press
+    assert [o.message for o in apply(b)] == ["flycast: wrote 5 keys in pad_map"]
+
+
+def test_the_retro_arrangement_has_a_file_of_its_own(tmp_path):
+    b = on(tmp_path, settings="device: {controller_mode: retro}\n", pads=(XBOX, RETROID))
+    assert [o.message for o in apply(b)] == ["flycast: wrote 9 keys in pad_map"]
+    assert {key: written(b, RETROID)[key] for key in ("btn_a", "btn_b", "btn_x", "btn_y", "btn_menu")} == {
+        "btn_a": "97", "btn_b": "96", "btn_x": "100", "btn_y": "99", "btn_menu": "109,100",
+    }
+    assert b.dev.remote_files[pad_file(XBOX)] == DEFAULT
+
+
+def test_the_novas_fast_forward_is_on_the_triggers_axis(tmp_path):
+    assert wanted((b := on(tmp_path, props=NOVA)).step.plan(b.run, b.earlier))["btn_fforward"] == "109,22+"
+
+
+def test_without_a_modifier_a_hotkey_has_its_button_to_itself(tmp_path):
+    b = on(tmp_path, settings="settings: {hotkeys: {modifier: none}}\n")
+    plan = b.step.plan(b.run, b.earlier)
+    assert "flycast bind west: hotkeys.menu has that button" in plan.notes and wanted(plan)["btn_menu"] == "99"
+    assert "flycast: under hotkeys.modifier: none, a hotkey's button does nothing else in flycast" in plan.notes
+    apply(b)
+    assert set_lines(b.step.plan(b.run, b.earlier)) == []
+    saved = parse("flycast_mapping", b.dev.remote_files[pad_file()])
+    for action in ("btn_x", "btn_start", "btn_trigger_right", "btn_c", "btn_z"):  # what Flycast drops as it next saves
+        saved.set((action,), "")
+    b.dev.remote_files[pad_file()] = saved.render()
+    assert set_lines(b.step.plan(b.run, b.earlier)) == []
+
+
+def test_a_hotkey_left_out_is_unbound_not_left_as_it_was(tmp_path):
+    def after(name, data, hotkeys):
+        b = on(tmp_path / name, settings=f"settings: {{hotkeys: {hotkeys}}}\n", data=data)
+        apply(b)
+        assert set_lines(b.step.plan(b.run, b.earlier)) == []
+        return b.dev.remote_files[pad_file()], written(b)
+
+    alone, binds = after("none", DEFAULT, "{modifier: none}")
+    assert binds["btn_escape"] == "108"
+    _file, binds = after("start", alone, "{modifier: start}")  # 108,108 is Start alone to Flycast, and it would quit
+    assert "btn_escape" not in binds and binds["btn_start"] == "108" and binds["btn_x"] == "99"
+    _file, binds = after("select", DEFAULT, "{menu: select}")  # Flycast's own default is Menu on Select alone
+    assert "btn_menu" not in binds
+    chords, _binds = after("chords", DEFAULT, "{}")
+    _file, binds = after("two", chords, "{exit: west}")
+    assert binds["btn_menu"] == "109,99" and "btn_escape" not in binds
+
+
+def test_a_hotkey_set_to_none_is_unbound_and_stays_so(tmp_path):
+    b = on(tmp_path, settings="settings: {hotkeys: {menu: none}}\n")
+    assert wanted(b.step.plan(b.run, b.earlier))["btn_menu"] == ""
+    apply(b)
+    assert "btn_menu" not in written(b) and set_lines(b.step.plan(b.run, b.earlier)) == []
+
+
+def test_a_pads_file_of_another_version_is_a_problem_and_kept(tmp_path):
+    b = on(tmp_path, data=DEFAULT.replace(b"version = 4", b"version = 5"))
+    plan = b.step.plan(b.run, b.earlier)
+    assert any("version 5; reap follows version 4" in problem for problem in plan.problems) and set_lines(plan) == []
+    apply(b)
+    assert b.dev.remote_files[pad_file()].endswith(b"version = 5\n\n")
+
+
+@pytest.mark.parametrize("settings", ["", "settings: {hotkeys: {menu: none}}\n"])
+def test_a_model_without_controller_facts_gets_notes(tmp_path, settings):
+    b = on(tmp_path, props=OTHER, settings=settings)
+    plan = b.step.plan(b.run, b.earlier)
+    assert set_lines(plan) == [] and plan.problems == []
+    assert any("no controller facts for this model" in note for note in plan.notes)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_settings_flycast.py tests/test_scan_flycast.py`
Expected: 8 failed, 125 passed. The model-without-facts tests pass already.

- [ ] **Step 3: Write the mapping and the step's part, and the docs with them**

```diff
diff --git a/docs/topics/devices.md b/docs/topics/devices.md
index fdea1e0..823cb6e 100644
--- a/docs/topics/devices.md
+++ b/docs/topics/devices.md
@@ -168,9 +168,14 @@ ES-DE's gamelists, on the Nova; those from 19 on wait on the RP5, where each app
 | 28 | An app needs its system's own ROM folder picked | With ES-DE installed: a GameCube game starts from it with `ROMs/gc` picked in Dolphin, and doesn't with only `ROMs` picked. | If it starts with `ROMs` alone, a pick of `ROMs` counts as enough. If it doesn't start with `ROMs/gc`, the rule's reason is wrong. |
 | 29 | reap reads the folders picked in Dolphin | After picking `ROMs/gc`, `[General]` in `Dolphin.ini` has `ISOPaths = 1` and an `ISOPath0` whose address is that folder's. `plan` can't show this: a pick is listed once, made or not. | How reap reads the list is wrong. |
 | 30 | Dolphin and reap can both write Dolphin's files | After an `apply`, change a setting in Dolphin and leave it, then run `plan` and change `controls.layout` and `apply`: reap's keys are still there, and the write succeeds. Dolphin saves by renaming a new file over the old one. | The file route can't own Dolphin's files, and its binds go by hand. |
-| 32 | Flycast's first launch asks nothing | Launch it once after the install, with no taps: no dialog, and `Android/data/com.flycast.emulator/files/` holds an empty `emu.cfg` and a `data` folder. | `first_run.asks` in its mapping becomes `tap`. |
+| 32 | Flycast's first launch asks nothing | Launch it once after the install, with no taps: no dialog, and `Android/data/com.flycast.emulator/files/` holds an empty `emu.cfg` and a `data` folder, and no `mappings`. | What reap says about its first run ([writing.md](writing.md#files-that-dont-exist-yet)) is corrected. |
+| 33 | Flycast makes the pad's file at the first press | On the RP5 in the `xbox` arrangement, open Flycast, press any button on the pad and leave it: `mappings/Android_Xbox Wireless Controller.cfg` is there, with `triggers = 17,18` and `version = 4`. In the `retro` arrangement the same makes `Android_Retroid Pocket Controller.cfg`. | The place's path is wrong, or the file needs more than a press. |
+| 34 | Flycast takes the hotkeys and face buttons reap writes | After an `apply`, in a Dreamcast game: Select+X opens the menu, Select alone doesn't, X still works, Select+R2 fast-forwards, and A, B, X, Y are south, east, west, north. | The encoder's form or the handler's is wrong, and is fixed from Flycast's source. |
+| 35 | Flycast and reap can both write the pad's file | After an `apply`, change a bind in Flycast's own screen and leave it: the file holds the change and reap's hotkeys, and the next `plan` lists only what you changed of reap's. | The file route can't own the file (check 13), and the hotkeys go by hand. |
 | 36 | Flycast's picked game folders show in the grant table | Pick `ROMs/dreamcast` with Add Game Folder, which shows while the game list is empty, then `ROMs/naomi` at Settings > General > Content Location > Add. `dumpsys activity permissions` lists both under Flycast's uid, and its game list shows both systems' games. | The `roms` place's pick is read from `Dreamcast.ContentPath` in `emu.cfg`, which holds every picked folder's URI. |
 | 37 | ES-DE starts Flycast's games | With each system's folder picked, start a Dreamcast and a NAOMI game from ES-DE. Then with only `ROMs` picked: ES-DE's guide says neither starts. | If `ROMs` alone works, one pick is enough for Flycast. If neither works, ES-DE's link needs another command. |
+| 38 | A NAOMI game uses the Dreamcast's pad file | With no `_arcade` file in `mappings/`, the hotkeys work in a NAOMI game. | reap writes the `_arcade` file too. |
+| 39 | A chord on a trigger that sends a key and an axis works in Flycast | On the Nova, Select+R2 fast-forwards, each time over ten presses. | `flycast_binding` writes the key instead of the axis. |
 | 40 | ES-DE starts a game in hakuX when hakuX's games folder is the system's own | In hakuX, pick `ROMs/xbox` and start an Xbox game from ES-DE. Then pick `ROMs` in its place and start the game again. | Expected: it starts with `ROMs/xbox` and not with `ROMs`, as ES-DE's guide says of apps that use Android's folder picker. If it starts with both, hakuX's pick can be either. If it starts with neither, the launch needs something the source didn't show, and Xbox isn't ready on hakuX. |
 | 41 | hakuX's picked folder shows in Android's grant table | After picking `ROMs/xbox`, look for its tree URI under hakuX's uid in `dumpsys activity permissions`, and run `reap plan` again: it lists no pick for hakuX. | The `roms` place isn't `kept: grant`: its stored scan says where the pick is kept instead ([scanning.md](scanning.md#places)). |
 | 42 | hakuX's own button map follows position on the RP5 | In the Xbox arrangement, with nothing changed: Settings > Physical controllers > the pad > Test, then press the south button. It shows A. | The RP5 needs the swap too: hakuX reads the pad some other way than its source shows, and the reading behind its `by_keycode` is corrected. |
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 156de23..421eaba 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -344,7 +344,7 @@ settings:
 | field | holds | checked |
 |---|---|---|
 | `reviewed` | the release, its source commit, and the version name the source declares. A versionCode can't come from source: RetroArch's buildbot sets it to the build time. `accept` writes this line ([The app scan](#the-app-scan)) | text |
-| `first_run` | `asks`: what the app's first run asks for, `nothing`, `tap` or `pick` (a folder); `checked_on`: the version name that was checked. Absent: reap treats the first run as one that needs you | the vocabulary; text |
+| `first_run` | `asks`: what the app's first run asks for, `nothing`, `tap` (anything you do in it but a pick; for Flycast, a press of any button on the pad) or `pick` (a folder); `checked_on`: the version name that was checked. Absent: reap treats the first run as one that needs you | the vocabulary; text |
 | `chords` | `takes`: whether the app binds two buttons to one action; `checked_on`. Absent: the app takes no chords | true or false; text |
 | `unbound` | what the app writes for a button bound to nothing, such as RetroArch's `nul`: a file route writes it for a button setting's `none` ([writing.md](writing.md#hotkeys)). The app's word, so it's in its mapping, not in an encoder | text; present exactly when a file route serves a button setting, and no such route's `values` names `none` |
 | `binds` | where reap writes the app's controller binds ([writing.md](writing.md#controller-binds)): `file`, `encoder`, `slots` (each slot's key path, or a list of key paths, each written as a list, that all take its input, such as a GameCube trigger's two; written for `controls.layout: xbox`; `nintendo` swaps the four face slots), and `device` (`key`, `encoder`, and optionally `written_as`) for an app that ties its binds to the pad's name, such as Dolphin. `written_as` is the app's own form around the name, a template over `{name}`: Dolphin's is `Android/1/{name}`. Absent: the app gets no binds | `file` is a file place with its own keys and no `scope`; every slot is in the list below, there is at least one, and none names a key twice; every key path, the device key's too, is one of that file's keys; `encoder` is in the list below, and `device`'s is `device_name`; `written_as` holds `{name}` once and no other placeholder |
@@ -758,7 +758,7 @@ mapping wins, and the row is corrected from it. "Private" means adb can't write
 | Dolphin | nine INI files in `Config/`, in `Android/data`, or `/sdcard/dolphin-emu` under legacy storage; by its source, the first launch makes all nine | file | reaches only its own folder and the folders you pick; its ROM folders are a list of picks in `Dolphin.ini`; maps no pad by itself, only its rumble; no hotkeys on Android; GameCube saves in `GC/<region>/Card A`, Wii saves in `Wii/`; needs no BIOS. Scanned 2026-12-22 |
 | PPSSPP | `ppsspp.ini`, `controls.ini` in `<memstick>/PSP/SYSTEM`; the memstick is the root of shared storage with path access, else picked in Android's folder picker (kept in the grant table) or the app's own `Android/data` folder ("Skip for now") | file, once the memstick is set | no default memstick from Android 11 (SDK 30) on a fresh install; no hotkey modifier; no BIOS; its ROM folder is picked with the Games tab's Browse button, in the same picker, and kept in the grant table. Scanned 2026-12-22 |
 | Eden | `config.ini` in `Android/data` | file | no hotkey keys |
-| Flycast | `emu.cfg` in `Android/data`; a file for each pad, `mappings/Android_<pad name>.cfg`, with its hotkeys and binds | file | fixed home folder; scoped storage, so the game and BIOS folders are picked in Android's folder picker; `naomi.zip` needed for NAOMI, no BIOS for most Dreamcast games; two-button chords, no modifier; hotkeys and the face buttons by hand, since reap doesn't write the pad's file yet. Its APK's version name is a `git describe` that starts with the tag: `v2.7-1-g44e4c7b50`, one empty commit after `v2.7`. Scanned 2026-12-22 |
+| Flycast | `emu.cfg` in `Android/data`; a file for each pad, `mappings/Android_<pad name>.cfg`, with its hotkeys and binds | file | fixed home folder; scoped storage, so the game and BIOS folders are picked in Android's folder picker; `naomi.zip` needed for NAOMI, no BIOS for most Dreamcast games; two-button chords, no modifier; the pad's file appears at the pad's first press in Flycast; its per-game, `_arcade` and descriptor variants win over it, and reap doesn't look at them. Its APK's version name is a `git describe` that starts with the tag: `v2.7-1-g44e4c7b50`, one empty commit after `v2.7`. Scanned 2026-12-22 |
 | Vita3K | `config.yml` in `Android/data` | file | no hotkey keys |
 | Azahar | `config.ini` in the folder you pick during onboarding, plus private preferences | file, once you've declared the folder | has a hotkey modifier |
 | aPS3e | `config.yml`, `games.yml` in `Android/data`, plus private preferences | split | no hotkey keys |
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 00262ca..4fa4702 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -220,6 +220,11 @@ What `apply` does follows the mapping's `first_run.asks`:
   no `data_folder`), `plan` notes `<app>: its first run asks you to pick its data folder; its
   settings follow on the next run` (`tap through its setup`, for a first run that needs you for anything but a pick), and the
   outcome is pending with the same text. In each case, they follow once the app has made the file.
+- **The file is named after the pad** ([scanning.md](scanning.md#places)), such as Flycast's: the app makes it as it
+  first hears from the pad, not as it starts, so the outcome asks you to open the app once, press any button on the pad
+  and leave it. After you change `device.controller_mode` the pad has another name, and needs one press again. reap
+  doesn't make the file itself: the app replaces its own defaults with it, and may not be able to save over a file adb
+  made ([devices.md](devices.md#open-checks), check 13).
 
 A file of a core, a folder or a system is another matter: an app writes one only when you ask it to
 (RetroArch an override you save from its menu, ES-DE a system's gamelist when you scrape its games or change
diff --git a/src/reap/data/apps/flycast.yaml b/src/reap/data/apps/flycast.yaml
index 1ae29b5..9ab7a34 100644
--- a/src/reap/data/apps/flycast.yaml
+++ b/src/reap/data/apps/flycast.yaml
@@ -1,13 +1,16 @@
 # flycast's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
-# The hotkeys and binds are in a file for each pad, mappings/Android_<pad name>.cfg, which reap doesn't write yet.
+# Its hotkeys and face buttons are in a file for each pad, which Flycast makes at the pad's first press.
 reviewed: {"release": "v2.7", "commit": "5aa091fde632fb332c8d8c34e280d62dc951954c", "version": "v2.7"}
-first_run: {asks: nothing, checked_on: "v2.7"}
+first_run: {asks: tap, checked_on: "v2.7"}
 chords: {takes: true, checked_on: "v2.7"}
+unbound: ""
+binds:
+  file: pad_map
+  encoder: flycast_binding
+  slots: {south: [btn_a], east: [btn_b], west: [btn_x], north: [btn_y]}
 settings:
-  hotkeys.menu:         {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Menu"}
-  hotkeys.save_state:   {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Save State"}
-  hotkeys.load_state:   {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Load State"}
-  hotkeys.fast_forward: {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Fast-forward"}
-  hotkeys.exit:         {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: Exit"}
-  controls.layout:      {route: by_hand, where: "Settings > Controls > your controller's Map (press a button on it if it isn't listed), Dreamcast Controls: A, B, X, Y",
-                         values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "A on the east button, B south, X north, Y west"}}
+  hotkeys.menu:         {route: file, file: pad_map, key: [btn_menu], encoder: flycast_binding}
+  hotkeys.save_state:   {route: file, file: pad_map, key: [btn_quick_save], encoder: flycast_binding}
+  hotkeys.load_state:   {route: file, file: pad_map, key: [btn_jump_state], encoder: flycast_binding}
+  hotkeys.fast_forward: {route: file, file: pad_map, key: [btn_fforward], encoder: flycast_binding}
+  hotkeys.exit:         {route: file, file: pad_map, key: [btn_escape], encoder: flycast_binding}
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index e4a7341..5cb0f37 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -11,7 +11,7 @@ import time
 from dataclasses import dataclass, replace
 
 from reap.access import MANAGE_OP, Access, op_allowed, predict, read
-from reap.appdata import Apps, Controller, Facts, Mapping, Setting, StoredScan, controller_from, find_key, text
+from reap.appdata import Apps, Arrangement, Controller, Facts, Mapping, Setting, StoredScan, controller_from, find_key, text
 from reap.config.settings import effective
 from reap.device.adb import DeviceLike, MissingFile
 from reap.device.facts import PackageInfo, package_info, uri_grants
@@ -25,7 +25,7 @@ from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same, shown_name
 from reap.settings.formats import FormatError
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits
-from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place, join_and, within
+from reap.settings.places import DATA_FOLDER, AppContext, FolderMove, data_place, join_and, named_after_pad, within
 from reap.settings.scoped import _no_folder_known, _no_folder_notes, _rom_folders, _runs, _scoped
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for
 
@@ -236,7 +236,7 @@ class SettingsStep:
         recorded = listed if same_install else {}
         held: dict[str, str] = {}  # a folder whose items can't be counted, with --move-files: its key or pick waits
         if mapping.by_hand is None:  # without a stored scan a mapping is by hand (check_mapping): no places or files
-            reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage)
+            reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage, arrangement)
             pending: dict[str, str] = {}  # a place whose items moved to its new folder, before you pick it
             wanted += _moves(reads, work, recorded, held, pending, self._move_files, roms)
             scoped = _scoped(self.apps, self.settings, run, reads, work, wanted, arrangement, storage, pending)
@@ -264,7 +264,7 @@ class SettingsStep:
 
     def _reads(
         self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], info: PackageInfo | None, predicted: bool,
-        facts: Facts, effects: dict, storage: str,
+        facts: Facts, effects: dict, storage: str, arrangement: Arrangement | None,
     ) -> Reads:
         """The app's Reads, holding its AppContext on this device."""
         key = app_plan.want.key
@@ -282,6 +282,7 @@ class SettingsStep:
             read_key=reads.read_key,
             grants=uri_grants(run.device, info.uid) if picks and info is not None and info.uid is not None else [],
             exists=reads.exists, last_found=run.state.places_found(key),
+            controller=arrangement.pad.name if arrangement is not None else None,
         )
         return reads
 
@@ -313,6 +314,8 @@ class SettingsStep:
                 if scoped is not None:  # never a wait or a first run's: those are for the app's own files
                     looked = f" (looked in {', '.join(located.looked)})" if located.looked else ""
                     work.problems.append(f"{key}: {file} for {scoped.label()} is nowhere reap can see{looked}")
+                elif located.how == "unnamed":
+                    pass  # its note says why
                 elif unknown and picking:  # the pick comes first
                     work.notes.append(f"{key}: {file} waits for {key}'s data folder to be picked; its settings follow"
                                       " on a later run")
@@ -489,7 +492,9 @@ class SettingsStep:
                 if file.scoped is not None and not file.present:  # created: rewrite starts it empty
                     dev.shell(f"mkdir -p {shlex.quote(posixpath.dirname(file.path))}")
                 elif not file.present and not (work.first_run == "launch" and dev.exists(file.path)):
-                    message = f"{key}: {file.shown} doesn't exist yet; open {key} once and leave it, then run again"
+                    place = self.apps.stored(key).facts.places[file.place]
+                    press = ", press any button on the pad" if named_after_pad(place) else ""
+                    message = f"{key}: {file.shown} doesn't exist yet; open {key} once{press} and leave it, then run again"
                     outcomes.append(Outcome(True, message, pending=True))
                     continue
                 for folder in dict.fromkeys(change.folder for change in file.changes if change.folder):
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest -q tests/test_settings_flycast.py tests/test_scan_flycast.py tests/test_docs_terms.py`
Expected: 134 passed.

- [ ] **Step 5: Update the backlog**

In `tasks/backlog.md`, the line that starts `2026-12-22 flycast design → Flycast's stage 2 plan` becomes:

```
- 2026-12-22 flycast design → whoever next works on Flycast's binds: reap doesn't look at Flycast's per-game, `_arcade`
  and descriptor pad files, which win over the one it writes.
  (plans/2026-12-22-flycast-pad-file.md, "Known limits")
```

Add the line below it:

```
- 2026-12-22 flycast pad-file plan → whoever next works on RetroArch's hotkeys: with a hotkey on the modifier's own
  button (`modifier: start`, Exit on Start), RetroArch is given one button for both; nobody has checked whether Start
  alone then quits. (src/reap/settings/wanted.py, `app_wanted`)
```

- [ ] **Step 6: Run everything**

Run, at the same time: `uv run pytest -q`, `uv run --isolated --python 3.11 pytest -q`, `uv run reap-scan apps scan flycast --reviewed`
Expected: 1776 passed, 1 skipped, on both; `flycast v2.7: reproduces the stored scan`.

- [ ] **Step 7: Commit**

```bash
git add src tests docs tasks && git commit -m "flycast: reap writes the pad's hotkeys and face buttons"
```

## After the build

The device checks are 33, 34, 35, 38 and 39 in `docs/topics/devices.md`. 33 comes first: if the file isn't at that path, or needs more than one press, nothing else here works. They run once the user says they're ready.

# Library copy, piece 5: space. Implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task by task.

**Status:** carried out on 2026-12-27. The code blocks are as built; what changed afterwards is in the task file's Progress and in git. The largest change: the
`library games` step has the key written, not the settings step, so the flow below is as first planned.

**Goal:** a card that is too small ends in a `plan` that says what to change: the largest systems with their sets' sizes, and the storage where the
artwork would fit; and the two config lines that change it work, `systems.<system>.library.set` and `library.artwork`.

**Architecture:** the config gains the two keys; the copy tool's caller passes the set on; the games step's lines name what helps; the settings step
writes ES-DE's `MediaDirectory` beside the app's other keys, and tells the games step where ES-DE will look, or why the artwork has to wait.

**Spec:** `plans/2026-12-25-library-copy-design.md` ("Space", row 5 of its pieces), `tasks/2026-12-26-copy-library-interface.md`,
`docs/topics/library.md` (written first; the code follows it). The decisions and their reasons are in `tasks/2026-12-27-library-copy-5-space.md`.

## Global constraints

- Python 3.11 and 3.13. No new dependency. Imports only from a lower layer (`tests/test_architecture.py`).
- Tests use no network, no library machine, no real copy tool and no handheld. No golden or expected-output files.
- `--force` never. Nothing on the device is deleted or moved for the library, artwork included; `--move-files` doesn't change that.
- No built-in profile sets `library` or a system's `library`.
- Commits: subject line only, no body, no trailers. Never push, merge or rebase.
- Not in this plan: `card:` in a folder (piece 6, another branch). `removable_volumes` in `device/facts.py` is that branch's code, taken over as it is.

## What was there already (pieces 2 to 4)

`library.keep_free` per storage, passed to the tool, checked in its report and used in `room`; the games' problem and the artwork's warning; artwork waiting for
the games on its storage; no artwork without ES-DE; ES-DE's artwork folder by the design's order; the note where the tool's folder is another.

## Pieces and flow

| unit | does |
|---|---|
| `reap.config.library`, `validate` | `library.artwork`, `systems.<system>.library.set` |
| `reap.library.tool` | `--rom-variant` for the sets you picked; a report with another set is refused |
| `reap.library.check` | `largest`, the systems to name; `would_fit`, whether a kind fits the other storage |
| `reap.library.step` | the lines; `set: none` left out of games and artwork; `ArtworkFolder`, what the settings step answers with |
| `reap.settings.artwork` | `Artwork`: where the app looks, the key that changes it, and why the artwork waits; `artwork_missed`, the check in `apply` |

```
settings step ─► Artwork(on = library.artwork)
                   ├─ ES-DE looks there already ─► nothing to write ─► ArtworkFolder(path)
                   ├─ apps.esde.raw names it ─► a note ─► ArtworkFolder(raw's, set_by)
                   ├─ no card, two, or no access ─► ArtworkFolder(None, why)
                   └─ a KeyChange for MediaDirectory
                        ├─ in a file that is there ─► ArtworkFolder(the new path)
                        └─ ES-DE never opened, or its file can't be read ─► ArtworkFolder(None, why)
library games ─► asks for that storage (--esde-dir) ─► fits / would fit the other / the tool puts it elsewhere
apply ─► artwork_missed: is the key in ES-DE's file now? ── no ─► FAIL, not copied; the games go on
```

## Decisions for the user

None that the design leaves open. Small ones made here are in the task file: one problem line in place of a problem and a note, three to six systems named,
the note on an old set only where it can matter, and no card as a note.

## Review focus

- **Artwork copied where ES-DE doesn't look:** the key held back, refused, or its file gone between `plan` and `apply` (`test_artwork_isnt_copied_where_es_de_wasnt_told_to_look`).
- **`set: none` in every call:** the report, the copy and the report after it must name the same systems (`test_a_system_with_no_set_keeps_…`).
- **The hint only where it is true:** after what the games take on that storage, and never where artwork would then wait for them.
- **ES-DE's own files:** the change goes in with its other keys, closed first, the original kept; no folder of artwork is moved or removed.
- **A config without the new keys** plans and applies as before, with the same adb commands.

## Backlog lines that touch these files (pre-flight)

- "library-copy-design → piece 5 …: an old set left on a device": settled here (Task 2's note; library.md, "Space").
- "library copy 3 → … a file cut short by a stopped copy keeps its own name" (`settings/step.py`, `library/record.py`): kept, about system files.
- "library copy 4 → the first run of reap on Windows" (`library/record.py`, `library/tool.py`): kept.
- "library copy 2 → the first `plan` with a library and a handheld", "the first real copy through reap" (checks 71 to 74): kept; check 76 joins them.
- "raw-keys → … a run that writes a raw key moving a folder … goes by the old value for the rest of that run" (`settings/places.py`): kept. `library.artwork`
  has no such gap: nothing else in the run is in the artwork folder.
- "raw-keys → … a raw key in a file the app never makes … waits 30 s" (`settings/step.py`): kept.

## Task 1: the two keys in the config

**Files:** `src/reap/config/library.py`, `src/reap/config/validate.py`, `tests/test_validate.py`

**Produces:** `Library.artwork: str | None`, `Library.sets: dict[str, str]` (by system), `Library.without_games(system) -> bool`; `ARTWORK_FOLDER`.

- [ ] **Step 1: the tests.** Apply:

`````diff
diff --git a/tests/test_validate.py b/tests/test_validate.py
index 3182d67..9d9d18f 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -453,6 +453,8 @@ def test_a_built_in_set_that_is_wrong_is_refused(name, systems, message):
     ({"copy": ["game"]}, "library.copy: `game` isn't a kind (did you mean `games`?)"),
     ({"copy": ["bios"]}, "library.copy: `bios` isn't a kind (they are: games, system_files, artwork)"),
     ({"copy": ["games", "games"]}, "library.copy: `games` is listed twice"),
+    ({"artwork": "sd"}, "library.artwork: expected card or internal, not 'sd'"),
+    ({"artwork": ["card"]}, "library.artwork: expected card or internal, not ['card']"),
     ({"keep_free": 10}, "library.keep_free: expected a map of a storage to a number of GB"),
     ({"keep_free": {"sd": 10}}, "library.keep_free: unknown key `sd`"),
     ({"keep_free": {"card": -1}}, "library.keep_free.card: expected a number of GB, 0 or more, not -1"),
@@ -464,6 +466,27 @@ def test_a_library_block_that_is_wrong_names_the_key(block, message):
     assert f"profiles[0].{message}" in problems({"profiles": [{"name": "a", "match": {"model": "X"}, "library": block}]})
 
 
+@pytest.mark.parametrize("block, message", [
+    ("minimal", "systems.nintendo_snes.library: expected a map, such as {set: minimal}"),
+    ({"sets": "minimal"}, "systems.nintendo_snes.library: unknown key `sets` (did you mean `set`?)"),
+    ({"set": None}, "systems.nintendo_snes.library.set: expected the name of one of your library's sets, or none, not None"),
+    ({"set": " "}, "systems.nintendo_snes.library.set: expected the name of one of your library's sets"),
+])
+def test_a_systems_library_block_that_is_wrong_names_the_key(block, message):
+    assert message in problems({"systems": {"nintendo_snes": {"library": block}}})
+
+
+def test_a_set_merges_through_the_waterfall():
+    user = {"library": {"command": "copy-library", "artwork": "internal"},
+            "systems": {"nintendo_snes": {"library": {"set": "best"}}, "nintendo_ds": {"library": {"set": "None"}}},
+            "profiles": [{"name": "small", "match": {"serial": "THOR0001"}, "library": {"artwork": "card"},
+                          "systems": {"nintendo_snes": {"library": {"set": "minimal"}}}}]}
+    validate_layer(user, "config.yaml", user=True, system_ids=IDS)
+    got = library_of(resolve(load_builtin(), user, read_facts(FakeDevice())).values)
+    assert got.sets == {"nintendo_snes": "minimal", "nintendo_ds": "None"} and got.artwork == "card"
+    assert got.without_games("nintendo_ds") and not got.without_games("nintendo_snes") and not got.without_games("sega_cd")
+
+
 def test_a_library_block_in_a_profile_adds_to_the_top_levels(tmp_path):
     builtin = load_builtin()
     user = {"library": {"command": "copy-library", "keep_free": {"card": 20}},
`````

- [ ] **Step 2: see them fail.** `uv run --isolated --python 3.13 pytest -q tests/test_validate.py`: the new tests fail, or their module doesn't import.
- [ ] **Step 3: the code.** Apply:

`````diff
diff --git a/src/reap/config/library.py b/src/reap/config/library.py
index 088d3d6..15b4eab 100644
--- a/src/reap/config/library.py
+++ b/src/reap/config/library.py
@@ -6,22 +6,30 @@ from __future__ import annotations
 
 import os
 import shlex
-from dataclasses import dataclass
+from dataclasses import dataclass, field
 from typing import Any
 
 KINDS = ("games", "system_files", "artwork")
 STORAGES = ("card", "internal")
 KEEP_FREE = 10  # GB left free on a storage your config gives no number for
+NO_GAMES = "none"  # the set that leaves a system's games out
+ARTWORK_FOLDER = "ES-DE/downloaded_media"  # where a copy tool puts artwork on a storage: what `library.artwork` points ES-DE at
 
 
 @dataclass(frozen=True)
 class Library:
-    """How a device's library is copied: the copy tool's `command` in words, the kinds to copy, and the GB each storage keeps
-    free."""
+    """How a device's library is copied: the copy tool's `command` in words, the kinds to copy, the GB each storage keeps
+    free, the storage you want the artwork on (None: wherever ES-DE keeps it), and the set you picked of a system's games."""
 
     command: tuple[str, ...]
     copy: tuple[str, ...]
     keep_free: dict[str, int | float]
+    artwork: str | None = None
+    sets: dict[str, str] = field(default_factory=dict)
+
+    def without_games(self, system: str) -> bool:
+        """Whether your config leaves a system's games out."""
+        return self.sets.get(system, "").casefold() == NO_GAMES
 
 
 def command_words(command: str) -> tuple[str, ...]:
@@ -35,6 +43,8 @@ def library_of(values: dict[str, Any]) -> Library | None:
     if "command" not in block:
         return None
     kept = block.get("keep_free") or {}
+    sets = {system: spec["library"]["set"] for system, spec in (values.get("systems") or {}).items() if "set" in (spec.get("library") or {})}
     return Library(
         command_words(block["command"]), tuple(block.get("copy", KINDS)), {name: kept.get(name, KEEP_FREE) for name in STORAGES},
+        block.get("artwork"), sets,
     )
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index 8d1bc1c..1df6427 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -48,11 +48,12 @@ MOVED_KEYS = {("obtainium", "install"): "apps.obtainium.install"}  # still unkno
 GONE_KEYS = {("pack", "variant"): "the pack has shipped one file since v8.0.0; remove this key"}
 ENTRY_KEYS = {
     "chipsets": ("description", "soc_models"),
-    "systems": ("enabled", "emulator", "core", "settings", "options"),
+    "systems": ("enabled", "emulator", "core", "settings", "options", "library"),
     "apps": ("pack_id", "package", "source", "install", "hold", "settings", "raw", "data_folder"),
     "cores": ("builds", "settings", "options"),
 }
-LIBRARY_KEYS = ("command", "copy", "keep_free")
+LIBRARY_KEYS = ("command", "copy", "artwork", "keep_free")
+SYSTEM_LIBRARY_KEYS = ("set",)
 SHADER_KEYS = ("presets", "parameters")  # what a look in the table of shader names holds
 NO_SET = "none"  # the `system_set` that turns nothing on
 BUILD_KEYS = ("id", "min_gles")
@@ -172,6 +173,9 @@ def _check_library(value, path, problems) -> None:
                     problems.add(f"{here}: `{kind}` isn't a kind{hint}")
             for kind in sorted({kind for kind in KINDS if val.count(kind) > 1}):
                 problems.add(f"{here}: `{kind}` is listed twice")
+        elif key == "artwork":
+            if val not in STORAGES:
+                problems.add(f"{here}: expected {' or '.join(STORAGES)}, not {val!r}")
         elif not isinstance(val, dict):
             problems.add(f"{here}: expected a map of a storage to a number of GB")
         else:
@@ -182,6 +186,19 @@ def _check_library(value, path, problems) -> None:
                     problems.add(f"{here}.{storage}: expected a number of GB, 0 or more, not {gb!r}")
 
 
+def _check_system_library(value, path, problems) -> None:
+    """A tier's `systems.<system>.library`: the set of its games to copy (docs/topics/library.md#what-you-write). Which sets there
+    are only your copy tool knows, and it refuses a name it doesn't have."""
+    if not isinstance(value, dict):
+        problems.add(f"{path}: expected a map, such as {{set: minimal}}")
+        return
+    for key, val in value.items():
+        if key not in SYSTEM_LIBRARY_KEYS:
+            problems.unknown(path, key, SYSTEM_LIBRARY_KEYS)
+        elif not isinstance(val, str) or not val.strip():
+            problems.add(f"{path}.set: expected the name of one of your library's sets, or none, not {val!r}")
+
+
 def _check_section(section, value, path, problems) -> None:
     if not isinstance(value, dict):
         problems.add(f"{path}: expected a map")
@@ -235,6 +252,8 @@ def _check_entries(kind, value, path, problems, *, user, system_ids, settings, a
                 _check_options(val, f"{here}.options", problems, core=name if kind == "cores" else None, apps=apps)
             elif key == "data_folder":
                 _check_data_folder(val, here, name, problems, apps)
+            elif key == "library":
+                _check_system_library(val, f"{here}.library", problems)
 
 
 def _check_builds(value, path, problems) -> None:
`````

- [ ] **Step 4: see them pass,** by the same command, and then the whole suite on both: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- [ ] **Step 5: commit:** `A config picks a system's set, and the storage ES-DE's artwork goes on`

## Task 2: the sets, and what to do about games that don't fit

**Files:** `src/reap/library/check.py`, `src/reap/library/step.py`, `src/reap/library/tool.py`, `tests/fakelibrary.py`, `tests/test_library_check.py`, `tests/test_library_step.py`, `tests/test_library_tool.py`

**Produces:** `check.largest(report, lacking) -> list[Transfer]`; `step._systems(run, library, kind)`. The stand-in tool goes by `--rom-variant` and `--esde-dir`. Uses Task 1's `sets` and `without_games`.

- [ ] **Step 1: the tests.** Apply:

`````diff
diff --git a/tests/fakelibrary.py b/tests/fakelibrary.py
index 43c5482..0584f71 100644
--- a/tests/fakelibrary.py
+++ b/tests/fakelibrary.py
@@ -1,5 +1,6 @@
 """A stand-in for your copy tool: a script `library.command` starts like the real one. It prints the parts of a made-up report
-that its `--only` asks for, or pretends to copy them, after which its report has less left; and it writes down how it was started.
+that its `--only` asks for, with the sets and the artwork's storage it is told, or pretends to copy them, after which its report has less
+left; and it writes down how it was started.
 Nothing here is a real library, device or tool."""
 
 from __future__ import annotations
@@ -23,6 +24,23 @@ with open(here / "calls.jsonl", "a") as calls:  # a copy's input is the terminal
     calls.write(json.dumps({"argv": sys.argv[1:], "serial": os.environ.get("ANDROID_SERIAL"),
                             "stdin": None if copying else sys.stdin.read()}) + "\\n")
 answer = json.loads((here / "answer.json").read_text())
+said, given = answer["stdout"], dict(zip(sys.argv, sys.argv[1:]))
+if not isinstance(said, str) and "transfers" in said:  # the sets and the storage it was told to go by, as the real one goes by them
+    picked = dict(word.split("=", 1) for before, word in zip(sys.argv, sys.argv[1:]) if before == "--rom-variant")
+    wrong = [f"{each['system']} has no `{picked[each['system']]}` ROM directory" for each in said["transfers"]
+             if each["kind"] == "roms" and each["variants"].get(picked.get(each["system"], each["variant"])) is None]
+    if wrong:
+        said = answer["stdout"] = {"format": 1, "refused": {"why": "refused", "message": wrong[0]}}
+        answer["exit"] = 1
+    for each in said.get("transfers", []):
+        whole = {"files": each["files"], "bytes": each["bytes"]}
+        if each["kind"] == "roms" and picked.get(each["system"], each["variant"]) != each["variant"]:
+            each["variant"] = picked[each["system"]]
+            each["bytes"] = whole["bytes"] = each["variants"][each["variant"]]
+            each["send"] = whole
+        elif each["kind"] == "media" and given.get("--esde-dir", each["storage"]) != each["storage"]:
+            each["storage"], each["send"] = given["--esde-dir"], whole
+            each["to"] = said["storages"][each["storage"]]["root"] + "/ES-DE/downloaded_media/" + each["to"].rpartition("/")[2]
 if copying:
     kind, how = sys.argv[sys.argv.index("--only") + 1], json.loads((here / "copy.json").read_text())
     sys.stdout.write(how["says"])
@@ -47,7 +65,7 @@ if not isinstance(said, str):
     only = [sys.argv[i + 1] for i, word in enumerate(sys.argv) if word == "--only"]
     for part in ("transfers", "not_copied"):
         if part in said and answer["only"]:
-            said[part] = [each for each in said[part] if each["kind"] in only]
+            said[part] = [each for each in said[part] if each["kind"] in only and each["system"] in sys.argv[4].split(",")]
     if answer["fill"] and "transfers" in said:  # what the test left out is in the library as empty folders: every system has an answer
         roots = {name: each["root"] for name, each in said["storages"].items()}
         media = sys.argv[sys.argv.index("--esde-dir") + 1] if "--esde-dir" in sys.argv else "internal"
@@ -70,7 +88,7 @@ sys.exit(answer["exit"])
 
 class FakeLibrary:
     """`command` goes in a config. `answers` sets what it says: a report or a refusal as the tool prints it, or bare text. A report
-    gets an empty folder for each system asked about that it leaves out, unless `fill` is off; with `only` off, the kinds not asked about stay in."""
+    gets an empty folder for each system asked about that it leaves out, unless `fill` is off; with `only` off, the kinds and the systems not asked about stay in."""
 
     def __init__(self, folder: Path):
         self.folder = folder / "copy tool"  # a space, as a real path may have
@@ -119,12 +137,13 @@ def report(*transfers: dict, not_copied=(), serial="FAKE1", card=402 * GB, inter
 def _transfer(kind, system, to, held, send) -> dict:
     left = held if send is None else send
     return {"kind": kind, "system": system, "storage": "sd" if to.startswith(CARD) else "internal", "to": to,
-            "files": 3, "bytes": held, "send": {"files": 3 if left else 0, "bytes": left}}
+            "files": 3, "bytes": held, "send": {"files": 3 if left == held else 2 if left else 0, "bytes": left}}
 
 
-def games(system, folder, held, send=None, root=f"{CARD}/ROMs") -> dict:
-    """One system's games, `held` bytes in the library, `send` of them (all, unless given) still to copy."""
-    return {**_transfer("roms", system, f"{root}/{folder}", held, send), "variant": "best", "variants": {"best": held, "tiny": None}}
+def games(system, folder, held, send=None, root=f"{CARD}/ROMs", **others) -> dict:
+    """One system's games, `held` bytes in the library, `send` of them (all, unless given) still to copy: the set `best`, with the
+    sizes of the `others`."""
+    return {**_transfer("roms", system, f"{root}/{folder}", held, send), "variant": "best", "variants": {"best": held, "tiny": None, **others}}
 
 
 def files(system, held, send=None, root=f"{CARD}/BIOS") -> dict:
diff --git a/tests/test_library_check.py b/tests/test_library_check.py
index 2cf9b81..5647a6a 100644
--- a/tests/test_library_check.py
+++ b/tests/test_library_check.py
@@ -1,6 +1,6 @@
 import json
 
-from reap.library.check import disagreement, duration, room, size
+from reap.library.check import LEAST, MOST, disagreement, duration, largest, room, size
 from reap.library.report import read_report
 from tests.fakelibrary import CARD, GB, INTERNAL, files, games, report
 
@@ -45,6 +45,14 @@ def test_what_fits_to_the_byte_has_nothing_spare_and_one_more_is_short():
     assert room(read(games("nintendo_snes", "snes", 392 * GB + 1)), "games", {}).spare == -1
 
 
+def test_the_largest_go_by_what_is_still_to_send_until_they_make_up_the_lack():
+    got = read(*[games(f"s{n}", f"s{n}", 100 * GB, n * GB) for n in range(9)])
+    assert [each.system for each in largest(got, 1)] == ["s8", "s7", "s6"] and LEAST == 3
+    assert [each.system for each in largest(got, 22 * GB)] == ["s8", "s7", "s6", "s5"]
+    assert len(largest(got, 999 * GB)) == MOST
+    assert [each.system for each in largest(read(games("a", "a", GB), games("b", "b", GB, 0)), GB)] == ["a"]
+
+
 def test_size():
     assert [size(n) for n in (0, 999, 8_500_000, GB - 1, 402 * GB)] == ["0 B", "999 B", "8.5 MB", "1.0 GB", "402.0 GB"]
 
diff --git a/tests/test_library_step.py b/tests/test_library_step.py
index 47e72be..13ce70e 100644
--- a/tests/test_library_step.py
+++ b/tests/test_library_step.py
@@ -29,11 +29,12 @@ def tool(tmp_path):
     return FakeLibrary(tmp_path)
 
 
-def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA):
+def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA, snes="", psx=""):
     """Both steps' plans with the SNES and the PlayStation on, and what went to the error stream. `media` is ES-DE's artwork
-    folder."""
+    folder; `snes` and `psx` are the sets picked."""
+    picked = [f", library: {{set: {name}}}" if name else "" for name in (snes, psx)]
     (tmp_path / "config.yaml").write_text(
-        f"systems: {{nintendo_snes: {{enabled: true}}, sony_playstation: {{enabled: true}}}}\n{folders}"
+        f"systems: {{nintendo_snes: {{enabled: true{picked[0]}}}, sony_playstation: {{enabled: true{picked[1]}}}}}\n{folders}"
         f"library:\n  command: {tool.command!r}\n{library}", encoding="utf-8")
     ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
     builtin, user = load_configs(ctx)
@@ -335,7 +336,8 @@ def test_the_games_dont_fit_and_artwork_beside_them_waits(tmp_path, tool):
     tool.answers(report(games("sony_playstation", "psx", 431 * GB), artwork("psx", "sony_playstation", 5 * GB, root=CARD_MEDIA)))
     got = plans(tmp_path, tool, media=CARD_MEDIA)
     assert got.last.problems == ["library: the games need 431.0 GB; the card has 402.0 GB free, keeping 10: short by 39.0 GB."
-                                 " No games are copied"]
+                                 " No games are copied. The largest is sony_playstation 431.0 GB (best, its only set)."
+                                 " systems.<system>.library.set picks another set, or `none` of a system's games"]
     assert got.last.lines == [f"  {'warning':<16} library: artwork (5.0 GB) waits for the games, which aren't copied to the card: not copied"]
     assert not got.last.changes and tool.calls[-1]["argv"][-2:] == ["--esde-dir", "sd"]
 
@@ -347,6 +349,46 @@ def test_artwork_on_its_own_storage_goes_though_the_games_dont(tmp_path, tool):
     assert got.lines == [line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)")]
 
 
+def test_games_that_dont_fit_name_the_largest_with_their_sets(tmp_path, tool):
+    tool.answers(report(games("nintendo_snes", "snes", 30 * GB, 20 * GB, tidy=9 * GB, all=60 * GB),
+                        games("sony_playstation", "psx", 431 * GB, minimal=23 * GB)))
+    got = plans(tmp_path, tool).last
+    [problem] = got.problems
+    assert ("The largest are sony_playstation 431.0 GB (best; minimal is 23.0 GB) and nintendo_snes 20.0 GB of 30.0 GB"
+            " (best; tidy is 9.0 GB, all is 60.0 GB). systems.<system>.library.set picks") in problem
+    [note] = got.notes  # part of the library's games is there, so games of another set may be
+    assert note.startswith("library: games of a set you no longer copy stay on the device")
+    got = plans(tmp_path, tool, psx="minimal").last
+    assert got.problems == [] and got.lines[0].startswith(line("games", f"2 systems, 43.0 GB of 53.0 GB still to copy -> {CARD}/ROMs"))
+    assert [word for word in tool.calls[-1]["argv"] if "=" in word][0] == "sony_playstation=minimal"
+
+
+def test_a_system_with_no_set_keeps_its_system_files_and_loses_its_games_and_artwork(tmp_path, tool):
+    tool.answers(report(files("sony_playstation", 8), games("sony_playstation", "psx", 431 * GB), games("nintendo_snes", "snes", GB),
+                        artwork("psx", "sony_playstation", GB), artwork("snes", "nintendo_snes", GB)))
+    got = plans(tmp_path, tool, psx="none")
+    assert got.first.data.copies[0].systems == 1 and [copying.systems for copying in got.last.data.copies] == [1, 1]
+    outcomes = LibraryGamesStep(artwork=None).apply(got.run, got.last, {"library files": got.first})
+    assert [outcome.ok for outcome in outcomes] == [True, True]
+    assert {call["argv"][3] for call in tool.calls} == {"nintendo_snes,sony_playstation", "nintendo_snes"}
+    assert not [call for call in tool.calls if "--rom-variant" in call["argv"]]
+    asked = len(tool.calls)
+    got = plans(tmp_path, tool, snes="none", psx="None")
+    assert got.last.idle and got.last.notes == [] and len(tool.calls) == asked + 1  # only the system files are asked about
+
+
+def test_a_picked_set_goes_with_the_copy_too(tmp_path, tool):
+    [outcome], _ = copied(tmp_path, tool, games("sony_playstation", "psx", 431 * GB, minimal=23 * GB), psx="minimal")
+    assert outcome.ok
+    assert ["--rom-variant" in call["argv"] for call in tool.calls] == [False, True, True, True]  # system files, games, the copy, what is left
+
+
+def test_a_set_the_library_hasnt_is_the_tools_to_refuse(tmp_path, tool):
+    tool.answers(report(games("sony_playstation", "psx", GB)))
+    got = plans(tmp_path, tool, psx="huge").last
+    assert got.problems == ["library: your copy tool refuses: sony_playstation has no `huge` ROM directory"] and not got.changes
+
+
 def test_artwork_that_doesnt_fit_is_a_warning(tmp_path, tool):
     tool.answers(report(artwork("psx", "sony_playstation", 19 * GB), internal=12 * GB))
     got = plans(tmp_path, tool).last
diff --git a/tests/test_library_tool.py b/tests/test_library_tool.py
index 6b0a404..93628a6 100644
--- a/tests/test_library_tool.py
+++ b/tests/test_library_tool.py
@@ -42,6 +42,14 @@ def test_the_command_line():
     ]
 
 
+def test_a_set_goes_with_the_games_of_a_system_asked_about():
+    got = library_of({"library": {"command": "copy-library"}, "systems": {
+        "nintendo_snes": {"library": {"set": "minimal"}}, "sony_playstation": {}, "sega_cd": {"library": {"set": "best"}}}})
+    asked = arguments(got, ["games", "artwork"], ["nintendo_snes", "sony_playstation"], "card")
+    assert [word for word in asked if "=" in word][0] == "nintendo_snes=minimal" and asked.count("--rom-variant") == 1
+    assert "--rom-variant" not in arguments(got, ["artwork"], ["nintendo_snes"], "card") + arguments(got, ["system_files"], ["nintendo_snes"])
+
+
 def test_every_command_line_only_asks_or_only_copies():
     """docs/topics/library.md#what-reap-never-does: a report always with the dry run; never --force, never `clean`."""
     for count in range(1, len(KINDS) + 1):
@@ -147,7 +155,7 @@ def test_a_refusal_is_an_answer_though_it_exits_1(tmp_path):
     ({"stdout": "", "exit": 0}, r"gave no report \(exit 0\)"),
     ({"stdout": "12 systems, 40 transfers"}, "something other than its report"),
     ({"stdout": report(serial="OTHER")}, "reported on the device OTHER, and reap asked about FAKE1"),
-    ({"stdout": report(games("sony_psp", "psp", GB))}, "has games of sony_psp, which reap didn't ask about"),
+    ({"stdout": report(games("sony_psp", "psp", GB)), "only": False}, "has games of sony_psp, which reap didn't ask about"),
     ({"stdout": report(files("nintendo_snes", 8)), "only": False}, "has system_files of nintendo_snes, which reap didn't ask about"),
     ({"stdout": report(), "fill": False}, "says nothing of games of nintendo_snes"),  # an empty report is no sign it's all copied
 ])
@@ -158,6 +166,15 @@ def test_an_answer_that_is_no_report_on_what_was_asked(tmp_path, answer, says):
         ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"])
 
 
+def test_a_tool_that_takes_another_set_is_refused(tmp_path, monkeypatch):
+    tool = FakeLibrary(tmp_path)
+    tool.answers(report(games("nintendo_snes", "snes", GB)))
+    picked = library_of({"library": {"command": tool.command}, "systems": {"nintendo_snes": {"library": {"set": "minimal"}}}})
+    monkeypatch.setattr("reap.library.tool.arguments", lambda *given: arguments(library(), *given[1:]))  # it doesn't hear of the set
+    with pytest.raises(LibraryError, match="takes the set best of nintendo_snes, and systems.nintendo_snes.library.set says minimal"):
+        ask(picked, "FAKE1", ["games"], ["nintendo_snes"])
+
+
 def test_a_tool_that_keeps_another_room_free_is_refused(tmp_path):
     tool = FakeLibrary(tmp_path)  # it keeps 10 GB whatever it's told
     with pytest.raises(LibraryError, match="keeps 10 GB free on card, and library.keep_free says 2.5"):
`````

- [ ] **Step 2: see them fail.** `uv run --isolated --python 3.13 pytest -q tests/test_library_check.py tests/test_library_step.py tests/test_library_tool.py tests/test_library_commands.py tests/test_library_system_files.py`: the new tests fail, or their module doesn't import.
- [ ] **Step 3: the code.** Apply:

`````diff
diff --git a/src/reap/library/check.py b/src/reap/library/check.py
index 0006135..ad95515 100644
--- a/src/reap/library/check.py
+++ b/src/reap/library/check.py
@@ -1,5 +1,5 @@
 """What reap works out from a report, with no device call: whether the tool's folders are reap's
-(docs/topics/library.md#how-the-two-tools-stay-in-step), and whether a kind fits (docs/topics/library.md#space)."""
+(docs/topics/library.md#how-the-two-tools-stay-in-step), and whether a kind fits, with what would make it (docs/topics/library.md#space)."""
 
 from __future__ import annotations
 
@@ -7,7 +7,9 @@ from collections.abc import Mapping
 from dataclasses import dataclass
 
 from reap.config.paths import alike
-from reap.library.report import Report
+from reap.library.report import Report, Transfer
+
+LEAST, MOST = 3, 6  # how many systems the line for games that don't fit names
 
 
 def disagreement(report: Report, kind: str, root: str, folders: Mapping[str, str]) -> tuple[str, str] | None:
@@ -44,6 +46,17 @@ def room(report: Report, kind: str, taken: Mapping[str, int]) -> Room:
     return Room(name, sum(each.send_bytes for each in transfers), storage.free - taken.get(name, 0), storage.keep_free)
 
 
+def largest(report: Report, lacking: int) -> list[Transfer]:
+    """The systems whose games take the most of what is still to send, until they come to the bytes `lacking`: LEAST of them at
+    least, where there are as many, and MOST at most."""
+    got: list[Transfer] = []
+    for each in sorted((each for each in report.of("games") if each.send_bytes), key=lambda each: -each.send_bytes):
+        if len(got) == MOST or len(got) >= LEAST and sum(one.send_bytes for one in got) >= lacking:
+            break
+        got.append(each)
+    return got
+
+
 def duration(seconds: float) -> str:
     """A time as a person says it: `1 h 22 min`, `3 min 1 s`, `45 s`."""
     minutes, rest = divmod(round(seconds), 60)
diff --git a/src/reap/library/step.py b/src/reap/library/step.py
index ca7e25a..b39eb4a 100644
--- a/src/reap/library/step.py
+++ b/src/reap/library/step.py
@@ -13,8 +13,8 @@ from reap.config.library import Library, library_of
 from reap.config.paths import volume_of, your_folder
 from reap.errors import LibraryError
 from reap.library import record
-from reap.library.check import Room, disagreement, duration, room, size
-from reap.library.report import MISSING, NO_PLACE, NONE_IN_LIBRARY, Refusal, Report
+from reap.library.check import Room, disagreement, duration, largest, room, size
+from reap.library.report import MISSING, NO_PLACE, NONE_IN_LIBRARY, Refusal, Report, Transfer
 from reap.library.tool import ask, copy
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
 
@@ -58,8 +58,11 @@ def _count(number: int, what: str) -> str:
     return f"{number:,} {what}{'' if number == 1 else 's'}"
 
 
-def _systems(run: DeviceRun) -> list[str]:
-    return [system for system, spec in run.values["systems"].items() if spec.get("enabled")]
+def _systems(run: DeviceRun, library: Library, kind: str) -> list[str]:
+    """The systems a kind is asked about and copied for: the enabled ones, less, for games and their artwork, those whose games
+    your config leaves out."""
+    enabled = [system for system, spec in run.values["systems"].items() if spec.get("enabled")]
+    return enabled if kind == "system_files" else [system for system in enabled if not library.without_games(system)]
 
 
 def _names(systems: list[str]) -> str:
@@ -101,7 +104,7 @@ class _LibraryStep:
         """The device's library, the kinds of this step it copies, and a plan with nothing in it yet. While another run copies to
         this device there is no kind to copy, and the plan says so."""
         library, plan = library_of(run.values), StepPlan(self.name, data=LibraryPlan(), idle=True)
-        if library is None or not library.copy or not _systems(run):
+        if library is None or not library.copy or not _systems(run, library, kinds[0]):
             return library, [], plan
         if (who := record.holder(_folder(run))) is not None:
             plan.notes.append(f"library: reap is copying to this device now ({who}): left out of this run")
@@ -115,7 +118,7 @@ class _LibraryStep:
         print(f"asking your copy tool about the {_names([WORDS[kind] for kind in kinds])}: it lists your library and the device,"
               " which can take minutes", file=run.ctx.err, flush=True)
         try:
-            got = ask(library, run.device.connection_id, kinds, _systems(run), artwork_on)
+            got = ask(library, run.device.connection_id, kinds, _systems(run, library, kinds[0]), artwork_on)
         except LibraryError as exc:
             plan.problems.append(f"library: {exc}")
             plan.data.stopped = True
@@ -183,6 +186,13 @@ class _LibraryStep:
         if here.spare < 0:
             plan.problems.append(f"library: the {what} need {size(here.need)}; {ON[here.storage]} has {_free(here)}:"
                                  f" short by {size(-here.spare)}. No {what} are copied")
+            if kind == "games":
+                large = [_takes(each) for each in largest(report, -here.spare)]
+                plan.problems[-1] += (f". The largest {'is' if len(large) == 1 else 'are'} {_names(large)}. systems.<system>.library.set picks"
+                                      " another set, or `none` of a system's games")
+                if any(each.send_files < each.files for each in report.of(kind)):
+                    plan.notes.append("library: games of a set you no longer copy stay on the device and count against the room; your copy"
+                                      " tool's `leftovers` lists them")
             return False
         self._list(plan, kind, root, here)
         return True
@@ -214,7 +224,7 @@ class _LibraryStep:
         kind, what = copying.kind, WORDS[copying.kind]
         on = report.of(kind)[0].storage if kind == "artwork" else None
         try:
-            ended = copy(library, run.device.connection_id, kind, _systems(run), on, lock)
+            ended = copy(library, run.device.connection_id, kind, _systems(run, library, kind), on, lock)
         except LibraryError as exc:
             return Outcome(False, f"library: {exc}"), "your copy tool didn't start"
         stopped = ended.stopped
@@ -250,7 +260,7 @@ class _LibraryStep:
         print(f"asking your copy tool what is left of the {WORDS[kind]}, which can take minutes"
               + (": Ctrl-C again leaves that out" if stopped else ""), file=run.ctx.err, flush=True)
         try:
-            got = ask(library, run.device.connection_id, [kind], _systems(run), on)
+            got = ask(library, run.device.connection_id, [kind], _systems(run, library, kind), on)
         except LibraryError:
             return None, []
         if isinstance(got, Refusal):
@@ -260,6 +270,14 @@ class _LibraryStep:
         return {**{each.system: each.send_bytes for each in got.of(kind) if each.send_files}, **gone}, list(gone)
 
 
+def _takes(games: Transfer) -> str:
+    """A system's games in the line for those that don't fit: what is still to copy, the set, and what its other sets measure."""
+    amount = size(games.send_bytes) if games.send_bytes == games.bytes else f"{size(games.send_bytes)} of {size(games.bytes)}"
+    others = sorted((count, name) for name, count in games.sets.items() if name != games.set and count is not None)
+    sets = "; ".join([games.set, ", ".join(f"{name} is {size(count)}" for count, name in others)]) if others else f"{games.set}, its only set"
+    return f"{games.system} {amount} ({sets})"
+
+
 def _free(here: Room) -> str:
     return f"{size(max(here.free, 0))} free, keeping {here.keep / 10**9:g}"
 
@@ -272,7 +290,7 @@ class LibraryFilesStep(_LibraryStep):
         if not kinds or self._ask(run, plan, library, kinds) is None:
             return plan
         root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["system_files"])
-        folders = {system: system for system in _systems(run)}
+        folders = {system: system for system in _systems(run, library, "system_files")}
         self._files_or_games(plan, "system_files", root, "settings.folders.system_files", folders, {})
         transfers = plan.data.report.of("system_files")
         if any(each.send_files for each in transfers) and disagreement(plan.data.report, "system_files", root, folders) is None:
diff --git a/src/reap/library/tool.py b/src/reap/library/tool.py
index 570f0c8..46e0d35 100644
--- a/src/reap/library/tool.py
+++ b/src/reap/library/tool.py
@@ -32,13 +32,15 @@ class Ended:
 def arguments(
     library: Library, kinds: Sequence[str], systems: Sequence[str], artwork_on: str | None = None, copying: bool = False
 ) -> list[str]:
-    """What follows the command: a report on these kinds for these systems or, `copying`, the copy it is about. `artwork_on` is
-    the storage artwork goes to."""
+    """What follows the command: a report on these kinds for these systems or, `copying`, the copy it is about, with the set you
+    picked for a system whose games are asked for. `artwork_on` is the storage artwork goes to."""
     words = ["copy", "android", "/", ",".join(systems), "--adb"]
     if not copying:
         words += ["--rsync-dry-run", "--json"]
     for kind in kinds:
         words += ["--only", _KIND[kind]]
+    for system in [each for each in systems if "games" in kinds and each in library.sets]:
+        words += ["--rom-variant", f"{system}={library.sets[system]}"]
     for storage, gb in library.keep_free.items():
         words += ["--keep-free-gb", f"{_STORAGE[storage]}={gb}"]
     if artwork_on is not None:
@@ -93,6 +95,9 @@ def ask(
     answered = {(each.kind, each.system) for each in (*got.transfers, *got.not_copied)}
     if silent := [f"{kind} of {system}" for kind in kinds for system in systems if (kind, system) not in answered]:
         raise LibraryError(f"your copy tool's report says nothing of {silent[0]}")  # no sign that they are copied
+    for each in got.of("games"):
+        if (picked := library.sets.get(each.system, each.set)) != each.set:
+            raise LibraryError(f"your copy tool takes the set {each.set} of {each.system}, and systems.{each.system}.library.set says {picked}")
     for name, storage in got.storages.items():
         if storage.keep_free != int(library.keep_free[name] * 10**9):
             raise LibraryError(f"your copy tool keeps {storage.keep_free / 10**9:g} GB free on {name}, and library.keep_free says"
`````

- [ ] **Step 4: see them pass,** by the same command, and then the whole suite on both: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- [ ] **Step 5: commit:** `Games that don't fit are named with their sets, and the set you pick goes to your copy tool`

## Task 3: where the artwork goes

**Files:** `src/reap/device/facts.py`, `src/reap/library/check.py`, `src/reap/library/step.py`, `src/reap/pipeline.py`, `src/reap/settings/artwork.py`, `src/reap/settings/files.py`, `src/reap/settings/moving.py`, `src/reap/settings/places.py`, `src/reap/settings/step.py`, `tests/fakes.py`, `tests/test_library_check.py`, `tests/test_library_commands.py`, `tests/test_library_step.py`, `tests/test_settings_artwork.py`

**Produces:** `library.step.ArtworkFolder(path, why, set_by)`; `check.would_fit(report, kind, storage, taken) -> bool`; `settings.artwork.Artwork`, `artwork_on`, `artwork_folder`, `artwork_missed`; `device.facts.removable_volumes`. `FolderMove.stays` names what reap never moves. Uses Task 1's `artwork` and `ARTWORK_FOLDER`.

- [ ] **Step 1: the tests.** Apply:

`````diff
diff --git a/tests/fakes.py b/tests/fakes.py
index 33d7966..42dbfc7 100644
--- a/tests/fakes.py
+++ b/tests/fakes.py
@@ -238,7 +238,7 @@ _QUIET = {
 class InstallingDevice(FakeDevice):
     """A FakeDevice whose successful installs show up in `pm list packages` and `dumpsys package`, as on a real
     device. A new install, not an upgrade, gets a new `firstInstallTime`: 2026-10-12 11:00:<n>, for the device's
-    n-th new install, and `userId=` 10000 + n, as Android numbers apps; its `targetSdk=` is the APK's. Grants take
+    n-th new install, and `userId=` 10000 + n, as Android numbers apps; its `targetSdk=` and `requested permissions:` are the APK's. Grants take
     effect as on a device: `pm grant` adds the permission to the app's `dumpsys package` as granted, and `appops set`
     changes what `appops get` shows for that app and op. The settings step's other commands get the quiet answers in
     `_QUIET`. A handler a test sets comes before all of these.
@@ -284,10 +284,12 @@ class InstallingDevice(FakeDevice):
         if result.ok:
             if info.package not in self.packages:
                 self.new_installs += 1
+                asks = "".join(f"      {permission.name}\n" for permission in info.permissions)
                 self.dumpsys[info.package] = (
                     f"    userId={10000 + self.new_installs}\n"
                     f"    versionCode={info.version_code} minSdk={info.min_sdk} targetSdk={info.target_sdk}\n"
                     f"    versionName={info.version_name}\n    firstInstallTime=2026-10-12 11:00:{self.new_installs:02d}\n"
+                    + (f"    requested permissions:\n{asks}" if asks else "")
                 )
             self.packages[info.package] = info.version_code
         return result
diff --git a/tests/test_library_check.py b/tests/test_library_check.py
index 5647a6a..7c0b42e 100644
--- a/tests/test_library_check.py
+++ b/tests/test_library_check.py
@@ -1,8 +1,8 @@
 import json
 
-from reap.library.check import LEAST, MOST, disagreement, duration, largest, room, size
+from reap.library.check import LEAST, MOST, disagreement, duration, largest, room, size, would_fit
 from reap.library.report import read_report
-from tests.fakelibrary import CARD, GB, INTERNAL, files, games, report
+from tests.fakelibrary import CARD, GB, INTERNAL, artwork, files, games, report
 
 FOLDERS = {"nintendo_snes": "snes", "sony_playstation": "psx"}
 
@@ -45,6 +45,13 @@ def test_what_fits_to_the_byte_has_nothing_spare_and_one_more_is_short():
     assert room(read(games("nintendo_snes", "snes", 392 * GB + 1)), "games", {}).spare == -1
 
 
+def test_the_whole_of_a_kind_has_to_fit_the_other_storage():
+    got = read(artwork("snes", "nintendo_snes", 95 * GB, 1 * GB, root=f"{CARD}/ES-DE/downloaded_media"))  # part of it on the card
+    assert would_fit(got, "artwork", "internal", {})
+    assert not would_fit(got, "artwork", "internal", {"internal": 1})
+    assert not would_fit(read(artwork("snes", "nintendo_snes", 1), card=None), "artwork", "card", {})
+
+
 def test_the_largest_go_by_what_is_still_to_send_until_they_make_up_the_lack():
     got = read(*[games(f"s{n}", f"s{n}", 100 * GB, n * GB) for n in range(9)])
     assert [each.system for each in largest(got, 1)] == ["s8", "s7", "s6"] and LEAST == 3
diff --git a/tests/test_library_commands.py b/tests/test_library_commands.py
index beed43b..5f06b27 100644
--- a/tests/test_library_commands.py
+++ b/tests/test_library_commands.py
@@ -6,12 +6,14 @@ import json
 import pytest
 
 from reap import cli
+from reap.errors import DeviceError
 from reap.library.tool import Ended
 from tests.apkbuild import make_apk
 from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, Watched, artwork, files, games, refusal, report
 from tests.fakes import FakeAdb, FakeDevice, InstallingDevice, device_props
 from tests.test_doctor import run_doctor
 from tests.test_plan_apply_commands import run, web
+from tests.test_settings_formats import ES
 
 ESDE, PSP = "org.es_de.frontend", "sony_playstation_portable"
 CONFIG = f"""
@@ -55,6 +57,46 @@ def test_plan_lists_the_copies_around_the_settings(ws):
     assert [call["serial"] for call in ws.calls] == ["FAKE1", "FAKE1"]
 
 
+def unopened(ws):
+    """A device with a card and an ES-DE that has never been opened, `library.artwork: card` in the config."""
+    config = ws.root / "config.yaml"
+    config.write_text(config.read_text(encoding="utf-8").replace("library: {", "library: {artwork: card, "), encoding="utf-8")
+    dev = device()
+    dev.on("sm list-volumes public", lambda command: "public:179,1 mounted 1234-ABCD\n")
+    asks = (("android.permission.MANAGE_EXTERNAL_STORAGE", None),)
+    (ws.root / "extra-apks" / "ES-DE.apk").write_bytes(make_apk(ESDE, 1, target_sdk=34, permissions=asks))
+    run(ws.root, ["apply", "--yes", "--no-library"], dev, web())  # installs ES-DE; it has never been opened
+    return dev
+
+
+def test_library_artwork_on_a_new_device_takes_the_apply_after_es_de_was_opened(ws):
+    dev = unopened(ws)
+    _, text = run(ws.root, ["apply", "--yes"], dev, web())
+    assert "library: artwork isn't copied: library.artwork puts it on the card, and esde makes es_settings.xml" in text
+    assert ws.copied == ["bios", "roms"]  # the games don't wait for it
+    dev.remote_files[f"{INTERNAL}/ES-DE/settings/es_settings.xml"] = ES
+    _, text = run(ws.root, ["apply", "--yes"], dev, web())
+    assert ws.copied == ["bios", "roms", "media"] and "ok    library: artwork for 1 system copied" in text
+    assert f"-> {CARD}/ES-DE/downloaded_media" in library_lines(text)[0]
+    assert f'"MediaDirectory" value="{CARD}/ES-DE/downloaded_media"'.encode() in dev.remote_files[f"{INTERNAL}/ES-DE/settings/es_settings.xml"]
+    assert [call["argv"][-2:] for call in ws.calls if "media" in call["argv"]] == [["--esde-dir", "sd"]] * 3
+    _, text = run(ws.root, ["plan"], dev, web())
+    assert library_lines(text) == [] and "MediaDirectory" not in text
+
+
+def test_artwork_isnt_copied_where_es_de_wasnt_told_to_look(ws):
+    dev = unopened(ws)
+    dev.remote_files[f"{INTERNAL}/ES-DE/settings/es_settings.xml"] = ES
+
+    def refused(command):
+        raise DeviceError("cp: Permission denied")
+    dev.on("cp ", refused)
+    code, text = run(ws.root, ["apply", "--yes"], dev, web())
+    assert code == 1 and "media" not in ws.copied
+    assert (f"  FAIL  library: artwork for 1 system (1.0 GB) to {CARD}/ES-DE/downloaded_media not copied: esde doesn't look there yet, since"
+            " es_settings.xml wasn't written; run plan again") in text
+
+
 def applied(text):
     """What `apply` printed after its plan."""
     return text.split("\nTHOR0001:\n")[1].splitlines()
diff --git a/tests/test_library_step.py b/tests/test_library_step.py
index 13ce70e..e9691d3 100644
--- a/tests/test_library_step.py
+++ b/tests/test_library_step.py
@@ -12,7 +12,7 @@ from reap.config.resolve import resolve
 from reap.context import Context
 from reap.device.facts import read_facts
 from reap.library import record, tool as caller
-from reap.library.step import LibraryFilesStep, LibraryGamesStep
+from reap.library.step import ArtworkFolder, LibraryFilesStep, LibraryGamesStep
 from reap.run import Asked, Outcome, StepPlan
 from reap.workspace import Workspace
 from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, Watched, artwork, files, games, refusal, report
@@ -29,9 +29,9 @@ def tool(tmp_path):
     return FakeLibrary(tmp_path)
 
 
-def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA, snes="", psx=""):
+def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA, set_by=None, snes="", psx=""):
     """Both steps' plans with the SNES and the PlayStation on, and what went to the error stream. `media` is ES-DE's artwork
-    folder; `snes` and `psx` are the sets picked."""
+    folder, and `set_by` the line that names it; `snes` and `psx` are the sets picked."""
     picked = [f", library: {{set: {name}}}" if name else "" for name in (snes, psx)]
     (tmp_path / "config.yaml").write_text(
         f"systems: {{nintendo_snes: {{enabled: true{picked[0]}}}, sony_playstation: {{enabled: true{picked[1]}}}}}\n{folders}"
@@ -42,7 +42,7 @@ def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA, snes="", psx
     facts = read_facts(device)
     run = SimpleNamespace(ctx=ctx, device=device, facts=facts, values=resolve(builtin, user, facts).values)
     first = LibraryFilesStep().plan(run, {})
-    last = LibraryGamesStep(artwork=lambda run, earlier: (media, "no frontend")).plan(run, {"library files": first})
+    last = LibraryGamesStep(artwork=lambda run, earlier: ArtworkFolder(media, "no frontend", set_by)).plan(run, {"library files": first})
     assert not [command for command in device.commands if command != "getprop"]  # the tool asks the device, not reap
     return SimpleNamespace(first=first, last=last, run=run, said=ctx.err.getvalue())
 
@@ -389,11 +389,34 @@ def test_a_set_the_library_hasnt_is_the_tools_to_refuse(tmp_path, tool):
     assert got.problems == ["library: your copy tool refuses: sony_playstation has no `huge` ROM directory"] and not got.changes
 
 
-def test_artwork_that_doesnt_fit_is_a_warning(tmp_path, tool):
-    tool.answers(report(artwork("psx", "sony_playstation", 19 * GB), internal=12 * GB))
-    got = plans(tmp_path, tool).last
-    assert got.lines == [f"  {'warning':<16} library: artwork (19.0 GB) doesn't fit internal storage (12.0 GB free, keeping 10): not copied"]
-    assert got.problems == [] and not got.changes
+FULL = f"  {'warning':<16} library: artwork (19.0 GB) doesn't fit internal storage (12.0 GB free, keeping 10): not copied"
+
+
+def test_artwork_that_doesnt_fit_is_a_warning_with_the_line_that_moves_it(tmp_path, tool):
+    def said(roms, **given):
+        tool.answers(report(games("nintendo_snes", "snes", roms), artwork("psx", "sony_playstation", 19 * GB), internal=12 * GB))
+        got = plans(tmp_path, tool, **given).last
+        assert "media" not in tool.copied and not [copying for copying in got.data.copies if copying.kind == "artwork"]
+        return got.lines[-1]
+    assert said(373 * GB) == f"{FULL}. It fits the card: library.artwork: card"  # the 19 GB the games leave, to the byte
+    assert said(374 * GB) == FULL
+    assert said(431 * GB) == FULL  # the games don't fit there either: artwork would only wait for them
+    assert said(GB, set_by="apps.esde.raw") == f"{FULL}. It fits the card, and apps.esde.raw says where it goes"
+
+
+def test_artwork_that_doesnt_fit_the_card_can_go_to_internal_storage(tmp_path, tool):
+    tool.answers(report(artwork("psx", "sony_playstation", 19 * GB), card=12 * GB))
+    [line] = plans(tmp_path, tool, media=CARD_MEDIA).last.lines
+    assert line.endswith("doesn't fit the card (12.0 GB free, keeping 10): not copied. It fits internal storage: library.artwork: internal")
+
+
+def test_artwork_es_de_doesnt_look_for_yet_isnt_copied(tmp_path, tool):
+    tool.answers(report(games("nintendo_snes", "snes", GB), artwork("snes", "nintendo_snes", GB)))
+    got = plans(tmp_path, tool)
+    step = LibraryGamesStep(artwork=None, missed=lambda run, earlier: "it looks elsewhere")
+    assert step.apply(got.run, got.last, {})[1:] == [
+        Outcome(False, f"library: artwork for 1 system (1.0 GB) to {MEDIA} not copied: it looks elsewhere")]
+    assert tool.copied == ["roms"]
 
 
 def test_a_device_with_no_card_shares_internal_storage_between_the_three(tmp_path, tool):
@@ -430,8 +453,15 @@ def test_one_systems_folder_that_differs_names_both(tmp_path, tool):
 def test_artwork_the_tool_cant_put_where_es_de_looks_is_a_note(tmp_path, tool):
     tool.answers(report(artwork("snes", "nintendo_snes", GB)))
     got = plans(tmp_path, tool, media=f"{INTERNAL}/Media").last
-    assert got.notes == [f"library: your copy tool puts artwork in {MEDIA} and ES-DE looks in {INTERNAL}/Media: not copied"]
-    assert got.problems == [] and not got.changes
+    says = f"library: artwork isn't copied: ES-DE looks in {INTERNAL}/Media, and your copy tool puts it in {MEDIA}"
+    assert got.notes == [f"{says}. library.artwork: internal points ES-DE there"] and got.problems == [] and not got.changes
+    assert plans(tmp_path, tool, media=f"{INTERNAL}/Media", set_by="apps.esde.raw").last.notes == [says]
+    tool.answers(report(artwork("snes", "nintendo_snes", 3 * GB, GB)))
+    assert plans(tmp_path, tool, media=f"{INTERNAL}/Media").last.notes == [
+        f"{says}, where 2.0 GB of it is already. library.artwork: internal points ES-DE there"]
+    tool.answers(report(artwork("snes", "nintendo_snes", GB, root=f"{INTERNAL}/Pictures")))  # another tool's own folder
+    assert plans(tmp_path, tool, media=f"{INTERNAL}/Media").last.notes == [
+        f"library: artwork isn't copied: ES-DE looks in {INTERNAL}/Media, and your copy tool puts it in {INTERNAL}/Pictures"]
 
 
 def test_no_es_de_no_artwork(tmp_path, tool):
diff --git a/tests/test_settings_artwork.py b/tests/test_settings_artwork.py
index 321db25..c616abc 100644
--- a/tests/test_settings_artwork.py
+++ b/tests/test_settings_artwork.py
@@ -1,16 +1,34 @@
-"""Where ES-DE keeps its artwork, from the settings step's plan (reap.settings.artwork)."""
+"""Where ES-DE keeps its artwork, from the settings step's plan, and `library.artwork`, which moves it (reap.settings.artwork)."""
 
 import pytest
 
-from reap.settings.artwork import artwork_folder
+from reap.errors import DeviceError
+from reap.install.grants import Grant
+from reap.library.step import ArtworkFolder, LibraryPlan
+from reap.run import Outcome, StepPlan
+from reap.settings.artwork import artwork_folder, artwork_missed
+from reap.settings.step import SettingsStep
 from tests.test_settings_formats import ES
-from tests.test_settings_step import ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, nova_device, planned
+from tests.test_settings_step import ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, nova_device, planned, set_lines
 
+CARD_MEDIA = "/storage/1234-ABCD/ES-DE/downloaded_media"
 
-def esde(tmp_path, dev, outcome="unchanged", config=""):
+
+def set_up(tmp_path, dev, outcome="unchanged", config="", library=None, move_files=False):
+    """ES-DE's settings step on a device, in a run whose library's steps come with `library`, where that is given."""
     apps = [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))]
-    b = bench(tmp_path, dev, apps, config=f"apps: {{obtainium: {{install: false}}, esde: {{{config}}}}}\n")
-    return artwork_folder(b.run, b.step.plan(b.run, b.earlier))[0]
+    b = bench(tmp_path, dev, apps, grants=[Grant(ESDE, "appop", "MANAGE_EXTERNAL_STORAGE")], step=SettingsStep(move_files=move_files),
+              config=f"apps: {{obtainium: {{install: false}}, esde: {{{config}}}}}\n"
+                     + (f"library: {{command: copy-library, {library}}}\n" if library is not None else ""))
+    if library is not None:
+        b.earlier["library files"] = StepPlan("library files", data=LibraryPlan())
+    b.plan = b.step.plan(b.run, b.earlier)
+    b.folder = artwork_folder(b.run, b.plan)
+    return b
+
+
+def esde(tmp_path, dev, **given):
+    return set_up(tmp_path, dev, **given).folder.path
 
 
 @pytest.fixture
@@ -56,7 +74,112 @@ def test_before_it_has_ever_been_opened(tmp_path):
 
 def test_no_frontend_and_one_reap_doesnt_set_up_are_told_apart(tmp_path, opened):
     b = bench(tmp_path / "a", nova_device(), [])
-    assert artwork_folder(b.run, b.step.plan(b.run, b.earlier)) == (None, "this device has no ES-DE")
+    assert artwork_folder(b.run, b.step.plan(b.run, b.earlier)) == ArtworkFolder(None, "this device has no ES-DE")
     b = bench(tmp_path / "b", opened, [])
-    folder, why = artwork_folder(b.run, b.step.plan(b.run, b.earlier))
-    assert folder is None and why.startswith("esde is on this device and reap isn't setting it up")
+    folder = artwork_folder(b.run, b.step.plan(b.run, b.earlier))
+    assert folder.path is None and folder.why.startswith("esde is on this device and reap isn't setting it up")
+
+
+@pytest.fixture
+def carded(opened):
+    """The same Nova with an SD card in."""
+    opened.on("sm list-volumes public", lambda command: "public:179,1 mounted 1234-ABCD\n")
+    return opened
+
+
+def media_lines(b):
+    return [line for line in set_lines(b.plan) if "MediaDirectory" in line]
+
+
+def test_library_artwork_points_es_de_at_the_card_with_es_de_closed(tmp_path, carded):
+    carded.remote_files[f"{STORAGE}/ES-DE/downloaded_media/snes/covers/a.png"] = b"a"
+    b = set_up(tmp_path, carded, library="artwork: card", move_files=True)
+    [line] = media_lines(b)
+    assert line.endswith(f"'' -> '{CARD_MEDIA}'   (library.artwork)") and b.folder == ArtworkFolder(CARD_MEDIA)
+    assert (f"  {'warning':<16} {'esde':<14} 1 item in {STORAGE}/ES-DE/downloaded_media won't be seen after the change;"
+            " reap never moves artwork") in b.plan.lines
+    before = len(carded.commands)
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert all(outcome.ok for outcome in outcomes) and artwork_missed(b.run, b.plan) is None
+    assert f'<string name="MediaDirectory" value="{CARD_MEDIA}" />'.encode() in carded.remote_files[ES_SETTINGS]
+    did = carded.commands[before:]
+    assert did.index(f"mkdir -p {CARD_MEDIA}") < did.index(f"am force-stop {ESDE}") < did.index(f"cp {ES_SETTINGS}.reap-tmp {ES_SETTINGS}")
+    assert not [command for command in did if command.startswith("mv ")]
+    again = set_up(tmp_path, carded, library="artwork: card")
+    assert media_lines(again) == [] and again.folder.path == CARD_MEDIA and not [line for line in again.plan.lines if "won't be seen" in line]
+
+
+def test_library_artwork_brings_it_back_to_internal_storage(tmp_path, opened):
+    opened.remote_files[ES_SETTINGS] = ES + f'<string name="MediaDirectory" value="{CARD_MEDIA}" />\n'.encode()
+    b = set_up(tmp_path, opened, library="artwork: internal")
+    [line] = media_lines(b)
+    assert line.endswith(f"'{CARD_MEDIA}' -> '{STORAGE}/ES-DE/downloaded_media'   (library.artwork)")
+    assert b.folder.path == f"{STORAGE}/ES-DE/downloaded_media"
+    assert "sm list-volumes public" not in opened.commands
+
+
+@pytest.mark.parametrize("held", [b"", b'<string name="MediaDirectory" value="/sdcard/es-de/downloaded_media/" />\n'])
+def test_where_es_de_looks_there_already_nothing_is_written(tmp_path, opened, held):
+    opened.remote_files[ES_SETTINGS] = ES + held
+    b = set_up(tmp_path, opened, library="artwork: internal")
+    assert media_lines(b) == [] and b.folder.path is not None
+
+
+def test_until_es_de_was_opened_the_artwork_waits(tmp_path):
+    dev = nova_device()
+    dev.on("sm list-volumes public", lambda command: "public:179,1 mounted 1234-ABCD\n")
+    b = set_up(tmp_path / "a", dev, outcome="install", library="artwork: card")
+    assert b.folder.path is None and b.folder.why == (
+        "library.artwork puts it on the card, and esde makes es_settings.xml, which says so, when you first open it: open esde, then run"
+        " reap apply again")
+    assert not b.plan.problems
+    b = set_up(tmp_path / "b", dev, outcome="install", library="artwork: internal")  # where ES-DE will look by itself
+    assert b.folder == ArtworkFolder(f"{STORAGE}/ES-DE/downloaded_media")
+
+
+def test_a_settings_file_reap_cant_read_holds_the_artwork_back(tmp_path, carded):
+    carded.remote_files[ES_SETTINGS] = b"<string name="
+    b = set_up(tmp_path, carded, library="artwork: card")
+    assert b.folder.path is None and b.folder.why == (
+        "library.artwork puts it on the card, and reap can't write esde's es_settings.xml, which says so, in this run")
+
+
+@pytest.mark.parametrize("volumes, why", [
+    ("", "library.artwork is card, and this device has no SD card"),
+    ("public:179,1 unmounted null\n", "library.artwork is card, and this device has no SD card"),
+    ("public:179,1 mounted 1234-ABCD\npublic:8,1 mounted 9ABC-0123\n",
+     "library.artwork is card, and this device has 2 removable volumes, /storage/1234-ABCD and /storage/9ABC-0123"),
+])
+def test_without_one_card_es_de_is_left_as_it_is(tmp_path, opened, volumes, why):
+    opened.on("sm list-volumes public", lambda command: volumes)
+    b = set_up(tmp_path, opened, library="artwork: card")
+    assert b.folder == ArtworkFolder(None, why) and media_lines(b) == [] and not b.plan.problems
+
+
+def test_a_raw_media_directory_stands_and_is_noted(tmp_path, carded):
+    b = set_up(tmp_path, carded, library="artwork: card", config="raw: {es_settings.xml: {MediaDirectory: /storage/1234-ABCD/Media}}")
+    assert b.folder == ArtworkFolder("/storage/1234-ABCD/Media", set_by="apps.esde.raw")
+    assert "esde library.artwork: apps.esde.raw sets MediaDirectory instead" in b.plan.notes
+    [line] = media_lines(b)
+    assert line.endswith("(apps.esde.raw)")
+
+
+def test_a_run_that_copies_no_artwork_leaves_es_de_alone(tmp_path, carded):
+    b = set_up(tmp_path, carded, library="artwork: card, copy: [games]")
+    assert media_lines(b) == []
+    del b.earlier["library files"]  # as with --no-library
+    b.run.values["library"]["copy"] = ["artwork"]
+    b.plan = b.step.plan(b.run, b.earlier)
+    assert media_lines(b) == [] and "sm list-volumes public" not in carded.commands
+
+
+def test_a_key_that_wasnt_written_is_seen_before_the_artwork_is_copied(tmp_path, carded):
+    b = set_up(tmp_path, carded, library="artwork: card")
+
+    def refused(command):
+        raise DeviceError("cp: Permission denied")
+    carded.on(f"cp {ES_SETTINGS}.reap-tmp", refused)
+    assert Outcome(False, "esde: es_settings.xml: cp: Permission denied") in b.step.apply(b.run, b.plan, b.earlier)
+    assert artwork_missed(b.run, b.plan) == "esde doesn't look there yet, since es_settings.xml wasn't written; run plan again"
+    del carded.remote_files[ES_SETTINGS]
+    assert artwork_missed(b.run, b.plan) is not None
`````

- [ ] **Step 2: see them fail.** `uv run --isolated --python 3.13 pytest -q tests/test_library_check.py tests/test_library_step.py tests/test_library_commands.py tests/test_settings_artwork.py tests/test_settings_step.py`: the new tests fail, or their module doesn't import.
- [ ] **Step 3: the code.** Apply:

`````diff
diff --git a/src/reap/device/facts.py b/src/reap/device/facts.py
index ca0caa7..8b2fd70 100644
--- a/src/reap/device/facts.py
+++ b/src/reap/device/facts.py
@@ -145,6 +145,30 @@ def package_info(dev: DeviceLike, package: str) -> PackageInfo | None:
     return parse_dumpsys_package(dev.shell(f"dumpsys package {package}"))
 
 
+@dataclass(frozen=True)
+class Volume:
+    """A removable volume, such as an SD card: its state in Android's words, and its folder, None where it isn't mounted."""
+
+    state: str
+    path: str | None
+
+
+def parse_volumes(output: str) -> tuple[Volume, ...]:
+    volumes = []
+    for line in output.splitlines():
+        words = line.split()
+        if len(words) == 3 and words[0].startswith("public:"):
+            _id, state, name = words
+            there = state in ("mounted", "mounted_ro") and name != "null"
+            volumes.append(Volume(state, f"/storage/{name}" if there else None))
+    return tuple(volumes)
+
+
+def removable_volumes(dev: DeviceLike) -> tuple[Volume, ...]:
+    """The SD cards and USB sticks Android knows (docs/topics/settings.md#a-folder-on-the-sd-card)."""
+    return parse_volumes(dev.shell("sm list-volumes public"))
+
+
 def uri_to_path(uri: str) -> str | None:
     """A folder-picker grant's folder on the device: a tree URI of the external storage provider, on the primary
     volume or an SD card, its path decoded. Any other URI, or any other volume, is None: reap never guesses a path
diff --git a/src/reap/library/check.py b/src/reap/library/check.py
index ad95515..0a7a7f0 100644
--- a/src/reap/library/check.py
+++ b/src/reap/library/check.py
@@ -46,6 +46,12 @@ def room(report: Report, kind: str, taken: Mapping[str, int]) -> Room:
     return Room(name, sum(each.send_bytes for each in transfers), storage.free - taken.get(name, 0), storage.keep_free)
 
 
+def would_fit(report: Report, kind: str, storage: str, taken: Mapping[str, int]) -> bool:
+    """Whether the whole of a kind would fit another storage than the one it goes to."""
+    other = report.storages.get(storage)
+    return other is not None and other.free - taken.get(storage, 0) - other.keep_free >= sum(each.bytes for each in report.of(kind))
+
+
 def largest(report: Report, lacking: int) -> list[Transfer]:
     """The systems whose games take the most of what is still to send, until they come to the bytes `lacking`: LEAST of them at
     least, where there are as many, and MOST at most."""
diff --git a/src/reap/library/step.py b/src/reap/library/step.py
index b39eb4a..64ebe6f 100644
--- a/src/reap/library/step.py
+++ b/src/reap/library/step.py
@@ -9,11 +9,11 @@ from dataclasses import dataclass, field
 from pathlib import Path
 
 from reap.appdata import Apps
-from reap.config.library import Library, library_of
-from reap.config.paths import volume_of, your_folder
+from reap.config.library import ARTWORK_FOLDER, Library, library_of
+from reap.config.paths import alike, volume_of, your_folder
 from reap.errors import LibraryError
 from reap.library import record
-from reap.library.check import Room, disagreement, duration, largest, room, size
+from reap.library.check import Room, disagreement, duration, largest, room, size, would_fit
 from reap.library.report import MISSING, NO_PLACE, NONE_IN_LIBRARY, Refusal, Report, Transfer
 from reap.library.tool import ask, copy
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
@@ -54,6 +54,16 @@ class LibraryPlan:
     system_files: tuple[str, dict[str, int]] | None = None
 
 
+@dataclass(frozen=True)
+class ArtworkFolder:
+    """Where ES-DE looks for its artwork once the settings step has run, or None and `why` none is to be copied. `set_by` is the
+    line of your config that names the folder itself, which `library.artwork` doesn't beat."""
+
+    path: str | None
+    why: str = ""
+    set_by: str | None = None
+
+
 def _count(number: int, what: str) -> str:
     return f"{number:,} {what}{'' if number == 1 else 's'}"
 
@@ -309,10 +319,14 @@ def _something_to_do(earlier: dict[str, StepPlan]) -> bool:
 class LibraryGamesStep(_LibraryStep):
     name = "library games"
 
-    def __init__(self, artwork: Callable[[DeviceRun, dict[str, StepPlan]], tuple[str | None, str]], apps: Apps | None = None):
-        """`artwork` gives ES-DE's artwork folder from the earlier steps' plans, or None and why there is none."""
+    def __init__(
+        self, artwork: Callable[[DeviceRun, dict[str, StepPlan]], ArtworkFolder], apps: Apps | None = None,
+        missed: Callable[[DeviceRun, dict[str, StepPlan]], str | None] = lambda run, earlier: None,
+    ):
+        """`artwork` gives ES-DE's artwork folder from the earlier steps' plans. `missed` says, in `apply`, why ES-DE doesn't look there
+        though the plan had it pointed there, or None when it does."""
         super().__init__(apps)
-        self._artwork_folder = artwork
+        self._artwork_folder, self._missed = artwork, missed
 
     def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
         files: StepPlan = earlier["library files"]
@@ -321,11 +335,11 @@ class LibraryGamesStep(_LibraryStep):
         library, kinds, plan = self._start(run, "games", "artwork")
         if not kinds:
             return plan
-        artwork, why = self._artwork_folder(run, earlier) if "artwork" in kinds else (None, "")
-        if "artwork" in kinds and artwork is None:
+        artwork = self._artwork_folder(run, earlier) if "artwork" in kinds else ArtworkFolder(None)
+        if "artwork" in kinds and artwork.path is None:
             kinds.remove("artwork")
-            plan.notes.append(f"library: artwork isn't copied: {why}")
-        on = None if artwork is None else "internal" if volume_of(artwork) == "primary" else "card"
+            plan.notes.append(f"library: artwork isn't copied: {artwork.why}")
+        on = None if artwork.path is None else "internal" if volume_of(artwork.path) == "primary" else "card"
         report = self._ask(run, plan, library, kinds, on) if kinds else None
         if report is None:
             return plan
@@ -336,7 +350,7 @@ class LibraryGamesStep(_LibraryStep):
             going = self._files_or_games(plan, "games", root, "settings.folders.roms", table, taken)
         for storage, count in plan.data.taken.items():
             taken[storage] = taken.get(storage, 0) + count
-        if artwork is not None:
+        if artwork.path is not None:
             self._artwork(plan, artwork, table, taken, going)
         if plan.data.copies and _something_to_do(earlier):
             what = _names([WORDS[copying.kind] for copying in plan.data.copies])
@@ -346,24 +360,44 @@ class LibraryGamesStep(_LibraryStep):
         return plan
 
     def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
-        return self._copy(run, plan, " What is listed above is yours to do meanwhile." if _something_to_do(earlier) else "")
+        artwork = [copying for copying in plan.data.copies if copying.kind == "artwork"]
+        why = self._missed(run, earlier) if artwork else None
+        held = artwork if why is not None else []
+        plan.data.copies = [copying for copying in plan.data.copies if copying not in held]
+        done = self._copy(run, plan, " What is listed above is yours to do meanwhile." if _something_to_do(earlier) else "")
+        return done + [Outcome(False, f"library: {copying.text} not copied: {why}") for copying in held]
 
-    def _artwork(self, plan: StepPlan, root: str, table: dict[str, str], taken: dict[str, int], going: bool) -> None:
-        """The artwork: a note where the tool can't fill ES-DE's folder, a warning where it has no room. On the games' storage
-        it waits for them (`going`: nothing stands in their way)."""
+    def _artwork(self, plan: StepPlan, folder: ArtworkFolder, table: dict[str, str], taken: dict[str, int], going: bool) -> None:
+        """The artwork: a note where the tool can't fill ES-DE's folder, a warning where it has no room, each with the line that
+        would help. On the games' storage it waits for them (`going`: nothing stands in their way)."""
         report = plan.data.report
-        if (differ := disagreement(report, "artwork", root, table)) is not None:
-            plan.notes.append(f"library: your copy tool puts artwork in {differ[0]} and ES-DE looks in {differ[1]}: not copied")
+        if (differ := disagreement(report, "artwork", folder.path, table)) is not None:
+            plan.notes.append(self._elsewhere(report, *differ, folder.set_by))
             return
         if not any(each.send_files for each in report.of("artwork")):
             return
         here = room(report, "artwork", taken)
-        why = None
-        if not going and here.storage in {each.storage for each in report.of("games")}:
+        held = set() if going else {each.storage for each in report.of("games")}  # where the games are to go, and can't
+        why, fix = None, ""
+        if here.storage in held:
             why = f"waits for the games, which aren't copied to {ON[here.storage]}"
         elif here.spare < 0:
             why = f"doesn't fit {ON[here.storage]} ({_free(here)})"
+            other = "internal" if here.storage == "card" else "card"
+            if other not in held and would_fit(report, "artwork", other, taken):
+                fix = f". It fits {ON[other]}: library.artwork: {other}" if folder.set_by is None else (
+                    f". It fits {ON[other]}, and {folder.set_by} says where it goes")
         if why is not None:
-            plan.lines.append(f"  {'warning':<16} library: artwork ({size(here.need)}) {why}: not copied")
+            plan.lines.append(f"  {'warning':<16} library: artwork ({size(here.need)}) {why}: not copied{fix}")
             return
-        self._list(plan, "artwork", root, here)
+        self._list(plan, "artwork", folder.path, here)
+
+    def _elsewhere(self, report: Report, theirs: str, ours: str, set_by: str | None) -> str:
+        """The note on artwork the tool puts elsewhere than ES-DE looks: where, how much is there already, and the line that points
+        ES-DE at it."""
+        transfers = report.of("artwork")
+        storage, there = transfers[0].storage, sum(each.bytes - each.send_bytes for each in transfers)
+        text = f"library: artwork isn't copied: ES-DE looks in {ours}, and your copy tool puts it in {theirs}"
+        text += f", where {size(there)} of it is already" if there else ""
+        fixes = set_by is None and alike(theirs) == alike(f"{report.storages[storage].root}/{ARTWORK_FOLDER}")
+        return text + (f". library.artwork: {storage} points ES-DE there" if fixes else "")
diff --git a/src/reap/pipeline.py b/src/reap/pipeline.py
index e1e2d0b..22075f2 100644
--- a/src/reap/pipeline.py
+++ b/src/reap/pipeline.py
@@ -16,7 +16,7 @@ from reap.library.step import LibraryFilesStep, LibraryGamesStep
 from reap.obtainium.step import ObtainiumImportStep
 from reap.pack.fetch import fetch_pack
 from reap.run import Asked, DeviceRun, Outcome, Step, StepPlan
-from reap.settings.artwork import artwork_folder
+from reap.settings.artwork import artwork_folder, artwork_missed
 from reap.settings.step import SettingsStep
 from reap.state import DeviceState
 
@@ -56,7 +56,10 @@ def default_steps(ctx, args) -> list[Step]:
         *([LibraryFilesStep()] if library else []),
         SettingsStep(move_files=getattr(args, "move_files", False)),
         ObtainiumImportStep(reimport=getattr(args, "reimport", False)),
-        *([LibraryGamesStep(artwork=lambda run, earlier: artwork_folder(run, earlier["settings"]))] if library else []),
+        *([LibraryGamesStep(
+            artwork=lambda run, earlier: artwork_folder(run, earlier["settings"]),
+            missed=lambda run, earlier: artwork_missed(run, earlier["settings"]),
+        )] if library else []),
     ]
 
 
diff --git a/src/reap/settings/artwork.py b/src/reap/settings/artwork.py
index cb6ab49..c1b7afb 100644
--- a/src/reap/settings/artwork.py
+++ b/src/reap/settings/artwork.py
@@ -1,47 +1,131 @@
-"""Where a frontend keeps its artwork (docs/topics/library.md#how-the-two-tools-stay-in-step), which the library's games step
-compares with where your copy tool puts it. reap moves nothing there: the folder is ES-DE's to name."""
+"""Where a frontend keeps its artwork (docs/topics/library.md#where-the-artwork-goes): the folder the library's games step has your
+copy tool fill, and `library.artwork`, which points the frontend at one on the storage you name. reap moves no artwork."""
 
 from __future__ import annotations
 
 from reap.appdata import Apps
+from reap.config.library import ARTWORK_FOLDER, library_of
+from reap.config.paths import PRIMARY, alike, volume_of
+from reap.device.adb import DeviceLike
+from reap.device.facts import removable_volumes
+from reap.errors import DeviceError
+from reap.library.step import ON, ArtworkFolder
 from reap.run import DeviceRun, StepPlan
 from reap.settings.files import AppWork, Reads
+from reap.settings.formats import FormatError, parse
+from reap.settings.moving import _left
 from reap.settings.places import _base, _holding, _under, data_place
+from reap.settings.wanted import KeyChange
 
 ARTWORK = "downloaded_media"  # the place a frontend's stored scan gives its artwork folder
+LINE = "library.artwork"
 
 
-def _artwork(reads: Reads, work: AppWork) -> str | None:
-    """The folder a key of the app's names, by your config where that sets it, else by the app's file; else the one in its data
-    folder: where that is, or will be once you've picked it, or, for an app never opened, where the app makes it. None for an
-    app with no such place."""
-    place = reads.facts.places.get(ARTWORK)
-    if place is None:
-        return None
-    keys = [(mover.file, mover.key) for mover in place.moved_by if mover.by == "key"]
-    yours = next((change.value for change in work.raw if (change.file, change.key) in keys), None)
-    located = reads.located(ARTWORK)
-    if yours is None and located.how == "key":
-        return located.path
-    data = data_place(reads.facts)
-    folder = work.moving.get(data) or reads.located(data).path
-    if folder is None:
-        default = _holding(reads.ctx, reads.facts.places[data])
-        folder = _under(_base(reads.ctx, default.base, frozenset({data}))[0], default.path)
-    if yours:  # an empty one is the app's own folder again
-        return yours if yours.startswith("/") else f"{folder}/{yours}"
-    return _under(folder, place.at[0].path)
-
-
-def artwork_folder(run: DeviceRun, plan: StepPlan) -> tuple[str | None, str]:
-    """The artwork folder of the frontend in a settings plan; None, with why, where there is none. A frontend reap doesn't set
-    up may still be on the device."""
+def artwork_on(run: DeviceRun, earlier: dict[str, StepPlan]) -> str | None:
+    """The storage `library.artwork` names, in a run that copies artwork: with --no-library the library's steps aren't in it."""
+    library = library_of(run.values) if "library files" in earlier else None
+    return library.artwork if library is not None and "artwork" in library.copy else None
+
+
+def _card(dev: DeviceLike) -> str:
+    """The folder of the device's one mounted card; a DeviceError, worded to follow "library.artwork is card, and", where there isn't one."""
+    mounted = [volume.path for volume in removable_volumes(dev) if volume.path is not None]
+    if len(mounted) != 1:
+        raise DeviceError(f"this device has {f'{len(mounted)} removable volumes, ' + ' and '.join(mounted) if mounted else 'no SD card'}")
+    return mounted[0]
+
+
+class Artwork:
+    """One app's artwork folder, for an app with a place for it. `change` is the key that points the app at the storage `on`,
+    where `library.artwork` names one and the app looks elsewhere now; it goes with the app's other keys, and `folder` then says where
+    the app looks once this run is over."""
+
+    def __init__(self, dev: DeviceLike, reads: Reads, work: AppWork, on: str | None):
+        self._reads, self._work, self._on = reads, work, on
+        self.change: KeyChange | None = None
+        self._refused: str | None = None
+        place = reads.facts.places.get(ARTWORK)
+        self._keys = [(mover.file, mover.key) for mover in place.moved_by if mover.by == "key"] if place is not None else []
+        self._yours = next((change.value for change in work.raw if (change.file, change.key) in self._keys), None)
+        if on is None or not self._keys:
+            return
+        file, key = self._keys[0]
+        if self._yours is not None:
+            work.notes.append(f"{work.key} {LINE}: apps.{work.key}.raw sets {'/'.join(key)} instead")
+            return
+        try:
+            root = PRIMARY if on == "internal" else _card(dev)
+        except DeviceError as exc:
+            self._refused = f"{LINE} is {on}, and {exc}"
+            return
+        target = f"{root}/{ARTWORK_FOLDER}"
+        if alike(self._now()) == alike(target):
+            return
+        volume, access = volume_of(target), reads.ctx.access
+        if not (access.can_read(volume) and access.can_write(volume)):
+            self._refused = f"{LINE} is {on}, and {work.key} can't read and write on {ON[on]}"
+            return
+        self.change = KeyChange(file, key, target, LINE, folder=target, why=LINE)
+        _left(reads, work, ARTWORK, reads.located(ARTWORK), self.change, {}, False)  # what it leaves there is warned about
+
+    def _now(self) -> str:
+        """The folder a key of the app's names, by your config where that sets it, else by the app's file; else the one in its data
+        folder: where that is, or will be once you've picked it, or, for an app never opened, where the app makes it."""
+        reads = self._reads
+        located = reads.located(ARTWORK)
+        if self._yours is None and located.how == "key":
+            return located.path
+        data = data_place(reads.facts)
+        folder = self._work.moving.get(data) or reads.located(data).path
+        if folder is None:
+            default = _holding(reads.ctx, reads.facts.places[data])
+            folder = _under(_base(reads.ctx, default.base, frozenset({data}))[0], default.path)
+        if self._yours:  # an empty one is the app's own folder again
+            return self._yours if self._yours.startswith("/") else f"{folder}/{self._yours}"
+        return _under(folder, reads.facts.places[ARTWORK].at[0].path)
+
+    def folder(self) -> ArtworkFolder | None:
+        """Where the app looks once the files in its work are written; None for an app with no place for artwork. Until its first
+        run has made the file its key is in, the artwork waits: copied before, it would be where the app doesn't look."""
+        app = self._work.key
+        if ARTWORK not in self._reads.facts.places:
+            return None
+        if self._refused is not None:
+            return ArtworkFolder(None, self._refused)
+        if self.change is None:
+            return ArtworkFolder(self._now(), set_by=f"apps.{app}.raw" if self._yours is not None else None)
+        if any(file.present and self.change in file.changes for file in self._work.files):
+            return ArtworkFolder(self.change.value)
+        if self._work.first_run is not None or self._work.setup is not None:
+            rest = f"{app} makes {self.change.file}, which says so, when you first open it: open {app}, then run reap apply again"
+        else:
+            rest = f"reap can't write {app}'s {self.change.file}, which says so, in this run"
+        return ArtworkFolder(None, f"{LINE} puts it on {ON[self._on]}, and {rest}")
+
+
+def artwork_folder(run: DeviceRun, plan: StepPlan) -> ArtworkFolder:
+    """The artwork folder of the frontend in a settings plan, or why there is none. A frontend reap doesn't set up may still be on
+    the device."""
     for work in plan.data.apps:
         if work.artwork is not None:
-            return work.artwork, ""
+            return work.artwork
     apps = Apps()
     for app, spec in run.values["apps"].items():
         if spec.get("package") in run.installed and (stored := apps.stored(app)) is not None and ARTWORK in stored.facts.places:
-            return None, (f"{app} is on this device and reap isn't setting it up, so it doesn't know where its artwork goes;"
-                          f" apps.{app}.install: true, with its APK in extra-apks/, has reap set it up")
-    return None, "this device has no ES-DE"
+            return ArtworkFolder(None, f"{app} is on this device and reap isn't setting it up, so it doesn't know where its artwork goes;"
+                                       f" apps.{app}.install: true, with its APK in extra-apks/, has reap set it up")
+    return ArtworkFolder(None, "this device has no ES-DE")
+
+
+def artwork_missed(run: DeviceRun, plan: StepPlan) -> str | None:
+    """Once the settings step has run: why the frontend doesn't look where `library.artwork` was to point it, as its file has it now;
+    None where it does, and where the plan had nothing to change."""
+    for work in plan.data.apps:
+        for file, change in [(file, change) for file in work.files for change in file.changes if change.label == LINE]:
+            try:
+                there = parse(file.format, run.device.read(file.path)).get(change.key)
+            except (DeviceError, FormatError):
+                there = None
+            if there is None or alike(there) != alike(change.value):
+                return f"{work.key} doesn't look there yet, since {file.shown} wasn't written; run plan again"
+    return None
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 8886d65..8825ffa 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -15,6 +15,7 @@ from pathlib import Path
 from reap.appdata import Facts, Key, Mapping, find_key, same_value
 from reap.device.adb import DeviceLike, MissingFile
 from reap.errors import DeviceError
+from reap.library.step import ArtworkFolder
 from reap.run import Asked
 from reap.settings.arriving import Arriving
 from reap.settings.formats import Document, FormatError, parse
@@ -159,7 +160,7 @@ class AppWork:
     later: bool = False
     raw: list[KeyChange] = field(default_factory=list)
     asked: list[Asked] = field(default_factory=list)
-    artwork: str | None = None
+    artwork: ArtworkFolder | None = None
     recorded: dict[str, Recorded] = field(default_factory=dict)
     in_effect: dict[str, dict[str, bool]] = field(default_factory=dict)
     right: set[str] = field(default_factory=set)
diff --git a/src/reap/settings/moving.py b/src/reap/settings/moving.py
index d64748f..bc60895 100644
--- a/src/reap/settings/moving.py
+++ b/src/reap/settings/moving.py
@@ -149,14 +149,14 @@ def _left(
     """What a key or a pick leaves behind (writing.md#moving-files-when-a-folder-changes): when the place is in a
     folder now that is there and holds anything, a FolderMove in `work.moves`. A volume's root holds more than
     the app's files, so it gets a note instead, and is never listed. A folder reap can't list is a note; with
-    --move-files it is a problem, and the key or pick waits in `held`. What a ROM folder leaves `stays`: reap never
-    moves ROMs, so --move-files changes nothing for it. A ROM folder leaves nothing behind where it is, or is in, the folder of
+    --move-files it is a problem, and the key or pick waits in `held`. What a ROM folder or an artwork folder (a place with no
+    purpose) leaves `stays`: reap never moves either, so --move-files changes nothing for it. A ROM folder leaves nothing behind where it is, or is in, the folder of
     one of the app's own systems in the new one: the app looks for games there (ES-DE's `ROMs/snes`, once it has `ROMs`)."""
     old, new = located.path, moved.folder
-    stays = reads.facts.places[name].purpose == "roms"
+    stays = {"roms": "ROMs", None: "artwork"}.get(reads.facts.places[name].purpose, "")
     if old is None or new is None or _alike(old) == _alike(new) or not reads.exists(old):
         return
-    if stays and any(_inside(old, f"{new}/{system.folder}") for system in (reads.facts.systems or {}).values()):
+    if stays == "ROMs" and any(_inside(old, f"{new}/{system.folder}") for system in (reads.facts.systems or {}).values()):
         return
     if is_volume_root(old):
         work.notes.append(
diff --git a/src/reap/settings/places.py b/src/reap/settings/places.py
index 605880f..105561c 100644
--- a/src/reap/settings/places.py
+++ b/src/reap/settings/places.py
@@ -56,8 +56,8 @@ class FolderMove:
     changes): `count` items in `old` that the app won't see once it uses `new`. `by` is the mover that changes it,
     `key` or `picker`: `apply --move-files` moves a key's files before the key is written, and a pick's after the
     app's files are written (so a file reap writes in the old folder moves too) and before the pick is listed. `stays`
-    is for a ROM folder, whose items reap never moves: `plan` only warns about them. `default` is whether the app uses `old`
-    by itself (`is_default`): any other folder may have your games in it."""
+    names what reap never moves, the items of a ROM folder or of a frontend's artwork folder: `plan` only warns about them.
+    `default` is whether the app uses `old` by itself (`is_default`): any other folder may have your games in it."""
 
     app: str
     place: str
@@ -65,7 +65,7 @@ class FolderMove:
     new: str
     count: int
     by: str
-    stays: bool = False
+    stays: str = ""
     default: bool = False
 
 
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 278370a..34c1074 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -28,7 +28,7 @@ from reap.install.plan import AppPlan
 from reap.install.step import CHANGES, AppsPlan
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
 from reap.settings.arriving import Arriving
-from reap.settings.artwork import _artwork
+from reap.settings.artwork import Artwork, artwork_on
 from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
 from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same, shown_name
@@ -270,7 +270,7 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
         if folder.stays:
             lines.append(
                 f"  {'warning':<16} {work.key:<14} {_count(folder.count)} in {folder.old} won't be seen after the"
-                " change; reap never moves ROMs"
+                f" change; reap never moves {folder.stays}"
             )
         elif moving:
             lines.append(f"  {'move':<16} {work.key:<14} {_count(folder.count)} {folder.old} -> {folder.new}")
@@ -374,6 +374,7 @@ class SettingsStep:
         after = apps.installed_after(run.installed)
         emulators = {spec.get("emulator") for spec in run.values["systems"].values()}
         arriving, cut = _from_library(run, earlier, planning=True)
+        artwork = artwork_on(run, earlier)
         if cut:
             root, _files = earlier["library files"].data.system_files
             notes.append(f"{_count_files(cut)} in {root} {'is' if cut == 1 else 'are'}n't of the size your library has: cut short on"
@@ -392,7 +393,7 @@ class SettingsStep:
                 if key in emulators:
                     notes.append(f"{key}: reap has no facts about its settings")
                 continue
-            work = self._work(run, app_plan, earlier["grants"].data, predicted=True, arriving=arriving)
+            work = self._work(run, app_plan, earlier["grants"].data, predicted=True, arriving=arriving, artwork=artwork)
             works.append(work)
             notes += work.notes
             problems += work.problems
@@ -427,10 +428,12 @@ class SettingsStep:
         )
 
     def _work(
-        self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], predicted: bool, arriving: Arriving | None = None
+        self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], predicted: bool, arriving: Arriving | None = None,
+        artwork: str | None = None,
     ) -> AppWork:
         """One app's work, from the device as it is: `predicted` (plan) takes its access from its APK and the planned
-        grants, else (apply) from the device. `arriving` are the system files your library is about to bring, or didn't."""
+        grants, else (apply) from the device. `arriving` are the system files your library is about to bring, or didn't, and
+        `artwork` the storage a frontend's artwork is to be on."""
         arriving = arriving if arriving is not None else Arriving()
         key, package = app_plan.want.key, app_plan.package
         mapping, stored = self.apps.mapping(key), self.apps.stored(key)
@@ -494,6 +497,8 @@ class SettingsStep:
             )
             work.notes += [item.text for item in scoped if isinstance(item, Note)]
             wanted += scoped
+            media = Artwork(run.device, reads, work, artwork)
+            wanted += [media.change] if media.change is not None else []
             self._files(run, reads, work, wanted, fresh=app_plan.outcome == "install" or info is None, pending=pending)
             options.add_to(work)
             work.later = f"{key}: {LATER}" in work.notes
@@ -511,7 +516,7 @@ class SettingsStep:
             placed = set(work.located.values())
             work.picked = [grant for grant in reads.ctx.grants if grant not in placed and reads.exists(grant)]
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
-            work.artwork = _artwork(reads, work)  # last: what it reads is no part of the app's own work
+            work.artwork = media.folder()  # last: what it reads is no part of the app's own work
         else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
             work.notes += [note.text for note in _no_folder_notes(run.resolved, self.settings, key)]
             _system_files(run, None, work, yours, rom_folders)
@@ -672,7 +677,9 @@ class SettingsStep:
         if planned.package not in run.installed:
             return [Outcome(False, f"{key}: not installed, so its settings weren't written")], False
         try:
-            now = self._work(run, earlier["apps"].data.get(key), earlier["grants"].data, predicted=False, arriving=arriving)
+            now = self._work(
+                run, earlier["apps"].data.get(key), earlier["grants"].data, predicted=False, arriving=arriving, artwork=artwork_on(run, earlier),
+            )
         except DeviceError as exc:
             return [Outcome(False, f"{key}: {exc}")], _lost(run.device)
         if now.first_install_time != run.state.settings_first_install(key):
`````

- [ ] **Step 4: see them pass,** by the same command, and then the whole suite on both: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- [ ] **Step 5: commit:** `library.artwork points ES-DE at the storage you name, and plan says where artwork that doesn't fit would`

## After the tasks

- [ ] A fresh independent review (Opus) of the branch against the design's "Space" and `docs/topics/library.md`; fix what it finds, tests first.
- [ ] `reap plan` and `reap apply` on the simulated device with the stand-in tool: games that don't fit, a smaller set, artwork that doesn't fit, artwork moved.
- [ ] `tasks/backlog.md`: the old-set line leaves; leftovers go in, one line each.

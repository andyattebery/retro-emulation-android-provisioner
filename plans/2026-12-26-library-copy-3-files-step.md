# Library copy, piece 3: the system files are copied, and the settings step counts on them. Implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task by task.

**Goal:** `reap apply` has your copy tool copy the system files before the settings step, and `reap plan` lists what the apps get from
them before they are on the device.

**Architecture:** the first library step's plan says which files its copy brings (`LibraryPlan.brings`). The settings step's `plan` keeps
those that aren't there yet as an `Arriving`, which every question it asks of a folder goes through. `LibraryFilesStep.apply` calls the
helper piece 4 wrote for both steps.

**Spec:** `plans/2026-12-25-library-copy-design.md` (row 3 of its pieces, "The flow"), `tasks/2026-12-26-copy-library-interface.md`,
`docs/topics/library.md#the-system-files` (written first; the code follows it).

## Global constraints

- Python 3.11 and 3.13. No new dependency. Imports only from a lower layer (`tests/test_architecture.py`).
- Tests use no network, no library machine, no real copy tool, no handheld. No golden or expected-output files.
- Never `--force`, nothing deleted on the device, the tool's own config unread, nothing fetched.
- A copy that `plan` didn't list still fails with `run plan again`.
- Commits: subject line only, no body, no trailers. Never push, merge or rebase.
- Not in this piece: the games and artwork, the terminal, Ctrl-C, the lock, the record (piece 4); `library.artwork`,
  `systems.<system>.library.set` (piece 5); `card:` (piece 6).

## How to read the code blocks

Each task's code is one diff against the branch as the task before left it, tests included. Write the tests first and see them fail,
then the rest. A script can apply a block as it is with `git apply`.

## Pieces and flow

| unit | does |
|---|---|
| `reap.library.step` | `LibraryPlan.brings`: the files the first step's copy brings; `LibraryFilesStep.apply` makes that copy |
| `reap.settings.arriving` (new) | the files on their way: is a path one, what will a folder hold |
| `reap.settings.system_files` | works out which aren't there yet; every listing of a folder counts them; says what can't be compared yet |
| `reap.settings.files`, `.wanted`, `.step` | carry it through one app's work; the end of a line that waits for the copy |

```
plan   library files ─► LibraryPlan.brings (folder, every file's name and size) ─► settings: less what is there ─► Arriving
                                                                                     ├─ what does your folder hold?   device + arriving
                                                                                     ├─ is this path there?           device or arriving
                                                                                     └─ is it the same as the app's?  another size: no; the same: can't tell yet
apply  library files ─► the tool copies ─► a new report ─► settings: the device alone, kept to what the plan listed
```

## Backlog lines that touch these files

- "library copy 2 → pieces 3 and 4 of the library copy: … only list": settled for the files step here, for the games step by piece 4.
- "library copy 2 → the first `plan` with a library and a handheld": kept; check 74 covers the system files' half.
- "library-copy-design → piece 5 …: an old set left on a device": kept.
- "system-files final review → … a small dataclass for the `system, feed, source, mine`": kept; this plan adds no function that takes them.
- "folder-check: a system-files pick kept in a key would stay listed for good" (`_picks`): kept, untouched.
- "a file whose name has a line break in it isn't copied right": kept; such a file on its way would be listed and fail the same way.
- "flycast stage 2 review → … what `plan` says of a first run": kept, untouched.

## Review focus

- **A file there at another size** (a copy cut short): it counts at its new size, not as there and not twice
  (`test_a_file_there_at_another_size_counts_at_its_new_one`).
- **The app looks in your folder itself:** no warning that a file is missing when it is on its way
  (`test_a_core_that_looks_in_your_folder_itself_will_find_them`).
- **Part of the copy fails:** the other apps' files still go, and what didn't come is said
  (`test_one_systems_files_left_behind_doesnt_stop_the_others`).
- **The system files don't fit or the folders disagree:** the settings step must not count on them
  (`test_what_isnt_to_be_copied_isnt_counted_on`).
- **`plan` before the copy and `plan` after it say the same** but for the ends of the lines
  (`test_five_apps_are_planned_as_if_the_files_were_there`).

## Decisions in this plan

- **Files on their way are one object, asked in one place each:** `_held` for what a folder holds, `Reads.exists` and `_there` for whether
  a path is there. `apply` passes none, so it goes by the device alone.
- **What is on its way is worked out once a run,** against one listing of `folders.system_files`, and not per app.
- **The copy line alone says `once copied from your library` in `plan`,** as in the design's example. `reap by-hand` says it of a pick,
  since whoever reads only that list would open an empty folder.
- **A file whose place in the app is taken:** by one of another size, today's note at once; by one of the same size, a note that the next
  plan says if they differ. The design leaves this to `apply`, which compares but prints no note.
- **When some system files are left behind, the run goes on.** The apps get what arrived, and each listed copy whose file didn't come fails.

---

### Task 1: piece 4's code, as its branch has it

Piece 4 (`claude/library-copy-games-b8f0b3`) owns what starts a real copy, the lock, the record, Ctrl-C and the printing of outcomes. Its
code comes onto this branch file for file, so the two branches hold the same text.

- [ ] Copy every file under `src/` and `tests/` that `git diff --name-only e0af0a3 a5e2083 -- src tests` names, as it is at `a5e2083`
  (`git show a5e2083:<file> > <file>`). Change nothing in them.
- [ ] `git diff a5e2083 -- src tests` prints nothing.
- [ ] Commit: `The copy helper and the games step, as piece 4's branch has them`

---

### Task 2: the settings step plans from the files on their way

**Interfaces.** Consumes `LibraryPlan` (its `copies` and `report`). Produces `LibraryPlan.brings -> tuple[str, dict[str, int]] | None`;
`reap.settings.arriving.Arriving(files)` with `brings(path)`, `holds(path)`, `added(folder, held)`;
`reap.settings.system_files.system_files_to_come(dev, root, files) -> Arriving`; `Copies.arriving: int`; `Instruction.arriving: bool`.

````diff
diff --git a/tests/test_settings_arriving.py b/tests/test_settings_arriving.py
new file mode 100644
index 0000000..5b6dc28
--- /dev/null
+++ b/tests/test_settings_arriving.py
@@ -0,0 +1,133 @@
+"""The settings step's `plan` when your library is to bring system files first (docs/topics/library.md#the-system-files): it goes by
+your folder as it will be. The library step's plan here is made up; no copy tool is started."""
+
+import pytest
+
+from reap.library.report import Report, Transfer
+from reap.library.step import Copying, LibraryPlan
+from reap.run import StepPlan
+from reap.settings.arriving import Arriving
+from tests.test_settings_step import CFG, CFG_PATH, STORAGE, enabled
+from tests.test_settings_system_files import ASKED, BIOS, KIB, MIB, PS2_BIOS, SYSTEM, copied, left_as_it_is, of, ps2_bench, retro_bench
+from tests.test_settings_system_files_run import YOURS, about_files, five_apps
+
+CD, SEGA = f"{BIOS}/sega_cd", enabled("sega_cd")
+LATER = "   (once copied from your library)"
+
+
+def brings(b, files):
+    """The library step's plan, before the settings step's: it copies `files`, each by its path in your folder, with its size."""
+    systems = dict.fromkeys(name.split("/")[0] for name in files)
+    transfers = tuple(
+        Transfer("system_files", system, "internal", f"{BIOS}/{system}", 1, 1, 1, 1,
+                 names={name.split("/", 1)[1]: size for name, size in files.items() if name.startswith(f"{system}/")})
+        for system in systems)
+    data = LibraryPlan(Report("NOVA0001", {}, transfers, (), 0), [Copying("system_files", len(transfers), 1, BIOS)])
+    b.earlier["library files"] = StepPlan("library files", data=data)
+
+
+def arrive(b, files):
+    b.dev.remote_files.update({f"{BIOS}/{name}": bytes(size) for name, size in files.items()})
+
+
+def not_compared(source, place, n=1):
+    are, theirs = ("is", "a file of the same size has its") if n == 1 else ("are", "files of the same size have their")
+    return (f"retroarch: {n} file{'' if n == 1 else 's'} in {source} {are} still to come from your library, and {theirs} place in {place}:"
+            " the next plan says if they differ")
+
+
+def test_five_apps_are_planned_as_if_the_files_were_there(tmp_path):
+    """What `plan` says before the copy is what it says after it, but for the end of the lines that wait for it; and `apply`, once the
+    files have come, does what was listed."""
+    mine = {name: size for name, size in YOURS.items() if name.split("/")[0] in ("ps2", "readme.txt")}
+    theirs = {name: size for name, size in YOURS.items() if name not in mine}
+    before, after = five_apps(tmp_path / "before"), five_apps(tmp_path / "after")
+    for name in theirs:
+        del before.dev.remote_files[f"{BIOS}/{name}"]
+    brings(before, theirs)
+    plan = before.step.plan(before.run, before.earlier)
+    lines, notes = about_files(plan)
+    copies = [line for line in lines if line.startswith("copy ")]
+    assert copies and all(line.endswith(LATER.strip()) for line in copies)
+    there = about_files(after.step.plan(after.run, after.earlier))
+    assert ([line.removesuffix(f" {LATER.strip()}") for line in lines], notes) == there
+    arrive(before, theirs)
+    outcomes = before.step.apply(before.run, plan, before.earlier)
+    assert all(outcome.ok for outcome in outcomes) and sum(": copied " in outcome.message for outcome in outcomes) == len(copies)
+
+
+def test_some_there_and_some_on_their_way(tmp_path):
+    b = retro_bench(tmp_path, SEGA, {f"{CD}/bios_CD_U.bin": 128 * KIB})
+    brings(b, {"sega_cd/BIOS_CD_U.BIN": 128 * KIB, "sega_cd/bios_CD_E.bin": 128 * KIB, "sega_cd/.nomedia": 0})  # every file wanted, there or not
+    assert of(b.step.plan(b.run, b.earlier), "copy") == [copied(CD, SYSTEM, 2) + "   (1 of them once copied from your library)"]
+    arrive(b, {"sega_cd/bios_CD_E.bin": 128 * KIB})
+    assert of(b.step.plan(b.run, b.earlier), "copy") == [copied(CD, SYSTEM, 2)]
+
+
+def test_a_file_there_at_another_size_counts_at_its_new_one(tmp_path):
+    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/scph90001.bin": 12})  # left short by a copy that was stopped
+    assert of(b.step.plan(b.run, b.earlier), "pick") == []
+    brings(b, {"sony_playstation_2/SCPH90001.bin": 4 * MIB})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "pick", "warning") == [ASKED]
+    [asked] = [each for each in plan.asked if "BIOS page" in each.text]
+    assert asked.text.endswith(" (once copied from your library)")  # to whoever reads only `reap by-hand`, there is nothing to pick yet
+
+
+def test_what_has_its_place_in_the_app_is_compared_by_size_until_it_has_come(tmp_path):
+    b = retro_bench(tmp_path, SEGA, {f"{SYSTEM}/bios_CD_U.bin": b"older", f"{SYSTEM}/bios_CD_E.bin": b"another size"})
+    files = {"sega_cd/bios_CD_U.bin": 5, "sega_cd/bios_CD_E.bin": 5}
+    brings(b, files)
+    plan = b.step.plan(b.run, b.earlier)
+    other = left_as_it_is(f"{SYSTEM}/bios_CD_E.bin", f"{CD}/bios_CD_E.bin")
+    assert [note for note in plan.notes if CD in note] == [other, not_compared(CD, SYSTEM)] and of(plan, "copy") == []
+    assert not any(command.startswith("cmp ") for command in b.dev.commands)  # what isn't there can't be opened
+    arrive(b, files)
+    notes = b.step.plan(b.run, b.earlier).notes
+    assert {other, left_as_it_is(f"{SYSTEM}/bios_CD_U.bin", f"{CD}/bios_CD_U.bin")} <= set(notes) and not_compared(CD, SYSTEM) not in notes
+
+
+def test_two_on_their_way_to_one_place(tmp_path):
+    b = retro_bench(tmp_path, enabled("snk_neo_geo"))
+    geo = f"{BIOS}/snk_neo_geo"
+    brings(b, {"snk_neo_geo/fbneo/neogeo.zip": 5, "snk_neo_geo/neogeo.zip": 5})
+    plan = b.step.plan(b.run, b.earlier)
+    assert of(plan, "copy") == [copied(geo, f"{SYSTEM}/fbneo", 1) + LATER]
+    assert not_compared(geo, f"{SYSTEM}") in plan.notes
+
+
+def test_a_copy_whose_file_never_came_fails(tmp_path):
+    b = retro_bench(tmp_path, SEGA)
+    brings(b, {"sega_cd/bios_CD_U.bin": 128 * KIB, "sega_cd/bios_CD_E.bin": 128 * KIB})
+    plan = b.step.plan(b.run, b.earlier)
+    arrive(b, {"sega_cd/bios_CD_E.bin": 128 * KIB})
+    said = [(outcome.ok, outcome.message) for outcome in b.step.apply(b.run, plan, b.earlier) if CD in outcome.message]
+    assert said == [
+        (False, f"retroarch: copying {CD} to {SYSTEM}: 1 file the plan listed can't be copied now, or needn't be; run plan again"),
+        (True, f"retroarch: copied 1 file from {CD} to {SYSTEM}")]
+
+
+def test_a_file_that_came_and_wasnt_in_the_plan_isnt_copied(tmp_path):
+    b = retro_bench(tmp_path, SEGA)
+    brings(b, {"sega_cd/bios_CD_U.bin": 128 * KIB})
+    plan = b.step.plan(b.run, b.earlier)
+    arrive(b, {"sega_cd/bios_CD_U.bin": 128 * KIB, "sega_cd/bios_CD_E.bin": 128 * KIB})  # new in your library since
+    failed = [outcome.message for outcome in b.step.apply(b.run, plan, b.earlier) if not outcome.ok]
+    assert failed == [f"retroarch: copying {CD}/bios_CD_E.bin: not in the plan; run plan again"]
+
+
+def test_a_core_that_looks_in_your_folder_itself_will_find_them(tmp_path):
+    b = retro_bench(tmp_path, SEGA)
+    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{CD}"\n'.encode()
+    assert len(of(b.step.plan(b.run, b.earlier), "warning")) == 1  # nothing for the Sega CD
+    brings(b, {"sega_cd/bios_CD_U.bin": 128 * KIB})
+    assert of(b.step.plan(b.run, b.earlier), "warning", "copy") == []
+
+
+@pytest.mark.parametrize("folder", [f"{STORAGE}/BIOS/A", "/sdcard/bios/a", f"{STORAGE}/BIOS//A/"])
+def test_a_folder_by_any_of_its_names(folder):
+    coming = Arriving({f"{STORAGE}/BIOS/a/Sub/X.bin": 3, f"{STORAGE}/BIOS/ab/y.bin": 4})
+    assert coming.added(folder, {"sub/x.BIN": 1, "old": 2}) == {"sub/x.BIN": 3, "old": 2}
+    assert coming.added(folder, {}) == {"Sub/X.bin": 3}
+    assert coming.holds(folder) and not coming.brings(folder) and coming.brings(f"{folder}/sub/x.bin")
+    assert not coming.holds(f"{folder}/su") and coming.holds(STORAGE)
````

````diff
diff --git a/src/reap/library/step.py b/src/reap/library/step.py
index 38ae116..f9ff585 100644
--- a/src/reap/library/step.py
+++ b/src/reap/library/step.py
@@ -50,6 +50,16 @@ class LibraryPlan:
     stopped: bool = False
     speed: float | None = None
 
+    @property
+    def brings(self) -> tuple[str, dict[str, int]] | None:
+        """The system files this step's copy brings, for the settings step: your folder for them, and every file that will be in it,
+        there already or not, by its path under that folder, with its size. None where it copies none."""
+        root = next((copying.to for copying in self.copies if copying.kind == "system_files"), None)
+        if root is None:
+            return None
+        files = {f"{each.system}/{name}": size for each in self.report.of("system_files") for name, size in each.names.items()}
+        return root, files
+
 
 def _count(number: int, what: str) -> str:
     return f"{number:,} {what}{'' if number == 1 else 's'}"
diff --git a/src/reap/settings/arriving.py b/src/reap/settings/arriving.py
new file mode 100644
index 0000000..52cf990
--- /dev/null
+++ b/src/reap/settings/arriving.py
@@ -0,0 +1,38 @@
+"""The system files your library is about to bring (docs/topics/library.md#the-system-files): the library's first step copies them
+before the settings step applies, so `plan` counts them as there. In `apply` there are none: they have come, or they haven't."""
+
+from __future__ import annotations
+
+from collections.abc import Mapping
+
+from reap.config.paths import alike, plain
+
+
+class Arriving:
+    """`files`: each file's path on the device and its size in bytes, only those that aren't there yet, or are there at another
+    size. A path is compared by any of its names."""
+
+    def __init__(self, files: Mapping[str, int] | None = None):
+        self._files = {alike(path): (plain(path).split("/"), size) for path, size in (files or {}).items()}
+        self._folders = {path.rsplit("/", up)[0] for path in self._files for up in range(1, path.count("/"))}
+
+    def brings(self, path: str) -> bool:
+        """Whether a file is on its way."""
+        return alike(path) in self._files
+
+    def holds(self, path: str) -> bool:
+        """Whether a file is on its way, or a folder that one is in."""
+        return self.brings(path) or alike(path) in self._folders
+
+    def added(self, folder: str, held: dict[str, int]) -> dict[str, int]:
+        """The files in a folder, `held` by their path under it with their sizes, as they will be. One on its way takes the place
+        of one there, whose name it keeps, in whatever case."""
+        if alike(folder) not in self._folders:
+            return held
+        above, got = alike(folder), dict(held)
+        names = {name.casefold(): name for name in held}
+        for path, (parts, size) in self._files.items():
+            if path.startswith(f"{above}/"):
+                name = "/".join(parts[above.count("/") + 1 :])
+                got[names.get(name.casefold(), name)] = size
+        return got
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 2ddd9ab..aaafdeb 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -16,6 +16,7 @@ from reap.appdata import Facts, Key, Mapping, find_key, same_value
 from reap.device.adb import DeviceLike, MissingFile
 from reap.errors import DeviceError
 from reap.run import Asked
+from reap.settings.arriving import Arriving
 from reap.settings.formats import Document, FormatError, parse
 from reap.settings.places import AppContext, FolderMove, Given, Located, locate
 from reap.settings.wanted import Instruction, KeyChange, Scoped
@@ -95,7 +96,8 @@ class Copies:
     """One system's files to copy into one of an app's folders (writing.md#system-files): `files` holds each file's path
     under `source`, your folder for the system, its path under `target`, and its size. `target` is the app's folder, or the
     one in it that the system's core looks in. `to_make`: it isn't there yet, and the app makes it in its first run, which
-    needs no taps. `waits`: it isn't there either, and you have to open the app for it."""
+    needs no taps. `waits`: it isn't there either, and you have to open the app for it. `arriving`: how many of the files your
+    library is still to bring."""
 
     system: str
     source: str
@@ -103,6 +105,7 @@ class Copies:
     files: tuple[tuple[str, str, int], ...]
     to_make: bool = False
     waits: bool = False
+    arriving: int = 0
 
 
 @dataclass
@@ -127,7 +130,8 @@ class AppWork:
     frontend's artwork folder (reap.settings.artwork). `recorded`
     maps a core options file to its options that are as wanted already and aren't on record so: `plan` lists it and `apply` records
     them. `in_effect` maps each options file's path to the options in effect for it, each with whether you typed it for that file, and `right`
-    holds the paths of those that need nothing written: all is as the config wants."""
+    holds the paths of those that need nothing written: all is as the config wants. `arriving` holds the system files your library is
+    about to bring, which count as there: none in `apply`."""
 
     key: str
     package: str
@@ -159,6 +163,7 @@ class AppWork:
     recorded: dict[str, Recorded] = field(default_factory=dict)
     in_effect: dict[str, dict[str, bool]] = field(default_factory=dict)
     right: set[str] = field(default_factory=set)
+    arriving: Arriving = field(default_factory=Arriving)
 
 
 def _lost(dev: DeviceLike) -> bool:
@@ -179,11 +184,12 @@ def _listing(dev: DeviceLike, folder: str) -> list[str]:
 class Reads:
     """What one app's work asks the device, each asked once: whether a path is there, where each place is, and each
     file's Document, a scoped place's for each of its files asked for. A file that can't be read or parsed has its
-    problem in `problems`, by its shown name, and no Document; a settings copy's is in `unread` instead.
-    `ctx` is set once the AppContext holding `read_key` and `exists` is built."""
+    problem in `problems`, by its shown name, and no Document; a settings copy's is in `unread` instead. What is `arriving`
+    counts as there. `ctx` is set once the AppContext holding `read_key` and `exists` is built."""
 
-    def __init__(self, dev: DeviceLike, app: str, facts: Facts):
+    def __init__(self, dev: DeviceLike, app: str, facts: Facts, arriving: Arriving | None = None):
         self.dev, self.app, self.facts = dev, app, facts
+        self.arriving = arriving if arriving is not None else Arriving()
         self.ctx: AppContext | None = None
         self.problems: dict[str, str] = {}
         self.unread: dict[str, str] = {}
@@ -193,7 +199,7 @@ class Reads:
 
     def exists(self, path: str) -> bool:
         if path not in self._exists:
-            self._exists[path] = self.dev.exists(path)
+            self._exists[path] = self.arriving.holds(path) or self.dev.exists(path)
         return self._exists[path]
 
     def located(self, name: str, scoped: Scoped | None = None, given: Given | None = None) -> Located:
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index f04041d..d2b3988 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -27,6 +27,7 @@ from reap.install.grants import Grant
 from reap.install.plan import AppPlan
 from reap.install.step import CHANGES, AppsPlan
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
+from reap.settings.arriving import Arriving
 from reap.settings.artwork import _artwork
 from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
@@ -45,13 +46,14 @@ from reap.settings.scoped import (
     _system_file_folders,
 )
 from reap.settings.shaders import begin
-from reap.settings.system_files import _count_files, _loose_notes, _system_files
+from reap.settings.system_files import _count_files, _loose_notes, _system_files, system_files_to_come
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for, your_folder
 
 sleep = time.sleep  # every wait; tests replace it
 CLOSE_WAIT = 3  # seconds between the Home key and the force-stop: the app saves as it goes to the background
 LAUNCH_WAIT = 30  # the most seconds an app's first run gets to make its files, looked for once a second
 UNPACK_WAIT = 180  # the most seconds an app gets to unpack its bundle, its record read once a second; not timed on a device
+_FROM_LIBRARY = "once copied from your library"  # said of what waits for files the library's first step brings
 
 
 @dataclass
@@ -208,7 +210,8 @@ def _open_first(work: AppWork, stored: StoredScan, files: list[FileWork]) -> str
 
 def _asked(work: AppWork, stored: StoredScan | None, instructions: list[Instruction], recorded: dict[str, str]) -> list[Asked]:
     """Everything there is for you to do in the app: a first run that needs you, then each instruction, whether or not an
-    earlier apply listed it (docs/topics/writing.md#what-is-yours-to-do)."""
+    earlier apply listed it (docs/topics/writing.md#what-is-yours-to-do). A pick of a folder your library is still to fill says
+    so, since it has to wait."""
     files = [file for file in work.files if not file.present and not file.created]
     got = []
     if work.setup is not None:
@@ -217,6 +220,8 @@ def _asked(work: AppWork, stored: StoredScan | None, instructions: list[Instruct
         got.append(Asked(work.key, f"{_open_first(work, stored, files)}, then run reap apply", unseen=False))
     for item in instructions:
         text = f"{item.text} (it has {item.has})" if item.has is not None else item.text
+        if item.arriving:
+            text = f"{text} ({_FROM_LIBRARY})"
         got.append(Asked(work.key, text, unseen=not item.repeats, told=not item.repeats and recorded.get(item.label) == item.text))
     return got
 
@@ -271,6 +276,9 @@ def _lines(work: AppWork, moving: bool) -> list[str]:
         lines.append(f"  {'record':<16} {work.key:<14} {shown}: {_options(each.values)} {are} as wanted {so}; reap records {them}")
     for copies in work.copies:
         what = f"{_count_files(len(copies.files))} {copies.source} -> {copies.target}"
+        if copies.arriving:
+            some = f"{copies.arriving} of them " if copies.arriving < len(copies.files) else ""
+            what += f"   ({some}{_FROM_LIBRARY})"
         lines.append(f"  {'copy':<16} {work.key:<14} {what}")
     for instruction in work.instructions:
         what = f"{instruction.text} (it has {instruction.has})" if instruction.has is not None else instruction.text
@@ -354,6 +362,9 @@ class SettingsStep:
         apps: AppsPlan = earlier["apps"].data
         after = apps.installed_after(run.installed)
         emulators = {spec.get("emulator") for spec in run.values["systems"].values()}
+        library = earlier.get("library files")  # not there with --no-library
+        brought = library.data.brings if library is not None else None
+        arriving = system_files_to_come(run.device, *brought) if brought is not None else Arriving()
         for app_plan in apps:
             if app_plan.outcome == "blocked" or app_plan.package not in after:
                 continue
@@ -367,7 +378,7 @@ class SettingsStep:
                 if key in emulators:
                     notes.append(f"{key}: reap has no facts about its settings")
                 continue
-            work = self._work(run, app_plan, earlier["grants"].data, predicted=True)
+            work = self._work(run, app_plan, earlier["grants"].data, predicted=True, arriving=arriving)
             works.append(work)
             notes += work.notes
             problems += work.problems
@@ -401,9 +412,12 @@ class SettingsStep:
             notes=list(dict.fromkeys(notes)),
         )
 
-    def _work(self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], predicted: bool) -> AppWork:
+    def _work(
+        self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], predicted: bool, arriving: Arriving | None = None
+    ) -> AppWork:
         """One app's work, from the device as it is: `predicted` (plan) takes its access from its APK and the planned
-        grants, else (apply) from the device."""
+        grants, else (apply) from the device. `arriving` are the system files your library is about to bring, in plan alone."""
+        arriving = arriving if arriving is not None else Arriving()
         key, package = app_plan.want.key, app_plan.package
         mapping, stored = self.apps.mapping(key), self.apps.stored(key)
         storage = text(run.values["device"]["storage"])  # where your folders are: `absolute` resolves them
@@ -415,6 +429,7 @@ class SettingsStep:
             first_install_time=info.first_install_time if info is not None else None,
             # the build the app has once the apps step has run: an upgrade in this run hasn't unpacked its bundle yet
             build=app_plan.apk.version_code if predicted and app_plan.outcome in CHANGES else run.installed.get(package),
+            arriving=arriving,
         )
         arrangement = arrangement_for(*_controller(run))[0]
         fit = app_fit(screen_of(run.values), stored)
@@ -443,7 +458,7 @@ class SettingsStep:
         recorded = listed if same_install else {}
         held: dict[str, str] = {}  # a folder whose items can't be counted, with --move-files: its key or pick waits
         if mapping.by_hand is None:  # without a stored scan a mapping is by hand (check_mapping): no places or files
-            reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage, arrangement)
+            reads = self._reads(run, app_plan, grants, info, predicted, stored.facts, effects, storage, arrangement, arriving)
             pending: dict[str, str] = {}  # a place whose files are in its new folder before you've picked it
             set_raw = {item.ref for item in raw if isinstance(item, Instruction)}  # a preference of yours stands over a folder's
             moves = _moves(reads, work, recorded, held, pending, self._move_files, roms, known)
@@ -504,7 +519,7 @@ class SettingsStep:
 
     def _reads(
         self, run: DeviceRun, app_plan: AppPlan, grants: list[Grant], info: PackageInfo | None, predicted: bool,
-        facts: Facts, effects: dict, storage: str, arrangement: Arrangement | None,
+        facts: Facts, effects: dict, storage: str, arrangement: Arrangement | None, arriving: Arriving,
     ) -> Reads:
         """The app's Reads, holding its AppContext on this device."""
         key = app_plan.want.key
@@ -514,7 +529,7 @@ class SettingsStep:
         }
         data_folder = (run.values["apps"].get(key) or {}).get("data_folder")
         picks = any(mover.kept == "grant" for place in facts.places.values() for mover in place.moved_by)
-        reads = Reads(run.device, key, facts)
+        reads = Reads(run.device, key, facts, arriving)
         reads.ctx = AppContext(
             app=key, package=app_plan.package, facts=facts, access=_access(run, app_plan, grants, info, predicted),
             device_sdk=run.facts.sdk,
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index 9226edc..1f666c2 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -15,6 +15,7 @@ from reap.appdata import BiosFile, NeededFile, SystemFeed, SystemFiles, you_pick
 from reap.device.adb import DeviceLike
 from reap.errors import DeviceError
 from reap.run import DeviceRun
+from reap.settings.arriving import Arriving
 from reap.settings.files import AppWork, Copies, Reads, _lost
 from reap.settings.moving import _FOUND
 from reap.settings.places import SYSTEM_PURPOSES, _by, _plain, locate, picker_refuses, system_files
@@ -28,6 +29,11 @@ _NAMED = 3  # the most names a note gives of what an app looks for, and a warnin
 _Feeds = list[tuple[str, SystemFiles, str, SystemFeed]]  # each place, its block, and a system with what its files are to it
 
 
+def _hidden(name: str) -> bool:
+    """Whether a file, by its path under a folder, is hidden there, or in a hidden folder."""
+    return any(part.startswith(".") for part in name.split("/"))
+
+
 def _tree(dev: DeviceLike, folder: str) -> _Files:
     """The files in a folder and its subfolders; none when it isn't there. Hidden files, and those in a hidden folder, are
     left out."""
@@ -37,17 +43,16 @@ def _tree(dev: DeviceLike, folder: str) -> _Files:
     for line in dev.shell(f"find {shlex.quote(folder)} -type f -exec stat -c '%s %n' {{}} +").split("\n"):
         size, _, path = line.partition(" ")
         name = path.removeprefix(f"{folder}/")
-        if size.isdecimal() and name != path:
-            if not any(part.startswith(".") for part in name.split("/")):
-                got[name] = int(size)
+        if size.isdecimal() and name != path and not _hidden(name):
+            got[name] = int(size)
     return got
 
 
 def _held(dev: DeviceLike, work: AppWork, folder: str) -> _Files | None:
-    """`_tree`, or None, with a note, for a folder the device won't list. A lost device is raised: what `apply` was to
-    copy then fails, rather than going unsaid."""
+    """`_tree`, with what your library is about to bring there, or None, with a note, for a folder the device won't list. A lost
+    device is raised: what `apply` was to copy then fails, rather than going unsaid."""
     try:
-        return _tree(dev, folder)
+        return work.arriving.added(folder, _tree(dev, folder))
     except DeviceError as exc:
         if _lost(dev):
             raise
@@ -55,6 +60,25 @@ def _held(dev: DeviceLike, work: AppWork, folder: str) -> _Files | None:
         return None
 
 
+def _there(dev: DeviceLike, work: AppWork, path: str) -> bool:
+    """Whether a file is there, or your library is about to bring it."""
+    return work.arriving.holds(path) or dev.exists(path)
+
+
+def system_files_to_come(dev: DeviceLike, root: str, files: _Files) -> Arriving:
+    """Of the files your library brings to your folder `root`, each by its path there with its size, those that aren't there yet at
+    that size. Hidden ones are left out, as in `_tree`. A folder the device won't list holds none as far as this goes: its note comes
+    with each app that looks in it."""
+    try:
+        held = {name.casefold(): size for name, size in _tree(dev, root).items()}
+    except DeviceError:
+        if _lost(dev):
+            raise
+        held = {}
+    coming = {name: size for name, size in files.items() if not _hidden(name) and held.get(name.casefold()) != size}
+    return Arriving({f"{root}/{name}": size for name, size in coming.items()})
+
+
 def _inside(name: str, folder: str) -> str | None:
     """A file's path under `folder`; None when it isn't in it. Case doesn't matter, as in Android's shared storage."""
     return name[len(folder) + 1 :] if name.casefold().startswith(f"{folder.casefold()}/") else None
@@ -135,18 +159,20 @@ def _count_files(files: int) -> str:
 class _Clash:
     """A file of yours, in `source`, your folder for a system, whose place is taken: `there` is what to compare it with,
     the app's file, or the file of yours that is copied there. `first` is the file of yours that comes first for the
-    place, when that isn't this one."""
+    place, when that isn't this one. `same_size` is for one that can't be compared, since your library is still to bring either file:
+    all that can be told is whether they have one size."""
 
     source: str
     mine: str
     there: str
     first: str | None = None
+    same_size: bool | None = None
 
 
 @dataclass
 class _Filling:
     """A folder of the app's that reap copies into, or one of yours that you pick for it (`_picks`): what it holds, and, for
-    each file reap wants in it, your file, so two systems on one core that share a file (Neo Geo's `neogeo.zip`) copy it once.
+    each file reap wants in it, your file and its size, so two systems on one core that share a file (Neo Geo's `neogeo.zip`) copy it once.
     `clashes` are the files of yours to compare with what has their place, and `coming` the files that will be in it once
     `apply` has copied them. `sought` are those of yours the app looks for, and `over` those it doesn't, for each of your
     folders. Names are looked up in lower case, since Android's shared storage takes `A.bin` and `a.bin` for one file."""
@@ -157,7 +183,7 @@ class _Filling:
     default: bool  # where the app puts it by default, so that its first run makes it
     holds: list[NeededFile]  # the files the app looks for in it, by its stored scan; none: it doesn't say, so any may go in
     known: list[NeededFile]  # those, and what each system you've enabled needs in it
-    claimed: dict[str, str] = field(default_factory=dict)
+    claimed: dict[str, tuple[str, int]] = field(default_factory=dict)
     clashes: list[_Clash] = field(default_factory=list)
     coming: _Files = field(default_factory=dict)
     sought: list[tuple[str, int]] = field(default_factory=list)
@@ -227,9 +253,11 @@ def _system_files(
     for each in [each for each in filling.values() if each is not None]:
         for feed, source, over in each.over:
             work.notes += _passed_over(key, each, feed, source, over, "copied")
-        differ = set(_differ(dev, [(clash.mine, clash.there) for clash in each.clashes]))
+        differ = set(_differ(dev, [(clash.mine, clash.there) for clash in each.clashes if clash.same_size is None]))
+        differ |= {(clash.mine, clash.there) for clash in each.clashes if clash.same_size is False}
         work.notes += _taken(key, each.path, [clash for clash in each.clashes if (clash.mine, clash.there) in differ])
-    return got
+        work.notes += _not_compared(key, each.path, [clash for clash in each.clashes if clash.same_size])
+    return [replace(each, arriving=each.folder is not None and work.arriving.holds(each.folder)) for each in got]
 
 
 def _in_no_folder(systems: Iterable[str], root: str, yours: _Files, filling: Iterable[_Filling | None]) -> _Files:
@@ -298,6 +326,18 @@ def _taken(app: str, place: str, clashes: list[_Clash]) -> list[str]:
     return got
 
 
+def _not_compared(app: str, place: str, clashes: list[_Clash]) -> list[str]:
+    """The notes on files of yours whose place is taken by one of the same size, and that can't be compared with it, since your library
+    is still to bring them: one for each of your folders."""
+    counts = {source: sum(clash.source == source for clash in clashes) for source in dict.fromkeys(clash.source for clash in clashes)}
+    return [
+        f"{app}: {_count_files(count)} in {source} {'is' if count == 1 else 'are'} still to come from your library, and"
+        f" {'a file' if count == 1 else 'files'} of the same size {'has its' if count == 1 else 'have their'} place in {place}: the next plan"
+        " says if they differ"
+        for source, count in counts.items()
+    ]
+
+
 def _inner(source: str, folders: list[str]) -> list[str]:
     """Those of `folders` that are inside `source`."""
     return [folder for folder in folders if _inside(folder, source) is not None]
@@ -434,7 +474,7 @@ def _beside_games(
     only = [NeededFile(name) for name in feed.only_beside_rom or ()]
     plain = {name: _in_place(name, feed.into) for name in mine}
     beside = [name for name, size in mine.items() if any(item.named(plain[name]) and item.fits(size) for item in only)]
-    if missing := sum(not any(dev.exists(f"{rom}/{plain[name]}") for rom in roms) for name in beside):
+    if missing := sum(not any(_there(dev, work, f"{rom}/{plain[name]}") for rom in roms) for name in beside):
         them = "it" if missing == 1 else "them"
         put = f"; put {them} in {roms[0]}" if roms else ""
         work.notes.append(f"{work.key}: {_count_files(missing)} in {source} not copied: {system} looks for {them} only beside its"
@@ -535,14 +575,15 @@ def _copied(
             left[parent] = left.get(parent, 0) + 1
             continue
         yours = f"{source}/{name}"
-        first = folder.claimed.setdefault(target.casefold(), yours)
+        first, first_size = folder.claimed.setdefault(target.casefold(), (yours, size))
         theirs = folder.names.get(target.casefold())
         if theirs is None and first == yours:
             files.append((name, plain, size))
             folder.coming[target] = size
         else:
-            there = f"{place}/{theirs}" if theirs is not None else first
-            folder.clashes.append(_Clash(source, yours, there, first if first != yours else None))
+            there, held = (f"{place}/{theirs}", folder.held[theirs]) if theirs is not None else (first, first_size)
+            same_size = size == held if work.arriving.brings(yours) or work.arriving.brings(there) else None
+            folder.clashes.append(_Clash(source, yours, there, first if first != yours else None, same_size))
     alone = f"and only {work.key} makes folders in its own storage"
     if len(left) > _ONE_EACH:
         work.notes.append(f"{work.key}: {_count_files(sum(left.values()))} in {source} not copied: they go in {len(left)} folders that"
@@ -555,7 +596,9 @@ def _copied(
     if files:
         waits, first = folder.own and not folder.has(dev, place), work.mapping.first_run
         to_make = waits and folder.default and first is not None and first.asks == "nothing"
-        work.copies.append(Copies(system, source, place if into is None else f"{place}/{into}", tuple(files), to_make, waits and not to_make))
+        arriving = sum(work.arriving.brings(f"{source}/{name}") for name, _plain, _size in files)
+        target = place if into is None else f"{place}/{into}"
+        work.copies.append(Copies(system, source, target, tuple(files), to_make, waits and not to_make, arriving))
         if to_make:
             work.first_run = "launch"
         elif waits:
@@ -580,7 +623,7 @@ def _still_needs(
     looked = [f"{folder.path}/{feed.into}" if feed.into is not None else folder.path]
     if feed.beside_rom and unmet:
         beside = [*roms, *picked]
-        unmet = [group for group in unmet if not any(dev.exists(f"{each}/{item.name}") for each in beside for item in group)]
+        unmet = [group for group in unmet if not any(_there(dev, work, f"{each}/{item.name}") for each in beside for item in group)]
         looked += [*roms, *([f"a folder you picked in {work.key}"] if picked else [])]
     kept = [group for group in unmet if any(item.named(name) for item in group for name in supplied)]
     if kept:
diff --git a/src/reap/settings/wanted.py b/src/reap/settings/wanted.py
index 0224978..1fc9ae4 100644
--- a/src/reap/settings/wanted.py
+++ b/src/reap/settings/wanted.py
@@ -80,7 +80,7 @@ class Instruction:
     compared. `is_default` is for a value the app starts with, by its stored scan: it is listed only to undo one listed
     before. `ref` is the key it sets, by file and key path, where the mapping or the config names one, `value` what it asks for
     there, as the app holds it, for the step to compare with a settings copy, and `yours` whether your config set that
-    value."""
+    value. `arriving` is for a pick of a folder your library is still to bring files to."""
 
     label: str
     text: str
@@ -91,6 +91,7 @@ class Instruction:
     ref: tuple[str, tuple[str, ...]] | None = None
     value: str | None = None
     yours: bool = True
+    arriving: bool = False
 
 
 @dataclass(frozen=True)
````

- [ ] Apply the first block, the tests, run it and see it fail: `uv run --isolated --python 3.13 pytest -q tests/test_settings_arriving.py`
- [ ] Apply the second block.
- [ ] Run it again with its neighbours, and see them pass: `uv run --isolated --python 3.13 pytest -q tests/test_settings_arriving.py tests/test_settings_system_files.py tests/test_settings_system_files_run.py tests/test_architecture.py`
- [ ] Commit: `The settings step counts the system files your library is about to bring as there`

---

### Task 3: the files step copies

**Interfaces.** Consumes `_LibraryStep._copy(run, plan, aside="") -> list[Outcome]` (Task 1) and `LibraryPlan.brings` (Task 2).

In the tests the stand-in tool says what it copied, and the fixture then puts those files on the simulated handheld.

````diff
diff --git a/tests/test_library_commands.py b/tests/test_library_commands.py
index fb72e88..0cca302 100644
--- a/tests/test_library_commands.py
+++ b/tests/test_library_commands.py
@@ -46,7 +46,6 @@ def test_plan_lists_the_copies_around_the_settings(ws):
     system_files, roms, media = library_lines(text)
     assert system_files.split()[1:3] == ["system", "files"] and f"-> {CARD}/BIOS" in system_files
     assert f"-> {CARD}/ROMs" in roms and f"-> {INTERNAL}/ES-DE/downloaded_media" in media  # ES-DE was never opened
-    assert text.count("reap doesn't copy the system files yet") == 1
     assert "library: `apply` copies the games and artwork last; what is yours to do can be done meanwhile" in text
     lines = text.splitlines()
     [pick] = [at for at, each in enumerate(lines) if "pick" in each and "esde's roms folder" in each]
@@ -62,16 +61,18 @@ def applied(text):
 def test_apply_copies_last_with_everything_else_on_screen(ws):
     code, text = run(ws.root, ["apply", "--yes"], device(), web())
     lines = applied(text)
+    first = lines.index("  the system files copy starts now: 8 B. Ctrl-C stops it; the next apply goes on from there")
+    assert lines[first + 1].startswith("  ok    library: system files for 1 system copied in ")
     starts = lines.index("  the games copy starts now: 3.0 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply"
                          " goes on from there")
-    assert any("esde's roms folder" in each for each in lines[:starts])
+    assert any("esde's roms folder" in each for each in lines[first + 2 : starts])
     assert [each.rsplit(" in ", 1)[0] for each in lines[starts + 1 :]] == [
         "  the artwork copy starts now: 1.0 GB. Ctrl-C stops it; the next apply goes on from there",
         "  ok    library: games for 1 system copied", "  ok    library: artwork for 1 system copied",
         "  `reap by-hand` lists what is yours to do, at any time"]
-    assert code == 2 and ws.copied == ["roms", "media"]  # the picks and the system files are yours
+    assert code == 2 and ws.copied == ["bios", "roms", "media"]  # the picks are yours
     _, text = run(ws.root, ["plan"], device(), web())
-    assert [each.split()[1] for each in library_lines(text)] == ["system"]
+    assert library_lines(text) == []
 
 
 def test_the_copying_run_leaves_state_json_to_a_second_one(ws):
@@ -82,6 +83,7 @@ def test_the_copying_run_leaves_state_json_to_a_second_one(ws):
 
 
 def test_ctrl_c_ends_the_run_with_the_next_device_untouched(ws):
+    ws.answers(report(files(PSP, 8, 0), games(PSP, "psp", 3 * GB), artwork("psp", PSP, GB)))
     ws.copies(systems=0, ctrl_c=True)
     second = InstallingDevice("FAKE2", device_props(**{"ro.serialno": "THOR0002"}))
     code, text = run(ws.root, ["apply", "--all", "--yes"], [device(), second], web())
@@ -91,11 +93,9 @@ def test_ctrl_c_ends_the_run_with_the_next_device_untouched(ws):
     assert ESDE not in second.packages
 
 
-def test_by_hand_lists_the_copies(ws):
+def test_by_hand_leaves_the_copies_to_apply(ws):
     code, text = run(ws.root, ["by-hand"], device(), web())
-    assert code == 0
-    under = text.split("\nlibrary\n")[1].split("\n\n")[0].splitlines()
-    assert len(under) == 1 and under[0].startswith("  to do  copy the system files ")  # `apply` copies the rest
+    assert code == 0 and "\nlibrary\n" not in text
     assert "`reap apply` still has changes of its own to make" in text
 
 
diff --git a/tests/test_library_step.py b/tests/test_library_step.py
index 9a4d05d..2229190 100644
--- a/tests/test_library_step.py
+++ b/tests/test_library_step.py
@@ -12,7 +12,7 @@ from reap.config.resolve import resolve
 from reap.context import Context
 from reap.device.facts import read_facts
 from reap.library import record, tool as caller
-from reap.library.step import NOT_YET, LibraryFilesStep, LibraryGamesStep
+from reap.library.step import LibraryFilesStep, LibraryGamesStep
 from reap.run import Asked, Outcome, StepPlan
 from reap.workspace import Workspace
 from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, artwork, files, games, refusal, report
@@ -72,9 +72,8 @@ def test_everything_still_to_copy(tmp_path, tool):
         line("games", f"2 systems, 100.0 GB -> {CARD}/ROMs   (fits: 290.0 GB spare, keeping 10)"),  # less the system files
         line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)"),
     ]
-    assert got.first.notes == [NOT_YET]
-    assert got.last.notes == ["library: `apply` copies the games and artwork last; what is yours to do can be done meanwhile"]
-    assert got.first.changes and got.first.waiting and got.last.changes and not got.last.waiting
+    assert got.first.notes == got.first.asked == got.last.notes == []
+    assert got.first.changes and not got.first.waiting and got.last.changes and not got.last.waiting
     assert [call["argv"][7:] for call in tool.calls] == [
         ["--only", "bios", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10"],
         ["--only", "roms", "--only", "media", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10", "--esde-dir", "internal"],
@@ -82,14 +81,24 @@ def test_everything_still_to_copy(tmp_path, tool):
     assert got.said.count("asking your copy tool") == 2
 
 
-def test_the_system_files_are_still_yours_to_copy(tmp_path, tool):
-    tool.answers(report(files("sony_playstation", 2 * GB)))
+def test_the_system_files_are_copied_by_themselves(tmp_path, tool, monkeypatch):
+    times = iter([0, 181])
+    monkeypatch.setattr("reap.library.tool.monotonic", lambda: next(times))
+    tool.answers(report(files("sony_playstation", 2 * GB), games("nintendo_snes", "snes", 900 * GB)))  # no room for the games
     got = plans(tmp_path, tool)
-    copying = f"system files for 1 system (2.0 GB) to {CARD}/BIOS"
-    assert LibraryFilesStep().apply(got.run, got.first, {}) == [
-        Outcome(True, f"library: {copying} not copied: reap doesn't copy them yet; run your copy tool", pending=True)]
-    assert got.first.asked == [Asked("library", f"copy the {copying} with your copy tool: reap doesn't copy them yet", unseen=False)]
-    assert tool.copied == [] and got.last.asked == []
+    assert LibraryFilesStep().apply(got.run, got.first, {}) == [Outcome(True, "library: system files for 1 system copied in 3 min 1 s")]
+    assert tool.copied == ["bios"] and got.last.problems
+    assert got.run.ctx.out.getvalue().splitlines() == [
+        "  the system files copy starts now: 2.0 GB. Ctrl-C stops it; the next apply goes on from there"]
+    assert plans(tmp_path, tool).first.idle
+
+
+def test_the_files_a_copy_brings_are_named_with_their_sizes(tmp_path, tool):
+    tool.answers(report(files("sony_playstation", 8), files("nintendo_snes", 5, 0)))  # the SNES's are there already
+    assert plans(tmp_path, tool).first.data.brings == (f"{CARD}/BIOS", {"sony_playstation/sub/a.bin": 8, "nintendo_snes/sub/a.bin": 5})
+    tool.answers(report(files("nintendo_snes", 5, 0), games("sony_playstation", "psx", GB)))
+    got = plans(tmp_path, tool)
+    assert got.first.data.brings is None and got.last.data.brings is None  # nothing to copy; games
 
 
 def test_the_games_are_copied_and_then_the_artwork(tmp_path, tool, monkeypatch):
diff --git a/tests/test_library_system_files.py b/tests/test_library_system_files.py
new file mode 100644
index 0000000..7c35c11
--- /dev/null
+++ b/tests/test_library_system_files.py
@@ -0,0 +1,164 @@
+"""Your library's system files through the commands (docs/topics/library.md#the-system-files): the stand-in tool copies them to a
+simulated handheld with a card, and RetroArch gets its BIOS files from there in the same run."""
+
+import json
+import zlib
+
+import pytest
+
+import reap.library.step as library_step
+from reap.buildbot.index import BUILDBOT
+from reap.cores import sideload
+from tests.apkbuild import make_zip
+from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, files, games, refusal, report
+from tests.fakenet import Page
+from tests.fakeretroarch import retroarch_device
+from tests.test_cores_commands import run as run_reap, web as retroarch_web
+
+KIB = 1 << 10
+SO = b"\x7fELF core"
+CFG = f"{INTERNAL}/Android/data/com.retroarch.aarch64/files/retroarch.cfg"
+SYSTEM = f"{INTERNAL}/RetroArch/system"
+BIOS = f"{CARD}/BIOS"
+CD = {"bios_CD_U.bin": 128 * KIB, "bios_CD_E.bin": 128 * KIB}
+SATURN = {"sega_101.bin": 512 * KIB}
+LATER = "(once copied from your library)"
+CORES = {"genesis_plus_gx": "sega_cd", "yabasanshiro": "sega_saturn"}
+
+
+@pytest.fixture(autouse=True)
+def no_sleep(monkeypatch):
+    monkeypatch.setattr(sideload, "sleep", lambda seconds: None)
+
+
+def bios(system, names, send=None):
+    """One system's files in the report, each with its size, all still to send unless `send` says how many bytes are."""
+    return {**files(system, sum(names.values()), send), "names": names}
+
+
+@pytest.fixture
+def handheld(tmp_path, monkeypatch):
+    """`run` a command on a handheld with RetroArch on it and nothing in its system-files folder. What the stand-in says it copied is
+    then on the handheld."""
+    tool, dev = FakeLibrary(tmp_path), retroarch_device()
+    dev.remote_files[CFG] = f'system_directory = "{SYSTEM}"\n'.encode()
+    copy = library_step.copy
+
+    def in_report():
+        return json.loads((tool.folder / "answer.json").read_text())["stdout"].get("transfers")
+
+    def copy_to_device(*args):
+        whole = in_report()
+        ended, now = copy(*args), in_report()
+        for each in whole if now is None else [each for each in now if not each["send"]["files"]]:  # None: the test took the report away
+            if each["kind"] == "bios":
+                dev.remote_files.update({f"{each['to']}/{name}": bytes(size) for name, size in each["names"].items()})
+        return ended
+
+    monkeypatch.setattr(library_step, "copy", copy_to_device)
+    pages = retroarch_web()
+    crc = f"{zlib.crc32(SO) & 0xFFFFFFFF:08x}"
+    pages.pages[f"{BUILDBOT}/arm64-v8a/.index-extended"] = Page("".join(
+        f"2026-10-12 {crc} {core}_libretro_android.so.zip\n" for core in CORES).encode())
+    for core in CORES:
+        pages.pages[f"{BUILDBOT}/arm64-v8a/{core}_libretro_android.so.zip"] = Page(make_zip({f"{core}_libretro_android.so": SO}))
+
+    def run(*args, kinds="[system_files]", folder=BIOS):
+        systems = ", ".join(f"{system}: {{enabled: true, core: {core}}}" for core, system in CORES.items())
+        config = (f"apps: {{obtainium: {{install: false}}}}\nobtainium: {{import: false}}\nsystems: {{{systems}}}\n"
+                  f"settings: {{folders: {{roms: {CARD}/ROMs, system_files: {folder}}}}}\nlibrary: {{command: {tool.command!r}, copy: {kinds}}}\n")
+        return run_reap(tmp_path, list(args), dev, pages, config)
+
+    tool.run, tool.dev = run, dev
+    tool.answers(report(bios("sega_cd", CD), bios("sega_saturn", SATURN)))
+    return tool
+
+
+def of(text, *starts):
+    """The lines that start with any of these, their columns run together."""
+    lines = [" ".join(line.split()) for line in text.splitlines()]
+    return [line for line in lines if line.startswith(starts)]
+
+
+def test_a_new_handheld_gets_its_system_files_and_the_app_gets_them_in_one_run(handheld):
+    code, plan = handheld.run("plan")
+    copies = [f"copy retroarch {n} {BIOS}/{system} -> {SYSTEM} {LATER}" for n, system in (("2 files", "sega_cd"), ("1 file", "sega_saturn"))]
+    assert code == 2 and of(plan, "copy ") == copies and not of(plan, "problem", "warning retroarch")
+    [line] = of(plan, "library ")
+    assert line.startswith(f"library system files 2 systems, 786.4 KB -> {BIOS} (fits: ")
+    assert handheld.copied == [] and not [path for path in handheld.dev.remote_files if path.startswith(BIOS)]  # `plan` copies nothing
+
+    code, text = handheld.run("apply", "--yes")
+    said = of(text, "ok library", "ok retroarch: copied", "FAIL")
+    assert said[0].startswith("ok library: system files for 2 systems copied in ") and said[1:] == [
+        f"ok retroarch: copied 2 files from {BIOS}/sega_cd to {SYSTEM}", f"ok retroarch: copied 1 file from {BIOS}/sega_saturn to {SYSTEM}"]
+    held = handheld.dev.remote_files
+    assert {name: len(held[f"{SYSTEM}/{name}"]) for name in (*CD, *SATURN)} == {**CD, **SATURN}
+    assert handheld.copied == ["bios"]
+
+    _, again = handheld.run("plan")
+    assert of(again, "copy ", "library ", "problem", "warning retroarch", "note library") == [] and "from your library" not in again
+
+
+def test_every_enabled_systems_files_are_asked_for_and_nothing_is_forced(handheld):
+    handheld.run("apply", "--yes")
+    [copy] = [call for call in handheld.calls if "--json" not in call["argv"]]
+    asked = copy["argv"][copy["argv"].index("/") + 1]
+    assert set(asked.split(",")) == set(CORES.values()) and copy["serial"] == "FAKE1"
+    assert not {"--force", "--yes", "--delete", "clean", "--rsync-dry-run"} & set(copy["argv"])
+
+
+def test_the_games_not_fitting_keeps_nothing_from_the_apps(handheld):
+    handheld.answers(report(bios("sega_cd", CD), games("sega_saturn", "saturn", 900 * GB)))
+    code, text = handheld.run("apply", "--yes", kinds="[games, system_files]")
+    assert code == 1 and "No games are copied" in text  # the plan's problem
+    assert handheld.copied == ["bios"] and of(text, "ok retroarch: copied") == [f"ok retroarch: copied 2 files from {BIOS}/sega_cd to {SYSTEM}"]
+
+
+def test_one_systems_files_left_behind_doesnt_stop_the_others(handheld):
+    handheld.copies(systems=1, exit=1)
+    code, text = handheld.run("apply", "--yes")
+    [left] = of(text, "FAIL library")
+    assert code == 1 and "exit 1" in left and "524.3 KB left for sega_saturn" in left
+    assert of(text, "ok retroarch: copied") == [f"ok retroarch: copied 2 files from {BIOS}/sega_cd to {SYSTEM}"]
+    assert of(text, "FAIL retroarch") == [f"FAIL retroarch: copying {BIOS}/sega_saturn to {SYSTEM}: 1 file the plan listed can't be"
+                                          " copied now, or needn't be; run plan again"]
+
+
+def test_an_exit_code_of_1_with_nothing_left_is_done(handheld):
+    handheld.copies(exit=1)  # the report says what the handheld has, not the exit code
+    _, text = handheld.run("apply", "--yes")
+    assert len(of(text, "ok library")) == 1 and of(text, "FAIL") == []
+
+
+@pytest.mark.parametrize("exit, starts", [(0, "ok"), (1, "FAIL")])
+def test_no_report_afterwards_is_never_done(handheld, exit, starts):
+    handheld.copies(exit=exit, then={"stdout": refusal("adb sees no Android device", "unreachable"), "exit": 1})
+    code, text = handheld.run("apply", "--yes")
+    [said] = of(text, "ok library", "FAIL library")
+    assert said.startswith(f"{starts} library") and said.endswith("reap can't ask what is left: run plan") and " copied " not in said
+    assert code == (1 if exit else 2)
+
+
+def test_ctrl_c_ends_the_run_before_any_app_is_set_up(handheld):
+    handheld.copies(systems=1, ctrl_c=True)
+    before = handheld.dev.remote_files[CFG]
+    code, text = handheld.run("apply", "--yes")
+    assert code == 1 and handheld.dev.remote_files[CFG] == before and of(text, "ok retroarch:") == []
+    assert of(text, "FAIL library files") == ["FAIL library files: stopped, so settings, obtainium import did not run"]
+
+
+@pytest.mark.parametrize("answer, folder, says", [
+    ({"stdout": refusal("nas is away", "unreachable"), "exit": 1}, BIOS, "note library: couldn't reach your library"),
+    ({"stdout": refusal("two removable volumes"), "exit": 1}, BIOS, "problem library: your copy tool refuses: two removable volumes"),
+    ({"stdout": report(bios("sega_cd", CD), bios("sega_saturn", SATURN))}, f"{INTERNAL}/BIOS",
+     f"problem library: your copy tool puts system files in {BIOS} and settings.folders.system_files is {INTERNAL}/BIOS"),
+    ({"stdout": report(bios("sega_cd", CD), bios("sega_saturn", SATURN), card=10 * GB)}, BIOS, "problem library: the system files need"),
+])
+def test_what_isnt_to_be_copied_isnt_counted_on(handheld, answer, folder, says):
+    """The other steps go on, and the settings step goes by the folder as it is."""
+    handheld.answers(**answer)
+    code, text = handheld.run("plan", folder=folder)
+    assert len(of(text, says)) == 1 and code == (2 if says.startswith("note") else 1)
+    assert of(text, "copy ") == [] and len(of(text, "warning retroarch sega_cd may not work")) == 1
+    assert LATER not in text and of(text, "set retroarch")
````

````diff
diff --git a/src/reap/library/step.py b/src/reap/library/step.py
index f9ff585..fc31d03 100644
--- a/src/reap/library/step.py
+++ b/src/reap/library/step.py
@@ -1,6 +1,6 @@
 """The library's two steps (docs/topics/library.md#the-two-steps): the system files before the settings step, the games and the
-artwork last. Each asks your copy tool what a copy would do to this device, checks the answer and lists what is left. The games
-step then has the tool copy it; the files step doesn't yet, and lists the same copies as yours to do."""
+artwork last. Each asks your copy tool what a copy would do to this device, checks the answer and lists what is left; `apply` then
+has the tool copy it. What the first step brings is the settings step's to plan from (`LibraryPlan.brings`)."""
 
 from __future__ import annotations
 
@@ -20,7 +20,6 @@ from reap.run import Asked, DeviceRun, Outcome, StepPlan
 
 WORDS = {"system_files": "system files", "games": "games", "artwork": "artwork"}
 ON = {"card": "the card", "internal": "internal storage"}
-NOT_YET = "library: reap doesn't copy the system files yet, so `apply` leaves them to you: run your copy tool"
 GOES_ON = "the next apply goes on from there"
 SPEED_FROM = 10**9  # bytes: a smaller copy is mostly the tool getting ready, and says nothing of how long a large one takes
 
@@ -273,15 +272,10 @@ class LibraryFilesStep(_LibraryStep):
             return plan
         root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["system_files"])
         self._files_or_games(plan, "system_files", root, "settings.folders.system_files", {each: each for each in _systems(run)}, {})
-        for copying in plan.data.copies:
-            plan.asked.append(Asked("library", f"copy the {copying.text} with your copy tool: reap doesn't copy them yet", unseen=False))
-            plan.notes.append(NOT_YET)
-            plan.waiting = True
         return plan
 
     def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
-        return [Outcome(True, f"library: {copying.text} not copied: reap doesn't copy them yet; run your copy tool", pending=True)
-                for copying in plan.data.copies]
+        return self._copy(run, plan)
 
 
 def _something_to_do(earlier: dict[str, StepPlan]) -> bool:
````

- [ ] Apply the first block, the tests, and see them fail: `uv run --isolated --python 3.13 pytest -q tests/test_library_system_files.py tests/test_library_step.py tests/test_library_commands.py`
- [ ] Apply the second block, run them again and see them pass.
- [ ] The whole suite on both Pythons.
- [ ] Commit: `reap apply copies your library's system files before it sets the apps up`

---

## After the build

- A fresh independent review of the branch against `docs/topics/library.md#the-system-files` and the design's row 3.
- `reap plan` and `reap apply` on the simulated device with a `library:` block and the stand-in, and what they printed in the task file.
- Leftovers in `tasks/backlog.md`.

## What the build and the review changed

The code blocks above are what was pre-flighted. Running the code, first by the builder and then by the reviewer over some 4,200 random cases,
found what they lacked, and the branch differs from them in this:

- `LibraryPlan.brings` became `LibraryPlan.system_files`, set while any system file is left, whether or not there is room for them.
- `Arriving` also holds the files that are *late*: not to be copied now, or not come by the time `apply` looks. One of those on the device at another
  size is cut short, and no app gets it. In the blocks above it went to the app and then kept the whole one out.
- A pick whose files didn't all come whole fails, where it was listed as ready or passed over.
- `_planned_copies` knows a file by its own name too, so the other of two files for one place isn't copied in its stead, and without case.
- The note on files that can't be compared yet is true of either file, and a pick is said to wait only for files at its folder's top.

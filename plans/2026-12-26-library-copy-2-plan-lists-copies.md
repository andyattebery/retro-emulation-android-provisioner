# Library copy, piece 2: `plan` lists the copies. Implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task by task.

**Goal:** `library:` in the config makes `reap plan` list what your copy tool would copy to the device, checked against reap's own
folders and the room there is; `apply` copies nothing yet and says so.

**Architecture:** a new unit `reap.library` at layer 4 (schema, caller, checks, two steps), the config block in `reap.config`, and
one fact from the settings step (ES-DE's artwork folder), handed to the last step by `pipeline.py`.

**Spec:** `plans/2026-12-25-library-copy-design.md` (row 2 of its pieces), `tasks/2026-12-26-copy-library-interface.md`,
`docs/topics/library.md` (written first; the code follows it).

## Global constraints

- Python 3.11 and 3.13. No new dependency. Imports only from a lower layer (`tests/test_architecture.py`).
- Tests use no network, no library machine, no real copy tool, no handheld. No golden or expected-output files.
- reap only ever asks for a report: `--rsync-dry-run` always, `--force` never, nothing deleted.
- The user's words are the design's (`card`, `set`, `games`, `system_files`, `artwork`); `reap.library.report` and
  `reap.library.tool` alone know the tool's (`sd`, `variant`, `roms`, `bios`, `media`).
- Commits: subject line only, no body, no trailers. Never push, merge or rebase.
- Not in this piece: copying, `library.artwork`, `systems.<system>.library.set`, `card:` in a folder, the record beside
  `state.json`, the lock, and the settings step planning from files to come (pieces 3 to 6).

## Pieces and flow

| unit | does |
|---|---|
| `reap.config.paths` | a path on a device: resolved, written, compared (moved out of `reap.settings`, whose modules still import the names) |
| `reap.config.library` | the config block's words, its defaults, and a merged block as a `Library` |
| `reap.library.report` | the closed schema, in reap's words; a refusal; "every folder is missing" |
| `reap.library.tool` | the command line, starting it, and whether it starts |
| `reap.library.check` | do the folders agree; does a kind fit |
| `reap.library.step` | `library files` and `library games`: ask, check, list |
| `reap.settings.artwork` | where ES-DE's artwork folder is, or will be |

`plan`: apps, grants, cores, `library files` (asks about system files), settings, Obtainium import, `library games` (asks about games
and artwork, unless the first got no report). A step with nothing to copy is `idle`: `apply` passes it over, so a config with no
`library` behaves as before, down to what is said when a device is lost.

## Decisions in this plan

- A copy left to make is a change that waits for you (`changes`, `waiting`, an `Asked`, a pending outcome): exit 2, and
  `reap by-hand` lists it. `apply` can't settle it yet, and "nothing to do" would be untrue.
- `copy: []` turns the library off in a profile, since the waterfall has no unset.
- A system the tool doesn't know is refused by the tool for the whole list, naming it. The design has that one system left out;
  reap would have to read the tool's text to do that, which it never does.
- When every folder is missing on the library's side, `plan` says nothing was checked, as a note. Whether the tool should refuse
  such a report is the user's to decide in copy-library, and stays in the backlog.
- reap says on standard error that it is asking, since a report can take minutes.

## Backlog lines that touch these files

- "library copy → the user, in copy-library: … refused outright when every source folder is missing": kept.
- "library copy → the orchestration session … Piece 2 in reap": settled by this plan.
- "library-copy-design → piece 2 …: measure how long one report takes": measured; the outcome goes to the user on decision 2.
- "library-copy-design → piece 5 …: an old set left on a device": kept.
- "copy-library isn't published": kept.

---

### Task 1: paths on a device, and where ES-DE keeps its artwork

**Interfaces.** Produces `reap.config.paths`: `PRIMARY`, `absolute(storage, folder)`, `your_folder(storage, value)`, `volume_of(path)`,
`plain(folder)`, `alike(path)`; `reap.settings.artwork.artwork_folder(plan: StepPlan) -> str | None`.

The five functions move as they are; `reap.settings.places` and `reap.settings.wanted` import them, so no other module changes.

- Create `tests/test_settings_artwork.py`:

```python
"""Where ES-DE keeps its artwork, from the settings step's plan (reap.settings.artwork)."""

import pytest

from reap.settings.artwork import artwork_folder
from tests.test_settings_formats import ES
from tests.test_settings_step import ES_SETTINGS, ESDE, MANAGE, STORAGE, TREE, bench, install, nova_device, planned


def esde(tmp_path, dev, outcome="unchanged", config=""):
    apps = [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))]
    b = bench(tmp_path, dev, apps, config=f"apps: {{obtainium: {{install: false}}, esde: {{{config}}}}}\n")
    return artwork_folder(b.step.plan(b.run, b.earlier))


@pytest.fixture
def opened():
    """A Nova where ES-DE has been set up, with its data folder picked in ES-DE."""
    dev = nova_device()
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    dev.grant_table = f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
    dev.remote_files[ES_SETTINGS] = ES
    return dev


def test_in_its_data_folder(tmp_path, opened):
    assert esde(tmp_path, opened) == f"{STORAGE}/ES-DE/downloaded_media"


def test_where_its_key_says(tmp_path, opened):
    opened.remote_files[ES_SETTINGS] = ES + b'<string name="MediaDirectory" value="/storage/1234-ABCD/Media" />\n'
    assert esde(tmp_path, opened) == "/storage/1234-ABCD/Media"


def test_where_its_data_folder_will_be_once_you_pick_it(tmp_path, opened):
    assert esde(tmp_path, opened, config="data_folder: Emulators/ES-DE") == f"{STORAGE}/Emulators/ES-DE/downloaded_media"


def test_before_it_has_ever_been_opened(tmp_path):
    assert esde(tmp_path / "a", nova_device(), outcome="install") == f"{STORAGE}/ES-DE/downloaded_media"
    assert esde(tmp_path / "b", nova_device(), outcome="install", config="data_folder: Emulators/ES-DE") \
        == f"{STORAGE}/Emulators/ES-DE/downloaded_media"


def test_no_frontend_no_folder(tmp_path):
    b = bench(tmp_path, nova_device(), [])
    assert artwork_folder(b.step.plan(b.run, b.earlier)) is None
```

- Create `src/reap/config/paths.py`:

```python
"""Paths on a device (docs/topics/settings.md#folders): one of yours resolved under `device.storage`, and a folder as reap
writes it and as it compares it."""

from __future__ import annotations

import re
from typing import Any

from reap.appdata import no_folder, text

PRIMARY = "/storage/emulated/0"  # the primary volume, internal storage
_PRIMARY_ROOTS = (PRIMARY, "/sdcard")


def absolute(storage: str, folder: str) -> str:
    """A path of yours on the device: relative to `device.storage` unless it starts with `/`, without trailing slashes (the
    folder's or the storage's), so it compares equal to the same folder found on the device."""
    folder = folder.rstrip("/") or folder
    return folder if folder.startswith("/") else f"{storage.rstrip('/')}/{folder}"


def your_folder(storage: str, value: Any) -> str | None:
    """A `folders.*` value on the device, as `absolute` gives it; None for `none`, which leaves the folder where the app
    keeps it (docs/topics/settings.md#folders)."""
    return None if no_folder(value) else absolute(storage, text(value))


def volume_of(path: str) -> str:
    """`primary` for a path on the primary volume, `removable` for anything else."""
    return "primary" if any(path == root or path.startswith(root + "/") for root in _PRIMARY_ROOTS) else "removable"


def plain(folder: str) -> str:
    """A folder as reap writes it, so two names for one are equal: a key can say `/sdcard`, end in a slash, or have two in
    a row."""
    folder = re.sub("/+", "/", folder).rstrip("/")
    return PRIMARY + folder.removeprefix("/sdcard") if f"{folder}/".startswith("/sdcard/") else folder


def alike(path: str) -> str:
    """A path as reap compares it, equal for any of its names: as `plain` writes it, and without case, as in Android's
    shared storage."""
    return plain(path).casefold()
```

- Create `src/reap/settings/artwork.py`:

```python
"""Where a frontend keeps its artwork (docs/topics/library.md#how-the-two-tools-stay-in-step), which the library's games step
compares with where your copy tool puts it. reap moves nothing there: the folder is ES-DE's to name."""

from __future__ import annotations

from reap.run import StepPlan
from reap.settings.files import AppWork, Reads
from reap.settings.places import _base, _holding, _under, data_place

ARTWORK = "downloaded_media"  # the place a frontend's stored scan gives its artwork folder


def _artwork(reads: Reads, work: AppWork) -> str | None:
    """The folder a key of the app's names, else the one in its data folder: where that is, or will be once you've picked it,
    or, for an app never opened, where the app makes it. None for an app with no such place."""
    place = reads.facts.places.get(ARTWORK)
    if place is None:
        return None
    located = reads.located(ARTWORK)
    if located.how == "key":
        return located.path
    data = data_place(reads.facts)
    folder = work.moving.get(data) or reads.located(data).path
    if folder is None:
        default = _holding(reads.ctx, reads.facts.places[data])
        folder = _under(_base(reads.ctx, default.base, frozenset({data}))[0], default.path)
    return _under(folder, place.at[0].path)


def artwork_folder(plan: StepPlan) -> str | None:
    """The artwork folder of the frontend in a settings plan; None for a device with none."""
    return next((work.artwork for work in plan.data.apps if work.artwork is not None), None)
```

- Modify `src/reap/settings/wanted.py`:

```diff
@@ -12,6 +12,7 @@ from typing import Any, Iterator
 from reap.appdata import (
     NO_SHADER, ONE_ACTION_FORMATS, Arrangement, Binds, ByHand, Command, Controller, Facts, Mapping, Route, Setting, StoredScan,
-    find_key, no_folder, same_value, text,
+    find_key, same_value, text,
 )
+from reap.config.paths import absolute, your_folder
 from reap.config.settings import InEffect
 from reap.settings.encoders import NO_FACTS, Unencodable, encode
@@ -109,17 +110,4 @@ def arrangement_for(controller: Controller | None, mode: str) -> tuple[Arrangeme
 
 
-def absolute(storage: str, folder: str) -> str:
-    """A path of yours on the device: relative to `device.storage` unless it starts with `/`, without trailing slashes (the
-    folder's or the storage's), so it compares equal to the same folder found on the device."""
-    folder = folder.rstrip("/") or folder
-    return folder if folder.startswith("/") else f"{storage.rstrip('/')}/{folder}"
-
-
-def your_folder(storage: str, value: Any) -> str | None:
-    """A `folders.*` value on the device, as `absolute` gives it; None for `none`, which leaves the folder where the app
-    keeps it (docs/topics/settings.md#folders)."""
-    return None if no_folder(value) else absolute(storage, text(value))
-
-
 def join_and(items: list[str]) -> str:
     """`a`, `a and b`, `a, b and c`."""
```

- Modify `src/reap/settings/places.py`:

```diff
@@ -23,10 +23,9 @@ from typing import Callable, Iterable
 from reap.access import Access
 from reap.appdata import Alternative, Condition, Facts, Key, Mover, Place, find_key
+from reap.config.paths import PRIMARY, absolute, alike as _alike, plain as _plain, volume_of
 from reap.device.facts import uri_to_path
-from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, join_and
+from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, join_and
 
 _UNSET = "default"  # RetroArch's value for a path key left unset; its stored keys carry no default of their own
-PRIMARY = "/storage/emulated/0"  # the primary volume: the app_external and shared bases are on it
-_PRIMARY_ROOTS = (PRIMARY, "/sdcard")
 _VOLUME_ROOT = r"(?:/storage/emulated/0|/sdcard|/storage/[0-9A-F]{4}-[0-9A-F]{4})"  # the primary volume or an SD card
 # What Android 11+'s folder picker won't grant: a volume's root, its Download folder (a subfolder is fine), and its
@@ -45,5 +44,5 @@ Given = Mapping[tuple[str, tuple[str, ...]], str]
 _NONE_GIVEN: Given = MappingProxyType({})
 
-__all__ = [  # absolute and join_and: reap.settings.wanted's
+__all__ = [  # PRIMARY, absolute and volume_of: reap.config.paths'; join_and: reap.settings.wanted's
     "DATA_FOLDER", "PRIMARY", "SYSTEM_PURPOSES", "AppContext", "FolderMove", "Given", "Located", "absolute", "conditions",
     "data_place", "holds_instead", "is_default", "is_volume_root", "join_and", "locate", "move", "named_after_pad",
@@ -114,22 +113,4 @@ class AppContext:
 
 
-def volume_of(path: str) -> str:
-    """`primary` for a path on the primary volume, `removable` for anything else."""
-    return "primary" if any(path == root or path.startswith(root + "/") for root in _PRIMARY_ROOTS) else "removable"
-
-
-def _plain(folder: str) -> str:
-    """A folder as reap writes it, so two names for one are equal: a key can say `/sdcard`, end in a slash, or have two in
-    a row."""
-    folder = re.sub("/+", "/", folder).rstrip("/")
-    return PRIMARY + folder.removeprefix("/sdcard") if f"{folder}/".startswith("/sdcard/") else folder
-
-
-def _alike(path: str) -> str:
-    """A path as reap compares it, equal for any of its names: as `_plain` writes it, and without case, as in Android's
-    shared storage."""
-    return _plain(path).casefold()
-
-
 def is_volume_root(path: str) -> bool:
     """Whether a folder is a volume's root, which holds everything on the volume, not one app's files."""
```

- Modify `src/reap/settings/files.py`:

```diff
@@ -98,5 +98,6 @@ class AppWork:
     that. `build` is the app's versionCode once the apps step has run. `later` says the app's own files weren't there, so
     its per-core and per-system files follow on a later run. `raw` holds your keys of the app's own (`apps.<app>.raw`) that
-    adb can write, and `asked` everything there is for you to do in the app, what you were told before included."""
+    adb can write, and `asked` everything there is for you to do in the app, what you were told before included. `artwork` is a
+    frontend's artwork folder (reap.settings.artwork)."""
 
     key: str
@@ -126,4 +127,5 @@ class AppWork:
     raw: list[KeyChange] = field(default_factory=list)
     asked: list[Asked] = field(default_factory=list)
+    artwork: str | None = None
```

- Modify `src/reap/settings/step.py`:

```diff
@@ -28,4 +28,5 @@ from reap.install.plan import AppPlan
 from reap.install.step import CHANGES, AppsPlan
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
+from reap.settings.artwork import _artwork
 from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
@@ -465,4 +466,5 @@ class SettingsStep:
             work.picked = [grant for grant in reads.ctx.grants if grant not in placed and reads.exists(grant)]
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
+            work.artwork = _artwork(reads, work)  # last: what it reads is no part of the app's own work
         else:  # every setting by hand, so no file per folder: a system's own settings don't reach it
             work.notes += [note.text for note in _no_folder_notes(run.resolved, self.settings, key)]
```

- [ ] Write the tests above, run them and see them fail: `uv run --isolated --python 3.13 pytest -q tests/test_settings_artwork.py`
- [ ] Write the code above.
- [ ] Run them again, and see them pass: `uv run --isolated --python 3.13 pytest -q tests/test_settings_artwork.py tests/test_settings_places.py tests/test_settings_step.py tests/test_architecture.py`
- [ ] Commit: `The settings step says where ES-DE's artwork folder is, and paths on a device have a module of their own` (subject line only, no trailers)


### Task 2: `library:` in the config

**Interfaces.** Produces `reap.config.library`: `KINDS`, `STORAGES`, `Library(command, copy, keep_free)`, `command_words(command)`,
`library_of(values) -> Library | None`.

- Create `src/reap/config/library.py`:

```python
"""The `library` block of a config (docs/topics/library.md#what-you-write): the words it may use, and what a merged one
comes to. The defaults are here and not in the built-in data, which holds no `library`: a config without the block never
starts a command."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from typing import Any

KINDS = ("games", "system_files", "artwork")
STORAGES = ("card", "internal")
KEEP_FREE = 10  # GB left free on a storage your config gives no number for


@dataclass(frozen=True)
class Library:
    """How a device's library is copied: the copy tool's `command` in words, the kinds to copy, and the GB each storage keeps
    free."""

    command: tuple[str, ...]
    copy: tuple[str, ...]
    keep_free: dict[str, int | float]


def command_words(command: str) -> tuple[str, ...]:
    """A command line in words, as a shell splits one, with `~` for your home folder. ValueError for a quote left open."""
    return tuple(os.path.expanduser(word) for word in shlex.split(command))


def library_of(values: dict[str, Any]) -> Library | None:
    """A merged config's `library`; None where it names no command, and nothing is then asked or copied."""
    block = values.get("library") or {}
    if "command" not in block:
        return None
    kept = block.get("keep_free") or {}
    return Library(
        command_words(block["command"]), tuple(block.get("copy", KINDS)), {name: kept.get(name, KEEP_FREE) for name in STORAGES},
    )
```

- Modify `src/reap/config/validate.py`:

```diff
@@ -28,4 +28,5 @@ from reap.appdata import (
     shader_name,
 )
+from reap.config.library import KINDS, STORAGES, command_words, library_of
 from reap.config.match import match_tier
 from reap.config.options import options_of, owner, running_core
@@ -34,5 +35,5 @@ from reap.errors import ConfigError
 TOP_KEYS = (
     "pack", "chipsets", "system_set", "systems", "apps", "cores", "extra_apks", "obtainium", "updates", "device", "settings",
-    "shaders", "profiles",
+    "shaders", "library", "profiles",
 )
 PROFILE_TOP_KEYS = tuple(k for k in TOP_KEYS if k not in ("chipsets", "profiles"))
@@ -52,4 +53,5 @@ ENTRY_KEYS = {
     "cores": ("builds", "settings", "options"),
 }
+LIBRARY_KEYS = ("command", "copy", "keep_free")
 SHADER_KEYS = ("presets", "parameters")  # what a look in the table of shader names holds
 NO_SET = "none"  # the `system_set` that turns nothing on
@@ -129,4 +131,6 @@ def _check_layer(data, prefix, problems, *, user, system_ids, system_sets, top,
         elif key == "shaders":
             _check_shaders(value, path, problems)
+        elif key == "library":
+            _check_library(value, path, problems)
         else:
             _check_profiles(value, path, problems, user=user, system_ids=system_ids, system_sets=system_sets, settings=settings, apps=apps)
@@ -142,4 +146,41 @@ def _check_system_set(value, path, problems, system_sets) -> None:
 
 
+def _check_library(value, path, problems) -> None:
+    """A tier's `library:`, how your copy tool is started and what it copies (docs/topics/library.md#what-you-write)."""
+    if not isinstance(value, dict):
+        problems.add(f"{path}: expected a map")
+        return
+    for key, val in value.items():
+        here = f"{path}.{key}"
+        if key not in LIBRARY_KEYS:
+            problems.unknown(path, key, LIBRARY_KEYS)
+        elif key == "command":
+            try:
+                words = command_words(val) if isinstance(val, str) else ()
+            except ValueError as exc:
+                problems.add(f"{here}: not a command line ({str(exc).lower()})")
+            else:
+                if not words or not words[0]:
+                    problems.add(f"{here}: expected a command line, such as copy-library")
+        elif key == "copy":
+            if not isinstance(val, list):
+                problems.add(f"{here}: expected a list of kinds, such as [{', '.join(KINDS)}]")
+                continue
+            for kind in val:
+                if kind not in KINDS:
+                    hint = _hint(kind, KINDS) or f" (they are: {', '.join(KINDS)})"
+                    problems.add(f"{here}: `{kind}` isn't a kind{hint}")
+            for kind in sorted({kind for kind in KINDS if val.count(kind) > 1}):
+                problems.add(f"{here}: `{kind}` is listed twice")
+        elif not isinstance(val, dict):
+            problems.add(f"{here}: expected a map of a storage to a number of GB")
+        else:
+            for storage, gb in val.items():
+                if storage not in STORAGES:
+                    problems.unknown(here, storage, STORAGES)
+                elif isinstance(gb, bool) or not isinstance(gb, (int, float)) or not 0 <= gb < math.inf:
+                    problems.add(f"{here}.{storage}: expected a number of GB, 0 or more, not {gb!r}")
+
+
 def _check_section(section, value, path, problems) -> None:
     if not isinstance(value, dict):
@@ -603,4 +644,9 @@ def validate_resolved(
                 for problem in shader_problems(name, table[name], facts):
                     problems.add(problem)
+    library = library_of(values)
+    named = _has(values, ("settings", "folders", "roms"))
+    if library is not None and "games" in library.copy and named and no_folder(values["settings"]["folders"]["roms"]):
+        problems.add("library.copy has games, and settings.folders.roms is none: reap couldn't tell an app where they are. Give"
+                     " folders.roms a folder, or leave games out of library.copy")
     apps = values.get("apps", {})
     cores = values.get("cores", {})
```

- Modify `tests/test_validate.py`:

```diff
@@ -6,7 +6,12 @@ from reap.appdata import (
     Alternative, Apps, Build, Facts, Key, ListRule, Mover, Place, Source, StoredScan, load_settings, save_stored,
 )
+from reap.config.builtin import load_builtin
+from reap.config.library import library_of
+from reap.config.resolve import resolve
 from reap.config.user import load_user
 from reap.config.validate import check_chipsets, check_system_sets, is_package_name, validate_layer, validate_resolved
+from reap.device.facts import read_facts
 from reap.errors import ConfigError
+from tests.fakes import FakeDevice
 from tests.test_appdata import FACTS, NOVA_CONTROLLER, NOVA_SCREEN
 
@@ -436,2 +441,44 @@ def test_a_built_in_set_that_is_wrong_is_refused(name, systems, message):
         check_system_sets({name: {"description": "d", "systems": systems}}, "built-in system_sets.yaml", IDS)
     assert message in str(info.value)
+
+
+@pytest.mark.parametrize("block, message", [
+    ("copy-library", "library: expected a map"),
+    ({"comand": "x"}, "library: unknown key `comand` (did you mean `command`?)"),
+    ({"command": ["copy-library"]}, "library.command: expected a command line, such as copy-library"),
+    ({"command": "  "}, "library.command: expected a command line, such as copy-library"),
+    ({"command": "'' x"}, "library.command: expected a command line, such as copy-library"),
+    ({"command": "uv run 'x"}, "library.command: not a command line (no closing quotation)"),
+    ({"copy": "games"}, "library.copy: expected a list of kinds, such as [games, system_files, artwork]"),
+    ({"copy": ["game"]}, "library.copy: `game` isn't a kind (did you mean `games`?)"),
+    ({"copy": ["bios"]}, "library.copy: `bios` isn't a kind (they are: games, system_files, artwork)"),
+    ({"copy": ["games", "games"]}, "library.copy: `games` is listed twice"),
+    ({"keep_free": 10}, "library.keep_free: expected a map of a storage to a number of GB"),
+    ({"keep_free": {"sd": 10}}, "library.keep_free: unknown key `sd`"),
+    ({"keep_free": {"card": -1}}, "library.keep_free.card: expected a number of GB, 0 or more, not -1"),
+    ({"keep_free": {"card": True}}, "library.keep_free.card: expected a number of GB"),
+    ({"keep_free": {"card": float("nan")}}, "library.keep_free.card: expected a number of GB"),
+])
+def test_a_library_block_that_is_wrong_names_the_key(block, message):
+    assert message in problems({"library": block})
+    assert f"profiles[0].{message}" in problems({"profiles": [{"name": "a", "match": {"model": "X"}, "library": block}]})
+
+
+def test_a_library_block_in_a_profile_adds_to_the_top_levels(tmp_path):
+    builtin = load_builtin()
+    user = {"library": {"command": "copy-library", "keep_free": {"card": 20}},
+            "profiles": [{"name": "small", "match": {"serial": "THOR0001"}, "library": {"copy": [], "keep_free": {"internal": 0}}}]}
+    validate_layer(user, "config.yaml", user=True, system_ids=IDS)
+    got = library_of(resolve(builtin, user, read_facts(FakeDevice())).values)
+    assert (got.command, got.copy, got.keep_free) == (("copy-library",), (), {"card": 20, "internal": 0})
+
+
+def test_games_to_copy_need_a_rom_folder():
+    def resolved(library):
+        user = {"library": library, "settings": {"folders": {"roms": "none"}}}
+        return resolve(load_builtin(), user, read_facts(FakeDevice()))
+
+    with pytest.raises(ConfigError, match="library.copy has games, and settings.folders.roms is none"):
+        resolved({"command": "copy-library"})
+    resolved({"command": "copy-library", "copy": ["system_files"]})
+    resolved({"copy": ["games"]})  # with no command nothing is copied
```

- Modify `tests/test_builtin_data.py`:

```diff
@@ -234,2 +234,7 @@ def test_a_models_file_named_for_another_profile_is_refused(tmp_path):
     with pytest.raises(ConfigError, match="models/thor.json: it is rp-nova's, not thor's"):
         load_builtin(data)
+
+
+def test_no_built_in_tier_turns_the_library_on():
+    builtin = load_builtin()
+    assert [tier for tier in (builtin.defaults, *builtin.profiles) if "library" in tier] == []
```

- [ ] Write the tests above, run them and see them fail: `uv run --isolated --python 3.13 pytest -q tests/test_validate.py`
- [ ] Write the code above.
- [ ] Run them again, and see them pass: `uv run --isolated --python 3.13 pytest -q tests/test_validate.py tests/test_builtin_data.py`
- [ ] Commit: `A config can name your copy tool, the kinds it copies and the room it leaves` (subject line only, no trailers)


### Task 3: the report, the caller and the checks

**Interfaces.** Consumes `Library`, `alike`. Produces `read_report(text) -> Report | Refusal`; `ask(library, serial, kinds, systems,
artwork_on=None) -> Report | Refusal`, `starts(command) -> str | None`; `disagreement(report, kind, root, folders) -> (theirs, ours) |
None`, `room(report, kind, taken) -> Room`, `size(count) -> str`. `src/reap/library/__init__.py` is empty.

- Create `tests/fakelibrary.py`:

```python
"""A stand-in for your copy tool: a script `library.command` starts like the real one. It prints the parts of a made-up report
that its `--only` asks for, and writes down how it was started. Nothing here is a real library, device or tool."""

from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path

CARD, INTERNAL = "/storage/1234-ABCD", "/storage/emulated/0"
GB = 10**9
_SCRIPT = '''
import json, os, sys
from pathlib import Path
here = Path(__file__).parent
with open(here / "calls.jsonl", "a") as calls:
    calls.write(json.dumps({"argv": sys.argv[1:], "serial": os.environ.get("ANDROID_SERIAL")}) + "\\n")
answer = json.loads((here / "answer.json").read_text())
sys.stderr.write(answer["stderr"])
said = answer["stdout"]
if not isinstance(said, str):
    only = [sys.argv[i + 1] for i, word in enumerate(sys.argv) if word == "--only"]
    for part in ("transfers", "not_copied"):
        if part in said:
            said[part] = [each for each in said[part] if each["kind"] in only]
    said = json.dumps(said)
sys.stdout.write(said)
sys.exit(answer["exit"])
'''


class FakeLibrary:
    """`command` goes in a config. `answers` sets what it says: a report or a refusal as the tool prints it, or bare text."""

    def __init__(self, folder: Path):
        self.folder = folder / "copy tool"  # a space, as a real path may have
        self.folder.mkdir(parents=True)
        script = self.folder / "tool.py"
        script.write_text(_SCRIPT, encoding="utf-8")
        self.command = shlex.join([Path(sys.executable).as_posix(), script.as_posix()])
        self.answers(report())

    def answers(self, stdout, exit: int = 0, stderr: str = "") -> None:
        said = json.dumps({"stdout": stdout, "exit": exit, "stderr": stderr})
        (self.folder / "answer.json").write_text(said, encoding="utf-8")

    @property
    def calls(self) -> list[dict]:
        log = self.folder / "calls.jsonl"
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []


def report(*transfers: dict, not_copied=(), serial="FAKE1", card=402 * GB, internal=105 * GB, macos_files=0) -> dict:
    """A report on a device with a card (`card=None`: without one), each storage keeping 10 GB."""
    storages = {"internal": {"root": INTERNAL, "free": internal, "keep_free": 10 * GB}}
    if card is not None:
        storages["sd"] = {"root": CARD, "free": card, "keep_free": 10 * GB}
    return {
        "format": 1, "device": {"serial": serial, "model": "TestThor"}, "storages": storages, "transfers": list(transfers),
        "not_copied": [{"kind": kind, "system": system, "reason": reason} for kind, system, reason in not_copied],
        "macos_files": macos_files,
    }


def _transfer(kind, system, to, held, send) -> dict:
    left = held if send is None else send
    return {"kind": kind, "system": system, "storage": "sd" if to.startswith(CARD) else "internal", "to": to,
            "files": 3, "bytes": held, "send": {"files": 3 if left else 0, "bytes": left}}


def games(system, folder, held, send=None, root=f"{CARD}/ROMs") -> dict:
    """One system's games, `held` bytes in the library, `send` of them (all, unless given) still to copy."""
    return {**_transfer("roms", system, f"{root}/{folder}", held, send), "variant": "best", "variants": {"best": held, "tiny": None}}


def files(system, held, send=None, root=f"{CARD}/BIOS") -> dict:
    return {**_transfer("bios", system, f"{root}/{system}", held, send), "names": {"sub/a.bin": held}}


def artwork(folder, system, held, send=None, root=f"{INTERNAL}/ES-DE/downloaded_media") -> dict:
    return _transfer("media", system, f"{root}/{folder}", held, send)


def refusal(message, why="refused") -> dict:
    return {"format": 1, "refused": {"why": why, "message": message}}
```

- Create `tests/test_library_report.py`:

```python
import copy
import json

import pytest

from reap.errors import LibraryError
from reap.library.report import Refusal, read_report
from tests.fakelibrary import CARD, GB, INTERNAL, artwork, files, games, refusal, report

FULL = report(
    files("sony_playstation", 512), games("sony_playstation", "psx", 40 * GB, 2 * GB), artwork("psx", "sony_playstation", 9),
    not_copied=[("roms", "microsoft_xbox", "no source ROMs")], macos_files=4,
)


def test_a_report_comes_out_in_reaps_words():
    got = read_report(json.dumps(FULL))
    [bios], [roms], [media] = got.of("system_files"), got.of("games"), got.of("artwork")
    assert (bios.storage, bios.to, bios.names) == ("card", f"{CARD}/BIOS/sony_playstation", {"sub/a.bin": 512})
    assert (roms.bytes, roms.send_bytes, roms.set, roms.sets) == (40 * GB, 2 * GB, "best", {"best": 40 * GB, "tiny": None})
    assert (media.storage, media.set, media.names) == ("internal", None, None)
    assert got.storages["card"].free == 402 * GB and got.storages["internal"].root == INTERNAL
    assert got.left_out("games", "no source ROMs") == ["microsoft_xbox"] and got.macos_files == 4


def changed(change):
    data = copy.deepcopy(FULL)
    change(data)
    return json.dumps(data)


@pytest.mark.parametrize("change, says", [
    (lambda d: d.pop("macos_files"), "the report: no `macos_files`"),
    (lambda d: d.update(extra=1), "the report: unknown field `extra`"),
    (lambda d: d["storages"]["sd"].update(free="1"), "storages.sd.free: expected a whole number"),
    (lambda d: d["storages"].update(usb=d["storages"]["sd"]), "storages: 'usb' is none of sd, internal"),
    (lambda d: d["transfers"][0].update(kind="saves"), "transfers[0].kind: 'saves' is none of bios, roms, media"),
    (lambda d: d["transfers"][0].pop("names"), "transfers[0]: no `names`"),
    (lambda d: d["transfers"][1].update(variant="huge"), "transfers[1].variant: 'huge' is none of best, tiny"),
    (lambda d: d["transfers"][1].update(to="ROMs/psx"), "transfers[1].to: expected an absolute path"),
    (lambda d: d["transfers"][1].update(to="/storage/9999-0000/ROMs/psx"), "isn't on its storage"),
    (lambda d: d["storages"].pop("sd"), "transfers[0].storage: `sd` isn't in storages"),
    (lambda d: d["transfers"][2]["send"].update(files=True), "transfers[2].send.files: expected a whole number"),
    (lambda d: d["not_copied"][0].update(reason="felt like it"), "not_copied[0].reason"),
    (lambda d: d.update(transfers={}), "transfers: expected a list"),
])
def test_a_report_not_as_the_schema_has_it_is_refused_naming_the_field(change, says):
    with pytest.raises(LibraryError) as caught:
        read_report(changed(change))
    assert says in str(caught.value)


def test_another_format_is_said_as_that_whatever_else_changed():
    with pytest.raises(LibraryError, match="has format 2, and reap reads format 1"):
        read_report('{"format": 2, "copies": []}')


@pytest.mark.parametrize("text", ["Measuring the sources...", "[]", "null", '{"format": 1}'])
def test_anything_but_a_report_is_refused(text):
    with pytest.raises(LibraryError):
        read_report(text)


def test_a_refusal_tells_unreachable_from_the_rest_and_is_one_line():
    assert read_report(json.dumps(refusal("could not read\n  nas: refused", "unreachable"))) == Refusal(True, "could not read nas: refused")
    assert read_report(json.dumps(refusal("no such set"))) == Refusal(False, "no such set")


def test_a_library_with_none_of_its_folders_is_missing_and_an_empty_or_copied_one_isnt():
    gone = report(not_copied=[("roms", "nintendo_snes", "ROMs missing on the source"), ("media", "nintendo_snes", "media missing on the source")])
    assert read_report(json.dumps(gone)).missing
    none = report(not_copied=[("bios", "nintendo_snes", "no BIOS source")])
    copied = report(games("nintendo_snes", "snes", GB, 0), not_copied=[("roms", "sony_psp", "ROMs missing on the source")])
    assert not read_report(json.dumps(none)).missing and not read_report(json.dumps(copied)).missing
```

- Create `tests/test_library_tool.py`:

```python
import ast
import itertools
from pathlib import Path

import pytest

import reap.library
from reap.config.library import KINDS, STORAGES, library_of
from reap.errors import LibraryError
from reap.library.report import Refusal
from reap.library.tool import arguments, ask, starts
from tests.fakelibrary import GB, FakeLibrary, files, games, refusal, report


def library(command="copy-library", **block):
    return library_of({"library": {"command": command, **block}})


def test_the_defaults_are_all_three_kinds_and_10_gb():
    got = library()
    assert (got.command, got.copy, got.keep_free) == (("copy-library",), KINDS, {"card": 10, "internal": 10})
    assert library(keep_free={"card": 2.5}).keep_free == {"card": 2.5, "internal": 10}
    assert library_of({}) is None and library_of({"library": {"copy": ["games"]}}) is None


def test_a_command_line_is_split_as_a_shell_does_with_home_filled_in(monkeypatch):
    monkeypatch.setenv("HOME", "/home/me")
    monkeypatch.setenv("USERPROFILE", "/home/me")
    assert library("uv run --project ~/copy-library 'copy library'").command == (
        "uv", "run", "--project", "/home/me/copy-library", "copy library")


def test_the_command_line():
    got = arguments(library(keep_free={"card": 2.5}), ["games", "artwork"], ["nintendo_snes", "sony_playstation"], "card")
    assert got == [
        "copy", "android", "/", "nintendo_snes,sony_playstation", "--adb", "--rsync-dry-run", "--json",
        "--only", "roms", "--only", "media", "--keep-free-gb", "sd=2.5", "--keep-free-gb", "internal=10", "--esde-dir", "sd",
    ]


def test_every_command_line_only_asks():
    """docs/topics/library.md#what-reap-never-does: always the dry run, never --force, never `clean`."""
    for count in range(1, len(KINDS) + 1):
        for kinds, storage in itertools.product(itertools.combinations(KINDS, count), (None, *STORAGES)):
            words = arguments(library(), kinds, ["nintendo_snes"], storage)
            assert words[0] == "copy" and {"--adb", "--rsync-dry-run", "--json"} <= set(words)
            assert not {"--force", "--yes", "--delete", "clean"} & set(words)


def test_the_library_fetches_nothing():
    for path in Path(reap.library.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [alias.name for alias in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else []
            names += [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            assert not [name for name in names if name in ("reap.net", "net") or name.startswith(("urllib", "http", "socket"))], path


def test_ask_names_the_device_and_reads_the_report(tmp_path):
    tool = FakeLibrary(tmp_path)
    tool.answers(report(games("nintendo_snes", "snes", GB), files("nintendo_snes", 8)))
    got = ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"])
    assert [each.kind for each in got.transfers] == ["games"]
    [call] = tool.calls
    assert call["serial"] == "FAKE1" and call["argv"][:4] == ["copy", "android", "/", "nintendo_snes"]


def test_a_refusal_is_an_answer_though_it_exits_1(tmp_path):
    tool = FakeLibrary(tmp_path)
    tool.answers(refusal("nas is away", "unreachable"), exit=1)
    assert ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"]) == Refusal(True, "nas is away")


@pytest.mark.parametrize("answer, says", [
    ({"stdout": "", "exit": 2, "stderr": "usage: …\ncopy: error: unrecognized arguments: --json\n"},
     r"gave no report \(exit 2: copy: error: unrecognized arguments: --json\)"),
    ({"stdout": "", "exit": 0}, r"gave no report \(exit 0\)"),
    ({"stdout": "12 systems, 40 transfers"}, "something other than its report"),
    ({"stdout": report(serial="OTHER")}, "reported on the device OTHER, and reap asked about FAKE1"),
    ({"stdout": report(games("sony_psp", "psp", GB))}, "has games of sony_psp, which reap didn't ask about"),
])
def test_an_answer_that_is_no_report_on_what_was_asked(tmp_path, answer, says):
    tool = FakeLibrary(tmp_path)
    tool.answers(**answer)
    with pytest.raises(LibraryError, match=says):
        ask(library(tool.command), "FAKE1", ["games"], ["nintendo_snes"])


def test_a_command_that_isnt_there(tmp_path):
    missing = str(tmp_path / "no-such-tool")
    with pytest.raises(LibraryError, match="can't be started"):
        ask(library(f"'{missing}'"), "FAKE1", ["games"], ["nintendo_snes"])
    assert "can't be started" in starts([missing])


def test_starts_says_why_a_command_fails(tmp_path):
    tool = FakeLibrary(tmp_path)
    assert starts(library(tool.command).command) is None
    assert tool.calls == [{"argv": ["--help"], "serial": None}]
    tool.answers("", exit=1, stderr="error: no such project\n")
    assert starts(library(tool.command).command) == "your copy tool doesn't start (exit 1: error: no such project)"
```

- Create `tests/test_library_check.py`:

```python
import json

from reap.library.check import disagreement, room, size
from reap.library.report import read_report
from tests.fakelibrary import CARD, GB, INTERNAL, files, games, report

FOLDERS = {"nintendo_snes": "snes", "sony_playstation": "psx"}


def read(*transfers, **kwargs):
    return read_report(json.dumps(report(*transfers, **kwargs)))


def test_folders_agree_by_any_of_their_names():
    got = read(games("nintendo_snes", "snes", GB, root=f"{INTERNAL}/ROMs"))
    assert disagreement(got, "games", "/sdcard/roms", FOLDERS) is None


def test_another_root_is_given_as_the_two_roots():
    got = read(games("nintendo_snes", "snes", GB), games("sony_playstation", "psx", GB))
    assert disagreement(got, "games", f"{INTERNAL}/ROMs", FOLDERS) == (f"{CARD}/ROMs", f"{INTERNAL}/ROMs")


def test_another_folder_for_one_system_is_given_whole():
    got = read(games("nintendo_snes", "snes", GB), games("sony_playstation", "ps1", GB))
    assert disagreement(got, "games", f"{CARD}/ROMs", FOLDERS) == (f"{CARD}/ROMs/ps1", f"{CARD}/ROMs/psx")


def test_a_kind_is_checked_on_its_own():
    got = read(games("nintendo_snes", "snes", GB), files("nintendo_snes", 8))
    assert disagreement(got, "system_files", f"{CARD}/BIOS", {"nintendo_snes": "nintendo_snes"}) is None


def test_room_counts_what_is_still_to_send_and_what_the_kinds_before_take():
    got = read(games("nintendo_snes", "snes", 300 * GB, 200 * GB), games("sony_playstation", "psx", 100 * GB))
    here = room(got, "games", {"card": 2 * GB, "internal": 50 * GB})
    assert (here.storage, here.need, here.free, here.spare) == ("card", 300 * GB, 400 * GB, 90 * GB)


def test_what_fits_to_the_byte_has_nothing_spare_and_one_more_is_short():
    fits = room(read(games("nintendo_snes", "snes", 392 * GB)), "games", {})
    assert fits.spare == 0
    assert room(read(games("nintendo_snes", "snes", 392 * GB + 1)), "games", {}).spare == -1


def test_size():
    assert [size(n) for n in (0, 999, 8_500_000, 402 * GB)] == ["0 B", "999 B", "8.5 MB", "402.0 GB"]
```

- Modify `src/reap/errors.py`:

```diff
@@ -27,4 +27,8 @@ class CoreError(ReapError):
 
 
+class LibraryError(ReapError):
+    """Your copy tool couldn't be started, or its answer isn't a report reap can go by."""
+
+
 class CacheError(ReapError):
     """A file in reap's download cache can't be read or written."""
```

- Create `src/reap/library/report.py`:

```python
"""Your copy tool's report (docs/topics/library.md#the-report): one JSON document that says what a copy would do to a device,
or why there is none. The schema is closed: a report with a field missing, one too many or one of the wrong type is refused.
What comes out is in reap's words; the tool's own (`roms`, `sd`, `variant`) stay here and in `tool`."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from reap.errors import LibraryError

FORMAT = 1
KINDS = {"bios": "system_files", "roms": "games", "media": "artwork"}  # the tool's word -> reap's
STORAGES = {"sd": "card", "internal": "internal"}

# Why a system isn't copied, in the tool's words, and what each means.
NONE_IN_LIBRARY = ("no BIOS source", "no source ROMs")
NO_PLACE = ("no BIOS dir in this layout", "not in this layout")
MISSING = ("BIOS missing on the source", "ROMs missing on the source")
NO_ARTWORK = "media missing on the source"
_REASONS = (*NONE_IN_LIBRARY, *NO_PLACE, *MISSING, NO_ARTWORK)


@dataclass(frozen=True)
class Storage:
    """One of the device's storages, sizes in bytes: what is free on it, and what a copy leaves free."""

    root: str
    free: int
    keep_free: int


@dataclass(frozen=True)
class Transfer:
    """One folder a copy would fill: `files` and `bytes` are what the library holds for it, `send_files` and `send_bytes` what
    the device lacks of them. Games have the `set` a copy sends and `sets`, the size of each the library names (None: its
    folder isn't there). System files have `names`: each file's path under `to`, and its size."""

    kind: str
    system: str
    storage: str
    to: str
    files: int
    bytes: int
    send_files: int
    send_bytes: int
    set: str | None = None
    sets: dict[str, int | None] | None = None
    names: dict[str, int] | None = None


@dataclass(frozen=True)
class NotCopied:
    kind: str
    system: str
    reason: str


@dataclass(frozen=True)
class Report:
    serial: str
    storages: dict[str, Storage]
    transfers: tuple[Transfer, ...]
    not_copied: tuple[NotCopied, ...]
    macos_files: int

    def of(self, kind: str) -> list[Transfer]:
        return [transfer for transfer in self.transfers if transfer.kind == kind]

    def left_out(self, kind: str, *reasons: str) -> list[str]:
        """The systems the tool leaves out of a kind for any of these reasons."""
        return [each.system for each in self.not_copied if each.kind == kind and each.reason in reasons]

    @property
    def missing(self) -> bool:
        """Whether the library had none of the folders asked for, as when its disk isn't mounted: its machine still answers,
        with nothing to send. It is no sign that everything is copied."""
        return not self.transfers and any(each.reason in MISSING for each in self.not_copied)


@dataclass(frozen=True)
class Refusal:
    """Why there is no report, in the tool's words. `unreachable`: the library's machine or the device couldn't be reached,
    and the same command can work later."""

    unreachable: bool
    message: str


def read_report(text: str) -> Report | Refusal:
    """The document the tool printed. A LibraryError says what isn't as the schema has it."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise LibraryError(f"your copy tool printed something other than its report ({exc})") from exc
    if isinstance(data, dict) and data.get("format") != FORMAT:
        raise LibraryError(f"your copy tool's report has format {data.get('format')!r}, and reap reads format {FORMAT}: one of the"
                           " two is newer than the other")
    try:
        if isinstance(data, dict) and "refused" in data:
            refused = _record(_record(data, "the report", "format", "refused")["refused"], "refused", "why", "message")
            why = _one_of(refused["why"], "refused.why", ("unreachable", "refused"))
            return Refusal(why == "unreachable", " ".join(_text(refused["message"], "refused.message").split()))
        return _report(data)
    except ValueError as exc:
        raise LibraryError(f"your copy tool's report isn't one reap can read: {exc}") from exc


def _report(data: Any) -> Report:
    _record(data, "the report", "format", "device", "storages", "transfers", "not_copied", "macos_files")
    device = _record(data["device"], "device", "serial", "model")
    if device["model"] is not None:
        _text(device["model"], "device.model")
    storages = {}
    for name, each in _map(data["storages"], "storages").items():
        here = f"storages.{name}"
        _record(each, here, "root", "free", "keep_free")
        storages[STORAGES[_one_of(name, "storages", STORAGES)]] = Storage(
            _folder(each["root"], f"{here}.root"), _count(each["free"], f"{here}.free"), _count(each["keep_free"], f"{here}.keep_free"),
        )
    skipped = []
    for index, each in enumerate(_list(data["not_copied"], "not_copied")):
        here = f"not_copied[{index}]"
        _record(each, here, "kind", "system", "reason")
        skipped.append(NotCopied(
            KINDS[_one_of(each["kind"], f"{here}.kind", KINDS)], _text(each["system"], f"{here}.system"),
            _one_of(each["reason"], f"{here}.reason", _REASONS),
        ))
    return Report(
        _text(device["serial"], "device.serial"), storages,
        tuple(_transfer(each, f"transfers[{index}]", storages) for index, each in enumerate(_list(data["transfers"], "transfers"))),
        tuple(skipped), _count(data["macos_files"], "macos_files"),
    )


def _transfer(data: Any, here: str, storages: dict[str, Storage]) -> Transfer:
    kind = _one_of(_map(data, here).get("kind"), f"{here}.kind", KINDS)
    own = {"roms": ("variant", "variants"), "bios": ("names",), "media": ()}[kind]
    _record(data, here, "kind", "system", "storage", "to", "files", "bytes", "send", *own)
    storage = STORAGES[_one_of(data["storage"], f"{here}.storage", STORAGES)]
    if storage not in storages:
        raise ValueError(f"{here}.storage: `{data['storage']}` isn't in storages")
    to = _folder(data["to"], f"{here}.to")
    if not to.startswith(f"{storages[storage].root}/"):
        raise ValueError(f"{here}.to: {to} isn't on its storage, {storages[storage].root}")
    send = _record(data["send"], f"{here}.send", "files", "bytes")
    chosen = sets = names = None
    if kind == "roms":
        sets = {name: None if size is None else _count(size, f"{here}.variants.{name}")
                for name, size in _map(data["variants"], f"{here}.variants").items()}
        chosen = _one_of(data["variant"], f"{here}.variant", sets)
    elif kind == "bios":
        names = {name: _count(size, f"{here}.names.{name}") for name, size in _map(data["names"], f"{here}.names").items()}
    return Transfer(
        KINDS[kind], _text(data["system"], f"{here}.system"), storage, to,
        _count(data["files"], f"{here}.files"), _count(data["bytes"], f"{here}.bytes"),
        _count(send["files"], f"{here}.send.files"), _count(send["bytes"], f"{here}.send.bytes"), chosen, sets, names,
    )


def _map(value: Any, here: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{here}: expected a map, not {value!r}")
    return value


def _list(value: Any, here: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{here}: expected a list, not {value!r}")
    return value


def _record(value: Any, here: str, *fields: str) -> dict:
    """A map with exactly these fields."""
    got = _map(value, here).keys()
    if lacks := [field for field in fields if field not in got]:
        raise ValueError(f"{here}: no `{lacks[0]}`")
    if more := sorted(got - set(fields)):
        raise ValueError(f"{here}: unknown field `{more[0]}`")
    return value


def _text(value: Any, here: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{here}: expected text, not {value!r}")
    return value


def _one_of(value: Any, here: str, choices: Any) -> str:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{here}: {value!r} is none of {', '.join(choices)}")
    return value


def _folder(value: Any, here: str) -> str:
    if not _text(value, here).startswith("/") or value.endswith("/"):
        raise ValueError(f"{here}: expected an absolute path with no / at its end, not {value!r}")
    return value


def _count(value: Any, here: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{here}: expected a whole number, 0 or more, not {value!r}")
    return value
```

- Create `src/reap/library/tool.py`:

```python
"""The caller of your copy tool (docs/topics/library.md#the-command-reap-runs): the only code that knows its command line. It
only ever asks for a report: the tool then writes to neither side."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Collection, Sequence

from reap.config.library import Library
from reap.errors import LibraryError
from reap.library import report
from reap.library.report import Refusal, Report, read_report

_KIND = {ours: theirs for theirs, ours in report.KINDS.items()}
_STORAGE = {ours: theirs for theirs, ours in report.STORAGES.items()}


def arguments(library: Library, kinds: Sequence[str], systems: Sequence[str], artwork_on: str | None = None) -> list[str]:
    """What follows the command: a report on these kinds for these systems. `artwork_on` is the storage artwork goes to."""
    words = ["copy", "android", "/", ",".join(systems), "--adb", "--rsync-dry-run", "--json"]
    for kind in kinds:
        words += ["--only", _KIND[kind]]
    for storage, gb in library.keep_free.items():
        words += ["--keep-free-gb", f"{_STORAGE[storage]}={gb}"]
    if artwork_on is not None:
        words += ["--esde-dir", _STORAGE[artwork_on]]
    return words


def _run(words: Sequence[str], serial: str | None = None) -> subprocess.CompletedProcess:
    """The command run to its end, however long that takes. Its input is empty, so it can't take an answer meant for reap;
    ssh asks for a password on the terminal itself."""
    env = {**os.environ, "ANDROID_SERIAL": serial} if serial is not None else None
    try:
        return subprocess.run(
            list(words), stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
            check=False,
        )
    except OSError as exc:
        raise LibraryError(f"your copy tool can't be started: {words[0]}: {exc.strerror or exc}") from exc


def _why(done: subprocess.CompletedProcess) -> str:
    """How a command ended, with the last line it wrote for a person."""
    said = done.stderr.strip().splitlines()
    return f"exit {done.returncode}" + (f": {said[-1].strip()}" if said else "")


def ask(
    library: Library, serial: str, kinds: Collection[str], systems: Collection[str], artwork_on: str | None = None
) -> Report | Refusal:
    """What a copy of these kinds for these systems would do to the device adb names `serial`, or why the tool won't say. A
    LibraryError for a command that doesn't start, or whose answer isn't a report on what was asked."""
    done = _run([*library.command, *arguments(library, list(kinds), list(systems), artwork_on)], serial)
    if not done.stdout.strip():
        raise LibraryError(f"your copy tool gave no report ({_why(done)})")
    got = read_report(done.stdout)
    if isinstance(got, Refusal):
        return got
    if got.serial != serial:
        raise LibraryError(f"your copy tool reported on the device {got.serial}, and reap asked about {serial}")
    for each in (*got.transfers, *got.not_copied):
        if each.system not in systems or each.kind not in kinds:
            raise LibraryError(f"your copy tool's report has {each.kind} of {each.system}, which reap didn't ask about")
    return got


def starts(command: Sequence[str]) -> str | None:
    """Why the command doesn't start, for `reap doctor`; None when it does."""
    try:
        done = _run([*command, "--help"])
    except LibraryError as exc:
        return str(exc)
    return None if done.returncode == 0 else f"your copy tool doesn't start ({_why(done)})"
```

- Create `src/reap/library/check.py`:

```python
"""What reap works out from a report, with no device call: whether the tool's folders are reap's
(docs/topics/library.md#how-the-two-tools-stay-in-step), and whether a kind fits (docs/topics/library.md#space)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from reap.config.paths import alike
from reap.library.report import Report


def disagreement(report: Report, kind: str, root: str, folders: Mapping[str, str]) -> tuple[str, str] | None:
    """Where the tool puts a kind and where reap has it, for the first of its folders that isn't `root` and the system's name
    in `folders`; None when all of them are. Two folders that differ only in what is above the system's are given as that."""
    for transfer in report.of(kind):
        name = folders[transfer.system]
        if alike(transfer.to) != alike(f"{root}/{name}"):
            above, _, last = transfer.to.rpartition("/")
            return (above, root) if last.casefold() == name.casefold() else (transfer.to, f"{root}/{name}")
    return None


@dataclass(frozen=True)
class Room:
    """What a kind needs of its storage, in bytes. `free` is what is left there once the kinds before it are copied."""

    storage: str
    need: int
    free: int
    keep: int

    @property
    def spare(self) -> int:
        """What is left over and above what is kept free; below 0, how much is lacking."""
        return self.free - self.keep - self.need


def room(report: Report, kind: str, taken: Mapping[str, int]) -> Room:
    """`taken` is what the kinds before this one add to each storage. A kind's folders are all in one, so on one storage."""
    transfers = report.of(kind)
    name = transfers[0].storage
    storage = report.storages[name]
    return Room(name, sum(each.send_bytes for each in transfers), storage.free - taken.get(name, 0), storage.keep_free)


def size(count: int) -> str:
    """Bytes as a person reads them, in decimal units, as on a card's label."""
    for unit, factor in (("GB", 10**9), ("MB", 10**6), ("KB", 10**3)):
        if count >= factor:
            return f"{count / factor:.1f} {unit}"
    return f"{count} B"
```

- [ ] Write the tests above, run them and see them fail: `uv run --isolated --python 3.13 pytest -q tests/test_library_report.py tests/test_library_tool.py tests/test_library_check.py`
- [ ] Write the code above.
- [ ] Run them again, and see them pass: `uv run --isolated --python 3.13 pytest -q tests/test_library_report.py tests/test_library_tool.py tests/test_library_check.py tests/test_architecture.py`
- [ ] Commit: `Your copy tool's report is read, checked against reap's folders and measured against the room` (subject line only, no trailers)


### Task 4: the two steps, `--no-library` and `reap doctor`

**Interfaces.** Consumes everything above. Produces `LibraryFilesStep()`, `LibraryGamesStep(artwork=…)`, `LibraryPlan`, `StepPlan.idle`.

- Create `tests/test_library_step.py`:

```python
"""The library's two steps on a device with a card, against the stand-in tool."""

import io
from types import SimpleNamespace

import pytest

from reap.commands.common import load_configs
from reap.config.resolve import resolve
from reap.context import Context
from reap.device.facts import read_facts
from reap.library.step import NOT_YET, LibraryFilesStep, LibraryGamesStep
from reap.run import Asked, Outcome
from reap.workspace import Workspace
from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, artwork, files, games, refusal, report
from tests.fakes import FakeDevice

MEDIA = f"{INTERNAL}/ES-DE/downloaded_media"
CARD_MEDIA = f"{CARD}/ES-DE/downloaded_media"
ON_CARD = f"settings: {{folders: {{roms: {CARD}/ROMs, system_files: {CARD}/BIOS}}}}\n"
MISSING = "ROMs missing on the source"


@pytest.fixture
def tool(tmp_path):
    return FakeLibrary(tmp_path)


def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA):
    """Both steps' plans with the SNES and the PlayStation on, and what went to the error stream. `media` is ES-DE's artwork
    folder."""
    (tmp_path / "config.yaml").write_text(
        f"systems: {{nintendo_snes: {{enabled: true}}, sony_playstation: {{enabled: true}}}}\n{folders}"
        f"library:\n  command: {tool.command!r}\n{library}", encoding="utf-8")
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    builtin, user = load_configs(ctx)
    device = FakeDevice()
    run = SimpleNamespace(ctx=ctx, device=device, values=resolve(builtin, user, read_facts(device)).values)
    first = LibraryFilesStep().plan(run, {})
    last = LibraryGamesStep(artwork=lambda earlier: media).plan(run, {"library files": first})
    assert not [command for command in device.commands if command != "getprop"]  # the tool asks the device, not reap
    return SimpleNamespace(first=first, last=last, run=run, said=ctx.err.getvalue())


def line(what, text):
    return f"  {'library':<16} {what:<14} {text}"


def test_everything_still_to_copy(tmp_path, tool):
    tool.answers(report(
        files("sony_playstation", 2 * GB), games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 97 * GB),
        artwork("snes", "nintendo_snes", 5 * GB)))
    got = plans(tmp_path, tool)
    assert got.first.lines == [line("system files", f"1 system, 2.0 GB -> {CARD}/BIOS   (fits: 390.0 GB spare, keeping 10)")]
    assert got.last.lines == [
        line("games", f"2 systems, 100.0 GB -> {CARD}/ROMs   (fits: 290.0 GB spare, keeping 10)"),  # less the system files
        line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)"),
    ]
    assert got.first.notes == [NOT_YET] and got.last.notes == []  # said once
    assert got.first.changes and got.first.waiting and got.last.changes and got.last.waiting
    assert [call["argv"][7:] for call in tool.calls] == [
        ["--only", "bios", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10"],
        ["--only", "roms", "--only", "media", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10", "--esde-dir", "internal"],
    ]
    assert got.said.count("asking your copy tool") == 2


def test_what_apply_and_by_hand_say_of_a_copy(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
    got = plans(tmp_path, tool)
    copying = f"games for 1 system (3.0 GB) to {CARD}/ROMs"
    assert LibraryGamesStep(artwork=None).apply(got.run, got.last, {}) == [
        Outcome(True, f"library: {copying} not copied: reap doesn't copy yet; run your copy tool", pending=True)]
    assert got.last.asked == [Asked("library", f"copy the {copying} with your copy tool: reap doesn't copy yet", unseen=False)]


def test_nothing_left_is_no_line_and_no_change(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8, 0), games("nintendo_snes", "snes", 3 * GB, 0), artwork("snes", "nintendo_snes", 5, 0),
                        card=0, internal=0))  # a full card is no problem when nothing is to be copied to it
    got = plans(tmp_path, tool)
    for plan in (got.first, got.last):
        assert plan.idle and not plan.changes and plan.lines == plan.notes == plan.problems == plan.asked == []


def test_part_of_it_already_there(tmp_path, tool):
    tool.answers(report(games("nintendo_snes", "snes", 3 * GB, 0), games("sony_playstation", "psx", 97 * GB, 7 * GB)))
    assert plans(tmp_path, tool).last.lines == [
        line("games", f"1 system, 7.0 GB of 100.0 GB still to copy -> {CARD}/ROMs   (fits: 385.0 GB spare, keeping 10)")]


def test_the_games_dont_fit_and_artwork_beside_them_waits(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "psx", 431 * GB), artwork("psx", "sony_playstation", 5 * GB, root=CARD_MEDIA)))
    got = plans(tmp_path, tool, media=CARD_MEDIA)
    assert got.last.problems == ["library: the games need 431.0 GB; the card has 402.0 GB free, keeping 10: short by 39.0 GB."
                                 " No games are copied"]
    assert got.last.lines == [f"  {'warning':<16} library: artwork (5.0 GB) waits for the games, which aren't copied to the card: not copied"]
    assert not got.last.changes and tool.calls[-1]["argv"][-2:] == ["--esde-dir", "sd"]


def test_artwork_on_its_own_storage_goes_though_the_games_dont(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "psx", 431 * GB), artwork("psx", "sony_playstation", 5 * GB)))
    got = plans(tmp_path, tool).last
    assert len(got.problems) == 1 and got.changes
    assert got.lines == [line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)")]


def test_artwork_that_doesnt_fit_is_a_warning(tmp_path, tool):
    tool.answers(report(artwork("psx", "sony_playstation", 19 * GB), internal=12 * GB))
    got = plans(tmp_path, tool).last
    assert got.lines == [f"  {'warning':<16} library: artwork (19.0 GB) doesn't fit internal storage (12.0 GB free, keeping 10): not copied"]
    assert got.problems == [] and not got.changes


def test_a_device_with_no_card_shares_internal_storage_between_the_three(tmp_path, tool):
    tool.answers(report(
        files("sony_playstation", 5 * GB, root=f"{INTERNAL}/BIOS"), games("nintendo_snes", "snes", 60 * GB, root=f"{INTERNAL}/ROMs"),
        artwork("snes", "nintendo_snes", 31 * GB), card=None))
    got = plans(tmp_path, tool, folders="")
    assert got.first.lines == [line("system files", f"1 system, 5.0 GB -> {INTERNAL}/BIOS   (fits: 90.0 GB spare, keeping 10)")]
    assert got.last.lines == [
        line("games", f"1 system, 60.0 GB -> {INTERNAL}/ROMs   (fits: 30.0 GB spare, keeping 10)"),
        f"  {'warning':<16} library: artwork (31.0 GB) doesn't fit internal storage (40.0 GB free, keeping 10): not copied",
    ]


def test_folders_on_another_storage_name_the_line_to_write(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8), games("nintendo_snes", "snes", 3 * GB)))
    got = plans(tmp_path, tool, folders="")
    assert got.first.problems == [
        f"library: your copy tool puts system files in {CARD}/BIOS and settings.folders.system_files is {INTERNAL}/BIOS: set"
        f" settings.folders.system_files to {CARD}/BIOS. No system files are copied until they agree"]
    assert got.last.problems == [
        f"library: your copy tool puts games in {CARD}/ROMs and settings.folders.roms is {INTERNAL}/ROMs: set settings.folders.roms"
        f" to {CARD}/ROMs. No games are copied until they agree"]
    assert not got.first.changes and not got.last.changes


def test_one_systems_folder_that_differs_names_both(tmp_path, tool):
    tool.answers(report(games("sony_playstation", "ps1", 3 * GB)))
    assert plans(tmp_path, tool).last.problems == [
        f"library: your copy tool puts games in {CARD}/ROMs/ps1, and reap's folder for them is {CARD}/ROMs/psx. No games are copied"
        " until they agree"]


def test_artwork_the_tool_cant_put_where_es_de_looks_is_a_note(tmp_path, tool):
    tool.answers(report(artwork("snes", "nintendo_snes", GB)))
    got = plans(tmp_path, tool, media=f"{INTERNAL}/Media").last
    assert got.notes == [f"library: your copy tool puts artwork in {MEDIA} and ES-DE looks in {INTERNAL}/Media: not copied"]
    assert got.problems == [] and not got.changes


def test_no_es_de_no_artwork(tmp_path, tool):
    got = plans(tmp_path, tool, media=None)
    assert got.last.notes == ["library: artwork isn't copied: this device has no ES-DE"]
    assert "media" not in tool.calls[-1]["argv"] and "--esde-dir" not in tool.calls[-1]["argv"]
    assert plans(tmp_path, tool, library="  copy: [artwork]\n", media=None).last.notes == got.last.notes
    assert len(tool.calls) == 2  # nothing left to ask about


def test_an_unreachable_library_is_one_note_and_isnt_asked_again(tmp_path, tool):
    tool.answers(refusal("could not read nas: timed out", "unreachable"), exit=1)
    got = plans(tmp_path, tool)
    assert got.first.notes == ["library: couldn't reach your library or the device (could not read nas: timed out): not checked"]
    assert got.first.problems == [] and len(tool.calls) == 1
    assert got.last.lines == got.last.notes == got.last.problems == []


def test_any_other_refusal_or_a_broken_tool_is_a_problem_and_isnt_asked_again(tmp_path, tool):
    tool.answers(refusal("two removable volumes"), exit=1)
    got = plans(tmp_path, tool)
    assert got.first.problems == ["library: your copy tool refuses: two removable volumes"] and got.last.problems == []
    tool.answers("", exit=2, stderr="no such option: --json")
    got = plans(tmp_path, tool)
    assert got.first.problems == ["library: your copy tool gave no report (exit 2: no such option: --json)"] and got.last.problems == []
    assert len(tool.calls) == 2


def test_a_library_whose_every_folder_is_missing_is_never_taken_for_done(tmp_path, tool):
    tool.answers(report(not_copied=[(kind, system, reason) for system in ("nintendo_snes", "sony_playstation") for kind, reason in (
        ("roms", MISSING), ("media", "media missing on the source"))]))
    got = plans(tmp_path, tool, library="  copy: [games, artwork]\n").last
    assert got.notes == ["library: your library's machine has no folder of games for any of these systems: is the library's disk"
                         " mounted? Not checked"]


def test_the_systems_left_out_are_named(tmp_path, tool):
    tool.answers(report(files("sony_playstation", 8, 0), games("sony_playstation", "psx", 9, 0), not_copied=[
        ("bios", "nintendo_snes", "no BIOS source"), ("roms", "nintendo_snes", "no source ROMs"),
        ("media", "nintendo_snes", "no source ROMs"), ("media", "sony_playstation", "media missing on the source")]))
    got = plans(tmp_path, tool)
    assert got.first.notes == []  # most systems need no system files
    assert got.last.notes == ["library: no games in your library for nintendo_snes", "library: no artwork in your library for any of these systems"]
    tool.answers(report(games("sony_playstation", "psx", 9, 0), not_copied=[("roms", "nintendo_snes", MISSING)]))
    assert "library: the games of nintendo_snes aren't where your copy tool's config says: not copied" in plans(tmp_path, tool).last.notes


def test_macos_files_are_counted_once(tmp_path, tool):
    tool.answers(report(macos_files=9522))
    got = plans(tmp_path, tool)
    assert got.first.notes == []
    assert got.last.notes == ["library: 9,522 files macOS left on this device; your copy tool's `clean` removes them"]


def test_only_the_kinds_asked_for(tmp_path, tool):
    plans(tmp_path, tool, library="  copy: []\n")
    assert tool.calls == []
    plans(tmp_path, tool, library="  copy: [system_files]\n")
    assert [call["argv"][7:9] for call in tool.calls] == [["--only", "bios"]]
```

- Create `tests/test_library_commands.py`:

```python
"""`library:` through the commands: `plan`, `apply`, `by-hand` and `doctor` on a device whose games go on its card, with ES-DE from
extra-apks/, against the stand-in tool."""

import pytest

from tests.apkbuild import make_apk
from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, artwork, files, games, refusal, report
from tests.fakes import FakeAdb, FakeDevice, InstallingDevice, device_props
from tests.test_doctor import run_doctor
from tests.test_plan_apply_commands import run, web

ESDE, PSP = "org.es_de.frontend", "sony_playstation_portable"
CONFIG = f"""
systems: {{sony_playstation_portable: {{enabled: true}}}}
apps: {{obtainium: {{install: false}}, esde: {{install: true}}}}
obtainium: {{import: false}}
settings: {{folders: {{roms: {CARD}/ROMs, system_files: {CARD}/BIOS}}}}
"""


@pytest.fixture
def ws(tmp_path):
    """A workspace whose config names the stand-in tool, with something of each kind to copy."""
    tool = FakeLibrary(tmp_path)
    tool.answers(report(files(PSP, 8), games(PSP, "psp", 3 * GB), artwork("psp", PSP, GB)))
    (tmp_path / "extra-apks").mkdir()
    (tmp_path / "extra-apks" / "ES-DE.apk").write_bytes(make_apk(ESDE, 1, target_sdk=34))
    (tmp_path / "config.yaml").write_text(f"{CONFIG}library: {{command: {tool.command!r}}}\n", encoding="utf-8")
    tool.root = tmp_path
    return tool


def device():
    return InstallingDevice("FAKE1", device_props())


def library_lines(text):
    return [text_line for text_line in text.splitlines() if text_line.startswith("  library ")]


def test_plan_lists_the_copies_around_the_settings(ws):
    code, text = run(ws.root, ["plan"], device(), web())
    assert code == 2
    system_files, roms, media = library_lines(text)
    assert system_files.split()[1:3] == ["system", "files"] and f"-> {CARD}/BIOS" in system_files
    assert f"-> {CARD}/ROMs" in roms and f"-> {INTERNAL}/ES-DE/downloaded_media" in media  # ES-DE was never opened
    assert text.count("reap doesn't copy yet") == 1
    lines = text.splitlines()
    [pick] = [at for at, each in enumerate(lines) if "pick" in each and "esde's roms folder" in each]
    assert lines.index(system_files) < pick < lines.index(roms)
    assert [call["serial"] for call in ws.calls] == ["FAKE1", "FAKE1"]


def test_apply_says_plainly_that_it_copies_nothing(ws):
    code, text = run(ws.root, ["apply", "--yes"], device(), web())
    assert code == 2
    outcomes = [each for each in text.splitlines() if "library:" in each and each.startswith("  ok")]
    assert len(outcomes) == 3 and all("not copied: reap doesn't copy yet; run your copy tool" in each for each in outcomes)
    assert all({"--rsync-dry-run", "--json"} <= set(call["argv"]) for call in ws.calls)


def test_by_hand_lists_the_copies(ws):
    code, text = run(ws.root, ["by-hand"], device(), web())
    assert code == 0
    under = text.split("\nlibrary\n")[1].split("\n\n")[0].splitlines()
    assert len(under) == 3 and all(each.startswith("  to do  copy the ") for each in under)


@pytest.mark.parametrize("command", [["plan"], ["apply", "--yes"], ["by-hand"]])
def test_no_library_leaves_it_out(ws, command):
    code, text = run(ws.root, [*command, "--no-library"], device(), web())
    assert ws.calls == [] and "librar" not in text.lower()


def test_an_unreachable_library_doesnt_fail_the_plan_and_a_refusal_does(ws):
    ws.answers(refusal("nas is away", "unreachable"), exit=1)
    away_code, away = run(ws.root, ["plan", "--no-library"], device(), web())
    code, text = run(ws.root, ["plan"], device(), web())
    assert code == away_code == 2 and "couldn't reach your library or the device (nas is away): not checked" in text
    ws.answers(refusal("two removable volumes"), exit=1)
    code, text = run(ws.root, ["plan"], device(), web())
    assert code == 1 and f"  {'problem':<16} library: your copy tool refuses: two removable volumes" in text
    assert "esde's roms folder" in text  # the other steps carry on


def test_doctor_says_whether_each_command_starts(tmp_path):
    tool = FakeLibrary(tmp_path)
    (tmp_path / "config.yaml").write_text(
        f"library: {{command: {tool.command!r}}}\nprofiles:\n"
        "  - {name: other, match: {serial: X1}, library: {command: no-such-tool-anywhere}}\n"
        f"  - {{name: same, match: {{serial: X2}}, library: {{command: {tool.command!r}}}}}\n", encoding="utf-8")
    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
    said = [each for each in text.splitlines() if "library:" in each]
    assert len(said) == 2 and said[0] == f"ok    library: {tool.command}: starts"
    assert said[1].startswith("FAIL  library: no-such-tool-anywhere: your copy tool can't be started") and code == 1
    assert [call["argv"] for call in tool.calls] == [["--help"]]
```

- Modify `tests/test_pipeline.py`:

```diff
@@ -46,7 +46,9 @@ def planned(tmp_path, monkeypatch, steps):
 
 
-def test_the_step_sits_between_cores_and_the_import(tmp_path):
+def test_the_steps_in_order_with_the_library_around_the_settings(tmp_path):
     ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
     steps = pipeline.default_steps(ctx, SimpleNamespace())
+    assert [s.name for s in steps] == ["apps", "grants", "cores", "library files", "settings", "obtainium import", "library games"]
+    steps = pipeline.default_steps(ctx, SimpleNamespace(no_library=True))
     assert [s.name for s in steps] == ["apps", "grants", "cores", "settings", "obtainium import"]
 
@@ -78,4 +80,11 @@ def test_an_apply_error_stops_the_device_and_keeps_what_was_done(tmp_path, monke
 
 
+def test_apply_passes_over_a_step_with_no_part_in_the_run(tmp_path, monkeypatch):
+    steps = [Recorder("first", fails_in="apply"), Recorder("idle"), Recorder("last")]
+    plan = planned(tmp_path, monkeypatch, steps)
+    plan.steps["idle"].idle = True
+    assert pipeline.apply_device(plan, steps) == [Outcome(False, "first: device went away; stopped, so last did not run")]
+
+
 def test_a_plan_error_leaves_the_device_alone(tmp_path, monkeypatch):
     steps = [Recorder("first", changes=True), Recorder("second", fails_in="plan"), Recorder("third")]
```

- Create `src/reap/library/step.py`:

```python
"""The library's two steps (docs/topics/library.md#the-two-steps): the system files before the settings step, the games and the
artwork last. Each asks your copy tool what a copy would do to this device, checks the answer and lists what is left.
`apply` doesn't copy yet: it lists the same copies as yours to do."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from reap.appdata import Apps
from reap.config.library import Library, library_of
from reap.config.paths import volume_of, your_folder
from reap.errors import LibraryError
from reap.library.check import Room, disagreement, room, size
from reap.library.report import MISSING, NO_ARTWORK, NO_PLACE, NONE_IN_LIBRARY, Refusal, Report
from reap.library.tool import ask
from reap.run import Asked, DeviceRun, Outcome, StepPlan

WORDS = {"system_files": "system files", "games": "games", "artwork": "artwork"}
ON = {"card": "the card", "internal": "internal storage"}
NOT_YET = "library: reap doesn't copy yet, so `apply` leaves these to you: run your copy tool"


@dataclass(frozen=True)
class Copying:
    """One kind's copy: how many systems have something left, how many bytes that is, and the folder it goes to."""

    kind: str
    systems: int
    bytes: int
    to: str

    @property
    def text(self) -> str:
        return f"{WORDS[self.kind]} for {_count(self.systems, 'system')} ({size(self.bytes)}) to {self.to}"


@dataclass
class LibraryPlan:
    """One step's data. `taken` is what its copies add to each storage. `stopped` says the tool gave no report, so the other
    step doesn't ask again."""

    report: Report | None = None
    copies: list[Copying] = field(default_factory=list)
    taken: dict[str, int] = field(default_factory=dict)
    stopped: bool = False


def _count(number: int, what: str) -> str:
    return f"{number:,} {what}{'' if number == 1 else 's'}"


def _systems(run: DeviceRun) -> list[str]:
    return [system for system, spec in run.values["systems"].items() if spec.get("enabled")]


def _names(systems: list[str]) -> str:
    """Systems in a sentence: `a`, `a and b`, `a, b and c`."""
    return systems[0] if len(systems) == 1 else f"{', '.join(systems[:-1])} and {systems[-1]}"


class _LibraryStep:
    name: str

    def __init__(self, apps: Apps | None = None):
        self.apps = apps if apps is not None else Apps()

    def _start(self, run: DeviceRun, *kinds: str) -> tuple[Library | None, list[str], StepPlan]:
        """The device's library, the kinds of this step it copies, and a plan with nothing in it yet."""
        library = library_of(run.values)
        wanted = [kind for kind in kinds if library is not None and kind in library.copy and _systems(run)]
        return library, wanted, StepPlan(self.name, data=LibraryPlan(), idle=True)

    def _ask(self, run: DeviceRun, plan: StepPlan, library: Library, kinds: list[str], artwork_on: str | None = None) -> Report | None:
        """The tool's report, which `plan` then has; None, with why in the plan, when it gave none or had nothing to compare."""
        print(f"asking your copy tool about the {_names([WORDS[kind] for kind in kinds])}: it lists your library and the device,"
              " which can take minutes", file=run.ctx.err, flush=True)
        try:
            got = ask(library, run.device.connection_id, kinds, _systems(run), artwork_on)
        except LibraryError as exc:
            plan.problems.append(f"library: {exc}")
            plan.data.stopped = True
            return None
        if isinstance(got, Refusal):
            if got.unreachable:
                plan.notes.append(f"library: couldn't reach your library or the device ({got.message}): not checked")
            else:
                plan.problems.append(f"library: your copy tool refuses: {got.message}")
            plan.data.stopped = True
            return None
        plan.data.report = got
        if got.missing:
            what = " or ".join(WORDS[kind] for kind in kinds if got.left_out(kind, *MISSING))
            plan.notes.append(f"library: your library's machine has no folder of {what} for any of these systems: is the library's"
                              " disk mounted? Not checked")
            return None
        for kind in kinds:
            self._left_out(plan, got, kind)
        return got

    def _left_out(self, plan: StepPlan, report: Report, kind: str) -> None:
        """The notes on the systems the tool leaves out of a kind. Many systems need no system files, and some have no artwork,
        so of those only the odd cases are said."""
        what = WORDS[kind]
        if kind == "games" and (none := report.left_out(kind, *NONE_IN_LIBRARY)):
            plan.notes.append(f"library: no games in your library for {_names(none)}")
        if kind != "artwork" and (none := report.left_out(kind, *NO_PLACE)):
            plan.notes.append(f"library: your copy tool has no folder on the device for the {what} of {_names(none)}: not copied")
        if none := report.left_out(kind, *MISSING):
            plan.notes.append(f"library: the {what} of {_names(none)} aren't where your copy tool's config says: not copied")
        if kind == "artwork" and report.left_out(kind, NO_ARTWORK) and not report.of(kind):
            plan.notes.append("library: no artwork in your library for any of these systems")

    def _list(self, plan: StepPlan, kind: str, root: str, here: Room) -> None:
        """The line for a kind that fits, and its copy."""
        transfers = [each for each in plan.data.report.of(kind)]
        left = [each for each in transfers if each.send_files]
        whole = sum(each.bytes for each in transfers)
        amount = size(here.need) if here.need == whole else f"{size(here.need)} of {size(whole)} still to copy"
        plan.lines.append(f"  {'library':<16} {WORDS[kind]:<14} {_count(len(left), 'system')}, {amount} -> {root}"
                          f"   (fits: {size(here.spare)} spare, keeping {here.keep / 10**9:g})")
        copying = Copying(kind, len(left), here.need, root)
        plan.data.copies.append(copying)
        plan.data.taken[here.storage] = plan.data.taken.get(here.storage, 0) + here.need
        plan.asked.append(Asked("library", f"copy the {copying.text} with your copy tool: reap doesn't copy yet", unseen=False))
        plan.changes = plan.waiting = True
        plan.idle = False

    def _files_or_games(
        self, plan: StepPlan, kind: str, root: str, setting: str, folders: dict[str, str], taken: dict[str, int]
    ) -> bool:
        """System files or games: listed where the tools agree on the folder and there is room, else a problem. Whether
        nothing stands in their way."""
        report, what = plan.data.report, WORDS[kind]
        if (differ := disagreement(report, kind, root, folders)) is not None:
            theirs, ours = differ
            if ours == root:
                fix = f"your copy tool puts {what} in {theirs} and {setting} is {ours}: set {setting} to {theirs}"
            else:
                fix = f"your copy tool puts {what} in {theirs}, and reap's folder for them is {ours}"
            plan.problems.append(f"library: {fix}. No {what} are copied until they agree")
            return False
        if not any(each.send_files for each in report.of(kind)):
            return True
        here = room(report, kind, taken)
        if here.spare < 0:
            plan.problems.append(f"library: the {what} need {size(here.need)}; {ON[here.storage]} has {_free(here)}:"
                                 f" short by {size(-here.spare)}. No {what} are copied")
            return False
        self._list(plan, kind, root, here)
        return True

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        return [Outcome(True, f"library: {copying.text} not copied: reap doesn't copy yet; run your copy tool", pending=True)
                for copying in plan.data.copies]


def _free(here: Room) -> str:
    return f"{size(max(here.free, 0))} free, keeping {here.keep / 10**9:g}"


class LibraryFilesStep(_LibraryStep):
    name = "library files"

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        library, kinds, plan = self._start(run, "system_files")
        if not kinds or self._ask(run, plan, library, kinds) is None:
            return plan
        root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["system_files"])
        self._files_or_games(plan, "system_files", root, "settings.folders.system_files", {each: each for each in _systems(run)}, {})
        if plan.data.copies:
            plan.notes.append(NOT_YET)
        return plan


class LibraryGamesStep(_LibraryStep):
    name = "library games"

    def __init__(self, artwork: Callable[[dict[str, StepPlan]], str | None], apps: Apps | None = None):
        """`artwork` gives ES-DE's artwork folder from the earlier steps' plans, None for a device without ES-DE."""
        super().__init__(apps)
        self._artwork_folder = artwork

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        library, kinds, plan = self._start(run, "games", "artwork")
        files: StepPlan = earlier["library files"]
        if files.data.stopped or not kinds:
            return plan
        artwork = self._artwork_folder(earlier) if "artwork" in kinds else None
        if "artwork" in kinds and artwork is None:
            kinds.remove("artwork")
            plan.notes.append("library: artwork isn't copied: this device has no ES-DE")
        on = None if artwork is None else "internal" if volume_of(artwork) == "primary" else "card"
        report = self._ask(run, plan, library, kinds, on) if kinds else None
        if report is None:
            return plan
        table, taken = self.apps.folders(), dict(files.data.taken)
        going = True
        if "games" in kinds:
            root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["roms"])
            going = self._files_or_games(plan, "games", root, "settings.folders.roms", table, taken)
        for storage, count in plan.data.taken.items():
            taken[storage] = taken.get(storage, 0) + count
        if artwork is not None:
            self._artwork(plan, artwork, table, taken, going)
        if plan.data.copies and NOT_YET not in files.notes:
            plan.notes.append(NOT_YET)
        if report.macos_files:
            plan.notes.append(f"library: {_count(report.macos_files, 'file')} macOS left on this device; your copy tool's `clean` removes them")
        return plan

    def _artwork(self, plan: StepPlan, root: str, table: dict[str, str], taken: dict[str, int], going: bool) -> None:
        """The artwork: a note where the tool can't fill ES-DE's folder, a warning where it has no room. On the games' storage
        it waits for them (`going`: nothing stands in their way)."""
        report = plan.data.report
        if (differ := disagreement(report, "artwork", root, table)) is not None:
            plan.notes.append(f"library: your copy tool puts artwork in {differ[0]} and ES-DE looks in {differ[1]}: not copied")
            return
        if not any(each.send_files for each in report.of("artwork")):
            return
        here = room(report, "artwork", taken)
        why = None
        if not going and here.storage in {each.storage for each in report.of("games")}:
            why = f"waits for the games, which aren't copied to {ON[here.storage]}"
        elif here.spare < 0:
            why = f"doesn't fit {ON[here.storage]} ({_free(here)})"
        if why is not None:
            plan.lines.append(f"  {'warning':<16} library: artwork ({size(here.need)}) {why}: not copied")
            return
        self._list(plan, "artwork", root, here)
```

- Modify `src/reap/run.py`:

```diff
@@ -46,5 +46,6 @@ class StepPlan:
     """One step's part of `reap plan`: its own data, what to print, and whether it changes or fails anything. `asked` is
     everything the step has for you to do, what `lines` leaves out because you were told before included. `waiting` is for
-    changes that are all yours to make: `apply` would change nothing on the device."""
+    changes that are all yours to make: `apply` would change nothing on the device. `idle` is for a step with no part in this
+    run: `apply` passes it over, and never names it among those that didn't run."""
 
     name: str
@@ -57,4 +58,5 @@ class StepPlan:
     asked: list[Asked] = field(default_factory=list)
     waiting: bool = False
+    idle: bool = False
```

- Modify `src/reap/pipeline.py`:

```diff
@@ -12,7 +12,9 @@ from reap.device.facts import DeviceFacts, installed_packages
 from reap.errors import ReapError
 from reap.install.step import AppsStep, GrantsStep
+from reap.library.step import LibraryFilesStep, LibraryGamesStep
 from reap.obtainium.step import ObtainiumImportStep
 from reap.pack.fetch import fetch_pack
 from reap.run import Asked, DeviceRun, Outcome, Step, StepPlan
+from reap.settings.artwork import artwork_folder
 from reap.settings.step import SettingsStep
 from reap.state import DeviceState
@@ -46,10 +48,13 @@ class DevicePlan:
 def default_steps(ctx, args) -> list[Step]:
     """The pipeline, in docs/topics/install.md#order-of-an-apply order. The order lives here and nowhere else."""
+    library = not getattr(args, "no_library", False)
     return [
         AppsStep(ctx.http),
         GrantsStep(),
         CoresStep(ctx.http, reinstall=getattr(args, "reinstall_cores", False)),
+        *([LibraryFilesStep()] if library else []),
         SettingsStep(move_files=getattr(args, "move_files", False)),
         ObtainiumImportStep(reimport=getattr(args, "reimport", False)),
+        *([LibraryGamesStep(artwork=lambda earlier: artwork_folder(earlier["settings"]))] if library else []),
     ]
 
@@ -88,4 +93,5 @@ def apply_device(plan: DevicePlan, steps: list[Step]) -> list[Outcome]:
     run.state.save()
     outcomes: list[Outcome] = []
+    steps = [step for step in steps if not plan.steps[step.name].idle]
     for index, step in enumerate(steps):
         earlier = {s.name: plan.steps[s.name] for s in steps[:index]}
```

- Modify `src/reap/commands/common.py`:

```diff
@@ -71,4 +71,8 @@ def add_device_options(parser: argparse.ArgumentParser, allow_all: bool) -> None
 
 
+def add_library_option(parser: argparse.ArgumentParser) -> None:
+    parser.add_argument("--no-library", action="store_true", help="leave your library out: don't ask your copy tool what is left to copy")
+
+
 def _by_profile_name(builtin: Builtin, user: dict, ready: list[Connected], name: str) -> list[Connected]:
     """`-d <name>`: the connected device that one of the user's serial profiles matches."""
```

- Modify `src/reap/commands/plan_apply.py`:

```diff
@@ -3,5 +3,5 @@
 from __future__ import annotations
 
-from reap.commands.common import add_device_options, load_configs, select
+from reap.commands.common import add_device_options, add_library_option, load_configs, select
 from reap.pipeline import apply_device, default_steps, plan_device, render_outcomes, render_plan
 
@@ -10,4 +10,5 @@ def add_plan_parser(sub) -> None:
     parser = sub.add_parser("plan", help="show what apply would do; change nothing")
     add_device_options(parser, allow_all=True)
+    add_library_option(parser)
 
 
@@ -15,4 +16,5 @@ def add_apply_parser(sub) -> None:
     parser = sub.add_parser("apply", help="show the plan, ask, then carry it out")
     add_device_options(parser, allow_all=True)
+    add_library_option(parser)
     parser.add_argument("--yes", action="store_true", help="don't ask before applying")
     parser.add_argument("--reinstall-cores", action="store_true", help="sideload every needed core again")
```

- Modify `src/reap/commands/by_hand.py`:

```diff
@@ -3,5 +3,5 @@
 from __future__ import annotations
 
-from reap.commands.common import add_device_options
+from reap.commands.common import add_device_options, add_library_option
 from reap.commands.plan_apply import plans_for
 from reap.pipeline import default_steps, render_by_hand
@@ -11,4 +11,5 @@ def add_parser(sub) -> None:
     parser = sub.add_parser("by-hand", help="list everything there is for you to do on the device; change nothing")
     add_device_options(parser, allow_all=True)
+    add_library_option(parser)
```

- Modify `src/reap/commands/doctor.py`:

```diff
@@ -6,6 +6,8 @@ from dataclasses import dataclass
 
 from reap.commands.common import connected, load_configs, why_unusable
+from reap.config.library import command_words
 from reap.errors import NetError, ReapError
 from reap.install.wanted import extra_apk_files
+from reap.library.tool import starts
 
 
@@ -62,4 +64,8 @@ def local_checks(ctx) -> list[Check]:
             except OSError as exc:
                 checks.append(Check(False, "extra-apks", f"{folder}: can't list the extra APKs ({exc.strerror or exc})"))
+        named = [tier.get("library", {}).get("command") for tier in (user, *user.get("profiles", []))]
+        for command in dict.fromkeys(command for command in named if command is not None):
+            why = starts(command_words(command))
+            checks.append(Check(why is None, "library", f"{command}: {why or 'starts'}"))
     return checks
```

- [ ] Write the tests above, run them and see them fail: `uv run --isolated --python 3.13 pytest -q tests/test_library_step.py tests/test_library_commands.py tests/test_pipeline.py`
- [ ] Write the code above.
- [ ] Run them again, and see them pass: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`
- [ ] Commit: `reap plan lists what is left to copy of your library, and says that apply doesn't copy yet` (subject line only, no trailers)


## Review focus

1. A report that says nothing is left when nothing was compared (an unmounted disk, one kind or both): never read as done.
2. A handheld with no card: games and system files on internal storage, with one storage's room shared by all three kinds.
3. A second device plugged in: the tool is asked about the one `-d` chose, and a report on another is refused.
4. A config with no `library`: no command started, the same output and the same adb commands as before.
5. Text from the tool with line breaks or no text at all: one line in `plan`, and the exit code where there is no text.

## After the build

The four tasks went in as written (`18a4d69` to `427a933`). What the code below them changed since, so the blocks above are no longer
the code: `ask` also refuses a report that says nothing of something it was asked, or that keeps another room free than
`library.keep_free`; `apply_device` leaves an idle step's plan in `earlier`; the stand-in tool answers for every system. The review's fixes after that are
in the task file.

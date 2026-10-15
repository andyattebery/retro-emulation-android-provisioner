# App Scan Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task, on branch `impl-05-app-scan` created from `main` in a worktree (superpowers:using-git-worktrees).
> That's the run mode of impl-02 to impl-04, and the default the app-configuration plan names. Steps use
> checkbox (`- [ ]`) syntax for tracking.
>
> - **Task 6 needs the network:** it fetches RetroArch's source from GitHub with `git`. A subagent can run
>   it, because it isn't a device step.
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` to the main
>   checkout, then ask the user before removing it.

**Revision:** this is the plan's second version (2026-10-14). The first was dry-run on `bc4d84f` and then
rewritten to the places model and schema v2 of `scanning.md`, after the user's review of the facts
(`plans/2026-10-14-app-facts-review.md`, sections 5–10). What changed: the stored scan keeps no line
numbers and no storage facts, places replace files and locations, keys carry a key path and secrets,
and RetroArch's scanner also records its override, remap and core-option places and the remap files' keys
(user: "sure impl-05").

**Run outcome (2026-10-14):** run as the header says, on branch `impl-05-app-scan` from `main` `f77e715`;
every task done and reviewed, one fix round each for Tasks 1–5, a final whole-branch review and one fix wave.
The record is `tasks/2026-10-14-impl-05-run.md` (rulings, deferred minors) and the per-task files
`tasks/2026-10-14-impl-05-task-*.md`. Where the result differs from this text:

- **`GitCache.fetch(url, ref, commit)`** (Task 2): the cache is keyed on the commit `ls-remote` listed, fetches
  with `--no-tags`, and refuses a ref that moved; the plan's `fetch(url, ref)` kept a moved tag at its old commit.
- **RetroArch's scanner release-checks its key families and reads `build.gradle`'s own blocks** (Task 3), and
  **records the 1,268 `*_btn_label` / `*_axis_label` keys** (Task 6): RetroArch reads them from `retroarch.cfg`
  (`config_load_file` → `config_read_keybinds_conf` → the two label readers) and never writes them, so Step 2's
  check came out the other way. The stored scan has **5541 keys (4718 in `retroarch.cfg`, 823 in `core_remap`)
  in 17 places**, not 4273 / 3450; **four** folders carry a `purpose` (`data`, `bios`, `saves`, `states`), not five.
- **`compare` renders changed values as JSON** (Task 4) and **makes a used key the scan lacks Broken when there is
  no stored scan** (Task 5); **`accept` writes `reviewed` before the stored scan** and **survives an unreadable
  stored scan**; the `--reviewed` message names "the scanner or the stored scan"; `save_reviewed` re-parses what
  it writes (Task 1).
- **Parked for the user** (final review): an `accept --reviewed` command, needed before phase 3's first scanner
  fix; ten `retroarch.cfg` keys typed `path` because the source declares URLs, passwords, an IP and a nickname
  with `SETTING_PATH`.

**Goal:** Build the maintainer command `reap-scan apps`. It reads each app's source at a release with a
deterministic scanner, compares the result with the stored scan, and stores it on `accept`. Also build
the loader for the files it writes, and RetroArch's scanner, the first one, and store RetroArch's list.

**Architecture:**
- **`reap.appdata` (layer 1):** reads and writes the two files each app has in `src/reap/data/apps/`.
  - `<app>.scan.json`, the stored scan: a closed, typed schema (`docs/topics/scanning.md`, "The stored
    list"). Every vocabulary is checked when a value is built, so a scanner can't invent one. It's
    written in a fixed order, one place and one key per line, and loading refuses a file that isn't
    byte for byte what `dump_stored` writes.
  - `<app>.yaml`, the mapping, edited by people. `accept` changes only its one `reviewed` line.
- **`reap.scan` (layer 3):**
  - a bare, blob-less git cache under `var/sources/`;
  - release rules;
  - one scanner module per app;
  - the comparison and its report;
  - the `reap-scan` command line.

  A scanner is a pure function from file contents to a `Scan`: the facts, plus where each was found, which
  only the report uses. Its tests run on a made-up tree with no git and no network.

**Tech Stack:** Python ≥3.11, PyYAML (already a dependency), the `git` executable (maintainers only),
pytest.

**Spec:**
- `docs/spec.md` feature 13;
- the mechanism: `docs/topics/scanning.md`, especially "The stored scan" and "Places";
- the settings that use these files later: `docs/topics/settings.md` and `docs/topics/writing.md`;
- layers and seams: `docs/architecture.md` ("Where revision 2 plugs in");
- the decisions behind it: `plans/2026-10-13-app-configuration.md`, feature 2, and
  `plans/2026-10-14-app-facts-review.md`, sections 9 and 10.

**Prerequisite:** `main` with the docs of 2026-10-14 committed: `e368f2c` (the places model) plus the
edits of the session that revised this plan (`scanning.md`'s `purpose`, `keys`, `if`, `at_volume_root`
and compare; per-system settings; the ROM layout). The branch must start from docs that describe this
plan. Nothing here touches the `reap` pipeline: `reap` never imports `reap.scan`.

**Not in this plan:**
- the other apps' scanners, the cores' scanners, and the mappings' routes (phase 3 of the app-configuration
  plan, one app per task, with mapping questions going to the user);
- `reap-scan models` and the device probe (impl-06); the mapping's full schema (impl-07).

## Global Constraints

- **Docs first** (project CLAUDE.md): the docs already describe this plan. Every task keeps
  `docs/architecture.md` true for the code it adds.
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`):
  - `reap.appdata` is layer 1 and imports only layer 0 (`reap.errors`), plus PyYAML;
  - `reap.scan` is layer 3 and imports only layers 0–2;
  - no unit imports `reap.scan`;
  - each new unit joins the layer table in the change that creates it.
- **Closed schema:** every field of the stored scan takes only the values `scanning.md` lists. The
  vocabularies live once, as tuples in `reap.appdata`, and a dataclass refuses any other value in
  `__post_init__`. A new value is added to `reap.appdata` and to `scanning.md` in the same change.
- **Determinism:** the same commit always gives byte-identical stored-list text: the top level in a fixed
  order (`format`, `app`, `build`, `source`, `version`, `places`, `input`, `keys`), places sorted
  by name, keys sorted by file and then key path, every object's fields in the order `scanning.md` lists
  them, and lines ending in LF on every OS (`newline="\n"`).
- **No line numbers in the stored scan.** A `Scan` carries `where`, a map from each item to `path:line`,
  for the report only. Nothing in `where` reaches the file.
- **The stored scan** is `src/reap/data/apps/<app>.scan.json` and is never edited by hand: loading
  refuses a file that isn't exactly what `dump_stored` writes.
- **The mapping** is `src/reap/data/apps/<app>.yaml`. `accept` rewrites only the single
  `reviewed: {...}` line and keeps every other line, comments included. A `reviewed:` written in block
  style is refused, so that it can't be half-rewritten.
- **Exit codes of `reap-scan`:** 1 when anything is Broken, a scanner problem is open, a fetch fails, or
  a reviewed scan doesn't reproduce; otherwise 0. A usage error exits 1, like `reap`.
- **No network in tests.** Git tests use a local `file://` repository and are skipped when `git` isn't
  installed. CLI tests use a fake cache.
- **Python:** run the whole suite on both supported versions: `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`. Without `--isolated`, uv rebuilds `.venv` on 3.11.
- **Git:** work on branch `impl-05-app-scan`, not `main`. Each implementer subagent (Opus) commits its own
  work on that branch without asking. The user's standing words for this repo: "sub agents should commit
  on their own in this repo and don't prompt me". Quote them in each implementer's brief. Merging into
  `main`, pushing, or opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **A release that removes or moves a file the scanner reads.** It must be a scanner problem, with no
   comparison, and never shown as every key Gone. Test in Task 5,
   `test_a_missing_file_is_a_scanner_problem_not_everything_gone`.
2. **Tags compared as text.** `v1.10.0` is newer than `v1.9.0`. Test in Task 2,
   `test_highest_tag_compares_numbers_not_text`.
3. **A hand-edited stored scan.** Loading refuses it, with a message that says to accept again. Test in
   Task 1, `test_a_stored_list_that_isnt_what_accept_writes_is_refused`.
4. **A hand-edited mapping when `accept` records a release.** Comments and every other line survive.
   Test in Task 1, `test_save_reviewed_keeps_comments_and_other_lines`.
5. **A key that a mapping uses, gone in the newest release.** It's Broken, `accept` refuses, and
   nothing is written. Test in Task 5, `test_accept_refuses_while_a_used_key_is_gone`.
6. **A value outside the schema.** A scanner that builds one gets a `ValueError` at once, in its own
   test, not a stored scan with a new word in it. Test in Task 1, `test_vocabularies_are_closed`.

---

### Task 1: `reap.appdata`, the stored scan and the mapping

**Files:**
- Create: `src/reap/appdata.py`
- Create: `tests/test_appdata.py`
- Modify: `docs/architecture.md` (the layer table, the Modules table, and one sentence in "Where revision
  2 plugs in")

**Interfaces:**
- Produces, all in `reap.appdata`, every dataclass frozen and checked in `__post_init__`:
  - the vocabularies, as tuples: `KINDS`, `PURPOSES`, `FORMATS`, `BASES`, `WHENS`, `VOLUMES`, `MOVED_BY`,
    `KEPT`, `SCOPES`, `LAYERINGS`, `KEYS_FROM`, `TYPES`, `AUTODETECT`; and `FORMAT = 1`, the schema version
  - `Condition(file, key, is_)`: a key with a value, for `when: key` (`is_` is written as `is`)
  - `Alternative(base, path=None, when="always", volume="primary", sdk=None, if_=())`: one of a place's
    defaults. `if_` holds `Condition`s and is written as `if`; it's required with `when: key` and
    refused otherwise
  - `Mover(how, file=None, key=None, name=None, kept=None)`
  - `Place(kind, purpose=None, format=None, keys_from=None, scope=None, layering=None, at=(), moved_by=(),
    marker=None, at_volume_root=False)`
  - `ListRule(first, count)`: `count` is a number or the key path of the count key
  - `Key(file, key, type, default=None, values=None, label=None, secret=False, list_=None)`, where
    `key` is a tuple (the key's path in the file), `values` is a tuple of `(value, label | None)` and
    `list_` is written as `list`
  - `Build(package, flavor, target_sdk)`, `Source(repository, release, commit)`,
    `Input(autodetect, modifier)`
  - `Facts(build, version, places: dict[str, Place], input: Input | None, settings:
    tuple[Key, ...])`: what a scan finds and what the stored scan keeps. Its keys are kept sorted by
    file and key path, so two scans with the same facts are equal. Its `__post_init__` checks the
    cross-references: a `base` that isn't in `BASES` names another place; a mover's or condition's `file`,
    a key's `file` and a `keys_from` that isn't `own` or `cores` name a file place; a key's file lists its
    own keys; no two keys share a file and key path
  - `Scan(facts, where: dict[str, str])`, with `key_item(file, key) -> str` and `place_item(name) ->
    str` giving the keys of `where`: `"key retroarch.cfg video_smooth"`, `"place data"`; the other items
    are `"build"`, `"version"` and `"input"`
  - `StoredScan(app, source, facts)`
  - `Reviewed(release, commit, version)`
  - `Mapping(app, reviewed: Reviewed | None, settings: dict[str, dict])`, with
    `.uses() -> set[tuple[str, tuple[str, ...]]]`: the `(file, key)` of every file route. A route's `key`
    is a list in YAML, or one string for a one-element path
  - `data_dir() -> Path`: `reap/data` in the installed package, which is `src/reap/data` in a checkout
  - `dump_stored(stored) -> str`, `save_stored(apps_dir, stored)`,
    `load_stored(apps_dir, app) -> StoredScan | None`
  - `load_mapping(apps_dir, app) -> Mapping | None`, `save_reviewed(apps_dir, app, reviewed)`
  - every malformed file raises `reap.errors.ConfigError` naming the file; a value outside the schema
    raises `ValueError` where it's built

- [x] **Step 1: Write the failing tests**

`tests/test_appdata.py`:

```python
import json

import pytest

from reap.appdata import (
    Alternative,
    Build,
    Mover,
    Condition,
    Input,
    Facts,
    ListRule,
    Mapping,
    Place,
    Reviewed,
    Scan,
    Key,
    Source,
    StoredScan,
    dump_stored,
    load_mapping,
    load_stored,
    place_item,
    save_reviewed,
    save_stored,
    key_item,
)
from reap.errors import ConfigError

CFG = "retroarch.cfg"
PLACES = {
    "data": Place(
        "folder",
        purpose="data",
        at=(
            Alternative("shared", "RetroArch", "path_access"),
            Alternative("app_external"),
            Alternative("private", when="fallback"),
        ),
        moved_by=(Mover("launcher", name="SDCARD"), Mover("launcher", name="EXTERNAL")),
    ),
    CFG: Place(
        "file",
        format="retroarch_cfg",
        keys_from="own",
        at=(Alternative("app_external", CFG), Alternative("private", CFG, "fallback")),
        moved_by=(Mover("launcher", name="CONFIGFILE"), Mover("preference", name="global_config_enable")),
    ),
    "saves": Place(
        "folder",
        purpose="saves",
        at=(Alternative("data", "saves"),),
        moved_by=(Mover("key", CFG, ("savefile_directory",)),),
    ),
    "config": Place("folder", at=(Alternative("data", "config"),), moved_by=(Mover("key", CFG, ("rgui_config_directory",)),)),
    "core_options": Place(
        "file",
        format="retroarch_cfg",
        keys_from="cores",
        scope="core",
        layering="first",
        at=(
            Alternative(
                "config", "{library_name}/{library_name}.opt", "key", if_=(Condition(CFG, ("global_core_options",), "false"),)
            ),
        ),
    ),
}
KEYS = (
    Key(CFG, ("video_smooth",), "bool", "false"),
    Key(CFG, ("aspect_ratio_index",), "enum", "22", values=(("0", "4:3"), ("22", "Core provided"))),
    Key(CFG, ("input_player1_a_btn",), "button"),
    Key(CFG, ("cheevos_password",), "string", secret=True),
    Key(CFG, ("savefile_directory",), "path"),
    Key(CFG, ("rgui_config_directory",), "path"),
    Key(CFG, ("global_core_options",), "bool", "false"),
)
FACTS = Facts(Build("com.retroarch.aarch64", "aarch64", 28), "1.22.2", PLACES, Input("by_name", "input_enable_hotkey"), KEYS)
COMMIT = "69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576"
SOURCE = Source("https://github.com/libretro/RetroArch.git", "v1.22.2", COMMIT)
STORED = StoredScan("retroarch", SOURCE, FACTS)


def test_a_stored_list_round_trips(tmp_path):
    save_stored(tmp_path, STORED)
    assert load_stored(tmp_path, "retroarch") == STORED


def test_the_stored_list_is_laid_out_for_diffs():
    text = dump_stored(STORED)
    lines = text.splitlines()
    assert lines[:3] == ["{", '  "format": 1,', '  "app": "retroarch",']
    assert '    {"file": "retroarch.cfg", "key": ["cheevos_password"], "type": "string", "secret": true},' in lines
    assert '    {"file": "retroarch.cfg", "key": ["video_smooth"], "type": "bool", "default": "false"}' in lines
    assert (
        '    "core_options": {"kind": "file", "format": "retroarch_cfg", "keys_from": "cores", "scope": "core", "layering": "first", '
        '"at": [{"base": "config", "path": "{library_name}/{library_name}.opt", "when": "key", '
        '"if": [{"file": "retroarch.cfg", "key": ["global_core_options"], "is": "false"}]}], "moved_by": []},'
    ) in lines
    places = [line.split('"')[1] for line in lines if line.startswith('    "')]
    assert places == sorted(places)
    keys = [json.loads(line.rstrip(",")) for line in lines if line.startswith("    {")]
    assert [k["key"] for k in keys] == sorted(k["key"] for k in keys)
    data = json.loads(text)
    assert list(data) == ["format", "app", "build", "source", "version", "places", "input", "keys"]
    assert data["source"]["commit"] == COMMIT
    assert "where" not in text
    assert dump_stored(STORED) == text


def test_a_missing_stored_list_is_none(tmp_path):
    assert load_stored(tmp_path, "retroarch") is None


def test_an_unreadable_stored_list_is_a_config_error(tmp_path):
    (tmp_path / "retroarch.scan.json").write_text("{", encoding="utf-8")
    with pytest.raises(ConfigError, match="retroarch.scan.json: not a readable stored scan"):
        load_stored(tmp_path, "retroarch")


def test_a_stored_list_that_isnt_what_accept_writes_is_refused(tmp_path):
    path = tmp_path / "retroarch.scan.json"
    path.write_text(json.dumps(json.loads(dump_stored(STORED)), indent=2), encoding="utf-8")
    with pytest.raises(ConfigError, match="not exactly what accept writes"):
        load_stored(tmp_path, "retroarch")


def test_another_format_version_is_refused(tmp_path):
    path = tmp_path / "retroarch.scan.json"
    path.write_text(dump_stored(STORED).replace('"format": 1', '"format": 2'), encoding="utf-8")
    with pytest.raises(ConfigError, match="format 2.*accept"):
        load_stored(tmp_path, "retroarch")


def test_a_stored_list_for_another_app_is_refused(tmp_path):
    save_stored(tmp_path, STORED)
    (tmp_path / "retroarch.scan.json").rename(tmp_path / "dolphin.scan.json")
    with pytest.raises(ConfigError, match="it is retroarch's"):
        load_stored(tmp_path, "dolphin")


def test_vocabularies_are_closed():
    with pytest.raises(ValueError, match="type must be one of"):
        Key(CFG, ("x",), "integer")
    with pytest.raises(ValueError, match="base sdcard isn't a place"):
        Facts(FACTS.build, "1", {"data": Place("folder", at=(Alternative("sdcard"),))}, None, ())
    with pytest.raises(ValueError, match="when must be one of"):
        Alternative("shared", when="sometimes")
    with pytest.raises(ValueError, match="by must be one of"):
        Mover("dialog")
    with pytest.raises(ValueError, match="kept must be one of"):
        Mover("picker", kept="somewhere")
    with pytest.raises(ValueError, match="purpose must be one of"):
        Place("folder", purpose="games")
    with pytest.raises(ValueError, match="autodetect must be one of"):
        Input("by_magic", None)


def test_shapes_are_checked():
    with pytest.raises(ValueError, match="when: key"):
        Alternative("data", "x", "key")
    with pytest.raises(ValueError, match="when: key"):
        Alternative("data", "x", if_=(Condition(CFG, ("k",), "1"),))
    with pytest.raises(ValueError, match="needs file and key"):
        Mover("key")
    with pytest.raises(ValueError, match="needs name"):
        Mover("launcher")
    with pytest.raises(ValueError, match="a folder has no"):
        Place("folder", format="ini")
    with pytest.raises(ValueError, match="format and keys"):
        Place("file", format="ini")
    with pytest.raises(ValueError, match="layering"):
        Place("file", format="ini", keys_from="own", scope="game")
    with pytest.raises(ValueError, match="{library_name}"):
        Place("file", format="ini", keys_from="own", scope="core", layering="first", at=(Alternative("data", "x.ini"),))
    with pytest.raises(ValueError, match="an enum needs values"):
        Key(CFG, ("x",), "enum")
    with pytest.raises(ValueError, match="{n}"):
        Key(CFG, ("ISOPath",), "path", list_=ListRule(0, ("General", "ISOPaths")))


def test_cross_references_are_checked():
    file = {CFG: PLACES[CFG]}
    with pytest.raises(ValueError, match="key nowhere.cfg video_smooth: nowhere.cfg isn't a file place"):
        Facts(FACTS.build, "1", file, None, (Key("nowhere.cfg", ("video_smooth",), "bool"),))
    with pytest.raises(ValueError, match="place saves: base nowhere"):
        Facts(FACTS.build, "1", {**file, "saves": Place("folder", at=(Alternative("nowhere", "saves"),))}, None, ())
    with pytest.raises(ValueError, match="place x: keys_from core_remap"):
        Facts(FACTS.build, "1", {**file, "x": Place("file", format="ini", keys_from="core_remap")}, None, ())
    with pytest.raises(ValueError, match="listed twice"):
        Facts(FACTS.build, "1", file, None, (Key(CFG, ("a",), "int"), Key(CFG, ("a",), "bool")))
    with pytest.raises(ValueError, match="takes core_options's keys from cores"):
        Facts(FACTS.build, "1", PLACES, None, (Key("core_options", ("x",), "int"),))


def test_items_name_where_entries():
    assert key_item(CFG, ("General", "ISOPath{n}")) == "key retroarch.cfg General/ISOPath{n}"
    assert place_item("data") == "place data"
    scan = Scan(FACTS, {key_item(CFG, ("video_smooth",)): "configuration.c:1896"})
    assert scan.where[key_item(CFG, ("video_smooth",))] == "configuration.c:1896"


def test_uses_lists_file_routes_only(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "reviewed: {release: v1.22.2, commit: abc, version: '1.22.2'}\n"
        "settings:\n"
        "  hotkeys.save_state: {route: file, file: retroarch.cfg, key: [input_save_state_btn], encoder: keycode}\n"
        "  folders.roms: {route: file, file: config.ini, key: [General, 'ISOPath{n}']}\n"
        "  controls.layout: {route: by_hand, where: Settings > Controls}\n",
        encoding="utf-8",
    )
    mapping = load_mapping(tmp_path, "retroarch")
    assert mapping.reviewed == Reviewed("v1.22.2", "abc", "1.22.2")
    assert mapping.uses() == {("retroarch.cfg", ("input_save_state_btn",)), ("config.ini", ("General", "ISOPath{n}"))}


def test_a_one_key_path_may_be_a_string(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: input_menu_toggle_btn}\n", encoding="utf-8"
    )
    assert load_mapping(tmp_path, "retroarch").uses() == {("retroarch.cfg", ("input_menu_toggle_btn",))}


def test_a_file_route_without_a_key_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg}\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="settings.hotkeys.menu: a file route needs file and key"):
        load_mapping(tmp_path, "retroarch")


def test_save_reviewed_creates_a_mapping(tmp_path):
    save_reviewed(tmp_path, "retroarch", Reviewed("v1.22.2", "abc", "1.22.2"))
    mapping = load_mapping(tmp_path, "retroarch")
    assert mapping.reviewed == Reviewed("v1.22.2", "abc", "1.22.2")
    assert mapping.settings == {}


def test_save_reviewed_keeps_comments_and_other_lines(tmp_path):
    path = tmp_path / "retroarch.yaml"
    path.write_text(
        "# RetroArch's mapping\n"
        'reviewed: {"release": "v1.22.1", "commit": "old", "version": "1.22.1"}\n'
        "settings:\n"
        "  # the hotkey-enable button\n"
        "  hotkeys.modifier: {route: file, file: retroarch.cfg, key: [input_enable_hotkey_btn]}\n",
        encoding="utf-8",
    )
    save_reviewed(tmp_path, "retroarch", Reviewed("v1.22.2", "new", "1.22.2"))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# RetroArch's mapping"
    assert lines[1] == 'reviewed: {"release": "v1.22.2", "commit": "new", "version": "1.22.2"}'
    assert lines[3] == "  # the hotkey-enable button"
    assert load_mapping(tmp_path, "retroarch").uses() == {("retroarch.cfg", ("input_enable_hotkey_btn",))}


def test_a_block_style_reviewed_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "reviewed:\n  release: v1\n  commit: c\n  version: '1'\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="on one line"):
        save_reviewed(tmp_path, "retroarch", Reviewed("v2", "d", "2"))
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_appdata.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.appdata'`.

- [x] **Step 3: Write the implementation**

`src/reap/appdata.py`:

```python
"""reap's stored facts about each app: the stored scan and the mapping in reap/data/apps
(docs/topics/scanning.md#the-two-files-for-each-app).

The stored scan is a closed schema. Every vocabulary below is the one scanning.md lists, and a value
outside it is refused when the object is built, so a scanner can't invent one. The list is written in a
fixed order, one place and one key per line, and loading refuses a file that isn't byte for byte what
dump_stored writes, so a hand edit fails at once. It keeps no line numbers: a Scan carries them in `where`,
for the report only."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from reap.errors import ConfigError

FORMAT = 1

KINDS = ("folder", "file")
PURPOSES = ("data", "bios", "saves", "states", "roms", "firmware")
FORMATS = ("retroarch_cfg", "ini", "xml", "yaml", "toml", "json", "preferences")
BASES = ("app_external", "private", "shared", "beside_rom", "none")  # or the name of another place
WHENS = ("always", "path_access", "key", "fallback")
VOLUMES = ("primary", "removable")
MOVED_BY = ("key", "picker", "preference", "first_run", "launcher")
KEPT = ("key", "private")
SCOPES = ("core", "content_folder", "game")
LAYERINGS = ("stack", "first")
KEYS_FROM = ("own", "cores")  # or the name of a file place
TYPES = ("bool", "int", "float", "hex", "string", "path", "picker_uri", "enum", "keyboard_key", "button", "axis", "mouse_button")
AUTODETECT = ("by_name", "by_keycode", "none")

_PLACEHOLDERS = {"core": ("{library_name}",), "content_folder": ("{content_folder}",), "game": ("{game}", "{game_id}")}


def _check(name: str, value: Any, allowed: tuple[str, ...]) -> None:
    if value not in allowed:
        raise ValueError(f"{name} must be one of {', '.join(allowed)}, not {value!r}")


def _path(key: Any) -> tuple[str, ...]:
    if isinstance(key, str):
        return (key,)
    if isinstance(key, (list, tuple)) and key and all(isinstance(part, str) for part in key):
        return tuple(key)
    raise ValueError(f"a key is a list of names, not {key!r}")


@dataclass(frozen=True)
class Condition:
    """A key with a given value: one entry of an alternative's `if`."""

    file: str
    key: tuple[str, ...]
    is_: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _path(self.key))


@dataclass(frozen=True)
class Alternative:
    """One of a place's defaults (docs/topics/scanning.md#places)."""

    base: str
    path: str | None = None
    when: str = "always"
    volume: str = "primary"
    sdk: tuple[int | None, int | None] | None = None
    if_: tuple[Condition, ...] = ()

    def __post_init__(self) -> None:
        _check("when", self.when, WHENS)
        _check("volume", self.volume, VOLUMES)
        if (self.when == "key") != bool(self.if_):
            raise ValueError("when: key needs its if conditions, and no other when takes them")


@dataclass(frozen=True)
class Mover:
    """How a place can be changed (docs/topics/scanning.md#places)."""

    by: str
    file: str | None = None
    key: tuple[str, ...] | None = None
    name: str | None = None
    kept: str | None = None

    def __post_init__(self) -> None:
        _check("by", self.by, MOVED_BY)
        if self.by == "picker":
            _check("kept", self.kept, KEPT)
        elif self.kept is not None:
            raise ValueError("only a picker mover has kept")
        needs_key = self.by == "key" or self.kept == "key"
        if needs_key != (self.file is not None and self.key is not None):
            raise ValueError(f"a {self.by} mover {'needs' if needs_key else 'takes no'} file and key")
        needs_name = self.by in ("preference", "launcher")
        if needs_name != (self.name is not None):
            raise ValueError(f"a {self.by} mover {'needs' if needs_name else 'takes no'} name")
        if self.key is not None:
            object.__setattr__(self, "key", _path(self.key))


@dataclass(frozen=True)
class Place:
    """A folder or file the app uses and reap finds or changes (docs/topics/scanning.md#places)."""

    kind: str
    purpose: str | None = None
    format: str | None = None
    keys_from: str | None = None
    scope: str | None = None
    layering: str | None = None
    at: tuple[Alternative, ...] = ()
    moved_by: tuple[Mover, ...] = ()
    marker: str | None = None
    at_volume_root: bool = False

    def __post_init__(self) -> None:
        _check("kind", self.kind, KINDS)
        for name, value, allowed in (
            ("purpose", self.purpose, PURPOSES),
            ("format", self.format, FORMATS),
            ("scope", self.scope, SCOPES),
            ("layering", self.layering, LAYERINGS),
        ):
            if value is not None:
                _check(name, value, allowed)
        if self.kind == "folder" and (self.format or self.keys_from or self.scope or self.layering):
            raise ValueError("a folder has no format, keys, scope or layering")
        if self.kind == "file" and self.purpose is not None:
            raise ValueError("a file has no purpose")
        if self.kind == "file" and (self.format is None) != (self.keys_from is None):
            raise ValueError("a config file has a format and keys_from; a picked file has neither")
        if (self.scope is None) != (self.layering is None):
            raise ValueError("a scoped place has a layering, and only a scoped place does")
        if self.scope is not None:
            for alternative in self.at:
                if not any(mark in (alternative.path or "") for mark in _PLACEHOLDERS[self.scope]):
                    raise ValueError(f"a {self.scope} place's path holds {' or '.join(_PLACEHOLDERS[self.scope])}")


@dataclass(frozen=True)
class ListRule:
    """A key that repeats with a number: the first number, and how many (a number, or the count key's path)."""

    first: int
    count: int | tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.count, int):
            object.__setattr__(self, "count", _path(self.count))


@dataclass(frozen=True)
class Key:
    """One key an app has: its file place, its key path in that file, and what a value must be."""

    file: str
    key: tuple[str, ...]
    type: str
    default: str | None = None
    values: tuple[tuple[str, str | None], ...] | None = None
    label: str | None = None
    secret: bool = False
    list_: ListRule | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _path(self.key))
        _check("type", self.type, TYPES)
        if (self.type == "enum") != (self.values is not None):
            raise ValueError("an enum needs values, and only an enum has them")
        if self.values is not None:
            object.__setattr__(self, "values", tuple((str(v), label) for v, label in self.values))
        if (self.list_ is not None) != any("{n}" in part for part in self.key):
            raise ValueError("a list key holds {n}, and only a list key does")


@dataclass(frozen=True)
class Build:
    package: str
    flavor: str | None
    target_sdk: int | None


@dataclass(frozen=True)
class Source:
    repository: str
    release: str
    commit: str


@dataclass(frozen=True)
class Input:
    autodetect: str
    modifier: str | None

    def __post_init__(self) -> None:
        _check("autodetect", self.autodetect, AUTODETECT)


def key_item(file: str, key: tuple[str, ...]) -> str:
    """The `where` entry of a key."""
    return f"key {file} {'/'.join(key)}"


def place_item(name: str) -> str:
    """The `where` entry of a place."""
    return f"place {name}"


@dataclass(frozen=True)
class Facts:
    """What a scan finds and what the stored scan keeps: the same fields."""

    build: Build
    version: str
    places: dict[str, Place]
    input: Input | None
    keys: tuple[Key, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "keys", tuple(sorted(self.keys, key=lambda s: (s.file, s.key))))
        files = {name for name, place in self.places.items() if place.kind == "file"}
        for name, place in self.places.items():
            for alternative in place.at:
                if alternative.base not in BASES and alternative.base not in self.places:
                    raise ValueError(f"place {name}: base {alternative.base} isn't a place")
                for condition in alternative.if_:
                    if condition.file not in files:
                        raise ValueError(f"place {name}: {condition.file} isn't a file place")
            for mover in place.moved_by:
                if mover.file is not None and mover.file not in files:
                    raise ValueError(f"place {name}: {mover.file} isn't a file place")
            if place.keys_from is not None and place.keys_from not in KEYS_FROM and (place.keys_from not in files or place.keys_from == name):
                raise ValueError(f"place {name}: keys_from {place.keys_from} isn't another file place")
        seen: set[tuple[str, tuple[str, ...]]] = set()
        for setting in self.keys:
            item = key_item(setting.file, setting.key)
            if setting.file not in files:
                raise ValueError(f"{item}: {setting.file} isn't a file place")
            if self.places[setting.file].keys_from != "own":
                raise ValueError(f"{item}: the stored scan takes {setting.file}'s keys from {self.places[setting.file].keys_from}")
            if (setting.file, setting.key) in seen:
                raise ValueError(f"{item}: listed twice")
            seen.add((setting.file, setting.key))


@dataclass(frozen=True)
class Scan:
    """A scanner's result: the facts, plus where each item was found (`path:line`), for the report only."""

    facts: Facts
    where: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class StoredScan:
    app: str
    source: Source
    facts: Facts


@dataclass(frozen=True)
class Reviewed:
    release: str
    commit: str
    version: str


@dataclass(frozen=True)
class Mapping:
    app: str
    reviewed: Reviewed | None
    settings: dict[str, dict[str, Any]]

    def uses(self) -> set[tuple[str, tuple[str, ...]]]:
        """(file, key) for every shared setting that reaches the app by the file route."""
        return {(route["file"], _path(route["key"])) for route in self.settings.values() if route.get("route") == "file"}


def data_dir() -> Path:
    """reap/data in the installed package: src/reap/data in a development checkout."""
    return Path(str(resources.files("reap") / "data"))


# --- writing -----------------------------------------------------------------------------------------


def _drop_none(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    return {name: value for name, value in pairs if value is not None}


def _condition_json(c: Condition) -> dict[str, Any]:
    return {"file": c.file, "key": list(c.key), "is": c.is_}


def _alternative_json(a: Alternative) -> dict[str, Any]:
    return _drop_none(
        [
            ("base", a.base),
            ("path", a.path),
            ("when", a.when),
            ("if", [_condition_json(c) for c in a.if_] if a.if_ else None),
            ("volume", a.volume if a.volume != "primary" else None),
            ("sdk", list(a.sdk) if a.sdk else None),
        ]
    )


def _mover_json(c: Mover) -> dict[str, Any]:
    return _drop_none([("by", c.by), ("file", c.file), ("key", list(c.key) if c.key else None), ("name", c.name), ("kept", c.kept)])


def place_json(p: Place) -> dict[str, Any]:
    return _drop_none(
        [
            ("kind", p.kind),
            ("purpose", p.purpose),
            ("format", p.format),
            ("keys_from", p.keys_from),
            ("scope", p.scope),
            ("layering", p.layering),
            ("at", [_alternative_json(a) for a in p.at]),
            ("moved_by", [_mover_json(c) for c in p.moved_by]),
            ("marker", p.marker),
            ("at_volume_root", True if p.at_volume_root else None),
        ]
    )


def key_json(s: Key) -> dict[str, Any]:
    return _drop_none(
        [
            ("file", s.file),
            ("key", list(s.key)),
            ("type", s.type),
            ("default", s.default),
            ("values", [_drop_none([("value", v), ("label", label)]) for v, label in s.values] if s.values is not None else None),
            ("label", s.label),
            ("secret", True if s.secret else None),
            ("list", {"first": s.list_.first, "count": s.list_.count if isinstance(s.list_.count, int) else list(s.list_.count)} if s.list_ else None),
        ]
    )


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _lines(items: list[str]) -> list[str]:
    return [f"    {item}{',' if i < len(items) - 1 else ''}" for i, item in enumerate(items)]


def dump_stored(stored: StoredScan) -> str:
    """The stored scan as text, in a fixed order with one place and one key per line, so that a diff
    shows exactly what changed."""
    facts = stored.facts
    build = {"package": facts.build.package, "flavor": facts.build.flavor, "target_sdk": facts.build.target_sdk}
    source = {"repository": stored.source.repository, "release": stored.source.release, "commit": stored.source.commit}
    input = {"autodetect": facts.input.autodetect, "modifier": facts.input.modifier} if facts.input else None
    places = [f"{_json(name)}: {_json(place_json(place))}" for name, place in sorted(facts.places.items())]
    keys = [_json(key_json(s)) for s in sorted(facts.keys, key=lambda s: (s.file, s.key))]
    lines = [
        "{",
        f'  "format": {FORMAT},',
        f'  "app": {_json(stored.app)},',
        f'  "build": {_json(build)},',
        f'  "source": {_json(source)},',
        f'  "version": {_json(facts.version)},',
        '  "places": {',
        *_lines(places),
        "  },",
        f'  "input": {_json(input)},',
        '  "keys": [',
        *_lines(keys),
        "  ]",
        "}",
    ]
    return "\n".join(lines) + "\n"


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def save_stored(apps_dir: Path, stored: StoredScan) -> None:
    _write_atomic(Path(apps_dir) / f"{stored.app}.scan.json", dump_stored(stored))


# --- reading -----------------------------------------------------------------------------------------


def _condition_from(data: dict[str, Any]) -> Condition:
    return Condition(data["file"], tuple(data["key"]), data["is"])


def _alternative_from(data: dict[str, Any]) -> Alternative:
    data = dict(data)
    conditions = tuple(_condition_from(c) for c in data.pop("if", []))
    sdk = data.pop("sdk", None)
    return Alternative(**data, sdk=tuple(sdk) if sdk else None, if_=conditions)


def _mover_from(data: dict[str, Any]) -> Mover:
    data = dict(data)
    key = data.pop("key", None)
    return Mover(**data, key=tuple(key) if key else None)


def _place_from(data: dict[str, Any]) -> Place:
    data = dict(data)
    at = tuple(_alternative_from(a) for a in data.pop("at", []))
    moved_by = tuple(_mover_from(c) for c in data.pop("moved_by", []))
    return Place(**data, at=at, moved_by=moved_by)


def _key_from(data: dict[str, Any]) -> Key:
    data = dict(data)
    values = data.pop("values", None)
    rule = data.pop("list", None)
    return Key(
        **{k: v for k, v in data.items() if k != "key"},
        key=tuple(data["key"]),
        values=tuple((v["value"], v.get("label")) for v in values) if values is not None else None,
        list_=ListRule(rule["first"], rule["count"] if isinstance(rule["count"], int) else tuple(rule["count"])) if rule else None,
    )


def load_stored(apps_dir: Path, app: str) -> StoredScan | None:
    """The stored scan, or None when the app has none. A file that isn't exactly what `accept` writes is refused."""
    path = Path(apps_dir) / f"{app}.scan.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
        if data.get("format") != FORMAT:
            raise ConfigError(f"{path}: stored scan format {data.get('format')!r}, not {FORMAT}; accept the app again")
        facts = Facts(
            Build(**data["build"]),
            data["version"],
            {name: _place_from(place) for name, place in data["places"].items()},
            Input(**data["input"]) if data["input"] is not None else None,
            tuple(_key_from(s) for s in data["keys"]),
        )
        stored = StoredScan(data["app"], Source(**data["source"]), facts)
    except ConfigError:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ConfigError(f"{path}: not a readable stored scan ({exc})") from exc
    if stored.app != app:
        raise ConfigError(f"{path}: it is {stored.app}'s stored scan, not {app}'s")
    if dump_stored(stored) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept the app again")
    return stored


def load_mapping(apps_dir: Path, app: str) -> Mapping | None:
    path = Path(apps_dir) / f"{app}.yaml"
    if not path.exists():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"{path}: not readable YAML ({exc})") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: not a mapping")
    reviewed = None
    if data.get("reviewed") is not None:
        r = data["reviewed"]
        if not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in ("release", "commit", "version")):
            raise ConfigError(f"{path}: reviewed needs release, commit and version, as text")
        reviewed = Reviewed(r["release"], r["commit"], r["version"])
    settings = data.get("settings") or {}
    if not isinstance(settings, dict) or not all(isinstance(route, dict) for route in settings.values()):
        raise ConfigError(f"{path}: settings must map each shared setting to its route")
    for name, route in settings.items():
        if route.get("route") == "file":
            try:
                if not isinstance(route.get("file"), str):
                    raise ValueError
                _path(route.get("key"))
            except ValueError:
                raise ConfigError(f"{path}: settings.{name}: a file route needs file and key") from None
    return Mapping(app, reviewed, settings)


_REVIEWED = re.compile(r"^reviewed:[ \t]*(\S.*)?$", re.MULTILINE)


def save_reviewed(apps_dir: Path, app: str, reviewed: Reviewed) -> None:
    """Write the `reviewed` line and nothing else: comments and every other line of the mapping stay as they
    are. A new mapping starts with no routes."""
    path = Path(apps_dir) / f"{app}.yaml"
    line = "reviewed: " + json.dumps({"release": reviewed.release, "commit": reviewed.commit, "version": reviewed.version})
    if not path.exists():
        text = f"# {app}'s mapping (docs/topics/scanning.md#the-two-files-for-each-app).\n{line}\nsettings: {{}}\n"
    else:
        text = path.read_text(encoding="utf-8")
        match = _REVIEWED.search(text)
        if match is None:
            text = line + "\n" + text
        elif match.group(1) is None:
            raise ConfigError(f"{path}: keep reviewed on one line, as {{release: ..., commit: ..., version: ...}}")
        else:
            text = text[: match.start()] + line + text[match.end() :]
    _write_atomic(path, text)
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_appdata.py -v`
Expected: 17 passed.

- [x] **Step 5: Record the new unit in `docs/architecture.md`**

- In the layer table, change the layer 1 row to:

  ```markdown
  | 1 | `reap.context`, `reap.net`, `reap.device`, `reap.appdata` | what every command gets; the only HTTP client; the only adb code, and device facts; reap's stored facts about apps |
  ```
- In the Modules table, after the `net.py` row, add:

  ```markdown
  | `appdata.py` | the stored scans and mappings in `data/apps/`: the closed schema (`Place`, `Key`, `Facts`, `Scan`, `StoredScan`, `Mapping`), reading them, and writing them deterministically | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
  ```
- In "## Where revision 2 plugs in", replace `None of their units exists yet. Each joins the [layer
  table](#layers) in the change that creates it.` with `Units that exist are in the [layer
  table](#layers). Each of the others joins it in the change that creates it.`

Run: `uv run pytest tests/test_architecture.py -q`
Expected: 3 passed.

- [x] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass, with 17 more tests than before.

- [x] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/appdata.py tests/test_appdata.py docs/architecture.md
git commit -m "feat: the stored scan's schema and the mapping, read and written deterministically"
```

---

### Task 2: The git cache and release rules

Unchanged from the plan's first version, which was dry-run on `bc4d84f`.

**Files:**
- Modify: `src/reap/errors.py` (add `ScanError`)
- Create: `src/reap/scan/__init__.py` (empty)
- Create: `src/reap/scan/gitcache.py`
- Create: `src/reap/scan/release.py`
- Create: `tests/test_scan_git.py`
- Modify: `docs/architecture.md` (the layer table and the Modules table)

**Interfaces:**
- Produces:
  - `reap.errors.ScanError(ReapError)`
  - `reap.scan.gitcache.GitCache(root: Path, run=subprocess.run)`, with:
    - `.repo_dir(url) -> Path`: `root/<host or "local">/<path without .git>`
    - `.tags(url) -> dict[str, str]`: tag to commit, with annotated tags peeled
    - `.fetch(url, ref) -> str`: the commit `ref` names. It fetches shallow and blob-less unless the
      cache already has it
    - `.read(url, commit, path) -> str | None`: the file's text, or None if the commit has no such file
  - `reap.scan.release.Release(name: str, ref: str, commit: str)`, a frozen dataclass
  - `highest_tag(cache, url, pattern) -> Release`: compares the numbers in `pattern`'s groups
  - `tag_release(cache, url, name) -> Release`
  - every git failure, a missing `git` included, raises `ScanError`

- [x] **Step 1: Write the failing tests**

`tests/test_scan_git.py`:

```python
import shutil
import subprocess

import pytest

from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import highest_tag, tag_release

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git isn't installed")


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def upstream(tmp_path):
    """A made-up source repository: an annotated v1.9.0, then a lightweight v1.10.0 and a nightly tag."""
    repo = tmp_path / "upstream"
    repo.mkdir()
    _git(repo, "init", "--quiet", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    _git(repo, "config", "uploadpack.allowFilter", "true")
    _git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
    (repo / "a.txt").write_text("one\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "--quiet", "-m", "one")
    _git(repo, "tag", "-a", "v1.9.0", "-m", "v1.9.0")
    (repo / "a.txt").write_text("two\n")
    (repo / "dir").mkdir()
    (repo / "dir" / "b.txt").write_text("bee\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "--quiet", "-m", "two")
    _git(repo, "tag", "v1.10.0")
    _git(repo, "tag", "nightly")
    return repo


def test_tags_peels_annotated_tags(tmp_path, upstream):
    tags = GitCache(tmp_path / "cache").tags(upstream.as_uri())
    assert tags["v1.9.0"] == _git(upstream, "rev-parse", "v1.9.0^{commit}")
    assert tags["v1.10.0"] == _git(upstream, "rev-parse", "v1.10.0")


def test_highest_tag_compares_numbers_not_text(tmp_path, upstream):
    release = highest_tag(GitCache(tmp_path / "cache"), upstream.as_uri(), r"v(\d+)\.(\d+)\.(\d+)")
    assert (release.name, release.ref) == ("v1.10.0", "refs/tags/v1.10.0")
    assert release.commit == _git(upstream, "rev-parse", "v1.10.0")


def test_fetch_and_read(tmp_path, upstream):
    cache = GitCache(tmp_path / "cache")
    commit = cache.fetch(upstream.as_uri(), "refs/tags/v1.10.0")
    assert commit == _git(upstream, "rev-parse", "v1.10.0")
    assert cache.read(upstream.as_uri(), commit, "dir/b.txt") == "bee\n"
    assert cache.read(upstream.as_uri(), commit, "missing.txt") is None
    assert (cache.repo_dir(upstream.as_uri()) / "HEAD").exists()
    assert cache.repo_dir(upstream.as_uri()).is_relative_to(tmp_path / "cache" / "local")


def test_a_commit_in_the_cache_is_not_fetched_again(tmp_path, upstream):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return subprocess.run(args, **kwargs)

    cache = GitCache(tmp_path / "cache", run=run)
    cache.fetch(upstream.as_uri(), "refs/tags/v1.9.0")
    cache.fetch(upstream.as_uri(), "refs/tags/v1.9.0")
    assert sum(1 for args in calls if args[1] == "fetch") == 1


def test_a_tag_that_isnt_there_is_a_scan_error(tmp_path, upstream):
    with pytest.raises(ScanError, match="git fetch"):
        GitCache(tmp_path / "cache").fetch(upstream.as_uri(), "refs/tags/v9.9.9")
    with pytest.raises(ScanError, match="no tag v9.9.9"):
        tag_release(GitCache(tmp_path / "cache"), upstream.as_uri(), "v9.9.9")
    with pytest.raises(ScanError, match="no tag matches"):
        highest_tag(GitCache(tmp_path / "cache"), upstream.as_uri(), r"release-(\d+)")


def test_missing_git_is_a_scan_error(tmp_path):
    def run(args, **kwargs):
        raise FileNotFoundError("git")

    with pytest.raises(ScanError, match="git isn't installed"):
        GitCache(tmp_path / "cache", run=run).tags("https://example.invalid/app.git")
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_git.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan'`.

- [x] **Step 3: Write the implementation**

Append to `src/reap/errors.py`:

```python
class ScanError(ReapError):
    """reap-scan couldn't fetch or read an app's source, or a scanner found something it can't read."""
```

`src/reap/scan/__init__.py`: an empty file.

`src/reap/scan/gitcache.py`:

```python
"""Bare, blob-less git caches of app sources under var/sources (docs/topics/scanning.md#the-app-scan).

A commit is fetched shallow and without file contents. Git keeps the source as a promisor remote, so the
first read of a file downloads that one file and nothing else.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from reap.errors import ScanError

Runner = Callable[..., subprocess.CompletedProcess]


class GitCache:
    def __init__(self, root: Path, run: Runner = subprocess.run):
        self.root = Path(root)
        self._run = run

    def _git(self, *args: str, cwd: Path | None = None) -> str:
        try:
            proc = self._run(
                ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
            )
        except FileNotFoundError as exc:
            raise ScanError("git isn't installed, and reap-scan needs it") from exc
        if proc.returncode != 0:
            raise ScanError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.returncode}")
        return proc.stdout

    def repo_dir(self, url: str) -> Path:
        parsed = urlparse(url)
        path = parsed.path.strip("/")
        if path.endswith(".git"):
            path = path[: -len(".git")]
        return self.root / (parsed.hostname or "local") / path

    def tags(self, url: str) -> dict[str, str]:
        """Every tag on the remote, name -> commit. An annotated tag is peeled to its commit."""
        tags: dict[str, str] = {}
        for line in self._git("ls-remote", "--tags", url).splitlines():
            sha, _, ref = line.partition("\t")
            name = ref.removeprefix("refs/tags/")
            if name.endswith("^{}"):
                tags[name[: -len("^{}")]] = sha
            else:
                tags.setdefault(name, sha)
        return tags

    def fetch(self, url: str, ref: str) -> str:
        """The commit `ref` names, fetched shallow and without file contents, unless the cache has it already."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            repo.mkdir(parents=True, exist_ok=True)
            self._git("init", "--quiet", "--bare", str(repo))
        try:
            return self._git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", cwd=repo).strip()
        except ScanError:
            pass
        self._git("fetch", "--quiet", "--depth", "1", "--filter=blob:none", url, f"+{ref}:{ref}", cwd=repo)
        return self._git("rev-parse", "--verify", f"{ref}^{{commit}}", cwd=repo).strip()

    def read(self, url: str, commit: str, path: str) -> str | None:
        """One file's text at `commit`, downloaded on its first read. None if the commit has no such file."""
        repo = self.repo_dir(url)
        if not self._git("ls-tree", commit, "--", path, cwd=repo).strip():
            return None
        return self._git("show", f"{commit}:{path}", cwd=repo)
```

`src/reap/scan/release.py`:

```python
"""Release rules: which release of an app's source is the newest (docs/topics/scanning.md#release-rules)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.errors import ScanError
from reap.scan.gitcache import GitCache


@dataclass(frozen=True)
class Release:
    name: str
    ref: str
    commit: str


def highest_tag(cache: GitCache, url: str, pattern: str) -> Release:
    """The tag whose numbers, read from `pattern`'s groups, are highest. v1.10.0 beats v1.9.0."""
    best = None
    for name, commit in cache.tags(url).items():
        match = re.fullmatch(pattern, name)
        if match:
            key = tuple(int(group) for group in match.groups())
            if best is None or key > best[0]:
                best = (key, name, commit)
    if best is None:
        raise ScanError(f"{url}: no tag matches {pattern}")
    _key, name, commit = best
    return Release(name, f"refs/tags/{name}", commit)


def tag_release(cache: GitCache, url: str, name: str) -> Release:
    """A tag named in advance, such as a mapping's reviewed release."""
    tags = cache.tags(url)
    if name not in tags:
        raise ScanError(f"{url}: no tag {name}")
    return Release(name, f"refs/tags/{name}", tags[name])
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_git.py -v`
Expected: 6 passed. If they're all skipped, `git` isn't on `PATH`: install it, because reap-scan needs
it.

- [x] **Step 5: Record the new unit in `docs/architecture.md`**

- In the layer table, change the layer 3 row to:

  ```markdown
  | 3 | `reap.run`, `reap.scan` | the step contract; `reap-scan`, the maintainer command |
  ```
- In the Modules table, after the `run.py` row, add:

  ```markdown
  | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`; release rules | [scanning.md](topics/scanning.md#the-app-scan) |
  ```

Run: `uv run pytest tests/test_architecture.py -q`
Expected: 3 passed.

- [x] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [x] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/errors.py src/reap/scan/__init__.py src/reap/scan/gitcache.py src/reap/scan/release.py tests/test_scan_git.py docs/architecture.md
git commit -m "feat: blob-less git caches of app sources, and release rules"
```

---

### Task 3: RetroArch's scanner

These are the facts the scanner reads, as found in RetroArch v1.22.2 (commit `69a4f0ea1e8a`). Line numbers
are from that commit, checked on 2026-10-14:

- **`configuration.c`:**
  - every setting is one line, `SETTING_<TYPE>("key", <variable>, <default_enable>, <default>,
    <handle>);`. There are 793 keys, and 3 keys repeat under different `#if`s;
  - binds come from `input_config_bind_map`: 36 `DECLARE_BIND(base, …)` and 59
    `DECLARE_META_BIND(level, base, …)`, of which 58 are unique;
  - `input_config_save_keybinds_user` writes each bind as `<prefix>_<base>` (a keyboard key) plus
    `_btn`, `_axis` and `_mbtn`. The prefix is `input_player1` to `input_player16` for a player bind,
    and `input` for a hotkey (player 1 only);
  - loops build `input_player<N>_<suffix>` keys (5 suffixes) and `<name>_p<N>` keys (2 names);
  - about 30 keys are read or written by name in direct `config_get_*`/`config_set_*` calls. Nine of
    them aren't `SETTING_*` lines: `current_resolution_id`, `flicker_filter_enable`,
    `flicker_filter_index`, `gamma_correction`, `log_verbosity`, `perfcnt_enable`,
    `soft_filter_enable`, `soft_filter_index` and `video_message_color`. A write stores a boolean as a
    string, so a read call's type is the one to trust;
  - **overrides** (`config_load_override`, `:4577`): under the config folder
    (`APPLICATION_SPECIAL_DIRECTORY_CONFIG`, which is `rgui_config_directory`), the files
    `<library_name>/<library_name>.cfg`, `<library_name>/<content folder>.cfg` and
    `<library_name>/<game>.cfg` (`:4619`–`:4635`), each appended over the last. They take `retroarch.cfg`'s
    keys, and are read while `auto_overrides_enable` is on (`:1796`, default on);
  - **remaps** (`config_load_remap`, `:4868`): the same three names with `.rmp`
    (`FILE_PATH_REMAP_EXTENSION`) under `input_remapping_directory`. With
    `input_remap_sort_by_controller_enable` on (`:2180`, default off) the folder is
    `<library_name>/<controller>/` (`:4899`–`:4917`). The game's file is tried first, and each found file
    jumps to `success`, so only the most specific one is read (`:4941`, `:4965`, `:4987`). They're read
    while `auto_remaps_enable` is on (`:1797`, default on);
  - **the remap files' keys** (`input_remapping_save_file`, `:6285`): for each of 16 players,
    `input_player<N>_btn_<key>` and `input_player<N>_key_<key>` for the 16 digital key strings, and
    `input_player<N>_stk_<key>` and `input_player<N>_key_<key>` for the 8 analog ones (`key_strings`,
    `:6290`–`:6298`; the loops at `:6366` and `:6404`), plus `input_libretro_device_p<N>` (`:6443`),
    `input_player<N>_analog_dpad_mode` (`:6448`) and `input_remap_port_p<N>` (`:6451`), all integers; and
    7 turbo keys written once (`:6457`–`:6463`), two as `"true"`/`"false"`. That's 823 keys;
  - the autoconfig profiles (`config_save_autoconf_profile`) and the salamander config
    (`config_*_file_salamander`) have their own keys, which aren't in any place reap writes.
- **`runloop.c`:** core options (`runloop_init_core_options_path`, `:1147`): the game's
  `<library_name>/<game>.opt`, else the folder's `<library_name>/<content folder>.opt`, both only while
  `game_specific_options` is on (`:1157`, `:1173`; `:1795`, default on); else the core's
  `<library_name>/<library_name>.opt` while `global_core_options` is off (`:1799`, default off), or the
  global `retroarch-core-options.cfg` beside the config file (`FILE_PATH_CORE_OPTIONS_CONFIG`,
  `file_path_special.h:93`), or the file `core_options_path` names (`:1641`). All under the config
  folder (`validate_per_core_options`, `:1083`; `".opt"` at `:1101`).
- **`config.def.h`:** has 712 `#define DEFAULT_*` lines, and 75 names are defined more than once, once
  per platform.
- **`UserPreferences.java`:** `getDefaultConfigPath` puts `retroarch.cfg` in `getExternalFilesDir(null)`
  (`:45`, `:69`), else `getFilesDir()` (`:39`, private). The private preference `global_config_enable`
  (`:58`) switches to a per-core config.
- **`platform_unix.c`:** the data folder is `switch (storage_permissions)` (`:1670`): `<storage>/RetroArch`
  when shared storage is writable, the app's own external folder when only that is, and the private app
  folder otherwise. Under it: `saves` (`:1689`), `states` (`:1692`), `system` (`:1695`), `config` (`:1710`)
  and `config/remaps` (`:1713`). The launcher's extras: `CONFIGFILE` (`:1430`), `SDCARD` (`:1523`),
  `EXTERNAL` (`:1567`).
- **`AndroidManifest.xml` and `build.gradle`:** the manifest's `package` is `com.retroarch` (`:4`) and its
  `versionName` is `1.22.2` (`:6`); the buildbot's versionCode is the build time. `defaultConfig` has
  `targetSdkVersion 28` (`build.gradle:41`); the `aarch64` flavor adds `applicationIdSuffix '.aarch64'`
  (`:53`–`:54`) and sets no target of its own. `playStorePlus` shares the suffix and targets 35 (`:84`–`:90`).
  Storage permissions aren't scanned: reap reads them from the APK and the device (`install.md`).

**Files:**
- Create: `src/reap/scan/apps/__init__.py`
- Create: `src/reap/scan/apps/retroarch.py`
- Create: `tests/test_scan_retroarch.py`
- Modify: `docs/architecture.md` (the Modules table)

**Interfaces:**
- Consumes: `reap.appdata` (Task 1); `ScanError`, `GitCache` and `Release, highest_tag` (Task 2).
- Produces:
  - `reap.scan.apps.SCANNERS: dict[str, module]`. Each scanner module has:
    - `SOURCE: str`, the repository URL;
    - `newest(cache) -> Release`;
    - `scan(read: Callable[[str], str]) -> Scan`, where `read(path)` returns a file's text or raises
      `ScanError`. A scan's `where` has an entry for `build`, `version`, `input`, every place and
      every key.
  - `reap.scan.apps.retroarch`, with the constants `SOURCE`, `CONFIG`, `DEFAULTS`, `PREFERENCES`,
    `PLATFORM`, `RUNLOOP`, `MANIFEST`, `GRADLE` (the paths it reads), `CFG = "retroarch.cfg"`,
    `REMAP = "core_remap"` and `PLAYERS = 16`.
  - **How it reads places:** paths and switches are facts the code states in one spot each, so the scanner
    finds that spot (the function or the `switch`), checks that the tokens it relies on are still there,
    and otherwise raises `ScanError` naming the file. That keeps the scan deterministic and
    release-checked without a C parser: a release that moves `config_load_override` or renames
    `FILE_PATH_REMAP_EXTENSION` is a scanner problem, not a silent change. Every key a place's mover or
    condition names must be in the scan, or that's a scanner problem too.

- [x] **Step 1: Write the failing tests**

`tests/test_scan_retroarch.py`:

```python
import pytest

from reap.appdata import Alternative, Build, Mover, Condition, Input, Place, Key, place_item, key_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, retroarch

CFG = retroarch.CFG
REMAP = retroarch.REMAP

CONFIG = """\
#define DECLARE_BIND(base, bind, desc) { #base, desc, 0, bind, true }
#define DECLARE_META_BIND(level, base, bind, desc) { #base, desc, level, bind, true }

const struct input_bind_map input_config_bind_map[RARCH_BIND_LIST_END_NULL] = {
   DECLARE_BIND(b,                             RETRO_DEVICE_ID_JOYPAD_B,     MENU_ENUM_LABEL_VALUE_INPUT_JOYPAD_B),
   DECLARE_BIND(a,                             RETRO_DEVICE_ID_JOYPAD_A,     MENU_ENUM_LABEL_VALUE_INPUT_JOYPAD_A),
   DECLARE_META_BIND(2, enable_hotkey,         RARCH_ENABLE_HOTKEY,          MENU_ENUM_LABEL_VALUE_INPUT_META_ENABLE_HOTKEY),
   DECLARE_META_BIND(2, save_state,            RARCH_SAVE_STATE_KEY,         MENU_ENUM_LABEL_VALUE_INPUT_META_SAVE_STATE_KEY),
   DECLARE_META_BIND(2, save_state,            RARCH_SAVE_STATE_KEY,         MENU_ENUM_LABEL_VALUE_INPUT_META_SAVE_STATE_KEY),
};

static struct config_bool_setting *populate_settings_bool(settings_t *settings, int *size)
{
   SETTING_BOOL("video_smooth",                  &settings->bools.video_smooth, true, DEFAULT_VIDEO_SMOOTH, false);
   SETTING_BOOL("config_save_on_exit",           &settings->bools.config_save_on_exit, true, DEFAULT_CONFIG_SAVE_ON_EXIT, false);
   SETTING_BOOL("input_autodetect_enable",       &settings->bools.input_autodetect_enable, true, input_autodetect_enable, false);
   SETTING_BOOL("config_save_on_exit",           &settings->bools.config_save_on_exit, true, false, false);
   SETTING_BOOL("game_specific_options",         &settings->bools.game_specific_options, true, true, false);
   SETTING_BOOL("auto_overrides_enable",         &settings->bools.auto_overrides_enable, true, true, false);
   SETTING_BOOL("auto_remaps_enable",            &settings->bools.auto_remaps_enable, true, true, false);
   SETTING_BOOL("global_core_options",           &settings->bools.global_core_options, true, false, false);
   SETTING_BOOL("input_remap_sort_by_controller_enable",      &settings->bools.input_remap_sort_by_controller_enable, true, false, false);
}

static struct config_uint_setting *populate_settings_uint(settings_t *settings, int *size)
{
   SETTING_UINT("content_history_size",          &settings->uints.content_history_size, true, DEFAULT_CONTENT_HISTORY_SIZE, false);
   SETTING_FLOAT("video_scale",                  &settings->floats.video_scale, true, 3.0f, false);
   SETTING_PATH("system_directory",              settings->paths.directory_system, false, NULL, true);
   SETTING_PATH("savefile_directory",            settings->paths.directory_savefile, false, NULL, true);
   SETTING_PATH("savestate_directory",           settings->paths.directory_savestate, false, NULL, true);
   SETTING_PATH("rgui_config_directory",         settings->paths.directory_menu_config, true, NULL, true);
   SETTING_PATH("input_remapping_directory",     settings->paths.directory_input_remapping, false, NULL, true);
   SETTING_PATH("core_options_path",             settings->paths.path_core_options, false, NULL, true);
   SETTING_ARRAY("audio_driver",                 settings->arrays.audio_driver, false, NULL, true);
   SETTING_ARRAY("cheevos_password",             settings->arrays.cheevos_password, false, NULL, true);
   for (i = 0; i < MAX_USERS; i++)
   {
      char key[32];
      size_t _len  = strlcpy(key, "input_player", sizeof(key));
      _len += snprintf(key + _len, sizeof(key) - _len, "%u", i + 1);
      strlcpy(key + _len, "_reserved_device", sizeof(key) - _len);
      SETTING_ARRAY(strdup(key), settings->arrays.input_reserved_devices[i], false, NULL, true);
   }
}

static bool config_load_file(global_t *global, const char *path, settings_t *settings)
{
   {
      char tmp[64];
      size_t _len = strlcpy(tmp, "network_remote_enable_user_p", sizeof(tmp));
      for (i = 0; i < MAX_USERS; i++)
      {
         bool tmp_bool = false;
         snprintf(tmp + _len, sizeof(tmp) - _len, "%u", i + 1);
         if (config_get_bool(conf, tmp, &tmp_bool))
            configuration_set_bool(settings, settings->bools.network_remote_enable_user[i], tmp_bool);
      }
   }
   {
      char prefix[64];
      size_t _len    = strlcpy(prefix, "input_player", sizeof(prefix));
      for (i = 0; i < MAX_USERS; i++)
      {
         strlcpy(prefix + _len, "_joypad_index", sizeof(prefix) - _len);
         CONFIG_GET_INT_BASE(conf, settings, uints.input_joypad_index[i], prefix);
      }
   }
   if (config_get_bool(conf, "log_verbosity", &tmp_bool))
      verbosity_enable();
   if (config_get_hex(conf, "video_message_color", &msg_color))
      settings->floats.video_msg_color_r = 1.0f;
}

bool config_save_file(const char *path)
{
   config_set_string(conf, "log_verbosity", verbosity_is_enabled() ? "true" : "false");
}

static bool config_save_autoconf_profile(const char *device_name, unsigned user)
{
   config_set_int(conf, "input_vendor_id", vendor_id);
}

static bool config_save_file_salamander(void)
{
   config_set_path(conf, "libretro_path", libretro_path);
}

bool config_load_override(void *data)
{
   fill_pathname_application_special(config_directory, sizeof(config_directory), APPLICATION_SPECIAL_DIRECTORY_CONFIG);
   fill_pathname_join_special_ext(game_path, config_directory, core_name, game_name, ".cfg", sizeof(game_path));
   fill_pathname_join_special_ext(content_path, config_directory, core_name, content_dir_name, ".cfg", sizeof(content_path));
   fill_pathname_join_special_ext(core_path, config_directory, core_name, core_name, ".cfg", sizeof(core_path));
}

bool config_load_remap(const char *directory_input_remapping, void *data)
{
   bool sort_remaps_by_controller = settings->bools.input_remap_sort_by_controller_enable;
   fill_pathname_join_special_ext(game_path, directory_input_remapping, remap_path, game_name, FILE_PATH_REMAP_EXTENSION, sizeof(game_path));
   if (input_remapping_load_file(new_conf, game_path))
      goto success;
}

bool input_remapping_load_file(void *data, const char *path)
{
   config_set_int(conf, "not_a_saved_key", 1);
}

bool input_remapping_save_file(const char *path)
{
   char key_strings[RARCH_FIRST_CUSTOM_BIND + 8][8] =
   {
      "b",      "y",      "select", "start",
      "up",     "down",   "left",   "right",
      "a",      "x",      "l",      "r",
      "l2",     "r2",     "l3",     "r3",
      "l_x+",   "l_x-",   "l_y+",   "l_y-",
      "r_x+",   "r_x-",   "r_y+",   "r_y-"
   };
   for (i = 0; i < MAX_USERS; i++)
   {
      _len       = strlcpy(prefix, "input_player",   sizeof(prefix));
      _len       = strlcpy(s1, prefix, sizeof(s1));
      strlcpy(s1 + _len, "_btn", sizeof(s1) - _len);
      strlcpy(s2 + _len, "_key", sizeof(s2) - _len);
      strlcpy(s3 + _len, "_stk", sizeof(s3) - _len);
      _len = strlcpy(s1, "input_libretro_device_p", sizeof(s1));
      config_set_int(conf, s1, input_config_get_device(i));
      strlcpy(s1 + _len, "_analog_dpad_mode", sizeof(s1) - _len);
      _len = strlcpy(s1, "input_remap_port_p", sizeof(s1));
   }
   config_set_string(conf, "input_turbo_enable", settings->bools.input_turbo_enable ? "true" : "false");
   config_set_string(conf, "input_turbo_allow_dpad", settings->bools.input_turbo_allow_dpad ? "true" : "false");
   config_set_int(conf, "input_turbo_mode", settings->uints.input_turbo_mode);
   config_set_int(conf, "input_turbo_bind", settings->ints.input_turbo_bind);
   config_set_int(conf, "input_turbo_button", settings->uints.input_turbo_button);
   config_set_int(conf, "input_turbo_period", settings->uints.input_turbo_period);
   config_set_int(conf, "input_turbo_duty_cycle", settings->uints.input_turbo_duty_cycle);
}
"""

DEFAULTS = """\
#if defined(HAVE_X)
#define DEFAULT_VIDEO_SMOOTH true
#else
#define DEFAULT_VIDEO_SMOOTH false
#endif
#define DEFAULT_CONFIG_SAVE_ON_EXIT true
#define DEFAULT_CONTENT_HISTORY_SIZE 200
"""

PREFERENCES = """\
	public static String getDefaultConfigPath(Context ctx)
	{
		final String internal = ctx.getFilesDir().getAbsolutePath();
		String external = null;
		File extsd = ctx.getExternalFilesDir(null);
		external = extsd.getAbsolutePath();
		final boolean globalConfigEnabled = prefs.getBoolean("global_config_enable", true);
			append_path = File.separator + "retroarch.cfg";
	}
"""

PLATFORM = """\
      jstring jstr = (*env)->CallObjectMethod(env, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "CONFIGFILE"));
      jstr = (*env)->CallObjectMethod(env, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "SDCARD"));
      jstr = (*env)->CallObjectMethod(env, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "EXTERNAL"));
            switch (storage_permissions)
            {
               case INTERNAL_STORAGE_APPDIR_WRITABLE:
                  strlcpy(parent_path, internal_storage_app_path, sizeof(parent_path));
                  break;
               case INTERNAL_STORAGE_NOT_WRITABLE:
                  strlcpy(parent_path, app_dir, sizeof(parent_path));
                  break;
               case INTERNAL_STORAGE_WRITABLE:
                  fill_pathname_join(parent_path,
                        internal_storage_path, "RetroArch",
                        sizeof(parent_path));
                  break;
            }
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SRAM],
                  parent_path, "saves",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_SRAM]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SAVESTATE],
                  parent_path, "states",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_SAVESTATE]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SYSTEM],
                  parent_path, "system",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_SYSTEM]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG],
                  parent_path, "config",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_REMAP],
                  g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG], "remaps",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_REMAP]));
"""

RUNLOOP = """\
static bool validate_per_core_options(char *s, size_t len, bool mkdir, const char *core_name, const char *game_name)
{
   fill_pathname_join_special_ext(s, config_directory, core_name, game_name, ".opt", len);
}

static bool validate_folder_options(char *s, size_t len, bool mkdir)
{
   return validate_per_core_options(s, len, mkdir, core_name, folder_name);
}

static void runloop_init_core_options_path(bool game_specific_options, bool per_core_options, char *s, size_t len, char *s2, size_t len2)
{
   if (game_specific_options && validate_per_core_options(s, len, false, core_name, game_name) && path_is_valid(s))
      return;
   else if (game_specific_options && validate_folder_options(s, len, false) && path_is_valid(s))
      return;
   fill_pathname_resolve_relative(global_options_path, path_get(RARCH_PATH_CONFIG), FILE_PATH_CORE_OPTIONS_CONFIG, sizeof(global_options_path));
}
"""

MANIFEST = """\
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.retroarch"
    android:versionCode="1597175267"
    android:versionName="1.22.2">
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE"/>
    <application
        android:requestLegacyExternalStorage="true">
"""

GRADLE = """\
android {
  compileSdkVersion 30
  defaultConfig {
    minSdkVersion 16
    targetSdkVersion 28
  }
  productFlavors {
    aarch64 {
      applicationIdSuffix '.aarch64'
    }
    playStorePlus {
      minSdkVersion 26
      targetSdkVersion 35
      applicationIdSuffix '.aarch64'
    }
  }
}
"""


def tree(**changes):
    files = {
        retroarch.CONFIG: CONFIG,
        retroarch.DEFAULTS: DEFAULTS,
        retroarch.PREFERENCES: PREFERENCES,
        retroarch.PLATFORM: PLATFORM,
        retroarch.RUNLOOP: RUNLOOP,
        retroarch.MANIFEST: MANIFEST,
        retroarch.GRADLE: GRADLE,
    }
    files.update({getattr(retroarch, name): text for name, text in changes.items()})

    def read(path):
        if path not in files:
            raise ScanError(f"{path} is missing")
        return files[path]

    return read


def line_of(text, needle):
    return next(n for n, line in enumerate(text.splitlines(), 1) if needle in line)


def where(needle, text=CONFIG, path=retroarch.CONFIG):
    return f"{path}:{line_of(text, needle)}"


def by_key(scan):
    return {(s.file, s.key): s for s in scan.facts.keys}


def test_retroarch_is_registered():
    assert SCANNERS["retroarch"] is retroarch


def test_settings_come_with_types_and_plain_defaults():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("config_save_on_exit",))] == Key(CFG, ("config_save_on_exit",), "bool", "true")
    assert s[(CFG, ("content_history_size",))] == Key(CFG, ("content_history_size",), "int", "200")
    assert s[(CFG, ("video_scale",))] == Key(CFG, ("video_scale",), "float", "3.0")
    assert s[(CFG, ("system_directory",))] == Key(CFG, ("system_directory",), "path")
    assert s[(CFG, ("audio_driver",))] == Key(CFG, ("audio_driver",), "string")
    assert scan.where[key_item(CFG, ("config_save_on_exit",))] == where('"config_save_on_exit"')


def test_a_default_defined_per_platform_or_not_a_macro_is_left_out():
    s = by_key(retroarch.scan(tree()))
    assert s[(CFG, ("video_smooth",))].default is None
    assert s[(CFG, ("input_autodetect_enable",))].default is None


def test_secrets_are_matched_by_whole_suffix():
    s = by_key(retroarch.scan(tree()))
    assert s[(CFG, ("cheevos_password",))].secret is True
    assert s[(CFG, ("video_smooth",))].secret is False
    assert retroarch.is_secret("netplay_password") and retroarch.is_secret("twitch_stream_key")
    assert not retroarch.is_secret("netplay_show_passworded")


def test_binds_cover_every_player_and_each_form():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("input_player1_a",))].type == "keyboard_key"
    assert scan.where[key_item(CFG, ("input_player1_a",))] == where("DECLARE_BIND(a,")
    assert s[(CFG, ("input_player1_a_btn",))].type == "button"
    assert s[(CFG, ("input_player1_a_axis",))].type == "axis"
    assert s[(CFG, ("input_player16_b_mbtn",))].type == "mouse_button"
    assert (CFG, ("input_player17_a",)) not in s


def test_hotkeys_have_no_player_number():
    s = by_key(retroarch.scan(tree()))
    assert s[(CFG, ("input_enable_hotkey_btn",))].type == "button"
    assert s[(CFG, ("input_save_state_axis",))].type == "axis"
    assert (CFG, ("input_player1_save_state",)) not in s


def test_per_player_and_per_port_keys_take_their_types():
    s = by_key(retroarch.scan(tree()))
    assert s[(CFG, ("input_player1_reserved_device",))].type == "string"
    assert s[(CFG, ("input_player16_joypad_index",))].type == "int"
    assert s[(CFG, ("network_remote_enable_user_p3",))].type == "bool"


def test_keys_read_or_written_by_name_take_the_read_calls_type():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("log_verbosity",))].type == "bool"
    assert scan.where[key_item(CFG, ("log_verbosity",))] == where('config_get_bool(conf, "log_verbosity"')
    assert s[(CFG, ("video_message_color",))].type == "hex"


def test_the_remap_files_keys_are_listed_once_under_the_core_remap():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(REMAP, ("input_player1_btn_b",))] == Key(REMAP, ("input_player1_btn_b",), "int")
    assert s[(REMAP, ("input_player16_key_r3",))].type == "int"
    assert s[(REMAP, ("input_player2_stk_l_x+",))].type == "int"
    assert s[(REMAP, ("input_player2_key_l_x+",))].type == "int"
    assert (REMAP, ("input_player1_btn_l_x+",)) not in s
    assert (REMAP, ("input_player1_stk_b",)) not in s
    assert s[(REMAP, ("input_libretro_device_p2",))].type == "int"
    assert s[(REMAP, ("input_player3_analog_dpad_mode",))].type == "int"
    assert s[(REMAP, ("input_remap_port_p16",))].type == "int"
    assert s[(REMAP, ("input_turbo_enable",))].type == "bool"
    assert s[(REMAP, ("input_turbo_mode",))].type == "int"
    assert (REMAP, ("not_a_saved_key",)) not in s
    assert scan.where[key_item(REMAP, ("input_player1_btn_b",))] == where("char key_strings[")
    assert scan.where[key_item(REMAP, ("input_turbo_mode",))] == where('"input_turbo_mode"')
    assert sum(1 for file, _key in s if file == REMAP) == 16 * (16 * 2 + 8 * 2 + 3) + 7


def test_other_files_keys_are_left_out():
    s = by_key(retroarch.scan(tree()))
    assert not any(key == ("input_vendor_id",) for _file, key in s)
    assert not any(key == ("libretro_path",) for _file, key in s)


def test_every_setting_is_counted_once():
    # retroarch.cfg: 18 keys, 2 binds x 16 players x 4 forms, 2 hotkeys x 4 forms, 3 per-player or per-port
    # families x 16, 2 keys read by name; core_remap: 823
    scan = retroarch.scan(tree())
    assert sum(1 for s in scan.facts.keys if s.file == CFG) == 18 + 128 + 8 + 48 + 2
    assert len(scan.facts.keys) == 204 + 823


def test_the_data_folder_and_its_launcher_extras():
    scan = retroarch.scan(tree())
    assert scan.facts.places["data"] == Place(
        "folder",
        purpose="data",
        at=(
            Alternative("shared", "RetroArch", "path_access"),
            Alternative("app_external"),
            Alternative("private", when="fallback"),
        ),
        moved_by=(Mover("launcher", name="SDCARD"), Mover("launcher", name="EXTERNAL")),
    )
    assert scan.where[place_item("data")] == where("switch (storage_permissions)", PLATFORM, retroarch.PLATFORM)


def test_retroarch_cfg_is_the_file_its_launcher_passes():
    scan = retroarch.scan(tree())
    assert scan.facts.places[CFG] == Place(
        "file",
        format="retroarch_cfg",
        keys_from="own",
        at=(Alternative("app_external", CFG), Alternative("private", CFG, "fallback")),
        moved_by=(Mover("launcher", name="CONFIGFILE"), Mover("preference", name="global_config_enable")),
    )
    assert scan.where[place_item(CFG)] == where('"retroarch.cfg"', PREFERENCES, retroarch.PREFERENCES)


def test_the_folders_under_the_data_folder_each_have_their_setting():
    scan = retroarch.scan(tree())
    places = scan.facts.places
    assert places["saves"] == Place("folder", purpose="saves", at=(Alternative("data", "saves"),), moved_by=(Mover("key", CFG, ("savefile_directory",)),))
    assert places["states"].purpose == "states" and places["states"].at[0].path == "states"
    assert places["bios"] == Place("folder", purpose="bios", at=(Alternative("data", "system"),), moved_by=(Mover("key", CFG, ("system_directory",)),))
    assert places["config"] == Place("folder", at=(Alternative("data", "config"),), moved_by=(Mover("key", CFG, ("rgui_config_directory",)),))
    assert places["remaps"] == Place("folder", at=(Alternative("config", "remaps"),), moved_by=(Mover("key", CFG, ("input_remapping_directory",)),))
    assert scan.where[place_item("saves")] == where("g_defaults.dirs[DEFAULT_DIR_SRAM],", PLATFORM, retroarch.PLATFORM)


def test_overrides_stack_and_take_retroarch_cfgs_keys():
    scan = retroarch.scan(tree())
    on = (Condition(CFG, ("auto_overrides_enable",), "true"),)
    assert scan.facts.places["core_override"] == Place(
        "file", format="retroarch_cfg", keys_from=CFG, scope="core", layering="stack",
        at=(Alternative("config", "{library_name}/{library_name}.cfg", "key", if_=on),),
    )
    assert scan.facts.places["content_folder_override"].at[0].path == "{library_name}/{content_folder}.cfg"
    assert scan.facts.places["game_override"].at[0].path == "{library_name}/{game}.cfg"
    assert scan.where[place_item("game_override")] == where("bool config_load_override(")


def test_remaps_take_the_most_specific_file_and_may_sort_by_controller():
    scan = retroarch.scan(tree())
    on = Condition(CFG, ("auto_remaps_enable",), "true")
    sorted_ = Condition(CFG, ("input_remap_sort_by_controller_enable",), "true")
    assert scan.facts.places[REMAP] == Place(
        "file", format="retroarch_cfg", keys_from="own", scope="core", layering="first",
        at=(
            Alternative("remaps", "{library_name}/{controller}/{library_name}.rmp", "key", if_=(on, sorted_)),
            Alternative("remaps", "{library_name}/{library_name}.rmp", "key", if_=(on,)),
        ),
    )
    assert scan.facts.places["game_remap"].keys_from == REMAP
    assert scan.facts.places["game_remap"].at[1].path == "{library_name}/{game}.rmp"
    assert scan.facts.places["content_folder_remap"].at[0].path == "{library_name}/{controller}/{content_folder}.rmp"


def test_core_options_are_per_core_unless_global():
    scan = retroarch.scan(tree())
    places = scan.facts.places
    assert places["core_options"] == Place(
        "file", format="retroarch_cfg", keys_from="cores", scope="core", layering="first",
        at=(Alternative("config", "{library_name}/{library_name}.opt", "key", if_=(Condition(CFG, ("global_core_options",), "false"),)),),
    )
    game_specific = (Condition(CFG, ("game_specific_options",), "true"),)
    assert places["game_options"].at == (Alternative("config", "{library_name}/{game}.opt", "key", if_=game_specific),)
    assert places["content_folder_options"].at == (Alternative("config", "{library_name}/{content_folder}.opt", "key", if_=game_specific),)
    assert places["global_options"] == Place(
        "file", format="retroarch_cfg", keys_from="cores",
        at=(
            Alternative("app_external", "retroarch-core-options.cfg", "key", if_=(Condition(CFG, ("global_core_options",), "true"),)),
            Alternative("private", "retroarch-core-options.cfg", "fallback"),
        ),
        moved_by=(Mover("key", CFG, ("core_options_path",)),),
    )
    assert scan.where[place_item("core_options")] == where("runloop_init_core_options_path(", RUNLOOP, retroarch.RUNLOOP)


def test_the_places_are_exactly_these():
    assert sorted(retroarch.scan(tree()).facts.places) == sorted(
        ["data", CFG, "saves", "states", "bios", "config", "remaps", "core_override", "content_folder_override", "game_override",
         REMAP, "content_folder_remap", "game_remap", "core_options", "content_folder_options", "game_options", "global_options"]
    )


def test_build_version_and_controllers():
    scan = retroarch.scan(tree())
    assert scan.facts.build == Build("com.retroarch.aarch64", "aarch64", 28)
    assert scan.where["build"] == f"{where('package=', MANIFEST, retroarch.MANIFEST)}, {where('targetSdkVersion 28', GRADLE, retroarch.GRADLE)}"
    assert scan.facts.version == "1.22.2"
    assert scan.where["version"] == where("versionName", MANIFEST, retroarch.MANIFEST)
    assert scan.facts.input == Input("by_name", "input_enable_hotkey")
    assert scan.where["input"] == where("enable_hotkey,")


def test_the_aarch64_flavors_own_target_sdk_wins():
    gradle = GRADLE.replace("applicationIdSuffix '.aarch64'\n    }\n    playStorePlus", "applicationIdSuffix '.aarch64'\n      targetSdkVersion 30\n    }\n    playStorePlus")
    assert retroarch.scan(tree(GRADLE=gradle)).facts.build.target_sdk == 30


def test_a_config_with_no_settings_is_a_scanner_problem():
    with pytest.raises(ScanError, match="no keys found"):
        retroarch.scan(tree(CONFIG="/* moved elsewhere */\n"))


def test_a_config_path_that_moved_is_a_scanner_problem():
    with pytest.raises(ScanError, match="can't find where retroarch.cfg lives"):
        retroarch.scan(tree(PREFERENCES="public class UserPreferences {}\n"))


def test_a_folder_whose_setting_is_gone_is_a_scanner_problem():
    with pytest.raises(ScanError, match="savefile_directory isn't a key"):
        retroarch.scan(tree(CONFIG=CONFIG.replace('SETTING_PATH("savefile_directory"', 'SETTING_PATH("savefile_dir"')))


def test_a_moved_override_function_is_a_scanner_problem():
    with pytest.raises(ScanError, match="config_load_override"):
        retroarch.scan(tree(CONFIG=CONFIG.replace("bool config_load_override(", "bool config_load_overrides(")))


def test_changed_remap_suffixes_are_a_scanner_problem():
    with pytest.raises(ScanError, match="remap key suffixes"):
        retroarch.scan(tree(CONFIG=CONFIG.replace('strlcpy(s3 + _len, "_stk"', 'strlcpy(s3 + _len, "_analog"')))
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_retroarch.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan.apps'`.

- [x] **Step 3: Write the implementation**

`src/reap/scan/apps/__init__.py`:

```python
"""One scanner per app (docs/topics/scanning.md#the-app-scan).

Each scanner module has SOURCE (its repository), newest(cache) -> Release, and scan(read) -> Scan, where
read(path) returns a file's text at the release's commit or raises ScanError. A Scan's `where` names the
path and line behind every item, for the report; the stored scan keeps none of it.
"""

from reap.scan.apps import retroarch

SCANNERS = {"retroarch": retroarch}
```

`src/reap/scan/apps/retroarch.py`:

```python
"""RetroArch's scanner: its places and their keys, read from RetroArch's source.

At the release's commit it reads:
- configuration.c: every retroarch.cfg setting (SETTING_* lines), every bind (input_config_bind_map), the
  per-player keys, the keys read or written by name; the override and remap places; the remap files' keys;
- config.def.h: defaults, where a DEFAULT_* macro has exactly one plain definition;
- UserPreferences.java: where retroarch.cfg lives;
- platform_unix.c: the data folder and the folders under it, and the launcher's extras;
- runloop.c: the core option places;
- AndroidManifest.xml and build.gradle: the build and the version.

Places are facts the code states in one spot each. The scanner finds that spot, checks the tokens it relies
on, and raises ScanError when they've moved, so a reshaped release is a scanner problem and never a silent
change (docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
from typing import Callable

from reap.appdata import Alternative, Build, Mover, Condition, Input, Facts, Place, Scan, Key, place_item, key_item
from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

SOURCE = "https://github.com/libretro/RetroArch.git"
CONFIG = "configuration.c"
DEFAULTS = "config.def.h"
PREFERENCES = "pkg/android/phoenix-common/src/com/retroarch/browser/preferences/util/UserPreferences.java"
PLATFORM = "frontend/drivers/platform_unix.c"
RUNLOOP = "runloop.c"
MANIFEST = "pkg/android/phoenix/AndroidManifest.xml"
GRADLE = "pkg/android/phoenix/build.gradle"
FLAVOR = "aarch64"  # the build reap installs (docs/topics/retroarch.md#which-retroarch)
CFG = "retroarch.cfg"
REMAP = "core_remap"
PLAYERS = 16  # MAX_USERS
FIRST_CUSTOM_BIND = 16  # RARCH_FIRST_CUSTOM_BIND: the digital binds before the analog ones
FMT = "retroarch_cfg"

_TYPES = {"BOOL": "bool", "FLOAT": "float", "INT": "int", "UINT": "int", "SIZE": "int", "PATH": "path", "ARRAY": "string"}
_SETTING = re.compile(r'^\s*SETTING_(BOOL|FLOAT|INT|UINT|SIZE|PATH|ARRAY)\(\s*"([^"]+)"\s*,([^;]*)\)\s*;')
_BIND = re.compile(r"^\s*DECLARE_BIND\(\s*(\w+)\s*,")
_META_BIND = re.compile(r"^\s*DECLARE_META_BIND\(\s*\d+\s*,\s*(\w+)\s*,")
_BIND_FORMS = {"": "keyboard_key", "_btn": "button", "_axis": "axis", "_mbtn": "mouse_button"}
_SUFFIX = re.compile(r'strlcpy\(\w+\s*\+\s*_len\s*,\s*"_([a-z0-9_]+)"')
_FAMILY = re.compile(r'strlcpy\(\w+\s*,\s*"([a-z0-9_]+_p)"')
_NOT_PLAYER_KEYS = {"btn", "axis", "mbtn", "key", "stk"}  # binds, and the remap files' keys
_DIRECT = re.compile(r'config_(get|set)_([a-z0-9_]+)\(\s*\w+\s*,\s*"([a-z0-9_]+)"')
_CALL_TYPES = {"bool": "bool", "int": "int", "uint": "int", "uint64": "int", "float": "float", "hex": "hex", "path": "path"}
_OTHER_FILES = ("remap", "autoconf", "salamander")  # code that reads or writes a file other than retroarch.cfg
_KIND = re.compile(r"(?:config_(?:set|get)_|CONFIG_GET_|SETTING_)(int|uint|uint64|bool|float|string|path|array)", re.IGNORECASE)
_FUNCTION = re.compile(r"^[A-Za-z_][\w \t\*]*?\b(\w+)\s*\([^;]*$")
_DEFINE = re.compile(r"^\s*#\s*define\s+(DEFAULT_\w+)\s+(.+?)\s*$")
_LITERAL = re.compile(r'^(true|false|-?\d+(?:\.\d+)?f?|"[^"]*")$')
_SECRET = re.compile(r"_(password|token|stream_key|username)$")
_TARGET = re.compile(r"^\s*targetSdkVersion\s+(\d+)")
_SUFFIX_ID = re.compile(r"^\s*applicationIdSuffix\s+'([^']+)'")
_VERSION = re.compile(r'android:versionName="([^"]+)"')
_PACKAGE = re.compile(r'\bpackage="([^"]+)"')
_REMAP_SUFFIX = re.compile(r'strlcpy\((s\d)\s*\+\s*_len\s*,\s*"_([a-z]+)"')
_FOLDER = re.compile(
    r'fill_pathname_join\(g_defaults\.dirs\[(DEFAULT_DIR_\w+)\],\s*(parent_path|g_defaults\.dirs\[DEFAULT_DIR_MENU_CONFIG\]),\s*"([^"]+)"'
)
# the folders under the data folder: their macro, reap's name, their purpose, and the key that moves them
_FOLDERS = {
    "DEFAULT_DIR_SRAM": ("saves", "saves", "savefile_directory"),
    "DEFAULT_DIR_SAVESTATE": ("states", "states", "savestate_directory"),
    "DEFAULT_DIR_SYSTEM": ("bios", "bios", "system_directory"),
    "DEFAULT_DIR_MENU_CONFIG": ("config", None, "rgui_config_directory"),
    "DEFAULT_DIR_REMAP": ("remaps", None, "input_remapping_directory"),
}
_BASES = {"parent_path": "data", "g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG]": "config"}

Found = dict[str, tuple[str, str | None, str]]  # key -> (type, default, where)


def newest(cache: GitCache) -> Release:
    """The highest vN.N.N tag: the buildbot's stable folder builds each tagged release."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)\.(\d+)")


def is_secret(key: str) -> bool:
    """A password, token, stream key or user name, matched by whole suffix: netplay_show_passworded isn't one."""
    return _SECRET.search(key) is not None


def scan(read: Callable[[str], str]) -> Scan:
    config = read(CONFIG).splitlines()
    cfg: Found = {}
    _key_lines(config, _defaults(read(DEFAULTS).splitlines()), cfg)
    meta = _binds(config, cfg)
    _other_keys(config, cfg)
    if not cfg:
        raise ScanError(f"{CONFIG}: no keys found")
    remap: Found = {}
    _remap_keys(config, remap)
    where: dict[str, str] = {}
    keys = []
    for file, found in ((CFG, cfg), (REMAP, remap)):
        for key, (kind, default, line) in found.items():
            keys.append(Key(file, (key,), kind, default, secret=is_secret(key)))
            where[key_item(file, (key,))] = line
    platform = read(PLATFORM).splitlines()
    manifest = read(MANIFEST).splitlines()
    places: dict[str, Place] = {}
    _data_folder(platform, places, where)
    _config_file(read(PREFERENCES).splitlines(), platform, places, where)
    _folders(platform, cfg, places, where)
    _overrides(config, cfg, places, where)
    _remaps(config, cfg, places, where)
    _core_options(read(RUNLOOP).splitlines(), cfg, places, where)
    build, build_where = _build(manifest, read(GRADLE).splitlines())
    where["build"] = build_where
    version, where["version"] = _version(manifest)
    input, where["input"] = _input(cfg, meta)
    return Scan(Facts(build, version, places, input, tuple(keys)), where)


# --- keys --------------------------------------------------------------------------------------------


def _first(lines: list[str], text: str) -> int | None:
    return next((number for number, line in enumerate(lines, 1) if text in line), None)


def _plain(literal: str) -> str:
    """A C literal as a stored default: "abc" -> abc, 1.5f -> 1.5."""
    if literal.startswith('"'):
        return literal[1:-1]
    if literal.endswith("f") and literal not in ("true", "false"):
        return literal[:-1]
    return literal


def _defaults(lines: list[str]) -> dict[str, str]:
    """DEFAULT_* macros defined exactly once, as a plain literal. Ones defined once per platform are left out."""
    seen: dict[str, list[str]] = {}
    for line in lines:
        match = _DEFINE.match(line)
        if match:
            seen.setdefault(match.group(1), []).append(match.group(2))
    return {name: _plain(values[0]) for name, values in seen.items() if len(values) == 1 and _LITERAL.match(values[0])}


def _key_lines(lines: list[str], defaults: dict[str, str], found: Found) -> None:
    for number, line in enumerate(lines, 1):
        match = _SETTING.match(line)
        if not match or match.group(2) in found:
            continue  # a key defined twice, under different #ifs: the first one counts
        kind, key, rest = match.groups()
        args = [arg.strip() for arg in rest.split(",")]
        default = None
        if len(args) >= 3:
            if _LITERAL.match(args[2]):
                default = _plain(args[2])
            elif args[2] in defaults:
                default = defaults[args[2]]
        found[key] = (_TYPES[kind], default, f"{CONFIG}:{number}")


def _binds(lines: list[str], found: Found) -> dict[str, int]:
    """Every player bind, for players 1-16, and every hotkey (player 1 only, prefix "input"), in each form."""
    binds: dict[str, int] = {}
    meta: dict[str, int] = {}
    for number, line in enumerate(lines, 1):
        if match := _BIND.match(line):
            binds.setdefault(match.group(1), number)
        elif match := _META_BIND.match(line):
            meta.setdefault(match.group(1), number)
    for base, number in binds.items():
        for player in range(1, PLAYERS + 1):
            for form, kind in _BIND_FORMS.items():
                found.setdefault(f"input_player{player}_{base}{form}", (kind, None, f"{CONFIG}:{number}"))
    for base, number in meta.items():
        for form, kind in _BIND_FORMS.items():
            found.setdefault(f"input_{base}{form}", (kind, None, f"{CONFIG}:{number}"))
    return meta


def _kind(lines: list[str], index: int) -> str:
    """The type of the config read or write within the next six lines."""
    for line in lines[index + 1 : index + 7]:
        match = _KIND.search(line)
        if match:
            kind = match.group(1).lower()
            if kind in ("int", "uint", "uint64"):
                return "int"
            return kind if kind in ("bool", "float") else "string"
    return "string"


def _functions(lines: list[str]) -> list[tuple[str, int]]:
    """(name, index) of every top-level function definition, in order."""
    out = []
    for index, line in enumerate(lines):
        if line[:1].isalpha() or line[:1] == "_":
            match = _FUNCTION.match(line)
            if match:
                out.append((match.group(1), index))
    return out


def _body(lines: list[str], name: str, file: str) -> tuple[int, list[str]]:
    """The 1-based line of a top-level function's definition, and its lines up to the next function."""
    functions = _functions(lines)
    for position, (found, index) in enumerate(functions):
        if found == name:
            end = functions[position + 1][1] if position + 1 < len(functions) else len(lines)
            return index + 1, lines[index:end]
    raise ScanError(f"{file}: no function {name}, which the places are read from")


def _other_keys(lines: list[str], found: Found) -> None:
    """Keys that aren't SETTING_* lines:
    - ones a loop builds for each player (input_player<N>_<suffix>) or port (<name>_p<N>);
    - ones read or written by name in direct config_get_*/config_set_* calls.
    A read call's type wins, because a write stores a boolean as a string. Code for other files (remaps,
    autoconfig profiles, the salamander config) is left out."""
    function = ""
    direct: dict[str, list[tuple[str, str, int]]] = {}
    for index, line in enumerate(lines):
        if line[:1].isalpha() or line[:1] == "_":
            match = _FUNCTION.match(line)
            if match:
                function = match.group(1)
        if any(word in function for word in _OTHER_FILES):
            continue
        where = f"{CONFIG}:{index + 1}"
        for suffix in _SUFFIX.findall(line):
            if suffix not in _NOT_PLAYER_KEYS:
                kind = _kind(lines, index)
                for player in range(1, PLAYERS + 1):
                    found.setdefault(f"input_player{player}_{suffix}", (kind, None, where))
        for family in _FAMILY.findall(line):
            kind = _kind(lines, index)
            for port in range(1, PLAYERS + 1):
                found.setdefault(f"{family}{port}", (kind, None, where))
        for verb, kind, key in _DIRECT.findall(line):
            direct.setdefault(key, []).append((verb, kind, index + 1))
    for key, calls in direct.items():
        _verb, kind, number = next((call for call in calls if call[0] == "get"), calls[0])
        found.setdefault(key, (_CALL_TYPES.get(kind, "string"), None, f"{CONFIG}:{number}"))


def _remap_keys(lines: list[str], found: Found) -> None:
    """The keys of a remap file, from input_remapping_save_file: per player, the digital key strings with _btn
    and _key, the analog ones with _stk and _key, the device, the analog d-pad mode and the port; then the
    turbo keys, written once."""
    start, body = _body(lines, "input_remapping_save_file", CONFIG)
    strings_at = next((i for i, line in enumerate(body) if "key_strings[" in line), None)
    if strings_at is None:
        raise ScanError(f"{CONFIG}: input_remapping_save_file has no key_strings")
    end = next(i for i in range(strings_at, len(body)) if "};" in body[i])
    strings = re.findall(r'"([^"]+)"', "\n".join(body[strings_at : end + 1]))
    suffixes = {var: suffix for var, suffix in _REMAP_SUFFIX.findall("\n".join(body))}
    if sorted(suffixes.values()) != ["btn", "key", "stk"] or len(strings) <= FIRST_CUSTOM_BIND:
        raise ScanError(f"{CONFIG}: the remap key suffixes or key strings changed shape in input_remapping_save_file")
    where = f"{CONFIG}:{start + strings_at}"
    singles = {}
    for literal, template in (
        ('"input_libretro_device_p"', "input_libretro_device_p{n}"),
        ('"_analog_dpad_mode"', "input_player{n}_analog_dpad_mode"),
        ('"input_remap_port_p"', "input_remap_port_p{n}"),
    ):
        at = next((i for i, line in enumerate(body) if literal in line), None)
        if at is None:
            raise ScanError(f"{CONFIG}: input_remapping_save_file no longer writes {literal}")
        singles[template] = f"{CONFIG}:{start + at}"
    for player in range(1, PLAYERS + 1):
        for string in strings[:FIRST_CUSTOM_BIND]:
            for suffix in ("btn", "key"):
                found[f"input_player{player}_{suffix}_{string}"] = ("int", None, where)
        for string in strings[FIRST_CUSTOM_BIND:]:
            for suffix in ("stk", "key"):
                found[f"input_player{player}_{suffix}_{string}"] = ("int", None, where)
        for template, line in singles.items():
            found[template.format(n=player)] = ("int", None, line)
    for offset, line in enumerate(body):
        for verb, kind, key in _DIRECT.findall(line):
            if verb == "set":
                literal_bool = '? "true" : "false"' in line
                found.setdefault(key, ("bool" if literal_bool else _CALL_TYPES.get(kind, "string"), None, f"{CONFIG}:{start + offset}"))


# --- places ------------------------------------------------------------------------------------------


def _require(cfg: Found, key: str) -> tuple[str, ...]:
    if key not in cfg:
        raise ScanError(f"{CONFIG}: {key} isn't a key, and a place's mover or condition needs it")
    return (key,)


def _on(cfg: Found, key: str, value: str) -> Condition:
    return Condition(CFG, _require(cfg, key), value)


def _data_folder(platform: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """<storage>/RetroArch when shared storage is writable by path, the app's own external folder when only
    that is, and the private app folder as a fallback. Its launcher passes the first two as extras."""
    switch = _first(platform, "switch (storage_permissions)")
    if switch is None:
        raise ScanError(f"{PLATFORM}: can't find RetroArch's data folder (no switch (storage_permissions))")
    block = "\n".join(platform[switch : switch + 24])
    for token in ("INTERNAL_STORAGE_APPDIR_WRITABLE", "INTERNAL_STORAGE_NOT_WRITABLE", "INTERNAL_STORAGE_WRITABLE", '"RetroArch"'):
        if token not in block:
            raise ScanError(f"{PLATFORM}: the storage switch no longer has {token}")
    moved_by = []
    for extra in ("SDCARD", "EXTERNAL"):
        if _first(platform, f'"{extra}"') is None:
            raise ScanError(f"{PLATFORM}: the launcher extra {extra} is gone")
        moved_by.append(Mover("launcher", name=extra))
    places["data"] = Place(
        "folder",
        purpose="data",
        at=(Alternative("shared", "RetroArch", "path_access"), Alternative("app_external"), Alternative("private", when="fallback")),
        moved_by=tuple(moved_by),
    )
    where[place_item("data")] = f"{PLATFORM}:{switch}"


def _config_file(preferences: list[str], platform: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """RetroArch uses the config file its launcher passes as CONFIGFILE. Its own launcher passes
    getExternalFilesDir(null)/retroarch.cfg (getFilesDir() when that's missing), or a per-core file when the
    private preference global_config_enable is off."""
    external = _first(preferences, "getExternalFilesDir(null)")
    name = _first(preferences, f'"{CFG}"')
    if external is None or name is None or _first(preferences, "getFilesDir()") is None:
        raise ScanError(f"{PREFERENCES}: can't find where {CFG} lives")
    if _first(platform, '"CONFIGFILE"') is None or _first(preferences, '"global_config_enable"') is None:
        raise ScanError(f"{PREFERENCES}: the CONFIGFILE extra or global_config_enable is gone")
    places[CFG] = Place(
        "file",
        format=FMT,
        keys_from="own",
        at=(Alternative("app_external", CFG), Alternative("private", CFG, "fallback")),
        moved_by=(Mover("launcher", name="CONFIGFILE"), Mover("preference", name="global_config_enable")),
    )
    where[place_item(CFG)] = f"{PREFERENCES}:{name}"


def _folders(platform: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """saves, states, system and config under the data folder, and remaps under config, each moved by its own
    key in retroarch.cfg."""
    text = "\n".join(platform)
    seen = set()
    for match in _FOLDER.finditer(text):
        macro, base, path = match.groups()
        if macro not in _FOLDERS:
            continue
        name, purpose, key = _FOLDERS[macro]
        places[name] = Place("folder", purpose=purpose, at=(Alternative(_BASES[base], path),), moved_by=(Mover("key", CFG, _require(cfg, key)),))
        where[place_item(name)] = f"{PLATFORM}:{text.count(chr(10), 0, match.start()) + 1}"
        seen.add(macro)
    for macro, (name, _purpose, _key) in _FOLDERS.items():
        if macro not in seen:
            raise ScanError(f"{PLATFORM}: can't find the {name} folder ({macro})")


def _scoped(name: str, scope: str, keys_from: str, layering: str, alternatives: tuple[Alternative, ...]) -> Place:
    return Place("file", format=FMT, keys_from=keys_from, scope=scope, layering=layering, at=alternatives)


def _overrides(config: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """config_load_override: the core's, the content folder's and the game's .cfg under the config folder, each
    appended over the last, while auto_overrides_enable is on."""
    line, body = _body(config, "config_load_override", CONFIG)
    text = "\n".join(body)
    for token in ("APPLICATION_SPECIAL_DIRECTORY_CONFIG", '".cfg"', "content_dir_name", "game_name"):
        if token not in text:
            raise ScanError(f"{CONFIG}: config_load_override no longer uses {token}")
    on = (_on(cfg, "auto_overrides_enable", "true"),)
    for scope, stem in (("core", "{library_name}"), ("content_folder", "{content_folder}"), ("game", "{game}")):
        name = f"{scope}_override"
        places[name] = _scoped(name, scope, CFG, "stack", (Alternative("config", f"{{library_name}}/{stem}.cfg", "key", if_=on),))
        where[place_item(name)] = f"{CONFIG}:{line}"


def _remaps(config: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """config_load_remap: the same three names with .rmp under the remap folder, only the most specific one
    read, while auto_remaps_enable is on; in a per-controller folder when sorting by controller is on."""
    line, body = _body(config, "config_load_remap", CONFIG)
    text = "\n".join(body)
    for token in ("FILE_PATH_REMAP_EXTENSION", "goto success", "sort_remaps_by_controller"):
        if token not in text:
            raise ScanError(f"{CONFIG}: config_load_remap no longer uses {token}")
    on = _on(cfg, "auto_remaps_enable", "true")
    by_controller = _on(cfg, "input_remap_sort_by_controller_enable", "true")
    for scope, stem in (("core", "{library_name}"), ("content_folder", "{content_folder}"), ("game", "{game}")):
        name = REMAP if scope == "core" else f"{scope}_remap"
        places[name] = _scoped(
            name,
            scope,
            "own" if name == REMAP else REMAP,
            "first",
            (
                Alternative("remaps", f"{{library_name}}/{{controller}}/{stem}.rmp", "key", if_=(on, by_controller)),
                Alternative("remaps", f"{{library_name}}/{stem}.rmp", "key", if_=(on,)),
            ),
        )
        where[place_item(name)] = f"{CONFIG}:{line}"


def _core_options(runloop: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """runloop_init_core_options_path: the game's .opt, else the folder's, both while game_specific_options is on;
    else the core's .opt while global_core_options is off, or the global file beside retroarch.cfg."""
    line, body = _body(runloop, "runloop_init_core_options_path", RUNLOOP)
    text = "\n".join(body)
    for token in ("game_specific_options", "validate_folder_options", "FILE_PATH_CORE_OPTIONS_CONFIG"):
        if token not in text:
            raise ScanError(f"{RUNLOOP}: runloop_init_core_options_path no longer uses {token}")
    if '".opt"' not in "\n".join(_body(runloop, "validate_per_core_options", RUNLOOP)[1]):
        raise ScanError(f"{RUNLOOP}: validate_per_core_options no longer builds .opt files")
    per_game = (_on(cfg, "game_specific_options", "true"),)
    for scope, stem in (("content_folder", "{content_folder}"), ("game", "{game}")):
        name = f"{scope}_options"
        places[name] = _scoped(name, scope, "cores", "first", (Alternative("config", f"{{library_name}}/{stem}.opt", "key", if_=per_game),))
        where[place_item(name)] = f"{RUNLOOP}:{line}"
    places["core_options"] = _scoped(
        "core_options", "core", "cores", "first",
        (Alternative("config", "{library_name}/{library_name}.opt", "key", if_=(_on(cfg, "global_core_options", "false"),)),),
    )
    where[place_item("core_options")] = f"{RUNLOOP}:{line}"
    places["global_options"] = Place(
        "file",
        format=FMT,
        keys_from="cores",
        at=(
            Alternative("app_external", "retroarch-core-options.cfg", "key", if_=(_on(cfg, "global_core_options", "true"),)),
            Alternative("private", "retroarch-core-options.cfg", "fallback"),
        ),
        moved_by=(Mover("key", CFG, _require(cfg, "core_options_path")),),
    )
    where[place_item("global_options")] = f"{RUNLOOP}:{line}"


# --- build, version, input ---------------------------------------------------------------------


def _flavor_block(lines: list[str]) -> list[tuple[int, str]]:
    """The (1-based line, text) of each line inside the FLAVOR block of build.gradle."""
    depth = None
    block = []
    for number, line in enumerate(lines, 1):
        if depth is None:
            if re.match(rf"{FLAVOR}\s*\{{", line.strip()):
                depth = 0
            else:
                continue
        depth += line.count("{") - line.count("}")
        block.append((number, line))
        if depth <= 0:
            break
    if not block:
        raise ScanError(f"{GRADLE}: no {FLAVOR} flavor")
    return block


def _build(manifest: list[str], gradle: list[str]) -> tuple[Build, str]:
    """The manifest's package plus the flavor's suffix, and the flavor's target SDK, or defaultConfig's."""
    package = next(((m.group(1), n) for n, line in enumerate(manifest, 1) if (m := _PACKAGE.search(line))), None)
    if package is None:
        raise ScanError(f"{MANIFEST}: no package")
    flavor = _flavor_block(gradle)
    suffix = next((m.group(1) for _n, line in flavor if (m := _SUFFIX_ID.match(line))), "")
    target = next(((int(m.group(1)), n) for n, line in flavor if (m := _TARGET.match(line))), None)
    if target is None:
        target = next(((int(m.group(1)), n) for n, line in enumerate(gradle, 1) if (m := _TARGET.match(line))), None)
    if target is None:
        raise ScanError(f"{GRADLE}: no targetSdkVersion")
    return Build(package[0] + suffix, FLAVOR, target[0]), f"{MANIFEST}:{package[1]}, {GRADLE}:{target[1]}"


def _version(manifest: list[str]) -> tuple[str, str]:
    for number, line in enumerate(manifest, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{MANIFEST}:{number}"
    raise ScanError(f"{MANIFEST}: no versionName")


def _input(cfg: Found, meta: dict[str, int]) -> tuple[Input, str]:
    """RetroArch maps a pad by its name, from its autoconfig profiles, and has a hotkey-enable button."""
    if "enable_hotkey" not in meta:
        raise ScanError(f"{CONFIG}: no enable_hotkey bind")
    autodetect = "by_name" if "input_autodetect_enable" in cfg else "none"
    return Input(autodetect, "input_enable_hotkey"), f"{CONFIG}:{meta['enable_hotkey']}"
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_retroarch.py -v`
Expected: 25 passed.

- [x] **Step 5: Add the module to `docs/architecture.md`**

In the Modules table, after the `scan/gitcache.py` row, add:

```markdown
| `scan/apps/` | one scanner per app (`retroarch`), registered in `SCANNERS` | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
```

- [x] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [x] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/__init__.py src/reap/scan/apps/retroarch.py tests/test_scan_retroarch.py docs/architecture.md
git commit -m "feat: RetroArch's scanner: its places and their keys"
```

---

### Task 4: Comparing a scan with the stored scan

**Files:**
- Create: `src/reap/scan/compare.py`
- Create: `tests/test_scan_compare.py`
- Modify: `docs/architecture.md` (the Modules table)

**Interfaces:**
- Consumes: `reap.appdata` (Task 1).
- Produces, in `reap.scan.compare`:
  - `Report(app, release, commit, against, settings=0, places=0, problems=[], broken=[], new=[], gone=[],
    changed=[])`, with `.failed -> bool` (any problems or broken) and `.render() -> str`. `against` is
    the stored release, or None when there's no stored scan; `keys` and `places` count the scan
    in that case.
  - `compare(app, release, commit, stored: StoredScan | None, scan: Scan, uses) -> Report`. Every New and
    Changed line ends with the item's `where` from the scan; a Gone line names the stored release.
  - `reproduce(stored: StoredScan, scan: Scan) -> list[str]`: the unified diff between the stored text and
    the text `accept` would write for this scan with the same source. Empty when they match exactly.

- [x] **Step 1: Write the failing tests**

`tests/test_scan_compare.py`:

```python
from reap.appdata import Alternative, Build, Facts, Place, Scan, Key, Source, StoredScan, place_item, key_item
from reap.scan.compare import compare, reproduce

FILE = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.cfg"),))
BUILD = Build("com.example.app", None, 30)


def make_scan(settings, version="1.0", places=None, build=BUILD, where=None):
    places = {"a.cfg": FILE} if places is None else places
    facts = Facts(build, version, places, None, tuple(Key("a.cfg", (key,), kind, default) for key, (kind, default) in settings.items()))
    where = where or {}
    for key in settings:
        where.setdefault(key_item("a.cfg", (key,)), f"Config.cpp:{10 + len(key)}")
    for name in places:
        where.setdefault(place_item(name), "Paths.java:3")
    where.setdefault("build", "build.gradle:9")
    where.setdefault("version", "Manifest.xml:2")
    return Scan(facts, where)


OLD = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")})
STORED = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), OLD.facts)


def test_no_stored_list_reports_counts_not_every_key():
    report = compare("app", "v1", "c1c1c1c1", None, OLD, set())
    assert not report.failed
    assert report.new == []
    assert report.render() == (
        "app v1 (c1c1c1c) against no stored scan\n"
        "  No stored scan yet: 2 keys in 1 place. Accept to store them."
    )


def test_the_same_facts_from_other_lines_are_no_change():
    moved = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, where={key_item("a.cfg", ("speed",)): "Config.cpp:99"})
    report = compare("app", "v2", "c2c2c2c2", STORED, moved, set())
    assert report.render() == "app v2 (c2c2c2c) against the stored scan (v1)\n  No change."


def test_new_gone_and_changed():
    newer = make_scan({"speed": ("int", "2"), "vsync": ("bool", "true")})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.new == ["key a.cfg vsync (Config.cpp:15)"]
    assert report.gone == ["key a.cfg turbo (was in v1)"]
    assert report.changed == ["key a.cfg speed: default 1 -> 2 (Config.cpp:15)"]
    assert not report.failed
    assert "  New (1):\n    key a.cfg vsync (Config.cpp:15)" in report.render()


def test_a_gone_key_that_a_mapping_uses_is_broken():
    newer = make_scan({"speed": ("int", "1")})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, {("a.cfg", ("turbo",))})
    assert report.broken == ["key a.cfg turbo (was in v1): a mapping uses it"]
    assert report.gone == []
    assert report.failed


def test_a_changed_version_or_build_is_reported():
    newer = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, version="1.1", build=Build("com.example.app", None, 33))
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.changed == [
        "build: target_sdk 30 -> 33 (build.gradle:9)",
        "version: 1.0 -> 1.1 (Manifest.xml:2)",
    ]


def test_a_changed_place_names_the_fields():
    moved = Place("file", format="ini", keys_from="own", at=(Alternative("shared", "App/a.cfg", "path_access"), Alternative("app_external", "a.cfg")))
    newer = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, places={"a.cfg": moved})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.changed == [
        'place a.cfg: at [{"base": "app_external", "path": "a.cfg", "when": "always"}] -> '
        '[{"base": "shared", "path": "App/a.cfg", "when": "path_access"}, {"base": "app_external", "path": "a.cfg", "when": "always"}] (Paths.java:3)'
    ]


def test_a_new_place_and_a_gone_place():
    newer = make_scan(
        {"speed": ("int", "1"), "turbo": ("bool", "false")},
        places={"a.cfg": FILE, "saves": Place("folder", purpose="saves", at=(Alternative("app_external", "saves"),))},
    )
    assert compare("app", "v2", "c2c2c2c2", STORED, newer, set()).new == ["place saves (Paths.java:3)"]
    older = StoredScan(STORED.app, STORED.source, newer.facts)
    assert compare("app", "v2", "c2c2c2c2", older, OLD, set()).gone == ["place saves (was in v1)"]


def test_reproduce_is_the_diff_of_what_accept_would_write():
    assert reproduce(STORED, OLD) == []
    changed = make_scan({"speed": ("int", "1"), "turbo": ("int", "false")})
    diff = reproduce(STORED, changed)
    assert any(line.startswith('-    {"file": "a.cfg", "key": ["turbo"], "type": "bool"') for line in diff)
    assert any(line.startswith('+    {"file": "a.cfg", "key": ["turbo"], "type": "int"') for line in diff)
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_compare.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan.compare'`.

- [x] **Step 3: Write the implementation**

`src/reap/scan/compare.py`:

```python
"""Comparing a scan with the stored scan (docs/topics/scanning.md#the-app-scan)."""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from typing import Any

from reap.appdata import Place, Scan, Key, StoredScan, dump_stored, place_item, place_json, key_item, key_json


@dataclass
class Report:
    app: str
    release: str
    commit: str
    against: str | None
    keys: int = 0
    places: int = 0
    problems: list[str] = field(default_factory=list)
    broken: list[str] = field(default_factory=list)
    new: list[str] = field(default_factory=list)
    gone: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return bool(self.problems or self.broken)

    def render(self) -> str:
        against = f"the stored scan ({self.against})" if self.against else "no stored scan"
        lines = [f"{self.app} {self.release} ({self.commit[:7]}) against {against}"]
        for title, items in (
            ("Scanner problem", self.problems),
            ("Broken", self.broken),
            ("New", self.new),
            ("Gone", self.gone),
            ("Changed", self.changed),
        ):
            if items:
                lines.append(f"  {title} ({len(items)}):")
                lines += [f"    {item}" for item in items]
        if len(lines) == 1:
            if self.against is None:
                lines.append(
                    f"  No stored scan yet: {_count(self.keys, 'key')} in {_count(self.places, 'place')}. "
                    "Accept to store them."
                )
            else:
                lines.append("  No change.")
        return "\n".join(lines)


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _at(scan: Scan, item: str) -> str:
    where = scan.where.get(item)
    return f" ({where})" if where else ""


def _key_diff(before: Key, after: Key) -> str:
    old, new = key_json(before), key_json(after)
    return ", ".join(f"{name} {old.get(name)} -> {new.get(name)}" for name in ("type", "default", "values", "label", "secret", "list") if old.get(name) != new.get(name))


def _place_diff(before: Place, after: Place) -> str:
    old, new = place_json(before), place_json(after)
    fields = ("kind", "purpose", "format", "keys_from", "scope", "layering", "at", "moved_by", "marker", "at_volume_root")
    return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))


def compare(app: str, release: str, commit: str, stored: StoredScan | None, scan: Scan, uses: set[tuple[str, tuple[str, ...]]]) -> Report:
    """What changed between the stored scan and a new scan. A gone key that a mapping uses is Broken."""
    if stored is None:
        return Report(app, release, commit, None, keys=len(scan.facts.keys), places=len(scan.facts.places))
    report = Report(app, release, commit, stored.source.release)
    was = f"(was in {stored.source.release})"
    old = {(s.file, s.key): s for s in stored.facts.keys}
    new = {(s.file, s.key): s for s in scan.facts.keys}
    for file, key in sorted(new.keys() - old.keys()):
        report.new.append(f"{key_item(file, key)}{_at(scan, key_item(file, key))}")
    for file, key in sorted(old.keys() - new.keys()):
        line = f"{key_item(file, key)} {was}"
        if (file, key) in uses:
            report.broken.append(f"{line}: a mapping uses it")
        else:
            report.gone.append(line)
    for file, key in sorted(old.keys() & new.keys()):
        diff = _key_diff(old[file, key], new[file, key])
        if diff:
            report.changed.append(f"{key_item(file, key)}: {diff}{_at(scan, key_item(file, key))}")
    old_places, new_places = stored.facts.places, scan.facts.places
    for name in sorted(new_places.keys() - old_places.keys()):
        report.new.append(f"{place_item(name)}{_at(scan, place_item(name))}")
    for name in sorted(old_places.keys() - new_places.keys()):
        report.gone.append(f"{place_item(name)} {was}")
    for name in sorted(old_places.keys() & new_places.keys()):
        diff = _place_diff(old_places[name], new_places[name])
        if diff:
            report.changed.append(f"{place_item(name)}: {diff}{_at(scan, place_item(name))}")
    if stored.facts.build != scan.facts.build:
        fields = ", ".join(
            f"{name} {getattr(stored.facts.build, name)} -> {getattr(scan.facts.build, name)}"
            for name in ("package", "flavor", "target_sdk")
            if getattr(stored.facts.build, name) != getattr(scan.facts.build, name)
        )
        report.changed.append(f"build: {fields}{_at(scan, 'build')}")
    if stored.facts.version != scan.facts.version:
        report.changed.append(f"version: {stored.facts.version} -> {scan.facts.version}{_at(scan, 'version')}")
    if stored.facts.input != scan.facts.input:
        report.changed.append(f"input: {stored.facts.input} -> {scan.facts.input}{_at(scan, 'input')}")
    return report


def reproduce(stored: StoredScan, scan: Scan) -> list[str]:
    """How the text `accept` would write for this scan differs from the stored scan, as a unified diff. Empty
    when a scan of the reviewed commit reproduces the stored scan exactly."""
    before = dump_stored(stored).splitlines()
    after = dump_stored(StoredScan(stored.app, stored.source, scan.facts)).splitlines()
    return list(difflib.unified_diff(before, after, "stored", "scanned", n=0, lineterm=""))
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_compare.py -v`
Expected: 8 passed.

- [x] **Step 5: Add the module to `docs/architecture.md`**

In the Modules table, after the `scan/apps/` row, add:

```markdown
| `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report | [scanning.md](topics/scanning.md#the-app-scan) |
```

- [x] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [x] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/compare.py tests/test_scan_compare.py docs/architecture.md
git commit -m "feat: compare a scan with the stored scan"
```

---

### Task 5: The `reap-scan apps` command line

**Files:**
- Create: `src/reap/scan/cli.py`
- Create: `src/reap/scan/__main__.py`
- Create: `tests/test_scan_cli.py`
- Modify: `pyproject.toml` (the `reap-scan` script)
- Modify: `docs/architecture.md` (the Modules table)

**Interfaces:**
- Consumes:
  - from Task 1: `reap.appdata` (`load_stored`, `load_mapping`, `save_stored`, `save_reviewed`,
    `StoredScan`, `Source`, `Reviewed`, `data_dir`);
  - from Task 2: `GitCache`, `tag_release`;
  - from Task 3: `SCANNERS`;
  - from Task 4: `Report`, `compare`, `reproduce`.
- Produces:
  - `reap.scan.cli.main(argv=None, *, out=None, err=None, cache=None, scanners=None, data=None) -> int`.
    `cache` is any object with `tags`, `fetch` and `read` like `GitCache`'s; `scanners` replaces
    `SCANNERS`; and `data` is the folder holding `apps/`, for tests. Without `data`, reap-scan writes into
    the source checkout at or above the current folder (or `--repo`), never into an installed package.
  - `python -m reap.scan`, and the console script `reap-scan`.

- [x] **Step 1: Write the failing tests**

`tests/test_scan_cli.py`:

```python
import io
import types

from reap.appdata import Alternative, Build, Facts, Place, Reviewed, Scan, Key, load_mapping, load_stored, place_item, key_item
from reap.errors import ScanError
from reap.scan.cli import main
from reap.scan.release import highest_tag

URL = "https://example.invalid/app.git"


def scan_settings_txt(read):
    keys, where = [], {}
    for number, line in enumerate(read("settings.txt").splitlines(), 1):
        key, kind = line.split("=")
        keys.append(Key("app.cfg", (key,), kind))
        where[key_item("app.cfg", (key,))] = f"settings.txt:{number}"
    if not keys:
        raise ScanError("settings.txt: no keys found")
    places = {"app.cfg": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.cfg"),))}
    where[place_item("app.cfg")] = "Paths.java:1"
    where.update({"build": "build.gradle:1", "version": "VERSION:1"})
    return Scan(Facts(Build("com.example.app", None, 30), read("VERSION").strip(), places, None, tuple(keys)), where)


FAKE = types.SimpleNamespace(SOURCE=URL, newest=lambda cache: highest_tag(cache, URL, r"v(\d+)"), scan=scan_settings_txt)
V1 = {"settings.txt": "speed=int\nturbo=bool\n", "VERSION": "1.0\n"}
V2 = {"settings.txt": "speed=int\nvsync=bool\n", "VERSION": "2.0\n"}


class FakeCache:
    """Each tag's commit is "commit-<tag>"; `releases` maps a tag to its files."""

    def __init__(self, releases):
        self.releases = releases

    def tags(self, url):
        return {tag: f"commit-{tag}" for tag in self.releases}

    def fetch(self, url, ref):
        return f"commit-{ref.removeprefix('refs/tags/')}"

    def read(self, url, commit, path):
        return self.releases[commit.removeprefix("commit-")].get(path)


def run(tmp_path, cache, *argv):
    out, err = io.StringIO(), io.StringIO()
    code = main(
        ["--workspace", str(tmp_path), *argv], out=out, err=err, cache=cache, scanners={"app": FAKE}, data=tmp_path / "data"
    )
    return code, out.getvalue(), err.getvalue()


def apps_dir(tmp_path):
    return tmp_path / "data" / "apps"


def test_scan_with_no_stored_list_asks_for_accept(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan")
    assert code == 0
    assert "app v1 (commit-) against no stored scan" in out
    assert "No stored scan yet: 2 keys in 1 place. Accept to store them." in out


def test_accept_stores_the_list_and_reviewed(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    assert code == 0
    assert "app: accepted v1 (commit-): 2 keys in 1 place" in out
    stored = load_stored(apps_dir(tmp_path), "app")
    assert (stored.source.release, stored.source.commit, stored.facts.version) == ("v1", "commit-v1", "1.0")
    assert load_mapping(apps_dir(tmp_path), "app").reviewed == Reviewed("v1", "commit-v1", "1.0")


def test_scan_after_accept_reports_no_change(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app")
    assert code == 0
    assert out.endswith("No change.\n")


def test_a_new_release_reports_new_and_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan")
    assert code == 0
    assert "  New (1):\n    key app.cfg vsync (settings.txt:2)" in out
    assert "  Gone (1):\n    key app.cfg turbo (was in v1)" in out
    assert "version: 1.0 -> 2.0 (VERSION:1)" in out


def test_accept_refuses_while_a_used_key_is_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    mapping = apps_dir(tmp_path) / "app.yaml"
    mapping.write_text(
        mapping.read_text(encoding="utf-8").replace(
            "settings: {}", "settings:\n  hotkeys.menu: {route: file, file: app.cfg, key: [turbo]}"
        ),
        encoding="utf-8",
    )
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "accept", "app")
    assert code == 1
    assert "Broken (1):" in out
    assert "app: not accepted while anything is Broken" in out
    assert load_stored(apps_dir(tmp_path), "app").source.release == "v1"


def test_a_missing_file_is_a_scanner_problem_not_everything_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": {"VERSION": "2.0\n"}}), "apps", "scan")
    assert code == 1
    assert "Scanner problem (1):" in out
    assert "settings.txt isn't in" in out
    assert "Gone" not in out


def test_a_value_outside_the_schema_is_a_scanner_problem(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": {**V1, "settings.txt": "speed=integer\n"}}), "apps", "scan")
    assert code == 1
    assert "Scanner problem (1):" in out
    assert "type must be one of" in out


def test_reviewed_scan_reproduces(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 0
    assert "app v1: reproduces the stored scan" in out


def test_reviewed_scan_that_differs_fails(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    changed = {"v1": {**V1, "settings.txt": "speed=int\nturbo=int\n"}}
    code, out, _err = run(tmp_path, FakeCache(changed), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "doesn't reproduce the stored scan" in out
    assert '-    {"file": "app.cfg", "key": ["turbo"], "type": "bool"}' in out


def test_a_moved_tag_is_reported(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")

    class MovedTag(FakeCache):
        def tags(self, url):
            return {"v1": "commit-elsewhere"}

    code, out, _err = run(tmp_path, MovedTag({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "tag v1 now points at commit-, not the reviewed commit-" in out


def test_outside_a_source_checkout_is_an_error(tmp_path):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--repo", str(tmp_path), "apps", "scan"], out=out, err=err, cache=FakeCache({"v1": V1}), scanners={"app": FAKE})
    assert code == 1
    assert "no reap source checkout" in err.getvalue()


def test_an_unknown_app_is_an_error(tmp_path):
    code, _out, err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "nope")
    assert code == 1
    assert "reap-scan: error: unknown app nope; scanners exist for: app" in err
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_cli.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan.cli'`.

- [x] **Step 3: Write the implementation**

`src/reap/scan/cli.py`:

```python
"""reap-scan, the maintainer command (docs/topics/scanning.md#running-it)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Callable, NoReturn, TextIO

from reap import appdata
from reap.errors import ReapError, ScanError
from reap.scan.apps import SCANNERS
from reap.scan.compare import Report, compare, reproduce
from reap.scan.gitcache import GitCache
from reap.scan.release import tag_release
from reap.workspace import Workspace

_SHOWN = 40  # diff lines shown when a reviewed scan doesn't reproduce its stored scan


class _Parser(argparse.ArgumentParser):
    """A usage error exits 1, like every other failure."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(1, f"reap-scan: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="reap-scan", description="Keep reap's facts about apps current. For maintainers.")
    parser.add_argument("--workspace", type=Path, default=None, help="where var/sources/ is kept (default: current directory)")
    parser.add_argument("--repo", type=Path, default=None, help="the reap source checkout to write into (default: found from the current folder)")
    parts = parser.add_subparsers(dest="part", metavar="PART")
    apps = parts.add_parser("apps", help="scan apps' source")
    actions = apps.add_subparsers(dest="action", metavar="ACTION")
    scan = actions.add_parser("scan", help="scan the newest release of each app, or the reviewed commit")
    scan.add_argument("apps", nargs="*", metavar="APP", help="apps to scan (default: every app with a scanner)")
    scan.add_argument("--reviewed", action="store_true", help="scan the reviewed commit, which must reproduce the stored scan")
    accept = actions.add_parser("accept", help="store the newest scan and record it as reviewed")
    accept.add_argument("app", metavar="APP")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    out: TextIO | None = None,
    err: TextIO | None = None,
    cache: Any = None,
    scanners: dict[str, Any] | None = None,
    data: Path | None = None,
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.part != "apps" or args.action is None:
        parser.print_help(out)
        return 1
    scanners = SCANNERS if scanners is None else scanners
    workspace = Workspace((args.workspace or Path.cwd()).resolve())
    cache = cache or GitCache(workspace.var / "sources")
    try:
        apps_dir = (Path(data) if data else _checkout_data(args.repo or Path.cwd())) / "apps"
        if args.action == "accept":
            return _accept(args.app, scanners, cache, apps_dir, out)
        return _scan(args.apps or sorted(scanners), args.reviewed, scanners, cache, apps_dir, out)
    except ReapError as exc:
        print(f"reap-scan: error: {exc}", file=err)
        return 1


def _checkout_data(start: Path) -> Path:
    """src/reap/data in the reap source checkout at or above `start`. reap-scan writes into the repository,
    never into an installed package."""
    for folder in [start.resolve(), *start.resolve().parents]:
        pyproject = folder / "pyproject.toml"
        if pyproject.is_file() and 'name = "reap"' in pyproject.read_text(encoding="utf-8") and (folder / "src" / "reap" / "data").is_dir():
            return folder / "src" / "reap" / "data"
    raise ScanError(f"no reap source checkout at or above {start}; run reap-scan in one, or pass --repo")


def _scanner(scanners: dict[str, Any], name: str) -> Any:
    if name not in scanners:
        raise ScanError(f"unknown app {name}; scanners exist for: {', '.join(sorted(scanners))}")
    return scanners[name]


def _reader(cache: Any, url: str, commit: str) -> Callable[[str], str]:
    read_already: dict[str, str] = {}

    def read(path: str) -> str:
        if path not in read_already:
            text = cache.read(url, commit, path)
            if text is None:
                raise ScanError(f"{path} isn't in {url} at {commit[:7]}")
            read_already[path] = text
        return read_already[path]

    return read


def _run_scanner(name: str, scanner: Any, cache: Any, commit: str) -> appdata.Scan:
    """The scanner's result. A value outside the schema is the scanner's bug, so it's reported as a scanner problem."""
    try:
        return scanner.scan(_reader(cache, scanner.SOURCE, commit))
    except ValueError as exc:
        raise ScanError(f"{name}'s scanner built a value outside the schema: {exc}") from exc


def _scan(names: list[str], reviewed: bool, scanners: dict[str, Any], cache: Any, apps_dir: Path, out: TextIO) -> int:
    failed = False
    for name in names:
        scanner = _scanner(scanners, name)
        stored = appdata.load_stored(apps_dir, name)
        mapping = appdata.load_mapping(apps_dir, name)
        if reviewed:
            failed |= _scan_reviewed(name, scanner, cache, stored, mapping, out)
            continue
        try:
            release = scanner.newest(cache)
            commit = cache.fetch(scanner.SOURCE, release.ref)
        except ScanError as exc:
            print(f"{name}: couldn't fetch its source: {exc}", file=out)
            failed = True
            continue
        try:
            scan = _run_scanner(name, scanner, cache, commit)
        except ScanError as exc:
            report = Report(name, release.name, commit, stored.source.release if stored else None)
            report.problems.append(str(exc))
        else:
            report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set())
        print(report.render(), file=out)
        failed |= report.failed
    return 1 if failed else 0


def _scan_reviewed(name: str, scanner: Any, cache: Any, stored: Any, mapping: Any, out: TextIO) -> bool:
    """True when the reviewed commit's scan doesn't reproduce the stored scan, or can't be made."""
    if stored is None or mapping is None or mapping.reviewed is None:
        print(f"{name}: nothing reviewed yet; run `reap-scan apps accept {name}` first", file=out)
        return True
    if stored.source.commit != mapping.reviewed.commit:
        print(f"{name}: the stored scan is from {stored.source.commit[:7]}, but the mapping reviewed {mapping.reviewed.commit[:7]}", file=out)
        return True
    release = tag_release(cache, scanner.SOURCE, mapping.reviewed.release)
    if release.commit != mapping.reviewed.commit:
        print(f"{name}: tag {release.name} now points at {release.commit[:7]}, not the reviewed {mapping.reviewed.commit[:7]}", file=out)
        return True
    commit = cache.fetch(scanner.SOURCE, release.ref)
    diff = reproduce(stored, _run_scanner(name, scanner, cache, commit))
    if not diff:
        print(f"{name} {release.name}: reproduces the stored scan", file=out)
        return False
    print(f"{name} {release.name}: the scan doesn't reproduce the stored scan, so the scanner has changed:", file=out)
    for line in diff[:_SHOWN]:
        print(f"  {line}", file=out)
    if len(diff) > _SHOWN:
        print(f"  ... and {len(diff) - _SHOWN} more lines", file=out)
    return True


def _accept(name: str, scanners: dict[str, Any], cache: Any, apps_dir: Path, out: TextIO) -> int:
    scanner = _scanner(scanners, name)
    stored = appdata.load_stored(apps_dir, name)
    mapping = appdata.load_mapping(apps_dir, name)
    release = scanner.newest(cache)
    commit = cache.fetch(scanner.SOURCE, release.ref)
    scan = _run_scanner(name, scanner, cache, commit)
    report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set())
    if report.failed:
        print(report.render(), file=out)
        print(f"{name}: not accepted while anything is Broken", file=out)
        return 1
    appdata.save_stored(apps_dir, appdata.StoredScan(name, appdata.Source(scanner.SOURCE, release.name, commit), scan.facts))
    appdata.save_reviewed(apps_dir, name, appdata.Reviewed(release.name, commit, scan.facts.version))
    places = len(scan.facts.places)
    print(f"{name}: accepted {release.name} ({commit[:7]}): {len(scan.facts.keys)} keys in {places} place{'' if places == 1 else 's'}", file=out)
    return 0
```

`src/reap/scan/__main__.py`:

```python
"""`python -m reap.scan`, which calls reap.scan.cli."""

from reap.scan.cli import main

raise SystemExit(main())
```

In `pyproject.toml`, under `[project.scripts]`, add a line after `reap = "reap.cli:main"`:

```toml
reap-scan = "reap.scan.cli:main"
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_cli.py -v`
Expected: 12 passed.

- [x] **Step 5: Check the entry points**

Run: `uv run python -m reap.scan --help`
Expected: usage for `reap-scan` with the part `apps`, exit 0.

Run: `uv sync && uv run reap-scan apps --help`
Expected: usage listing `scan` and `accept`, exit 0.

- [x] **Step 6: Add the modules to `docs/architecture.md`**

In the Modules table, after the `scan/compare.py` row, add:

```markdown
| `scan/cli.py`, `scan/__main__.py` | `reap-scan apps scan` and `accept`, and `python -m reap.scan` | [scanning.md](topics/scanning.md#running-it) |
```

- [x] **Step 7: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [x] **Step 8: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/cli.py src/reap/scan/__main__.py tests/test_scan_cli.py pyproject.toml docs/architecture.md
git commit -m "feat: reap-scan apps scan and accept"
```

---

### Task 6: Store RetroArch's list

This is the scanner's first real run. It fetches RetroArch's source from GitHub, so it needs the network.

**Files:**
- Create (generated by `accept`): `src/reap/data/apps/retroarch.scan.json`
- Create (generated by `accept`): `src/reap/data/apps/retroarch.yaml`
- Modify: `docs/architecture.md` (the Modules table)
- Modify: the implementer's task file, for the comparison with the earlier facts

**Interfaces:**
- Consumes: everything from Tasks 1–5.
- Produces: RetroArch's stored scan and mapping, which impl-07 (raw-key validation) and phase 3 (the
  mapping lines) build on.

- [x] **Step 1: Scan RetroArch**

Run: `uv run python -m reap.scan apps scan retroarch`
Expected, for v1.22.2:

```text
retroarch v1.22.2 (69a4f0e) against no stored scan
  No stored scan yet: 4273 keys in 17 places. Accept to store them.
```

*(The run found 5541 keys; see Run outcome. The label keys below were real.)*

That adds up as:

- `retroarch.cfg`, 3,450 keys: 793 `SETTING_*` keys; 36 binds × 16 players × 4 forms; 58 hotkeys ×
  4 forms; (5 per-player + 2 per-port families) × 16; 9 keys read or written by name;
- `core_remap`, 823 keys: 16 players × (16 digital × 2 + 8 analog × 2 + 3) + 7 turbo keys;
- 17 places: `data`, `retroarch.cfg`, `saves`, `states`, `bios`, `config`, `remaps`; the core, content-folder
  and game places for overrides, remaps and core options; and `global_options`.

The plan's code gave exactly that in the dry run of this revision against v1.22.2 (recorded in
`tasks/2026-10-13-app-configuration.md`). If RetroArch has tagged a newer release since, the release and the
numbers differ: record what you got in the task file.

A failure here is a scanner problem with the real source. Fix the scanner and its test on a made-up tree
in the new shape, then rerun. If one round of fixing doesn't settle it, stop and report what's unknown.

- [x] **Step 2: Compare with the earlier facts**

The earlier project recorded 4,352 RetroArch keys, in
`retro-emulation-scripts/discovered/apps/retroarch.json`, a file the user named for this purpose. Compare
the two lists by key family with a short script in your scratch folder, not in the repo:

- group `input_player<N>_*` keys by suffix;
- group hotkey keys by form;
- group `*_p<N>` keys by name;
- put everything else in one group.

Then write in the task file how many keys each group has on each side, and why each group differs. These
are the expected differences, to check rather than assume:

Only in the earlier data, 1,268 keys:

- **`_btn_label` and `_axis_label` keys:** 1,152 for players and 116 for hotkeys. Check whether
  `configuration.c` reads or writes any `*_label` key for `retroarch.cfg`.

Attributed to `retroarch.cfg` in the earlier data, but now under `core_remap`: `input_player<N>_btn_*` and
`input_player<N>_stk_*`, 384 of them. The scan has them under the remap place, with the `_key_` forms and
the per-player device, d-pad mode and port keys the earlier data lacked.

Only in the scan's `retroarch.cfg`, 750 keys:

- **The keyboard bind keys:** `input_player<N>_<base>` with no suffix (576) and `input_<base>` for the
  hotkeys (58). `input_config_save_keybinds_user` writes them.
- **The per-player keys:** `input_player<N>_joypad_index` and four more suffixes, 80 keys. And two
  per-port families, `input_device_p<N>` and `network_remote_enable_user_p<N>`, 32 keys.
- **Four keys written by name in `video_driver_save_settings`:** `current_resolution_id`,
  `flicker_filter_index`, `gamma_correction` and `soft_filter_index`.

That's 4,352 − 1,268 − 384 + 750 = 3,450 for `retroarch.cfg`. The first version of this plan found exactly
these differences against v1.22.2. Every other earlier key is in the scan.

If a group differs in a way that shows the scanner missing real `retroarch.cfg` keys, fix the scanner
before accepting.

- [x] **Step 3: Accept**

Run: `uv run python -m reap.scan apps accept retroarch`
Expected: `retroarch: accepted v1.22.2 (69a4f0e): 4273 keys in 17 places`. *(Got 5541; see Run outcome.)*
`src/reap/data/apps/retroarch.scan.json` and `retroarch.yaml` now exist. The mapping holds the `reviewed`
line and `settings: {}`. Its routes are phase 3's work, with the user.

Check the stored scan by eye against `scanning.md`'s example: `places` has the 17 places with `purpose` on
the five folders that have one *(four, in the run)*, `core_remap` has `keys_from: own` and the other two remaps `keys_from: core_remap`,
and the 12 keys ending in `_password`, `_token`, `_stream_key` or `_username` carry `"secret": true`
(`cheevos_password` to `youtube_stream_key`; `netplay_show_passworded` doesn't).

- [x] **Step 4: Check that the scan is deterministic**

Run: `uv run python -m reap.scan apps scan retroarch --reviewed`
Expected: `retroarch v1.22.2: reproduces the stored scan`.

Run: `uv run python -m reap.scan apps scan retroarch`
Expected: the report ends with `No change.`

- [x] **Step 5: Add the data files to `docs/architecture.md`**

In the Modules table, after the `data/defaults.yaml` row, add:

```markdown
| `data/apps/<app>.scan.json`, `data/apps/<app>.yaml` | each app's stored scan (generated by `reap-scan apps accept`) and its mapping | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
```

- [x] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass. The data files don't change any test, because nothing reads them yet.

- [x] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/data/apps/retroarch.scan.json src/reap/data/apps/retroarch.yaml docs/architecture.md
git commit -m "feat: RetroArch's stored scan, from v1.22.2"
```

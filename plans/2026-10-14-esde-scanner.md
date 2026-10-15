# ES-DE Scanner Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task, on branch `esde-scanner` created from `main` in a worktree (superpowers:using-git-worktrees), with a
> read-only pre-flight subagent applying the plan's code in a scratch copy before Task 1, as impl-05 was run
> (`tasks/2026-10-14-impl-05-run.md`). Steps use checkbox (`- [ ]`) syntax for tracking.
>
> - **Tasks 1 and 3 need the network:** Task 1 re-accepts RetroArch after the schema bump, and Task 3 scans
>   ES-DE's source from GitLab. A subagent can run both; they aren't device steps.
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` that isn't committed on the
>   branch to the main checkout, then ask the user before removing it.

**Decided:** 2026-10-14, from `plans/2026-10-14-esde-scanner-design.md` (the user: "do the updates"), after
the research in `tasks/2026-10-14-esde-research.md` (ES-DE v3.5.0, commit `50e4b60`) and the device check on the
Thor and the Nova recorded in `tasks/2026-10-14-esde-scanner.md`. The user's later word: reap will take
copy-library as a dependency to reuse its systems and layouts, so this plan copies no system→folder table into
reap's data; a later plan adds the dependency.

**Goal:** Store ES-DE's facts: its keys, its places and the systems it launches, read by a deterministic
scanner from its source, after widening the stored scan's schema to the shapes ES-DE needs (`format` 2).

**Architecture:**
- **`reap.appdata` (layer 1), schema `format` 2:** two XML formats of ES-DE's own (`es_settings_xml`,
  `es_gamelist_xml`); a `system` scope with the placeholder `{system}`; a `systems` field, the systems a
  frontend launches (folder, commands with label, emulator, packages, core); a key's `saved: false` for a key
  the app reads but never writes back, and `values_from: systems` for an enum whose values are a system's
  labels; `kept: grant` for a pick the system's URI-grant table holds; `by_guid` for pads matched by SDL
  GUID; `at_volume_root` removed (the device check showed ES-DE's picker takes any folder, and no app needs
  it). `reap.scan.compare` reports systems New, Gone and Changed. RetroArch's stored scan is re-accepted in
  the same change, as `scanning.md` requires of a `format` bump.
- **`reap.scan.apps.esde` (layer 3):** a pure function from named files to a `Scan`. It reads
  `Settings.cpp` under the `#if`s an Android build takes, `main.cpp` and `ANDROID.md` for the two first-run
  picks (the configurator is closed code; the doc's phrases are checked as tokens, so a reworded doc is a
  scanner problem), the gamelist parser for the per-system emulator key, and `es_systems.xml` with
  `es_find_rules.xml` for the systems. Tested on a made-up tree.
- **ES-DE's stored scan and mapping,** from the real source, with the comparison against the earlier project's
  211 keys explained in the task file.

**Tech Stack:** Python ≥3.11, PyYAML, `xml.etree.ElementTree` (stdlib), the `git` executable (maintainers
only), pytest.

**Spec:**
- `docs/spec.md` feature 13;
- the mechanism: `docs/topics/scanning.md` ("The stored scan", "Places", "Building or fixing a scanner");
- what the facts serve: `docs/topics/settings.md` (folders, ES-DE's ROM layout) and `docs/topics/writing.md`
  ("Places", "ES-DE and RetroArch's cores");
- the decisions: `plans/2026-10-14-esde-scanner-design.md`; `plans/2026-10-13-app-configuration.md`, phase 3.

**Prerequisite:** `main` at or after `a8ba628` (impl-05 merged: `reap.appdata`, `reap.scan`, RetroArch's
stored scan at `format` 1; suite 490 passed, 2 skipped).

**Not in this plan:**
- PPSSPP's and melonDS's scanners (the next two phase-3 tasks; the schema may move again for them);
- the copy-library dependency and ES-DE's per-system emulator route (impl-07's mapping schema, impl-09);
- `accept APP --reviewed` (parked by impl-05's final review; not needed while every stored app is at its
  newest release);
- ES-DE's custom systems (open until the gate), its themes folder (`Android/data/<pkg>/files/themes` on the
  Thor; unconfirmed in source) and `es_input.xml` (per-pad configs reap doesn't write).

## Global Constraints

- **Docs first** (project CLAUDE.md): every schema change lands in `docs/topics/scanning.md` in the same
  commit as `reap.appdata`; every task keeps `docs/architecture.md` true for the code it adds.
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`): `reap.appdata` is
  layer 1 (imports only `reap.errors` and PyYAML); `reap.scan` is layer 3 (imports only layers 0–2); no unit
  imports `reap.scan`.
- **Closed schema:** every vocabulary lives once, as a tuple in `reap.appdata`, and a dataclass refuses any
  other value in `__post_init__`. The new values are exactly: formats `es_settings_xml`, `es_gamelist_xml`;
  scope `system` (placeholder `{system}`); kept `grant`; autodetect `by_guid`; `VALUES_FROM = ("systems",)`.
  `at_volume_root` is removed everywhere.
- **`format` 2:** the top level is, in order, `format`, `app`, `build`, `source`, `version`, `places`,
  `input`, `systems`, `keys`. `systems` is `null` or an object with one system per line, sorted by name.
  A key's fields are, in order, `file`, `key`, `type`, `default`, `values`, `values_from`, `label`, `secret`,
  `saved`, `list`, with `saved` written only when `false` and `secret` only when `true`. A stored scan in
  format 1 is refused with the message to accept the app again, and `accept` replaces it.
- **Every `format` bump re-accepts every stored app in the same change** (`scanning.md`, phase 3): Task 1
  re-accepts RetroArch and commits the regenerated file; `reap-scan apps scan retroarch --reviewed` then
  reproduces it.
- **Determinism:** the same commit gives byte-identical stored-scan text; lines end in LF on every OS.
- **No line numbers in the stored scan;** `where` is for the report only, with an entry for `build`,
  `version`, `input`, every place, every key and every system.
- **No network in tests.** The scanner's tests run on a made-up tree; CLI and compare tests use fakes.
- **The earlier project's file** `retro-emulation-scripts/discovered/apps/esde.json` and copy-library's
  `retro-emulation-library-copy/layouts/esde.json` are read only through summarising scripts run with
  `python -I` from a directory outside those repositories, passing the paths as arguments; facts only, nothing
  copied into reap's data (memory `reference-projects-not-patterns`).
- **Python:** run the whole suite on both supported versions: `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`.
- **Git:** work on branch `esde-scanner`, not `main`. Each implementer subagent (Opus) commits its own work on
  that branch without asking. The user's standing words for this repo: "sub agents should commit on their own
  in this repo and don't prompt me". Quote them in each implementer's brief. Merging into `main`, pushing, or
  opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **A `#if` in `Settings.cpp` naming a macro the scanner doesn't know.** It must be a scanner problem, not a
   key silently kept or dropped. Test in Task 2, `test_an_unknown_macro_is_a_scanner_problem`.
2. **A command whose `%EMULATOR_X%` has no find rule.** A scanner problem naming the system and the rule file,
   not a system stored with no packages. Test in Task 2, `test_an_emulator_without_a_find_rule_is_a_scanner_problem`.
3. **A reworded `ANDROID.md`.** The two picks' facts come from the doc's phrases; a missing phrase is a scanner
   problem naming the file. Test in Task 2, `test_a_reworded_doc_is_a_scanner_problem`.
4. **A format-1 stored scan after the bump.** Loading refuses it with "accept the app again", and `accept`
   replaces it. Tests in Task 1, `test_another_format_version_is_refused` (kept) and the RetroArch re-accept in
   Step 9; `tests/test_scan_cli.py::test_accept_again_replaces_a_stored_scan_in_another_format` (exists; it now flips 2 to 1).
5. **A key the app never saves.** It is stored with `saved: false`, so writing.md's warning can fire; a key the
   app saves carries no `saved` field. Tests in Task 1, `test_saved_is_written_only_when_false`, and Task 2,
   `test_keys_the_app_never_saves_are_marked`.

---


## Run outcome (2026-10-15)

Run as the header says on 2026-10-14/15 (`tasks/2026-10-14-esde-scanner-run.md`): branch `esde-scanner` from `a8ba628`,
7 commits `70bc363..09dabb0`, suite 532 passed, 2 skipped on 3.13 and 3.11. ES-DE v3.5.0 (`50e4b60`) stored: 204 keys,
6 places, 195 systems, exactly as Task 3 expected. Merge pending the user's word. **The text below corrects this plan
where the run found it wrong; the committed code is the reference where they differ.**

- **Task 1, Step 1:** `test_another_format_version_is_refused` also needs `match="format 1.*accept"` (the message
  reads "format 1, not 2").
- **Task 1, Files and Step 11:** `tests/test_scan_cli.py` (edited in Step 1) and `docs/architecture.md` belong in the
  commit; each task also commits its own task file (`tasks/2026-10-14-esde-scanner-task-<N>-*.md`).
- **Task 1, Step 6:** item 12's "### Systems" goes at the end of "Places", before "### `<app>.yaml`: the mapping";
  item 13's system line follows the place line; two more phrases gain the system case ("once per system";
  "one per core, folder, game or system"); the bold label "Files per core, folder or game." too.
- **Task 1, Step 7:** the "Moved privately," bullet is replaced through "folders reap knows about:" (the new text
  carries that sentence).
- **Task 2, the scanner (code as committed in `107e5b2`, `c2fc67f`, `09dabb0` differs from the block above):**
  `_systems` skips only a command whose text starts with `PLACEHOLDER` and makes any other unlabelled command a
  ScanError; the `settingsSkipSaving.cbegin()` token is also required inside `saveMap`'s body (the made-up
  `saveMap` has the skip check); a command whose find rule has no `androidpackage` entry is a ScanError; the ROMs
  location sentence "located in the root of you device's internal storage" (typo kept) is a checked phrase; the
  gamelist writer token is `doc.prepend_child("alternativeEmulator")`. Five tests were added for these: Step 4
  expects 33 passed, Step 6 Task 1's count + 33.
- **Task 3, Step 5:** also fixed in the run: scanning.md's enum row ("one of `values`, or of the labels
  `values_from` names"), "every system it lists" (placeholder-only systems are stored with no commands), the
  command shape (a command names an emulator "if it names one"), "Android's grant table" for "the system's grant
  table" (and `system's grant` in `tests/test_docs_terms.py`'s DROPPED); writing.md's `kept: grant` bullet states
  the marker fallback and how two grants of one app are told apart (by marker); writing.md's format-handler list
  names `es_settings_xml` and `es_gamelist_xml`; spec.md's Status, Term "Stored scan" and feature 13 mention
  ES-DE and systems; devices.md check 15's cell covers the grant-kept fallback.
- **For the user:** devices.md's two new result rows carry the real SD-card volume IDs the brief gave
  (`75D7-DC5F`, `6AA3-1574`); check 1 asks for records "without serials". What reap does with a stale grant after
  a re-pick is left to the ES-DE route (impl-09), as is whether one folder may serve both picks.

---
### Task 1: Schema `format` 2, and RetroArch re-accepted

**Files:**
- Modify: `src/reap/appdata.py` (vocabularies, `Place`, `Key`, new `Command` and `System`, `Facts`, the JSON
  forms, `dump_stored`, `load_stored`)
- Modify: `src/reap/scan/compare.py` (`Report.systems`, the diff fields, the systems comparison)
- Modify: `tests/test_appdata.py`, `tests/test_scan_compare.py`
- Modify: `docs/topics/scanning.md`, `docs/topics/writing.md`
- Regenerate (by `accept`, network): `src/reap/data/apps/retroarch.scan.json`

**Interfaces:**
- Produces, in `reap.appdata`:
  - `FORMAT = 2`; `FORMATS` gains `"es_settings_xml"`, `"es_gamelist_xml"`; `KEPT` gains `"grant"`; `SCOPES`
    gains `"system"` with `_PLACEHOLDERS["system"] = ("{system}",)`; `AUTODETECT` gains `"by_guid"`;
    `VALUES_FROM = ("systems",)`
  - `Place` loses `at_volume_root`
  - `Key(file, key, type, default=None, values=None, values_from=None, label=None, secret=False, saved=True,
    list_=None)`: an `enum` has exactly one of `values` and `values_from`
  - `Command(label, emulator=None, packages=(), core=None)` and `System(folder, commands=())`, frozen; two
    commands of one system never share a label
  - `Facts(build, version, places, input, keys, systems=None)`, where `systems: dict[str, System] | None`; a key
    with `values_from: systems` needs `systems`
  - `system_item(name) -> "system <name>"`; `command_json`, `system_json`
  - `dump_stored` writes `"systems"` between `"input"` and `"keys"`; `load_stored` reads it
- Produces, in `reap.scan.compare`: `Report.systems: int`, counted in the no-stored-scan line; systems New,
  Gone and Changed as `system <name>` items.
- Consumed by Task 2 (the scanner builds these) and Task 3 (the CLI, unchanged, stores them).

- [ ] **Step 1: Write the failing tests**

Two existing tests make "another format" by rewriting the format line from 1 to 2, which does nothing once the
format is 2. Change both to rewrite 2 to 1: in `tests/test_appdata.py::test_another_format_version_is_refused`,
`.replace('"format": 1', '"format": 2')` becomes `.replace('"format": 2', '"format": 1')`; in
`tests/test_scan_cli.py::test_accept_again_replaces_a_stored_scan_in_another_format`,
`.replace('"format": 1,', '"format": 2,')` becomes `.replace('"format": 2,', '"format": 1,')`.

In `tests/test_appdata.py`, change the imports and the fixtures at the top:

```python
from reap.appdata import (
    Alternative,
    Build,
    Command,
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
    System,
    dump_stored,
    key_json,
    load_mapping,
    load_stored,
    place_item,
    save_reviewed,
    save_stored,
    key_item,
    system_item,
)
```

Add to `PLACES`, after the `"core_options"` entry:

```python
    "roms": Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=(Mover("picker", kept="grant"),), marker=".nomedia"),
    "gamelist.xml": Place(
        "file",
        format="es_gamelist_xml",
        keys_from="own",
        scope="system",
        layering="first",
        at=(Alternative("data", "gamelists/{system}/gamelist.xml"),),
    ),
```

Add to `KEYS`, after the `global_core_options` key:

```python
    Key(CFG, ("screen_width",), "int", "0", saved=False),
    Key("gamelist.xml", ("alternativeEmulator", "label"), "enum", values_from="systems"),
```

Add after `KEYS`, and change `FACTS`:

```python
SYSTEMS = {
    "n64": System(
        "n64",
        (
            Command("Mupen64Plus-Next", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch"), "mupen64plus_next_gles3"),
            Command("M64Plus FZ (Standalone)", "M64PLUS-FZ", ("org.mupen64plusae.v3.fzurita",)),
        ),
    ),
    "ags": System("ags"),
}
FACTS = Facts(Build("com.retroarch.aarch64", "aarch64", 28), "1.22.2", PLACES, Input("by_name", "input_enable_hotkey"), KEYS, SYSTEMS)
```

Replace `test_the_stored_scan_is_laid_out_for_diffs` with:

```python
def test_the_stored_scan_is_laid_out_for_diffs():
    text = dump_stored(STORED)
    lines = text.splitlines()
    assert lines[:3] == ["{", '  "format": 2,', '  "app": "retroarch",']
    assert '    {"file": "retroarch.cfg", "key": ["cheevos_password"], "type": "string", "secret": true},' in lines
    assert '    {"file": "retroarch.cfg", "key": ["video_smooth"], "type": "bool", "default": "false"}' in lines
    assert '    {"file": "retroarch.cfg", "key": ["screen_width"], "type": "int", "default": "0", "saved": false},' in lines
    assert '    {"file": "gamelist.xml", "key": ["alternativeEmulator", "label"], "type": "enum", "values_from": "systems"},' in lines
    assert (
        '    "core_options": {"kind": "file", "format": "retroarch_cfg", "keys_from": "cores", "scope": "core", "layering": "first", '
        '"at": [{"base": "config", "path": "{library_name}/{library_name}.opt", "when": "key", '
        '"if": [{"file": "retroarch.cfg", "key": ["global_core_options"], "is": "false"}]}], "moved_by": []},'
    ) in lines
    assert '    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "shared", "path": "ROMs", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": ".nomedia"},' in lines
    assert '    "ags": {"folder": "ags", "commands": []},' in lines
    assert (
        '    "n64": {"folder": "n64", "commands": [{"label": "Mupen64Plus-Next", "emulator": "RETROARCH", '
        '"packages": ["com.retroarch.aarch64", "com.retroarch"], "core": "mupen64plus_next_gles3"}, '
        '{"label": "M64Plus FZ (Standalone)", "emulator": "M64PLUS-FZ", "packages": ["org.mupen64plusae.v3.fzurita"]}]}'
    ) in lines
    places_and_systems = [line.split('"')[1] for line in lines if line.startswith('    "')]
    split = places_and_systems.index("ags")
    assert places_and_systems[:split] == sorted(places_and_systems[:split])
    assert places_and_systems[split:] == sorted(places_and_systems[split:])
    keys = [json.loads(line.rstrip(",")) for line in lines if line.startswith("    {")]
    assert [(k["file"], k["key"]) for k in keys] == sorted((k["file"], k["key"]) for k in keys)
    data = json.loads(text)
    assert list(data) == ["format", "app", "build", "source", "version", "places", "input", "systems", "keys"]
    assert data["source"]["commit"] == COMMIT
    assert "where" not in text
    assert dump_stored(STORED) == text
```

Add to `test_vocabularies_are_closed`, at its end:

```python
    with pytest.raises(ValueError, match="values_from must be one of"):
        Key(CFG, ("x",), "enum", values_from="moon")
    with pytest.raises(ValueError, match="scope must be one of"):
        Place("file", format="ini", keys_from="own", scope="folder", layering="first")
    Mover("picker", kept="grant")
    Input("by_guid", None)
    Place("file", format="es_settings_xml", keys_from="own")
```

Add these tests after `test_shapes_are_checked`:

```python
def test_an_enum_takes_values_or_values_from_and_only_one():
    with pytest.raises(ValueError, match="an enum needs values or values_from"):
        Key(CFG, ("x",), "enum")
    with pytest.raises(ValueError, match="an enum needs values or values_from"):
        Key(CFG, ("x",), "enum", values=(("a", None),), values_from="systems")
    with pytest.raises(ValueError, match="only an enum has values or values_from"):
        Key(CFG, ("x",), "string", values_from="systems")


def test_values_from_systems_needs_systems():
    gamelist = {"gamelist.xml": PLACES["gamelist.xml"], "data": PLACES["data"]}
    key = Key("gamelist.xml", ("alternativeEmulator", "label"), "enum", values_from="systems")
    with pytest.raises(ValueError, match="takes its values from systems"):
        Facts(FACTS.build, "1", gamelist, None, (key,))
    Facts(FACTS.build, "1", gamelist, None, (key,), {"gb": System("gb")})


def test_a_system_place_holds_system():
    with pytest.raises(ValueError, match=r"a system place's path holds \{system\}"):
        Place("file", format="es_gamelist_xml", keys_from="own", scope="system", layering="first", at=(Alternative("data", "gamelists/gamelist.xml"),))


def test_two_commands_with_one_label_are_refused():
    with pytest.raises(ValueError, match="share a label"):
        System("n64", (Command("Mupen64Plus-Next"), Command("Mupen64Plus-Next")))


def test_saved_is_written_only_when_false():
    assert "saved" not in key_json(Key(CFG, ("a",), "int"))
    assert key_json(Key(CFG, ("a",), "int", saved=False))["saved"] is False


def test_an_app_without_systems_writes_null():
    facts = Facts(FACTS.build, "1", {CFG: PLACES[CFG]}, None, (Key(CFG, ("a",), "int"),))
    text = dump_stored(StoredScan("app", SOURCE, facts))
    assert '  "systems": null,' in text.splitlines()
    assert "systems" in json.loads(text)


def test_a_stored_scan_has_no_at_volume_root():
    with pytest.raises(TypeError):
        Place("folder", at_volume_root=True)
```

In `tests/test_scan_compare.py`, change the import and `make_scan`:

```python
from reap.appdata import Alternative, Build, Command, Facts, Input, Place, Scan, Key, Source, StoredScan, System, place_item, key_item, system_item
```

```python
def make_scan(keys, version="1.0", places=None, build=BUILD, where=None, systems=None):
    places = {"a.cfg": FILE} if places is None else places
    facts = Facts(build, version, places, None, tuple(Key("a.cfg", (key,), kind, default) for key, (kind, default) in keys.items()), systems)
    where = where or {}
    for key in keys:
        where.setdefault(key_item("a.cfg", (key,)), f"Config.cpp:{10 + len(key)}")
    for name in places:
        where.setdefault(place_item(name), "Paths.java:3")
    for name in systems or {}:
        where.setdefault(system_item(name), "es_systems.xml:7")
    where.setdefault("build", "build.gradle:9")
    where.setdefault("version", "Manifest.xml:2")
    return Scan(facts, where)
```

Add at the end of the file:

```python
def test_systems_new_gone_and_changed():
    before = make_scan({"speed": ("int", "1")}, systems={"n64": System("n64", (Command("A"),)), "gb": System("gb")})
    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), before.facts)
    after = make_scan({"speed": ("int", "1")}, systems={"n64": System("n64", (Command("B"),)), "gba": System("gba")})
    report = compare("app", "v2", "c2c2c2c2", stored, after, set())
    assert report.new == ["system gba (es_systems.xml:7)"]
    assert report.gone == ["system gb (was in v1)"]
    assert report.changed == [
        'system n64: {"folder": "n64", "commands": [{"label": "A"}]} -> {"folder": "n64", "commands": [{"label": "B"}]} (es_systems.xml:7)'
    ]
    assert not report.failed


def test_the_counts_line_mentions_systems():
    scan = make_scan({"speed": ("int", "1")}, systems={"n64": System("n64"), "gb": System("gb")})
    report = compare("app", "v1", "c1c1c1c1", None, scan, set())
    assert report.render() == (
        "app v1 (c1c1c1c) against no stored scan\n"
        "  No stored scan yet: 1 key in 1 place, with 2 systems. Accept to store them."
    )
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py`
Expected: FAIL at import (`cannot import name 'Command'`).

- [ ] **Step 3: Write the implementation in `src/reap/appdata.py`**

Change the constants (lines 24–40 as committed):

```python
FORMAT = 2

KINDS = ("folder", "file")
PURPOSES = ("data", "bios", "saves", "states", "roms", "firmware")
FORMATS = ("retroarch_cfg", "ini", "xml", "yaml", "toml", "json", "preferences", "es_settings_xml", "es_gamelist_xml")
BASES = ("app_external", "private", "shared", "beside_rom", "none")  # or the name of another place
WHENS = ("always", "path_access", "key", "fallback")
VOLUMES = ("primary", "removable")
MOVED_BY = ("key", "picker", "preference", "first_run", "launcher")
KEPT = ("key", "private", "grant")
SCOPES = ("core", "content_folder", "game", "system")
LAYERINGS = ("stack", "first")
KEYS_FROM = ("own", "cores")  # or the name of a file place
TYPES = ("bool", "int", "float", "hex", "string", "path", "picker_uri", "enum", "keyboard_key", "button", "axis", "mouse_button")
AUTODETECT = ("by_name", "by_keycode", "by_guid", "none")
VALUES_FROM = ("systems",)

_PLACEHOLDERS = {
    "core": ("{library_name}",),
    "content_folder": ("{content_folder}",),
    "game": ("{game}", "{game_id}"),
    "system": ("{system}",),
}
```

In `Place`, delete the field `at_volume_root: bool = False`. Nothing else in the class changes.

Replace `Key` with:

```python
@dataclass(frozen=True)
class Key:
    """One key an app has: its file place, its key path in that file, and what a value must be."""

    file: str
    key: tuple[str, ...]
    type: str
    default: str | None = None
    values: tuple[tuple[str, str | None], ...] | None = None
    values_from: str | None = None
    label: str | None = None
    secret: bool = False
    saved: bool = True
    list_: ListRule | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "key", _path(self.key))
        _check("type", self.type, TYPES)
        if self.values_from is not None:
            _check("values_from", self.values_from, VALUES_FROM)
        if self.type == "enum":
            if (self.values is None) == (self.values_from is None):
                raise ValueError("an enum needs values or values_from, and only one of them")
        elif self.values is not None or self.values_from is not None:
            raise ValueError("only an enum has values or values_from")
        if self.values is not None:
            object.__setattr__(self, "values", tuple((str(v), label) for v, label in self.values))
        if (self.list_ is not None) != any("{n}" in part for part in self.key):
            raise ValueError("a list key holds {n}, and only a list key does")
```

Add after `Input`:

```python
@dataclass(frozen=True)
class Command:
    """One way a frontend launches a system: its label, the emulator rule it names, that rule's packages, and
    the core file where the emulator is RetroArch."""

    label: str
    emulator: str | None = None
    packages: tuple[str, ...] = ()
    core: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "packages", tuple(self.packages))


@dataclass(frozen=True)
class System:
    """A system a frontend launches: its folder under the ROM folder, and its commands in the frontend's order,
    the first being the default."""

    folder: str
    commands: tuple[Command, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "commands", tuple(self.commands))
        labels = [command.label for command in self.commands]
        if len(set(labels)) != len(labels):
            raise ValueError(f"system {self.folder}: two commands share a label")
```

Add after `place_item`:

```python
def system_item(name: str) -> str:
    """The `where` entry of a system."""
    return f"system {name}"
```

Replace `Facts` with:

```python
@dataclass(frozen=True)
class Facts:
    """What a scan finds and what the stored scan keeps: the same fields."""

    build: Build
    version: str
    places: dict[str, Place]
    input: Input | None
    keys: tuple[Key, ...]
    systems: dict[str, System] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "keys", tuple(sorted(self.keys, key=lambda k: (k.file, k.key))))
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
        for key in self.keys:
            item = key_item(key.file, key.key)
            if key.file not in files:
                raise ValueError(f"{item}: {key.file} isn't a file place")
            if self.places[key.file].keys_from != "own":
                raise ValueError(f"{item}: the stored scan takes {key.file}'s keys from {self.places[key.file].keys_from}")
            if key.values_from == "systems" and self.systems is None:
                raise ValueError(f"{item}: takes its values from systems, which this app has none of")
            if (key.file, key.key) in seen:
                raise ValueError(f"{item}: listed twice")
            seen.add((key.file, key.key))
```

In the writing section, replace `place_json` and `key_json`, and add `command_json` and `system_json`:

```python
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
        ]
    )


def key_json(k: Key) -> dict[str, Any]:
    return _drop_none(
        [
            ("file", k.file),
            ("key", list(k.key)),
            ("type", k.type),
            ("default", k.default),
            ("values", [_drop_none([("value", v), ("label", label)]) for v, label in k.values] if k.values is not None else None),
            ("values_from", k.values_from),
            ("label", k.label),
            ("secret", True if k.secret else None),
            ("saved", False if not k.saved else None),
            ("list", {"first": k.list_.first, "count": k.list_.count if isinstance(k.list_.count, int) else list(k.list_.count)} if k.list_ else None),
        ]
    )


def command_json(c: Command) -> dict[str, Any]:
    return _drop_none([("label", c.label), ("emulator", c.emulator), ("packages", list(c.packages) if c.packages else None), ("core", c.core)])


def system_json(s: System) -> dict[str, Any]:
    return {"folder": s.folder, "commands": [command_json(c) for c in s.commands]}
```

Replace `dump_stored` with:

```python
def dump_stored(stored: StoredScan) -> str:
    """The stored scan as text, in a fixed order with one place, one system and one key per line, so that a
    diff shows exactly what changed."""
    facts = stored.facts
    build = {"package": facts.build.package, "flavor": facts.build.flavor, "target_sdk": facts.build.target_sdk}
    source = {"repository": stored.source.repository, "release": stored.source.release, "commit": stored.source.commit}
    input = input_json(facts.input) if facts.input else None
    places = [f"{_json(name)}: {_json(place_json(place))}" for name, place in sorted(facts.places.items())]
    keys = [_json(key_json(k)) for k in sorted(facts.keys, key=lambda k: (k.file, k.key))]
    if facts.systems is None:
        systems = ['  "systems": null,']
    else:
        systems = ['  "systems": {', *_lines([f"{_json(name)}: {_json(system_json(system))}" for name, system in sorted(facts.systems.items())]), "  },"]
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
        *systems,
        '  "keys": [',
        *_lines(keys),
        "  ]",
        "}",
    ]
    return "\n".join(lines) + "\n"
```

In the reading section, add after `_key_from`:

```python
def _command_from(data: dict[str, Any]) -> Command:
    return Command(data["label"], data.get("emulator"), tuple(data.get("packages", [])), data.get("core"))


def _system_from(data: dict[str, Any]) -> System:
    return System(data["folder"], tuple(_command_from(c) for c in data["commands"]))
```

In `load_stored`, replace the `facts = Facts(...)` statement with:

```python
        facts = Facts(
            Build(**data["build"]),
            data["version"],
            {name: _place_from(place) for name, place in data["places"].items()},
            Input(**data["input"]) if data["input"] is not None else None,
            tuple(_key_from(k) for k in data["keys"]),
            {name: _system_from(system) for name, system in data["systems"].items()} if data["systems"] is not None else None,
        )
```

Update the module docstring's last sentence to mention systems: after "one place and one key per line" write
"one place, one system and one key per line".

- [ ] **Step 4: Write the implementation in `src/reap/scan/compare.py`**

Change the import:

```python
from reap.appdata import Input, Place, Scan, Key, StoredScan, dump_stored, input_json, place_item, place_json, key_item, key_json, system_item, system_json
```

In `Report`, add `systems: int = 0` after `places: int = 0`, and change the no-stored-scan line in `render` to:

```python
            if self.against is None:
                systems = f", with {_count(self.systems, 'system')}" if self.systems else ""
                lines.append(f"  No stored scan yet: {_count(self.keys, 'key')} in {_count(self.places, 'place')}{systems}. Accept to store them.")
```

Change the field tuples:

```python
def _key_diff(before: Key, after: Key) -> str:
    old, new = key_json(before), key_json(after)
    fields = ("type", "default", "values", "values_from", "label", "secret", "saved", "list")
    return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))


def _place_diff(before: Place, after: Place) -> str:
    old, new = place_json(before), place_json(after)
    fields = ("kind", "purpose", "format", "keys_from", "scope", "layering", "at", "moved_by", "marker")
    return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))
```

In `compare`, change the no-stored-scan `Report(...)` to count systems, and add the systems comparison after the
places block (before the `build` check):

```python
        report = Report(app, release, commit, None, keys=len(scan.facts.keys), places=len(scan.facts.places), systems=len(scan.facts.systems or {}))
```

```python
    old_systems, new_systems = stored.facts.systems or {}, scan.facts.systems or {}
    for name in sorted(new_systems.keys() - old_systems.keys()):
        report.new.append(f"{system_item(name)}{_at(scan, system_item(name))}")
    for name in sorted(old_systems.keys() - new_systems.keys()):
        report.gone.append(f"{system_item(name)} {was}")
    for name in sorted(old_systems.keys() & new_systems.keys()):
        before, after = system_json(old_systems[name]), system_json(new_systems[name])
        if before != after:
            report.changed.append(f"{system_item(name)}: {_json(before)} -> {_json(after)}{_at(scan, system_item(name))}")
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_cli.py tests/test_scan_retroarch.py`
Expected: all pass (the CLI's fake scanner builds `Facts` without `systems`, which defaults to None; RetroArch's
scanner is untouched).

- [ ] **Step 6: Update `docs/topics/scanning.md`**

Make these edits, each to the text as committed:

1. The `format` row of the field table: ``| `format` | the schema version, `2`. A stored scan in another
   version is refused, with a message to accept it again |``.
2. The `input` row: ``autodetect`: `by_name`, `by_keycode`, `by_guid` or `none``.
3. After the `input` row, a new row:
   ``| `systems` | for a frontend, the systems it launches: for each system name, its `folder` under the ROM folder and its `commands` in the frontend's order (each a `label`, the `emulator` rule it names, that rule's `packages`, and the `core` file where the emulator is RetroArch), one system per line ([Systems](#systems)); `null` for other apps |``
4. In the `keys` bullets, after the `values` bullet:
   ``- **`values_from`,** for an enum whose allowed values are another field's: `systems`, meaning the labels of the commands of the system the file is for.``
   After the `secret` bullet:
   ``- **`saved`:** `false` for a key the app reads from its file but never writes back, so a value written to it lasts until the app next saves ([writing.md](writing.md#the-file-route)). Left out when the app saves it.``
5. The RetroArch example: `"format": 2,`, and a line `  "systems": null,` after the `"input"` line.
6. In "Places", the formats sentence: ``A file that holds keys also has its `format`: `retroarch_cfg`, `ini`, `xml`, `yaml`, `toml`, `json`, `preferences` (private SharedPreferences or DataStore), `es_settings_xml` (ES-DE's settings: one element per key named after its type, with `name` and `value` attributes and no root element) or `es_gamelist_xml` (ES-DE's gamelist: an element beside the `gameList` root), and `keys_from`, …`` (the rest of the sentence unchanged).
7. The `picker` mover: ``- `picker` (`kept`): Android's folder picker, which the app may offer at first run and again whenever the picked folder is missing. `kept` says where the picked folder can be read: a key reap can read (`file`, `key`), `grant` (the system's persisted URI grant, which `dumpsys activity permissions` lists for the app's uid), or `private` (nowhere reap can read);``
8. The `first_run` mover: ``- `first_run`: a pick the app offers on its own screens when it first runs, kept privately;``
9. The scope bullet becomes ``- a `scope`: `core`, `content_folder`, `game` or `system`;``. The placeholder bullet becomes: ``- a path that holds the scope's name: `{library_name}`; `{content_folder}`, the name of the folder a game is in; `{game}`, the game's file name without its extension, or `{game_id}`, an ID the app reads from the game; or `{system}`, a frontend's system name, which is also its folder under the ROM folder. A `{controller}` folder, the pad's name, is added where the app sorts files by controller;``
10. Delete the paragraph "A place that must sit directly under a volume's root says so with `at_volume_root: true` …".
11. In "The cases behind it", the list's last bullet (RetroArch's overrides and remaps) ends with a period; change that period to a semicolon and add these two bullets after it, the second ending with a period:
    ``- ES-DE's data folder (`ES-DE`) and ROM folder (`ROMs`) are each picked in Android's folder picker during its first-run configurator, which asks again whenever a picked folder is missing; the picks are readable in the system's grant table (`kept: grant`), and ES-DE writes `settings/es_settings.xml` and `.nomedia` into them (their markers);``
    ``- ES-DE keeps each system's emulator in `gamelists/<system>/gamelist.xml`, one file per system (`scope: system`), as the label of one of that system's commands (`values_from: systems`).``
12. After "### Places", a new section:

    ```markdown
    ### Systems

    A frontend's stored scan also holds `systems`: every system it launches, keyed by the frontend's own system
    name. Each has its `folder` under the ROM folder and its `commands`, in the frontend's order, the first
    being its default. A command has the `label` the frontend shows, the `emulator` rule it names, that rule's
    Android `packages` in the frontend's order of preference, and, where the emulator is RetroArch, the `core`
    the command loads. A key whose values are a system's labels says so with `values_from: systems`. An app that
    launches nothing has `systems: null`.
    ```
13. In "The app scan", step 4, the Changed list: replace the place line with ``- a place's kind, format, purpose,
    `at`, `moved_by`, marker, scope, `keys_from` or layering Changed;``, the key line with ``- a key's type,
    default, values, `values_from`, label, `secret`, `saved` or `list` Changed;``, and add ``- a system is New or
    Gone, or its folder or commands Changed;``.
14. In "Running it": ``An app with no stored scan yet isn't listed key by key: unless something is Broken, the report gives the
    number of keys, places and systems that `accept` would store.``

- [ ] **Step 7: Update `docs/topics/writing.md`**

In "Where a place is now", replace the bullet "**Moved by the picker, with the URI in a key reap can read:**
the URI, decoded." and the following "**Moved privately,**" bullet's first sentence with:

```markdown
- **Moved by the picker, with the pick in a key reap can read:** the URI, decoded.
- **Moved by the picker, with the pick in the system's grant table** (`kept: grant`): the picked folder, read
  from `dumpsys activity permissions` for the app's uid ([devices.md](devices.md#open-checks), check 15).
- **Moved privately,** by a `preference`, a `first_run` pick, or the picker with the pick kept privately: reap
  can't read the pick, so it looks for evidence. That's the place's `marker`, in the folders reap knows about:
```

and delete the sentence "It may also read the app's picker grant, if `dumpsys` shows it (open check 15)."

At the end of "The file route", after the paragraph "Only the managed keys change…", add:

```markdown
A key whose stored scan says `saved: false` is one the app reads but never writes back: ES-DE drops such a
key when it next saves its settings. reap writes it like any other key, and `plan` warns that the value lasts
only until the app next saves, so a second `plan` may list it again.
```

In "Moving a place to your folder", the `picker` row becomes: ``| `picker` | an instruction: pick your folder in
the app. reap creates the folder first, and where the pick is kept in the grant table it reads the pick back
afterwards | always. The folder must be a subfolder, not the root of a volume, `Download` or `Android/data` |``.

- [ ] **Step 8: Run the docs test**

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [ ] **Step 9: Re-accept RetroArch (network)**

Run, from the worktree root: `uv run reap-scan apps accept retroarch`
Expected: a note on stderr that the stored scan couldn't be read (format 1, not 2) and is being replaced, then
`retroarch: accepted v1.22.2 (69a4f0e): 5541 keys in 17 places`.

Run: `uv run reap-scan apps scan retroarch --reviewed`
Expected: `retroarch v1.22.2: reproduces the stored scan`, exit 0.

Run: `git diff --stat src/reap/data/apps/retroarch.scan.json`
Expected: `1 file changed, 2 insertions(+), 1 deletion(-)`: the `"format"` line changed and a `"systems": null,` line added, nothing else. If anything
else differs, stop and report: the schema change leaked into RetroArch's facts.

- [ ] **Step 10: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; 490 + 9 new tests.

- [ ] **Step 11: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/appdata.py src/reap/scan/compare.py tests/test_appdata.py tests/test_scan_compare.py docs/topics/scanning.md docs/topics/writing.md src/reap/data/apps/retroarch.scan.json
git commit -m "feat: stored scan format 2: systems, saved and values_from keys, grant-kept picks, system scope"
```

### Task 2: ES-DE's scanner

**Files:**
- Create: `src/reap/scan/apps/esde.py`
- Modify: `src/reap/scan/apps/__init__.py` (register `esde`)
- Create: `tests/test_scan_esde.py`
- Modify: `docs/architecture.md` (the `scan/apps/` Modules row)

**Interfaces:**
- Consumes: `reap.appdata` at format 2 (Task 1): `Alternative`, `Build`, `Command`, `Facts`, `Input`, `Key`,
  `Mover`, `Place`, `Scan`, `System`, `key_item`, `place_item`, `system_item`; `ScanError`; `GitCache`,
  `Release`, `highest_tag`.
- Produces: `reap.scan.apps.esde` with `SOURCE`, the file constants `SETTINGS`, `VERSION`, `CMAKE`, `MAIN`,
  `ANDROID_DOC`, `FILEDATA`, `SYSTEMDATA`, `GAMELIST_PARSER`, `INPUT_MANAGER`, `SYSTEMS`, `FIND_RULES`, the place
  names `CFG = "es_settings.xml"` and `GAMELIST = "gamelist.xml"`, `newest(cache) -> Release`,
  `scan(read) -> Scan`, `is_secret(name)`; and `SCANNERS["esde"]`.
- **How it reads:** keys come from `Settings::setDefaults()` under the `#if`s an Android build takes
  (`__ANDROID__`, `__linux__`, `__unix__`, `USE_OPENGLES` defined; a macro outside the known set is a
  scanner problem); the two picked folders come from `ANDROID.md`'s sentences, checked word for word, with
  `main.cpp`'s calls into the closed configurator checked as tokens; every other place from one spot in the
  code, as RetroArch's scanner does. The scan's `where` has an entry for `build`, `version`, `input`, every
  place, every key and every system.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_scan_esde.py`:

```python
import pytest

from reap.appdata import Alternative, Build, Command, Input, Key, Mover, Place, System, key_item, place_item, system_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, esde

CFG = esde.CFG
GAMELIST = esde.GAMELIST

SETTINGS_CPP = """\
#include "Settings.h"

namespace
{
    std::vector<std::string> settingsSkipSaving {
        // clang-format off
        // These options can be set using command-line arguments:
        "ScreenWidth",          // Set via --resolution [width] [height]
        "TransitionsStartupToGamelist"
        // clang-format on
    };

    template <typename K, typename V>
    void saveMap(pugi::xml_document& doc, std::map<K, V>& map, const std::string& type)
    {
    }
} // namespace

void Settings::setDefaults()
{
    mBoolMap.clear();
    mIntMap.clear();
    mStringMap.clear();
    mStringMap["Scraper"] = {"screenscraper", "screenscraper"};
    mStringMap["ScraperUsernameScreenScraper"] = {"", ""};
    mStringMap["ScraperPasswordScreenScraper"] = {"", ""};
    mBoolMap["ScraperUseAccountScreenScraper"] = {true, true};
    // mBoolMap["ScrapeControllers"] = {true, true};
    mIntMap["ScraperRetryOnErrorCount"] = {3, 3};
    mStringMap["DefaultSortOrder"] = {"name, ascending", "name, ascending"};
    mIntMap["ScreensaverTimer"] = {5 * 60 * 1000, 5 * 60 * 1000}; // 5 minutes.
    mIntMap["ScreenWidth"] = {0, 0};
    mStringMap["MediaDirectory"] = {"", ""};
    mStringMap["UIMode_passkey"] = {"uuddlrlrba", "uuddlrlrba"};
#if defined(__ANDROID__)
    mStringMap["AudioDriver"] = {"openslES", "openslES"};
#endif
#if defined(__APPLE__)
    mStringMap["KeyboardQuitShortcut"] = {"CmdQ", "CmdQ"};
#else
    mStringMap["KeyboardQuitShortcut"] = {"AltF4", "AltF4"};
#endif
#if !defined(USE_OPENGLES)
    mIntMap["AntiAliasing"] = {0, 0};
#endif
#if !defined(__ANDROID__) && !defined(__IOS__)
    mStringMap["ROMDirectory"] = {"", ""};
#endif
#if defined(__unix__) && !defined(__ANDROID__)
    mBoolMap["HideTaskbar"] = {false, false};
#elif defined(_WIN64)
    mBoolMap["HideTaskbar"] = {true, true};
#endif
    mIntMap["TransitionsStartupToGamelist"] = {ViewTransitionAnimation::INSTANT,
                                               ViewTransitionAnimation::INSTANT};
}

void Settings::saveFile()
{
    const std::string path {Utils::FileSystem::getAppDataDirectory() + "/settings/es_settings.xml"};

    pugi::xml_document doc;

    saveMap<std::string, std::pair<bool, bool>>(doc, mBoolMap, "bool");
    saveMap<std::string, std::pair<int, int>>(doc, mIntMap, "int");
    saveMap<std::string, std::pair<float, float>>(doc, mFloatMap, "float");

    for (auto it = mStringMap.cbegin(); it != mStringMap.cend(); ++it) {
        if (std::find(settingsSkipSaving.cbegin(), settingsSkipSaving.cend(), it->first) !=
            settingsSkipSaving.cend()) {
            continue;
        }
        pugi::xml_node node = doc.append_child("string");
        node.append_attribute("name").set_value(it->first.c_str());
        node.append_attribute("value").set_value(it->second.second.c_str());
    }
}
"""

VERSION_H = """\
#define PROGRAM_VERSION_MAJOR        3
#define PROGRAM_VERSION_MINOR        5
#define PROGRAM_VERSION_MAINTENANCE  0
#define PROGRAM_VERSION_STRING "3.5.0"
"""

CMAKE = """\
if(ANDROID)
    add_compile_definitions(ANDROID_VERSION_CODE=${ANDROID_VERSION_CODE})
    add_compile_definitions(ANDROID_APPLICATION_ID="org.es_de.frontend")
endif()
"""

MAIN_CPP = """\
int main(int argc, char* argv[])
{
#if defined(__ANDROID__)
    if (Utils::Platform::Android::checkConfigurationNeeded()) {
        Utils::Platform::Android::startConfigurator();
        if (Utils::Platform::Android::checkConfigurationNeeded())
            exit(0);
    }
    Utils::Platform::Android::setDataDirectories();
    Utils::Platform::Android::setROMDirectory();
#endif
    {
        std::string settingsPath {Utils::FileSystem::getAppDataDirectory() +
                                  "/settings/es_settings.xml"};
        if (!Utils::FileSystem::exists(settingsPath))
            Settings::getInstance()->saveFile();
    }
    {
        const std::string gamelistsDir {Utils::FileSystem::getAppDataDirectory() + "/gamelists"};
    }
#if defined(__ANDROID__)
    if (Utils::Platform::Android::getCreateSystemDirectories())
        SystemData::createSystemDirectories();
    if (!Utils::FileSystem::exists(FileData::getROMDirectory() + ".nomedia"))
        Utils::FileSystem::createEmptyFile(FileData::getROMDirectory() + ".nomedia");
#endif
}
"""

ANDROID_MD = """\
# ES-DE Frontend - Android documentation

## First startup and onboarding

When you first start ES-DE you will be greeted by a welcome screen, this is part of the _configurator_.

As a first step you need to give ES-DE the required storage access permission or it will not be able to function. Next you will need to define an application data directory where your settings, scraped media, custom collections and so on will be stored. By default this will be placed in the _ES-DE_ directory in the root of your device's internal storage, and this directory will be created for you automatically.

After this step you need to select a ROMs directory where your game files will be stored, by default this will be named _ROMs_ and will be located in the root of you device's internal storage. You can however choose to place this on an SD card if you want to, just change the path using the Android file selector GUI.

If you need to re-run the configurator for some reason then the easiest way is to go into the Android Apps setting screen and revoke the storage access permissions. A third option would be to rename either the ES-DE or ROMs directory as this will also trigger the configurator on next app startup.
"""

FILEDATA_CPP = """\
const std::string FileData::getROMDirectory()
{
#if defined(__ANDROID__)
    return AndroidVariables::sROMDirectory;
#endif
}

const std::string FileData::getMediaDirectory()
{
    std::string mediaDirSetting {Settings::getInstance()->getString("MediaDirectory")};
    std::string mediaDirPath;

    if (mediaDirSetting == "") {
        mediaDirPath = Utils::FileSystem::getAppDataDirectory() + "/downloaded_media/";
    }
    return mediaDirPath;
}
"""

SYSTEMDATA_CPP = """\
std::vector<std::string> SystemData::getConfigPath()
{
    const std::string customSystemsDirectory {Utils::FileSystem::getAppDataDirectory() +
                                              "/custom_systems"};
    path = ResourceManager::getInstance().getResourcePath(":/systems/android/es_systems.xml", true);
}

std::string SystemData::getGamelistPath(bool forWrite) const
{
    std::string filePath {mRootFolder->getPath() + "/gamelist.xml"};
    const std::string gamelistPath {Utils::FileSystem::getAppDataDirectory() + "/gamelists/" +
                                    mName};
    return filePath;
}
"""

PARSER_CPP = """\
void parseGamelist(SystemData* system)
{
    const pugi::xml_node& alternativeEmulator {doc.child("alternativeEmulator") != nullptr ?
                                                   doc.child("alternativeEmulator") :
                                                   root.child("alternativeEmulator")};
    if (alternativeEmulator) {
        const std::string& label {alternativeEmulator.child("label").text().get()};
    }
}

void updateGamelist(SystemData* system, bool updateAlternativeEmulator)
{
    pugi::xml_node alternativeEmulator {doc.prepend_child("alternativeEmulator")};
}
"""

INPUT_CPP = """\
std::string InputManager::getConfigPath()
{
    return Utils::FileSystem::getAppDataDirectory() + "/settings/es_input.xml";
}

bool InputManager::loadInputConfig(InputConfig* config)
{
    pugi::xml_node configNode {root.find_child_by_attribute("inputConfig", "deviceGUID",
                                                            config->getDeviceGUIDString().c_str())};
}
"""

SYSTEMS_XML = """\
<?xml version="1.0"?>
<!-- This is the ES-DE Frontend game systems configuration file for Android -->
<systemList>
    <system>
        <name>ags</name>
        <fullname>Adventure Game Studio Game Engine</fullname>
        <path>%ROMPATH%/ags</path>
        <extension>.7z .7Z .zip .ZIP</extension>
        <command>PLACEHOLDER %ROM%</command>
        <platform>pcwindows</platform>
        <theme>ags</theme>
    </system>
    <system>
        <name>n64</name>
        <fullname>Nintendo 64</fullname>
        <path>%ROMPATH%/n64</path>
        <extension>.n64 .N64 .z64 .Z64</extension>
        <command label="Mupen64Plus-Next">%EMULATOR_RETROARCH% %EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/mupen64plus_next_gles3_libretro_android.so %EXTRA_ROM%=%ROM%</command>
        <command label="M64Plus FZ (Standalone)">%EMULATOR_M64PLUS-FZ% %ACTION%=android.intent.action.VIEW %DATA%=%ROMSAF%</command>
        <command label="Native port">%ANDROIDAPP%=%FILEINJECT%</command>
        <platform>n64</platform>
        <theme>n64</theme>
    </system>
    <system>
        <name>n3ds</name>
        <fullname>Nintendo 3DS</fullname>
        <path>%ROMPATH%/n3ds</path>
        <extension>.3ds .3DS</extension>
        <command label="Azahar">%EMULATOR_RETROARCH% %EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/azahar_libretro.so %EXTRA_ROM%=%ROM%</command>
        <platform>n3ds</platform>
        <theme>n3ds</theme>
    </system>
</systemList>
"""

RULES_XML = """\
<?xml version="1.0"?>
<!-- This is the ES-DE Frontend find rules configuration file for Android -->
<ruleList>
    <emulator name="RETROARCH">
        <rule type="androidpackage">
            <!-- 64-bit and 32-bit releases from the retroarch.com website -->
            <entry>com.retroarch.aarch64/com.retroarch.browser.retroactivity.RetroActivityFuture</entry>
            <entry>com.retroarch.ra32/com.retroarch.browser.retroactivity.RetroActivityFuture</entry>
            <entry>com.retroarch/com.retroarch.browser.retroactivity.RetroActivityFuture</entry>
        </rule>
    </emulator>
    <emulator name="M64PLUS-FZ">
        <rule type="androidpackage">
            <entry>org.mupen64plusae.v3.fzurita/.SplashActivity</entry>
            <entry>org.mupen64plusae.v3.fzurita.pro/.SplashActivity</entry>
        </rule>
    </emulator>
</ruleList>
"""

FILES = {
    esde.SETTINGS: SETTINGS_CPP,
    esde.VERSION: VERSION_H,
    esde.CMAKE: CMAKE,
    esde.MAIN: MAIN_CPP,
    esde.ANDROID_DOC: ANDROID_MD,
    esde.FILEDATA: FILEDATA_CPP,
    esde.SYSTEMDATA: SYSTEMDATA_CPP,
    esde.GAMELIST_PARSER: PARSER_CPP,
    esde.INPUT_MANAGER: INPUT_CPP,
    esde.SYSTEMS: SYSTEMS_XML,
    esde.FIND_RULES: RULES_XML,
}


def tree(**changes):
    """`read` over the made-up source, with files replaced by name (`None` removes one)."""
    files = dict(FILES)
    for path, text in changes.items():
        if text is None:
            files.pop(path, None)
        else:
            files[path] = text

    def read(path):
        if path not in files:
            raise ScanError(f"{path} isn't in the source at this commit")
        return files[path]

    return read


def edit(path, old, new):
    """A tree whose `path` has `old` replaced by `new`, which must be there."""
    text = FILES[path]
    assert old in text, old
    return tree(**{path: text.replace(old, new)})


def keys_of(scan, file=CFG):
    return {key.key[0] if len(key.key) == 1 else key.key: key for key in scan.facts.keys if key.file == file}


def test_the_scanner_is_registered():
    assert SCANNERS["esde"] is esde
    assert esde.SOURCE == "https://gitlab.com/es-de/emulationstation-de.git"


def test_newest_is_the_highest_vnnn_tag():
    class Cache:
        def tags(self, url):
            assert url == esde.SOURCE
            return {"v3.4.1": "a" * 40, "v3.5.0": "b" * 40, "v1.0.0-alpha": "c" * 40, "v3.10.0": "d" * 40}

    release = esde.newest(Cache())
    assert (release.name, release.ref, release.commit) == ("v3.10.0", "refs/tags/v3.10.0", "d" * 40)


def test_keys_come_with_types_and_plain_defaults():
    keys = keys_of(esde.scan(tree()))
    assert keys["Scraper"] == Key(CFG, ("Scraper",), "string", "screenscraper")
    assert keys["ScraperUseAccountScreenScraper"] == Key(CFG, ("ScraperUseAccountScreenScraper",), "bool", "true")
    assert keys["ScraperRetryOnErrorCount"] == Key(CFG, ("ScraperRetryOnErrorCount",), "int", "3")
    assert keys["DefaultSortOrder"].default == "name, ascending"
    assert keys["MediaDirectory"] == Key(CFG, ("MediaDirectory",), "string", "")


def test_an_arithmetic_default_is_the_number_the_app_writes():
    assert keys_of(esde.scan(tree()))["ScreensaverTimer"].default == "300000"


def test_an_enum_constant_default_is_none():
    key = keys_of(esde.scan(tree()))["TransitionsStartupToGamelist"]
    assert (key.type, key.default) == ("int", None)


def test_only_the_android_build_s_keys_are_read():
    keys = keys_of(esde.scan(tree()))
    assert set(keys) == {
        "Scraper",
        "ScraperUsernameScreenScraper",
        "ScraperPasswordScreenScraper",
        "ScraperUseAccountScreenScraper",
        "ScraperRetryOnErrorCount",
        "DefaultSortOrder",
        "ScreensaverTimer",
        "ScreenWidth",
        "MediaDirectory",
        "UIMode_passkey",
        "AudioDriver",
        "KeyboardQuitShortcut",
        "TransitionsStartupToGamelist",
    }
    assert "ROMDirectory" not in keys  # compiled out on Android
    assert "ScrapeControllers" not in keys  # a commented-out line
    assert keys["KeyboardQuitShortcut"].default == "AltF4"  # the #else branch Android takes


def test_an_unknown_macro_is_a_scanner_problem():
    read = edit(esde.SETTINGS, "#if defined(__APPLE__)", "#if defined(__HAIKU__)")
    with pytest.raises(ScanError, match=r"Settings\.cpp:\d+: #if names __HAIKU__"):
        esde.scan(read)


def test_an_unreadable_key_definition_is_a_scanner_problem():
    read = edit(esde.SETTINGS, 'mIntMap["ScraperRetryOnErrorCount"] = {3, 3};', 'mIntMap["ScraperRetryOnErrorCount"] = retries;')
    with pytest.raises(ScanError, match=r"Settings\.cpp:\d+: can't read this key definition"):
        esde.scan(read)


def test_no_keys_is_a_scanner_problem():
    before, after = SETTINGS_CPP.split("void Settings::setDefaults()")[0], SETTINGS_CPP.split("void Settings::saveFile()")[1]
    emptied = before + "void Settings::setDefaults()\n{\n    mBoolMap.clear();\n}\n\nvoid Settings::saveFile()" + after
    with pytest.raises(ScanError, match="Settings.cpp: no keys found in setDefaults"):
        esde.scan(tree(**{esde.SETTINGS: emptied}))


def test_keys_the_app_never_saves_are_marked():
    keys = keys_of(esde.scan(tree()))
    assert keys["ScreenWidth"].saved is False
    assert keys["TransitionsStartupToGamelist"].saved is False
    assert keys["Scraper"].saved is True


def test_secrets():
    keys = keys_of(esde.scan(tree()))
    assert {name for name, key in keys.items() if key.secret} == {"ScraperUsernameScreenScraper", "ScraperPasswordScreenScraper", "UIMode_passkey"}
    assert esde.is_secret("ScraperPasswordScreenScraper") and not esde.is_secret("ScraperUseAccountScreenScraper")


def test_the_settings_file_place():
    scan = esde.scan(tree())
    assert scan.facts.places[CFG] == Place("file", format="es_settings_xml", keys_from="own", at=(Alternative("data", "settings/es_settings.xml"),))
    assert scan.where[place_item(CFG)].startswith(f"{esde.SETTINGS}:")


def test_a_changed_settings_writer_is_a_scanner_problem():
    read = edit(esde.SETTINGS, 'append_attribute("value")', 'append_attribute("val")')
    with pytest.raises(ScanError, match=r'Settings\.cpp: saveFile no longer has \'append_attribute\("value"\)\''):
        esde.scan(read)


def test_the_data_and_rom_folders_are_picked_and_marked():
    scan = esde.scan(tree())
    picker = (Mover("picker", kept="grant"),)
    assert scan.facts.places["data"] == Place("folder", purpose="data", at=(Alternative("shared", "ES-DE"),), moved_by=picker, marker="settings/es_settings.xml")
    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=picker, marker=".nomedia")
    assert scan.where[place_item("data")] == f"{esde.ANDROID_DOC}:7"
    assert scan.where[place_item("roms")] == f"{esde.ANDROID_DOC}:9"


def test_a_reworded_doc_is_a_scanner_problem():
    read = edit(esde.ANDROID_DOC, "placed in the _ES-DE_ directory in the root", "placed in the _ES-DE_ folder in the root")
    with pytest.raises(ScanError, match="ANDROID.md: the configurator's description no longer has"):
        esde.scan(read)


def test_a_missing_configurator_call_is_a_scanner_problem():
    read = edit(esde.MAIN, "Android::setROMDirectory()", "Android::setRomsDirectory()")
    with pytest.raises(ScanError, match=r"main\.cpp: the start-up no longer has 'Android::setROMDirectory\(\)'"):
        esde.scan(read)


def test_the_gamelist_place_and_its_key():
    scan = esde.scan(tree())
    assert scan.facts.places[GAMELIST] == Place(
        "file", format="es_gamelist_xml", keys_from="own", scope="system", layering="first", at=(Alternative("data", "gamelists/{system}/gamelist.xml"),)
    )
    key = keys_of(scan, GAMELIST)[("alternativeEmulator", "label")]
    assert key == Key(GAMELIST, ("alternativeEmulator", "label"), "enum", values_from="systems")
    assert scan.where[key_item(GAMELIST, ("alternativeEmulator", "label"))].startswith(f"{esde.GAMELIST_PARSER}:")


def test_the_media_and_custom_systems_folders():
    scan = esde.scan(tree())
    assert scan.facts.places["downloaded_media"] == Place("folder", at=(Alternative("data", "downloaded_media"),), moved_by=(Mover("key", CFG, ("MediaDirectory",)),))
    assert scan.facts.places["custom_systems"] == Place("folder", at=(Alternative("data", "custom_systems"),))
    assert set(scan.facts.places) == {"data", "roms", CFG, GAMELIST, "downloaded_media", "custom_systems"}


def test_a_media_folder_without_its_key_is_a_scanner_problem():
    read = edit(esde.SETTINGS, 'mStringMap["MediaDirectory"] = {"", ""};', "")
    with pytest.raises(ScanError, match="no MediaDirectory key"):
        esde.scan(read)


def test_systems_with_their_folders_commands_packages_and_cores():
    scan = esde.scan(tree())
    assert scan.facts.systems == {
        "ags": System("ags"),
        "n64": System(
            "n64",
            (
                Command("Mupen64Plus-Next", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"), "mupen64plus_next_gles3"),
                Command("M64Plus FZ (Standalone)", "M64PLUS-FZ", ("org.mupen64plusae.v3.fzurita", "org.mupen64plusae.v3.fzurita.pro")),
                Command("Native port"),
            ),
        ),
        "n3ds": System("n3ds", (Command("Azahar", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"), "azahar"),)),
    }
    assert scan.where[system_item("n64")] == f"{esde.SYSTEMS}:14"


def test_an_emulator_without_a_find_rule_is_a_scanner_problem():
    read = edit(esde.FIND_RULES, '<emulator name="M64PLUS-FZ">', '<emulator name="M64PLUS-FZ-NEW">')
    with pytest.raises(ScanError, match=r"es_systems\.xml: n64's command 'M64Plus FZ \(Standalone\)' uses %EMULATOR_M64PLUS-FZ%, which .*es_find_rules\.xml has no rule for"):
        esde.scan(read)


def test_an_emulator_name_may_hold_punctuation_and_a_core_a_hyphen():
    systems = SYSTEMS_XML.replace(
        '<command label="Azahar">%EMULATOR_RETROARCH% %EXTRA_CONFIGFILE%=%EXTERNALDATA%/Android/data/%ANDROIDPACKAGE%/files/retroarch.cfg %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/azahar_libretro.so %EXTRA_ROM%=%ROM%</command>',
        '<command label="Mesen-S">%EMULATOR_RETROARCH% %EXTRA_LIBRETRO%=%INTERNALDATA%/%ANDROIDPACKAGE%/cores/mesen-s_libretro_android.so %EXTRA_ROM%=%ROM%</command>\n'
        '        <command label="Play! (Standalone)">%EMULATOR_PLAY!% %ACTION%=android.intent.action.VIEW %DATA%=%ROMSAF%</command>',
    )
    rules = RULES_XML.replace("</ruleList>", '    <emulator name="PLAY!">\n        <rule type="androidpackage">\n            <entry>com.virtualapplications.play/.MainActivity</entry>\n        </rule>\n    </emulator>\n</ruleList>')
    scan = esde.scan(tree(**{esde.SYSTEMS: systems, esde.FIND_RULES: rules}))
    assert scan.facts.systems["n3ds"].commands == (
        Command("Mesen-S", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch.ra32", "com.retroarch"), "mesen-s"),
        Command("Play! (Standalone)", "PLAY!", ("com.virtualapplications.play",)),
    )


def test_a_retroarch_command_without_a_core_is_a_scanner_problem():
    read = edit(esde.SYSTEMS, "/cores/azahar_libretro.so", "/libs/azahar.so")
    with pytest.raises(ScanError, match="n3ds's command 'Azahar' launches RetroArch with no /cores/"):
        esde.scan(read)


def test_a_system_outside_the_rom_folder_is_a_scanner_problem():
    read = edit(esde.SYSTEMS, "<path>%ROMPATH%/n64</path>", "<path>/sdcard/n64</path>")
    with pytest.raises(ScanError, match="n64's path '/sdcard/n64' isn't under %ROMPATH%"):
        esde.scan(read)


def test_an_unparsable_systems_file_is_a_scanner_problem():
    read = edit(esde.SYSTEMS, "</systemList>", "")
    with pytest.raises(ScanError, match=r"es_systems\.xml: not well-formed XML"):
        esde.scan(read)


def test_build_version_and_input():
    scan = esde.scan(tree())
    assert scan.facts.build == Build("org.es_de.frontend", None, None)
    assert scan.facts.version == "3.5.0"
    assert scan.facts.input == Input("by_guid", None)
    assert scan.where["build"] == f"{esde.CMAKE}:3"
    assert scan.where["version"] == f"{esde.VERSION}:4"
    assert scan.where["input"].startswith(f"{esde.INPUT_MANAGER}:")


def test_a_missing_file_is_a_scanner_problem():
    with pytest.raises(ScanError, match="es_find_rules.xml isn't in the source"):
        esde.scan(tree(**{esde.FIND_RULES: None}))


def test_where_covers_every_fact():
    scan = esde.scan(tree())
    expected = {"build", "version", "input"}
    expected |= {place_item(name) for name in scan.facts.places}
    expected |= {key_item(key.file, key.key) for key in scan.facts.keys}
    expected |= {system_item(name) for name in scan.facts.systems}
    assert set(scan.where) == expected
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_scan_esde.py`
Expected: FAIL at import (`cannot import name 'esde'`).

- [ ] **Step 3: Write the implementation**

Change `src/reap/scan/apps/__init__.py` to register the scanner (keep its docstring and shape; the dict gains
one entry):

```python
from reap.scan.apps import esde, retroarch

SCANNERS = {"retroarch": retroarch, "esde": esde}
```

Create `src/reap/scan/apps/esde.py`:

```python
"""ES-DE's scanner: its keys, places and systems, read from ES-DE's source.

At the release's commit it reads:
- es-core/src/Settings.cpp: every key (setDefaults, under the #ifs an Android build takes), its type and
  default, the keys ES-DE reads but never saves (settingsSkipSaving), and how es_settings.xml is written;
- es-core/src/ApplicationVersion.h and CMakeLists.txt: the version and the package;
- es-app/src/main.cpp and ANDROID.md: the data and ROM folders, which the closed first-run configurator has
  you pick in Android's folder picker. The code shows the calls into the configurator and the files ES-DE
  writes into both folders; the doc shows the defaults and the picker, so its sentences are checked word for
  word, and a reworded doc is a scanner problem for a maintainer to re-read;
- es-app/src/FileData.cpp, SystemData.cpp and GamelistFileParser.cpp: the ROM folder's source, the media
  folder's key, the gamelists and custom_systems folders, and the per-system alternativeEmulator key;
- es-core/src/InputManager.cpp: pads matched by SDL GUID;
- resources/systems/android/es_systems.xml and es_find_rules.xml: every system, its folder, its commands and
  their emulators' packages.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Callable

from reap.appdata import Alternative, Build, Command, Facts, Input, Key, Mover, Place, Scan, System, key_item, place_item, system_item
from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

SOURCE = "https://gitlab.com/es-de/emulationstation-de.git"
SETTINGS = "es-core/src/Settings.cpp"
VERSION = "es-core/src/ApplicationVersion.h"
CMAKE = "CMakeLists.txt"
MAIN = "es-app/src/main.cpp"
ANDROID_DOC = "ANDROID.md"
FILEDATA = "es-app/src/FileData.cpp"
SYSTEMDATA = "es-app/src/SystemData.cpp"
GAMELIST_PARSER = "es-app/src/GamelistFileParser.cpp"
INPUT_MANAGER = "es-core/src/InputManager.cpp"
SYSTEMS = "resources/systems/android/es_systems.xml"
FIND_RULES = "resources/systems/android/es_find_rules.xml"
CFG = "es_settings.xml"
GAMELIST = "gamelist.xml"

# The macros an Android build defines, and every macro Settings.cpp's #ifs may name; any other is a scanner problem.
# USE_OPENGLES is inferred: CMake links OpenGL ES 3 only when GLES is on and ANDROID, so the closed Gradle build passes it.
ANDROID_MACROS = frozenset({"__ANDROID__", "__linux__", "__unix__", "USE_OPENGLES"})
KNOWN_MACROS = ANDROID_MACROS | {"__IOS__", "__APPLE__", "_WIN64", "__FreeBSD__", "STEAM_DECK", "RETRODECK", "VIDEO_HW_DECODING"}

_TYPES = {"Bool": "bool", "Int": "int", "Float": "float", "String": "string"}
_MAP = re.compile(r'^\s*m(Bool|Int|Float|String)Map\["([^"]+)"\]\s*=\s*\{(.*)$')
_ANY_MAP = re.compile(r"^\s*m\w*Map\[")  # a key definition, which _MAP must read
_DIRECTIVE = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
_DEFINED = re.compile(r"defined\s*\(\s*(\w+)\s*\)")
_QUOTED = re.compile(r'"([^"]*)"')
_STRING_DEFAULT = re.compile(r'^"((?:[^"\\]|\\.)*)"\s*,')
_NUMBER = re.compile(r"^-?\d+(\.\d+)?f?$")
_ARITHMETIC = re.compile(r"^(?!.*\*\*)[\d\s()*+\-]+$")  # digits and + - *, never **
_PACKAGE = re.compile(r'ANDROID_APPLICATION_ID="([^"]+)"')
_VERSION = re.compile(r'#define PROGRAM_VERSION_STRING\s+"([^"]+)"')
_EMULATOR = re.compile(r"%EMULATOR_([^%]+)%")  # ES-DE's own rule names: PLAY!, M64PLUS-FZ, MAME4DROID-2024
_CORE = re.compile(r"/cores/([^/\s]+?)(?:_libretro_android|_libretro)\.so")  # mesen-s, bsnes-jg: a core may hold a hyphen
_ROMPATH = "%ROMPATH%/"
# What main.cpp calls into the closed configurator, and the sentences of ANDROID.md the two picks are read from.
_CONFIGURATOR = (
    "Android::checkConfigurationNeeded()",
    "Android::startConfigurator()",
    "Android::setDataDirectories()",
    "Android::setROMDirectory()",
    "Android::getCreateSystemDirectories()",
)
_DATA_PHRASES = ("define an application data directory", "placed in the _ES-DE_ directory in the root of your device's internal storage")
_ROMS_PHRASES = ("select a ROMs directory", "named _ROMs_", "Android file selector GUI")
_REOFFER = "rename either the ES-DE or ROMs directory as this will also trigger the configurator"
_SAVE_TOKENS = (
    '"/settings/es_settings.xml"',
    '(doc, mBoolMap, "bool")',
    '(doc, mIntMap, "int")',
    '(doc, mFloatMap, "float")',
    'doc.append_child("string")',
    'append_attribute("name")',
    'append_attribute("value")',
    "settingsSkipSaving.cbegin()",
)


def newest(cache: GitCache) -> Release:
    """The highest vN.N.N tag on GitLab; v1.0.0-alpha doesn't fit the pattern."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)\.(\d+)")


def is_secret(name: str) -> bool:
    """The scraper's user name and password, and the kiosk-mode passkey."""
    return "Password" in name or "Username" in name or name == "UIMode_passkey"


def scan(read: Callable[[str], str]) -> Scan:
    settings = read(SETTINGS).splitlines()
    where: dict[str, str] = {}
    keys: list[Key] = []
    _keys(settings, _skip_saving(settings), keys, where)
    main = read(MAIN).splitlines()
    filedata = read(FILEDATA).splitlines()
    systemdata = read(SYSTEMDATA).splitlines()
    places: dict[str, Place] = {}
    _data_and_roms(main, read(ANDROID_DOC).splitlines(), filedata, places, where)
    _settings_file(settings, places, where)
    _gamelists(systemdata, read(GAMELIST_PARSER).splitlines(), places, keys, where)
    _folders(filedata, systemdata, {key.key[0] for key in keys if key.file == CFG}, places, where)
    systems = _systems(read(SYSTEMS), read(FIND_RULES), where)
    build, where["build"] = _build(read(CMAKE).splitlines())
    version, where["version"] = _version(read(VERSION).splitlines())
    input, where["input"] = _input(read(INPUT_MANAGER).splitlines())
    return Scan(Facts(build, version, places, input, tuple(keys), systems), where)


# --- reading the source ------------------------------------------------------------------------------


def _find(lines: list[str], token: str, file: str, context: str) -> int:
    """The 1-based line of the first line holding `token`; its absence is a scanner problem."""
    for number, line in enumerate(lines, 1):
        if token in line:
            return number
    raise ScanError(f"{file}: {context} no longer has {token!r}")


def _method(lines: list[str], signature: str, file: str) -> tuple[int, int]:
    """0-based (start, end) of a method: its signature line to the next line that is a lone `}`."""
    for index, line in enumerate(lines):
        if line.strip() == signature:
            for end in range(index + 1, len(lines)):
                if lines[end].rstrip() == "}":
                    return index, end
            raise ScanError(f"{file}: {signature} never ends")
    raise ScanError(f"{file}: no {signature}")


def _strip_comment(line: str) -> str:
    """The line without a trailing // comment, leaving // inside a string alone."""
    quoted = False
    for index, char in enumerate(line):
        if char == '"' and (index == 0 or line[index - 1] != "\\"):
            quoted = not quoted
        elif not quoted and line.startswith("//", index):
            return line[:index]
    return line


def _condition(expression: str, number: int) -> bool:
    """Whether an Android build takes a #if. A macro the scanner doesn't know is a scanner problem."""

    def defined(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in KNOWN_MACROS:
            raise ScanError(f"{SETTINGS}:{number}: #if names {name}, which this scanner doesn't know")
        return " True " if name in ANDROID_MACROS else " False "

    text = _DEFINED.sub(defined, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
        raise ScanError(f"{SETTINGS}:{number}: can't read #if {expression.strip()}")
    try:
        return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
    except SyntaxError as exc:
        raise ScanError(f"{SETTINGS}:{number}: can't read #if {expression.strip()}") from exc


def _android_lines(lines: list[str], start: int, end: int) -> list[tuple[int, str]]:
    """(1-based line, text) of the lines an Android build compiles between two 0-based indices, following
    #if, #ifdef, #ifndef, #elif, #else and #endif."""
    stack: list[list[bool]] = []  # per open #if: [the enclosing branches hold, a branch was taken, this branch holds]
    out: list[tuple[int, str]] = []
    for index in range(start, end + 1):
        line, number = lines[index], index + 1
        directive = _DIRECTIVE.match(line)
        if directive is None:
            if all(level[2] for level in stack):
                out.append((number, line))
            continue
        word, rest = directive.group(1), directive.group(2)
        if word in ("if", "ifdef", "ifndef"):
            enclosing = all(level[2] for level in stack)
            if word != "if":
                rest = f"{'!' if word == 'ifndef' else ''}defined({rest.strip()})"
            holds = _condition(rest, number)
            stack.append([enclosing, holds, enclosing and holds])
        elif not stack:
            raise ScanError(f"{SETTINGS}:{number}: #{word} without #if")
        elif word == "elif":
            enclosing, taken, _ = stack[-1]
            holds = _condition(rest, number) and not taken
            stack[-1] = [enclosing, taken or holds, enclosing and holds]
        elif word == "else":
            enclosing, taken, _ = stack[-1]
            stack[-1] = [enclosing, True, enclosing and not taken]
        else:
            stack.pop()
    if stack:
        raise ScanError(f"{SETTINGS}: a #if in setDefaults never ends")
    return out


# --- keys --------------------------------------------------------------------------------------------


def _skip_saving(settings: list[str]) -> set[str]:
    """The keys ES-DE reads but never writes back: settingsSkipSaving."""
    start = _find(settings, "settingsSkipSaving {", SETTINGS, "the never-saved keys list")
    names: set[str] = set()
    for line in settings[start:]:
        text = _strip_comment(line)
        if "};" in text:
            return names
        names.update(_QUOTED.findall(text))
    raise ScanError(f"{SETTINGS}: settingsSkipSaving never ends")


def _default(kind: str, inner: str, number: int) -> str | None:
    """The first of the `{default, current}` pair, as ES-DE writes it to the file. An enum constant, which the
    file never holds, has no default."""
    inner = inner.strip()
    if kind == "string":
        match = _STRING_DEFAULT.match(inner)
        if match is None:
            raise ScanError(f"{SETTINGS}:{number}: can't read the string default {inner!r}")
        return match.group(1)
    first = inner.split(",")[0].strip()
    if kind == "bool":
        if first not in ("true", "false"):
            raise ScanError(f"{SETTINGS}:{number}: can't read the bool default {first!r}")
        return first
    if "::" in first:
        return None
    if _NUMBER.match(first):
        return first.rstrip("f")
    if _ARITHMETIC.match(first):
        try:
            return str(eval(first, {"__builtins__": {}}))  # digits, spaces, parentheses, * + - only
        except SyntaxError as exc:
            raise ScanError(f"{SETTINGS}:{number}: can't read the {kind} default {first!r}") from exc
    raise ScanError(f"{SETTINGS}:{number}: can't read the {kind} default {first!r}")


def _keys(settings: list[str], skip: set[str], keys: list[Key], where: dict[str, str]) -> None:
    """Every key setDefaults defines in an Android build, with its type and default."""
    start, end = _method(settings, "void Settings::setDefaults()", SETTINGS)
    found: dict[str, int] = {}
    pending: tuple[int, str, str, str] | None = None  # (line, kind, name, the text after `{`) across lines
    for number, raw in _android_lines(settings, start, end):
        line = _strip_comment(raw)
        if pending is None:
            match = _MAP.match(line)
            if match is None:
                if _ANY_MAP.match(line):
                    raise ScanError(f"{SETTINGS}:{number}: can't read this key definition")
                continue
            pending = (number, match.group(1), match.group(2), match.group(3))
        else:
            pending = (pending[0], pending[1], pending[2], pending[3] + " " + line.strip())
        first, kind, name, text = pending
        if "}" not in text:
            continue
        pending = None
        if name in found:
            raise ScanError(f"{SETTINGS}:{first}: {name} is defined twice in an Android build")
        found[name] = first
        keys.append(Key(CFG, (name,), _TYPES[kind], _default(_TYPES[kind], text[: text.index("}")], first), secret=is_secret(name), saved=name not in skip))
        where[key_item(CFG, (name,))] = f"{SETTINGS}:{first}"
    if pending is not None:
        raise ScanError(f"{SETTINGS}:{pending[0]}: the definition of {pending[2]} never closes")
    if not found:
        raise ScanError(f"{SETTINGS}: no keys found in setDefaults")


# --- places ------------------------------------------------------------------------------------------


def _data_and_roms(main: list[str], doc: list[str], filedata: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The two folders the closed configurator has you pick: the code's calls into it and the files it writes
    into them are checked in main.cpp, the defaults and the picker in ANDROID.md's sentences."""
    for token in _CONFIGURATOR:
        _find(main, token, MAIN, "the start-up")
    _find(main, '"/settings/es_settings.xml"', MAIN, "the start-up")
    _find(main, 'getROMDirectory() + ".nomedia"', MAIN, "the start-up")
    _find(filedata, "return AndroidVariables::sROMDirectory;", FILEDATA, "getROMDirectory")
    context = "the configurator's description"
    data_line = min(_find(doc, phrase, ANDROID_DOC, context) for phrase in _DATA_PHRASES)
    roms_line = min(_find(doc, phrase, ANDROID_DOC, context) for phrase in _ROMS_PHRASES)
    _find(doc, _REOFFER, ANDROID_DOC, context)
    picker = (Mover("picker", kept="grant"),)
    places["data"] = Place("folder", purpose="data", at=(Alternative("shared", "ES-DE"),), moved_by=picker, marker="settings/es_settings.xml")
    where[place_item("data")] = f"{ANDROID_DOC}:{data_line}"
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=picker, marker=".nomedia")
    where[place_item("roms")] = f"{ANDROID_DOC}:{roms_line}"


def _settings_file(settings: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """es_settings.xml, as saveFile writes it: one element per key named after its type, with name and value."""
    start, end = _method(settings, "void Settings::saveFile()", SETTINGS)
    body = settings[start : end + 1]
    for token in _SAVE_TOKENS:
        _find(body, token, SETTINGS, "saveFile")
    places[CFG] = Place("file", format="es_settings_xml", keys_from="own", at=(Alternative("data", "settings/es_settings.xml"),))
    where[place_item(CFG)] = f"{SETTINGS}:{start + _find(body, _SAVE_TOKENS[0], SETTINGS, 'saveFile')}"


def _gamelists(systemdata: list[str], parser: list[str], places: dict[str, Place], keys: list[Key], where: dict[str, str]) -> None:
    """One gamelist.xml per system under the data folder, holding the system's alternativeEmulator label."""
    line = _find(systemdata, '"/gamelists/"', SYSTEMDATA, "getGamelistPath")
    _find(systemdata, '"/gamelist.xml"', SYSTEMDATA, "getGamelistPath")
    key_line = _find(parser, 'doc.child("alternativeEmulator")', GAMELIST_PARSER, "the gamelist parser")
    for token in ('child("label")', 'prepend_child("alternativeEmulator")'):
        _find(parser, token, GAMELIST_PARSER, "the gamelist parser")
    places[GAMELIST] = Place(
        "file", format="es_gamelist_xml", keys_from="own", scope="system", layering="first", at=(Alternative("data", "gamelists/{system}/gamelist.xml"),)
    )
    where[place_item(GAMELIST)] = f"{SYSTEMDATA}:{line}"
    key = ("alternativeEmulator", "label")
    keys.append(Key(GAMELIST, key, "enum", values_from="systems"))
    where[key_item(GAMELIST, key)] = f"{GAMELIST_PARSER}:{key_line}"


def _folders(filedata: list[str], systemdata: list[str], cfg_keys: set[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The media folder, moved by the key MediaDirectory, and the custom_systems folder, both under data."""
    if "MediaDirectory" not in cfg_keys:
        raise ScanError(f"{SETTINGS}: no MediaDirectory key, which moves the media folder")
    line = _find(filedata, 'getString("MediaDirectory")', FILEDATA, "getMediaDirectory")
    _find(filedata, '"/downloaded_media/"', FILEDATA, "getMediaDirectory")
    places["downloaded_media"] = Place("folder", at=(Alternative("data", "downloaded_media"),), moved_by=(Mover("key", CFG, ("MediaDirectory",)),))
    where[place_item("downloaded_media")] = f"{FILEDATA}:{line}"
    line = _find(systemdata, '"/custom_systems"', SYSTEMDATA, "the custom systems folder")
    places["custom_systems"] = Place("folder", at=(Alternative("data", "custom_systems"),))
    where[place_item("custom_systems")] = f"{SYSTEMDATA}:{line}"


# --- systems -----------------------------------------------------------------------------------------


def _xml(text: str, file: str) -> ET.Element:
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScanError(f"{file}: not well-formed XML ({exc})") from exc


def _rules(text: str) -> dict[str, tuple[str, ...]]:
    """Each find rule's name and its Android packages, in ES-DE's order of preference."""
    root = _xml(text, FIND_RULES)
    if root.tag != "ruleList":
        raise ScanError(f"{FIND_RULES}: the root is {root.tag}, not ruleList")
    rules: dict[str, tuple[str, ...]] = {}
    for emulator in root.findall("emulator"):
        name = emulator.get("name")
        if not name:
            raise ScanError(f"{FIND_RULES}: an emulator has no name")
        packages: list[str] = []
        for rule in emulator.findall("rule"):
            if rule.get("type") != "androidpackage":
                continue
            for entry in rule.findall("entry"):
                package = (entry.text or "").strip().split("/")[0]
                if package and package not in packages:
                    packages.append(package)
        rules[name] = tuple(packages)
    if not rules:
        raise ScanError(f"{FIND_RULES}: no emulators")
    return rules


def _systems(systems_text: str, rules_text: str, where: dict[str, str]) -> dict[str, System]:
    """Every system in es_systems.xml: its folder under the ROM folder and its labelled commands. A PLACEHOLDER
    command has no label and is left out, so a system ES-DE lists but can't launch has no commands."""
    root = _xml(systems_text, SYSTEMS)
    if root.tag != "systemList":
        raise ScanError(f"{SYSTEMS}: the root is {root.tag}, not systemList")
    rules = _rules(rules_text)
    lines = systems_text.splitlines()
    systems: dict[str, System] = {}
    for element in root.findall("system"):
        name = (element.findtext("name") or "").strip()
        path = (element.findtext("path") or "").strip()
        if not name:
            raise ScanError(f"{SYSTEMS}: a system has no name")
        if not path.startswith(_ROMPATH):
            raise ScanError(f"{SYSTEMS}: {name}'s path {path!r} isn't under %ROMPATH%")
        if name in systems:
            raise ScanError(f"{SYSTEMS}: {name} is listed twice")
        commands: list[Command] = []
        for command in element.findall("command"):
            label = command.get("label")
            if label is None:
                continue
            text = command.text or ""
            emulator = match.group(1) if (match := _EMULATOR.search(text)) else None
            if emulator is not None and emulator not in rules:
                raise ScanError(f"{SYSTEMS}: {name}'s command {label!r} uses %EMULATOR_{emulator}%, which {FIND_RULES} has no rule for")
            core = _CORE.search(text)
            if emulator == "RETROARCH" and core is None:
                raise ScanError(f"{SYSTEMS}: {name}'s command {label!r} launches RetroArch with no /cores/<core>_libretro… .so")
            commands.append(Command(label, emulator, rules.get(emulator, ()) if emulator else (), core.group(1) if core else None))
        systems[name] = System(path[len(_ROMPATH) :], tuple(commands))
        where[system_item(name)] = f"{SYSTEMS}:{_find(lines, f'<name>{name}</name>', SYSTEMS, 'the system list')}"
    if not systems:
        raise ScanError(f"{SYSTEMS}: no systems")
    return systems


# --- build, version, input ---------------------------------------------------------------------


def _build(cmake: list[str]) -> tuple[Build, str]:
    """The package CMake compiles in. ES-DE's Android build files are closed, so there is no flavor and no
    target SDK to read; the APK carries them."""
    for number, line in enumerate(cmake, 1):
        match = _PACKAGE.search(line)
        if match:
            return Build(match.group(1), None, None), f"{CMAKE}:{number}"
    raise ScanError(f"{CMAKE}: no ANDROID_APPLICATION_ID")


def _version(header: list[str]) -> tuple[str, str]:
    for number, line in enumerate(header, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{VERSION}:{number}"
    raise ScanError(f"{VERSION}: no PROGRAM_VERSION_STRING")


def _input(input_manager: list[str]) -> tuple[Input, str]:
    """ES-DE matches a pad by its SDL GUID, with SDL's mapping database. It has no hotkey modifier."""
    line = _find(input_manager, 'find_child_by_attribute("inputConfig", "deviceGUID"', INPUT_MANAGER, "loadInputConfig")
    _find(input_manager, '"/settings/es_input.xml"', INPUT_MANAGER, "getConfigPath")
    return Input("by_guid", None), f"{INPUT_MANAGER}:{line}"
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/test_scan_esde.py`
Expected: 28 passed.

- [ ] **Step 5: Add the scanner to `docs/architecture.md`**

Change the `scan/apps/` Modules row to: ``| `scan/apps/` | one scanner per app (`retroarch`, `esde`), registered in `SCANNERS` | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |``. In the Testing seams table, the `app source` row's last cell becomes: ``tests/test_scan_retroarch.py` and `tests/test_scan_esde.py`: `read` over a made-up source tree``.

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; Task 1's count + 28.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/esde.py src/reap/scan/apps/__init__.py tests/test_scan_esde.py docs/architecture.md
git commit -m "feat: ES-DE's scanner: its keys, its picked folders, and the systems it launches"
```

### Task 3: Store ES-DE's scan

This is the scanner's first real run. It fetches ES-DE's source from GitLab, so it needs the network.

**Files:**
- Create (generated by `accept`): `src/reap/data/apps/esde.scan.json`, `src/reap/data/apps/esde.yaml`
- Modify: `docs/topics/scanning.md` (the Starting facts row for ES-DE), `docs/topics/devices.md` (check results)
- Modify: the implementer's task file, for the comparison with the earlier facts

**Interfaces:**
- Consumes: everything from Tasks 1 and 2.
- Produces: ES-DE's stored scan (204 keys in 6 places, 195 systems, at v3.5.0) and mapping, which impl-07
  (raw-key validation, the mapping's schema) and the ES-DE route (impl-09, through the copy-library
  dependency) build on. The mapping holds `reviewed` and `settings: {}` only: no system table is copied in.

- [ ] **Step 1: Scan ES-DE**

Run, from the worktree root: `uv run python -m reap.scan apps scan esde`
Expected, for v3.5.0:

```text
esde v3.5.0 (50e4b60) against no stored scan
  No stored scan yet: 204 keys in 6 places, with 195 systems. Accept to store them.
```

That adds up as 203 `es_settings.xml` keys (119 bool, 29 int, 55 string: `setDefaults`' 214 keys less the 11
compiled out on Android) plus the one `gamelist.xml` key; the places `data`, `roms`, `es_settings.xml`,
`gamelist.xml`, `downloaded_media`, `custom_systems`; and the 195 systems of `es_systems.xml`, 12 of them with
no command (the placeholders). If ES-DE has tagged a newer `vN.N.N` since, the release and numbers differ:
record what you got in the task file.

A failure here is a scanner problem with the real source. Fix the scanner and its test on a made-up tree in
the new shape, then rerun. If one round of fixing doesn't settle it, stop and report what's unknown.

- [ ] **Step 2: Compare with the earlier facts**

The earlier project recorded 211 ES-DE keys in
`/Users/andy/Projects/retro-emulation-scripts/discovered/apps/esde.json` (`settings`, each with a name, a type and
a file). Compare with a short script in your scratch folder, run with `python -I` from outside that repository,
passing both file paths as arguments (the scan's keys come from `src/reap/data/apps/esde.scan.json` after Step 3,
or from a scan written to a scratch file; simplest is to run the script after Step 3). Write in the task file how
many keys each side has, which names are only on one side, and why. These are the expected differences, to check
rather than assume:

- **only in the earlier data, 12:** the 11 keys compiled out on Android (`AntiAliasing`, `DisplayIndex`,
  `ApplicationUpdaterPrereleases`, `HideTaskbar`, `RunInBackground`, `VideoHardwareDecoding`,
  `DisableComposition`, `ShowQuitMenu`, `ImporterStripSpecialChars`, `ROMDirectory`, `UserThemeDirectory`), which
  that project read without evaluating `#if`; and `ScrapeControllers`, a commented-out line;
- **only in the scan's `es_settings.xml`, 4:** the keys v3.5.0 added since the earlier v3.4.1 scan
  (`CustomEventScriptsBrowsingNonBlocking`, `RetroArchCoreQueryExperimental`, `RetroArchSAFMode`,
  `SplashScreenProgressBarColor`);
- the `gamelist.xml` key, which the earlier data had no place for.

That's 211 − 12 + 4 = 203 `es_settings.xml` keys. Every other earlier key is in the scan, with the same type.
The earlier data's `ROMDirectory` mapping for the ROM folder was wrong for Android: the folder has no key there.

Record in the task file, for the ES-DE route (impl-09): with `LegacyGamelistFileLocation` on (bool, default false)
and `<ROM folder>/<system>/gamelist.xml` present, ES-DE reads that file instead of the data folder's
(`SystemData.cpp:1719-1730`), a condition the schema's `when: key` can't fully express; and that the 12 unlabelled
commands are all `PLACEHOLDER %ROM%`.

Also check copy-library's layout against the scan, read-only, the same way (`/Users/andy/Projects/retro-emulation-library-copy/layouts/esde.json`,
`systems.<system>.rom_dirs`): every one of its 49 folder names must be a system name in the scan's `systems`.
Record the result; a folder that isn't is a question for the user, not something to change here.

If a group differs in a way that shows the scanner missing real keys, fix the scanner before accepting.

- [ ] **Step 3: Accept**

Run: `uv run python -m reap.scan apps accept esde`
Expected: `esde: accepted v3.5.0 (50e4b60): 204 keys in 6 places`.
`src/reap/data/apps/esde.scan.json` and `esde.yaml` now exist. The mapping holds the `reviewed` line and
`settings: {}`; its routes are later work, with the user, and the system table comes through copy-library.

Check the stored scan by eye: `format` is 2; `build` is `{"package": "org.es_de.frontend", "flavor": null,
"target_sdk": null}`; `input` is `{"autodetect": "by_guid", "modifier": null}`; `data` and `roms` are moved by
`{"by": "picker", "kept": "grant"}` with the markers `settings/es_settings.xml` and `.nomedia`; `gamelist.xml`
has `"scope": "system"`; the three secrets (`ScraperPasswordScreenScraper`, `ScraperUsernameScreenScraper`,
`UIMode_passkey`) carry `"secret": true`; 26 keys carry `"saved": false`; `systems` has 195 entries, `n64`'s first
command is `Mupen64Plus-Next` with core `mupen64plus_next_gles3`, and `ps2` has both `NetherSX2 (Standalone)` and
`AetherSX2 (Standalone)` on the `NETHERSX2` rule.

- [ ] **Step 4: Check that the scan is deterministic**

Run: `uv run python -m reap.scan apps scan esde --reviewed`
Expected: `esde v3.5.0: reproduces the stored scan`.

Run: `uv run python -m reap.scan apps scan esde`
Expected: the report ends with `No change.`

Run: `uv run python -m reap.scan apps scan retroarch --reviewed`
Expected: `retroarch v1.22.2: reproduces the stored scan` (the format-2 file from Task 1 still holds).

- [ ] **Step 5: Record the facts in the docs**

In `docs/topics/scanning.md`, "Starting facts", replace ES-DE's row with:

``| ES-DE | `es_settings.xml` in `<data>/settings`; the data folder (`ES-DE`) and the ROM folder (`ROMs`) are each picked in Android's folder picker at first run, kept in the system's grant table | file | all-files access; no ROM folder key on Android; no hotkeys. Scanned 2026-10-14 |``

In `docs/topics/devices.md`, "Results", add rows in the table's form:

``| 15 | passed: `dumpsys activity permissions` lists each app's persisted picker grants under its uid: ES-DE's data folder (`primary:ES-DE`) and ROM folder (`75D7-DC5F:ROMs`), and Azahar's, Cemu's and DuckStation's picked folders | the Thor, Android 13, 2026-10-14 |``
``| 15 | passed: right after ES-DE's first-run wizard (all-files access, then Android's folder picker for the data folder and for the ROM folder, each any folder, each with a persistable grant, then an optional "create system directories" step), the two grants `6AA3-1574:ES-DE` and `6AA3-1574:ROMs` appeared under ES-DE's uid; nothing was created under `Android/data`, and an existing data folder with `settings/es_settings.xml` was accepted as is | the Nova, Android 13, 2026-10-14 |``

In the open checks table, check 10's text ends with a sentence that ES-DE's use of `SDCARD`/`EXTERNAL` is
settled: add ``ES-DE never passes `SDCARD` or `EXTERNAL`: every RetroArch command in its `es_systems.xml`
passes `CONFIGFILE` (`Android/data/<pkg>/files/retroarch.cfg`), read from the source on 2026-10-14.`` to the end
of that row's "what reap does" cell. Check 15's "what reap does" cell becomes: ``reap reads a picker-moved place's
folder from the grant table where the stored scan says `kept: grant`, and uses the marker where the pick is
private ([writing.md](writing.md#where-a-place-is-now)).``

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass. The data files change no test, because nothing reads them yet; `tests/test_docs_terms.py`
must stay green.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/data/apps/esde.scan.json src/reap/data/apps/esde.yaml docs/topics/scanning.md docs/topics/devices.md tasks/
git commit -m "feat: ES-DE's stored scan, from v3.5.0"
```

---

## After the run

- Copy the uncommitted `tasks/` and `plans/` files to the main checkout, and ask the user before removing the
  worktree. Merging needs the user's word.
- Next, per `plans/2026-10-13-app-configuration.md` phase 3: PPSSPP's scanner (an `sdk` range, a `picker` kept
  privately), then melonDS's (`beside_rom`, two `bios` places, private preferences). The schema stays unstable
  until both reproduce; a bump re-accepts RetroArch and ES-DE in the same change.

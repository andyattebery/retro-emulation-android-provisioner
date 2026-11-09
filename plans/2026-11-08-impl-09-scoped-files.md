# impl-09: per-core and per-system files, and ES-DE's per-system emulator

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the settings step writes RetroArch's per-core and per-system override files (`cores.<core>.settings`,
`systems.<system>.settings`) and ES-DE's emulator for each enabled system (`systems.<system>.emulator`), each scoped
file expanded from its stored place, created when it isn't there, and read back; with the two facts those need stored
as data: each core's `library_name` (`reap-scan cores`) and each system's folder under `folders.roms` (`reap-scan
folders import`).

**Architecture:** a scoped place yields one file *instance* per scope value (`Scoped`, the placeholder values that fill
its path), threaded through `locate`, `Reads`, `KeyChange`, `FileWork` and the step's plan-to-apply matching. The
wanted values come from `effective(core=…, system=…)` re-targeted to the scoped place that takes its keys from the
file the mapping writes, and from a frontend's `emulator` block resolved against its stored `systems`. Two new data
files under `src/reap/data/`: `cores/<core>.scan.json` (generated) and `folders.json` (imported). Every app is data:
the step names no app, package or file.

**Tech stack:** Python 3.11+, stdlib only, pytest, `FakeDevice`. `reap-scan` tasks need `git` 2.45+ and the network.

**Spec:** `plans/2026-11-08-impl-09-design.md` (the design view, accepted 2026-11-08: decisions 1–11 as recommended,
6 open), on `docs/topics/writing.md` "ES-DE and RetroArch's cores" and "Places", `docs/topics/settings.md` "Overrides",
`docs/topics/scanning.md` "Files per core, folder, game or system", "Systems", "Cores", `docs/architecture.md`.

## Running this plan (for a fresh session)

Subagent-driven on a branch, as impl-02..08 ran (design decision 11). Memory notes `plan-execution-mode`,
`subagent-models`, `git-main-useful-commits`, `lean-verification-no-rituals`, `worktree-removal-keeps-docs` apply.

1. **Read first:** this plan and its spec; writing.md, settings.md, scanning.md (Places, Systems, Cores, the mapping),
   architecture.md; `src/reap/appdata.py` (`Place`, `Alternative`, `Condition`, `Key`, `Facts`, `System`, `Command`,
   `Mapping`, `check_mapping`, `Apps`, `find_key`, `own_files`, `dump_stored`, `_write_atomic`); `src/reap/settings/`
   (all six modules); `src/reap/scan/cli.py`, `compare.py`, `gitcache.py`, `tree.py`, `apps/esde.py`, `apps/cpp.py`;
   `src/reap/config/settings.py`, `validate.py` (`_check_options`); `tests/fakes.py`, `tests/test_settings_step.py`
   (`nova_device`, `bench`, `planned`, `install`, `key_of`), `tests/test_scan_cli.py` (`FakeCache`, `run`),
   `tests/test_builtin_data.py`. The run's working doc: `tasks/2026-11-08-impl-09-run.md` (create it; stamps from
   `date "+%Y-%m-%d %H:%M %Z"`, never from memory).
2. **Branch and worktree:** `EnterWorktree` named `impl-09-scoped-files`, then `git branch -m impl-09-scoped-files`
   inside. Baseline: 1086 collected, all passing but 1 skipped, on both Pythons at `main` `959a846` or later.
3. **SDD workspace by hand** under `.superpowers/sdd/impl-09-scoped-files/` (the guard refuses the skill's scripts):
   `mkdir`, a `plan-path` marker, `.gitignore` with `*`, a `progress.md` ledger. Briefs cut with `sed -n` by this
   plan's line ranges; review packages are three plain `git log/diff` redirects. Keep the word "git" out of heredoc
   prose fed to python.
4. **Pre-flight first:** one read-only Opus 5.5 subagent applies the plan's code in a scratch copy under the
   scratchpad, runs the suite there, and reports Critical/Important/Minor findings against the plan text; rule on each
   in the ledger and edit the plan (worktree and main checkout, by `cp`) before Task 1. Budget it as a task. Its brief
   lists the backlog lines this plan takes (138–142, 162–164, 157–158) and asks it to check the 24 core `Spec`s of
   Task 5 against each repository with `git ls-remote` (branch exists) and one `git archive`/raw read of the named
   file (the file exists and holds `retro_get_system_info`).
5. **Per task:** a fresh Opus 5.5 implementer with the task's brief (its own task file
   `tasks/<date>-impl-09-task-N-<name>.md`, which it `git add`s by name, never `tasks/`); a fresh Opus 5.5 reviewer on
   the task's diff; fix rounds as needed (cap 5). Commits per task are authorized by the user's choice of this method
   for this plan, subject line only. Counts in briefs are expectations, not limits.
6. **Tasks 5–7 can be cut** to a plan of their own by the user's word (design decision 1); Tasks 1–4 and 8 stand alone.
   Task 6 needs the network and `git`; Task 4's last steps do too.
7. **Whole-branch review** (Opus 5.5) after the last task; a fix wave if needed; the ledger appended to the run's task
   file; the task file copied to the main checkout; the session reports. **Merging waits on the user**; so does
   removing the worktree. `git merge-tree --write-tree main impl-09-scoped-files` first.
8. **After the merge, the device step is the user's** (memory `device-steps-wait-for-ready`): the design's "After the
   merge, on the Nova".

## Global Constraints

- Layers (`docs/architecture.md`, enforced by `tests/test_architecture.py`): `reap.scan` stays at layer 3 and grows two
  modules, `cores.py` and `folders.py`; `reap.settings` stays at layer 5. No new unit, so the layer table is unchanged;
  the module table gains rows (Task 8).
- The suite stays green on both Pythons: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- Commit messages: a subject line only, no trailers.
- The step is data-driven: no app key, package, file name, system id or core id appears in `reap.settings`. The
  folder table and the core facts reach it through `Apps`.
- Every device path in a shell command goes through `shlex.quote`. A `library_name` may hold spaces (`Genesis Plus GX`).
- reap deletes nothing: no key is removed from a file, no file is removed. A scoped file that isn't there is created,
  once the app's own unscoped files are there; an unscoped own-keys file never is (writing.md "Files that don't exist
  yet" stands).
- Only the managed keys change in a file; every other byte stays. Written by push, `cp` into the file, read back.
- Stored data is generated only: `data/cores/*.scan.json` and `data/folders.json` are written by `reap-scan` and
  refused when edited by hand, as the stored scans are.
- Docs hold current facts only; spec Status first, then the topic docs.

## Review Focus

1. A `library_name` with spaces or a hyphen (`Genesis Plus GX`, `Beetle PCE Fast`, `Mesen-S`) in a path: quoted in
   every shell command, shown unquoted in the plan line, found by `ls -A1`. (Task 7)
2. `retroarch.cfg` without the `auto_overrides_enable` line: the stored default is `"true"`, so the override places
   hold; today `_holds` compares an absent key as `None` and they wouldn't. (Task 3)
3. An ES-DE system whose wanted emulator no command launches (`systems.nintendo_snes.emulator: ppsspp`), or a system
   with no commands: one note, no file. (Task 4)
4. Two systems on one core (`nintendo_game_boy` and `nintendo_game_boy_color` on `gambatte`) with different
   `systems.<s>.settings`: two folder files under one core folder, and no core file unless `cores.gambatte.settings`
   is set or the core file exists. (Task 7)
5. A scoped file that is there but can't be read (`[ -f ] && [ -r ]` fails while the path exists): that instance's
   problem, the app's other files written. (Task 3)

---

### Task 1: the folder table (`reap-scan folders import`, `data/folders.json`)

**Files:**
- Create: `src/reap/scan/folders.py`, `src/reap/data/folders.json` (by running the import)
- Modify: `src/reap/appdata.py` (`Folders`, `FOLDERS_FORMAT`, `dump_folders`, `save_folders`, `load_folders`,
  `Apps.folders`), `src/reap/scan/cli.py` (the `folders` part)
- Test: `tests/test_appdata.py`, `tests/test_scan_cli.py`, `tests/test_builtin_data.py`

**Interfaces:**
- Produces, in `reap.appdata`:
  - `FOLDERS_FORMAT = 1`.
  - `@dataclass(frozen=True) class Folders: layout: str; reviewed: dict[str, Any]; folders: dict[str, str]`.
    `__post_init__`: every key and value non-empty text; a value holds no `/`; `reviewed` is a dict.
  - `dump_folders(f: Folders) -> str`: the JSON text, fixed order (`format`, `source: {layout, reviewed}`, `folders`
    sorted, one per line), ending in `\n`. `save_folders(data_dir: Path, f: Folders) -> None` via `_write_atomic`.
  - `load_folders(data_dir: Path) -> Folders | None`: None when `data_dir / "folders.json"` is absent; `ConfigError`
    when the format isn't `FOLDERS_FORMAT` ("…; import the layout again"), or the text isn't exactly `dump_folders`'s.
  - `Apps.folders() -> dict[str, str]`: `load_folders(self.apps_dir.parent)`'s `folders`, loaded once; `{}` when absent.
- Produces, in `reap.scan.folders`:
  - `read_layout(path: Path, systems: set[str]) -> Folders`: reads the JSON at `path`; refuses (`ScanError`) a file
    that isn't a JSON object, lacks `systems`, `label` or `reviewed`, whose `systems` keys aren't exactly `systems`
    (the message names the missing and the extra ones), or any entry whose `rom_dirs` isn't a one-element list of
    text. `layout` is the file's stem (`esde`).
  - `check_against_scan(folders: Folders, stored: StoredScan | None) -> list[str]`: for a frontend's stored scan with
    `systems`, each folder that is no system's `folder` there, as `"<system>: <folder> isn't a system of <app>"`;
    `[]` with no scan.
- Produces, in `reap.scan.cli`: `reap-scan folders import PATH [--frontend APP]` (default `esde`): reads reap's system
  ids from `data_dir / "defaults.yaml"`, `read_layout`, `check_against_scan` with `load_stored(data_dir / "apps",
  frontend)`, refuses on any problem, else `save_folders` and prints
  `folders: imported <n> systems from <path> (<label>, reviewed <release>)`.

- [ ] **Step 1: Write the failing tests** in `tests/test_appdata.py`:

```python
def test_folders_round_trip_and_refuse_a_hand_edit(tmp_path):
    f = Folders("esde", {"release": "v3.5.0"}, {"nintendo_snes": "snes", "sony_playstation": "psx"})
    save_folders(tmp_path, f)
    assert load_folders(tmp_path) == f
    text = (tmp_path / "folders.json").read_text()
    assert text.index('"nintendo_snes"') < text.index('"sony_playstation"') and text.endswith("\n")
    (tmp_path / "folders.json").write_text(text.replace('"snes"', '"sfc"'))
    assert load_folders(tmp_path) == Folders("esde", {"release": "v3.5.0"}, {"nintendo_snes": "sfc", "sony_playstation": "psx"})  # same form, loads
    (tmp_path / "folders.json").write_text(text + "\n")
    with pytest.raises(ConfigError, match="edited by hand"):
        load_folders(tmp_path)

def test_folders_refuse_a_slash_and_an_empty_name():
    with pytest.raises(ValueError):
        Folders("esde", {}, {"nintendo_snes": "roms/snes"})
    with pytest.raises(ValueError):
        Folders("esde", {}, {"": "snes"})

def test_apps_folders_is_empty_without_the_file(tmp_path):
    (tmp_path / "apps").mkdir()
    assert Apps(tmp_path / "apps").folders() == {}
```

and in `tests/test_scan_cli.py` (a `data/` under `tmp_path` with a `defaults.yaml` of two systems and no apps):

```python
LAYOUT = {"format": 6, "label": "ES-DE", "reviewed": {"release": "v3.5.0", "commits": {}}, "roms": "{dst}/ROMs/{dir}",
          "systems": {"nintendo_snes": {"rom_dirs": ["snes"]}, "sony_playstation": {"rom_dirs": ["psx"]}}}

def test_folders_import_writes_the_table(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation"]); layout = write_json(tmp_path / "esde.json", LAYOUT)
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout))
    assert code == 0 and out == f"folders: imported 2 systems from {layout} (ES-DE, reviewed v3.5.0)\n"
    assert load_folders(tmp_path / "data").folders == {"nintendo_snes": "snes", "sony_playstation": "psx"}

def test_folders_import_refuses_a_system_set_that_differs(tmp_path):
    write_defaults(tmp_path, ["nintendo_snes", "sony_playstation", "sega_cd"])
    layout = write_json(tmp_path / "esde.json", {**LAYOUT, "systems": {**LAYOUT["systems"], "atari_2600": {"rom_dirs": ["atari2600"]}}})
    code, out, err = run(tmp_path, FakeCache({}), "folders", "import", str(layout))
    assert code == 1 and "missing sega_cd" in err and "extra atari_2600" in err and not (tmp_path / "data" / "folders.json").exists()

def test_folders_import_refuses_two_rom_dirs(tmp_path): ...  # rom_dirs ["snes", "sfc"] -> code 1, err names nintendo_snes

def test_folders_import_refuses_a_folder_the_frontend_doesnt_list(tmp_path):
    # a stored esde scan in data/apps with systems {"snes": ...} only: psx isn't a system -> code 1, err "sony_playstation: psx isn't a system of esde"
```

and in `tests/test_builtin_data.py`:

```python
def test_the_folder_table_covers_the_49_systems_with_esde_system_names():
    builtin = load_builtin()
    folders = builtin.apps.folders()
    assert set(folders) == system_ids(builtin) and len(set(folders.values())) == 49
    systems = builtin.apps.stored("esde").facts.systems
    assert all(folder in systems and systems[folder].folder == folder for folder in folders.values())
```

- [ ] **Step 2: Run them to verify they fail** (`uv run pytest tests/test_appdata.py tests/test_scan_cli.py tests/test_builtin_data.py -q -k folders`): ImportError / `folders` not a part.
- [ ] **Step 3: Implement** `Folders`, `dump_folders`, `save_folders`, `load_folders`, `Apps.folders` in `appdata.py` (beside the controller facts' writer; `load_folders` follows `load_controller`'s refusals), `reap/scan/folders.py`, and the `folders` part in `cli.py` (`_folders(args, data_dir, out, err)` beside `_models`; `data` for tests as for `apps`).
- [ ] **Step 4: Run the import on the real layout:** `uv run reap-scan folders import /Users/andy/Projects/retro-emulation-library-copy/layouts/esde.json` → `src/reap/data/folders.json`, 49 systems. Then the whole suite on both Pythons.
- [ ] **Step 5: Commit:** `git add src/reap/appdata.py src/reap/scan/folders.py src/reap/scan/cli.py src/reap/data/folders.json tests/test_appdata.py tests/test_scan_cli.py tests/test_builtin_data.py tasks/<this task's file>` and commit `The folder table: reap-scan folders import, data/folders.json, Apps.folders`.

### Task 2: the `es_gamelist_xml` format handler

**Files:**
- Modify: `src/reap/settings/formats.py` (`_EsGamelistXml`, `FORMATS_HANDLED`, `_HANDLERS`'s annotation widened to the
  `_Lines`-based handler), `src/reap/appdata.py` (`_LINE_FORMATS` gains `es_gamelist_xml`: a raw value with a line break is
  refused for it too, and `test_every_handled_format_refuses_a_raw_line_break` stays green)
- Test: `tests/test_settings_formats.py`

**Interfaces:**
- Produces: `FORMATS_HANDLED = ("retroarch_cfg", "ini", "es_settings_xml", "es_gamelist_xml")`. The handler reads the
  one key `("alternativeEmulator", "label")`; `set` with a value holding `\n` or `\r` raises
  `FormatError("es_gamelist_xml: the value for alternativeEmulator/label can't hold a line break")`, as the Document
  protocol says. A non-empty gamelist without `<gameList>` is listed by `plan` (it parses) and fails in `apply`, where
  `set` raises inside `rewrite`; that is accepted, the outcome names the file.
  - `get`: the text of `<label>` inside `<alternativeEmulator>`, whether the element is at the top level or a direct
    child of `<gameList>`, on one line or three, unescaped (the five entities); `None` when absent. Any other key: `None`.
  - `set` on another key raises `FormatError("es_gamelist_xml holds one key, alternativeEmulator/label")`.
  - `set` with the element present rewrites the label's text in place, keeping the line's indentation and ending.
  - `set` with the element absent inserts, before the first line holding `<gameList` (with the file's newline):
    `<alternativeEmulator>`, `\t<label>{escaped}</label>`, `</alternativeEmulator>`. A non-empty file without a
    `<gameList` line raises `FormatError("es_gamelist_xml: no <gameList> element")`.
  - `set` on empty bytes renders `<?xml version="1.0"?>\n<alternativeEmulator>\n\t<label>V</label>\n</alternativeEmulator>\n<gameList />\n`
    (the design's schema; LF endings).
  - `keys()`: `[("alternativeEmulator", "label")]` when present, else `[]`. `render()` of an unchanged document is the
    input bytes.
  - Parsing never fails: a gamelist holds games reap doesn't read; only the two shapes above are followed.

- [ ] **Step 1: Write the failing tests** in `tests/test_settings_formats.py`:

```python
GAMELIST = b'<?xml version="1.0"?>\n<alternativeEmulator>\n\t<label>Snes9x 2010</label>\n</alternativeEmulator>\n<gameList>\n\t<launchOnOtherScreen>false</launchOnOtherScreen>\n\t<game>\n\t\t<path>./a.sfc</path>\n\t\t<name>A &amp; B</name>\n\t</game>\n</gameList>\n'
LABEL = ("alternativeEmulator", "label")

def test_gamelist_reads_the_label_and_rewrites_it_in_place():
    doc = parse("es_gamelist_xml", GAMELIST)
    assert doc.get(LABEL) == "Snes9x 2010" and doc.keys() == [LABEL] and doc.render() == GAMELIST
    doc.set(LABEL, "bsnes")
    assert doc.render() == GAMELIST.replace(b"<label>Snes9x 2010</label>", b"<label>bsnes</label>")

def test_gamelist_reads_the_element_inside_gamelist_and_on_one_line():
    inside = b'<?xml version="1.0"?>\n<gameList>\n\t<alternativeEmulator><label>Beetle PSX &amp; HW</label></alternativeEmulator>\n</gameList>\n'
    doc = parse("es_gamelist_xml", inside)
    assert doc.get(LABEL) == "Beetle PSX & HW"
    doc.set(LABEL, "DuckStation (Standalone)")
    assert doc.render() == inside.replace(b"Beetle PSX &amp; HW", b"DuckStation (Standalone)")

def test_gamelist_adds_the_element_before_gamelist_with_the_files_ending():
    data = b'<?xml version="1.0"?>\r\n<gameList>\r\n</gameList>\r\n'
    doc = parse("es_gamelist_xml", data)
    assert doc.get(LABEL) is None and doc.keys() == []
    doc.set(LABEL, "Mesen-S")
    assert doc.render() == b'<?xml version="1.0"?>\r\n<alternativeEmulator>\r\n\t<label>Mesen-S</label>\r\n</alternativeEmulator>\r\n<gameList>\r\n</gameList>\r\n'

def test_gamelist_from_nothing_is_what_esde_writes():
    doc = parse("es_gamelist_xml", b"")
    assert doc.render() == b""
    doc.set(LABEL, "a <b>")
    assert doc.render() == b'<?xml version="1.0"?>\n<alternativeEmulator>\n\t<label>a &lt;b&gt;</label>\n</alternativeEmulator>\n<gameList />\n'

def test_gamelist_refuses_another_key_and_a_file_without_gamelist():
    with pytest.raises(FormatError, match="one key"):
        parse("es_gamelist_xml", GAMELIST).set(("name",), "x")
    with pytest.raises(FormatError, match="no <gameList>"):
        parse("es_gamelist_xml", b"<?xml version=\"1.0\"?>\n<other />\n").set(LABEL, "x")
```

`test_every_other_format_has_no_handler` is parametrized over `FORMATS - FORMATS_HANDLED` and adapts.

- [ ] **Step 2: Run to verify they fail:** `uv run pytest tests/test_settings_formats.py -q -k gamelist` → `no handler`.
- [ ] **Step 3: Implement `_EsGamelistXml`** in `formats.py` over `_Lines` (not `_Handler`'s entry scan: the key's line depends on the enclosing element). Register it in `_HANDLERS`; add the format to `FORMATS_HANDLED`.
- [ ] **Step 4: Run** `uv run pytest tests/test_settings_formats.py -q`; then both Pythons' suites.
- [ ] **Step 5: Commit:** `es_gamelist_xml: ES-DE's gamelist, read in either place, created as ES-DE writes it`.

### Task 3: scoped instances through places, files and the step

**Files:**
- Modify: `src/reap/settings/wanted.py` (`Scoped`, `KeyChange.scoped`, `KeyChange.below`, `rescope`),
  `src/reap/settings/places.py` (`locate(..., scoped)`, `_holds` default fallback, `fill`), `src/reap/settings/files.py`
  (`Reads.located/document(name, scoped)`, `FileWork.scoped`, `FileWork.shown`, `same(..., below)`, `rewrite` creating),
  `src/reap/settings/step.py` (grouping, `_files`, lines, apply matching, `_write_files`, `_closes`)
- Test: `tests/test_settings_wanted.py`, `tests/test_settings_places.py` (its `context` helper's `exists` answers as
  `FakeDevice.exists` does: the path itself, or any listed path under it, so a grant folder counts as there when a file
  under it is listed; six existing tests list grants without their folders and pass again through that), `tests/test_settings_step.py`,
  `tests/test_adding_a_setting.py` (its one `set` line spells the file column 16 wide; widened to 24 with the rest)

**Interfaces:**
- Produces, in `reap.settings.wanted`:
  - `@dataclass(frozen=True) class Scoped: library_name: str | None = None; content_folder: str | None = None; system: str | None = None`
    with `fill(self, path: str) -> str` (replaces `{library_name}`, `{content_folder}`, `{system}` with the values set;
    raises `ValueError(f"{path}: no value for {{name}}")` when a placeholder stays, `{game}`, `{game_id}` and
    `{controller}` included) and `label(self) -> str` (the values set, joined by `/`, for messages).
  - `KeyChange` gains `scoped: Scoped | None = None` and `below: str | None = None` (the wanted value of the file
    below in a layered stack, or a scoped file's per-instance default; what an absent key compares as).
  - `rescope(changes: list, facts: Facts, scope: str, scoped: Scoped, below: dict[tuple[str, tuple[str, ...]], str]) -> list[KeyChange]`:
    each `KeyChange` on an own-keys file `F` re-targeted to the file place `P` with `P.keys_from == F` and
    `P.scope == scope` (`KeyChange(P, key, value, label, scoped=scoped, below=below.get((F, key)))`); a change with no
    such place, and any `Instruction` or `Note`, is dropped. A `KeyChange` with `folder` set (a key move) is dropped.
- Produces, in `reap.settings.places`:
  - `locate(ctx, name, _seen=frozenset(), scoped: Scoped | None = None) -> Located`: a scoped place's `alternative.path`
    is `scoped.fill(path)`; a scoped place asked for without `scoped` raises `ValueError`. `Located` gains
    `scoped: Scoped | None = None`.
  - `_holds` for `when: key`: an absent key reads as the stored key's `default` (`find_key(ctx.facts, c.file, c.key)`),
    so `auto_overrides_enable` absent holds as `"true"`. (Review Focus 2.)
  - `_grant`: a grant whose folder isn't there (`not ctx.exists(grant)`) is skipped, before the wanted-folder and
    marker rules (design decision 9: ES-DE re-runs its configurator when a picked folder is renamed, and the stale
    grant stays in Android's table).
- Produces, in `reap.settings.files`:
  - `FileWork` gains `scoped: Scoped | None = None` and `shown` (property): `place` when unscoped, else the last two
    segments of `path` joined by `/`.
  - `Reads.located(name, scoped=None)` and `Reads.document(name, scoped=None)` cache by `(name, scoped)`; `problems`
    is keyed by the shown name; `found()` lists unscoped places only.
  - `same(current, wanted, stored, unbound, below: str | None = None) -> bool`: an absent key reads as `below` first,
    then as before.
  - `rewrite(dev, file, facts, original, tmp)`: for `file.scoped is not None` and `not file.present`, `data = b""`, no
    original is kept, and `cp` creates the file; the `.reap-tmp` push and the read-back are as before. Its comment on
    `cp` ("a file adb creates belongs to the shell user and the app can't write it back") gains the scoped case: a
    created file is the shell user's, and whether the app can save over it is the device step's check. `find_key(facts,
    file.place, …)` for `key_type` finds no stored key for a place that takes another file's keys, so `key_type` is
    `None` there; `retroarch_cfg`'s `_add` ignores it, and `es_gamelist_xml` has its own keys.
- Produces, in `reap.settings.step`: `_files` groups by `(change.file, change.scoped)`; a scoped instance's
  `Located.path is None` is a problem naming `change.scoped.label()`, never a wait or a first-run case; a scoped file
  with `doc is None` is `present=False` and sets no `first_run`, and **its keys are still compared**: each as
  `same(None, change.value, stored, mapping.unbound, below=change.below)`, so only the keys that differ from the file
  below (or the instance's default) are kept, and an instance with no kept key gets no `FileWork` and is never created
  (today's `doc is not None and same(...)` guard keeps every key of an absent file; that stays right for an unscoped
  file, whose first run writes it). `_lines` prints `file.shown` in a 24-wide column
  (`f"  {'set':<16} {work.key:<14} {file.shown:<24} {name:<30} {was} -> {now}"`). Apply matches planned to now by
  `(file.place, file.scoped)`, and messages use `file.shown`. `_write_files`: a scoped file not present gets
  `mkdir -p` of its folder, the close, and `_write`; `_closes` counts a scoped file as a write whether present or not.

- [ ] **Step 1: Write the failing tests.** In `tests/test_settings_wanted.py`:

```python
def test_scoped_fills_every_placeholder_or_refuses():
    s = Scoped(library_name="Genesis Plus GX", content_folder="gg")
    assert s.fill("{library_name}/{content_folder}.cfg") == "Genesis Plus GX/gg.cfg" and s.label() == "Genesis Plus GX/gg"
    with pytest.raises(ValueError, match=r"no value for \{game\}"):
        s.fill("{library_name}/{game}.cfg")

def test_rescope_moves_route_and_bind_changes_to_the_core_override_and_drops_the_rest():
    facts = Apps().stored("retroarch").facts
    changes = [KeyChange("retroarch.cfg", ("input_player1_a_btn",), "97", "bind south"),
               KeyChange("retroarch.cfg", ("savefile_directory",), "/x", "folders.saves", folder="/x"), Note("n")]
    got = rescope(changes, facts, "core", Scoped(library_name="Snes9x"), {("retroarch.cfg", ("input_player1_a_btn",)): "96"})
    assert got == [KeyChange("core_override", ("input_player1_a_btn",), "97", "bind south", scoped=Scoped(library_name="Snes9x"), below="96")]
```

In `tests/test_settings_places.py` (the file's `retroarch_ctx(read_key=…, exists=…, grants=…)` helper; `read_key` is
a function of `(file, key)`; a context with legacy access puts RetroArch's data at `<STORAGE>/RetroArch`):

```python
def test_a_scoped_place_is_located_with_its_placeholders_filled():
    ctx = retroarch_ctx(read_key=lambda file, key: "true" if key == ("auto_overrides_enable",) else None)
    located = locate(ctx, "core_override", scoped=Scoped(library_name="Snes9x"))
    assert located.path == f"{STORAGE}/RetroArch/config/Snes9x/Snes9x.cfg" and located.how == "at"
    with pytest.raises(ValueError):
        locate(ctx, "core_override")

def test_a_when_key_alternative_holds_on_the_stored_default_when_the_key_is_absent():  # Review Focus 2
    assert locate(retroarch_ctx(), "core_override", scoped=Scoped(library_name="Snes9x")).path is not None
    ctx = retroarch_ctx(read_key=lambda file, key: "false" if key == ("auto_overrides_enable",) else None)
    assert locate(ctx, "core_override", scoped=Scoped(library_name="Snes9x")).path is None

def test_a_grant_whose_folder_is_gone_is_ignored():  # design decision 9: a renamed or re-picked folder
    # your data_folder is the stale grant: today's rule takes it (a grant on the wanted folder is the place); the new one skips it
    ctx = esde_ctx(data_folder=f"{STORAGE}/Old-ES-DE", grants=[f"{STORAGE}/Old-ES-DE", f"{STORAGE}/ES-DE"],
                   exists={f"{STORAGE}/ES-DE", f"{STORAGE}/ES-DE/settings/es_settings.xml"})
    assert locate(ctx, "data").path == f"{STORAGE}/ES-DE"
```

(decision 9's second half, one folder serving both of ES-DE's picks, needs no code: each place's marker is found in
that folder, so both places are there, and the shared-folder guard then refuses a move from it.)

In `tests/test_settings_step.py`. The step has no instance source yet for a scoped place (Tasks 4 and 7 add them), so
this task's step tests drive the pieces directly; `rewrite` uses `facts` for `find_key` only, so RetroArch's shipped
facts (`Apps().stored("retroarch").facts`) serve, with `core_override` as the scoped place:

```python
def test_rewrite_creates_a_scoped_file_and_keeps_no_original(tmp_path, nova):
    path = f"{STORAGE}/RetroArch/config/Snes9x/Snes9x.cfg"
    file = FileWork("core_override", path, "retroarch_cfg", [KeyChange("core_override", ("input_player1_a_btn",), "97", "bind south", scoped=Scoped(library_name="Snes9x"))], present=False, scoped=Scoped(library_name="Snes9x"))
    assert rewrite(nova.dev, file, Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp") is None
    assert nova.dev.remote_files[path] == b'input_player1_a_btn = "97"\n' and not (tmp_path / "orig").exists()

def test_a_scoped_file_that_cant_be_read_fails_only_that_instance(nova):  # Review Focus 5
    ...  # two FileWorks for core_override (Snes9x, Gambatte) through _write_files; the Gambatte path is in remote_dirs
    ...  # (exists, but `read` raises MissingFile): one failed outcome naming "Gambatte/Gambatte.cfg", the Snes9x file written

def test_same_reads_an_absent_key_as_the_value_below():
    assert same(None, "97", None, None, below="97") and not same(None, "97", None, None, below="96")
```

`key_of` moves to `line[59:89]`; every existing `set` line assertion that spells the 16-wide column
(`"  set              retroarch      retroarch.cfg    input_enable_hotkey_btn"`) is widened to 24.

- [ ] **Step 2: Run to verify they fail:** `uv run pytest tests/test_settings_wanted.py tests/test_settings_places.py tests/test_settings_step.py -q` → ImportError on `Scoped`, `TypeError` on `scoped=`.
- [ ] **Step 3: Implement** in the order wanted → places → files → step. In `step._files`, the group key is `(file, scoped)`; `reads.located(file, scoped)`, `reads.document(file, scoped)`, `find_key(facts, place.keys_from if place.keys_from != "own" else file, key)` for the stored key of a scoped place that takes another file's keys; `same(..., below=change.below)`; `FileWork(file, path, format, kept, doc is not None, old, secret, scoped=scoped)`.
- [ ] **Step 4: Run** the three test files, then both Pythons' suites (the column change touches many assertions; fix each by widening, never by loosening).
- [ ] **Step 5: Commit:** `Scoped instances: a scoped place located, read, compared and written per scope value`.

### Task 4: ES-DE's per-system emulator

**Files:**
- Modify: `src/reap/appdata.py` (`Emulator`, `_MAPPING_BLOCKS`, `Mapping.emulator`, `load_mapping`, `check_mapping`,
  `Mapping.uses`), `src/reap/settings/wanted.py` (`frontend_changes`), `src/reap/settings/step.py` (`_scoped`, the
  frontend branch), `src/reap/data/apps/esde.yaml` (the block)
- Test: `tests/test_appdata.py`, `tests/test_settings_wanted.py`, `tests/test_settings_step.py`

**Interfaces:**
- Produces, in `reap.appdata`:
  - `@dataclass(frozen=True) class Emulator: file: str; key: tuple[str, ...]; prefer: dict[str, str] = field(default_factory=dict)`;
    `key` through `_path`; `prefer` maps text to text.
  - `Mapping.emulator: Emulator | None = None`; `_MAPPING_BLOCKS` gains `"emulator"`; `load_mapping` builds it with
    `block("emulator", …)`. `Mapping.uses()` adds `(emulator.file, emulator.key)`.
  - `check_mapping` rules (each one `problems` line): `emulator: <file> isn't a file place with its own keys and
    scope system`; `emulator: <file> has no key <k>` (through `key_problem`); `emulator: <k> doesn't take its values
    from systems`; `emulator: this app lists no systems` (stored `systems is None`); `emulator.prefer.<app>: no
    command of any system is labelled <label>`; `emulator: a by_hand mapping takes no emulator block`. And one rule
    Task 3 showed missing: a `settings.<name>` file route's file and `binds.file` must have no `scope`
    (`<here>: <file> is a per-<scope> file; a route names an unscoped file`), since `locate` refuses a scoped place
    asked for without its scope value; no shipped mapping does this.
- Produces, in `reap.settings.wanted`:
  - `frontend_changes(app: str, mapping: Mapping, stored: StoredScan, systems: list[tuple[str, str, str, str | None]], packages: dict[str, str], builds: dict[str, tuple[str, ...]]) -> list[KeyChange | Note]`:
    `systems` is `(system_id, folder, emulator_app, core)` for each enabled system; `packages` maps an app key to
    its package; `builds` a core to its build ids. For each system: the frontend system whose `folder` is `folder`
    (none: `Note(f"{app}: no system of its own has the folder {folder} ({system_id})")`); the commands launching
    `emulator_app`: with `emulator_app`'s commands carrying a `core`, those whose `core` is `core` or in
    `builds[core]`; otherwise those whose `packages` hold `packages[emulator_app]`, narrowed to the ones whose first
    package is it when that leaves any. One: its label. Several: `mapping.emulator.prefer.get(emulator_app)` when it
    is one of them, else the first and `Note(f"{app}: {len(found)} commands of {name} launch {emulator_app} ({labels}); writing the first; set {app}'s emulator.prefer.{emulator_app} to choose")`.
    None: `Note(f"{app}: no command of {name} launches {emulator_app}")`. A system with no commands: that note too.
    The change: `KeyChange(emulator.file, emulator.key, label, f"systems.{system_id}.emulator", scoped=Scoped(system=name), below=commands[0].label)`.
- Produces, in `reap.settings.step`: `_scoped(self, run, reads, work, wanted, arrangement, storage) -> list[KeyChange | Note]`,
  called in `_work` after `wanted += self._moves(...)` and before `_files` (one `_files` call handles own and scoped
  files alike); `wanted` is the app-level list, and `below` for a layered instance is derived from its `KeyChange`s.
  It returns nothing, with one note `f"{key}: its own files aren't there yet; its per-system files follow on a later run"`,
  when any own-keys file the mapping writes has no Document yet (`reads.document(file) is None` for a file a `KeyChange`
  in `wanted` names): an app whose first run hasn't made its files gets no scoped file created. This task's branch:
  when `mapping.emulator` is set, `frontend_changes(...)` over `run.values["systems"]` entries with `enabled` true,
  folders from `self.apps.folders()` (a system with no folder: `Note(f"{key}: no folder known for {system_id}; reap-scan folders import")`),
  `packages` from `run.values["apps"][a]["package"] or ["pack_id"]`, `builds` from `run.values["cores"][c]["builds"]`
  ids. The changes go through `_files` like any other (the file place is already scoped; no `rescope`).
- Produces, in `src/reap/data/apps/esde.yaml`:
  ```yaml
  emulator: {file: gamelist.xml, key: [alternativeEmulator, label]}
  ```
  (`prefer` empty: design decision 6 is open).
- **`LegacyGamelistFileLocation` is left alone (pre-flight ruling on design decision 8).** With the key on, ES-DE reads
  `<ROMs>/<system>/gamelist.xml` only when that file exists, else the data folder's; a `when` can't say "and the file
  exists", and the step may name no app's key. reap writes the data folder's gamelist always; where the key is on and a
  ROM-folder gamelist exists, ES-DE reads that one and reap's label has no effect. Task 8 says so in writing.md, and a
  backlog line carries the schema gap (a file-exists condition on an alternative) for when it matters.

- [ ] **Step 1: Write the failing tests.** `tests/test_appdata.py`: `test_emulator_block_loads_and_uses_names_its_key` (a mapping text with the block → `mapping.emulator == Emulator("gamelist.xml", ("alternativeEmulator", "label"))`, `("gamelist.xml", ("alternativeEmulator","label")) in mapping.uses()`); `test_check_mapping_refuses_an_emulator_block_on_an_unscoped_file_a_wrong_key_and_an_unknown_prefer_label` (three `pytest.raises(ConfigError, match=…)` on the shipped ES-DE scan with edited blocks); `test_the_shipped_esde_mapping_has_the_emulator_block` (`Apps().mapping("esde").emulator is not None`).
  `tests/test_settings_wanted.py`, on the shipped ES-DE scan and defaults (the design's case set):

```python
def test_frontend_changes_resolve_every_default_emulator_but_ps3():
    builtin = load_builtin(); d = builtin.defaults; folders = builtin.apps.folders()
    systems = [(s, folders[s], spec["emulator"], spec.get("core")) for s, spec in d["systems"].items()]
    packages = {a: e.get("package") or e.get("pack_id") for a, e in d["apps"].items()}
    builds = {c: tuple(b["id"] for b in e.get("builds", [{"id": c}])) for c, e in d["cores"].items()}
    got = frontend_changes("esde", builtin.apps.mapping("esde"), builtin.apps.stored("esde"), systems, packages, builds)
    changes = [g for g in got if isinstance(g, KeyChange)]; notes = [g for g in got if isinstance(g, Note)]
    assert len(changes) == 49 and [n.text for n in notes] == ["esde: 3 commands of ps3 launch aps3e (aPS3e Game Serial (Standalone), aPS3e Directory (Standalone), aPS3e ISO (Standalone)); writing the first; set esde's emulator.prefer.aps3e to choose"]
    by = {c.label: c for c in changes}
    assert by["systems.nintendo_snes.emulator"].value == "Snes9x - Current" and by["systems.nintendo_snes.emulator"].below == "Snes9x - Current"
    assert by["systems.nintendo_ds.emulator"].value == "WatermelonDS (Standalone)"      # first-package rule
    assert by["systems.nintendo_64.emulator"].value == "Mupen64Plus-Next"               # a build id
    assert by["systems.sony_playstation.emulator"].value == "DuckStation (Standalone)" and by["systems.sony_playstation.emulator"].scoped == Scoped(system="psx")
    assert sum(c.value != c.below for c in changes) == 14

def test_frontend_changes_note_an_emulator_no_command_launches():  # Review Focus 3
    ...  # systems=[("nintendo_snes", "snes", "ppsspp", None)] -> one Note "esde: no command of snes launches ppsspp", no KeyChange
```

  `tests/test_settings_step.py`, on a fake ES-DE built as `test_a_folder_you_pick_gets_its_files_after_the_apps_files_are_written_and_waits_for_the_pick`
  builds it (`install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))`, the all-files op allowed, the grant
  table holding `ES-DE` and `ROMs`, `ES_SETTINGS` and `ROMs/.nomedia` present, `planned(tmp_path, "esde", ESDE,
  target_sdk=34, permissions=(MANAGE,))`), in an `esde(tmp_path)` fixture taking the config; config
  `systems: {nintendo_snes: {enabled: true, emulator: retroarch, core: snes9x2010}, sony_playstation: {enabled: true}}`
  with `cores: {snes9x2010: {}}` (the shipped ES-DE scan lists `snes9x2010`; `cores.<c>.builds` defaults to the key)
  and `ES-DE/gamelists/` absent:

```python
def test_plan_lists_one_gamelist_label_per_enabled_system_and_apply_creates_the_files(esde):
    plan = esde.step.plan(esde.run, esde.earlier)
    lines = [l for l in set_lines(plan) if "gamelist.xml" in l]
    assert any(l.startswith("  set              esde           snes/gamelist.xml        alternativeEmulator/label") and l.endswith("(absent) -> 'Snes9x 2010'") for l in lines)
    assert any("psx/gamelist.xml" in l and l.endswith("(absent) -> 'DuckStation (Standalone)'") for l in lines) and len(lines) == 2
    outcomes = esde.step.apply(esde.run, plan, esde.earlier)
    assert esde.dev.remote_files[f"{STORAGE}/ES-DE/gamelists/snes/gamelist.xml"] == b'<?xml version="1.0"?>\n<alternativeEmulator>\n\t<label>Snes9x 2010</label>\n</alternativeEmulator>\n<gameList />\n'
    assert [o.ok for o in outcomes if "gamelist" in o.message] == [True, True]
    assert set_lines(esde.step.plan(esde.run, esde.earlier)) == []   # a second plan lists nothing

def test_a_default_emulator_whose_gamelist_is_absent_isnt_listed(esde_default):  # nintendo_snes on snes9x: absent compares as the default's label, so no line and no file
def test_a_system_with_no_folder_known_gets_a_note(esde, monkeypatch):  # Apps.folders() -> {} : notes hold "esde: no folder known for nintendo_snes; reap-scan folders import", no set line
def test_a_fresh_esde_whose_first_run_is_pending_gets_no_gamelists(tmp_path):  # ES-DE installed this run, no es_settings.xml: the note "esde: its own files aren't there yet; its per-system files follow on a later run", no gamelist set line, nothing created by apply
```

- [ ] **Step 2: Run to verify they fail:** `uv run pytest tests/test_appdata.py tests/test_settings_wanted.py tests/test_settings_step.py -q -k "emulator or gamelist or frontend"`.
- [ ] **Step 3: Implement** `Emulator`, the block, the checks and `uses` in `appdata.py`; `frontend_changes` in `wanted.py`; `_scoped` in `step.py`; the block in `esde.yaml`.
- [ ] **Step 4: Run** the three test files, then both Pythons' suites.
- [ ] **Step 5: Commit:** `ES-DE's per-system emulator: the mapping's emulator block, the value rule, one gamelist per enabled system`.

### Task 5: core facts (`reap-scan cores`, `data/cores/<core>.scan.json`)

**Files:**
- Create: `src/reap/scan/cores.py`
- Modify: `src/reap/appdata.py` (`StoredCore`, `CORE_FORMAT`, `dump_core`, `save_core`, `load_core`, `Apps.core`),
  `src/reap/scan/gitcache.py` (`branch`), `src/reap/scan/cli.py` (the `cores` part), `src/reap/config/validate.py`
  (`_check_options`)
- Test: `tests/test_appdata.py`, `tests/test_scan_cores.py` (new), `tests/test_scan_git.py`, `tests/test_scan_cli.py`,
  `tests/test_validate.py`

**Interfaces:**
- Produces, in `reap.appdata`:
  - `CORE_FORMAT = 1`. `@dataclass(frozen=True) class StoredCore: core: str; source: CoreSource; library_name: str; options: None = None`
    and `@dataclass(frozen=True) class CoreSource: repository: str; branch: str; commit: str`. `library_name` is
    non-empty text; `options` must be `None` (reserved).
  - `dump_core(s: StoredCore) -> str` (keys in the design's order, `"options": null`), `save_core(cores_dir, s)`,
    `load_core(cores_dir: Path, core: str) -> StoredCore | None` (absent → None; wrong format → `ConfigError("…;
    accept the core again")`; a text that isn't `dump_core`'s → `ConfigError("… edited by hand; accept the core again")`;
    a `core` field that isn't the file's name → `ConfigError`).
  - `Apps.core(core: str) -> StoredCore | None`: `load_core(self.apps_dir.parent / "cores", core)`, loaded once.
- Produces, in `reap.scan.gitcache`: `GitCache.branch(url: str, name: str) -> str`: the commit `refs/heads/<name>`
  names, from `git ls-remote --heads <url> refs/heads/<name>`; `ScanError(f"{url}: no branch {name}")` when the
  output is empty.
- Produces, in `reap.scan.cores`:
  - `@dataclass(frozen=True) class Spec: repository: str; branch: str; file: str; macro: tuple[str, str] | None = None; defines: dict[str, str] = field(default_factory=dict)`:
    `file` holds `retro_get_system_info`; `macro` is `(file, regex)` with one group, searched with `re.MULTILINE`, and
    gives the name's value when the right-hand side is an identifier or a call; `defines` holds a value the build passes
    with `-D` (VICE's `CORE_NAME`), its provenance the build recipe, as the branch's is.
  - `SPECS: dict[str, Spec]`, the 24 cores (table below).
  - `newest(cache: GitCache, spec: Spec) -> Release`: `Release(spec.branch, f"refs/heads/{spec.branch}", cache.branch(spec.repository, spec.branch))`.
  - `library_name(tree: Tree, spec: Spec) -> tuple[str, str]`: the name and `path:line`. In `spec.file`, the line
    holding `retro_get_system_info` starts the search; the first later line matching
    `library_name\s*=\s*(.+?)\s*;` gives the right-hand side, which is read as **a sequence of tokens, concatenated**:
    a quoted literal is its text; an identifier resolves, in this order, through `spec.macro` when given, then a
    same-file `#define <ident>\s+"([^"]*)"`, then `spec.defines[ident]`; a right-hand side that isn't such a sequence
    (a call, `stella.getCoreName()`) resolves through `spec.macro` alone. So `"VICE " CORE_NAME` with
    `defines={"CORE_NAME": "x64sc"}` is `VICE x64sc`, and FBNeo's `APP_TITLE`, which the same file redefines for a
    subset build, comes from its `macro` on `title.h`, not the same-file define. Anything unresolved is
    `ScanError(f"{file}:{line}: library_name is {rhs!r}, which this scanner can't read")`; no `retro_get_system_info`,
    no assignment, a macro file or regex that matches nothing: `ScanError` naming the file and what's missing.
  - `compare(core: str, release: Release, stored: StoredCore | None, name: str, where: str) -> Report`: a `Report`
    subclass whose `render` says `against the stored facts (<commit[:7]>)` or `no stored facts`; `changed` gets
    `f"library_name: {json(old)} -> {json(new)} ({where})"` when it differs; with no stored core it says
    `No stored facts yet: library_name "<name>". Accept to store it.`
- Produces, in `reap.scan.cli`: `reap-scan cores scan [CORE ...]` (default: every core in `SPECS`; `--reviewed` isn't
  offered: a branch head isn't a release) and `reap-scan cores accept CORE`, mirroring `_scan`/`_accept` with
  `cores_dir = data_dir / "cores"`; `main` gains `specs: dict[str, Spec] | None = None` for tests. Accept prints
  `{core}: accepted {branch} ({commit[:7]}): library_name "{name}"`.
- Produces, in `reap.config.validate._check_options`: the refusal reads
  `f"{here}.options: core options aren't read yet (the core's stored facts hold none), so cores take no options yet"`,
  whether or not `apps.core(core)` returns facts (`options` is `None` on every stored core).

The 24 `Spec`s, checked by the pre-flight on 2026-11-08 against each repository (every branch exists; every file below
exists at its head and holds `retro_get_system_info`; the right-hand side and where its value lives are as noted). The
repositories are the earlier project's `discovered/cores/<core>.json` `repo` facts, named by the user as a fact source.
`a5200` and `picodrive` aren't in libretro-super's Android recipe; their default branch is `master`, and their own CI
builds `android-jni`.

| core | repository (github.com/) | branch | file; how the name is read |
|---|---|---|---|
| a5200 | libretro/a5200 | master | `libretro/libretro.c`; literal |
| bluemsx | libretro/blueMSX-libretro | master | `libretro.c`; literal |
| fbneo | libretro/FBNeo | master | `src/burner/libretro/libretro.cpp`; `APP_TITLE`, macro `("src/burner/title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"')` (the same file redefines it for subset builds; `title.h`'s `#ifdef FBNEO_DEBUG` branch is `[DEBUG]`) |
| gambatte | libretro/gambatte-libretro | master | `libgambatte/libretro/libretro.cpp`; literal |
| genesis_plus_gx | libretro/Genesis-Plus-GX | master | `libretro/libretro.c`; literal |
| handy | libretro/libretro-handy | master | `libretro/libretro.cpp`; literal |
| mame2003_plus | libretro/mame2003-plus-libretro | master | `src/mame2003/mame2003.c`; literal |
| mednafen_ngp | libretro/beetle-ngp-libretro | master | `libretro.c`; `MEDNAFEN_CORE_NAME`, same-file define |
| mednafen_pce_fast | libretro/beetle-pce-fast-libretro | master | `libretro.c`; `MEDNAFEN_CORE_NAME`, same-file define |
| mednafen_supergrafx | libretro/beetle-supergrafx-libretro | master | `libretro.cpp`; `MEDNAFEN_CORE_NAME`, same-file define |
| mednafen_vb | libretro/beetle-vb-libretro | master | `libretro.cpp`; `MEDNAFEN_CORE_NAME`, same-file define |
| mesen | libretro/Mesen | master | `Libretro/libretro.cpp`; literal |
| mesen-s | libretro/Mesen-S | master | `Libretro/libretro.cpp`; literal |
| mgba | libretro/mgba | master | `src/platform/libretro/libretro.c`; `projectName`, macro `("CMakeLists.txt", r"^project\((\w+)")` (`re.MULTILINE`) |
| mupen64plus_next | libretro/mupen64plus-libretro-nx | develop | `libretro/libretro.c`; literal |
| neocd | libretro/neocd_libretro | master | `src/libretro.cpp`; literal |
| picodrive | libretro/picodrive | master | `platform/libretro/libretro.c`; literal |
| pokemini | libretro/PokeMini | master | `libretro/libretro.c`; literal |
| prosystem | libretro/prosystem-libretro | master | `core/libretro.c`; literal |
| snes9x | libretro/snes9x | master | `libretro/libretro.cpp`; literal |
| stella | stella-emu/stella | master | `src/os/libretro/libretro.cxx`; the call `stella.getCoreName()`, macro `("src/os/libretro/StellaLIBRETRO.hxx", r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"')` |
| vice_x64sc | libretro/vice-libretro | master | `libretro/libretro-core.c`; `"VICE " CORE_NAME`, `defines={"CORE_NAME": "x64sc"}` (the Makefile's `-DCORE_NAME=\"$(EMUTYPE)\"`; libretro-super's Android recipe passes `EMUTYPE=x64sc`) |
| virtualjaguar | libretro/virtualjaguar-libretro | master | `libretro.c`; literal |
| yabasanshiro | libretro/yabause | yabasanshiro | `yabause/src/libretro/libretro.c`; literal |

Expected names (the earlier project's, confirmed against the source by the pre-flight for all 22; the oracle for
Task 6): a5200, blueMSX, FinalBurn Neo, Gambatte, Genesis Plus GX, Handy, MAME 2003-Plus, Beetle NeoPop, Beetle PCE
Fast, Beetle SuperGrafx, Beetle VB, Mesen, mGBA, Mupen64Plus-Next, NeoCD, PicoDrive, PokeMini, ProSystem, Snes9x,
Stella, VICE x64sc, Virtual Jaguar. The two the earlier data lacked read as `Mesen-S` and `YabaSanshiro`.

- [ ] **Step 1: Write the failing tests.** `tests/test_scan_cores.py` on `DictTree`s:

```python
def test_a_quoted_library_name_is_read_after_retro_get_system_info():
    tree = DictTree({"libretro/libretro.c": 'void retro_get_system_info(struct retro_system_info *info)\n{\n   memset(info, 0, sizeof(*info));\n   info->library_name     = "Snes9x";\n   info->library_version  = "1.62";\n}\n'})
    assert library_name(tree, Spec("u", "master", "libretro/libretro.c")) == ("Snes9x", "libretro/libretro.c:4")

def test_a_macro_defined_in_the_same_file_is_followed():
    tree = DictTree({"libretro.cpp": '#define MEDNAFEN_CORE_NAME "Beetle NeoPop"\n...\nvoid retro_get_system_info(struct retro_system_info *info)\n{\n   info->library_name = MEDNAFEN_CORE_NAME;\n}\n'})
    assert library_name(tree, Spec("u", "master", "libretro.cpp"))[0] == "Beetle NeoPop"

def test_a_macro_in_another_file_is_read_with_the_specs_regex_across_lines():
    tree = DictTree({"src/platform/libretro/libretro.c": "void retro_get_system_info(struct retro_system_info* info) {\n\tinfo->library_name = projectName;\n}\n", "CMakeLists.txt": "cmake_minimum_required(VERSION 3.1)\nproject(mGBA C)\n"})
    assert library_name(tree, Spec("u", "master", "src/platform/libretro/libretro.c", macro=("CMakeLists.txt", r"^project\((\w+)")))[0] == "mGBA"

def test_the_specs_macro_beats_a_same_file_define():  # FBNeo's subset-build redefinition
    tree = DictTree({"l.cpp": '#ifdef SUBSET\n#undef APP_TITLE\n#define APP_TITLE "FinalBurn Neo (" SUBSET " subset)"\n#endif\nvoid retro_get_system_info(struct retro_system_info *info)\n{\n   info->library_name = APP_TITLE;\n}\n',
                     "title.h": '#ifdef FBNEO_DEBUG\n#define APP_TITLE "FinalBurn Neo [DEBUG]"\n#else\n#define APP_TITLE "FinalBurn Neo"\n#endif\n'})
    assert library_name(tree, Spec("u", "master", "l.cpp", macro=("title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"')))[0] == "FinalBurn Neo"

def test_a_literal_and_a_build_define_concatenate_and_a_call_needs_a_macro():
    vice = DictTree({"f.c": 'void retro_get_system_info(struct retro_system_info *info)\n{\n info->library_name = "VICE " CORE_NAME;\n}\n'})
    assert library_name(vice, Spec("u", "master", "f.c", defines={"CORE_NAME": "x64sc"}))[0] == "VICE x64sc"
    with pytest.raises(ScanError, match="can't read"):
        library_name(vice, Spec("u", "master", "f.c"))
    stella = DictTree({"f.cxx": 'void retro_get_system_info(struct retro_system_info *info)\n{\n info->library_name = stella.getCoreName();\n}\n', "S.hxx": 'static constexpr const char* getCoreName() { return "Stella"; }\n'})
    assert library_name(stella, Spec("u", "master", "f.cxx", macro=("S.hxx", r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"')))[0] == "Stella"
    with pytest.raises(ScanError, match="can't read"):
        library_name(stella, Spec("u", "master", "f.cxx"))

def test_a_missing_function_or_file_is_a_scanner_problem(): ...  # two ScanErrors, each naming the file
def test_every_spec_names_a_github_or_gitlab_repository_and_a_branch(): ...  # SPECS has 24 entries, the keys are defaults.yaml's cores
```

`tests/test_appdata.py`: `test_stored_core_round_trips_and_refuses_a_hand_edit` (as the folders test; `options` must be None: `StoredCore("snes9x", CoreSource(...), "Snes9x", options=[])` raises `ValueError`); `test_apps_core_reads_data_cores` (a tmp data dir with `cores/snes9x.scan.json` written by `save_core` → `Apps(tmp/"apps").core("snes9x").library_name == "Snes9x"`; `core("mgba") is None`).
`tests/test_scan_git.py`: `test_branch_gives_the_heads_commit_and_refuses_an_unknown_branch` on the made-up local repository.
`tests/test_scan_cli.py`: `test_cores_scan_reports_no_stored_facts_then_accept_stores_them_then_scan_says_no_change`, on a `BranchCache` written for it (`branch(url, name)` → `f"{name}-head"`; `fetch` accepts `refs/heads/<name>` with that commit and refuses any other; `read(url, commit, path)` serves the files of the head's dict; `FakeCache`'s tag-based `fetch` and `read` refuse branch refs, so it isn't extended) and a fake `Spec` over a dict holding a `libretro.c` with a literal `"App"`: `run(..., "cores", "scan", "app")` → out holds `No stored facts yet: library_name "App"`, exit 0; `cores accept app` → `out.startswith("app: accepted master (")` and `load_core(tmp/"data"/"cores", "app").library_name == "App"`; scan again → `No change.`; `test_cores_scan_reports_a_changed_library_name` (a second dict renames it → `Changed (1):` and `library_name: "App" -> "App2"`, exit 0: a change isn't Broken).
`tests/test_validate.py`: `test_core_options_are_refused_even_with_stored_core_facts` (an `Apps` whose `core` returns a `StoredCore` → the problem text holds `aren't read yet`).

- [ ] **Step 2: Run to verify they fail.**
- [ ] **Step 3: Implement** `StoredCore`, `CoreSource`, the writer and loader and `Apps.core` in `appdata.py`; `GitCache.branch`; `reap/scan/cores.py`; the `cores` part in `cli.py`; `_check_options`.
- [ ] **Step 4: Run** the five test files, then both Pythons' suites.
- [ ] **Step 5: Commit:** `Core facts: reap-scan cores scan and accept, the library_name reader, data/cores/<core>.scan.json`.

### Task 6: the 24 stored core scans (network)

**Files:**
- Create: `src/reap/data/cores/<core>.scan.json` × 24 (by `reap-scan cores accept`)
- Modify: `src/reap/scan/cores.py` (a `Spec` whose file or macro was wrong), `tests/test_builtin_data.py`

**Interfaces:**
- Consumes: Task 5's `reap-scan cores scan` and `accept`.
- Produces: 24 stored cores; `tests/test_builtin_data.py::test_every_core_has_stored_facts_with_a_library_name`
  (`builtin.apps.core(c).library_name` non-empty for each of the 24; the 24 names are distinct).

- [ ] **Step 1: Write the failing shipped-data test** above.
- [ ] **Step 2: Run** `uv run reap-scan cores scan` (every core). Each report that says `No stored facts yet` with the expected name is good; a scanner problem names its file: fix the `Spec` (the file path, the macro) and scan that core again, recording each correction in the task file with the line the scan pointed at. A name that differs from the expected table **stops the task**: report the core, the name read and its source line (`where`) to the controller, who rules before anything is accepted (a wrong `library_name` is a path RetroArch never reads, and nothing downstream would show it).
- [ ] **Step 3: Accept each:** `uv run reap-scan cores accept <core>` × 24. `git status` shows 24 new files under `src/reap/data/cores/`.
- [ ] **Step 4: Run** the suite on both Pythons; the shipped-data test passes.
- [ ] **Step 5: Commit:** `The 24 cores' stored facts: library_name from each core's source` (the `Spec` fixes in the same commit, as scanning.md asks of an accept and its scanner change).

### Task 7: RetroArch's per-core and per-system settings

**Files:**
- Modify: `src/reap/settings/step.py` (`_scoped`: the core and content-folder branches, the existing-files listing,
  the layered-files check, the switched-off note), `src/reap/settings/wanted.py` (nothing new beyond Task 3's
  `rescope`; `scoped_effects` helper if wanted)
- Test: `tests/test_settings_step.py`

**Interfaces:**
- Consumes: `Scoped`, `rescope`, `FileWork.scoped` (Task 3); `Apps.core(c).library_name` (Tasks 5–6); `Apps.folders()`
  (Task 1); `effective(values, settings, app=, core=, system=)`.
- Produces, in `reap.settings.step._scoped`, for an app whose facts hold a file place `P` with `P.scope == "core"`,
  `P.layering == "stack"` and `P.keys_from == F` where `F` is a file the app's mapping writes (a route's or the binds'):
  - **the cores:** `C = {spec["core"] for s, spec in run.values["systems"].items() if spec.get("enabled") and spec.get("emulator") == key}`;
    for each `c` in sorted `C`: `facts_c = self.apps.core(c)`; none → `Note(f"{key}: no facts for core {c} yet (reap-scan cores accept {c}); its settings aren't written")`,
    skip. `scoped = Scoped(library_name=facts_c.library_name)`.
  - **in use:** `located = reads.located(P, scoped)`; `located.path is None` with `located.how == "unknown"` and the
    place's `when: key` not holding → one note per app, `f"{key}: {k} is {v}, so the settings for {names} won't take effect"`,
    where `k`/`v` are the condition's key and the value read (never the absent case: an absent key holds as its stored
    default, Task 3) and `names` joins (`join_and`) the cores and systems whose `cores.<c>.settings` or
    `systems.<s>.settings` are set in the config, and no instances for that place; with none set, no note.
  - **which instances:** the core file is managed when `any(where == f"cores.{c}.settings" for _v, where in effective(run.values, self.settings, app=key, core=c).values())`
    or the file exists: the instance's folder (`dirname(located.path)`) is listed once with `ls -A1` (through
    `_names`'s pattern; only when `reads.exists(folder)`), and the file's name is in the listing.
  - **the changes:** `below = {(F, k): v for own-file KeyChanges in the app-level wanted}`;
    `core_changes = rescope(app_wanted(key, mapping, stored, self.settings, effective(..., app=key, core=c), arrangement, storage=storage), facts, "core", scoped, below)`.
  - **the systems:** for each enabled system `s` with `emulator == key` and `core == c`, with a folder `F_s` in
    `self.apps.folders()` (none → the Task 4 note) and a place `P2` with `scope == "content_folder"`, `stack`,
    `keys_from == F`: managed when `any(where == f"systems.{s}.settings" ...)` at `effective(app=key, core=c, system=s)`
    or the file is in the core folder's listing; `below` is the core file's wanted values (`{(F, k): v}` from the
    core-level `app_wanted`, falling back to the app-level); `rescope(..., "content_folder", Scoped(library_name=L, content_folder=F_s), below)`.
  - **the layered-files check (design decision 7):** every other `.cfg` in the core folder's listing that is neither
    the core file nor a managed system file is read (`reads.document` of a one-off `Scoped` isn't right for a game
    file: read it with `reads.dev.read` and `parse(P.format, …)`; a read or parse failure is a note naming the file,
    not a problem); one that holds any key reap manages for that core (`{k for (F, k) in below}`) gets
    `Note(f"{key}: {folder}/{name} sets {first such key} for the games it covers; reap leaves it")`.
  - A system on this app whose settings are set (`where == systems.<s>.settings` for some setting) but for which
    the app has no `content_folder` place: `Note(f"{key}: has no file per folder, so systems.{s}.settings don't apply to it")`
    (settings.md's promise; made in `_scoped`, so for every app with a stored scan, not only RetroArch; a `by_hand`
    mapping builds no Reads and gets no such note).
  - `_scoped` returns the scoped `KeyChange`s and the notes; `_work` appends them to `wanted` before `_files`, and
    `_files` handles the instances (Task 3). A scoped `KeyChange` carries no `folder`, so `_key_folders` and
    `_keeping` ignore it.

- [ ] **Step 1: Write the failing tests** in `tests/test_settings_step.py`, on the `nova` fixture with RetroArch's data folder at `/storage/emulated/0/RetroArch` (path access; its `retroarch.cfg` holds `auto_overrides_enable = "true"` unless a test says otherwise) and a `snes9x` stored core in the test data (or the shipped one: `Apps()` reads `data/cores/`, so after Task 6 the shipped facts serve):

```python
SNES_NINTENDO = SNES + "cores: {snes9x: {settings: {controls: {layout: nintendo}}}}\n"
CORE_CFG = f"{STORAGE}/RetroArch/config/Snes9x/Snes9x.cfg"

def test_a_core_override_gets_the_four_face_binds_swapped_and_apply_creates_it(tmp_path):
    b = nova_bench(tmp_path, config=SNES_NINTENDO)
    plan = b.step.plan(b.run, b.earlier)
    core = [l for l in set_lines(plan) if "Snes9x/Snes9x.cfg" in l]
    assert len(core) == 4 and any(key_of(l) == "input_player1_a_btn" and l.endswith("(absent) -> '97'") for l in core)   # south takes east's keycode
    assert not any("Snes9x/Snes9x.cfg" in l and key_of(l).startswith("input_enable_hotkey") for l in set_lines(plan))  # hotkeys equal retroarch.cfg's: not added
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[CORE_CFG] == b'input_player1_a_btn = "97"\ninput_player1_b_btn = "96"\ninput_player1_x_btn = "100"\ninput_player1_y_btn = "99"\n'
    assert not any("Snes9x" in l for l in set_lines(b.step.plan(b.run, b.earlier)))

def test_an_existing_core_file_is_managed_without_a_config_entry_and_a_stale_key_is_rewritten(tmp_path):  # decision 4
    b = nova_bench(tmp_path, config=SNES)
    b.dev.remote_files[CORE_CFG] = b'input_player1_a_btn = "97"\nvideo_driver = "gl"\n'
    plan = b.step.plan(b.run, b.earlier)
    core = [l for l in set_lines(plan) if "Snes9x/Snes9x.cfg" in l]
    assert [key_of(l) for l in core] == ["input_player1_a_btn"] and core[0].endswith("'97' -> '96'")
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[CORE_CFG] == b'input_player1_a_btn = "96"\nvideo_driver = "gl"\n'

def test_two_systems_on_one_core_get_their_own_folder_files_and_no_core_file(tmp_path):  # Review Focus 4
    config = "systems: {nintendo_game_boy: {enabled: true, settings: {controls: {layout: nintendo}}}, nintendo_game_boy_color: {enabled: true, settings: {hotkeys: {menu: north}}}}\n"
    plan = nova_bench(tmp_path, config=config).step.plan(...)
    shown = {line[34:58].strip() for line in set_lines(plan)}
    assert shown == {"retroarch.cfg", "Gambatte/gb.cfg", "Gambatte/gbc.cfg"}
    assert [key_of(l) for l in set_lines(plan) if "gbc.cfg" in l] == ["input_menu_toggle_btn"]

def test_overrides_switched_off_note_and_write_nothing_scoped(tmp_path):
    b = nova_bench(tmp_path, config=SNES_NINTENDO, cfg=CFG + b'auto_overrides_enable = "false"\n')
    plan = b.step.plan(b.run, b.earlier)
    assert not any("Snes9x" in l for l in set_lines(plan))
    assert "retroarch: auto_overrides_enable is false, so the settings for snes9x won't take effect" in plan.notes

def test_a_game_override_that_sets_a_managed_key_is_noted_and_left(tmp_path):  # decision 7
    b = nova_bench(tmp_path, config=SNES_NINTENDO)
    b.dev.remote_files[f"{STORAGE}/RetroArch/config/Snes9x/Super Mario World.cfg"] = b'input_player1_a_btn = "99"\n'
    plan = b.step.plan(b.run, b.earlier)
    assert f"retroarch: {STORAGE}/RetroArch/config/Snes9x/Super Mario World.cfg sets input_player1_a_btn for the games it covers; reap leaves it" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[f"{STORAGE}/RetroArch/config/Snes9x/Super Mario World.cfg"] == b'input_player1_a_btn = "99"\n'

def test_a_core_without_stored_facts_is_noted(tmp_path, monkeypatch):  # Apps.core -> None
def test_system_settings_for_an_app_with_no_folder_file_are_noted(tmp_path):  # PPSSPP with systems.sony_playstation_portable.settings -> "ppsspp: has no file per folder, so systems.sony_playstation_portable.settings don't apply to it"
def test_a_library_name_with_spaces_is_quoted_in_commands_and_shown_plain(tmp_path):  # Review Focus 1: sega_genesis on genesis_plus_gx with cores.genesis_plus_gx.settings; the plan line holds "Genesis Plus GX/Genesis Plus GX.cfg"; every dev.commands entry naming it holds shlex.quote(...)
```

- [ ] **Step 2: Run to verify they fail.**
- [ ] **Step 3: Implement `_scoped`'s core and content-folder branches** in `step.py` as the Interfaces say, with `_names` reused for the listing.
- [ ] **Step 4: Run** `tests/test_settings_step.py`, then both Pythons' suites.
- [ ] **Step 5: Commit:** `RetroArch's per-core and per-system settings: override files per library_name and content folder`.

### Task 8: docs

**Files:**
- Modify: `docs/spec.md` (Status; feature 13's list gains the core facts and the folder table; feature 14's "How"),
  `docs/topics/writing.md` ("ES-DE and RetroArch's cores" rewritten as built, with every note Task 7 added (a core
  with no facts, a switched-off place, a core folder reap can't list, a game file holding a managed key, an app with
  no per-folder file) and the rule that a core's file is managed when its settings are set or the file exists; "The file route" step 2 and 5 for a
  created scoped file; "Where a place is now": a grant whose folder is gone is ignored, and a `when: key` condition
  on an absent key reads the key's stored default; "Files that don't exist yet": an app whose own files aren't there
  yet gets no per-system file, with its note; the plan's sample lines, 24 wide; "Encoders and formats": four handlers are built and
  `es_gamelist_xml` leaves the waiting list; "What reap records" unchanged), `docs/topics/scanning.md` (line 3's
  "facts about apps and models" gains the systems' folders, as the parser's description now says; "Files per
  core, folder, game or system": the `{controller}` note; "Systems"; the mapping table: the `emulator` block, its
  checks, and the rule that a route or `binds` names an unscoped file; "Cores": the one file, `reap-scan cores`, the `Spec`, the branch rule; a "The folder table" section:
  `reap-scan folders import`, `data/folders.json`; "Running it": the four new commands), `docs/topics/settings.md`
  ("Overrides": where a core's and a system's settings go, as built; "An app's own keys": the options line),
  `docs/topics/configuration.md` (`cores.<core>.options`'s line; the systems' folder sentence), `docs/architecture.md`
  (module rows for `scan/cores.py`, `scan/folders.py` (`read_layout`, `check_against_scan`, `layout_label`),
  `data/cores/`, `data/folders.json`; the `settings/*` rows for `places.switched_off` and the Task 7 helpers,
  `Scoped`, `rescope`, `frontend_changes`, `_scoped`; the testing seams row for the core scanner), `docs/topics/cli.md`
  (nothing: `reap-scan` is scanning.md's), `tasks/backlog.md` (lines 138–142 and 162–164 leave; 157–158 reworded to
  the core options plan; new lines for what this plan parks: the schema gap behind `LegacyGamelistFileLocation` (a
  file-exists condition on an alternative; until then writing.md says reap writes the data folder's gamelist and ES-DE
  reads a gamelist beside the ROMs instead when that key is on and the file exists), and the device check that RetroArch
  and ES-DE save over a file reap created with `cp` (the shell user's))
- Test: `tests/test_docs_terms.py` (runs as is; a new phrasing it refuses is fixed in the doc)

- [ ] **Step 1: Read** the design's "Not in this plan" and "Decisions", and each doc section named above, end to end.
- [ ] **Step 2: Edit the docs.** Every sentence that said "isn't built yet" for the per-system emulator or the scoped files goes, or says what is built: the promise and the code must point the same way (a reviewer checks the direction of every changed promise). The `first` bullet in writing.md's "ES-DE and RetroArch's cores" (remaps replacing the core's file) goes: zero cases (decision 7). Core options stay "not built", pointing at the core options plan.
- [ ] **Step 3: Run** `uv run pytest tests/test_docs_terms.py tests/test_builtin_data.py -q`, then `grep -rn "isn't built yet\|not built yet\|aren't built yet" docs/` and check each hit is still true.
- [ ] **Step 4: Commit:** `docs: per-core, per-system and gamelist files as built; reap-scan cores and folders; backlog`.

## Self-review

- **Spec coverage.** Design pieces 1 → Task 5–6; 2 → Task 1; 3, 4 → Task 3; 5 → Task 2; 6, 7 → Task 4 (ES-DE) and
  Task 7 (RetroArch); 8 → Task 7; 9 → Task 5 (`_check_options`) and Task 7 (the per-folder note); 10 → Task 8;
  11 → each task's tests. Decisions: 1 (scope, cores last) ordering and step 6 of Running; 2 → Task 5; 3 → Task 1;
  4 → Task 7's existing-file and stale-key tests; 5 → Task 4's `below = commands[0].label`; 6 → `prefer` empty, the
  note; 7 → Task 7's game-file test; 8 → **changed by the pre-flight ruling** (Task 4's Interfaces): neither the skip
  (the step may name no app's key) nor a ROM-folder alternative (ES-DE reads that file only when it exists, so a
  created one would hide the user's gamelist) is built; reap writes the data folder's gamelist, the docs say when ES-DE
  reads another, and the schema gap goes on the backlog; 9 → Task 3's `_grant` rule and
  `test_a_grant_whose_folder_is_gone_is_ignored` (found missing on the first pass and added; both picks in one folder
  need no code). 10 → Task 3's `shown` and the 24-wide column; 11 → Running.
- **Step scan.** Task 4's step test fixtures (`esde`, `esde_default`, `esde_legacy`) are named, not written: the
  implementer builds them from the existing ES-DE tests in `test_settings_step.py` (an ES-DE installed from
  `extra-apks/`, granted, its data folder in the grant table, `es_settings.xml` present). Task 7's `nova_bench(tmp_path,
  config=, cfg=)` is a small helper over `bench`/`planned`/`install` that the implementer writes. Both are one
  reasonable thing each.
- **Type consistency.** `Scoped` is defined in `wanted.py` and imported by `places.py`, `files.py`, `step.py` (the
  existing import direction). `KeyChange.below` is `str | None`; `same(..., below=)` takes the same. `Apps.core` returns
  `StoredCore | None` in Task 5 and Task 7 reads `.library_name`. `frontend_changes` takes `(system_id, folder,
  emulator_app, core)` tuples in Task 4 and Task 4's step branch builds exactly those. `Report` is reused by Task 5's
  compare with its existing fields.
- **Review Focus.** 1 → Task 7's spaces test; 2 → Task 3's `_holds` test; 3 → Task 4's no-command test; 4 → Task 7's
  two-systems test; 5 → Task 3's unparsable-instance test.
- **Proportion.** The design is 190 lines; this plan is about 560, with tests as code and bodies as signatures. The
  `Spec` table is data the implementer can't derive, not code.

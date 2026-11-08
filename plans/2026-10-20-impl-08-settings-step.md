# impl-08: the settings step

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `reap plan` and `reap apply` set the controller mode and write the settings the five mapped apps can take:
the file route (RetroArch's cfg, PPSSPP's INI files, ES-DE's settings XML), the by-hand routes and the whole-app
by-hand mappings, the controller binds, and the purpose folders where an app's places allow it.

**Architecture:** a `reap.settings` package at layer 5 (formats, encoders, wanted values, places, the controller mode,
the step), a `reap.access` module at layer 3 (what an app can reach on this device), the APK reader and `dumpsys
package` reader grown for storage facts, the grants step deriving its grants from the APK, two new `state.json`
sections and the originals folder. Every app is data: the step knows no app by name.

**Tech stack:** Python 3.11+, stdlib only (`re`, `shlex`, `urllib.parse`), pytest, `FakeDevice`.

**Spec:** `plans/2026-10-20-impl-08-design.md` (the design view with the user's decisions), and the docs it rests on:
`docs/topics/writing.md` (the step's contract), `docs/topics/settings.md`, `docs/topics/scanning.md` (Places, the
mapping, the facts), `docs/topics/install.md` (storage access, grants, state), `docs/architecture.md`.

## Running this plan (for a fresh session)

The user chose subagent-driven execution on a branch (design decision 13, 2026-10-20), as impl-02 through impl-07 ran.
The memory notes `plan-execution-mode`, `subagent-models`, `git-main-useful-commits`, `lean-verification-no-rituals`
and `worktree-removal-keeps-docs` apply; this section repeats what a new session needs.

1. **Read first:** this plan and its spec; the docs named above; `src/reap/appdata.py` (`Place`, `Alternative`, `Mover`,
   `Key`, `Route`, `Binds`, `ByHand`, `Mapping`, `Controller`, `Arrangement`, `Signal`, `Apps`, `find_key`, `text`);
   `src/reap/run.py`, `src/reap/pipeline.py`, `src/reap/cores/step.py` (the step pattern), `src/reap/install/step.py`
   (`AppsPlan`), `src/reap/install/grants.py`, `src/reap/device/adb.py`, `src/reap/device/facts.py`, `src/reap/state.py`,
   `src/reap/config/settings.py` (`effective`), `tests/fakes.py`, `tests/fakeretroarch.py`, `tests/test_adding_a_setting.py`.
   The run's working doc is `tasks/2026-10-20-impl-08-settings-step.md`: keep it updated as it goes, timestamps from
   `date "+%Y-%m-%d %H:%M %Z"`, never from memory.
2. **Branch and worktree:** `EnterWorktree` named `impl-08-settings-step`, then `git branch -m impl-08-settings-step`
   inside. Baseline: 894 passed, 1 skipped on both Pythons at `main` `6a6b249` or later.
3. **SDD workspace by hand** under `.superpowers/sdd/impl-08-settings-step/` (the guard refuses the skill's scripts):
   `mkdir`, a `plan-path` marker, `.gitignore` with `*`, a `progress.md` ledger. Briefs cut with `sed -n` by this plan's
   line ranges; review packages are three plain `git log/diff` redirects to one file. Keep the word "git" out of heredoc
   prose fed to python.
4. **Pre-flight first:** one read-only Opus 5.5 subagent applies the plan's code in a scratch copy under the scratchpad,
   runs the suite there, and reports Critical/Important/Minor findings against the plan text; rule on each in the ledger
   and edit the plan (worktree and main checkout, by `cp`) before Task 1. Its brief lists the backlog lines that touch
   this plan's files (the "→ impl-08" lines in `tasks/backlog.md`).
5. **Per task:** a fresh Opus 5.5 implementer with the task's brief (its own task file
   `tasks/2026-10-20-impl-08-task-N-<name>.md`, which it `git add`s by name, never `tasks/`); a fresh Opus 5.5 reviewer
   on the task's diff; fix rounds as needed (cap 5). Commits per task are authorized by the user's choice of this
   execution method for this plan, subject line only. Counts in briefs are expectations, not limits.
6. **Task 6 may be skipped** by the user's word (design decision 1). Ask before starting it. Task 7 runs either way.
7. **Whole-branch review** (Opus 5.5) after the last task; a fix wave if needed; the ledger appended to the run's task
   file; the task file copied to the main checkout; the session reports. **Merging waits on the user**; so does removing
   the worktree. `git merge-tree --write-tree main impl-08-settings-step` first.
8. **After the merge, the device step is the user's** (memory `device-steps-wait-for-ready`): `reap plan` on the Nova
   first, read-only; `reap apply` on their "ready"; `reap plan` again. What the apps show is phase 6's check. Two
   read-only captures belong to the same step, before `apply`: `adb shell dumpsys activity permissions` (the grant
   table's line shape, which no record in the repo holds; `uri_grants` parses any tree URI in the UID block until then)
   and `adb exec-out cat /nonexistent; echo $?` (whether `exec-out` carries an exit status; `read` checks `[ -f ]` first
   so it doesn't depend on it).

## Global Constraints

- Layers (`docs/architecture.md`, enforced by `tests/test_architecture.py`): `reap.access` is layer 3 (beside `reap.run`
  and `reap.scan`; it imports `reap.apk` and `reap.device` only); `reap.settings` is layer 5 (it may import `reap.install`
  and below, never `reap.cores`, which shares its layer). Every new unit joins the layer table in the task that creates it.
- The suite stays green on both Pythons: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- Commit messages: a subject line only, no trailers.
- Vocabularies are `reap.appdata`'s: `SLOTS`, `BUTTONS`, `ENCODERS`, `FORMATS`, `PURPOSES`, `VOLUMES`, `ARRANGEMENTS`.
- Only the managed keys change in a file; every other byte stays. Files are written by push-then-`mv`, never in place.
- The step never writes a `bios` or `firmware` place, never deletes a device file except its own `<file>.reap-tmp`, and
  never runs `pm uninstall` or `pm clear`. Every device path in a shell command goes through `shlex.quote`.
- The step is data-driven: no app key, package or file name appears in `reap.settings` or `reap.access`.
- Docs hold current facts only; spec Status first, then the topic docs.
- `reap.state.now` is the clock; `reap.settings.step.sleep` is the one wait, replaced in tests.

## Review Focus

1. A file with CRLF endings, a trailing line without an ending, or a byte that isn't UTF-8: untouched lines come back
   byte-identical, an appended line uses the file's own ending, and nothing raises on the byte. (Task 1)
2. A key that appears twice in a file (RetroArch rewrites `retroarch.cfg` whole, but a hand-edited copy can repeat a
   line): reading takes the last occurrence; writing changes every occurrence, so the file has one meaning whichever
   the app reads. (Task 1)
3. An app the apps step installs in this run: no `dumpsys` entry, no files. `plan` predicts access from the APK, lists
   every key as `(absent) -> value`, and says the first run creates the files; `apply` launches once, closes, and
   re-checks; a file still missing is a pending outcome, never a crash on a missing `cat`. (Task 5)
4. `settings get` printing `null` (a fresh device) or text that is neither of the switch's values: the mode is listed
   as a change; `apply` reads back after the put and fails the mode when it didn't take. (Task 2, Task 5)
5. A grant table holding a URI whose authority isn't `com.android.externalstorage.documents`, or whose volume isn't
   `primary` or an `XXXX-XXXX` id: ignored, never decoded into a path. (Task 4)

---

### Task 1: format handlers, and the newline refusal

**Files:**
- Create: `src/reap/settings/__init__.py` (docstring only), `src/reap/settings/formats.py`
- Modify: `src/reap/config/validate.py` (`_check_raw`, `_check_raw_level`: the file's format reaches `check_raw_value`), `src/reap/appdata.py` (`check_raw_value` gains `format: str | None = None`), `docs/architecture.md` (layer table: `reap.settings` at layer 5, holds "the settings step: formats, encoders, wanted values, places, the controller mode"; module table row for `settings/formats.py`)
- Test: `tests/test_settings_formats.py`, `tests/test_validate.py`

**Interfaces:**
- Produces, in `reap.settings.formats`:
  - `FORMATS_HANDLED = ("retroarch_cfg", "ini", "es_settings_xml")`; every other `appdata.FORMATS` name raises `FormatError` from `parse`.
  - `class FormatError(ReapError)`: the message names the format and, for a line the handler can't follow, the 1-based line number and the line.
  - `class Document(Protocol)`: `get(key: tuple[str, ...]) -> str | None` (the last occurrence's value, unquoted and unescaped; `None` when absent); `set(key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None` (every occurrence rewritten, or the key appended); `keys() -> list[tuple[str, ...]]` (in file order, each once); `render() -> bytes`.
  - `parse(format: str, data: bytes) -> Document`. Text is `data.decode("utf-8", "surrogateescape")`, split with `splitlines(keepends=True)`; `render` joins and encodes with `surrogateescape`. A new line takes the ending of the file's first line (`\r\n` if it ends so, else `\n`); when the last line has no ending, one is added before anything is appended.
  - `retroarch_cfg`: a key line is `^(\s*)([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$` where the value is `"…"` quoted or bare; `#` lines, blank lines, and any other line the pattern doesn't match are kept verbatim. Key paths are one name. `set` rewrites each occurrence as `{key} = "{value}"` + the line's ending (RetroArch quotes every value); append is the same line at the end.
  - `ini`: `[Section]` headers (`^\s*\[([^\]]+)\]\s*$`), key lines `^\s*([^=;#\[][^=]*?)\s*=\s*(.*?)\s*$` (names may hold spaces: PPSSPP's `Save State`), `;`/`#` comments, blank lines; any other line is kept verbatim. Key paths are `(section, name)`; a key line before any header is `("", name)`. `set` rewrites each occurrence in its section as `{name} = {value}` + ending; append goes after the section's last key line (before the blank lines that end the section), or, for a missing section, `[Section]` then the line at the end of the file, with one blank line before the header when the file's last line isn't blank.
  - `es_settings_xml`: a line that is blank, `<?xml …?>`, a `<!-- … -->` comment, or `^\s*<(\w+)\s+name="([^"]*)"\s+value="([^"]*)"\s*/>\s*$` is followed; anything else raises `FormatError`. Key paths are `(name,)`. `get` unescapes `&amp; &lt; &gt; &quot; &apos;`; `set` escapes the same five and rewrites the `value` attribute in place; append is `<{el} name="{name}" value="{value}" />` where `el` comes from `key_type`: `bool` → `bool`, `int` → `int`, `float` → `float`, anything else → `string`; a `key_type` of `None` on append raises `FormatError("es_settings_xml needs the key's type to add <name>")`.
- Produces, in `reap.appdata`: `check_raw_value(key, value, format: str | None = None)`: a `str` value holding `"\n"` or `"\r"` when `format in ("retroarch_cfg", "ini")` → `"a value on a line format can't hold a line break"`. `_check_raw` passes `files[file].format` down to `_check_raw_level`, which passes it to `check_raw_value`.

- [ ] **Step 1: Write the failing format tests** in `tests/test_settings_formats.py`:

```python
CFG = b'# comment\ninput_enable_hotkey_btn = "109"\nsavefile_directory = "default"\nvideo_driver = "gl"\n'

def test_retroarch_cfg_reads_quoted_values_and_rewrites_only_the_key():
    doc = parse("retroarch_cfg", CFG)
    assert doc.get(("savefile_directory",)) == "default" and doc.get(("missing",)) is None
    doc.set(("savefile_directory",), "/storage/emulated/0/Save Files")
    assert doc.render() == CFG.replace(b'savefile_directory = "default"', b'savefile_directory = "/storage/emulated/0/Save Files"')

def test_retroarch_cfg_appends_a_missing_key_quoted():
    doc = parse("retroarch_cfg", CFG); doc.set(("input_player1_a_btn",), "96")
    assert doc.render() == CFG + b'input_player1_a_btn = "96"\n'

def test_a_repeated_key_reads_last_and_writes_every_occurrence():  # Review Focus 2
    doc = parse("retroarch_cfg", b'a = "1"\nb = "x"\na = "2"\n')
    assert doc.get(("a",)) == "2"; doc.set(("a",), "3")
    assert doc.render() == b'a = "3"\nb = "x"\na = "3"\n' and doc.keys() == [("a",), ("b",)]

def test_crlf_and_a_missing_final_newline_and_a_bad_byte_round_trip():  # Review Focus 1
    data = b'a = "1"\r\nb = "\xff"\r\nc = "3"'
    doc = parse("retroarch_cfg", data)
    assert doc.render() == data
    doc.set(("d",), "4")
    assert doc.render() == data + b'\r\nd = "4"\r\n'

INI = b"[General]\nFirstRun = False\n\n[ControlMapping]\nCross = 10-96\nSave State = 10-109:10-103\n"

def test_ini_keys_are_section_and_name_and_a_new_key_joins_its_section():
    doc = parse("ini", INI)
    assert doc.get(("ControlMapping", "Save State")) == "10-109:10-103" and doc.get(("General", "FirstRun")) == "False"
    doc.set(("General", "Language"), "en_US")
    assert doc.render() == b"[General]\nFirstRun = False\nLanguage = en_US\n\n[ControlMapping]\nCross = 10-96\nSave State = 10-109:10-103\n"

def test_ini_adds_a_missing_section_at_the_end():
    doc = parse("ini", INI); doc.set(("Graphics", "iShowStatusFlags"), "3")
    assert doc.render().endswith(b"Save State = 10-109:10-103\n\n[Graphics]\niShowStatusFlags = 3\n")

ES = b'<?xml version="1.0"?>\n<bool name="InputSwapButtons" value="false" />\n<string name="MediaDirectory" value="" />\n'

def test_es_settings_xml_rewrites_the_value_attribute_and_escapes():
    doc = parse("es_settings_xml", ES)
    assert doc.get(("InputSwapButtons",)) == "false"
    doc.set(("InputSwapButtons",), "true"); doc.set(("MediaDirectory",), 'a&b"c')
    assert doc.render() == ES.replace(b'value="false"', b'value="true"').replace(b'value=""', b'value="a&amp;b&quot;c"')

def test_es_settings_xml_appends_an_element_named_by_the_key_type_and_needs_it():
    doc = parse("es_settings_xml", ES); doc.set(("ScreensaverTimer",), "300000", key_type="int")
    assert doc.render().endswith(b'<int name="ScreensaverTimer" value="300000" />\n')
    with pytest.raises(FormatError, match="needs the key's type"):
        parse("es_settings_xml", ES).set(("Other",), "x")

def test_a_line_a_handler_cannot_follow_names_the_line():
    with pytest.raises(FormatError, match=r"es_settings_xml.* line 2: <root>"):
        parse("es_settings_xml", b'<?xml version="1.0"?>\n<root>\n')
    with pytest.raises(FormatError, match="xml: no handler"):
        parse("xml", b"")
```

- [ ] **Step 2: Run** `uv run pytest tests/test_settings_formats.py -q`: FAIL (no module).
- [ ] **Step 3: Implement `reap.settings.formats`** as the Interfaces say: one class per format over a shared line list; `_Lines` keeps `(text, ending)` per line so endings survive. Add the layer-table row and the module-table row.
- [ ] **Step 4: Run**: PASS; `uv run pytest tests/test_architecture.py -q`: PASS.
- [ ] **Step 5: Write the failing validation test** in `tests/test_validate.py`, beside the raw-key tests there (grep `raw` for the fixture that builds a config with `apps.retroarch.raw`). Use the shipped `Apps()` (the test module's own `apps` fixture has made-up facts without this key) and a key of `type: string` in `retroarch.cfg`'s stored scan (grep `"type": "string"` in `src/reap/data/apps/retroarch.scan.json`; `netplay_nickname` is stored as `path`, so not that one; call it `<key>` below):

```python
def test_a_raw_string_with_a_line_break_is_refused_on_a_line_format(...):
    # apps.retroarch.raw.retroarch.cfg.<key>: "a\nb"
    ...match=r"apps.retroarch.raw.retroarch.cfg.<key>: a value on a line format can't hold a line break"
```

- [ ] **Step 6: Run**: FAIL. **Step 7: Implement** the `format` parameter and the two pass-throughs. **Step 8: Run** the suite on both Pythons: PASS.
- [ ] **Step 9: Commit**: `reap.settings.formats: retroarch_cfg, ini and es_settings_xml handlers; a line break in a raw value is refused on line formats`.

---

### Task 2: encoders, wanted values and the controller mode

**Files:**
- Create: `src/reap/settings/encoders.py`, `src/reap/settings/wanted.py`, `src/reap/settings/controller.py`
- Modify: `docs/architecture.md` (module table rows)
- Test: `tests/test_settings_encoders.py`, `tests/test_settings_wanted.py`, `tests/test_settings_controller.py`

**Interfaces:**
- Consumes: `reap.appdata` (`Arrangement`, `Signal`, `Controller`, `Switch`, `Mapping`, `Route`, `Binds`, `StoredScan`, `Setting`, `ENCODERS`, `BUTTONS`, `text`, `load_controller`, `data_dir`); `reap.state.now`.
- Produces, in `reap.settings.encoders`:
  - `class Unencodable(Exception)`: its message is the note `plan` prints.
  - `encode(encoder: str, value: Any, *, values: tuple[tuple[str, str], ...] | None, unbound: str | None, arrangement: Arrangement | None, chord: str | None = None) -> str`:
    - `text`: the `values` entry for `text(value)` when there is one, else `text(value)`.
    - `keycode`: `value == "none"` → the `values` entry for `none`, else `unbound`, else `Unencodable("no word for an unbound button in <this mapping>")`; otherwise `arrangement is None` → `Unencodable("no controller facts for this model")`; `slot = arrangement.slots[value]` (`value` is a slot name; a name not in `SLOTS` is a `ValueError`, a programming error); `slot is None` → `Unencodable("<value> sends nothing on this model")`; `slot.key is None` → `Unencodable("<value> sends only an axis on this model; probe it with reap-scan models probe --slots <value>")`; else `str(slot.key)`.
    - `ppsspp_binding`: `_input(slot)` is `10-<key>` when the slot has a key, else `10-<4000 + axis*2 + (1 if sign == "-" else 0)>`; `none` as for `keycode`; `chord` given → `f"{_input(chord slot)}:{_input(value slot)}"`; a `None` slot → `Unencodable` as above.
    - `device_name`: `arrangement.pad.name`; no arrangement → `Unencodable`.
  - `HANDLERS: dict[str, Callable[..., str]]`, one entry per `ENCODERS` name.
- Produces, in `reap.settings.wanted`:
  - `@dataclass(frozen=True) KeyChange(file: str, key: tuple[str, ...], value: str, label: str)` (`label`: `hotkeys.menu`, `bind south`, `folders.saves`).
  - `@dataclass(frozen=True) Instruction(label: str, text: str, folder: str | None = None)`: `folder` is a folder reap creates before listing it (a picker move).
  - `@dataclass(frozen=True) Note(text: str)`.
  - `SWAP = {"south": "east", "east": "south", "west": "north", "north": "west"}`.
  - `arrangement_for(controller: Controller | None, mode: str) -> tuple[Arrangement | None, str | None]`: `(None, "no controller facts for this model: the controller mode isn't set and its apps get no binds")` without facts; `(the one arrangement, "<model> has one arrangement, <name>; device.controller_mode: <mode> doesn't apply")` when the mode isn't one of a one-arrangement model's; `(arrangements[mode], None)` otherwise.
  - `app_wanted(app: str, mapping: Mapping, stored: StoredScan | None, settings: dict[str, Setting], effective: dict[str, tuple[Any, str]], arrangement: Arrangement | None, storage: str = "/storage/emulated/0") -> list[KeyChange | Instruction | Note]`, in this order (folders are Task 4's and take no line here, except inside a `by_hand` block):
    1. `mapping.by_hand`: one `Instruction(name, f"{name} = {shown}, {by_hand.where}")` per non-device setting in `settings`, in `settings` order, where `shown` is `text(value)`, or for a `folders.*` setting the absolute folder (`app_wanted` takes `storage: str` for that; see the signature); nothing else.
    2. The hotkey shape: `"modifier"` when `stored.facts.input.modifier` is set; else `"chords"` when `mapping.chords and mapping.chords.takes`; else `"none"`. `mod = text(effective["hotkeys.modifier"][0])`.
    3. For each `(name, route)` in `mapping.settings`, in mapping order:
       - a `hotkeys.*` route other than `hotkeys.modifier` under shape `"none"` with `mod != "none"`: skipped; one `Note(f"{app} can't hold {mod} as a hotkey modifier; set apps.{app}.settings.hotkeys.modifier: none to bind each hotkey to its button alone")` for the whole app;
       - `chord = mod` for a `hotkeys.*` route other than the modifier under shape `"chords"` with `mod != "none"`, else `None`;
       - `route.route == "file"`: `encode(route.encoder, value, values=route.values, unbound=mapping.unbound, arrangement=arrangement, chord=chord)` → `KeyChange(route.file, route.key, encoded, name)`; `Unencodable` → `Note(f"{app} {name}: {exc}")`;
       - `route.route == "by_hand"`: `shown` is the `values` entry for `text(value)` when there is one, else `text(value)`; `Instruction(name, f"{name}: {route.where} = {mod} + {shown}" if chord and text(value) != "none" else f"{name}: {route.where} = {shown}")` (a hotkey set to `none` names no chord);
       - any other route: `Note(f"{app} {name}: the {route.route} route isn't built")`.
    4. One `Note(f"{app} {name}: no key for it")` for every non-device, non-`folders.*` setting in `settings` with no route (and no `by_hand` block), except `controls.layout` when the mapping has `binds` (the swap carries it) and `hotkeys.modifier` whenever the shape isn't `"modifier"` (no key could take it; under `"none"` the app note already says it). As built after review (writing.md:243): when the mapping routes no `hotkeys.*` at all, one `Note(f"{app}: no hotkey keys")` replaces the per-action hotkey notes.
    5. `mapping.binds`: no arrangement → `Note(f"{app}: no controller facts for this model, so no binds")`; else `swap = text(effective["controls.layout"][0]) == "nintendo" and "controls.layout" not in mapping.settings`; for each `(slot, key)` in `binds.slots`: `source = SWAP.get(slot, slot) if swap else slot`; `encode(binds.encoder, source, values=None, unbound=mapping.unbound, arrangement=arrangement)` → `KeyChange(binds.file, key, encoded, f"bind {slot}")`; `Unencodable` → `Note(f"{app} bind {slot}: {exc}")`.
- Produces, in `reap.settings.controller`:
  - `@dataclass(frozen=True) ModePlan(mode: str, switch: Switch | None, current: str | None, wanted: str | None, note: str | None)` with `changes -> bool` (`switch is not None and current != wanted`) and `line -> str | None` (`f"  {'controller mode':<16} {mode:<14} {switch.table} {switch.key}: {current} -> {wanted}"`).
  - `plan_mode(dev: DeviceLike, controller: Controller | None, mode: str) -> ModePlan`: `controller is None` or `controller.switch is None` → no switch, `note` from `arrangement_for`; else `current = dev.shell(f"settings get {table} {key}").strip()` (`"null"` stays the text `null`, which never equals a value; Review Focus 4), `wanted = switch.values[mode]`.
  - `apply_mode(dev: DeviceLike, plan: ModePlan) -> Outcome | None`: `None` when nothing changes; else `settings put {table} {key} {wanted}`, read again; `Outcome(True, f"controller mode: {table} {key} = {wanted}")`, or `Outcome(False, f"controller mode: {table} {key} is {got} after writing {wanted}")`.

- [ ] **Step 1: Write the failing encoder tests** (`NOVA = load_controller(data_dir() / "models", "rp-nova")`, likewise `THOR`, `DMG`):

```python
def test_every_encoder_name_has_a_handler(): assert set(HANDLERS) == set(ENCODERS)
def test_keycode_writes_the_slots_keycode_in_this_arrangement():
    assert encode("keycode", "south", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "96"
    assert encode("keycode", "south", values=None, unbound="nul", arrangement=NOVA.arrangements["retro"]) == "97"
def test_none_is_the_mappings_unbound_word(): assert encode("keycode", "none", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "nul"
def test_an_axis_only_slot_cannot_be_a_keycode():
    with pytest.raises(Unencodable, match=r"r2 sends only an axis on this model; probe it with reap-scan models probe --slots r2"):
        encode("keycode", "r2", values=None, unbound="nul", arrangement=THOR.arrangements["xbox"])
def test_a_slot_with_key_and_axis_uses_the_key(): assert encode("keycode", "r2", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "105"
def test_ppsspp_binding_prefers_the_key_and_falls_back_to_the_axis_form():
    assert encode("ppsspp_binding", "r2", values=None, unbound="", arrangement=NOVA.arrangements["xbox"]) == "10-105"
    assert encode("ppsspp_binding", "r2", values=None, unbound="", arrangement=THOR.arrangements["xbox"]) == "10-4036"   # axis 18, +
    assert encode("ppsspp_binding", "up", values=None, unbound="", arrangement=NOVA.arrangements["xbox"]) == "10-4033"   # axis 16, -
def test_ppsspp_binding_chords_the_modifier_first():
    assert encode("ppsspp_binding", "west", values=None, unbound="", arrangement=NOVA.arrangements["xbox"], chord="select") == "10-109:10-99"
def test_text_uses_the_values_table_by_text(): assert encode("text", "nintendo", values=(("xbox", "false"), ("nintendo", "true")), unbound=None, arrangement=None) == "true"
def test_device_name_is_the_pads_name(): assert encode("device_name", None, values=None, unbound=None, arrangement=NOVA.arrangements["xbox"]) == "Xbox Wireless Controller"
def test_no_controller_facts_is_unencodable_for_a_keycode():
    with pytest.raises(Unencodable, match="no controller facts"): encode("keycode", "south", values=None, unbound="nul", arrangement=None)
```

- [ ] **Step 2: Run**: FAIL. **Step 3: Implement `encoders.py`.** **Step 4: Run**: PASS.
- [ ] **Step 5: Write the failing wanted tests**, with `apps = Apps()` (shipped data), `settings = load_settings()`, and `eff(**over)` building `effective()`'s shape from the defaults (`{"hotkeys.modifier": ("select", "settings"), …}`):

```python
def test_retroarch_gets_the_modifier_each_hotkey_and_four_face_binds():
    got = app_wanted("retroarch", apps.mapping("retroarch"), apps.stored("retroarch"), settings, eff(), NOVA.arrangements["xbox"])
    changes = {c.key: c.value for c in got if isinstance(c, KeyChange)}
    assert changes[("input_enable_hotkey_btn",)] == "109" and changes[("input_menu_toggle_btn",)] == "99"
    assert changes[("input_toggle_fast_forward_btn",)] == "105"
    assert changes[("input_player1_a_btn",)] == "96" and changes[("input_player1_b_btn",)] == "97"
    assert [n.text for n in got if isinstance(n, Note)] == []
def test_nintendo_layout_swaps_the_four_face_binds_when_the_app_has_no_swap_key():
    got = app_wanted("retroarch", ..., eff(**{"controls.layout": "nintendo"}), NOVA.arrangements["xbox"])
    assert {c.key: c.value for c in got if c.label.startswith("bind")}[("input_player1_a_btn",)] == "97"
def test_ppsspp_hotkeys_are_chords_and_show_fps_gets_a_note():
    got = app_wanted("ppsspp", ...)
    assert {c.key: c.value for c in got if isinstance(c, KeyChange)}[("ControlMapping", "Pause")] == "10-109:10-99"
    assert "ppsspp hotkeys.show_fps: no key for it" in [n.text for n in got if isinstance(n, Note)]
def test_ppsspp_with_no_modifier_binds_each_hotkey_alone():
    ... eff(**{"hotkeys.modifier": "none"}) → ("ControlMapping", "Pause") == "10-99"
def test_a_hotkey_set_to_none_is_the_unbound_word(): ... eff(**{"hotkeys.menu": "none"}) → RetroArch's input_menu_toggle_btn == "nul"; PPSSPP's Pause == ""
def test_esde_layout_goes_through_its_swap_key(): ... ("InputSwapButtons",) == "false"; with nintendo "true"; one note, "esde: no hotkey keys" (as built after review)
def test_melonds_hotkeys_are_skipped_with_a_modifier_set_and_listed_without():
    got = app_wanted("melonds", ..., eff(), None)
    assert [n.text for n in got if isinstance(n, Note)][0].startswith("melonds can't hold select as a hotkey modifier; set apps.melonds.settings.hotkeys.modifier: none")
    assert [i.label for i in got if isinstance(i, Instruction)] == ["controls.layout"]
    got = app_wanted("melonds", ..., eff(**{"hotkeys.modifier": "none"}), None)
    assert [i.text for i in got if isinstance(i, Instruction)][0] == "hotkeys.menu: Settings > Input > Key mapping: Pause = west"
def test_watermelonds_by_hand_hotkeys_name_the_chord(): ... "hotkeys.menu: Settings > Input > Key mapping: Pause = select + west"
def test_a_by_hand_block_lists_every_setting_once():
    got = app_wanted("duckstation", apps.mapping("duckstation"), None, settings, eff(), None)
    assert len(got) == 12 and all(isinstance(i, Instruction) for i in got) and got[0].text == "hotkeys.modifier = select, in DuckStation's settings"
    assert got[8].text == "folders.roms = /storage/emulated/0/ROMs, in DuckStation's settings"
def test_binds_without_controller_facts_are_one_note(): ... app_wanted("retroarch", ..., None) → Note "retroarch: no controller facts for this model, so no binds"; the seven hotkey notes name "no controller facts"
def test_arrangement_for_the_dmg_in_retro_is_its_one_arrangement_with_a_note():
    arrangement, note = arrangement_for(DMG, "retro")
    assert arrangement is DMG.arrangements["xbox"] and "has one arrangement, xbox" in note
```

- [ ] **Step 6: Run**: FAIL. **Step 7: Implement `wanted.py`.** **Step 8: Run**: PASS.
- [ ] **Step 9: Write the failing controller tests** (`FakeDevice`; `dev.on("settings get system flip_button_layout", lambda c: "0\n")`):

```python
def test_plan_mode_lists_a_change_when_the_switch_differs(): ... plan_mode(dev, NOVA, "xbox").changes and plan.line.endswith("system flip_button_layout: 0 -> 1")
def test_plan_mode_is_quiet_when_it_matches(): ... "1\n" → not changes
def test_a_null_switch_counts_as_different(): ... "null\n" → changes, current == "null"   # Review Focus 4
def test_a_one_arrangement_model_has_no_switch_and_notes_a_retro_mode(): ... plan_mode(dev, DMG, "retro") → switch None, not changes, note, and dev.commands == []
def test_apply_mode_puts_and_reads_back():
    dev.on("settings put system flip_button_layout 1", lambda c: ""); reads "0" then "1" (a handler with a counter)
    assert apply_mode(dev, plan).ok and dev.commands[-1] == "settings get system flip_button_layout"
def test_apply_mode_fails_when_the_put_did_not_take(): ... still "0" → Outcome(False, "controller mode: system flip_button_layout is 0 after writing 1")
```

- [ ] **Step 10: Run**: FAIL. **Step 11: Implement `controller.py`.** **Step 12: Run** the suite on both Pythons: PASS.
- [ ] **Step 13: Commit**: `reap.settings: the four encoders, each app's wanted keys, binds and instructions, and the controller mode`.

---

### Task 3: storage access, from the APK and the device; grants from the APK

**Files:**
- Modify: `src/reap/apk/axml.py` (`Manifest`, `_WANTED`, `_element`, `_value`, `parse_manifest`), `src/reap/apk/inspect.py` (`ApkInfo`), `src/reap/device/facts.py` (`PackageInfo`, `parse_dumpsys_package`), `src/reap/install/grants.py`, `src/reap/install/step.py` (`GrantsStep.plan` passes `run.facts.sdk`), `tests/apkbuild.py` (`RES_IDS`, `manifest_xml`, `make_apk`), `tests/fakes.py` (`InstallingDevice.dumpsys` text gains `targetSdk=` and `userId=`), `docs/architecture.md` (layer table: `reap.access` at layer 3, "what an app can reach on a device by path and through its picker"; module table rows)
- Modify, existing tests the new fields break (the pre-flight ran them): `tests/test_axml.py:13,26` (the expected `Manifest` gains `target_sdk`, which defaults to `min_sdk`: 21 and 1 there), `tests/test_facts.py:73` (the expected `PackageInfo` gains `target_sdk=34`, a `uid` and the sets), `tests/test_apps_plan.py:61-75` (`GrantsStep().plan(SimpleNamespace(device=…, facts=SimpleNamespace(sdk=33)))`, and the extra's `ApkInfo` declares target 28 and both storage permissions), `tests/test_plan_apply_commands.py:150` (RetroArch's `make_apk(..., target_sdk=28, permissions=((READ, None), (WRITE, None)))`)
- Create: `src/reap/access.py`
- Test: `tests/test_apk_inspect.py`, `tests/test_facts.py`, `tests/test_access.py`, `tests/test_grants.py`

**Interfaces:**
- Produces, in `reap.apk.axml`: `@dataclass(frozen=True) Permission(name: str, max_sdk: int | None)`; `Manifest` gains `target_sdk: int` (the `uses-sdk` `targetSdkVersion`, else `min_sdk`), `permissions: tuple[Permission, ...] = ()` (every `uses-permission` in manifest order), `legacy_storage: bool = False` (`application`'s `requestLegacyExternalStorage`). Resource ids: `targetSdkVersion` `0x01010270`, `name` `0x01010003`, `maxSdkVersion` `0x01010271`, `requestLegacyExternalStorage` `0x01010603`. `_element` returns `(tag, attrs)` and the caller keeps the first `manifest`/`uses-sdk`/`application` and every `uses-permission`. `_value` learns the boolean type `0x12` (`data != 0`), which is how a real APK stores the flag; the test builder emits a Python `bool` as `0x12` with data `0xFFFFFFFF`/`0`, and `name` joins its `RES_IDS` as an android attribute. New dataclass fields take defaults, since `ApkInfo(...)` is built positionally in `tests/test_apps_plan.py`, `test_app_plan.py` and `test_apply_apps.py`.
- Produces, in `reap.apk.inspect`: `ApkInfo` gains `target_sdk: int = 1`, `permissions: tuple[Permission, ...] = ()`, `legacy_storage: bool = False`.
- Produces, in `tests.apkbuild`: `manifest_xml(..., target_sdk: int | None = None, permissions: tuple[tuple[str, int | None], ...] = (), legacy: bool = False)`; `make_apk` takes the same three.
- Produces, in `reap.device.facts`: `PackageInfo` gains `target_sdk: int | None = None` (`targetSdk=NN` on the `versionCode=` line), `uid: int | None = None` (`userId=NNNN`), `requested: frozenset[str] = frozenset()` (the `requested permissions:` block, each line's permission name before any `:` (Android 11+ appends `: restricted=true`), until a line that isn't indented deeper than the heading), `granted: frozenset[str] = frozenset()` (every `<name>: granted=true`). `parse_dumpsys_package` keeps returning `None` for "Unable to find package".
- Produces, in `reap.access`:
  - `LEGACY, ALL_FILES, SCOPED = "legacy", "all_files", "scoped"`; `READ`, `WRITE`, `MANAGE` (the three `android.permission.*` names); `MANAGE_OP = "MANAGE_EXTERNAL_STORAGE"`, `LEGACY_OP = "LEGACY_STORAGE"`.
  - `@dataclass(frozen=True) Access(model: str, granted: bool, predicted: bool)` with `can_read(volume: str) -> bool` and `can_write(volume: str) -> bool` per install.md "By volume": `legacy` and granted → read and write `primary`, read `removable`; `all_files` and granted → both on both; otherwise neither (the app's own folders are reachable regardless, which the places code handles by base, not here).
  - `storage_model(target_sdk: int, legacy_flag: bool, requests_manage: bool, device_sdk: int) -> str`: as built after the implementer's concern (the first draft said "below 30 → legacy", wrong for Android 10): on a device at SDK 28 or lower every app has legacy storage and no MANAGE app op exists (`LEGACY`); at SDK 29 the target decides (`target_sdk <= 28`, or `29` with the flag → `LEGACY`, else `SCOPED`) and MANAGE still doesn't exist; from SDK 30 on, `ALL_FILES` when `requests_manage`, else `LEGACY` for `target_sdk <= 28` or `29` with the flag, else `SCOPED` (Android ignores the flag from target 30 on).
  - `predict(apk: ApkInfo, device_sdk: int, planned: Collection[str]) -> Access`: `requests(name)` is true when the APK lists the permission with no `max_sdk` or `max_sdk >= device_sdk`; `model = storage_model(apk.target_sdk, apk.legacy_storage, requests(MANAGE), device_sdk)`; `granted` is `requests(READ) and requests(WRITE) and READ in planned and WRITE in planned` for `legacy` (a permission capped below this device can't be granted), `MANAGE_OP in planned` for `all_files`, `False` for `scoped`; `predicted=True`.
  - `read(dev: DeviceLike, package: str, device_sdk: int) -> Access | None`: `None` when `package_info` is `None`; `model` from `info.target_sdk`, `device_sdk`, `MANAGE in info.requested`, and the appop (`appops get <pkg> LEGACY_STORAGE` showing `: allow` makes it `legacy` whatever the SDK says); `granted` from `info.granted` (`READ` and `WRITE`) or `appops get <pkg> MANAGE_EXTERNAL_STORAGE` showing `: allow`; `predicted=False`.
- Produces, in `reap.install.grants`: `storage_grants(apk: ApkInfo, device_sdk: int) -> tuple[tuple[str, str], ...]`: `legacy` model and both `READ` and `WRITE` requested (not capped below `device_sdk`) → `(("permission", READ), ("permission", WRITE))`; `all_files` → `(("appop", MANAGE_OP),)`; else `()`. `BY_KEY = {"obtainium": (("appop", "REQUEST_INSTALL_PACKAGES"),)}` replaces `GRANTS`. `needed_grants(device, plans, device_sdk: int)`: a plan's grants are `storage_grants(plan.apk, device_sdk) + BY_KEY.get(key, ())` when `plan.apk` is not `None`, else `BY_KEY` only. `GrantsStep.plan` passes `run.facts.sdk`; its `StepPlan.data` stays the `list[Grant]`.

- [ ] **Step 1: Write the failing APK tests** in `tests/test_apk_inspect.py`:

```python
def test_inspect_reads_target_sdk_permissions_and_the_legacy_flag(tmp_path):
    data = make_apk("org.example", 1, target_sdk=29, permissions=(("android.permission.WRITE_EXTERNAL_STORAGE", 28), ("android.permission.READ_EXTERNAL_STORAGE", None)), legacy=True)
    info = inspect_apk(write(tmp_path, data))
    assert info.target_sdk == 29 and info.legacy_storage is True
    assert info.permissions == (Permission("android.permission.WRITE_EXTERNAL_STORAGE", 28), Permission("android.permission.READ_EXTERNAL_STORAGE", None))
def test_target_sdk_defaults_to_min_sdk(tmp_path): ... make_apk("org.example", 1, min_sdk=26) → target_sdk == 26, permissions == (), not legacy_storage
```

- [ ] **Step 2: Run**: FAIL. **Step 3: Implement** the manifest fields and the builder's options; update `tests/test_axml.py`'s expected `Manifest`s. **Step 4: Run**: PASS (the existing inspect and axml tests too).
- [ ] **Step 5: Write the failing dumpsys test** in `tests/test_facts.py`, on an excerpt in Android 13's shape:

```python
DUMPSYS = """Packages:
  Package [com.retroarch.aarch64] (abc):
    userId=10234
    versionCode=1759000000 minSdk=21 targetSdk=28
    versionName=1.22.2_GIT
    firstInstallTime=2026-10-12 11:00:00
    requested permissions:
      android.permission.READ_EXTERNAL_STORAGE
      android.permission.WRITE_EXTERNAL_STORAGE
    install permissions:
      android.permission.INTERNET: granted=true
    User 0: ...
      runtime permissions:
        android.permission.READ_EXTERNAL_STORAGE: granted=true, flags=[ USER_SET]
        android.permission.WRITE_EXTERNAL_STORAGE: granted=false, flags=[ USER_SET]
"""
def test_dumpsys_package_gives_target_sdk_uid_requested_and_granted():
    info = parse_dumpsys_package(DUMPSYS)
    assert (info.target_sdk, info.uid) == (28, 10234)
    assert info.requested == {"android.permission.READ_EXTERNAL_STORAGE", "android.permission.WRITE_EXTERNAL_STORAGE"}
    assert info.granted == {"android.permission.INTERNET", "android.permission.READ_EXTERNAL_STORAGE"}
def test_dumpsys_without_those_lines_leaves_them_empty(): ... the existing two-line text → target_sdk None, uid None, requested == granted == frozenset()
```

- [ ] **Step 6: Run**: FAIL. **Step 7: Implement;** update `tests/test_facts.py:73`'s expected `PackageInfo`. **Step 8: Run**: PASS.
- [ ] **Step 9: Write the failing access tests** in `tests/test_access.py`:

```python
def test_storage_model_follows_androids_rules():
    assert storage_model(28, False, False, 33) == LEGACY and storage_model(29, True, False, 33) == LEGACY
    assert storage_model(29, False, False, 33) == SCOPED and storage_model(30, True, False, 33) == SCOPED
    assert storage_model(36, False, True, 33) == ALL_FILES and storage_model(33, False, False, 28) == LEGACY   # as built: SDK 29 cases too
def test_predict_retroarch_with_its_grants_planned(): ... make_apk target 28 + both permissions; predict(apk, 33, {READ, WRITE}) → Access(LEGACY, True, True); can_write("primary") and can_read("removable") and not can_write("removable")
def test_predict_esde_without_its_app_op_planned_cannot_reach_by_path(): ... MANAGE requested; predict(apk, 33, set()) → Access(ALL_FILES, False, True); not can_read("primary")
def test_a_permission_capped_below_the_device_is_not_requested(): ... target 28, READ uncapped, WRITE max_sdk 28, device 33: predict(apk, 33, {READ, WRITE}) == Access(LEGACY, False, True) (WRITE isn't requested on this device, so the pair isn't granted); storage_grants(apk, 33) == ()
def test_read_takes_the_device_over_the_apk():
    dev = FakeDevice(dumpsys={"com.retroarch.aarch64": DUMPSYS_BOTH_GRANTED}); dev.on("appops get com.retroarch.aarch64 MANAGE_EXTERNAL_STORAGE", lambda c: "No operations.\n"); dev.on("appops get com.retroarch.aarch64 LEGACY_STORAGE", lambda c: "LEGACY_STORAGE: allow\n")
    assert read(dev, "com.retroarch.aarch64", 33) == Access(LEGACY, True, False)
def test_read_of_an_app_not_installed_is_none(): ... FakeDevice() → None
```

- [ ] **Step 10: Run**: FAIL. **Step 11: Implement `reap.access`**; add its layer-table row. **Step 12: Run**: PASS, `test_architecture` PASS.
- [ ] **Step 13: Change the grants tests** in `tests/test_grants.py`: `app_plan(key, package, outcome, apk=None)` where the RetroArch plans carry `inspect_apk` of `make_apk(package, 1, target_sdk=28, permissions=((READ, None), (WRITE, None)))`; `needed_grants(dev, plans, 33)`; add `test_an_all_files_app_needs_its_app_op` (an APK requesting `MANAGE` → `Grant(pkg, "appop", "MANAGE_EXTERNAL_STORAGE")`, and `appops get <pkg> MANAGE_EXTERNAL_STORAGE` showing `allow` → no grant) and `test_a_scoped_app_needs_no_storage_grant` (PPSSPP-like, target 36, both permissions requested → `[]`). **Step 14: Run**: FAIL. **Step 15: Implement `storage_grants`, `BY_KEY`, the `device_sdk` parameter, `GrantsStep`;** `InstallingDevice`'s dumpsys text gains `userId=` and `targetSdk=` from the APK; fix `tests/test_apps_plan.py:61-75` and `tests/test_plan_apply_commands.py:150` as the Files list says. **Step 16: Run** the suite on both Pythons: PASS (grep `tests/` for `needed_grants(` and `GrantsStep().plan(` callers).
- [ ] **Step 17: Commit**: `reap.access: an app's storage access from its APK or the device; the APK's target SDK, permissions and legacy flag; grants follow the APK`.

---

### Task 4: places: where each is now, and how it moves

**Files:**
- Create: `src/reap/settings/places.py`
- Modify: `src/reap/device/adb.py` (`DeviceLike`, `AdbDevice`, `Adb` gain a bytes read and an existence check), `src/reap/device/facts.py` (`uri_grants`, `uri_to_path`), `tests/fakes.py` (`FakeDevice.read`, `.exists`, `remote_dirs: set[str]`), `docs/architecture.md` (module rows)
- Test: `tests/test_settings_places.py`, `tests/test_adb.py`, `tests/test_facts.py`

**Interfaces:**
- Consumes: Task 2's `KeyChange`, `Instruction`, `Note`; Task 3's `Access`; `reap.appdata`'s `Place`, `Alternative`, `Mover`, `Condition`, `Facts`, `VOLUMES`.
- Produces, in `reap.device.adb`: `DeviceLike.read(remote: str) -> bytes` and `DeviceLike.exists(remote: str) -> bool`. `Adb.__init__` gains `binary_runner: Runner = _subprocess_binary_runner` (`subprocess.run(..., capture_output=True, check=False)`, no text mode); `Adb.run_bytes(*args) -> CompletedProcess`; `AdbDevice.read` first runs `shell("[ -f <quoted> ] && echo yes || echo no")` and raises `MissingFile(DeviceError)` on `no` (`exec-out` runs the `exec:` service, which carries no exit status and folds the remote stderr into the stream, so a missing file can't be told from the stream alone), then runs `exec-out` with one argument, `f"cat {shlex.quote(remote)}"` (adb passes the first argument to `sh -c` raw), through `run_bytes`, raising `DeviceError` on a nonzero code; `AdbDevice.exists` runs `shell("[ -e <quoted> ] && echo yes || echo no")` and returns the output's strip `== "yes"`. `FakeDevice` gains `remote_dirs: set[str]` and `reads: list[str]`; `FakeDevice.read` appends to `reads` and returns `remote_files[remote]` or raises `MissingFile`; `FakeDevice.exists` is `remote in remote_files or remote in remote_dirs or any(f.startswith(remote + "/") for f in remote_files)`; `push` fills `pushed` as now and also `remote_files[remote]`; `shell` handles `mkdir -p <d>` (adds to `remote_dirs`) and `mv -f <a> <b>` (`shlex.split`; moves the `remote_files` entry) when no handler matches, before the unexpected-command assertion.
- Produces, in `reap.device.facts`: `uri_to_path(uri: str) -> str | None`: `content://com.android.externalstorage.documents/tree/<volume>%3A<path>` (the path URL-decoded) → `/storage/emulated/0/<path>` for `primary`, `/storage/<volume>/<path>` for a volume matching `[0-9A-F]{4}-[0-9A-F]{4}`; anything else `None` (Review Focus 5). `uri_grants(dev: DeviceLike, uid: int) -> list[str]`: from `dumpsys activity permissions`, the lines under the block that starts `* UID <uid> holds:` (until the next `* UID` line or a line with less indent); in each line, every token starting `content://` (the line's shape isn't recorded anywhere in the repo: AOSP prints `UriPermission{<hash> <uri> [user 0]}` from memory, the plan's first draft guessed `uri=…`; parsing the token is right under both), skipping a line that says `persistedModeFlags=0x0` or `persisted=0x0`; decoded through `uri_to_path`, `None`s dropped. Check 15 (devices.md) passed on 2026-10-14, so the dumpsys shows the grants; the Running section's capture pins the line shape.
- Produces, in `reap.settings.places`:
  - `@dataclass(frozen=True) Located(place: str, path: str | None, volume: str, how: str, note: str | None = None)`: `how` in `("at", "key", "grant", "marker", "both", "unknown", "private")`.
  - `@dataclass class AppContext(app: str, package: str, facts: Facts, access: Access, device_sdk: int, data_folder: str | None, folders: dict[str, str], read_key: Callable[[str, tuple[str, ...]], str | None], grants: list[str], exists: Callable[[str], bool], last_found: dict[str, str])`: `folders` maps a purpose to the absolute wanted folder (`folders.*` resolved against `storage`: a value starting with `/` is absolute); `read_key(file, key)` is the value in the file reap read, `None` when the file isn't readable or lacks the key; `last_found` is `state.json`'s `places.<app>` (place → folder).
  - `absolute(storage: str, folder: str) -> str` (as built: in `wanted.py`, imported here; both arguments stripped of trailing slashes): `folder if folder.startswith("/") else f"{storage}/{folder}"`. As built after Task 5: `AppContext` has no `storage` field; the `app_external` and `shared` bases resolve against the primary root `/storage/emulated/0`, and `storage` resolves only your folders.
  - `volume_of(path: str) -> str`: `"primary"` under `/storage/emulated/0` or `/sdcard`, else `"removable"`.
  - `locate(ctx: AppContext, name: str, _seen: frozenset[str] = frozenset()) -> Located`, writing.md "Where a place is now", in this order:
    1. `name in _seen` → `Located(name, None, "primary", "unknown", "<app>'s places refer to each other in a loop")`. A base that is another place carries that place's `note` up when its path is `None`.
    2. Movers that reap can read, in the place's order, the first that gives a path wins: `key` → `read_key(file, key)` when it's a non-empty value other than the stored key's `default` and other than the word `default` (RetroArch's word for an unset path; its stored keys carry no `default`, which is a backlog line for its scanner) → `how="key"` (a relative value is under the data place); `picker` with `kept == "key"` → `uri_to_path(read_key(...))` → `how="key"`; `picker` with `kept == "grant"` → the grant in `ctx.grants` equal to the wanted folder for the place's purpose (or `data_folder` for `data`), else the one grant holding the place's `marker` (`ctx.exists(f"{grant}/{marker}")`), else none → `how="grant"`.
    3. Otherwise, unless a mover's `needs` names a key in a file whose every `at` alternative is `base: private` (writing.md: a condition reap can't read, so reap can't tell whether the place holds; melonDS's `saves` through `use_rom_dir`), the first `at` alternative whose `when` holds: `always`; `path_access` → `ctx.access.can_read(volume) and ctx.access.can_write(volume)`; `key` → every `if` condition's `read_key(file, key) == is_`; `in_roms` → never here (the note says saves for a game under the ROM folder sit beside it); `fallback` → never; and whose `sdk` range, when given, holds `ctx.device_sdk`. Its base: `app_external` → `f"{storage}/Android/data/{package}/files"`; `shared` → `storage`; `private` → `Located(..., None, "primary", "private")`; another place → `locate(ctx, base, _seen | {name}).path` (`None` propagates); `none` → no path from `at`. The path is `base/path` or `base` when `path` is `None`; `how="at"`.
    4. A place with no path yet, moved by anything reap can't read (`preference`, `first_run`, a `picker` kept privately or a grant it couldn't name), or with a `when: key` on a private file: the marker search, when the place has a `marker`. Candidates in order, each once: the wanted folder (`data_folder` for `data`, else `ctx.folders[purpose]`), each `at` alternative's path that resolves, each `first_run` mover's `to` base, `ctx.last_found.get(name)`. Found in exactly one → `Located(name, folder, volume_of(folder), "marker")`, with `note="<app>'s <purpose or name> is in <folder>, not yet in <wanted>"` when it isn't the wanted folder; in two or more → `Located(name, None, …, "both", "<app>'s <name> is in <a> and <b>: reap changes neither")`; in none, or no marker → `Located(name, None, …, "unknown")`.
  - `move(ctx: AppContext, name: str, located: Located, wanted: str) -> KeyChange | Instruction | Note | None`, writing.md "Moving a place to your folder": `located.path == wanted` → `None`. The `label` is `data_folder` for the data place, else `folders.{purpose}` when the app has one place of that purpose, else `folders.{purpose}.{name}` (so two places' instructions don't share a `listed` record). A `bios` or `firmware` purpose → `Note(f"{app} expects its system files in {located.path or 'a folder you pick in the app'}")` (design decision 9), whatever its movers; the step prints one such note per app, joining the places' texts (`… in <a> and <b>`). Otherwise the first mover that works: `key` → the app can reach `wanted` by path (`can_read(volume_of(wanted))` for `roms`, `can_read` and `can_write` for the rest) → `KeyChange(file, key, wanted, label)` (a list key → `Note("<app>'s <name> is a list key; adding to it isn't built")`); `picker` → `wanted`'s last segment is the volume root, `Download` or `Android/data` → `Note("… the picker refuses it")`; else `Instruction(label, f"pick {wanted} as {app}'s {purpose or 'data'} folder" + (f"; first set {needs} in the app" built from `mover.needs` as `<key> = <is>`) , folder=wanted)`; `preference` → `Instruction(label, f"set {app}'s {mover.name} to {wanted} in the app")`; `first_run` → `located.path is None` → `Instruction(label, f"when {app} first runs, choose {wanted} as its {purpose or 'data'} folder", folder=wanted)`, else `Note(f"{app}'s {purpose or 'data'} folder is {located.path} and can't move: reap never clears an app's data")`; `launcher` → nothing (next mover). No mover works, or none exists → `saves`/`states` → `Note(f"{app} keeps its {purpose} in {located.path or 'a folder reap can't see'}")`; `data` with nothing → `None`.

- [ ] **Step 1: Write the failing adb and facts tests**: `test_read_checks_the_file_exists_then_uses_exec_out` (the text runner answers `[ -f '/a b' ] && echo yes || echo no` with `yes`; the bytes runner returns `b"\xff\x00"` for args ending `["exec-out", "cat '/a b'"]`; with `no`, `MissingFile` is raised and `exec-out` never runs); `test_exists_asks_the_shell`; `test_uri_to_path_decodes_primary_and_sd_card_trees_and_ignores_others` (`…/tree/primary%3AES-DE` → `/storage/emulated/0/ES-DE`; `…/tree/1234-ABCD%3AROMs%2FDS` → `/storage/1234-ABCD/ROMs/DS`; `content://com.android.providers.downloads.documents/tree/x` → `None`; `…/tree/primary%3A` → `/storage/emulated/0`); `test_uri_grants_reads_one_uids_trees_in_either_shape` (two UID blocks; one block's lines as `UriPermission{3f2a content://… [user 0]}`, the other's as `uri=content://… persistedModeFlags=0x3`; one line with `persistedModeFlags=0x0` skipped).
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement.** **Step 4: Run**: PASS.
- [ ] **Step 5: Write the failing places tests**, each on the shipped stored scans (`Apps().stored(app).facts`) with a hand-built `AppContext`:

```python
def test_retroarch_data_is_shared_RetroArch_with_path_access_else_android_data():
    ctx = retroarch_ctx(Access(LEGACY, True, False)); assert locate(ctx, "data").path == "/storage/emulated/0/RetroArch"
    ctx = retroarch_ctx(Access(LEGACY, False, True)); assert locate(ctx, "data").path == "/storage/emulated/0/Android/data/com.retroarch.aarch64/files"
def test_retroarch_cfg_is_always_in_android_data_and_saves_follow_the_key():
    assert locate(ctx, "retroarch.cfg").path.endswith("/files/retroarch.cfg")
    ctx.read_key = lambda f, k: "/storage/emulated/0/Save Files" if k == ("savefile_directory",) else "default"
    assert locate(ctx, "saves") == Located("saves", "/storage/emulated/0/Save Files", "primary", "key")
    ctx.read_key = lambda f, k: "default"; assert locate(ctx, "saves").path == "/storage/emulated/0/RetroArch/saves"
def test_retroarch_saves_move_by_key_when_it_can_write_the_folder():
    got = move(ctx, "saves", locate(ctx, "saves"), "/storage/emulated/0/Save Files")
    assert got == KeyChange("retroarch.cfg", ("savefile_directory",), "/storage/emulated/0/Save Files", "folders.saves")
def test_a_bios_place_is_a_note_only(): ... move(ctx, "bios", ..., "/storage/emulated/0/BIOS") == Note("retroarch expects its system files in /storage/emulated/0/RetroArch/system")
def test_ppsspp_data_on_android_13_has_no_default_and_is_found_by_its_marker():
    ctx = ppsspp_ctx(Access(SCOPED, False, False), data_folder="/storage/emulated/0/Emulators/PPSSPP", exists={"/storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/SYSTEM/ppsspp.ini"})
    got = locate(ctx, "data")
    assert got.path.endswith("/Android/data/org.ppsspp.ppsspp/files") and got.how == "marker" and "not yet in /storage/emulated/0/Emulators/PPSSPP" in got.note
def test_ppsspp_data_moves_by_the_picker_with_the_folder_to_create():
    assert move(ctx, "data", got, "/storage/emulated/0/Emulators/PPSSPP") == Instruction("data_folder", "pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder", folder="/storage/emulated/0/Emulators/PPSSPP")
def test_melonds_two_bios_places_are_two_notes_the_step_joins(): ... move(ctx, "bios_ds", …, bios_folder) and move(ctx, "bios_dsi", …, bios_folder) are both Notes starting "melonds expects its system files in"; the labels of melonds's saves and roms instructions are "folders.saves" and "folders.roms" (one place each), and a made-up Facts with two `saves` places gives "folders.saves.<name>"
def test_ppsspp_data_nowhere_yet_is_unknown_and_its_controls_file_has_no_path(): ... exists=set() → how "unknown"; locate(ctx, "controls.ini").path is None
def test_a_grant_on_the_wanted_folder_is_that_place_and_a_marker_names_the_rest():
    ctx = esde_ctx(grants=["/storage/emulated/0/ES-DE", "/storage/emulated/0/ROMs"], exists={"/storage/emulated/0/ES-DE/settings/es_settings.xml", "/storage/emulated/0/ROMs/.nomedia"}, folders={"roms": "/storage/emulated/0/ROMs"})
    assert locate(ctx, "data").path == "/storage/emulated/0/ES-DE" and locate(ctx, "roms").how == "grant"
    assert locate(ctx, "es_settings.xml").path == "/storage/emulated/0/ES-DE/settings/es_settings.xml"
def test_melonds_grants_with_no_marker_match_the_wanted_folder_or_stay_unknown():
    ctx = melonds_ctx(grants=["/storage/emulated/0/ROMs", "/storage/emulated/0/Other"], folders={"roms": "/storage/emulated/0/ROMs", "saves": "/storage/emulated/0/Save Files"})
    assert locate(ctx, "roms").path == "/storage/emulated/0/ROMs" and locate(ctx, "saves").how == "unknown"
    assert move(ctx, "saves", locate(ctx, "saves"), "/storage/emulated/0/Save Files").text.startswith("pick /storage/emulated/0/Save Files as melonds's saves folder; first set use_rom_dir = false in the app")
def test_melonds_states_follow_saves_and_move_by_a_preference(): ... locate "states" → saves' path; move → Instruction("folders.states", "set melonds's save_state_location to … in the app")
def test_a_marker_in_two_folders_changes_nothing(): ... PPSSPP's marker under both the wanted folder and Android/data → how "both", note names both
def test_a_picker_refuses_a_volume_root_download_and_android_data(): ... three Notes
def test_a_first_run_pick_is_an_instruction_only_before_the_app_has_run(): ... PPSSPP data unknown + grants empty → the picker comes first in moved_by, so the Instruction is the pick (first_run never reached); a place whose only mover is first_run (a made-up Facts) → Instruction when unknown, Note when found
def test_places_referring_to_each_other_in_a_loop_are_one_note(): ... made-up Facts a→b→a → how "unknown", note "in a loop"
```

- [ ] **Step 6: Run**: FAIL. **Step 7: Implement `places.py`.** **Step 8: Run** the suite on both Pythons: PASS.
- [ ] **Step 9: Commit**: `reap.settings.places: where each place is now and how it moves; exec-out reads, existence checks and the grant table on the device`.

---

### Task 5: the settings step

**Files:**
- Create: `src/reap/settings/step.py`
- Modify: `src/reap/state.py` (`EMPTY`, the settings and places records), `src/reap/pipeline.py` (`default_steps`), `docs/architecture.md` (Steps table row; module rows), `tests/test_adding_a_setting.py`, `tests/test_state.py`, `tests/test_pipeline.py` (the step order)
- Modify, so the 21 CLI tests that run `default_steps` keep passing (the pre-flight counted them: `tests/test_cores_commands.py` ×10, `tests/test_obtainium_commands.py` ×9, `tests/test_plan_apply_commands.py` ×2): `tests/fakes.py` (`InstallingDevice` answers, below any handler a test sets, `dumpsys activity permissions` with `""`, `appops get` with `"No operations.\n"`, `input keyevent`, `am force-stop` and `monkey -p` with `""`, `settings get` with `"null\n"`, `settings put` with `""`), `tests/conftest.py` (an autouse fixture setting `reap.settings.step.sleep` to a no-op), `tests/test_cores_commands.py::test_a_device_lost_during_the_cores_stops_the_loop_and_reports_the_rest` (the step that stops is now `settings`: its expected line reads `FAIL  settings: …; stopped, so obtainium import did not run`; read the test and keep its device-lost mechanics)
- Test: `tests/test_settings_step.py`

**Interfaces:**
- Consumes: Tasks 1–4; `reap.install.step.AppsPlan` (`get`, `failure`, `installed_after`, iteration); `earlier["grants"].data` (`list[Grant]`); `reap.config.settings.effective`; `reap.appdata.controller_from`; `reap.device.facts.package_info`, `uri_grants`; `reap.access.predict`, `read`.
- Produces, in `reap.state`: `EMPTY` gains `"settings": {}` and `"places": {}` (`load` fills them in for an older file through the `{**EMPTY, **data}` it already does). `DeviceState.listed(app: str) -> dict[str, str]` (setting → text); `record_listed(app: str, label: str, text: str, first_install_time: str | None) -> None` (`settings[app] = {"first_install_time": …, "listed": {label: {"text": text, "at": now()}}}`, merging into an existing app entry); `forget_settings(app: str) -> None`; `settings_first_install(app) -> str | None`; `record_place(app: str, place: str, path: str) -> None` (`places[app][place] = {"found": path, "at": now()}`); `places_found(app: str) -> dict[str, str]`.
- Produces, in `reap.settings.step`:
  - `sleep = time.sleep`; `CLOSE_WAIT = 3` (seconds between Home and the force-stop), `LAUNCH_WAIT = 3`.
  - `@dataclass FileWork(place: str, path: str, format: str, changes: list[KeyChange], present: bool)`.
  - `@dataclass AppWork(key: str, package: str, mapping: Mapping, files: list[FileWork], instructions: list[Instruction], folders: list[str], found: dict[str, str], notes: list[str], problems: list[str], first_run: str | None, first_install_time: str | None)`: `found` maps a place to the folder where its marker, grant or key put it (recorded in apply); `first_run` is `"launch"` (a missing file the app's first run creates with no taps), `"pending"` (a missing file whose first run needs the user), or `None`.
  - `@dataclass SettingsWork(mode: ModePlan, apps: list[AppWork])`.
  - `class SettingsStep`: `name = "settings"`; `__init__(self, apps: Apps | None = None, settings: dict[str, Setting] | None = None, move_files: bool = False)` (shipped data by default; `test_adding_a_setting` passes its own).
  - `plan(run, earlier) -> StepPlan`:
    1. `controller = controller_from(run.values["controller"], profile=run.facts.codename or "device") if run.values.get("controller") else None`; `mode = text(run.values["device"]["controller_mode"])`; `mode_plan = plan_mode(run.device, controller, mode)`; `arrangement, note = arrangement_for(controller, mode)`.
    2. The apps, in the apps plan's order: every `AppPlan` whose outcome isn't `blocked` and whose package is in `apps_plan.installed_after(run.installed)`; a wanted app with a failure is skipped (the apps step reported it). `mapping = self.apps.mapping(key)`; none → `notes.append(f"{key}: reap has no facts about its settings")`, next app. A `ConfigError` from `mapping()` → the app's problem.
    3. Per app, `plan` and `apply` share `_work(run, app_plan, grants, predicted: bool) -> AppWork`, which computes the controller, mode and arrangement from `run` itself (`default_steps` builds one step object for every device, so nothing per device lives on `self`):
       - `info = package_info(run.device, package)` (None before install); build note when `stored.build.target_sdk` and `info.target_sdk` are both known and differ: `f"{key}: installed build targets SDK {a}, the facts describe SDK {b}; written anyway"`; version note when `info.version_name` doesn't start with `mapping.reviewed.version` (`reviewed` present): `f"{key}: {version_name} is newer than its mapping ({reviewed.version}); written anyway"`;
       - `access = predict(app_plan.apk, run.facts.sdk, planned) if predicted or info is None else read(run.device, package, run.facts.sdk)`, where `planned` is `{g.name for g in grants if g.package == package}` ∪ `info.granted` (when `info`) ∪ `{MANAGE_OP}` when `appops get <pkg> MANAGE_EXTERNAL_STORAGE` shows `: allow` (an app op already in place isn't re-planned by the grants step);
       - `grants_paths = uri_grants(run.device, info.uid) if info and info.uid is not None and any(m.kept == "grant" for p in facts.places.values() for m in p.moved_by) else []`;
       - `effective(run.values, self.settings, app=key)`; `folders = {purpose: absolute(storage, value) for "folders.<purpose>" in effective}`; `data_folder = absolute(storage, run.values["apps"][key]["data_folder"]) if set`;
       - `ctx = AppContext(...)` with `read_key` reading through a per-file cache of `Document`s: `locate(ctx, file)` → `path` → `run.device.read(path)` → `parse(format, data)`; a `MissingFile` → `None` document (absent); a `FormatError` or `DeviceError` other than `MissingFile` → that file's problem; `read_key` returns `doc.get(key)`;
       - `wanted = app_wanted(key, mapping, stored, self.settings, eff, arrangement)`; then for each purpose folder in `folders` and the `data` place when `data_folder` is set: for every place of that purpose (`places` order), `located = locate(ctx, name)`; `located.note` → notes; `located.path` and `located.how in ("marker", "grant", "key")` → `record_place` later (apply) and a `found` entry now; `move(ctx, name, located, wanted_folder)` → into `wanted`;
       - `KeyChange`s are grouped by file: `located = locate(ctx, file)`; `path is None` → the file's problem `f"{key}: {file} is nowhere reap can see; set apps.{key}.data_folder to where its data is"` unless the data place is `unknown` and a data instruction exists for it, in this run or in `run.state.listed(key)` (then a note, not a problem: the pick comes first); a file whose read or parse failed has its problem and **no changes** (it is neither absent nor written); otherwise the file's `Document` (or absent) and `changes = [c for c in group if doc is None or compare(doc.get(c.key), c.value, stored key, mapping.unbound)]` where `compare` treats an absent value as the stored key's `default`, else `unbound` for a `button`/`binding` key, else unequal (design decision 6); a key whose stored `saved` is `False` and whose file's `keeps_foreign` isn't `True` → a note that it lasts until the app next saves;
       - `first_run`: a file with changes whose `present` is `False` → `"launch"` when `mapping.first_run and mapping.first_run.asks == "nothing"`, else `"pending"`;
       - `Instruction`s whose text equals `run.state.listed(key).get(label)` are dropped (listed before) unless `first_install_time` differs from `settings_first_install(key)` (reinstalled: everything is listed again);
       - `Note`s → notes.
    4. Lines, in the cores step's column style: the mode line; per app, per file, per change `f"  {'set':<16} {key:<14} {file:<16} {'/'.join(c.key):<30} {old!r} -> {c.value!r}"` with `(absent)` unquoted for a missing key; per instruction `f"  {'pick' if folder else 'by hand':<16} {key:<14} {text}"`; a `first_run == "launch"` note `f"{key}: its files appear on its first run; apply opens it once and closes it"`; one warning line when any file has changes: `f"  {'warning':<16} writing settings closes {keys joined with ', ' and ' and '}: save any game in progress first"` (the app keys: reap has no display names). `changes = mode_plan.changes or any file changes or any instruction or any folder to create`; `failed = any problems`; `problems`, `notes` as collected. `data = SettingsWork`.
  - `apply(run, plan, earlier) -> list[Outcome]`:
    1. `apply_mode` → its outcome.
    2. Per `AppWork`: `package not in run.installed` → `Outcome(False, f"{key}: not installed, so its settings weren't written")`; else recompute the work with `predicted=False` (the device as it is now); `first_install_time` changed → `forget_settings(key)`.
    3. For each `Instruction.folder`: `mkdir -p <quoted>`; errors → that instruction's failed outcome.
    4. Files with changes: `first_run == "launch"` and not present → `monkey -p <pkg> -c android.intent.category.LAUNCHER 1`, `sleep(LAUNCH_WAIT)`, close, re-check `exists`; still absent → `Outcome(True, f"{key}: {file} doesn't exist yet; open {key} once and leave it, then run again", pending=True)`; `"pending"` → the same outcome without the launch. Present: `_close(run.device, package)` once per app (`input keyevent KEYCODE_HOME`, `sleep(CLOSE_WAIT)`, `am force-stop <pkg>`); read the file again and `parse` it (a `FormatError` here is that file's failed outcome); `original = workspace.device_dir(serial) / "originals" / package / path.lstrip("/")`; write it when it doesn't exist (`mkdir` parents); apply each change to the `Document` (`key_type` from `find_key(facts, file, key).type`); write `render()` to a `tempfile.NamedTemporaryFile(delete=False)` under `workspace.var / "tmp"` (unlinked after the push: Windows can't reopen a delete-on-close file), `push` it to `f"{path}.reap-tmp"`, `mv -f <tmp> <path>`; read back and `parse`; every change's `doc.get(key) == value` → `Outcome(True, f"{key}: wrote {n} keys in {file}")`, else `Outcome(False, f"{key}: {file} read back differs after writing: {first differing key}")`. A `DeviceError` in a file's read, push or `mv` is that file's failed outcome, and the app's remaining files get `NOT_ATTEMPTED` outcomes (the cores step's pattern, `cores/step.py`): the step returns its outcomes, and a lost device fails the next step's `installed_packages` call, which is where the pipeline stops the device. Every path in a shell command goes through `shlex.quote` (which leaves a path of `[\w@%+=:,./-]` bare).
    5. Each instruction → `Outcome(True, text, pending=True)` and `record_listed(key, label, text, first_install_time)`; each place with a `found` → `record_place`.
  - `_close(dev, package)`: the three commands above.
- Produces, in `reap.pipeline.default_steps`: `SettingsStep(move_files=getattr(args, "move_files", False))` between `CoresStep` and `ObtainiumImportStep`.

- [ ] **Step 1: Write the failing state tests** in `tests/test_state.py`: `test_settings_records_round_trip` (`record_listed` twice for one app merges; `listed` returns `{label: text}`; `forget_settings` empties it; `record_place`/`places_found`); `test_new_state_has_empty_sections` gains the two sections.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement.** **Step 4: Run**: PASS.
- [ ] **Step 5: Write the failing step tests** in `tests/test_settings_step.py`. The fixture: a `FakeDevice` whose props make it a Nova (`ro.product.model` `Retroid Pocket Nova`, `ro.product.device` `kalama`, SDK 33), RetroArch installed (`packages`, `dumpsys` with `targetSdk=28`, `userId=`, both permissions `granted=true`), `appops get` handlers, `settings get` → `"0"`, `remote_files` holding `…/files/retroarch.cfg` as `CFG`, which is Task 1's `CFG` **without** its `input_enable_hotkey_btn` line (so the modifier is absent and the counts below hold: 13 keys written, the `(absent) -> '109'` line, the read-back failure naming `input_enable_hotkey_btn`); `builtin = load_builtin()`; a `DeviceRun` built as `tests/test_cores_commands.py` builds one, or through `pipeline.plan_device` with a stub apps step whose `AppsPlan` holds RetroArch `unchanged` (an `AppPlan` with an `inspect_apk`'d `make_apk(target_sdk=28, permissions=both)`) and a grants step plan with `[]`; config `systems.nintendo_snes.enabled: true`:

```python
def test_plan_lists_the_mode_each_hotkey_the_face_binds_and_the_saves_key(nova):
    plan = step.plan(run, earlier)
    assert "  controller mode  xbox           system flip_button_layout: 0 -> 1" in plan.lines
    assert any(l.startswith("  set              retroarch      retroarch.cfg  input_enable_hotkey_btn") and l.endswith("(absent) -> '109'") for l in plan.lines)
    assert any("input_player1_a_btn" in l and l.endswith("-> '96'") for l in plan.lines)
    assert any("savefile_directory" in l and l.endswith("'default' -> '/storage/emulated/0/Save Files'") for l in plan.lines)
    assert plan.changes and not plan.failed and any(l.startswith("  warning          writing settings closes retroarch:") for l in plan.lines)
    assert "retroarch expects its system files in /storage/emulated/0/RetroArch/system" in plan.notes
def test_apply_closes_writes_by_tmp_and_mv_keeps_the_original_and_a_second_plan_is_quiet(nova, monkeypatch):
    monkeypatch.setattr(step_module, "sleep", lambda s: None)
    outcomes = step.apply(run, plan, earlier)
    assert [o.message for o in outcomes][:2] == ["controller mode: system flip_button_layout = 1", "retroarch: wrote 13 keys in retroarch.cfg"]   # 7 hotkeys, 4 face binds, savefile_directory, savestate_directory
    cmds = dev.commands
    assert cmds.index("input keyevent KEYCODE_HOME") < cmds.index("am force-stop com.retroarch.aarch64") < cmds.index("mv -f /storage/emulated/0/Android/data/com.retroarch.aarch64/files/retroarch.cfg.reap-tmp /storage/emulated/0/Android/data/com.retroarch.aarch64/files/retroarch.cfg")
    original = ws.device_dir("NOVA0001") / "originals" / "com.retroarch.aarch64" / "storage/emulated/0/Android/data/com.retroarch.aarch64/files/retroarch.cfg"
    assert original.read_bytes() == CFG
    assert b'input_player1_a_btn = "96"\n' in dev.remote_files[CFG_PATH] and b'video_driver = "gl"\n' in dev.remote_files[CFG_PATH]
    again = step.plan(run, earlier)   # the device now answers "1" to settings get, and the file is the written one
    assert not again.changes and not any(l.startswith("  set") for l in again.lines)
def test_an_original_is_never_overwritten(nova): ... a second apply after editing the file leaves the original as CFG
def test_a_read_back_that_differs_fails_the_file(nova): ... a FakeDevice subclass whose `mv` drops the file's changes → Outcome(False, "retroarch: retroarch.cfg read back differs after writing: input_enable_hotkey_btn")
def test_an_app_installed_this_run_is_planned_from_its_apk_and_launched_once(nova, monkeypatch):   # Review Focus 3
    RetroArch outcome "install", not in dev.packages, no remote file, no dumpsys; grants plan holds its two grants
    plan lines show "(absent) ->" for every key and the note "retroarch: its files appear on its first run; apply opens it once and closes it"
    apply with an InstallingDevice-like fake that creates the file on `monkey` → the write happens; without → Outcome(True, pending=True) "doesn't exist yet; open retroarch once"
def test_ppsspp_with_no_memstick_lists_the_pick_and_defers_its_keys(ppsspp): ... PPSSPP target 36, no grants, no marker anywhere, data_folder Emulators/PPSSPP: one "pick" line with the folder, a note that controls.ini waits for the pick, no "set" lines, no problems; apply → `mkdir -p /storage/emulated/0/Emulators/PPSSPP`, Outcome pending, recorded; a second plan lists nothing and still has the note, not a problem (the pick is in state.listed)
def test_ppsspp_with_its_memstick_picked_writes_controls_ini(ppsspp): ... grants hold the folder, marker exists, controls.ini exists → set lines for Pause, Save State, …, Cross; an absent Pause compares as "" and is listed; apply writes `Pause = 10-109:10-99`
def test_melonds_with_the_default_modifier_is_one_note_and_with_none_is_by_hand(melonds): ... first: notes contain the melonds modifier note; the lines are controls.layout's "by hand" line, the "pick /storage/emulated/0/ROMs as melonds's roms folder" line, the "pick /storage/emulated/0/Save Files as melonds's saves folder; first set use_rom_dir = false in the app" line and the "by hand" line "set melonds's save_state_location to /storage/emulated/0/Save States in the app" (4 lines); second (config apps.melonds.settings.hotkeys.modifier: none): 6 "by hand" and 2 "pick" lines; apply → `mkdir -p /storage/emulated/0/ROMs` and `mkdir -p '/storage/emulated/0/Save Files'` (the quoting), 8 pending outcomes; state.listed("melonds") has 8 entries; a second plan has none of these lines; changing hotkeys.menu to north lists that one again
def test_a_by_hand_mapping_lists_every_setting_with_where(duckstation): ... 12 "by hand" lines ending ", in DuckStation's settings"; no device file read (`dev.reads == []`)
def test_a_reinstalled_app_is_listed_again(melonds): ... a dumpsys firstInstallTime change → the five lines return
def test_an_app_with_no_mapping_is_one_note(): ... an AppPlan for `xemu` → note "xemu: reap has no facts about its settings"
def test_a_file_that_cannot_be_parsed_fails_that_file_only(nova): ... retroarch.cfg fine, es_settings for an ES-DE fixture holding `<root>` → problem names es_settings.xml line 2; no "set" line for es_settings.xml and the warning names retroarch only; RetroArch's lines still there; plan.failed; apply writes RetroArch's file and never pushes an ES-DE one
def test_a_lost_device_fails_the_file_and_marks_the_rest_not_attempted(nova): ... `mv` raises DeviceError → Outcome(False) for retroarch.cfg, `NOT_ATTEMPTED` outcomes for the app's other files (give the fixture a second file with a change), apply returns normally (the pipeline stops the device at the next step's `installed_packages`, as the cores step relies on)
def test_the_mode_alone_is_a_change_on_a_device_with_nothing_else(): ... no apps wanted → one mode line, changes
def test_the_step_sits_between_cores_and_the_import(): [s.name for s in default_steps(ctx, args)] == ["apps", "grants", "cores", "settings", "obtainium import"]
```

- [ ] **Step 6: Run**: FAIL. **Step 7: Implement `step.py`,** `default_steps`, the architecture rows (Steps table: `settings` | `settings.step.SettingsStep` | `apps` (the plan), `grants` (the planned grants)). **Step 8: Run**: PASS.
- [ ] **Step 9: Extend `tests/test_adding_a_setting.py`:** `data_with_a_made_up_setting` gives `fake.ini`'s `Video/Scale` key `default: "1"`; add

```python
def test_a_made_up_setting_is_planned_and_written_without_code(tmp_path, monkeypatch):
    ... builtin from the made-up data; config `settings: {display: {scale: '2'}}` (the default is '1'); a FakeDevice with org.example.fakeapp installed, dumpsys with targetSdk=34 and userId=, `appops get` answering "No operations.\n", remote fake.ini b"[Video]\nScale = 1\n" under its Android/data files folder
    step = SettingsStep(apps=builtin.apps, settings=builtin.settings)
    plan = step.plan(run, {"apps": apps_plan_with_fakeapp_unchanged, "grants": StepPlan("grants", data=[])})
    assert any(l.startswith("  set              fakeapp        fake.ini       Video/Scale") and l.endswith("'1' -> '2'") for l in plan.lines)
    step.apply(run, plan, earlier)
    assert dev.remote_files[path] == b"[Video]\nScale = 2\n"
    assert not any(l.startswith("  set") for l in step.plan(run, earlier).lines)
```

- [ ] **Step 10: Run** the suite on both Pythons: PASS. **Step 11: Commit**: `the settings step: plan and apply for the file and by-hand routes, binds, folders and the controller mode; state records and originals`.

---

### Task 6 (skippable by the user's word): `--move-files` and the files-left warning

**Files:**
- Modify: `src/reap/settings/step.py`, `src/reap/settings/places.py` (`FolderMove`), `src/reap/commands/plan_apply.py` (`--move-files`), `docs/topics/cli.md` (the flag's line already exists; confirm), `docs/topics/writing.md` ("Moving files when a folder changes": as built)
- Test: `tests/test_settings_step.py`, `tests/test_plan_apply_commands.py`

**Interfaces:**
- Produces, in `reap.settings.places`: `@dataclass(frozen=True) FolderMove(app: str, place: str, old: str, new: str, count: int)`; `AppWork` gains `moves: list[FolderMove]`: for every `move()` that returned a `KeyChange` or an `Instruction` with a `folder`, where `located.path` is set and differs from `wanted`, and `ctx.exists(located.path)`: `count = len(dev.shell(f"ls -A1 {quoted old}").splitlines())`; `count > 0` → a `FolderMove`.
- `plan` lines: `f"  {'warning':<16} {app:<14} {count} files in {old} won't be seen after the change; `reap apply --move-files` moves them"`, or with `move_files`: `f"  {'move':<16} {app:<14} {count} files {old} -> {new}"`, `changes=True`.
- `apply` with `move_files`, before the file write or the instruction: `mkdir -p <new>`; for each name in `ls -A1 <old>`: `exists(f"{new}/{name}")` → kept and reported in one `Outcome(True, f"{app}: {n} files left in {old}: already in {new}: {names}")`; else `mv <old>/<name> <new>/<name>`; `Outcome(True, f"{app}: moved {n} files from {old} to {new}")`.
- Produces, in `reap.commands.plan_apply.add_apply_parser`: `parser.add_argument("--move-files", action="store_true", help="when a folder setting changes, move the files in the old folder into the new one")`.

- [ ] **Step 1: Write the failing tests**: `test_a_folder_change_warns_about_files_left_behind` (RetroArch saves at `RetroArch/saves` with two files in `remote_files` → the warning line with `2 files`); `test_move_files_moves_them_before_the_key_is_written` (`mv` commands come before the `mv -f … .reap-tmp`; a name present in both folders is kept and named); `test_apply_parses_move_files` in the commands test.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement.** **Step 4: Run** both Pythons: PASS. **Step 5: Commit**: `reap apply --move-files: moves a changed folder's files first; plan warns about files left behind`.

---

### Task 7: ES-DE in the catalog, and the docs

**Files:**
- Modify: `src/reap/data/defaults.yaml` (`apps.esde: {package: org.es_de.frontend, install: false, hold: false}`), `src/reap/config/validate.py` (the `needs a pack_id` rule), `src/reap/install/wanted.py` (`wanted_apps`), `src/reap/install/step.py` (`take_over`, `AppsStep.plan`), `tests/test_builtin_data.py:45-47` (the catalog count becomes 21, and the test's name with it), `docs/spec.md` (Status; feature 12's BIOS sentence; feature 14 unchanged), `docs/topics/install.md`, `docs/topics/writing.md`, `docs/topics/settings.md`, `docs/topics/configuration.md`, `docs/topics/defaults.md` (the Apps table gains ES-DE's row: from `extra-apks/` only), `docs/topics/devices.md` (check 15's text), `docs/architecture.md`, `tasks/backlog.md`
- Test: `tests/test_validate.py`, `tests/test_wanted.py`, `tests/test_apps_plan.py`, `tests/test_settings_step.py` (ES-DE end to end), `tests/test_builtin_data.py`

**Interfaces:**
- Produces, in `reap.config.validate`: an app spec needs `pack_id`, `source` or `package`; one with only `package` is "from `extra-apks/` only". The message for none of the three: `apps.<key>: needs a pack_id, a source, or a package (for an app that comes only from extra-apks/)`.
- Produces, in `reap.install.wanted.wanted_apps`: an app with `package` only is skipped (no `Want`, no `Problem`: the extras' packages aren't known until `AppsStep.plan` has inspected the files). In `AppsStep.plan`, after `take_over`: a key in the wanted set (`install: true`, or a system's emulator) with `package` only that no extra took → `failures[key] = f"{key}: comes only from extra-apks/, and no APK there has package {package}"`, added to `problems`.
- Produces, in `reap.install.step.take_over(wants, extras, catalog: Mapping[str, tuple[str, bool]])`: `catalog` maps a package to `(key, hold)` for every catalog app with a `package` (pack apps included: `_expected`'s value); an extra whose package is in `catalog` and matches no want takes that key and hold, with the note `f"extra-apks/{name} is {key} ({package})"`. `AppsStep.plan` builds `catalog` from `run.values["apps"]`.
- The ES-DE test (in `tests/test_settings_step.py`): an extra APK `extra-apks/ES-DE.apk` with package `org.es_de.frontend` requesting `MANAGE_EXTERNAL_STORAGE`, installed, its app op `allow`, `uid` and two grants (`ES-DE`, `ROMs`) with markers, `es_settings.xml` present; config `apps.esde.settings.controls.layout: nintendo`: one `set esde es_settings.xml InputSwapButtons 'false' -> 'true'` line; one note `esde: no hotkey keys` (Task 2's ruling from writing.md:243: an app that routes no hotkeys gets one note); `roms` is where it should be (no instruction).
- Docs, each as built:
  - `spec.md`: Status: the settings step is built for the file and by-hand routes, binds, folders and the controller mode; still not built: imports and automation, per-core and per-system files, system files placement (the folder `folders.bios` is declared but no `bios`/`firmware` place is written yet). Feature 12's "Where an app fixes its BIOS folder, BIOS placement copies your BIOS files there" → "BIOS and other system files are placed by a later revision; until then `plan` says where each app expects them".
  - `writing.md`: "Controller binds" says the mapping's slots carry the decision and the step writes them for the arrangement, swapped under `nintendo` (decision 3); "The file route" step 4 gains the absent-key rule (decision 6); "Where a place is now" gains the wanted-folder grant rule (decision 8); "Moving a place to your folder" gains the system-files row (decision 9) and the `first_run` rule as built; "The controller mode" gains the `null` rule (decision 11); "Hotkeys" the melonDS note's wording; "What reap records" the `settings` and `places` records' fields and that the text listed is what's compared; "Routes" the `plan` line forms.
  - `settings.md`: Folders: the BIOS bullet → system files, deferred, with the note `plan` prints; "An app's data folder" unchanged.
  - `install.md`: Wanted apps (a `package`-only app comes from `extra-apks/`); Grants: the table's rows are derived from the APK, as built; State and cache: the two sections; Storage access: `reap.access` reads it.
  - `configuration.md`: the `apps.<app>` keys' rule (`package` alone).
  - `devices.md`: check 15 (passed 2026-10-14) gains: reap reads the table as `uri_grants` does; the line shape is unrecorded until the capture in the Running section.
  - `architecture.md`: module table complete for `access.py` and `settings/*`; "Where revision 2 plugs in" says the units exist.
  - `tasks/backlog.md`: remove the lines this plan closes (impl-07 → impl-08: newline, `text(value)` lookup, `render(secret=)` stays; impl-07 design → impl-08: the encoder test; phase 3 PPSSPP → impl-08: the absent key; melonds-scanner → impl-08: several grants; impl-06 docs minor: one-arrangement binds); keep the rc3 → impl-08 line as "waits on the system-files design" if it concerns `bios_dsi`; add this run's leftovers.
  - `docs/topics/cli.md`: `--move-files` as built, or marked not built when Task 6 was skipped.

- [ ] **Step 1: Write the failing tests** (grep `tests/` for `take_over(` callers and give them the new `catalog` argument): `test_an_app_with_only_a_package_is_valid_and_comes_from_extra_apks` (validate passes; the message for an app with none of the three); `test_a_package_only_app_that_is_wanted_needs_its_extra` (`install: true`, no extra → the Problem; with an extra → no problem and the extra's want has key `esde`); `test_an_extra_matching_a_catalog_package_takes_its_key_even_when_not_wanted` (`take_over` with `catalog`); the ES-DE step test above; `test_builtin_data` gains `esde` in `apps` with `package` and no `pack_id`.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement** the three code changes and the catalog entry. **Step 4: Run**: PASS.
- [ ] **Step 5: The docs**, as listed; grep `docs/` for `BIOS placement copies`, `gets no binds`, `an app that detects the pad` and `GRANTS` to catch every sentence the change touches; `uv run pytest tests/test_docs_terms.py -q`. **Step 6: Run** the suite on both Pythons: PASS.
- [ ] **Step 7: Commit**: `ES-DE in the catalog as an extra-APK app; the settings docs as built; backlog`.

---

## Self-review

- **Spec coverage:** design pieces 1 (Tasks 1, 2, 4, 5), 2–5 (Task 3, Task 4's device reads), 6 (Task 5), 7 (Task 5, Task 6), 8 (Task 7), 9 (Task 7), 10 (every task's tests; the structural test in Task 5). Decisions: 1 (Task 6 last and skippable), 2 (Task 7), 3 (Task 2 step 5, `app_wanted`'s binds rule), 4 (Task 2 encoders), 5 (Task 2's hotkey shape), 6 (Task 5's `compare`), 7 (Task 1's validation), 8 (Task 4's grant rule), 9 (Task 4's `move` note; Task 7's docs), 10 (Task 2's `arrangement_for`), 11 (Task 2's `plan_mode`), 12 (Task 2's `device_name`), 13 (Running this plan). writing.md's step order (build, access, places, read, changes, write) is Task 5's `_work`; its routes table's import and automation rows are the "isn't built" note.
- **Types:** `KeyChange(file, key, value, label)`, `Instruction(label, text, folder)`, `Note(text)` are Task 2's and used as such in Tasks 4–6; `Access(model, granted, predicted)` is Task 3's; `Located(place, path, volume, how, note)` Task 4's; `encode(encoder, value, *, values, unbound, arrangement, chord)` Task 2's. `needed_grants(device, plans, device_sdk)` changes in Task 3 and `GrantsStep` with it. `DeviceLike.read`/`.exists` are Task 4's; Task 5 relies on them.
- **Review Focus:** 1 and 2 in Task 1's tests; 3 in Task 5's install test; 4 in Task 2's `null` test and Task 5's read-back; 5 in Task 4's `uri_to_path` test.
- **Proportion:** the plan writes signatures, rules and tests; bodies appear only for the resolution orders (`locate`, `move`, `_work`) and the compare rule, which the signatures don't determine.

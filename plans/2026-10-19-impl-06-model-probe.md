# impl-06, the model probe: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `reap-scan models probe` and `accept`, which record a model's controller facts (the arrangement switch, the pad, and what each of the 24 slots sends in each arrangement) into `src/reap/data/models/<profile>.json`, attached to the model's profile as `controller:`; the earlier probe's four models imported; and `reap-scan apps probe`, the device probe for an app with no public source.

**Architecture:** the facts' schema and files live in `reap.appdata` (layer 1), as the stored scans do; `reap.config.builtin` attaches each model's facts to its profile and `reap.config.validate` checks a `controller:` block on any tier; `reap.scan.models` (layer 3) holds the parsers (the input device list, `dumpsys input`, a key layout file, `getevent`, `settings list`) and the interactive session, driven through `DeviceLike.shell` and an `ask` callable so tests script it with `FakeDevice`; `reap.scan.cli` gains the `models` part and `apps probe`.

**Tech Stack:** Python 3.11+, PyYAML, pytest; adb through `reap.device`. No new dependencies.

**Spec:** `plans/2026-10-19-impl-06-design.md` (decisions 1–10 accepted by the user, 2026-10-19), under `docs/topics/scanning.md#the-model-probe` and `docs/topics/devices.md#controllers`.

## Running this plan (for a fresh session)

The user chose subagent-driven execution ("sub agent", 2026-10-19), as impl-02 through impl-07 ran. The memory notes
`plan-execution-mode`, `subagent-models`, `git-main-useful-commits`, `lean-verification-no-rituals` and
`worktree-removal-keeps-docs` apply; this section repeats what a new session needs.

1. **Read first:** this plan and its spec (`plans/2026-10-19-impl-06-design.md`); `docs/spec.md` (Terms, 13, 14,
   Status); `docs/topics/scanning.md` ("The model probe", "Apps with no public source", "Running it");
   `docs/topics/devices.md` (Controllers, the Results table); `docs/architecture.md` (layers; the module table);
   `src/reap/appdata.py` (`SLOTS`, the stored-scan dataclasses, `dump_stored`, `load_mapping`'s shape checks);
   `src/reap/scan/cli.py`; `src/reap/config/builtin.py`; `tests/fakes.py`; `tests/test_scan_cli.py`'s fixtures.
   The run's working doc is `tasks/2026-10-19-impl-06-model-probe.md`: keep it updated as it goes, timestamps from
   `date "+%Y-%m-%d %H:%M %Z"`, never from memory.
2. **Branch and worktree:** `EnterWorktree` named `impl-06-model-probe`, then rename the branch to
   `impl-06-model-probe` from inside (`git branch -m`). The harness moves the session's cwd into the worktree.
   Baseline: 807 passed, 1 skipped on both Pythons at `main` `669386f` or later.
3. **SDD workspace by hand** under `.superpowers/sdd/impl-06-model-probe/` (the guard refuses the skill's scripts):
   `mkdir`, a `plan-path` marker, a `.gitignore` with `*`, a `progress.md` ledger. Briefs are cut with `sed -n` by
   this plan's line ranges; review packages are three plain `git log/diff` redirects to one file. Keep the word
   "git" out of heredoc prose fed to python (the guard reads the command text).
4. **Pre-flight first:** one read-only Opus 5.5 subagent applies the plan's code in a scratch copy under the
   scratchpad, runs the suite there, and reports Critical/Important/Minor findings against the plan text; rule on
   each in the ledger and edit the plan (both copies: the worktree's and the main checkout's, by `cp`) before Task 1.
5. **Per task:** a fresh Opus 5.5 implementer with the task's brief (its own task file
   `tasks/2026-10-19-impl-06-task-N-<name>.md`, which it `git add`s by name, never `tasks/`); a fresh Opus 5.5
   reviewer on the task's diff; fix rounds as needed (cap 5). Commit per task is authorized by the user's "sub
   agent" choice for this plan, subject-line only. Counts in briefs are expectations, not limits.
6. **Task 5 may be skipped** by the user's word if the run is long: Tasks 1–4 stand alone. Ask before starting it.
7. **Whole-branch review** (Opus 5.5) after the last task; a fix wave if needed; then the ledger is appended to the
   run's task file, the task file copied to the main checkout, and the session reports. **Merging waits on the
   user**; so does removing the worktree. `git merge-tree --write-tree main impl-06-model-probe` first.
8. **After the merge, the device step is the user's:** `reap-scan models probe` on the Nova, in the user's terminal.
   The session that runs it compares with the imported `rp-nova.json` and explains any difference in the task file
   (memory `device-steps-wait-for-ready`: wait for the user's "ready").

## Global Constraints

- Layers (`docs/architecture.md`, enforced by `tests/test_architecture.py`): `reap.appdata` is layer 1, `reap.config` layer 2, `reap.scan` layer 3; imports point to lower layers only, never the same layer. Every new module joins the module table.
- The suite stays green on 3.13 and 3.11: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`; baseline 807 passed, 1 skipped at `669386f`.
- Commit messages: a subject line only, no trailers (the repo's convention).
- Slots are `reap.appdata.SLOTS` (24 names), arrangements are `device.controller_mode`'s values `xbox` and `retro`, labels are `nintendo` (A printed east) or `xbox` (A printed south).
- The probe only reads, apart from the arrangement switch, which it puts back (scanning.md). It never calls `settings put` on any other key.
- Generated files are written atomically and deterministically (one fixed order, two-space JSON like `dump_stored`), so a diff of an `accept` is exactly what changed.
- Docs: spec first (`docs/spec.md` Status), then the topic docs; `docs/` holds current facts only.

## Review Focus

1. A press that produces no event before the timeout: the slot is recorded as `null` after the probe asks "nothing? (y/n)" once, never hangs, never guesses. (Task 3)
2. A device with several input nodes (the DMG's pad sits beside a keyboard composite): the pad is chosen by the node whose name or vendor:product the user confirms, not the first node. (Task 3)
3. A flip that changed no settings key (the user didn't flip, or the model has no switch): the probe says so and asks "flip now, or n if this model has one arrangement" again rather than recording a switch of `null` by accident. (Task 3)
4. A scancode the key layout file has no line for: `key: null`, the scancode kept in the raw capture, and a warning naming the scancode and the file; `accept` still works. (Task 2)
5. `accept MODEL` with no session for that profile under `var/probes/`, or a session whose `profile` differs: refused with the folder it looked in. (Task 3)

---

### Task 1: the facts' schema, files and profile attachment

**Files:**
- Modify: `src/reap/appdata.py` (after `Refusal`/`Mapping`, before `data_dir`)
- Modify: `src/reap/config/builtin.py`, `src/reap/config/validate.py` (`PROFILE_TOP_KEYS`, `_check_profiles`)
- Test: `tests/test_appdata.py`, `tests/test_validate.py` (or the existing profile-validation test module; grep `_check_profiles`' messages for it)

**Interfaces:**
- Produces, in `reap.appdata`:
  - `CONTROLLER_FORMAT = 1`; `ARRANGEMENTS = ("xbox", "retro")`; `LABELS = ("nintendo", "xbox")`; `SETTINGS_TABLES = ("system", "secure", "global")`
  - `@dataclass(frozen=True) Signal(key: int | None = None, axis: int | None = None, sign: str | None = None)`: at least one of `key`/`axis`; `sign` is `"+"` or `"-"`, required with `axis`, refused without
  - `Pad(name: str, vendor: str, product: str, descriptor: str)`; `Switch(table: str, key: str, values: dict[str, str])` (values keyed by arrangement, every key in `ARRANGEMENTS`, two of them); `Probed(model: str, fingerprint: str, android: int, date: str)`
  - `Arrangement(pad: Pad, slots: dict[str, Signal | None])`: every key in `SLOTS`, and all 24 present
  - `Controller(profile: str, probed: Probed, labels: str, switch: Switch | None, arrangements: dict[str, Arrangement])`: arrangement names in `ARRANGEMENTS`, at least one; with a `switch`, exactly its `values`' keys; without, exactly one
  - `controller_from(data: dict) -> Controller` (raises `ValueError` with the field's name), `controller_json(c: Controller) -> dict`, `dump_controller(c) -> str`, `load_controller(models_dir: Path, profile: str) -> Controller | None` (refuses another `format` with "accept it again"), `save_controller(models_dir: Path, c: Controller) -> None`
- Produces, in `reap.config.builtin`: `load_builtin` reads every `data/models/*.json`, refuses one whose `profile` is not a built-in profile's `name`, and sets `profile["controller"] = controller_json(c)` on that profile.
- Produces, in `reap.config.validate`: `controller` allowed in a profile on any tier; its value checked through `controller_from`, a `ValueError` reported as `profiles[i].controller: <message>`.

- [ ] **Step 1: Write the failing tests in `tests/test_appdata.py`**

```python
NOVA = {  # the design view's example, abridged to one arrangement plus the switch
    "format": 1, "profile": "rp-nova",
    "probed": {"model": "Retroid Pocket Nova", "fingerprint": "f", "android": 13, "date": "2026-09-19"},
    "labels": "nintendo",
    "switch": {"table": "system", "key": "flip_button_layout", "values": {"xbox": "1", "retro": "0"}},
    "arrangements": {"xbox": {"pad": {"name": "Xbox Wireless Controller", "vendor": "2022", "product": "3002", "descriptor": "d"},
                              "slots": {**{s: None for s in SLOTS}, "south": {"key": 96}, "r2": {"axis": 22, "sign": "+"}, "l2": {"key": 104, "axis": 23, "sign": "+"}}},
                     "retro": {"pad": {"name": "Retroid Pocket Controller", "vendor": "2022", "product": "3001", "descriptor": "e"},
                              "slots": {s: None for s in SLOTS}}}}

def test_a_controller_round_trips_through_its_json(tmp_path):
    c = controller_from(NOVA)
    assert c.arrangements["xbox"].slots["l2"] == Signal(key=104, axis=23, sign="+")
    save_controller(tmp_path, c)
    text = (tmp_path / "rp-nova.json").read_text(encoding="utf-8")
    assert text.startswith('{\n  "format": 1,\n  "profile": "rp-nova",\n')
    assert load_controller(tmp_path, "rp-nova") == c and load_controller(tmp_path, "thor") is None

@pytest.mark.parametrize("change, message", [
    ({"labels": "sega"}, "labels must be one of nintendo, xbox"),
    ({"switch": None}, "arrangements: one arrangement without a switch, not xbox, retro"),
    ({"switch": {"table": "system", "key": "k", "values": {"xbox": "1"}}}, "switch: values names both arrangements"),
    ({"arrangements": {"xbox": {"pad": NOVA["arrangements"]["xbox"]["pad"], "slots": {"south": {"key": 96}}}, "retro": NOVA["arrangements"]["retro"]}}, "arrangements.xbox.slots: missing east, "),
    ({"arrangements": {**NOVA["arrangements"], "xbox": {**NOVA["arrangements"]["xbox"], "slots": {**NOVA["arrangements"]["xbox"]["slots"], "south": {"axis": 22}}}}}, "arrangements.xbox.slots.south: an axis needs a sign"),
    ({"arrangements": {**NOVA["arrangements"], "xbox": {**NOVA["arrangements"]["xbox"], "slots": {**NOVA["arrangements"]["xbox"]["slots"], "south": {}}}}}, "arrangements.xbox.slots.south: a signal has a key, an axis or both"),
    ({"format": 2}, "format 2 isn't 1; accept it again"),
])
def test_a_malformed_controller_is_refused_with_its_reason(change, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        controller_from({**NOVA, **change})
```

- [ ] **Step 2: Run them**: `uv run pytest -q tests/test_appdata.py -k controller`. Expected: FAIL, `ImportError` on `controller_from`.
- [ ] **Step 3: Implement the five dataclasses and the five functions** in `src/reap/appdata.py`, with the vocabularies as module tuples beside `SLOTS`. `dump_controller` writes `format`, `profile`, `probed`, `labels`, `switch`, then `arrangements` with one slot per line in `SLOTS` order (`"south": {"key": 96},`), like `dump_stored`'s layout. `load_controller` reads `<models_dir>/<profile>.json` and raises `ConfigError` naming the file on bad JSON or a `ValueError`.
- [ ] **Step 4: Run them**: PASS.
- [ ] **Step 5: Write the failing tests for the profile attachment and validation**, in `tests/test_builtin_data.py` (a `tmp_path` data dir built from the real `defaults.yaml`/`profiles.yaml`/`settings.json` plus `models/rp-nova.json` from `NOVA`) and the profile-validation test module:

```python
def test_a_models_file_attaches_to_its_profile(tmp_path):
    ...copy the package data into tmp_path, write models/rp-nova.json...
    nova = next(p for p in load_builtin(tmp_path).profiles if p["name"] == "rp-nova")
    assert nova["controller"]["switch"]["key"] == "flip_button_layout"

def test_a_models_file_for_no_profile_is_refused(tmp_path):
    ...write models/rp-nine.json with "profile": "rp-nine"...
    with pytest.raises(ConfigError, match="models/rp-nine.json: no built-in profile named rp-nine"):
        load_builtin(tmp_path)

def test_a_user_profile_may_carry_controller_facts_in_the_same_form():
    validate_layer({"profiles": [{"name": "mine", "match": {"serial": "X"}, "controller": NOVA_WITHOUT_FORMAT_AND_PROFILE}]}, "config.yaml", user=True, system_ids=set(), settings=SETTINGS, apps=APPS)
    with pytest.raises(ConfigError, match=re.escape("profiles[0].controller: labels must be one of nintendo, xbox")):
        validate_layer({"profiles": [{"name": "mine", "match": {"serial": "X"}, "controller": {**NOVA_WITHOUT_FORMAT_AND_PROFILE, "labels": "sega"}}]}, ...)
```

The in-profile form has no `format` and no `profile` (both are the file's); `controller_from` takes them as optional, defaulting to `CONTROLLER_FORMAT` and the profile's name, and `controller_json` leaves them out when writing a profile's block. Pin that in the first test: `"format" not in nova["controller"]`.

- [ ] **Step 6: Run them**: FAIL. **Step 7: Implement** in `builtin.py` (`_read` for `models/`, a glob) and `validate.py`. **Step 8: Run the suite** on both Pythons: PASS; `tests/test_architecture.py` passes (no new unit yet).
- [ ] **Step 9: Commit**: `git add src/reap/appdata.py src/reap/config/builtin.py src/reap/config/validate.py tests/` with subject `the controller facts: schema, data/models/<profile>.json, attached to the profile, validated on every tier`.

---

### Task 2: the probe's readers

**Files:**
- Create: `src/reap/scan/models.py`
- Test: `tests/test_scan_models.py`
- Modify: `docs/architecture.md` (module table: `scan/models.py`; its unit is `reap.scan`, already in the layer table)

**Interfaces:**
- Produces, in `reap.scan.models`:
  - `KEYCODES: dict[str, int]` = `BUTTON_A 96, BUTTON_B 97, BUTTON_C 98, BUTTON_X 99, BUTTON_Y 100, BUTTON_Z 101, BUTTON_L1 102, BUTTON_R1 103, BUTTON_L2 104, BUTTON_R2 105, BUTTON_THUMBL 106, BUTTON_THUMBR 107, BUTTON_START 108, BUTTON_SELECT 109, BUTTON_MODE 110, DPAD_UP 19, DPAD_DOWN 20, DPAD_LEFT 21, DPAD_RIGHT 22, DPAD_CENTER 23, BACK 4, HOME 3, MENU 82, BUTTON_1..BUTTON_16 188..203`
  - `AXES: dict[str, int]` = `X 0, Y 1, Z 11, RX 12, RY 13, RZ 14, HAT_X 15, HAT_Y 16, LTRIGGER 17, RTRIGGER 18, THROTTLE 19, RUDDER 20, WHEEL 21, GAS 22, BRAKE 23`
  - `InputNode(name: str, vendor: str, product: str, event: str)`; `parse_input_devices(text: str) -> list[InputNode]` from `/proc/bus/input/devices` (`I: Bus=0003 Vendor=2022 Product=3002 …`, `N: Name="…"`, `H: Handlers=event5 js0 …`); vendor and product as the 4-hex-digit text
  - `DumpsysPad(descriptor: str, key_layout: str | None)`; `parse_dumpsys_input(text: str, name: str) -> DumpsysPad | None`: the `Device N: <name>` block's `Descriptor:` and `KeyLayoutFile:` lines
  - `KeyLayout(keys: dict[int, str], axes: dict[int, str])`; `parse_key_layout(text: str) -> KeyLayout`: `key <scancode> <NAME> [flags]` and `axis <code> [invert|split …] <NAME>` lines, decimal or `0x` hex codes, comments and blank lines skipped; the `axis` line's last token is the name (a `split` line yields two names: record the first)
  - `AbsRange(code: int, lo: int, hi: int)`; `parse_abs_ranges(text: str) -> dict[int, AbsRange]` from `getevent -p`'s `ABS (0003): 0009 : value 0, min 0, max 255, …` lines
  - `Event(kind: str, code: int, value: int)`; `parse_getevent(text: str) -> list[Event]` from numeric `getevent` lines `/dev/input/event5: 0001 0130 00000001` (`kind` `"key"` for type 1, `"abs"` for 3; syn and others dropped)
  - `signal_from(events, layout: KeyLayout, ranges: dict[int, AbsRange]) -> tuple[Signal | None, list[str]]`: the first key press (value 1) becomes `key` through `layout.keys` and `KEYCODES` (an unknown scancode or name: `key` stays `None` and a warning is returned, Review Focus 4); the first abs event whose value leaves the range's middle third becomes `axis` (`layout.axes[code]` → `AXES`, falling back to the raw code) with `sign` `"+"` above the midpoint, `"-"` below; no events → `(None, [])`
  - `parse_settings_list(text: str) -> dict[str, str]` (`name=value` lines); `settings_change(before: dict[str, dict[str, str]], after: ...) -> list[tuple[str, str, str, str]]`: `(table, key, old, new)` for every key that differs, tables in `SETTINGS_TABLES` order

- [ ] **Step 1: Write the failing tests**, one per parser, with captures written as module constants in the test (the Nova's `/proc/bus/input/devices` block for vendor `2022` product `3002` on `event5`; a `dumpsys input` excerpt with `Device 7: Xbox Wireless Controller`, `Descriptor: ee6d26f8ce1cc60310155713f3660225d7d89557`, `KeyLayoutFile: /vendor/usr/keylayout/Vendor_2022_Product_3002.kl`; a layout with `key 304 BUTTON_A`, `key 0x131 BUTTON_B`, `axis 0x09 GAS`, `axis 0x10 split 0x80 HAT_Y`, a `# comment`; `getevent -p` with `0009 : value 0, min 0, max 255`; numeric events for a press of scancode 304 and a trigger pull on code 9 to `000000ff`):

```python
def test_input_devices_lists_each_node_with_its_event_handler(): assert parse_input_devices(NOVA_DEVICES)[0] == InputNode("Xbox Wireless Controller", "2022", "3002", "event5")
def test_dumpsys_input_gives_the_pads_descriptor_and_layout_file(): assert parse_dumpsys_input(NOVA_DUMPSYS, "Xbox Wireless Controller") == DumpsysPad("ee6d26f8ce1cc60310155713f3660225d7d89557", "/vendor/usr/keylayout/Vendor_2022_Product_3002.kl")
def test_a_key_layout_maps_scancodes_and_axes(): assert parse_key_layout(KL) == KeyLayout({304: "BUTTON_A", 305: "BUTTON_B"}, {9: "GAS", 16: "HAT_Y"})
def test_a_key_press_becomes_its_keycode(): assert signal_from(parse_getevent(PRESS_304), parse_key_layout(KL), {}) == (Signal(key=96), [])
def test_a_trigger_pull_becomes_an_axis_with_its_sign(): assert signal_from(parse_getevent(PULL_9), parse_key_layout(KL), parse_abs_ranges(RANGES)) == (Signal(axis=22, sign="+"), [])
def test_a_press_that_sends_both_keeps_both(): ...BTN_TR2 (313 → BUTTON_R2) plus ABS_GAS → Signal(key=105, axis=22, sign="+")
def test_an_unmapped_scancode_is_a_null_key_with_a_warning(): assert signal_from(parse_getevent(PRESS_999), parse_key_layout(KL), {}) == (None, ["scancode 999 has no line in the key layout"])
def test_the_switch_is_the_one_key_that_changed(): assert settings_change({"system": {"flip_button_layout": "1", "x": "1"}, "secure": {}, "global": {}}, {"system": {"flip_button_layout": "0", "x": "1"}, "secure": {}, "global": {}}) == [("system", "flip_button_layout", "1", "0")]
```

- [ ] **Step 2: Run**: FAIL (no module). **Step 3: Implement `src/reap/scan/models.py`** with the signatures above; module docstring points at scanning.md's probe section. **Step 4: Run**: PASS; architecture test passes once the module-table row is added.
- [ ] **Step 5: Commit**: `the probe's readers: input nodes, dumpsys input, key layouts, getevent, settings tables`.

---

### Task 3: the session, the comparison and the two commands

**Files:**
- Modify: `src/reap/scan/models.py` (the session), `src/reap/scan/cli.py` (`models` part; `main` gains `ask: Callable[[str], str] | None = None` and `clock: Callable[[], str] | None = None`), `src/reap/workspace.py` if `var/probes` needs a path property (follow how `var/sources` is exposed)
- Test: `tests/test_scan_models.py`, `tests/test_scan_cli.py`
- Modify: `docs/topics/scanning.md` (the probe section: the session's steps as built, the files, the schema table from the design view; Running it: the two commands; exit codes), `docs/topics/cli.md` if it tables `reap-scan`'s commands

**Interfaces:**
- Consumes: Task 1's `Controller` and functions; Task 2's parsers; `reap.device.facts.read_facts`; `DeviceLike.shell`, `.pull`.
- Produces, in `reap.scan.models`:
  - `Session(controller: Controller, raw: dict[str, str], warnings: list[str])`; `raw` maps a file name (`01-getprop.txt`, `02-input-devices.txt`, …, `<nn>-<arrangement>-<slot>.txt`, `Vendor_2022_Product_3002.kl`) to its text
  - `probe(dev: DeviceLike, ask: Callable[[str], str], out: TextIO, profiles: list[dict], today: str) -> Session`. Shell commands, in order: `getprop`; `cat /proc/bus/input/devices`; `dumpsys input`; `cat <KeyLayoutFile>` (the pulled file, as text); `settings list system`, `… secure`, `… global` before and after the flip; per arrangement `getevent -p /dev/input/<event>` once and `timeout 5 getevent /dev/input/<event>` per slot; `settings put <table> <key> <value>` only to switch arrangements and to restore. Prompts (exact text, since tests script `ask` by prompt): `"which input node is the pad? [1-N]"` only when more than one node has a vendor and product (Review Focus 2); `"flip the controller style now, then press Enter; or n if this model has one arrangement"` (a second time with "nothing changed; " in front when no key changed, Review Focus 3); `"which arrangement is it in now? [xbox/retro]"`; `"press <slot> (Enter when done)"` per slot; `"nothing? [y/n]"` when a capture is empty (Review Focus 1: `y` records `null`, `n` captures again); `"where is A printed? [east/south]"` → `nintendo`/`south`→`xbox`. The profile is the first in `profiles` whose `match.model` equals `ro.product.model`; none → `profile` is the model string slugged (`pocket-dmg` style: lowercase, spaces to `-`) and a warning "no built-in profile matches …; nothing to accept into" (decision 10)
  - `write_session(probes_dir: Path, session: Session) -> Path`: `<probes_dir>/<profile>-<date>/facts.json` (`dump_controller`) and `raw/<name>` for every raw text; returns the folder
  - `latest_session(probes_dir: Path, profile: str) -> Path | None`: the newest `<profile>-*` folder by name
  - `compare_controller(new: Controller, stored: Controller | None) -> list[str]`: `"Changed arrangements.xbox.slots.r2: {axis: 22, sign: +} → {key: 105, axis: 22, sign: +}"`, `"New …"`, `"Gone …"` per leaf field, `probed.date` and `probed.fingerprint` excluded; `[]` when equal; with `stored` `None`, one line `"no stored facts for <profile>; accept would store them"`
- Produces, in `reap.scan.cli`: `reap-scan models probe [-d DEVICE]` (exit 0; the folder written is printed, then the comparison lines; `-d` picks among `adb devices` as `reap` does, required when more than one), `reap-scan models accept MODEL` (exit 0; copies the latest session's `facts.json` to `data/models/<MODEL>.json` through `load_controller`/`save_controller`; exit 1 with `"no probe session for <MODEL> under <probes_dir>"` or `"<folder>/facts.json is for <other>, not <MODEL>"`, Review Focus 5). `main(..., adb: Any = None, ask=None, clock=None)`: `adb` defaults to `reap.device.adb.Adb()`; `ask` to `input`; `clock` to today's date `YYYY-MM-DD`.

- [ ] **Step 1: Write the failing session test** against `FakeDevice`: `dev.on("cat /proc/bus/input/devices", …)`, `dev.on("dumpsys input", …)`, `dev.on("cat /vendor/usr/keylayout/", …)`, `dev.on("settings list", …)` returning the before text on the first two calls per table and the after text later, `dev.on("getevent -p", …)`, `dev.on("timeout 5 getevent", …)` popping from a queue of 48 captures (24 per arrangement; a few empty), `dev.on("settings put", lambda c: "")`; `ask` answers by prompt prefix from a dict (`"flip"` → `""`, `"which arrangement"` → `"xbox"`, `"nothing?"` → `"y"`, `"where is A"` → `"east"`):

```python
def test_a_probe_session_records_both_arrangements_and_restores_the_switch():
    session = probe(dev, ask, out, PROFILES, "2026-10-19")
    c = session.controller
    assert c.profile == "rp-nova" and c.labels == "nintendo"
    assert c.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
    assert c.arrangements["xbox"].slots["south"] == Signal(key=96) and c.arrangements["retro"].slots["south"] == Signal(key=97)
    assert c.arrangements["xbox"].slots["left_stick_up"] == Signal(axis=1, sign="-")
    assert c.arrangements["retro"].slots["l3"] is None            # the empty capture, answered "nothing? y"
    assert [cmd for cmd in dev.commands if cmd.startswith("settings put")] == ["settings put system flip_button_layout 0", "settings put system flip_button_layout 1"]
    assert "02-input-devices.txt" in session.raw and "Vendor_2022_Product_3002.kl" in session.raw

def test_a_flip_that_changed_nothing_is_asked_again(): ...the first "settings list" after the flip equals before; ask sees "nothing changed; flip the controller style now…" once; the second time it differs
def test_a_model_with_one_arrangement_has_no_switch(): ...ask answers "n" to the flip; c.switch is None; one arrangement named by "which arrangement is it in now?"
def test_several_input_nodes_are_chosen_by_asking(): ...two nodes with vendor/product; ask "which input node is the pad? [1-2]" → "2"
def test_write_and_latest_session(tmp_path): ...two folders, the later one wins; raw files present
def test_compare_controller_names_each_changed_leaf(): ...r2 axis-only vs key+axis → the one "Changed arrangements.xbox.slots.r2: …" line; equal → []; None → the "no stored facts" line
```

- [ ] **Step 2: Run**: FAIL. **Step 3: Implement `probe`, `write_session`, `latest_session`, `compare_controller`**. The per-slot loop asks in `SLOTS` order; a capture is "empty" when `parse_getevent` gives no key or abs event. The switch value for the arrangement being left is read from the `after` tables; restoring uses the value read before the first flip. **Step 4: Run**: PASS.
- [ ] **Step 5: Write the failing CLI tests** in `tests/test_scan_cli.py` (a `FakeAdb` with one `FakeDevice` scripted as above; `data=tmp_path/"data"` with the real `profiles.yaml` copied in):

```python
def test_models_probe_writes_a_session_and_compares(tmp_path): ...main(["--workspace", str(ws), "models", "probe"], adb=fake_adb, ask=ask, clock=lambda: "2026-10-19", data=data, out=out) == 0; (ws/"var"/"probes"/"rp-nova-2026-10-19"/"facts.json").exists(); "no stored facts for rp-nova" in out
def test_models_accept_stores_the_latest_session(tmp_path): ...after a probe, main([..., "models", "accept", "rp-nova"]) == 0 and load_controller(data/"models", "rp-nova") == session.controller; a second probe then prints no Changed line
def test_models_accept_without_a_session_is_refused(tmp_path): ...== 1 and "no probe session for thor under" in err
def test_models_accept_refuses_a_session_for_another_profile(tmp_path): ...a folder thor-2026-10-19 whose facts.json says rp-nova → 1, "is for rp-nova, not thor"
def test_models_probe_on_an_unknown_model_writes_a_session_but_names_no_profile(tmp_path): ...props model "Retroid Pocket 9" → folder retroid-pocket-9-2026-10-19; "no built-in profile matches" in out
```

- [ ] **Step 6: Run**: FAIL. **Step 7: Implement the `models` part** in `scan/cli.py` (`_probe`, `_accept_model`; the `apps` part untouched), the workspace path, and the docs (scanning.md's probe section rewritten to the session as built, with the schema table and the two files; the Running it table; cli.md's `reap-scan` rows if any). **Step 8: Run the suite** on both Pythons: PASS; `test_docs_terms` passes.
- [ ] **Step 9: Commit**: `reap-scan models probe and accept: the session against a device, var/probes/, the comparison, data/models/`.

---

### Task 4: the four imported models and the docs

**Files:**
- Create: `src/reap/data/models/rp-nova.json`, `rp5.json`, `thor.json`, `pocket-dmg.json`
- Modify: `docs/spec.md` (Status), `docs/topics/devices.md` (Controllers: the facts are stored; which were imported from the earlier probe on 2026-09-19 and which reap probed; the `var/probes` record), `docs/topics/defaults.md` (Model profiles: where `controller:` comes from), `docs/topics/writing.md` (The controller mode and Controller binds: "the model's controller facts" now name `controller.switch` and `controller.arrangements[mode].slots`), `tests/test_builtin_data.py`

**Interfaces:**
- Consumes: Task 1's `controller_from`/`save_controller`; the earlier probe's file `retro-emulation-scripts/discovered/device_specs.yaml` (facts only: memory `reference-projects-not-patterns`), read by a one-off script kept in the scratchpad and described in the task file, not committed.

- [ ] **Step 1: Write the failing test** in `tests/test_builtin_data.py`:

```python
def test_every_target_model_profile_has_controller_facts():
    profiles = {p["name"]: p for p in load_builtin().profiles}
    assert {n for n, p in profiles.items() if "controller" in p} == {"thor", "rp5", "rp-nova", "pocket-dmg"}
    assert profiles["pocket-dmg"]["controller"]["switch"] is None and set(profiles["pocket-dmg"]["controller"]["arrangements"]) == {"xbox"}
    assert profiles["rp-nova"]["controller"]["arrangements"]["retro"]["slots"]["south"] == {"key": 97}
    assert profiles["pocket-dmg"]["controller"]["arrangements"]["xbox"]["slots"]["r2"] == {"key": 105, "axis": 22, "sign": "+"}
    assert profiles["thor"]["controller"]["arrangements"]["xbox"]["slots"]["r2"] == {"axis": 18, "sign": "+"}
```

- [ ] **Step 2: Run**: FAIL. **Step 3: Import.** The script maps each entry: `labels` from `face_labels`; `switch` from `button_layout_control` (`namespace` → `table`, `values`); `probed` from the entry's model string, `fingerprint` `"imported"`, `android` 13, `date` `"2026-09-19"`; per arrangement, `pad` from `pad_identity` (per-arrangement maps where present); slots: the face positions from the measured comment lines (`a=…->BUTTON_B 97` is the printed letter; the position comes from `face_labels`: Nintendo print puts A east, B south, X north, Y west; Xbox print A south, B east, X west, Y north), `l1 r1 l3 r3 start select` from `buttons`, `l2`/`r2` as `axis` from `pad_axes` with sign `+` (and `key` 104/105 too on the DMG only, whose notes say the press sends both), the d-pad as `axis` 15/16 with `-`/`+` (hat), the eight stick directions from `lstick`/`rstick` axes (`up`/`left` `-`, `down`/`right` `+`). The DMG's one arrangement is named `xbox` (it has no switch; `device.controller_mode: retro` on it gets writing.md's note). The Nova's trigger keycodes 104/105 are **not** imported as `key` (the layout's answer, not a press): that is what the Nova probe settles. Write the four files with `save_controller`.
- [ ] **Step 4: Run** the test and the shipped-data suite: PASS. **Step 5: Docs** as listed; spec Status: "the model probe is built; four models' controller facts are imported from the earlier probe, the Nova's to be probed by reap". **Step 6: Suite** on both Pythons: PASS.
- [ ] **Step 7: Commit**: `the four target models' controller facts, imported from the earlier probe; the probe's docs`.

---

### Task 5: the device probe for an app with no public source

**Files:**
- Modify: `src/reap/appdata.py` (`Source` gains the device form; `FORMAT = 6`), `src/reap/scan/compare.py` (reproduce for a device source), `src/reap/scan/cli.py` (`apps probe APP [-d DEVICE]`; `apps accept APP --reviewed`), `src/reap/scan/models.py` → the shared session helpers move to `src/reap/scan/session.py` (`choose_device`, `run_and_keep`) if Task 3 put them in `models.py`
- Create: `src/reap/scan/deviceprobe.py`
- Test: `tests/test_appdata.py`, `tests/test_scan_cli.py`, `tests/test_scan_deviceprobe.py`
- Modify: `docs/topics/scanning.md` (the stored scan's `source` row; Apps with no public source, as built; Running it), the five stored scans re-stored at format 6

**Interfaces:**
- Produces, in `reap.appdata`: `DeviceSource(model: str, android: int, version: str, version_code: int, date: str)`; `StoredScan.source: Source | DeviceSource`; `dump_stored` writes `"source": {"device": {...}}` for a `DeviceSource` and the three-field form otherwise; `load_stored` reads both; `FORMAT = 6`.
- Produces, in `reap.scan.cli`: `reap-scan apps accept APP --reviewed`: re-scans the reviewed commit (as `scan --reviewed`) and, when it reproduces, writes the stored scan again (the format rewrite; closes the backlog line of 2026-10-14); `reap-scan apps probe APP [-d DEVICE]`: the session below, then the usual comparison and the "accept would store N keys" line; `accept APP` for an app whose latest scan is a device session takes it from `var/probes/<app>-<date>/`.
- Produces, in `reap.scan.deviceprobe`: `probe_app(dev, ask, out, app: str, package: str, today: str) -> Session` (the same `Session` shape, `controller` replaced by `scan: appdata.Scan`): `dumpsys package <pkg>` → `version`/`version_code` through `package_info`; `ls -R /sdcard/Android/data/<pkg>/files`; for each file whose extension is `.ini`, `.cfg`, `.yml`/`.yaml` or `.json`: `"<path>: a config file? [y/n]"`; a yes reads it (`cat`) and lists its keys as `Key(file, path, "string")`: INI as `[section, name]`, cfg as `[name]`, YAML and JSON as the nested names of every leaf; places: `data` (`app_external`, `moved_by` empty), each config file at its path under `data`, and, for each of `bios`, `saves`, `states`, `roms`: `"does <app> keep a <purpose> folder? [path under its data folder, or n]"` then `"can you move it? [key <file> <key> | picker | preference <name> | first_run | n]"`; `input` `{"autodetect": "none", "modifier": null}` (a device can't tell); `systems` `null`; `build` `{package, flavor: null, target_sdk}` from `dumpsys package`'s `targetSdk`.

- [ ] **Step 1: Write the failing tests**: `DeviceSource` round-trips through `dump_stored`/`load_stored` (`"source": {"device": {"model": "Retroid Pocket Nova", "android": 13, "version": "0.1-9000", "version_code": 9000, "date": "2026-10-19"}}`); a format-5 file is refused with "accept it again"; `probe_app` on a `FakeDevice` with a scripted `ls -R` and one `settings.ini` answered `y` gives keys `[("settings.ini", ("Main", "Language"), "string"), …]` and a `saves` place at `app_external/saves` moved by `picker`; `apps accept duckstation --reviewed`-style re-store writes format 6 unchanged otherwise (on a `DictTree` scanner as `test_scan_cli.py` does).
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement**, then re-store the five shipped scans with `uv run reap-scan apps accept <app> --reviewed` for each (network: the caches under `var/sources/` already hold all five commits), and check `git diff --stat src/reap/data/apps/` shows only the `format` line in each. **Step 4: Suite** on both Pythons: PASS; `reap-scan apps scan --reviewed` for the five reproduces. **Step 5: Docs.**
- [ ] **Step 6: Commit**: `the device probe for an app with no public source; a stored scan's source may be a device (format 6); accept --reviewed`.

---

## Self-review

- **Spec coverage:** pieces 1–5 → Tasks 1–3; piece 6 → Task 5; piece 7 → Task 4; piece 8 (docs) → Tasks 3–5; decisions 1–10 each land in a task (1, 2 → T1; 3, 4, 5, 6, 10 → T3; 7 → T5; 8 → T4; 9 → T1).
- **Type consistency:** `Signal`, `Controller`, `Session`, `controller_from`, `save_controller`, `load_controller` are named the same in T1–T4; T5's `Session` reuses T3's shape with `scan` in place of `controller` (its own dataclass, `AppSession`, if the implementer prefers; say so in the brief).
- **Review Focus:** 1, 2, 3 → T3's session tests; 4 → T2's unmapped-scancode test; 5 → T3's accept tests.
- **Proportion:** the design view is ~200 lines, this plan ~230; the code blocks are tests and signatures.
- **Left to the implementer:** the test capture texts (Android's formats, given by example in T2), `argparse` wiring details, the YAML-nesting walk in T5, how `choose_device` reuses `reap.commands.common`'s device choice if it can (layer 3 can't import layer 7: write a small one in `reap.scan`).

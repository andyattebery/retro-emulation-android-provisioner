# impl-07: Declaring Settings Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per task and
> per review, on branch `impl-07-settings` created from `main` (at or after `a817a9f`) in a worktree
> (superpowers:using-git-worktrees), with a read-only Opus pre-flight that applies Tasks 1–5 in a scratch copy
> (excluding `.git`, `.venv`, `var`, `.superpowers`; no git commands in the copy) and runs the suite before Task 1.
> The worktree mechanics are in `tasks/2026-10-16-watermelonds-scanner-run.md` and the memory note
> `plan-execution-mode`: EnterWorktree names the branch `worktree-<name>` (rename with `git branch -m`); the guard
> refuses the SDD scripts, `awk`, compound commands and any command text containing the word "git" in heredoc
> prose; make the SDD workspace by hand, cut briefs with `sed -n` by line range, build review packages as three plain
> `git log/diff` redirects; each implementer adds its own task file
> (`tasks/2026-10-16-impl-07-task-<N>-<slug>.md`) by name, never `tasks/`. The guard also refuses long heredocs and `mkdir … && cat` compounds as "too
> complex": write a script with the Write tool and run it as one plain command. Steps use checkbox (`- [ ]`) syntax.
>
> - **No network** is needed by any task. Everything runs on the shipped data and made-up files.
> - **Another run may be live in its own worktree** (`plans/2026-10-16-scanner-sweep.md`, branch `scanner-sweep`).
>   It rewrites `src/reap/scan/**` and edits `scanning.md`'s "The app scan" and "Keeping up with releases" and
>   `architecture.md`'s scan rows. This plan touches nothing under `src/reap/scan` and neither of those two doc
>   sections. Before any merge: `git merge-tree --write-tree main impl-07-settings`; merging needs the user's word.
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` that isn't committed on the
>   branch to the main checkout, then ask the user.

**Goal:** reap's settings are shipped data (`settings.json`) with a default scheme; every tier's `device`, `settings`,
per-app, per-core and per-system overrides, raw keys, core options and `data_folder` are validated before anything
reaches a device; `reap config show` hides secret raw keys; and the mapping has the schema phase 3 writes into.

**Architecture:** `reap.appdata` (layer 1) loads the settings list and owns the closed vocabularies and the mapping's
dataclasses, plus `Apps`, a memoised lookup of each app's stored scan and checked mapping. `reap.config` (layer 2)
reads those through `Builtin`, checks each tier in `validate.py`, and adds `config/settings.py` for the overrides'
precedence (`effective`) and the secret paths `config show` masks. Nothing in the stored scan's schema or in
`reap.scan` changes.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest. No new dependencies.

**Spec:** `plans/2026-10-16-impl-07-design.md` (the design view; its 13 decisions were accepted as recommended by
the user on 2026-10-16: "your recommendations are fine"), under `docs/spec.md` feature 12 and
`plans/2026-10-13-app-configuration.md` Feature 1 (the decisions table and "The shape"). The docs that already
describe the behaviour: `docs/topics/settings.md`, `docs/topics/configuration.md` (Validation, `reap config show`,
Key reference), `docs/topics/scanning.md` ("`<app>.yaml`: the mapping"), `docs/topics/defaults.md` (Settings).

**Prerequisite:** `main` at or after `a817a9f`; suite 710 passed, 1 skipped on 3.13 and 3.11 (more if
`scanner-sweep` merged first; re-measure). Call that count **B**.

**Not in this plan:** routes in any shipped mapping (phase 3, with the user); the settings step, encoders' code,
`reap.access`, `plan`'s secret handling (impl-08); `profiles[].controller` and its validation (impl-06); the scan
report's `checked_on` line (one `compare.py` change on `main` after `scanner-sweep` merges); core scans and
`data/cores/` (phase 3); any change under `src/reap/scan`.

## Global Constraints

- **Docs first** (project CLAUDE.md): `docs/` states current facts only (memory `docs-reflect-current-state`); each
  task's doc edits land in the same commit as its code. `docs/spec.md` changes in two places only: the file name in
  Terms (Task 1, `settings.yaml` → `settings.json`) and the Status paragraph (Task 5). No feature changes here.
- **The settings list is JSON** (user, 2026-10-16): `src/reap/data/settings.json`, read with `json`, one setting
  per line; never YAML, never with comments. `defaults.yaml` stays YAML: it doubles as the example of the user's
  override format.
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`): `reap.config` (2) may import
  `reap.appdata` (1). `reap.appdata` imports only `reap.errors`. No new unit, so the layer table doesn't change;
  the modules table does (Task 5).
- **`reap.scan` is untouched:** `load_mapping(apps_dir, app)`, `Mapping.reviewed`, `Mapping.uses()` (a set of
  `(file, key_path)` pairs) and `save_reviewed(apps_dir, app, reviewed)` keep their signatures and meanings.
  `src/reap/scan/**` is untouched; `tests/test_scan_compare.py` passes unchanged; `tests/test_scan_cli.py` changes
  only by `encoder: keycode` added to its two mapping lines (Task 3), because a file route now needs an encoder.
- **The stored scans don't change:** `FORMAT` stays 5; no byte of `src/reap/data/apps/*.scan.json` changes. The five
  shipped mappings keep `reviewed` and `settings: {}` with no route; the one addition is PPSSPP's `data_folder`
  refusal (Task 4), a maintainer fact and not a route. All five must load and check clean.
- **Closed vocabularies in code:** `BUTTONS` (16), `SLOTS` (24), `SETTING_TYPES` (4), `ROUTES` (4), `ENCODERS` (3),
  `FIRST_RUN` (3), as tuples in `reap.appdata`; a value outside them is refused when the object is built, as the
  stored scan's vocabularies are.
- **Never fail open:** a validator given no settings list or no `Apps` lookup uses the shipped ones; it never skips a
  check because a caller passed nothing.
- **Every problem at once:** per-tier checks collect into the existing `_Problems` and raise one `ConfigError`, as
  today; messages keep today's `path: message` form and the `(did you mean …?)` hint.
- **Python:** `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` after every task; report both final
  count lines.
- **Git:** work on branch `impl-07-settings`, not `main`. Each implementer subagent commits its own work on that
  branch without asking; the user's standing words for this repo: "sub agents should commit on their own in this
  repo and don't prompt me". Quote them in each implementer's brief. Short messages, no trailers. Merging into
  `main` needs the user's word, and "merge" means the merge only.

## Review Focus

1. A setting given a YAML scalar of the wrong kind (`settings: {hotkeys: {menu: 1}}`, `device: {storage: true}`)
   must be a listed problem naming the allowed values, never a crash (Task 2).
2. A group that isn't a map (`settings: {hotkeys: null}`, `settings: []`, `apps: {ppsspp: {settings: west}}`) must
   say "expected a map" at that path and go on checking the rest (Task 2).
3. A raw key whose nesting stops at a section (`raw: {ppsspp.ini: {General: 5}}`) or goes past a key
   (`raw: {retroarch.cfg: {video_smooth: {x: 1}}}`) must say which it is (Task 4).
4. `data_folder: Emulators/PSP` and `Emulators/PSP/` must both be refused for PPSSPP with the mapping's `why`, and
   `Emulators/PSPGames` accepted (Task 4).
5. A mapping's `values` table that misses or adds a value (`{xbox: "0"}` for `controls.layout`) must be refused
   naming the missing or extra value, so a half-written route can't ship (Task 3).

---

### Task 1: The settings list and the default scheme

**Files:**
- Create: `src/reap/data/settings.json`
- Modify: `src/reap/appdata.py` (vocabularies after `VALUES_FROM`; `Setting`, `load_settings` after `data_dir`)
- Modify: `tests/test_appdata.py`
- Modify: `docs/topics/settings.md` ("How a setting is defined")

**Interfaces:**
- Produces, in `reap.appdata`:
  - `BUTTONS = ("north", "south", "east", "west", "l1", "r1", "l2", "r2", "l3", "r3", "up", "down", "left", "right", "select", "start")`
  - `SLOTS = BUTTONS + ("left_stick_up", "left_stick_down", "left_stick_left", "left_stick_right", "right_stick_up", "right_stick_down", "right_stick_left", "right_stick_right")`
  - `SETTING_TYPES = ("button", "enum", "path", "absolute_path")`
  - `ROUTES = ("file", "import", "automation", "by_hand")`, `ENCODERS = ("text", "keycode", "device_name")`,
    `FIRST_RUN = ("nothing", "tap", "pick")`
  - `@dataclass(frozen=True) class Setting: name: str; type: str; values: tuple[str, ...] | None = None` with
    `device_wide` (property: `name.startswith("device.")`), `group` and `leaf` (the two parts of the name), and
    `check(self, value: Any) -> str | None` (a problem, or None when the value fits)
  - `def load_settings(path: Path | None = None) -> dict[str, Setting]`: the shipped `data_dir()/"settings.json"`
    when `path` is None; a `ConfigError` naming the file for anything but a map of `name: {type, values?}` with a
    two-part name, a known type, `values` exactly for `enum`, and no repeated name
  - `def text(value: Any) -> str`: a YAML scalar as reap writes it (`True` → `"true"`, `False` → `"false"`, else `str`)

- [ ] **Step 1: Write the failing tests** in `tests/test_appdata.py` (its import line gains `BUTTONS`, `SLOTS`,
      `Setting`, `load_settings`, `text`; `ConfigError` and `pytest` are already imported)

```python

def test_the_shipped_settings_list_has_the_14_settings():
    settings = load_settings()
    assert sorted(settings) == sorted([
        "device.controller_mode", "device.storage", "hotkeys.modifier", "hotkeys.menu", "hotkeys.save_state",
        "hotkeys.load_state", "hotkeys.fast_forward", "hotkeys.exit", "hotkeys.show_fps", "controls.layout",
        "folders.roms", "folders.bios", "folders.saves", "folders.states"])
    assert settings["device.controller_mode"] == Setting("device.controller_mode", "enum", ("xbox", "retro"))
    assert settings["device.storage"].type == "absolute_path" and settings["device.storage"].device_wide
    assert settings["hotkeys.menu"].type == "button" and not settings["hotkeys.menu"].device_wide
    assert (settings["folders.roms"].group, settings["folders.roms"].leaf) == ("folders", "roms")

def test_a_setting_checks_its_value():
    assert Setting("hotkeys.menu", "button").check("west") is None
    assert Setting("hotkeys.menu", "button").check("none") is None
    assert "expected a button (north, south, " in Setting("hotkeys.menu", "button").check("x")
    assert "or none, not 1" in Setting("hotkeys.menu", "button").check(1)
    assert Setting("controls.layout", "enum", ("xbox", "nintendo")).check("nintendo") is None
    assert Setting("controls.layout", "enum", ("xbox", "nintendo")).check("snes") == "expected one of xbox, nintendo, not 'snes'"
    assert Setting("display.scale", "enum", ("1", "2")).check(2) is None   # an enum compares text(value)
    assert Setting("folders.roms", "path").check("ROMs") is None
    assert Setting("folders.roms", "path").check("") == "expected a path on the device, as text"
    assert Setting("folders.roms", "path").check(["a"]) == "expected a path on the device, as text"
    assert Setting("device.storage", "absolute_path").check("/storage/1234-ABCD") is None
    assert Setting("device.storage", "absolute_path").check("sdcard") == "expected an absolute path, starting with /"

def test_a_setting_outside_the_vocabulary_is_refused():
    with pytest.raises(ValueError, match="type must be one of button, enum, path, absolute_path"):
        Setting("x.y", "text")
    with pytest.raises(ValueError, match="an enum needs values, and only an enum does"):
        Setting("x.y", "enum")
    with pytest.raises(ValueError, match="an enum needs values, and only an enum does"):
        Setting("x.y", "button", ("a",))
    with pytest.raises(ValueError, match="a setting's name is group.name"):
        Setting("menu", "button")

def test_a_bad_settings_file_is_a_config_error(tmp_path):
    bad = tmp_path / "settings.json"
    bad.write_text('{"hotkeys.menu": {"type": "button"}, "hotkeys.menu": {"type": "button"}}', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: `hotkeys.menu` is listed twice"):
        load_settings(bad)
    bad.write_text('{"hotkeys.menu": {"type": "colour"}}', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: hotkeys.menu: type must be one of"):
        load_settings(bad)
    bad.write_text('["hotkeys.menu"]', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: not a map of settings"):
        load_settings(bad)
    bad.write_text('{"hotkeys.menu": {"type": "button"}', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: not readable JSON"):
        load_settings(bad)

def test_the_vocabularies():
    assert len(BUTTONS) == 16 and len(SLOTS) == 24 and SLOTS[:16] == BUTTONS
    assert text(True) == "true" and text(False) == "false" and text(3) == "3" and text("a") == "a"
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/test_appdata.py -q`
Expected: one collection error for the module (`cannot import name 'Setting'`); the file collects again once the
names exist, and the five new tests then fail on their assertions until Step 4 is done.

- [ ] **Step 3: Write `src/reap/data/settings.json`**

Exactly the JSON in the design view's "`settings.json`, proposed": one setting per line, the 14 entries in that
order, two-space indent, a trailing newline. JSON has no comments; `docs/topics/settings.md` says what the file is.

- [ ] **Step 4: Add the vocabularies, `Setting`, `text` and `load_settings` to `src/reap/appdata.py`**

`Setting.__post_init__` applies the three `ValueError`s in the test (type via `_check`, the enum/values pairing,
the two-part name) and coerces `values` to a tuple of text. `check` returns the exact messages in the test; a
`button` accepts `"none"`; an `enum` compares `text(value)` with its values, so `2` fits `["1", "2"]`. `load_settings`
reads the text and parses it with `json.loads(text, object_pairs_hook=…)`, where the hook refuses a repeated key
at any level with `` ValueError(f"`{name}` is listed twice") ``; a `json.JSONDecodeError` is
`ConfigError(f"{path}: not readable JSON ({exc})")`, caught before the hook's `ValueError` (it is a subclass of it),
a top level that isn't a dict is "not a map of settings", and each entry is `{type, values?}` whose `ValueError`
becomes `ConfigError(f"{path}: {name}: {exc}")` (the duplicate's becomes `ConfigError(f"{path}: {exc}")`).

- [ ] **Step 5: Docs, spec first.** The name changes from `settings.yaml` to `settings.json` wherever the docs
      say it: `docs/spec.md` Terms ("Setting", line 37), `docs/architecture.md` (the revision-2 diagram, lines 183
      and 186, and the unit table row for `reap.appdata`, line 210), `docs/topics/settings.md` ("How a setting is
      defined", line 221, and the "Adding a setting" table, line 239). Then edit `docs/topics/settings.md` "How a
      setting is defined": say the file is JSON, shipped data like the stored scans, not a file you edit, with the
      14 settings one per line; replace the three-row value-type table with the design view's four-row one
      (`button`, `enum`, `path`, `absolute_path`, with `device.storage` on the last row); add one sentence that the
      button and slot vocabularies live in `reap.appdata`, closed like the stored scan's. Keep the rest of "Adding a
      setting" as it is (Task 5 edits its last paragraph).

- [ ] **Step 6: Run the suite**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: B + 5 passed, 1 skipped, on both. (The default scheme lands in Task 2, with the validator that accepts
it, so that this commit's suite is green.)

- [ ] **Step 7: Commit** (`tests/test_appdata.py src/reap/appdata.py src/reap/data/settings.json docs/spec.md
      docs/architecture.md docs/topics/settings.md` and the task file by name)

```
settings.json: the 14 settings as shipped data; Setting and the vocabularies in appdata
```

---

### Task 2: Settings, `device` and the overrides, checked at every tier

**Files:**
- Modify: `src/reap/config/validate.py` (`TOP_KEYS`, `ENTRY_KEYS`, `validate_layer`, `_check_layer`, `_check_entries`,
  `validate_resolved`; new `_check_settings`)
- Modify: `src/reap/config/builtin.py`, `src/reap/config/user.py`, `src/reap/config/resolve.py`,
  `src/reap/commands/common.py`
- Modify: `src/reap/data/defaults.yaml` (add `device:` and `settings:` after `updates:`)
- Modify: `tests/test_validate.py`, `tests/test_resolve.py:13-32` (the `BUILTIN` fixture gains the scheme),
  `tests/test_builtin_data.py`
- Modify: `docs/topics/configuration.md` (Validation: the "Settings" bullet gains the `device` rule's wording below)

**Interfaces:**
- Consumes: Task 1's `Setting`, `load_settings`.
- Produces:
  - `Builtin(defaults, profiles, settings: dict[str, Setting] = field(default_factory=load_settings))`; Task 4 adds
    `apps`.
  - `load_builtin(data: Path | None = None) -> Builtin`: reads `defaults.yaml`, `profiles.yaml` and `settings.json`
    from `data` when given (the structural test's seam), else from the package.
  - `validate_layer(data, where, *, user, system_ids, settings: dict[str, Setting] | None = None)`: None means the
    shipped list.
  - `validate_resolved(values, where, settings: dict[str, Setting] | None = None)`: the existing checks plus "every
    setting has a value".
  - `load_user(path, system_ids, *, settings=None)`; `common.load_configs` passes `builtin.settings`;
    `resolve` passes `builtin.settings` to `validate_resolved`.
  - The scheme in `defaults.yaml`, exactly as `docs/topics/defaults.md#settings` tables it (the design view's
    "`defaults.yaml`, added").
  - Config paths: `device.<leaf>` for a device-wide setting; `settings.<group>.<leaf>` and
    `apps.<app>.settings.<group>.<leaf>`, `cores.<core>.settings.…`, `systems.<system>.settings.…` for the rest.

- [ ] **Step 1: Write the failing tests** in `tests/test_validate.py` (the `problems()` helper already raises and
      returns the message)

```python
def test_settings_and_device_are_checked_against_the_list():
    validate_layer({"device": {"controller_mode": "retro", "storage": "/storage/1234-ABCD"},
                    "settings": {"hotkeys": {"menu": "none"}, "folders": {"saves": "/sdcard/Saves"}}},
                   "config.yaml", user=True, system_ids=IDS)
    message = problems({"settings": {"hotkeys": {"menux": "west"}, "folder": {"roms": "ROMs"}},
                        "device": {"controller_modes": "xbox"}})
    assert "settings.hotkeys: unknown key `menux` (did you mean `menu`?)" in message
    assert "settings: unknown key `folder` (did you mean `folders`?)" in message
    assert "device: unknown key `controller_modes` (did you mean `controller_mode`?)" in message

def test_setting_values_of_the_wrong_kind_are_listed_not_crashed():
    message = problems({"settings": {"hotkeys": {"menu": 1}, "controls": {"layout": "snes"}, "folders": {"roms": ""}},
                        "device": {"storage": True, "controller_mode": "nintendo"}})
    assert "settings.hotkeys.menu: expected a button (north, south, " in message and "or none, not 1" in message
    assert "settings.controls.layout: expected one of xbox, nintendo, not 'snes'" in message
    assert "settings.folders.roms: expected a path on the device, as text" in message
    assert "device.storage: expected an absolute path, starting with /" in message
    assert "device.controller_mode: expected one of xbox, retro, not 'nintendo'" in message

def test_a_group_that_is_not_a_map_is_reported_and_the_rest_still_checked():
    message = problems({"settings": {"hotkeys": None, "controls": {"layout": "snes"}}})
    assert "settings.hotkeys: expected a map" in message
    assert "settings.controls.layout: expected one of" in message
    assert "settings: expected a map" in problems({"settings": []})

def test_overrides_take_the_settings_but_never_device():
    validate_layer({"apps": {"ppsspp": {"settings": {"controls": {"layout": "nintendo"}}}},
                    "cores": {"snes9x": {"settings": {"hotkeys": {"modifier": "none"}}}},
                    "systems": {"nintendo_snes": {"settings": {"controls": {"layout": "nintendo"}}}}},
                   "config.yaml", user=True, system_ids=IDS)
    message = problems({"apps": {"ppsspp": {"settings": {"device": {"controller_mode": "retro"}, "controls": {"layout": "x"}}}},
                        "cores": {"snes9x": {"settings": "west"}}})
    assert "apps.ppsspp.settings: device applies to the whole handheld, so it has no per-app, per-core or per-system value" in message
    assert "apps.ppsspp.settings.controls.layout: expected one of xbox, nintendo, not 'x'" in message
    assert "cores.snes9x.settings: expected a map" in message

def test_settings_are_checked_inside_profiles_too():
    message = problems({"profiles": [{"name": "a", "match": {"model": "M"}, "settings": {"hotkeys": {"exit": "esc"}}}]})
    assert "profiles[0].settings.hotkeys.exit: expected a button" in message

def test_the_resolved_config_needs_a_value_for_every_setting():
    values = {"systems": {}, "apps": {}, "cores": {},
              "device": {"controller_mode": "xbox", "storage": "/storage/emulated/0"},
              "settings": {"hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                                       "fast_forward": "r2", "exit": "start"},
                           "controls": {"layout": "xbox"},
                           "folders": {"roms": "ROMs", "bios": "BIOS", "saves": "Save Files", "states": "Save States"}}}
    with pytest.raises(ConfigError) as info:
        validate_resolved(values, "config for S1")
    assert "the built-in data gives no value for settings.hotkeys.show_fps; every setting needs a default" in str(info.value)
    values["settings"]["hotkeys"]["show_fps"] = "north"
    validate_resolved(values, "config for S1")
```

In `tests/test_builtin_data.py`:

```python
def test_the_default_scheme_is_the_one_defaults_md_tables():
    defaults = load_builtin().defaults
    assert defaults["device"] == {"controller_mode": "xbox", "storage": "/storage/emulated/0"}
    assert defaults["settings"] == {
        "hotkeys": {"modifier": "select", "menu": "west", "save_state": "r1", "load_state": "l1",
                    "fast_forward": "r2", "exit": "start", "show_fps": "north"},
        "controls": {"layout": "xbox"},
        "folders": {"roms": "ROMs", "bios": "BIOS", "saves": "Save Files", "states": "Save States"},
    }
```

And in `tests/test_resolve.py`:

```python
def test_the_scheme_resolves_with_its_sources():
    resolved = resolve(BUILTIN, {"settings": {"controls": {"layout": "nintendo"}}}, thor())
    assert resolved.values["settings"]["hotkeys"]["menu"] == "west"
    assert resolved.sources[("settings", "hotkeys", "menu")] == "built-in defaults"
    assert resolved.sources[("settings", "controls", "layout")] == "config.yaml top level"
    assert resolved.values["device"] == {"controller_mode": "xbox", "storage": "/storage/emulated/0"}
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/test_validate.py tests/test_resolve.py tests/test_builtin_data.py -q`
Expected: the new tests fail with "unknown key `settings`" / "unknown key `device`" messages where the valid cases
should pass, `KeyError: 'device'` in the builtin test, and missing assertions elsewhere.

- [ ] **Step 3: Implement in `validate.py`**

- `TOP_KEYS` gains `"device"` and `"settings"` (so `PROFILE_TOP_KEYS` has them too). `ENTRY_KEYS["systems"]` gains
  `"settings"`; `ENTRY_KEYS["apps"]` gains `"settings"`; `ENTRY_KEYS["cores"]` gains `"settings"` (Task 4 adds
  `raw`, `data_folder`, `options`).
- `validate_layer(..., settings=None)` resolves `settings = load_settings() if settings is None else settings` and
  passes it down through `_check_layer`, `_check_entries` and `_check_profiles` (add a keyword parameter to each).
- `_check_settings(value, path, problems, settings, *, device: bool, override: bool) -> None`:
  - `device=True`: `value` is a map of `leaf → value`; each leaf must be `f"device.{leaf}"` in `settings` (hint
    among the device-wide leaves); check the value with `Setting.check`, problem `f"{path}.{leaf}: {msg}"`.
  - `device=False`: `value` is a map of `group → map of leaf → value`; a non-map at either level is
    `f"{p}: expected a map"` and that group is skipped; unknown group hinted among the non-device groups; unknown
    leaf hinted among that group's leaves; `override=True` and group `"device"` gives the exact message in the test
    and skips the group.
- `_check_layer` dispatches `"device"` and `"settings"`; `_check_entries` dispatches an entry's `"settings"` key
  with `override=True`.
- `validate_resolved(values, where, settings=None)`: for each setting, its config path is `("device", leaf)` or
  `("settings", group, leaf)`; a missing value adds
  `f"the built-in data gives no value for {'.'.join(path)}; every setting needs a default (docs/topics/settings.md#adding-a-setting)"`.
- `defaults.yaml` gains the scheme after `updates:` (keep the comment at the file's top); `tests/test_resolve.py`'s
  `BUILTIN.defaults` gains the same two blocks.
- `builtin.py`: `Builtin` gains `settings`; `load_builtin(data=None)` reads the three files from `data` or the
  package (`_read(name, data)`), loads settings with `load_settings(data / "settings.json" if data else None)`, and
  passes `settings=` to both `validate_layer` calls. `user.py`: `load_user(path, system_ids, *, settings=None)`
  passes it on. `resolve.py`: `validate_resolved(merged.values, ..., settings=builtin.settings)`. `common.py`:
  `load_user(ctx.workspace.config_path, system_ids(builtin), settings=builtin.settings)`.

- [ ] **Step 4: Edit `docs/topics/configuration.md`** Validation, the "Settings" bullet: it already states the rule;
      append the exact refusal wording for `device` under an override ("device applies to the whole handheld, so it
      has no per-app, per-core or per-system value") and add one bullet: "**Every setting has a value** once the
      tiers merge; a setting with no built-in default is an error naming it."

- [ ] **Step 5: Run the suite**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: B + 13 passed (Task 1's 5 plus 8 here), 1 skipped, on both.

- [ ] **Step 6: Commit** (the files above and the task file by name)

```
the default scheme in defaults.yaml; validate device, settings and the per-app, per-core and per-system overrides at every tier; every setting has a value
```

---

### Task 3: The mapping's schema and `check_mapping`

**Files:**
- Modify: `src/reap/appdata.py` (`Reviewed`, `Mapping`, `load_mapping`; new `Route`, `FirstRun`, `Chords`,
  `DeviceKey`, `Binds`, `Refusal`, `find_key`, `own_files`, `raw_files`, `data_folder_moves`, `check_mapping`, `Apps`)
- Modify: `tests/test_appdata.py` (`test_uses_lists_file_routes_only` gains `encoder: text` on its second route;
  `test_a_one_key_path_may_be_a_string` (line 561) and `test_save_reviewed_keeps_comments_and_other_lines` (line
  588) gain `encoder: keycode` on their file routes; `KEYS` gains `Key(CFG, ("input_save_state_btn",), "button")`;
  `test_every_shipped_stored_scan_and_mapping_loads` also checks each mapping)
- Modify: `tests/test_scan_cli.py:100,116` (`encoder: keycode` added to the two `{route: file, file: app.cfg, key: [turbo]}`
  lines, nothing else in the file)
- Modify: `docs/topics/scanning.md` ("`<app>.yaml`: the mapping" only)

**Interfaces:**
- Consumes: Task 1's vocabularies, `Setting`, `load_settings`, `text`.
- Produces, in `reap.appdata`:
  - `@dataclass(frozen=True) class Route: route: str; file: str | None = None; key: tuple[str, ...] | None = None; encoder: str | None = None; values: tuple[tuple[str, str], ...] | None = None; where: str | None = None; start: str | None = None; intent: str | None = None; actions: tuple[str, ...] = (); check: str | None = None`
    with `__post_init__` shape rules: `route` in `ROUTES`; `file` needs `file`, `key`, `encoder` and takes no `where`,
    `start`, `intent`, `actions`, `check`; `by_hand` needs `where` and takes only `values` besides; `import` needs
    `file` and exactly one of `start == "tap"` or `intent` (in YAML: `start: tap`, or `intent: <action>`, two
    top-level fields of the route); `automation` needs a non-empty `actions`; `encoder` in
    `ENCODERS`; `key` through `_path`.
  - `FirstRun(asks: str, checked_on: str)` (`asks` in `FIRST_RUN`), `Chords(takes: bool, checked_on: str)`,
    `DeviceKey(key: tuple[str, ...], encoder: str)`, `Binds(file: str, encoder: str, slots: dict[str, tuple[str, ...]], device: DeviceKey | None = None)`
    (every slot in `SLOTS`, at least one), `Refusal(named: str, why: str)`. The loader checks that each
    `data_folder.refuse` entry is a map with exactly the keys `named` and `why` before building one, and raises
    "each refusal has named and why" otherwise (a missing field would be a `TypeError` from the dataclass).
  - `Mapping(app, reviewed, settings: dict[str, Route], first_run: FirstRun | None = None, chords: Chords | None = None, binds: Binds | None = None, refusals: tuple[Refusal, ...] = ())`;
    `uses()` returns the `(file, key)` pairs of every `file` route, every bind slot and the device key.
  - `load_mapping(apps_dir, app) -> Mapping | None`: unchanged signature; parses the new blocks; every shape error
    is `ConfigError(f"{path}: <block>: <reason>")`; the existing "a file route needs file and key" message stays
    for a `file` route missing them.
  - `find_key(facts: Facts, file: str, key: tuple[str, ...]) -> Key | None`: exact match, or a list key whose
    `{n}` part matches digits in the given part.
  - `own_files(facts) -> dict[str, Place]` (file places with `keys_from == "own"`); `raw_files(facts)` (those with
    no `scope`); `data_folder_moves(facts) -> bool` (a `data` place with a mover whose `by != "launcher"`).
  - `check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[str, Setting]) -> None`: raises one
    `ConfigError` headed `f"{mapping.app}.yaml:"` listing every problem, two spaces in, as `_Problems` prints.
  - `class Apps(apps_dir: Path | None = None, settings: dict[str, Setting] | None = None)` with `stored(app)`,
    `mapping(app)` (loaded once each; `mapping` runs `check_mapping` and raises its `ConfigError`), and
    `core(core) -> None` (no core has a stored scan yet).

`check_mapping`'s rules, each one problem line:
- `stored is None`: `"no stored scan to check the mapping against"` and stop.
- a setting name not in `settings`: `` f"settings.{name}: not a setting" `` with the closest hint; a device-wide
  setting: `` f"settings.{name}: a device setting takes no route" ``.
- a `file` route: `file` not in `own_files`: `` f"settings.{name}: {file} isn't a file place with its own keys" ``;
  `find_key` None: `` f"settings.{name}: {file} has no key {'/'.join(key)}" `` with the closest key hint; an enum
  setting with no `values`: `` "an enum setting's file route needs values" ``; a file route for an enum whose
  `values` lack one of the setting's values: `` f"values: missing {…}" `` (sorted, comma-joined).
- `values` on any route: a `path` or `absolute_path` setting with `values`:
  `` "only an enum or button setting takes values" ``; otherwise every key must be one of the setting's values
  (`BUTTONS + ("none",)` for a button; the enum's values), else `` f"values: unknown {…}" ``.
- `binds`: `file` as above; every slot's key path and the device key through `find_key` (`` f"binds.{slot}: …" ``,
  `"binds.device: …"`).
- `refusals` when `not data_folder_moves(stored.facts)`: `"data_folder: this app's data folder can't move"`.

- [ ] **Step 1: Write the failing tests** in `tests/test_appdata.py` (reuse the file's `FACTS`, `PLACES`, `CFG`
      fixtures; a module-level `SETTINGS = load_settings()`; the import line gains `re` and the new names:
      `FirstRun`, `Chords`, `DeviceKey`, `Binds`, `Refusal`, `Apps`, `check_mapping`, `find_key`, `Source`,
      `StoredScan`, `save_stored`, `ListRule` as needed)

```python
def write(tmp_path, body):
    (tmp_path / "retroarch.yaml").write_text("reviewed: {release: v1.22.2, commit: abc, version: '1.22.2'}\n" + body, encoding="utf-8")
    return load_mapping(tmp_path, "retroarch")

def test_a_mapping_carries_first_run_chords_binds_and_refusals(tmp_path):
    mapping = write(tmp_path,
        "first_run: {asks: pick, checked_on: '1.22.2'}\n"
        "chords: {takes: true, checked_on: '1.22.2'}\n"
        "binds: {file: retroarch.cfg, encoder: keycode, slots: {south: [input_player1_b_btn], left_stick_up: [input_player1_l_y_minus_axis]},\n"
        "        device: {key: [input_device_p1], encoder: device_name}}\n"
        "data_folder: {refuse: [{named: PSP, why: because}]}\n"
        "settings:\n"
        "  hotkeys.menu: {route: file, file: retroarch.cfg, key: input_menu_toggle_btn, encoder: keycode}\n"
        "  controls.layout: {route: file, file: retroarch.cfg, key: [menu_swap_ok_cancel_buttons], encoder: text, values: {xbox: 'false', nintendo: 'true'}}\n"
        "  hotkeys.exit: {route: by_hand, where: 'Settings > Input > Hotkeys', values: {none: unbound}}\n"
        "  hotkeys.show_fps: {route: import, file: backup.json, start: tap}\n"
        "  hotkeys.save_state: {route: automation, actions: ['input keyevent 82'], check: Saved}\n")
    assert mapping.first_run == FirstRun("pick", "1.22.2") and mapping.chords == Chords(True, "1.22.2")
    assert mapping.binds.slots == {"south": ("input_player1_b_btn",), "left_stick_up": ("input_player1_l_y_minus_axis",)}
    assert mapping.binds.device == DeviceKey(("input_device_p1",), "device_name")
    assert mapping.refusals == (Refusal("PSP", "because"),)
    assert mapping.settings["controls.layout"].values == (("xbox", "false"), ("nintendo", "true"))
    assert mapping.settings["hotkeys.show_fps"].start == "tap" and mapping.settings["hotkeys.save_state"].actions == ("input keyevent 82",)
    assert mapping.uses() == {("retroarch.cfg", ("input_menu_toggle_btn",)), ("retroarch.cfg", ("menu_swap_ok_cancel_buttons",)),
                              ("retroarch.cfg", ("input_player1_b_btn",)), ("retroarch.cfg", ("input_player1_l_y_minus_axis",)),
                              ("retroarch.cfg", ("input_device_p1",))}

@pytest.mark.parametrize("body, message", [
    ("settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: a}\n", "settings.hotkeys.menu: a file route needs file, key and encoder"),
    ("settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: a, encoder: magic}\n", "encoder must be one of text, keycode, device_name"),
    ("settings:\n  hotkeys.menu: {route: by_hand}\n", "settings.hotkeys.menu: a by_hand route needs where"),
    ("settings:\n  hotkeys.menu: {route: import, file: f, start: tap, intent: x}\n", "an import route starts with tap or with one intent"),
    ("settings:\n  hotkeys.menu: {route: automation, actions: []}\n", "an automation route needs actions"),
    ("settings:\n  hotkeys.menu: {route: wire}\n", "route must be one of file, import, automation, by_hand"),
    ("first_run: {asks: maybe, checked_on: '1'}\n", "first_run: asks must be one of nothing, tap, pick"),
    ("chords: {takes: yes please, checked_on: '1'}\n", "chords: takes is true or false"),
    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {c_stick_up: [a]}}\n", "binds: slot must be one of north, south, "),
    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {}}\n", "binds: slots lists at least one slot"),
    ("data_folder: {refuse: [{named: PSP}]}\n", "data_folder: each refusal has named and why"),
])
def test_a_malformed_mapping_block_is_refused_with_its_reason(tmp_path, body, message):
    with pytest.raises(ConfigError, match=re.escape(message)):
        write(tmp_path, body)

def test_check_mapping_against_the_stored_scan(tmp_path):
    stored = StoredScan("retroarch", Source("r", "v1", "abc"), FACTS)   # KEYS gains input_save_state_btn (Files above)
    good = write(tmp_path, "settings:\n  hotkeys.save_state: {route: file, file: retroarch.cfg, key: [input_save_state_btn], encoder: keycode}\n")
    check_mapping(good, stored, SETTINGS)
    bad = write(tmp_path,
        "binds: {file: retroarch.cfg, encoder: keycode, slots: {south: [input_player1_z_btn]}}\n"
        "data_folder: {refuse: [{named: PSP, why: w}]}\n"
        "settings:\n"
        "  hotkeys.menux: {route: by_hand, where: w}\n"
        "  device.storage: {route: by_hand, where: w}\n"
        "  hotkeys.menu: {route: file, file: nope.cfg, key: [a], encoder: keycode}\n"
        "  hotkeys.exit: {route: file, file: retroarch.cfg, key: [video_smoothe], encoder: keycode}\n"
        "  controls.layout: {route: file, file: retroarch.cfg, key: [video_smooth], encoder: text, values: {xbox: '0', snes: '1'}}\n"
        "  folders.roms: {route: by_hand, where: w, values: {ROMs: x}}\n")
    with pytest.raises(ConfigError) as info:
        check_mapping(bad, stored, SETTINGS)
    message = str(info.value)
    assert message.startswith("retroarch.yaml:\n  ")
    assert "settings.hotkeys.menux: not a setting (did you mean `hotkeys.menu`?)" in message
    assert "settings.device.storage: a device setting takes no route" in message
    assert "settings.hotkeys.menu: nope.cfg isn't a file place with its own keys" in message
    assert "settings.hotkeys.exit: retroarch.cfg has no key video_smoothe (did you mean `video_smooth`?)" in message
    assert "settings.controls.layout: values: missing nintendo" in message and "values: unknown snes" in message
    assert "settings.folders.roms: only an enum or button setting takes values" in message
    assert "binds.south: retroarch.cfg has no key input_player1_z_btn" in message
    assert "data_folder: this app's data folder can't move" in message
    with pytest.raises(ConfigError, match="no stored scan to check the mapping against"):
        check_mapping(good, None, SETTINGS)

def test_find_key_matches_a_list_key_by_number():
    facts = Facts(FACTS.build, "1", {"config.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "config.ini"),))}, None,
                  (Key("config.ini", ("General", "ISOPath{n}"), "path", list_=ListRule(0, ("General", "ISOPaths"))),))
    assert find_key(facts, "config.ini", ("General", "ISOPath3")).key == ("General", "ISOPath{n}")
    assert find_key(facts, "config.ini", ("General", "ISOPathX")) is None
    assert find_key(facts, "config.ini", ("General",)) is None

def test_apps_loads_each_app_once_and_checks_its_mapping(tmp_path):
    save_stored(tmp_path, StoredScan("retroarch", Source("r", "v1", "abc"), FACTS))
    write(tmp_path, "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: [nope], encoder: keycode}\n")
    apps = Apps(tmp_path, SETTINGS)
    assert apps.stored("retroarch") is apps.stored("retroarch")
    assert apps.stored("ghost") is None and apps.mapping("ghost") is None and apps.core("snes9x") is None
    with pytest.raises(ConfigError, match="retroarch.cfg has no key nope"):
        apps.mapping("retroarch")
```

Also extend `test_every_shipped_stored_scan_and_mapping_loads`: after `load_mapping(...)`, call
`check_mapping(load_mapping(apps_dir, app), load_stored(apps_dir, app), load_settings())`, and assert
`Apps().mapping(app).uses() == set()` for each of the five (they have no routes yet).

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/test_appdata.py tests/test_scan_cli.py -q`
Expected: one collection error for `test_appdata.py` (the new names don't exist yet). Once `Route` requires an
encoder, four existing tests fail until their mapping lines gain one: the two in `test_appdata.py` and the two in
`test_scan_cli.py` named in Files. Edit those lines and nothing else in those tests.

- [ ] **Step 3: Implement the dataclasses, `load_mapping`'s parsing, `find_key`, the three `Facts` helpers,
      `check_mapping` and `Apps` in `src/reap/appdata.py`**

`load_mapping` reads `first_run`, `chords`, `binds`, `data_folder.refuse` and each route; a `ValueError` or
`TypeError` from a dataclass becomes `ConfigError(f"{path}: {block}: {exc}")`, with the exact strings the
parametrised test expects raised from the dataclasses' `__post_init__` (`Route`: "a file route needs file, key and
encoder", "a by_hand route needs where", "an import route starts with tap or with one intent", "an automation route
needs actions"; `Binds`: "slots lists at least one slot"; `Chords`: "takes is true or false"); the refusal message comes from the loader's own check of each
entry's keys (Interfaces). `values` keys and values pass through `text`. `check_mapping` collects into a local
list and raises once, using `difflib.get_close_matches` (cutoff 0.6, as `validate.py`'s `_hint`) for the two
hints. `Apps` memoises per name in two dicts; `mapping()` loads the stored scan through `stored()` first.

- [ ] **Step 4: Edit `docs/topics/scanning.md` "`<app>.yaml`: the mapping"**: keep its first paragraph's
      intent, then the design view's field table (`reviewed`, `first_run`, `chords`, `binds`, `data_folder.refuse`,
      `settings.<name>` and the four routes, with `import` and `automation` marked provisional until the gate), the
      three vocabulary lists (slots, routes, encoders, with "grown by phase 3, one name per form"), the sentence
      that `uses()` covers file routes, bind slots and the device key, and the sentence that scoped files take no
      line. Keep "A mapping line is written only when the match is certain …" and the closing paragraph about
      apps with no public source. Do not touch "The app scan" or "Keeping up with releases".

- [ ] **Step 5: Run the suite**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: B + 13 + 15 = B + 28 passed (one test with 11 parameters counts as 11), 1 skipped, on both.

- [ ] **Step 6: Commit** (`src/reap/appdata.py tests/test_appdata.py docs/topics/scanning.md` and the task file)

```
the mapping's schema: routes, binds, first_run, chords, refusals; check_mapping against the stored scan; Apps lookup
```

---

### Task 4: Raw keys, core options and `data_folder`, and `(secret)` in `config show`

**Files:**
- Modify: `src/reap/appdata.py` (new `check_raw_value`)
- Modify: `src/reap/config/validate.py` (`ENTRY_KEYS`; new `_check_raw`, `_check_options`, `_check_data_folder`;
  `validate_layer` gains `apps`)
- Modify: `src/reap/config/builtin.py` (`Builtin.apps`), `src/reap/config/user.py`, `src/reap/commands/common.py`,
  `src/reap/commands/config_show.py`, `src/reap/config/show.py`
- Create: `src/reap/config/settings.py` (`secret_paths` now; Task 5 adds `effective`)
- Modify: `src/reap/data/apps/ppsspp.yaml` (one line: the `data_folder` refusal)
- Modify: `tests/test_validate.py`, `tests/test_config_show.py`, `tests/test_appdata.py`
- Modify: `docs/topics/configuration.md` (Validation: "An app's own keys", "Paths on the device"),
  `docs/topics/settings.md` ("An app's own keys": the core-options clause)

**Interfaces:**
- Consumes: Task 3's `Apps`, `find_key`, `raw_files`, `data_folder_moves`, `Mapping.refusals`; Task 1's `text`.
- Produces:
  - `reap.appdata.check_raw_value(key: Key, value: Any) -> str | None`: `bool` needs a YAML bool ("expected true
    or false"); `int` a whole number, not a bool ("expected a whole number"); `float` a number ("expected a
    number"); `enum` with `values` needs `text(value)` among them ("expected one of …"); `hex` text matching
    `^(0x)?[0-9A-Fa-f]+$` ("expected hexadecimal digits"); any other type a scalar ("expected text").
  - `Builtin(..., apps: Apps = field(default_factory=Apps))`; `load_builtin(data)` builds `Apps(data / "apps", settings)`
    when `data` is given.
  - `validate_layer(..., settings=None, apps: Apps | None = None)` (None: the shipped `Apps()`); `load_user(path, system_ids, *, settings=None, apps=None)`;
    `common.load_configs` passes both.
  - `reap.config.settings.secret_paths(values: dict, apps: Apps) -> set[tuple[str, ...]]`: the leaf paths under
    `apps.<app>.raw.<file>…` whose stored key is `secret`.
  - `reap.config.show.render(resolved, secret: set[tuple[str, ...]] = frozenset()) -> str`: a secret path's value
    column reads `(secret)`.
  - Rules, as problems: `apps.<app>.raw` on an app with no stored scan: `` f"{here}.raw: `{app}` has no stored scan, so it takes no raw keys" ``;
    a file not in `raw_files`: unknown key hinted among them; a leaf at a path with no key: unknown key hinted
    among that file's keys that share the path's prefix (their next part); a scalar where a section is expected
    (`find_key` None, but some key extends the path): `` f"{p}: `{part}` is a section, not a key" ``; a map where a
    key is: `` f"{p}: `{part}` is a key, not a section" ``; a value failing `check_raw_value`: `` f"{p}: {msg}" ``.
    `cores.<core>.options`: a map, else "expected a map"; with `apps.core(core)` None:
    `` f"{here}.options: no stored scan for core `{core}` yet; core scans come with phase 3, so cores take no options yet" ``.
    `apps.<app>.data_folder`: non-empty text else "expected text"; no stored scan: `` f"{here}.data_folder: `{app}` has no stored scan" ``;
    `not data_folder_moves`: `` f"{here}.data_folder: `{app}` decides where its data goes, so it can't be set" ``;
    a refusal whose `named` equals the last segment (trailing `/` stripped): `` f"{here}.data_folder: {why}" ``.

- [ ] **Step 1: Write the failing tests**

In `tests/test_appdata.py`:

```python
def test_check_raw_value_by_type():
    k = lambda t, **kw: Key(CFG, ("x",), t, **kw)
    assert check_raw_value(k("bool"), True) is None and check_raw_value(k("bool"), "true") == "expected true or false"
    assert check_raw_value(k("int"), 3) is None and check_raw_value(k("int"), True) == "expected a whole number"
    assert check_raw_value(k("float"), 1) is None and check_raw_value(k("float"), "1.5") == "expected a number"
    assert check_raw_value(k("enum", values=(("true", None), ("false", None))), True) is None
    assert check_raw_value(k("enum", values=(("0", "A"), ("3", "B"))), 3) is None
    assert check_raw_value(k("enum", values=(("0", "A"), ("3", "B"))), 2) == "expected one of 0, 3, not 2"
    assert check_raw_value(k("hex"), "0x1F") is None and check_raw_value(k("hex"), "zz") == "expected hexadecimal digits"
    assert check_raw_value(k("string"), 7) is None and check_raw_value(k("path"), ["a"]) == "expected text"
    assert check_raw_value(k("binding"), "10-96") is None
```

In `tests/test_validate.py` (imports: the appdata names it builds with, and `from tests.test_appdata import FACTS`,
the suite's first cross-test import, which works because `tests/` is a package; an `apps` fixture: `save_stored`
a `StoredScan` over `FACTS` as `retroarch`, plus a second app `ppsspp` whose facts hold an `ini` file `ppsspp.ini` with keys
`("General", "FirstRun")` bool and `("Recent", "FileName{n}")` string list, a `data` place with a `picker` mover,
and a mapping `data_folder: {refuse: [{named: PSP, why: "PPSSPP treats a folder named PSP as the PSP folder itself"}]}`;
then `Apps(tmp_path, load_settings())`; `problems(data, apps=apps)` passes it through):

```python
def test_raw_keys_are_checked_against_the_stored_scan(apps):
    validate_layer({"apps": {"retroarch": {"raw": {"retroarch.cfg": {"video_smooth": False}}},
                             "ppsspp": {"raw": {"ppsspp.ini": {"General": {"FirstRun": False}, "Recent": {"FileName2": "x"}}}}}},
                   "config.yaml", user=True, system_ids=IDS, apps=apps)
    message = problems({"apps": {
        "retroarch": {"raw": {"retroarch.cfh": {"a": 1}, "retroarch.cfg": {"video_smoothe": True, "video_smooth": {"x": 1}}}},
        "ppsspp": {"raw": {"ppsspp.ini": {"General": 5, "General ": {"FirstRun": "no"}}}},
        "moonlight": {"pack_id": "com.limelight", "raw": {"a.ini": {"b": 1}}}}}, apps=apps)
    assert "apps.retroarch.raw: unknown key `retroarch.cfh` (did you mean `retroarch.cfg`?)" in message
    assert "apps.retroarch.raw.retroarch.cfg: unknown key `video_smoothe` (did you mean `video_smooth`?)" in message
    assert "apps.retroarch.raw.retroarch.cfg: `video_smooth` is a key, not a section" in message
    assert "apps.ppsspp.raw.ppsspp.ini: `General` is a section, not a key" in message
    assert "apps.ppsspp.raw.ppsspp.ini: unknown key `General ` (did you mean `General`?)" in message
    assert "apps.moonlight.raw: `moonlight` has no stored scan, so it takes no raw keys" in message

def test_raw_values_are_checked_by_the_keys_type(apps):
    message = problems({"apps": {"retroarch": {"raw": {"retroarch.cfg": {"video_smooth": "yes"}}}}}, apps=apps)
    assert "apps.retroarch.raw.retroarch.cfg.video_smooth: expected true or false" in message

def test_a_scoped_file_takes_no_raw_keys(apps):
    # FACTS' gamelist.xml has its own keys but scope: system, so only the scope rule can refuse it
    message = problems({"apps": {"retroarch": {"raw": {"gamelist.xml": {"alternativeEmulator": {"label": "x"}}}}}}, apps=apps)
    assert "apps.retroarch.raw: unknown key `gamelist.xml`" in message

def test_the_shipped_ppsspp_mapping_refuses_a_psp_folder():
    message = problems({"apps": {"ppsspp": {"data_folder": "Emulators/PSP"}}})   # the shipped Apps()
    assert "apps.ppsspp.data_folder: PPSSPP treats a folder named PSP as the PSP folder itself" in message

def test_core_options_wait_for_core_scans(apps):
    message = problems({"cores": {"snes9x": {"options": {"snes9x_overclock": "100%"}}}}, apps=apps)
    assert "cores.snes9x.options: no stored scan for core `snes9x` yet; core scans come with phase 3, so cores take no options yet" in message
    assert "cores.snes9x.options: expected a map" in problems({"cores": {"snes9x": {"options": "x"}}}, apps=apps)

def test_data_folder_only_where_the_app_lets_it_move(apps):
    validate_layer({"apps": {"ppsspp": {"data_folder": "Emulators/PSPGames"}}}, "config.yaml", user=True, system_ids=IDS, apps=apps)
    message = problems({"apps": {"retroarch": {"data_folder": "Emulators/RetroArch"}, "ppsspp": {"data_folder": 3},
                                 "moonlight": {"pack_id": "com.limelight", "data_folder": "x"}}}, apps=apps)
    assert "apps.retroarch.data_folder: `retroarch` decides where its data goes, so it can't be set" in message
    assert "apps.ppsspp.data_folder: expected text" in message
    assert "apps.moonlight.data_folder: `moonlight` has no stored scan" in message
    for folder in ("Emulators/PSP", "Emulators/PSP/", "/storage/emulated/0/PSP"):
        assert "apps.ppsspp.data_folder: PPSSPP treats a folder named PSP as the PSP folder itself" in problems(
            {"apps": {"ppsspp": {"data_folder": folder}}}, apps=apps)
```

In `tests/test_config_show.py`:

```python
def test_a_secret_raw_key_is_not_printed():
    resolved = Resolved(values={"apps": {"retroarch": {"raw": {"retroarch.cfg": {"cheevos_password": "hunter2", "video_smooth": True}}}}},
                        sources={}, family=None, layers=())
    out = render(resolved, secret={("apps", "retroarch", "raw", "retroarch.cfg", "cheevos_password")})
    assert "hunter2" not in out and "(secret)" in out and "video_smooth" in out

def test_config_show_masks_the_shipped_secret_keys(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "apps:\n  retroarch: {raw: {retroarch.cfg: {cheevos_password: hunter2, cheevos_enable: true}}}\n", encoding="utf-8")
    out = io.StringIO()
    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out) == 0
    lines = out.getvalue()
    assert "hunter2" not in lines and "(secret)" in lines and "cheevos_enable" in lines
```

(`cheevos_password` is secret and `cheevos_enable` a `bool` in RetroArch's shipped scan; the pre-flight confirms
both names with `grep` on `retroarch.scan.json` before Task 1.)

- [ ] **Step 2: Run them to verify they fail**

Run each file on its own: `uv run pytest tests/test_appdata.py -q`, then `tests/test_validate.py`, then
`tests/test_config_show.py`.
Expected: one collection error in `test_appdata.py` (`check_raw_value`); "unknown key `raw`" / "unknown key
`options`" / "unknown key `data_folder`" in `test_validate.py` where valid cases should pass; `render()` rejects
`secret=` in `test_config_show.py`.

- [ ] **Step 3: Implement**

- `appdata.check_raw_value` as the Interfaces block says.
- `src/reap/data/apps/ppsspp.yaml` gains one line after `reviewed`:
  `data_folder: {refuse: [{named: PSP, why: "PPSSPP treats a folder named PSP as the PSP folder itself and moves every path beneath it up a level"}]}`
  (the fact `docs/topics/settings.md#an-apps-data-folder` states; a maintainer fact, not a route; PPSSPP's data
  place moves by picker, so `check_mapping` accepts it). `test_every_shipped_stored_scan_and_mapping_loads` asserts
  `Apps().mapping("ppsspp").refusals == (Refusal("PSP", "PPSSPP treats a folder named PSP as the PSP folder itself and moves every path beneath it up a level"),)`.
- `validate.py`: `ENTRY_KEYS["apps"] += ("raw", "data_folder")`, `ENTRY_KEYS["cores"] += ("options",)`;
  `validate_layer(..., apps=None)` resolves `apps = Apps() if apps is None else apps` and passes it down;
  `_check_entries` dispatches the three keys to `_check_raw(value, here, app, problems, apps)`,
  `_check_options(value, here, core, problems, apps)`, `_check_data_folder(value, here, app, problems, apps)`.
  `_check_raw` walks the nesting recursively with the key path so far; the hint at a level lists the next parts
  of the file's keys that share the prefix. Deciding "section, not a key" against "unknown key": a scalar at a
  prefix that some stored key extends is a section; a map at a prefix that equals a stored key is a key.
- `builtin.py`, `user.py`, `common.py`: thread `apps` as the Interfaces block says.
- `config/settings.py`: `secret_paths` walks `values["apps"]`, for each app with `raw` and a stored scan, every
  leaf path; `find_key(...)` and `.secret`.
- `show.render(resolved, secret=frozenset())`; `config_show.run` calls
  `render(resolved, secret_paths(resolved.values, builtin.apps))`.

- [ ] **Step 4: Edit `docs/topics/configuration.md`** Validation: in "An app's own keys", add that a raw key names a
      file with its own keys and no per-core, per-folder, per-game or per-system scope, nests the key path under
      the file, matches a list key by its number, and is checked by type; add the core-options sentence ("A core
      with no stored scan takes no options; none has one yet"). In "Paths on the device", the `data_folder`
      bullet gains "and the mapping may refuse a folder name the app treats specially, with the reason". In
      `docs/topics/settings.md` "An app's own keys", the "Checked against the stored scan" bullet gains: "A core with
      no stored scan takes no options; none has one yet."

- [ ] **Step 5: Run the suite**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: B + 28 + 9 = B + 37 passed, 1 skipped, on both.

- [ ] **Step 6: Commit** (the files above and the task file)

```
raw keys, core options and data_folder checked against the stored scans; (secret) in config show
```

---

### Task 5: `effective()`, the structural test, and the docs that describe the whole

**Files:**
- Modify: `src/reap/config/settings.py` (`effective`)
- Create: `tests/test_adding_a_setting.py`
- Modify: `tests/test_resolve.py` (one `effective` test)
- Modify: `docs/topics/settings.md` ("Adding a setting"), `docs/architecture.md` (Modules table), `docs/spec.md`
  (Status paragraph)

**Interfaces:**
- Consumes: everything above; `load_builtin(data=…)`.
- Produces: `effective(values: dict, settings: dict[str, Setting], *, app: str | None = None, core: str | None = None, system: str | None = None) -> dict[str, tuple[Any, str]]`:
  for every setting that isn't device-wide, `(value, where)` with `where` the most specific of
  `f"systems.{system}.settings"`, `f"cores.{core}.settings"`, `f"apps.{app}.settings"`, `"settings"` that holds a
  value; a setting with no value anywhere is left out.

- [ ] **Step 1: Write the failing tests**

In `tests/test_resolve.py`:

```python
def test_effective_settings_go_system_core_app_then_shared():
    values = {"settings": {"controls": {"layout": "xbox"}, "hotkeys": {"menu": "west", "exit": "start"}},
              "apps": {"retroarch": {"settings": {"controls": {"layout": "nintendo"}, "hotkeys": {"exit": "none"}}}},
              "cores": {"snes9x": {"settings": {"hotkeys": {"menu": "north"}}}},
              "systems": {"nintendo_snes": {"settings": {"controls": {"layout": "xbox"}}}}}
    got = effective(values, load_settings(), app="retroarch", core="snes9x", system="nintendo_snes")
    assert got["controls.layout"] == ("xbox", "systems.nintendo_snes.settings")
    assert got["hotkeys.menu"] == ("north", "cores.snes9x.settings")
    assert got["hotkeys.exit"] == ("none", "apps.retroarch.settings")
    assert "folders.roms" not in got  # no value anywhere: left out
    assert "device.storage" not in got
    assert effective(values, load_settings(), app="ppsspp")["controls.layout"] == ("xbox", "settings")
```

`tests/test_adding_a_setting.py` (the structural check `docs/topics/settings.md#adding-a-setting` promises; the
module docstring says that "planned and written" join when the settings step exists). Imports: `json`, `shutil`,
`yaml`, `pytest`, `Path`; from `reap.appdata`: `Alternative`, `Build`, `Facts`, `Key`, `Place`, `Source`,
`StoredScan`, `data_dir`, `save_stored`; `load_builtin`, `system_ids` from `reap.config.builtin`; `load_user`;
`resolve`; `effective` from `reap.config.settings`; `render`; `DeviceFacts`; `ConfigError`.

```python
FACTS_THOR = DeviceFacts(connection_id="T1", serial="SERIAL1", manufacturer="AYN", model="TestThor", codename="thor",
                         soc_model="SM8550", abis=("arm64-v8a",), sdk=34, gles_major=3)

def data_with_a_made_up_setting(tmp_path) -> Path:
    data = tmp_path / "data"; (data / "apps").mkdir(parents=True)
    shipped = data_dir()
    shutil.copy(shipped / "profiles.yaml", data / "profiles.yaml")
    settings = json.loads((shipped / "settings.json").read_text())
    settings["display.scale"] = {"type": "enum", "values": ["1", "2"]}
    (data / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    defaults = yaml.safe_load((shipped / "defaults.yaml").read_text())
    defaults["settings"]["display"] = {"scale": "1"}
    defaults["apps"]["fakeapp"] = {"pack_id": "org.example.fakeapp", "install": False, "hold": False}
    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
    facts = Facts(Build("org.example.fakeapp", None, 34), "1.0",
                  {"fake.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "fake.ini"),))},
                  None, (Key("fake.ini", ("Video", "Scale"), "int"),))
    save_stored(data / "apps", StoredScan("fakeapp", Source("r", "v1", "c"), facts))
    (data / "apps" / "fakeapp.yaml").write_text(
        "reviewed: {release: v1, commit: c, version: '1.0'}\n"
        "settings:\n  display.scale: {route: file, file: fake.ini, key: [Video, Scale], encoder: text, values: {'1': '1', '2': '2'}}\n")
    return data

def test_a_made_up_setting_is_validated_shown_and_resolved_without_code(tmp_path):
    data = data_with_a_made_up_setting(tmp_path)
    builtin = load_builtin(data=data)
    assert builtin.settings["display.scale"].values == ("1", "2")
    assert builtin.apps.mapping("fakeapp").uses() == {("fake.ini", ("Video", "Scale"))}
    config = tmp_path / "config.yaml"
    config.write_text("settings: {display: {scale: '2'}}\napps: {fakeapp: {settings: {display: {scale: '3'}}}}\n")
    with pytest.raises(ConfigError, match=r"apps.fakeapp.settings.display.scale: expected one of 1, 2, not '3'"):
        load_user(config, system_ids(builtin), settings=builtin.settings, apps=builtin.apps)
    config.write_text("settings: {display: {scale: '2'}}\n")
    user = load_user(config, system_ids(builtin), settings=builtin.settings, apps=builtin.apps)
    resolved = resolve(builtin, user, FACTS_THOR)     # a DeviceFacts as tests/test_resolve.py's thor()
    assert effective(resolved.values, builtin.settings, app="fakeapp")["display.scale"] == ("2", "settings")
    line = [l for l in render(resolved).splitlines() if l.startswith("settings.display.scale")][0]
    assert line.split() == ["settings.display.scale", "2", "config.yaml", "top", "level"]

def test_a_setting_without_a_default_fails_for_every_device(tmp_path):
    data = data_with_a_made_up_setting(tmp_path)
    defaults = yaml.safe_load((data / "defaults.yaml").read_text()); del defaults["settings"]["display"]
    (data / "defaults.yaml").write_text(yaml.safe_dump(defaults))
    builtin = load_builtin(data=data)
    with pytest.raises(ConfigError, match="gives no value for settings.display.scale"):
        resolve(builtin, {}, FACTS_THOR)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/test_resolve.py tests/test_adding_a_setting.py -q`
Expected: `cannot import name 'effective'`.

- [ ] **Step 3: Implement `effective` in `src/reap/config/settings.py`**, iterating `settings.values()` and the four
      sources from most to least specific, reading `source.get(group, {}).get(leaf)` with `isinstance(..., dict)`
      guards.

- [ ] **Step 4: Docs**
  - `docs/topics/settings.md` "Adding a setting": the last paragraph says the test checks that the setting is
    validated, resolved for an app and shown by `reap config show`, and that the settings step (feature 14) adds
    "planned and written" to the same test when it is built.
  - `docs/architecture.md` Modules table: the `appdata.py` row adds "the settings list (`Setting`,
    `load_settings`), the mapping's schema (`Route`, `Binds`, …, `check_mapping`) and `Apps`, the memoised lookup";
    a new row `config/settings.py`: "`effective`, the overrides' precedence with where each value came from;
    `secret_paths` for `config show`" linking `settings.md#overrides-for-one-app-core-or-system`. The layer table
    is unchanged (`tests/test_architecture.py` passes without edits). "Where revision 2 plugs in"'s unit table row
    for `reap.appdata` already lists `data/settings.json`; leave it.
  - `docs/spec.md` Status paragraph: after "stored scans are built.", insert "Of feature 12, declaring settings is
    built: `settings.json`, the default scheme, validation of settings, overrides, raw keys and `data_folder`, and
    `reap config show`; the mapping has its schema and no routes yet." and keep "Features 12 and 14 … not built
    yet" as "The settings step (feature 14), the rest of 13 …". Update the date.

- [ ] **Step 5: Run the suite, both Pythons, and the docs-terms test**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: B + 37 + 3 = B + 40 passed, 1 skipped, on both; `tests/test_docs_terms.py` and `tests/test_architecture.py` pass.

- [ ] **Step 6: Commit** (the files above and the task file)

```
effective(): system > core > app > settings; the made-up-setting structural test; architecture rows and the spec's status
```

---

## Verification, end of plan

- Both suites: B + 40 passed, 1 skipped (counts are expectations, not limits: a reviewer may add a test).
- `git diff main...impl-07-settings --stat` shows nothing under `src/reap/scan/` and no `*.scan.json`.
- `uv run reap config show` against a connected device, or `tests/test_config_show.py`'s CLI test, prints the
  `device.*` and `settings.*` rows with `built-in defaults`.
- `git merge-tree --write-tree main impl-07-settings` before the merge; the merge waits on the user.

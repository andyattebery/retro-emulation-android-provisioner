# Private apps, pieces 1 and 2: an implementation plan

**For agents.** Run task by task with subagent-driven development on branch `claude/epic-albattani-31c1ee`, one writer at a
time. The design is `plans/2026-12-25-private-apps-route-design.md` (approved 2026-12-25 17:42 CST); the research behind it is
`tasks/2026-12-25-private-apps-route-research.md`. Read `CLAUDE.md`, `docs/spec.md` and `docs/architecture.md` first.

**Goal.** Piece 1: reap knows what an app's buttons start as, so a `controls.layout` line is listed only where the app
doesn't already have the layout. Piece 2: where an app keeps a copy of its private settings in a file adb can read, reap
reads it: a by-hand line the copy shows done isn't listed, and one it shows undone is listed on every run with the value
the app has.

**Pre-flighted** on a scratch copy of this branch at `44bfa94` (1 critical, 9 important, 12 minor findings, all folded in
below; `tasks/2026-12-25-private-apps-pieces-1-2.md` lists them). The scratch copy with the code applied and corrected is
`/private/tmp/claude-501/s/667160995358/scratchpad/preflight/` (2678 passed, 1 skipped, on both Pythons): an implementer may
read it and diff against it, and writes and commits in this worktree only. Baseline here: 2651 passed, 1 skipped.

**Not in this plan:** the import route and anything reap writes for an app to read (pieces 3a, 3b, 4); scripted taps (5);
DuckStation (6). No device is used.

**Git.** `git add` and `git commit` on this branch, a subject line only, no trailers; each implementer commits its own task
and adds its files by name. No merge, push, rebase or reset.

**Tests.** Both suites before a task is called done: `uv run --isolated --python 3.13 pytest -q` and
`uv run --isolated --python 3.11 pytest -q`. A test file alone runs in seconds; the whole suite takes about a minute on
each. No golden or expected-output files.

**Source caches.** `var/sources/` in this worktree is a copy of the main checkout's (not committed). `reap-scan` run from
this worktree uses it.

## What differs from the approved design, and why

Decided while reading the code as it is in `main` at `6414f19`:

1. **A copy with a plain location uses `at`,** not `in`. ARMSX2's settings file is always `<data folder>/armsx2-settings.json`,
   which `at: [{base: data, path: armsx2-settings.json}]` says, and `reap.settings.places.locate` and `Reads.document` then find
   and parse it with no new lookup code. `in` is for a copy whose folder hangs on keys reap can't read (WatermelonDS's), and
   comes with piece 3a, which is the first to need it.
2. **Piece 2 adds only the facts something reads now:** `carries` (`file`, `from`, `under`) and `written`. `read`, `replaces`,
   `only`, `without`, `in` and a key's `stored_as` come with the pieces that use them (3a, 3b, 4). No `format` number is
   bumped; the stored scans are reshaped in the same change, as before reap's first release.
3. **"Which file is this install's own" moves to piece 3a.** Its three rules need the record of what reap wrote, which
   piece 3a adds, and the case they guard, a copy that outlives its app in a ROM folder, is WatermelonDS's. ARMSX2's copy is in
   its data folder: in `Android/data` it goes when the app goes, and in a reused folder ARMSX2 adopts it itself.
4. **A by-hand layout line names every slot of the block,** not only the ones that differ, in the form every by-hand line
   has, `<setting>: <where> = <value>`. Its text then depends on what is wanted alone. With each block's `where` as its line's
   was, ARMSX2's and hakuX's texts are byte for byte the ones a device has on record, so nothing is listed again there;
   whether a line is listed at all is decided by the slots that differ from the app's defaults.
5. **A copy that shows another value makes a line repeat only for a value of yours.** The design's table lists it on every
   run whoever set the value. A built-in value would then ask on every run, and exit 2, of someone who changed that setting
   in the app on purpose, which goes against what the user has said about settings tuned on the device. So: the copy shows
   the wanted value, the line goes, whoever set it; it shows another and the value is yours (any tier of your config, or
   `apps.<app>.raw`), the line is listed until it's done; it shows another and the value is built in, the line is as it was
   before reading (not listed where the app starts with it, else once).
6. **The docs call it a settings copy,** not a copy: "copy" already means a system file reap copies, and the docs keep each
   word to one sense.

## The case set

| | |
|---|---|
| apps with a by-hand `controls.layout` line today | four: `armsx2`, `hakux`, `melonds`, `watermelonds` (`src/reap/data/apps/*.yaml`) |
| apps with a `binds` block today | four, all files reap writes: `retroarch`, `ppsspp`, `dolphin`, `flycast` |
| ARMSX2's four face keys in its stored scan | `pad.map.cross` 96, `pad.map.circle` 97, `pad.map.square` 99, `pad.map.triangle` 100, each a `button` with a label |
| hakuX's binds | private `files/controllers.json`; not in its stored scan. Its default map is in `android/app/src/main/java/com/rfandango/haku_x/data/Controllers.kt:248-294` at `a90f01ee`: nine inputs are one plain keycode (`A`, `B`, `X`, `Y`, `BLACK`, `WHITE`, `START`, `LTHUMB`, `RTHUMB`), eleven depend on the pad |
| the DS apps' binds | private `files/controller_config.json`; not in either stored scan. 25 inputs in WatermelonDS 0.8.1, 21 in melonDS 2.0.1 (`domain/model/ControllerConfiguration.kt`); defaults in `impl/input/DefaultControllerConfigurationFactory.kt`: A on `BUTTON_B`, B on `BUTTON_A`, X on `BUTTON_Y`, Y on `BUTTON_X`, the d-pad two binds each, L, R, Start, Select, Pause on `BUTTON_MODE` |
| south, east, west, north on the models | RP5 and Nova, xbox: 96, 97, 99, 100; RP5 and Nova retro, Thor both, Pocket DMG: 97, 96, 100, 99 (`src/reap/data/models/*.json`) |
| by-hand lines that name a private key today | ARMSX2's four display lines (`ARMSX2.xml`, `config.global/…`), hakuX's three, the DS apps' three each |
| copies an app keeps where adb reads | one in this plan: ARMSX2's `armsx2-settings.json` (`platforms/android/app/src/main/java/com/armsx2/config/ConfigStore.kt:604-642` at `c1bd6b2a`), holding `config.global` under `global` |
| how a step for you is listed | `Instruction(label, text, folder, repeats, has, is_default, ref)` in `src/reap/settings/wanted.py`; `SettingsStep` keeps `every` (not the app's default, or on record) and lists `repeats or recorded text differs` (`src/reap/settings/step.py:405-411`); `reap by-hand` prints `Asked(unseen=not repeats)` |

## Piece 1

### Task 1.1: docs first

Change, in this order, to say what piece 1 does once built (current facts only, no history):

- `docs/spec.md`: feature 14's How, the line on a setting reap can't write itself: add that an app's button layout is listed
  only where the app doesn't start with it. Status: nothing (still "by hand").
- `docs/topics/scanning.md`:
  - the `binds` row of the mapping's field table: `route` (`file`, the default, or `by_hand`) and `where` (with `by_hand`:
    where in the app the binds are set; no `device`); checked: every slot's key has a label;
  - the formats list under Places: `melonds_binds` (melonDS's and its forks' `controller_config.json`: a list of inputs, each
    with up to two binds; a key is the app's name for the input, `QUICK_SAVE`) and `hakux_binds` (hakuX's `controllers.json`:
    a map for each pad; a key is the input's name, `A`), both private and never written;
  - the `binding` row of the types table: the two formats' text form (below);
  - "The keys a mapping uses": a by-hand `binds` block's keys are among those it sends you to;
  - the cases under Places: the three apps' binds files.
- `docs/topics/writing.md`, Controller binds: replace "An app with no binds file reap can write has no `binds`: ES-DE, melonDS,
  WatermelonDS, ARMSX2 and hakuX" with: ES-DE has none; melonDS, WatermelonDS, ARMSX2 and hakuX keep theirs privately, so
  their block is by hand: `plan` works each slot out as for a file, and lists one line, `controls.layout: <where> = <label> on
  the <position> button, <label> <position>, …`, unless every slot is what the app starts with here (then only to undo one
  listed before). On a model with no controller facts reap can't tell what the app starts with, so the line is listed. A
  slot whose key `apps.<app>.raw` sets is left out of the line, with the note a setting beaten by a raw key gets. Update
  the example line at the top of the file (`by hand  melonds  controls.layout: …`) to the new text.
- `docs/topics/writing.md`, The other routes (`:202-206`): "a value the app starts with isn't listed" holds for a by-hand
  `binds` block too, by its slots' keys. `docs/spec.md:337` ("listed with what to do, once for each value it takes") gains
  the same. `docs/topics/scanning.md`'s starting-facts rows for the DS apps and hakuX (`:1118`, `:1125` and the two DS rows)
  say the binds file is a place now.
- `docs/architecture.md`: the `appdata/mapping.py` and `settings/wanted.py` rows.

`tests/test_docs_terms.py` must still pass.

### Task 1.2: `binds` takes a route

**`src/reap/appdata/mapping.py`**

```python
BIND_ROUTES = ("file", "by_hand")  # where a binds block goes: a file reap writes, or the app's own screens


@dataclass(frozen=True)
class Binds:
    """The app's controller binds: one file, one encoder, the key paths of each slot (a slot is given one key path or a
    list of them, and holds a tuple of them). `route` is `file`, for a file reap writes, with the device key where the app
    ties its binds to the pad's name; or `by_hand`, for a file in the app's own storage, with `where` in the app they are
    set: reap then lists the layout for you, unless the app starts with it."""

    file: str
    encoder: str
    slots: dict[str, tuple[tuple[str, ...], ...]]
    device: DeviceKey | None = None
    route: str = "file"
    where: str | None = None
```

In `__post_init__`, after the existing checks:

```python
        _check("route", self.route, BIND_ROUTES)
        if self.where is not None and (not isinstance(self.where, str) or not self.where):
            raise ValueError(f"where is non-empty text, not {self.where!r}")
        if self.route == "by_hand" and self.where is None:
            raise ValueError("by-hand binds need where: where in the app they are set")
        if self.route == "by_hand" and self.device is not None:
            raise ValueError("by-hand binds take no device key")
        if self.route == "file" and self.where is not None:
            raise ValueError("only by-hand binds take where")
```

- `Mapping.shows()` also returns `(binds.file, key)` for every key of every slot of a by-hand block.
- `check_mapping`, in the `binds` branch, once the keys are known to exist: for a by-hand block, a slot key whose stored
  key has no `label` is a problem, `binds.<slot>: <key> has no label in the stored scan to send you to`.
- Export `BIND_ROUTES` from `reap.appdata` if `ROUTES` is exported there.

**`src/reap/settings/wanted.py`**

`_binds` gains `stored` and `raws`, and a by-hand branch taken before the no-facts return; `app_wanted` passes them.

```python
def _binds(
    app: str, mapping: Mapping, stored: StoredScan | None, effective: _Effective, arrangement: Arrangement | None,
    raws: frozenset[tuple[str, tuple[str, ...]]] = frozenset(),
) -> list[KeyChange | Instruction | Note]:
    ...
    binds = mapping.binds
    if binds is None:
        return []
    swap = _value(effective, "controls.layout", "xbox") == "nintendo" and "controls.layout" not in mapping.settings
    if binds.route == "by_hand":
        yours = "controls.layout" in effective and effective["controls.layout"].yours
        return _binds_by_hand(app, binds, stored, swap, arrangement, raws, yours)
    if arrangement is None:
        return [Note(f"{app}: no controller facts for this model, so no binds")]
    ...  # as today


def _binds_by_hand(
    app: str, binds: Binds, stored: StoredScan, swap: bool, arrangement: Arrangement | None,
    raws: frozenset[tuple[str, tuple[str, ...]]], yours: bool,
) -> list[Instruction | Note]:
    """Binds the app keeps where adb can't write, as one step for you: each slot's key with the position it goes on,
    worked out as for a file. It is the app's default when every slot's key starts as what that position sends here. A
    key of yours in `apps.<app>.raw` stands over the layout's, so it is left out, with a note where the layout is `yours`
    too; a slot the encoder can't write here is a note. On a model with no controller facts reap can't tell what the
    app starts with here, so the line is listed."""
    got: list[Instruction | Note] = []
    said: list[str] = []
    starts_so = arrangement is not None
    for slot, keys in binds.slots.items():
        if yours:
            got += [
                Note(f"{app} controls.layout: apps.{app}.raw sets {'/'.join(key)} instead")
                for key in keys if (binds.file, key) in raws
            ]
        keys = tuple(key for key in keys if (binds.file, key) not in raws)
        if not keys:
            continue
        source = SWAP.get(slot, slot) if swap else slot
        encoded = None
        if arrangement is not None:
            try:
                encoded = encode(binds.encoder, source, values=None, unbound=None, arrangement=arrangement)
            except Unencodable as exc:
                got.append(Note(f"{app} bind {slot}: {exc}"))
                continue
        found = [find_key(stored.facts, binds.file, key) for key in keys]
        label = " and ".join(key.label for key in found)
        said.append(f"{label} on the {source} button" if not said else f"{label} {source}")
        starts_so = starts_so and all(key.default is not None and same_value(key, encoded, key.default) for key in found)
    if said:
        got.append(Instruction("controls.layout", f"controls.layout: {binds.where} = {', '.join(said)}", is_default=starts_so))
    return got
```

`src/reap/settings/scoped.py`, `_written`: a by-hand block's file isn't one the mapping writes: `… if mapping.binds is not None
and mapping.binds.route == "file" else set()`.

In `app_wanted`: `got += _binds(app, mapping, stored, effective, arrangement, frozenset(ref for item in raw or [] if (ref :=
_ref(item)) is not None))`. Import `Binds` and `same_value` from `reap.appdata`.

**Tests** (in the files that test these today: `tests/test_appdata.py` for the mapping, `tests/test_settings_wanted.py` or
`tests/test_wanted.py` for `app_wanted`; find the nearest existing cases and write beside them):

- a by-hand block loads; without `where` it is refused; with `device` it is refused; a file block with `where` is refused; a
  `route` outside the two is refused;
- `check_mapping` refuses a by-hand block whose slot key has no label, and accepts one whose keys have labels;
- `shows()` holds a by-hand block's keys and none of a file block's;
- `app_wanted` on a made-up private file with four face keys whose defaults are 96, 97, 99 and 100:
  - south sends 96 (an arrangement like the RP5's xbox): one `Instruction` labelled `controls.layout`, `is_default` true, text
    `controls.layout: <where> = Cross on the south button, Circle east, Square west, Triangle north`;
  - the same under `controls.layout: nintendo`: `is_default` false, text `… Cross on the east button, Circle south, Square
    north, Triangle west`;
  - south sends 97 (the Thor's): `is_default` false under `xbox`, true under `nintendo`;
  - a slot key with no stored default: never the default;
  - a raw item whose `ref` is one slot's key: that slot isn't in the text; raws for all four: no instruction;
  - a raw item for one slot's key under a `controls.layout` of yours: also the note `<app> controls.layout: apps.<app>.raw
    sets <key> instead`; under a built-in layout, no note;
  - no arrangement: the line is listed, `is_default` false, and there is no "no binds" note (a file block still gives it);
    `tests/test_settings_wanted.py:125` covers this model today and must keep passing;
  - a slot whose encoder raises: its note, and the other slots in the line;
- through `SettingsStep.plan` (the builders in `tests/test_settings_step.py`): an app whose layout is its default lists no
  `controls.layout` line and has none in `asked`; with a record of an earlier line under that label, it is listed once.

No shipped mapping changes in this task: every existing block is `route: file` by default.

### Task 1.3: ARMSX2's block

`src/reap/data/apps/armsx2.yaml`: remove the `controls.layout` line; add

```yaml
binds:
  route: by_hand
  file: ARMSX2.xml
  encoder: keycode
  where: "Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle"
  slots: {south: [pad.map.cross], east: [pad.map.circle], west: [pad.map.square], north: [pad.map.triangle]}
```

The `where` is the old line's, so the text is the old one, byte for byte, under either layout. No scanner change: the keys and defaults are stored. Update `tests/test_armsx2_plan.py` (`:33`, `:125`) and any other test
that names the old line: on the RP5's facts in the xbox arrangement the plan has no `controls.layout` line for ARMSX2; on the
Thor's it has the line as it is today. With the RP5's facts and the old text on record under `controls.layout`, nothing is
listed. Other tests the change breaks, by the pre-flight: `tests/test_settings_system_files_run.py:82` and its neighbours.

### Task 1.4: hakuX's binds file

**Scanner (`src/reap/scan/apps/hakux.py`)**, reading `android/app/src/main/java/com/rfandango/haku_x/data/Controllers.kt` and the
label map the mapping screen uses (`INPUT_NAMES` in `ui/controllers/ControllerMappingScreen.kt`, to `R.string.…`, through the
scanner's own reader of the app's texts):

- **A place** `controllers.json`: `{"kind": "file", "format": "hakux_binds", "keys_from": "own", "at": [{"base": "private", "path":
  "files/controllers.json", "when": "always"}], "moved_by": []}`. The path is pinned to the code that names the file
  (`Controllers.kt:208`).
- **A key for each entry of `enum class XInput`** (20), `["A"]` and so on, type `binding`, with the label `INPUT_NAMES` gives it.
- **A default where the default map gives the input one plain `key(KeyEvent.KEYCODE_…)` with one code:** the keycode's number as
  text (`96`), by Android's numbers (`reap.scan.models` has them). Nine inputs. An input whose default is any other
  expression (`dpad(…)`, `trigger(…)`, `listOf(Binding.Axis(…))`, an `if`) has no default: it depends on the pad.
- **Scanner problems:** an `XInput` entry the default map has no line for, or one it has two for; an entry with no label; a
  `key(…)` naming a keycode reap has no number for; the file's name not found where it was read.
- `FORMATS` in `src/reap/appdata/scan.py` gains `"hakux_binds"` and `"melonds_binds"` (both, here, so Task 1.5 doesn't touch
  the list). Neither gets a handler: reap never reads a private file.
- Take `controllers.json` out of what the scanner says it leaves unread, keeping what it still doesn't read (a pad's saved
  profiles, the dead zones, the player slots).
- Tests in `tests/test_scan_hakux.py` on the made-up tree: the place, the 20 keys, the nine defaults, each scanner problem.
  The tree's `CONTROLLERS_KT` (`:345`) has two entries and no enum today, and no `ControllerMappingScreen.kt` or input texts:
  add them. The case at `:505` expects `no longer has the line`, so keep `INPUT_LINES`.
- **Reader notes, from the pre-flight:** `kotlin.functions` doesn't give `Controllers.defaults` (indented, returns a value);
  `kotlin.calls(text, "mapOf", path, <index of "fun defaults(">)[0].positional` gives its 20 entries, `BACK`'s two-line `if`
  whole. `XInput.… to …` also occurs in `PadOut.DIGITAL`: read inside `defaults` only. `kotlin.declared` with `items` reads
  `INPUT_NAMES`. hakuX's `_Screen._labels` and `_text` are private to its settings screen. `KEYCODES` and `AXES` in
  `reap.scan.models` have every number needed, and `armsx2.py` already imports from there.

**Stored scan:** `uv run reap-scan apps scan hakux`. If the newest release is still `v1.3.0`, `uv run reap-scan apps accept
hakux`. If a newer one is out, don't accept it here: generate the stored scan at the reviewed commit with the scanner and
`save_stored` (as `reap.scan.cli`'s accept does, with the reviewed commit in place of the newest), and add a backlog line for
the new release. Either way `uv run reap-scan apps scan hakux --reviewed` must reproduce it.

**Mapping (`src/reap/data/apps/hakux.yaml`):** remove the `controls.layout` line; add

```yaml
binds:
  route: by_hand
  file: controllers.json
  encoder: keycode
  where: "Settings > Physical controllers > your controller (check with Test, change with Swap A/B and X/Y)"
  slots: {south: [A], east: [B], west: [X], north: [Y]}
```

Update `tests/test_settings_step.py:930` and its neighbours: on the RP5 in the xbox arrangement no hakuX layout line; on the
Thor, the line as it is today (`… Swap A/B and X/Y) = A on the south button, B east, X west, Y north`).

### Task 1.5: the DS apps' binds file

**Scanner (`src/reap/scan/apps/melondsfamily.py`, driven by each app's `Spec`)**, reading in each app's tree:
`domain/model/ControllerConfiguration.kt` (`configurableInput`), `impl/input/DefaultControllerConfigurationFactory.kt`, and the
`when` that gives an input its label in `ui/inputsetup/ui/InputSetupScreen.kt` (`getInputName`: `Input.A -> R.string.input_a`),
and `impl/SharedPreferencesSettingsRepository.kt` for where the file is.

- **A place** `controller_config.json`: `{"kind": "file", "format": "melonds_binds", "keys_from": "own", "at": [{"base": "private",
  "path": "files/controller_config.json", "when": "always"}], "moved_by": []}`. Pinned in the repository class with `find`:
  `CONTROLLER_CONFIG_FILE = "controller_config.json"`, `File(context.filesDir, CONTROLLER_CONFIG_FILE)`, and
  `buildDefaultControllerConfiguration()` as what is used when the file isn't there; the first is the place's `where`.
- **A key for each entry of `configurableInput`** (25 in WatermelonDS, 21 in melonDS), `["QUICK_SAVE"]`, type `binding`, with its
  label from `strings.xml`. A text that is itself an `@string/…` reference is followed: `input_reset` is `@string/reset`,
  Reset, in both apps, and `android.Resources.string` returns such a text as it is. Test it.
- **Each key's default,** in the format's text form:
  - a key bind is its keycode's number: `97`;
  - an axis bind is the axis's number and its way: `15-`, `0+`;
  - an input with two binds has both, the first first, joined by `,`: `15-,0-` (the d-pad's hat and stick);
  - an input the factory doesn't list starts unbound: `none`.
  (A two-button chord, which piece 3a writes, will be `<held>:<pressed>`; say so in the doc's `binding` row, and store none.)
- **Scanner problems:** a factory line that isn't `InputConfig(Input.X, Assignment.Key(null, KeyEvent.KEYCODE_…))` or the same
  with `Assignment.Axis(null, MotionEvent.AXIS_…, Direction.…)`, alone or as two; a keycode or an axis reap has no number for; a
  device id other than `null`; an input in the factory that isn't in `configurableInput`; an input with no label.
- Take `controller_config.json, the binds` out of each `Spec`'s `beyond`; keep what is still unread (WatermelonDS's
  `slot2AnalogMapping`, each ROM's own map in `rom_data.json`).
- Tests in `tests/test_scan_melonds.py` and `tests/test_scan_watermelonds.py`. The shared tree, `tests/melonds_tree.py`, has
  none of the three source files: add them, with the fork's 25-input versions overlaid. `tests/test_scan_melonds.py:402` (27
  keys, 7 places) and `tests/test_scan_watermelonds.py:1367` (77 keys, 10 places) count exactly, and
  `test_where_covers_every_fact` wants a `where` for the place and for each key.
- **Reader notes, from the pre-flight:** the two factories are the same 13 lines. Their calls are written
  `InputConfig.Assignment.Key(null, …)` and `InputConfig.Assignment.Axis(null, …, InputConfig.Assignment.Axis.Direction.NEGATIVE)`;
  match those. `kotlin.declared` with `items` reads `configurableInput` and the factory's `inputList`. No helper reads
  `getInputName`'s `when` yet.
- The docstrings of `src/reap/scan/apps/melonds.py:10-11` and `watermelonds.py:20-24` say the binds file isn't a place: fix.

**Stored scans:** as Task 1.4, for `melonds` (`2.0.1`) and `watermelonds` (`0.8.1`).

**Mappings:** in `melonds.yaml` and `watermelonds.yaml` remove the `controls.layout` line; add

```yaml
binds:
  route: by_hand
  file: controller_config.json
  encoder: keycode
  where: "Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y"
  slots: {south: [A], east: [B], west: [X], north: [Y]}
```

"After Clear" is in the text because a key pressed on a row already bound is added as a second bind and the first stays
(`ui/inputsetup/InputSetupViewModel.kt:202-219` at WatermelonDS 0.8.1): the backlog line of 2026-12-25 on it goes.

Update `tests/test_settings_step.py:824` and its neighbours: on the RP5 in the xbox arrangement melonDS's line is
`controls.layout: Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y = A on the south button, B
east, X west, Y north`; under `controls.layout: nintendo` there is none. A device with the old text on record is told once
more under `xbox`, since the line now says to clear first.

## Piece 2

### Task 2.1: docs first

Call it a **settings copy** throughout: "copy" alone is already a system file reap copies.

- `docs/spec.md`, Terms: **Settings copy:** a file adb can reach that an app writes from its own private keys. Feature 13's How: a
  scanner records a copy an app keeps, and which keys it carries. Feature 14's How: a step for you whose key the app keeps a
  copy of is read back: one that is done isn't listed, and one that isn't is listed until it is, with the value the app has.
- `docs/topics/scanning.md`:
  - `keys_from`: `carried`, for a settings copy (`:249`, "`takes`, where `keys_from` isn't `own`", gains "or `carried`"); the place facts `carries` (a list of `{file, from, under}`: the own-keys file, the key
    path there whose keys are carried, all of them when left out, and the path they sit under in the copy) and `written` (when
    the app writes it: `{when: always}`, or `{when: key, if: […]}` with the conditions an alternative's `if` takes);
  - the format `json` as built: an object read by nested names, a value as text (`true` and `false`, a whole number without a
    point); read only;
  - the cases: ARMSX2's `armsx2-settings.json`, and its starting-facts row (`:1125`);
  - The app scan's Changed list for a place: `carries`, `written`.
- `docs/topics/writing.md`:
  - a new section after "The other routes", **Reading a setting back**: the table of the design's "Reading back" (wanted
    value: not listed; another: listed on every run, `(it has <value>)`; a key the copy lacks: its stored default; no copy:
    as before), for a by-hand line that names a key and for a key of `apps.<app>.raw` in the app's own storage alike; a copy
    reap can't read or parse is a note, and the line is as before. A value at the key that is no one value (an object, a
    list) is as no copy. Only a value of yours makes a line repeat (difference 5 above); a raw key the app shows under no
    name reap knows keeps its note and isn't read back. One limit to say: a data folder moved back to the app's own
    leaves its old settings copy behind, and reap reads that one;
  - the sentences this makes false: `:125` and `:202-206` (the by-hand row and bullet, "only when that text changes"),
    `:213-217` ("reap can't read a setting from private storage, so …"), `:89-90` (`(it has …)` explained for `pick` only),
    `:228-233` (a private raw key's instruction), and `:1116-1143` ("Six are built", and `json` among the formats that wait);
  - "What is yours to do" and "What reap records": such a line is one reap can see, so `reap by-hand` lists it among those;
  - Encoders and formats: `json` joins the handlers, reading only.
- `docs/architecture.md`: the rows for `appdata/scan.py`, `settings/formats.py`, `settings/files.py`, `settings/step.py`,
  `settings/wanted.py`.

### Task 2.2: a copy in the stored scan

**`src/reap/appdata/scan.py`**

```python
KEYS_FROM = ("own", "cores", "shaders", "carried")  # or the name of a file place
WRITTEN = ("always", "key")


@dataclass(frozen=True)
class Carried:
    """Keys of one of the app's own files that a copy holds: the file, the key path there whose keys are carried (every
    key when empty), and the path they sit under in the copy."""

    file: str
    under: tuple[str, ...]
    from_: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "under", tuple(self.under))
        object.__setattr__(self, "from_", tuple(self.from_))
        for name, path in (("under", self.under), ("from", self.from_)):
            if not all(isinstance(part, str) and part for part in path):
                raise ValueError(f"{name} is a key path, not {path!r}")


@dataclass(frozen=True)
class Written:
    """When the app writes a copy from its own settings: always, or while keys have given values."""

    when: str
    if_: tuple[Condition, ...] = ()

    def __post_init__(self) -> None:
        _check("when", self.when, WRITTEN)
        if (self.when == "key") != bool(self.if_):
            raise ValueError("written when: key needs its if conditions, and always takes none")
```

`Place` gains `carries: tuple[Carried, ...] = ()` and `written: Written | None = None`, with these rules in `__post_init__`
(the pre-flight's wording, which ran):

```python
        if (self.keys_from == "carried") != bool(self.carries):
            raise ValueError("a copy's keys_from is carried, and only a copy says what it carries")
        if self.carries and (self.kind != "file" or self.format is None or self.scope is not None or self.takes is not None):
            raise ValueError("a copy is a file with a format, and takes no scope or takes")
        if self.written is not None and not self.carries:
            raise ValueError("only a copy says when it is written")
        object.__setattr__(self, "carries", tuple(self.carries))
```

In words:

- `(keys_from == "carried") != bool(carries)` is refused: "a copy's keys_from is carried, and only a copy says what it carries";
- a copy is a `file` with a `format`, no `scope`, no `takes` (the existing takes rule exempts `carried` as it does `own`);
- `written` only on a copy.

`Facts.__post_init__`: each `carried.file` is an own-keys file place; a non-empty `from_` is the
start of at least one of that file's keys; each `written.if_` names a file place. `place_json` writes `carries` (each as
`{"file", "from" when not empty, "under"}`) and `written` (`{"when", "if" when there are any}`) after `holds`, left out when
absent; `_place_from` reads them back. `_place_diff` in `src/reap/scan/compare.py` adds both to its fields.

```python
def written_copies(facts: Facts, file: str, key: tuple[str, ...]) -> list[tuple[str, tuple[str, ...]]]:
    """Each copy the app writes of one of its keys: the copy's place and the key's path there, in the places' order."""
    key = tuple(key)
    got = []
    for name, place in facts.places.items():
        if place.written is None:
            continue
        for carried in place.carries:
            if carried.file == file and key[: len(carried.from_)] == carried.from_:
                got.append((name, (*carried.under, *key[len(carried.from_):])))
    return got
```

Export `Carried`, `Written` and `written_copies` from `reap.appdata`.

**Tests** (`tests/test_appdata.py`): the round trip of a place with `carries` and `written` through `dump_stored` and
`load_stored`; each refusal above; `written_copies` for a key under `from`, for one outside it, for a copy with no `written`
(none), and for a file with two copies (both, in order); `compare` reports a changed `carries` as Changed
(`tests/test_scan_compare.py`). Every shipped stored scan still loads.

### Task 2.3: reading JSON

**`src/reap/settings/formats.py`**: `"json"` joins `FORMATS_HANDLED` and `_HANDLERS` (whose annotation gains `type[_Json]`);
`import json` and `import math` at the top. `Document.set`'s docstring says every format keeps a key on one line: reword.

```python
def _json_text(value: object) -> str | None:
    """A JSON value as the text reap compares: true and false, a whole number without a point, text as it is. An object,
    a list or null is no one value."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return str(int(value)) if math.isfinite(value) and value.is_integer() else repr(value)
    return value if isinstance(value, str) else None


class _Json:
    """A JSON file whose top level is an object, read by nested names: a key path is the names down to a value. reap
    reads one and doesn't write it."""

    format = "json"

    def __init__(self, data: bytes):
        try:
            loaded = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise FormatError(f"not JSON ({exc})") from None
        if not isinstance(loaded, dict):
            raise FormatError("not a JSON object")
        self._data, self._bytes = loaded, data

    def get(self, key: tuple[str, ...]) -> str | None:
        at: object = self._data
        for name in key:
            if not isinstance(at, dict) or name not in at:
                return None
            at = at[name]
        return _json_text(at)

    def set(self, key: tuple[str, ...], value: str, *, key_type: str | None = None) -> None:
        raise FormatError("json: reap reads this format and doesn't write it")

    def keys(self) -> list[tuple[str, ...]]:
        def leaves(at: dict, prefix: tuple[str, ...]) -> list[tuple[str, ...]]:
            got: list[tuple[str, ...]] = []
            for name, value in at.items():
                got += leaves(value, (*prefix, name)) if isinstance(value, dict) else [(*prefix, name)]
            return got

        return leaves(self._data, ())

    def render(self) -> bytes:
        return self._bytes
```

**Tests** (`tests/test_settings_formats.py`): `get` of a number (`2`, `2.0`, `1.5`), a bool, a string, a nested name, an
absent name, an object and a list (None); bytes that aren't JSON and a top-level list raise `FormatError`; `set` raises;
`render` returns the bytes given. `tests/test_settings_formats.py:234` asserts every handled format is a line format; json
isn't one and no raw key can be in a copy, so it becomes `set(FORMATS_HANDLED) - {"json"} <= set(_LINE_FORMATS)`.

### Task 2.4: ARMSX2's copy

**Scanner (`src/reap/scan/apps/armsx2.py`)**, reading `platforms/android/app/src/main/java/com/armsx2/config/ConfigStore.kt` (it
is among the files the scanner fetches, or joins them):

- **A place** `armsx2-settings.json`: `{"kind": "file", "format": "json", "keys_from": "carried", "at": [{"base": "data", "path":
  "armsx2-settings.json", "when": "always"}], "moved_by": [], "carries": [{"file": "ARMSX2.xml", "from": ["config.global"], "under":
  ["global"]}], "written": {"when": "always"}}`.
- **Each fact pinned to the code that makes it true,** in the scanner's own style of pin (a token looked for inside the
  function that holds it, comments never counting); a pin that doesn't hold is a scanner problem naming it:
  - the file's name: the constant `BACKUP_FILENAME`'s text;
  - where it is: `backupFile()` returns `File(root, BACKUP_FILENAME)` with `root` from `currentInitDataRoot()`;
  - what it carries: in `mirrorSnapshot`, `if (key == KEY_GLOBAL) root.put("global", …)`, and `KEY_GLOBAL`'s text is the name of
    the preference the scanner already reads the settings from (`config.global`);
  - when it is written: `saveGlobal` calls `writeBackupMirror()`, and `writeBackupMirror` holds
    `mirrorSnapshot(MainActivityRuntime.prefs.all)` and `replaceMirror(file)`, which ties the call to what the file holds.
  All of these hold on the real file with the scanner's `_within` (`ConfigStore.kt:47`, `:27`, `:540`, `:604`, `:252`, `:634`),
  and `ConfigStore.kt` is already among the scanner's `FILES`.
- In what the scanner leaves unread (`src/reap/scan/apps/armsx2.py:230`), replace `"armsx2-settings.json, a copy of the settings,
  read only by an install that has none"` with `"each game's own settings in armsx2-settings.json, under games"`.
- Tests in `tests/test_scan_armsx2.py` (the made-up files are in `tests/armsx2_tree.py`): the place as above; each pin broken
  in turn is a scanner problem. `tests/armsx2_tree.py:113`'s `STORE_KT` has none of the pinned functions: add them, and each new pin
  to `PINNED` in `tests/test_scan_armsx2.py:309`.

**Stored scan:** as Task 1.4, for `armsx2` (`3.0.5`). ARMSX2 releases often; if the newest isn't `3.0.5`, generate at the
reviewed commit and add the backlog line.

### Task 2.5: the step reads a copy back

**`src/reap/settings/wanted.py`**: `Instruction` gains `value: str | None = None`, the value the step asks for as the app holds
it, where it names a key, and `yours: bool = True`, whether that value is one your config set. `_route`'s by-hand-with-a-key
branch sets `value=theirs`; `app_wanted`, where it appends a route's result, sets `yours=effective[name].yours` on an
`Instruction`. A raw key's is always yours.

**`src/reap/settings/raw.py`**: `_by_hand` sets `value=written`.

**`src/reap/settings/files.py`**: `Reads` gains `unread: dict[str, str]` and

```python
    def copy(self, file: str) -> Document | None:
        """A settings copy the app keeps of its own keys, parsed; None when it isn't there. One reap can't read or parse
        is no problem of reap's work, since reap writes nothing to it: it goes in `unread`, by its shown name, for a note."""
        doc, path = self.document(file), self.located(file).path
        if path is not None and (shown := shown_name(file, path, None)) in self.problems:
            self.unread[shown] = self.problems.pop(shown)
        return doc
```

**`src/reap/settings/step.py`**

```python
def _copy_shows(reads: Reads, facts: Facts, file: str, key: tuple[str, ...]) -> str | None:
    """What a settings copy shows for one of the app's keys, as the app holds it; None with no copy there, or with
    something at the key that is no one value. A key the copy lacks reads as its stored default, and true and false in
    the key's own words."""
    stored = find_key(facts, file, key)
    for copy, path in written_copies(facts, file, key):
        doc = reads.copy(copy)
        if doc is None:
            continue
        value = doc.get(path)
        if value is None:
            if any(held[: len(path)] == path for held in doc.keys()):  # there, but no one value: reap can't tell
                return None
            return stored.default if stored is not None else None
        words = bool_words(stored) if stored is not None else None
        if words is not None and value in ("true", "false"):
            value = words[0] if value == "true" else words[1]
        return value
    return None


def _in_words(key: Key, value: str) -> str:
    """A key's value as the app shows it, by its stored scan, as an instruction for it says the wanted one."""
    if key.secret:
        return "(secret)"
    words = bool_words(key)
    if words is not None and value in words:
        return "on" if value == words[0] else "off"
    return dict(key.values or ()).get(value) or value or "(empty)"


def _read_back(reads: Reads, facts: Facts, wanted: list) -> list:
    """`wanted`, each step for you that names a key judged by a settings copy of it the app keeps where adb can read
    (docs/topics/writing.md#reading-a-setting-back): one the copy shows done is dropped; one it shows undone, for a value
    of yours, is listed on every run until it is, with the value the app has. A value reap ships that the app doesn't
    hold is left as it was: you may have set the other in the app on purpose. So is a key with no copy there."""
    got = []
    for item in wanted:
        if not isinstance(item, Instruction) or item.ref is None or item.value is None:
            got.append(item)
            continue
        shown = _copy_shows(reads, facts, *item.ref)
        if shown is None:
            got.append(item)
            continue
        key = find_key(facts, *item.ref)
        if same_value(key, shown, item.value):
            continue
        got.append(replace(item, repeats=True, has=_in_words(key, shown), is_default=False) if item.yours else item)
    return got
```

In `SettingsStep._app` (the function that builds `AppWork`), inside the `mapping.by_hand is None` branch, once `wanted` is
whole (after `self._files(…)`): `wanted = _read_back(reads, stored.facts, wanted)`, then `work.notes += [f"{why}; it is
{key}'s own copy of its settings, so what is by hand is listed as if it weren't there" for why in reads.unread.values()]`. Check what else walks
`reads.found()` (`work.located`, `work.picked`, the places `apply` records): a copy's path is a file's, as any file place's
is, and must not be recorded or counted as a folder.

**Tests**

- `tests/test_settings_step.py`, with ARMSX2's shipped data and a `FakeDevice` whose `remote_files` hold
  `<data>/armsx2-settings.json`, config `display.aspect: "4:3"` for ARMSX2:
  - no file: the line as today, listed once and then on record;
  - `{"global": {"aspectRatio": 2}}`: no line, and nothing in `asked` for it;
  - `{"global": {"aspectRatio": 1}}`: the line with `(it has Auto)`, listed again on a second `plan` after `apply` recorded it;
  - `{"global": {}}`: `aspectRatio` reads as its default, Auto: listed with `(it has Auto)`;
  - bytes that aren't JSON: the line as with no file, one note naming the file, and no problem;
  - a display setting of yours whose wanted value is the app's default and the copy shows another: listed (`is_default`
    no longer hides it);
  - the same with the value built in, not yours: as before reading, so not listed; and a built-in value that isn't the
    app's default, with the copy showing a third: listed once and then on record, with no `(it has …)`;
  - `{"global": {"aspectRatio": {"x": 1}}}`: as with no file;
  - with a custom `data_folder` the app holds by a grant: the file is read from there.
- `tests/test_settings_raw.py`: a private key in `apps.armsx2.raw` under `config.global` is read back the same three ways; a
  bool compares in the key's own words and shows as `(it has off)`; one with no label keeps its note.
- `tests/test_by_hand.py`: the read-back line is among those reap can see, with `(it has …)`.
- `tests/test_wanted.py` or `tests/test_settings_wanted.py`: `value` on a by-hand instruction that names a key; none on one
  that doesn't.

### Task 2.6: close

- Read every doc sentence changed in 1.1 and 2.1 against the code as built; the docs are the spec, so a mismatch is fixed in
  the code unless the doc promised something the design doesn't.
- `tasks/backlog.md`: remove the 2026-12-25 line on clearing a row first (done in 1.5) and the 2026-12-22 line on ARMSX2's
  copy (`:687-689`, done here); add what this run leaves.
- Both suites, both Pythons; `uv run reap-scan apps scan armsx2 hakux melonds watermelonds --reviewed` reproduces all four.

## Verification

- A fresh RP5-shaped plan (xbox arrangement, the built-in defaults) lists no `controls.layout` line for ARMSX2 or hakuX, and
  WatermelonDS's with the new text.
- A device with the old lines on record: nothing is listed again for ARMSX2 or hakuX; `reap by-hand` still shows theirs as
  told before, by the on-record rule; the DS apps' line is listed once more under `xbox`.
- `tests/test_architecture.py` and `tests/test_docs_terms.py` pass; the test that loads every shipped mapping and stored scan
  passes.
- Not verified by this plan, and said so in the run's report: that a handheld's ARMSX2 writes the file as its source says
  (the design's check 7), and hakuX's default on a device (check 15).

# melonDS Scanner Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task, on branch `melonds-scanner` created from `main` in a worktree (superpowers:using-git-worktrees), with a
> read-only pre-flight subagent applying Tasks 1–2's code in a scratch copy before Task 1, as the PPSSPP plan
> was run (`tasks/2026-10-15-ppsspp-scanner-run.md` has the mechanics a worktree session needs). Steps use
> checkbox (`- [ ]`) syntax for tracking.
>
> - **Tasks 1 and 3 need the network:** Task 1 re-accepts RetroArch (GitHub), ES-DE (GitLab) and PPSSPP (GitHub)
>   after the schema bump, and Task 3 scans melonDS's source from GitHub. A subagent can run all three.
> - **The pre-flight's offline run** uses the melonDS clone at `2.0.1` the research left in the session's scratch
>   area, `…/scratchpad/melonds/src/melonDS-android/` (read-only; if it is gone, clone shallow at tag `2.0.1`
>   from `https://github.com/rafaelvcaetano/melonDS-android.git`).
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` that isn't committed on the
>   branch to the main checkout, then ask the user before removing it.
> - **Each implementer adds its own task file** (`tasks/2026-10-15-melonds-scanner-task-<N>-<slug>.md`) to its
>   commit by name, never `tasks/` as a whole (the controller's untracked run notes live there).

**Decided:** 2026-10-15, from `plans/2026-10-15-melonds-scanner-design.md` (the user: decisions 3, 4, 5 and 7–12
"your recommendations"; decision 13 "yes": `holds` joins the schema now; decision 1: melonDS only, WatermelonDS is
a separate fork with its own scanner later), after the research in `tasks/2026-10-15-melonds-research.md`
(melonDS-android `2.0.1`, commit `5ec3648d`).

**Goal:** Store melonDS's facts: its 60 keys (all in two private SharedPreferences files) and its seven places
(the picked ROM folder, saves beside scanned ROMs with an `Android/data` fallback and a switch-then-pick mover,
save states following saves, the two picked BIOS folders with the files each must hold, and the two preference
files), read by a deterministic scanner from its Kotlin and Android-XML source, after widening the stored scan's
schema to the shapes melonDS needs (`format` 5) and re-accepting RetroArch, ES-DE and PPSSPP.

**Architecture:**
- **`reap.appdata` (layer 1), schema `format` 5:** an `at` condition `in_roms` (the game is under the app's
  `roms` place; only on a `beside_rom` alternative, and only for an app with a `roms` place); an optional mover
  precondition `needs` (a list of `{file, key, is}`, on `picker` and `first_run` movers); a `bios` folder's
  `holds` (the files the app looks for in it, each with its `name` and the `sizes` it accepts); `picker_uri`
  redefined as a folder or file you pick. `reap.scan.compare` reports `holds`. RetroArch's, ES-DE's and PPSSPP's
  stored scans are re-accepted in the same change.
- **`reap.scan.apps.melonds` (layer 3):** a pure function from named files to a `Scan`. It finds the preference
  screens from `pref_main.xml` through each settings fragment's `R.xml.` reference and each `ms_includedPrefScreen`,
  a `gitHub`-flavor screen replacing `main`'s of the same name; reads every screen key with its stored type (from
  the element's class, a custom class read for its `persist…` call), default, enum values (`arrays.xml`), labels
  and title (`strings.xml`, with `values-v29`'s theme labels winning, since reap's devices are SDK 29 or later);
  reads the keys no screen declares from the settings repository and four other classes, with their types from
  the getter and their literal defaults; the two preference files' names; the saves and states rules; the BIOS
  verifier's file table; the picker and the persisted grant; the keycode-only input; the build and version. Tested
  on a made-up tree. The C++ helpers don't apply: XML goes through `xml.etree`, Kotlin through line tokens.
- **melonDS's stored scan and mapping,** from the real source, with the comparison against the earlier project's
  52 keys explained in the task file.

**Tech Stack:** Python ≥3.11, PyYAML, the `git` executable (maintainers only), pytest.

**Spec:**
- `docs/spec.md` feature 13;
- the mechanism: `docs/topics/scanning.md` ("The stored scan", "Places", "Building or fixing a scanner");
- what the facts serve: `docs/topics/settings.md` (folders) and `docs/topics/writing.md` ("Where a place is now",
  "Moving a place to your folder", "Hotkeys");
- the decisions: `plans/2026-10-15-melonds-scanner-design.md`; `plans/2026-10-13-app-configuration.md`, phase 3.

**Prerequisite:** `main` at or after `fb38fff` (the pack single-file fix merged; stored scans at `format` 4; suite
611 passed, 1 skipped on 3.13 and 3.11; 612 passed if `armsx-catalog` has merged). Call that count **B** below.

**Not in this plan:**
- WatermelonDS's scanner (a separate fork, `SapphireRhodonite/WatermelonDS`; its own research pass and plan);
- melonDS's routes (every key is private, so they are by hand; the gate in phase 3 step 4 decides);
- the private binds file `controller_config.json` and its 21 keyed-list binds (design row 3: left out);
- when a BIOS folder is in use (design row 7) and a size-aware marker (row 9): the BIOS placement spec;
- the per-ROM `rom_data.json` (row 10).

## Global Constraints

- **Docs first** (project CLAUDE.md): every schema change lands in `docs/topics/scanning.md` in the same
  commit as `reap.appdata`; every task keeps `docs/architecture.md` true for the code it adds. `docs/` states
  current facts only (memory `docs-reflect-current-state`): a superseded sentence is replaced, never annotated.
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`): `reap.appdata` is
  layer 1 (imports only `reap.errors` and PyYAML); `reap.scan` is layer 3 (imports only layers 0–2); modules
  inside `reap.scan.apps` may import each other; no unit imports `reap.scan`.
- **Closed schema:** every vocabulary lives once, as a tuple in `reap.appdata`, and a dataclass refuses any
  other value in `__post_init__`. The new values and fields are exactly: `when: in_roms` (only on a `beside_rom`
  alternative; `Facts` requires a place with `purpose: roms`); `Mover.needs` (a tuple of `Condition`, only on a
  `picker` or `first_run` mover; `Facts` requires each condition's file to be a file place); `Place.holds` (a
  tuple of `BiosFile(name, sizes)`, only on a folder with `purpose: bios`, at least one file, no name twice,
  `sizes` a tuple of positive ints or `None` for any size). `TYPES` doesn't change: `picker_uri` is redefined in
  the docs.
- **`format` 5:** the top level is, in order, `format`, `app`, `build`, `source`, `version`, `places`, `input`,
  `systems`, `keys`. A key's fields are, in order, `file`, `key`, `type`, `default`, `values`, `values_from`,
  `written_as`, `label`, `secret`, `saved`, `per_game`, `list`. A place's fields are, in order, `kind`,
  `purpose`, `format`, `keys_from`, `takes`, `keeps_foreign`, `scope`, `layering`, `at`, `moved_by`, `marker`,
  `holds`. A mover's are `by`, `file`, `key`, `name`, `kept`, `to`, `needs`. A `holds` entry's are `name`,
  `sizes` (left out when any size will do). A stored scan in another format is refused with the message to
  accept the app again, and `accept` replaces it.
- **Every `format` bump re-accepts every stored app in the same change** (`scanning.md`): Task 1 re-accepts
  RetroArch, ES-DE and PPSSPP and commits the regenerated files; `reap-scan apps scan <app> --reviewed` then
  reproduces each. Each regenerated file changes by its `format` line and nothing else.
- **Determinism:** the same commit gives byte-identical stored-scan text; lines end in LF on every OS.
- **No line numbers in the stored scan;** `where` is for the report only, with an entry for `build`,
  `version`, `input`, every place and every key.
- **Values as the app writes them:** SharedPreferences writes a boolean as `true`/`false`, an int or long as its
  digits, a string as its text; a list value is a string even when numeric (`"1"`); a picked folder is a
  one-element string set, which `picker_uri` covers. A key's default is the screen's `android:defaultValue`
  where the screen gives one, else the code's literal where the code gives one, else none. A computed default
  (`Build.SUPPORTED_64_BIT_ABIS…`, a first-start write) is not a default: the mapping notes it.
- **No network in tests.** The scanner's tests run on a made-up tree; CLI and compare tests use fakes.
- **The earlier project's file** `retro-emulation-scripts/discovered/apps/melonds.json` is read only through a
  summarising script run with `python3 -I` from a directory outside that repository, passing the path as an
  argument; facts only, nothing copied into reap's data (memory `reference-projects-not-patterns`).
- **Python:** run the whole suite on both supported versions: `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`.
- **Git:** work on branch `melonds-scanner`, not `main`. Each implementer subagent (Opus) commits its own work
  on that branch without asking. The user's standing words for this repo: "sub agents should commit on their
  own in this repo and don't prompt me". Quote them in each implementer's brief. Short messages, no trailers.
  Merging into `main`, pushing, or opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **A preference element whose class the scanner doesn't know** (a new Android widget, a new custom class
   with no `persist…` call and no readable parent). It must be a scanner problem naming the screen file, never a
   key with a guessed type or a key silently dropped. Tests in Task 2, `test_an_unknown_preference_element_is_a_scanner_problem`
   and `test_a_custom_preference_class_is_read_for_what_it_persists`.
2. **A screen the discovery misses** (a fragment that names no `R.xml` screen and includes none, an
   `ms_includedPrefScreen` that isn't `xml/<name>`). The scanner must stop, not read fewer screens: a key behind an unread screen would show
   as Gone on the next release. Tests in Task 2, `test_screens_are_found_from_the_main_screen_through_fragments_and_includes`
   and `test_a_fragment_naming_no_screen_is_a_scanner_problem`.
3. **A preference read by a name the scanner can't resolve** (a variable, a constant it doesn't read). A scanner
   problem naming file and line, never a key missed. Test in Task 2, `test_a_key_named_by_a_constant_resolves_and_an_unknown_one_is_a_scanner_problem`.
4. **The saves rule changing** (the unscanned-ROM fallback or the switch-then-pick order). Every token the
   `saves` place rests on is required, so a reshaped `getSaveFileDirectory` is a scanner problem, not a place
   that silently keeps its old `at`. Tests in Task 2, `test_a_changed_saves_rule_is_a_scanner_problem` and
   `test_a_states_default_that_disagrees_with_the_screen_is_a_scanner_problem`.
5. **A BIOS file the verifier adds, renames or resizes.** `holds` is read from the verifier's table and its
   per-file functions, so a new entry is Changed and a function with no size rule and no `isFile` check is a
   scanner problem. Test in Task 2, `test_a_bios_file_function_with_no_size_rule_is_a_scanner_problem`; and the
   schema side, `test_a_bios_folder_may_say_what_it_holds` in Task 1.

## Run outcome

Run on 2026-10-16 on branch `melonds-scanner`; the run record is `tasks/2026-10-16-melonds-scanner-run.md`, and
each task file holds its detail. The code below didn't apply verbatim: the pre-flight's findings became the
controller's rulings in the task briefs, and the three task reviews and the final whole-branch review found the
rest. Every correction is listed with the commit that carries it. Not corrected: the design view's defaults
count (pre-flight M-4, 61 for 60), recorded for the user in Task 3's task file.

- Pre-flight I-1: the `sram` line of the layout test has no trailing comma, since it sorts last: `dc81358`.
- Pre-flight I-2: `_BIOS_FUNCTION` matches any `fun`, so `getDSiNandStatus`'s body ends at the next function:
  `0077b3b`.
- Pre-flight I-3: `_CALL` and `_argument`; a getter or setter call neither strict pattern reads is a scanner
  problem: `0077b3b`.
- Pre-flight I-4: the unreached-screen test asserts `label is None`, since the repository's getter keeps the key:
  `0077b3b`.
- Pre-flight I-5: the release workflow also assembles `playStoreProd`, so `_build` requires `gitHubProd` among the
  variants: `0077b3b`.
- Pre-flight M-1: the `first_run` bullet's anchor spans a line wrap, so the insertion is rewrapped: `dc81358`.
- Pre-flight M-2: the formats sentence's `preferences` code span gets its opening backtick back: `dc81358`.
- Pre-flight M-3: Task 3's comparison groups corrected by measurement (16 `string` → `enum`, 7 untyped;
  `rom_sorting_mode`'s default the same on both sides): `3e58841`.
- Task 1's review, no fix round: its minors, the `first_run` wording and item 4's styling, in `3e58841`; the
  `holds` duplicate message in `2cc90d9`.
- Task 2's fix round: code keys read per call, not per line; a Float call is a scanner problem; architecture.md's
  `cpp` cell names who uses it: `70be093`. Its minor, the Release rules row naming melonDS's rule: `3e58841`.
- Task 3's fix round: the WatermelonDS Starting-facts row marked as from melonDS's research; the hotkeys note
  keeps melonDS; the Release rules reason settled: `e129a97`.
- Final review I-1: `app:fragment` is followed, and a fragment that names no screen, opened from an element that
  stores its own key and making a getter or setter call, is that key's editor, read as a code file: `2cc90d9`.
- Final review I-2: the saves rule's ROM branch must return `getRomParentDirectory(rom)`, whose body is pinned:
  `2cc90d9`.
- Final review M-2: `sram_dir`'s directory pick with a persisted grant, and the three getters behind `at: none`,
  are pinned: `2cc90d9`.
- Final review M-3: an `applicationIdSuffix` on the released flavors or build type is a scanner problem:
  `2cc90d9`.
- Final review M-4, with the ledger's ride-alongs: `_LIBRARY`'s comment; a custom class's error names its screen;
  `cpp`'s docstring: `2cc90d9`.
- Final review M-5 to M-10: the `preferences` format sentence, the DSi sizes, "hotkey actions", Task 3's mapping
  note, Tasks 1's and 2's end states, and spec feature 13 naming what a BIOS folder holds: this section's commit.

---

### Task 1: Schema `format` 5, and RetroArch, ES-DE and PPSSPP re-accepted

**Files:**
- Modify: `src/reap/appdata.py` (`FORMAT`, `WHENS`, `Alternative`, `Mover`, a new `BiosFile`, `Place`, `Facts`,
  the JSON forms, `_mover_from`, `_place_from`)
- Modify: `src/reap/scan/compare.py` (the place diff fields)
- Modify: `tests/test_appdata.py`, `tests/test_scan_compare.py`, `tests/test_scan_cli.py`
- Modify: `docs/topics/scanning.md`, `docs/topics/writing.md`
- Regenerate (by `accept`, network): `src/reap/data/apps/retroarch.scan.json`, `src/reap/data/apps/esde.scan.json`,
  `src/reap/data/apps/ppsspp.scan.json`
- Create: `tasks/2026-10-15-melonds-scanner-task-1-format-5.md`

**Interfaces:**
- Produces, in `reap.appdata`:
  - `FORMAT = 5`; `WHENS = ("always", "path_access", "key", "in_roms", "fallback")`
  - `Alternative(base, path=None, when="always", volume="primary", sdk=None, if_=())`: `when="in_roms"` only
    with `base="beside_rom"`
  - `Mover(by, file=None, key=None, name=None, kept=None, to=None, needs=())`: `needs` is a tuple of
    `Condition`, only on `picker` and `first_run`
  - `BiosFile(name, sizes=None)`: `sizes` a tuple of positive ints, or `None`
  - `Place(kind, purpose=None, format=None, keys_from=None, takes=None, keeps_foreign=None, scope=None, layering=None, at=(), moved_by=(), marker=None, holds=None)`:
    `holds` only on a folder with `purpose="bios"`
  - `Facts` refuses: an `in_roms` alternative in an app with no `purpose: roms` place; a `needs` condition
    naming a file that isn't a file place
  - `dump_stored` writes `needs` after `to`, `holds` after `marker`, each `holds` entry as `{"name": …}` or
    `{"name": …, "sizes": […]}`
- Produces, in `reap.scan.compare`: `holds` in a place's Changed fields.
- Consumed by Task 2 (the scanner builds these) and Task 3 (the CLI, unchanged, stores them).

- [ ] **Step 1: Write the failing tests**

In `tests/test_appdata.py`, add `BiosFile` to the import list (after `Alternative`), and add to `PLACES`, after
the `"memstick"` entry:

```python
    "bios_dsi": Place(
        "folder",
        purpose="bios",
        at=(Alternative("none"),),
        moved_by=(Mover("picker", kept="grant"),),
        marker="nand.bin",
        holds=(BiosFile("bios7.bin", (65536,)), BiosFile("firmware.bin", (131072,)), BiosFile("nand.bin")),
    ),
    "sram": Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=(Condition(CFG, ("use_rom_dir",), "false"),)),),
    ),
```

Add to `KEYS`, after the `recent{n}` key:

```python
    Key(CFG, ("bios_dir",), "picker_uri", label="DS BIOS directory"),
```

In `test_the_stored_scan_is_laid_out_for_diffs`, change the first assertion's format line to `'  "format": 5,'`
and add these assertions after the `memstick` place assertion:

```python
    assert (
        '    "bios_dsi": {"kind": "folder", "purpose": "bios", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], '
        '"marker": "nand.bin", "holds": [{"name": "bios7.bin", "sizes": [65536]}, {"name": "firmware.bin", "sizes": [131072]}, {"name": "nand.bin"}]},'
    ) in lines
    assert (
        '    "sram": {"kind": "folder", "purpose": "saves", "at": [{"base": "beside_rom", "when": "in_roms"}, {"base": "app_external", "path": "saves", "when": "always"}], '
        '"moved_by": [{"by": "picker", "kept": "grant", "needs": [{"file": "retroarch.cfg", "key": ["use_rom_dir"], "is": "false"}]}]},'
    ) in lines
    assert '    {"file": "retroarch.cfg", "key": ["bios_dir"], "type": "picker_uri", "label": "DS BIOS directory"},' in lines
```

In `test_another_format_version_is_refused`, change `.replace('"format": 4', '"format": 3')` to
`.replace('"format": 5', '"format": 4')` and `match="format 3.*accept"` to `match="format 4.*accept"`.

Add these tests after `test_keeps_foreign_is_written_only_when_stated`:

```python
def test_in_roms_is_for_a_beside_rom_alternative_of_an_app_with_a_roms_place():
    assert Alternative("beside_rom", when="in_roms").when == "in_roms"
    with pytest.raises(ValueError, match="in_roms"):
        Alternative("shared", "saves", when="in_roms")
    saves = Place("folder", purpose="saves", at=(Alternative("beside_rom", when="in_roms"),))
    with pytest.raises(ValueError, match="no roms place"):
        Facts(FACTS.build, "1", {"saves": saves}, None, ())
    Facts(FACTS.build, "1", {"saves": saves, "roms": PLACES["roms"]}, None, ())


def test_a_picker_or_first_run_mover_may_need_a_key_first():
    needs = (Condition(CFG, ("use_rom_dir",), "false"),)
    mover = Mover("picker", kept="grant", needs=needs)
    assert place_json(Place("folder", at=(Alternative("none"),), moved_by=(mover,)))["moved_by"] == [
        {"by": "picker", "kept": "grant", "needs": [{"file": CFG, "key": ["use_rom_dir"], "is": "false"}]}
    ]
    assert "needs" not in place_json(Place("folder", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)))["moved_by"][0]
    Mover("first_run", to="app_external", needs=needs)
    with pytest.raises(ValueError, match="only a picker or first_run mover needs"):
        Mover("preference", name="x", needs=needs)
    with pytest.raises(ValueError, match="isn't a file place"):
        Facts(FACTS.build, "1", {"d": Place("folder", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant", needs=(Condition("gone.cfg", ("k",), "1"),)),))}, None, ())


def test_a_bios_folder_may_say_what_it_holds():
    holds = (BiosFile("bios7.bin", (16384,)), BiosFile("firmware.bin", (131072, 262144, 524288)), BiosFile("nand.bin"))
    place = Place("folder", purpose="bios", at=(Alternative("none"),), holds=holds)
    assert place_json(place)["holds"] == [
        {"name": "bios7.bin", "sizes": [16384]},
        {"name": "firmware.bin", "sizes": [131072, 262144, 524288]},
        {"name": "nand.bin"},
    ]
    assert list(place_json(place)) == ["kind", "purpose", "at", "moved_by", "holds"]
    assert "holds" not in place_json(PLACES["roms"])
    with pytest.raises(ValueError, match="only a bios folder says what it holds"):
        Place("folder", purpose="saves", at=(Alternative("none"),), holds=holds)
    with pytest.raises(ValueError, match="only a bios folder says what it holds"):
        Place("file", at=(Alternative("none"),), holds=holds)
    with pytest.raises(ValueError, match="at least one file"):
        Place("folder", purpose="bios", at=(Alternative("none"),), holds=())
    with pytest.raises(ValueError, match="listed twice"):
        Place("folder", purpose="bios", at=(Alternative("none"),), holds=(BiosFile("bios7.bin"), BiosFile("bios7.bin", (1,))))
    with pytest.raises(ValueError, match="sizes"):
        BiosFile("bios7.bin", (0,))
    with pytest.raises(ValueError, match="name"):
        BiosFile("")
    text = dump_stored(StoredScan("retroarch", SOURCE, Facts(FACTS.build, "1", {"bios_ds": place}, None, ())))
    assert '"holds": [{"name": "bios7.bin", "sizes": [16384]}, {"name": "firmware.bin", "sizes": [131072, 262144, 524288]}, {"name": "nand.bin"}]' in text
```

In `tests/test_scan_compare.py`, add at the end of the file:

```python
def test_a_changed_holds_is_reported():
    ds = Place("folder", purpose="bios", at=(Alternative("none"),), holds=(BiosFile("bios7.bin", (16384,)),))
    where = {key_item("a.cfg", ("speed",)): "Config.cpp:15", place_item("a.cfg"): "Paths.java:3", place_item("bios_ds"): "Verifier.kt:9", "build": "b:1", "version": "v:1"}
    before = Scan(Facts(BUILD, "1.0", {"a.cfg": FILE, "bios_ds": ds}, None, (Key("a.cfg", ("speed",), "int", "1"),)), where)
    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), before.facts)
    grown = replace(ds, holds=(BiosFile("bios7.bin", (16384,)), BiosFile("bios9.bin", (4096,))))
    after = Scan(Facts(BUILD, "1.0", {"a.cfg": FILE, "bios_ds": grown}, None, (Key("a.cfg", ("speed",), "int", "1"),)), where)
    assert compare("app", "v2", "c2c2c2c2", stored, after, set()).changed == [
        'place bios_ds: holds [{"name": "bios7.bin", "sizes": [16384]}] -> [{"name": "bios7.bin", "sizes": [16384]}, {"name": "bios9.bin", "sizes": [4096]}] (Verifier.kt:9)',
    ]
```

and add `BiosFile` to that file's `reap.appdata` import list (it already imports `Alternative`, `Facts`, `Key`,
`Place`, `Scan`, `Source`, `StoredScan`, `key_item`, `place_item`, and `replace` from `dataclasses`; add what is
missing).

In `tests/test_scan_cli.py`, `test_accept_again_replaces_a_stored_scan_in_another_format`, change
`.replace('"format": 4,', '"format": 3,')` to `.replace('"format": 5,', '"format": 4,')` and the regex
`format 3.*accept the app again` to `format 4.*accept the app again`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_cli.py`
Expected: failures: `BiosFile` can't be imported (the collection error fails each file); once the import is
stubbed, the new tests fail on `in_roms`, `needs`, `holds` and the format line.

- [ ] **Step 3: Write the implementation in `src/reap/appdata.py`**

Change `FORMAT = 4` to `FORMAT = 5`. Change `WHENS` to:

```python
WHENS = ("always", "path_access", "key", "in_roms", "fallback")
```

In `Alternative.__post_init__`, after the `when: key` check, add:

```python
        if self.when == "in_roms" and self.base != "beside_rom":
            raise ValueError("when: in_roms is for a beside_rom alternative: the game is under the app's roms place")
```

Replace `Mover` with:

```python
@dataclass(frozen=True)
class Mover:
    """How a place can be changed (docs/topics/scanning.md#places)."""

    by: str
    file: str | None = None
    key: tuple[str, ...] | None = None
    name: str | None = None
    kept: str | None = None
    to: str | None = None
    needs: tuple[Condition, ...] = ()

    def __post_init__(self) -> None:
        _check("by", self.by, MOVED_BY)
        if self.by == "picker":
            _check("kept", self.kept, KEPT)
        elif self.kept is not None:
            raise ValueError("only a picker mover has kept")
        if self.to is not None and self.by != "first_run":
            raise ValueError("only a first_run mover has to: the one base a fixed choice leads to")
        if self.needs and self.by not in ("picker", "first_run"):
            raise ValueError("only a picker or first_run mover needs a key's value first")
        needs_key = self.by == "key" or self.kept == "key"
        if (self.file is not None, self.key is not None) != (needs_key, needs_key):
            raise ValueError(f"a {self.by} mover {'needs' if needs_key else 'takes no'} file and key")
        needs_name = self.by in ("preference", "launcher")
        if needs_name != (self.name is not None):
            raise ValueError(f"a {self.by} mover {'needs' if needs_name else 'takes no'} name")
        if self.key is not None:
            object.__setattr__(self, "key", _path(self.key))
        object.__setattr__(self, "needs", tuple(self.needs))
```

Before `class Place`, add:

```python
@dataclass(frozen=True)
class BiosFile:
    """A file a bios folder must hold: its name, and the sizes in bytes the app accepts (None: any size)."""

    name: str
    sizes: tuple[int, ...] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("a bios file has a name")
        if self.sizes is not None:
            sizes = tuple(self.sizes)
            if not sizes or any(not isinstance(size, int) or isinstance(size, bool) or size <= 0 for size in sizes):
                raise ValueError(f"{self.name}: sizes are positive byte counts, not {self.sizes!r}")
            object.__setattr__(self, "sizes", sizes)
```

In `Place`, add the field `holds: tuple[BiosFile, ...] | None = None` after `marker`, and at the end of
`Place.__post_init__` add:

```python
        if self.holds is not None:
            if self.kind != "folder" or self.purpose != "bios":
                raise ValueError("only a bios folder says what it holds")
            holds = tuple(self.holds)
            if not holds:
                raise ValueError("holds lists at least one file")
            names = [entry.name for entry in holds]
            if len(set(names)) != len(names):
                raise ValueError(f"holds: a file is listed twice ({', '.join(name for name in names if names.count(name) > 1)})")
            object.__setattr__(self, "holds", holds)
```

In `Facts.__post_init__`, inside the `for alternative in place.at:` loop, after the `for condition in
alternative.if_:` block, add:

```python
                if alternative.when == "in_roms" and not any(other.purpose == "roms" for other in self.places.values()):
                    raise ValueError(f"place {name}: when in_roms, but the app has no roms place")
```

and inside the `for mover in place.moved_by:` loop, before the `mover.to` checks, add:

```python
                for condition in mover.needs:
                    if condition.file not in files:
                        raise ValueError(f"place {name}: the mover's needs name {condition.file}, which isn't a file place")
```

In the writing section, replace `_mover_json` with:

```python
def _mover_json(c: Mover) -> dict[str, Any]:
    return _drop_none(
        [
            ("by", c.by),
            ("file", c.file),
            ("key", list(c.key) if c.key else None),
            ("name", c.name),
            ("kept", c.kept),
            ("to", c.to),
            ("needs", [_condition_json(n) for n in c.needs] if c.needs else None),
        ]
    )


def _bios_file_json(h: BiosFile) -> dict[str, Any]:
    return _drop_none([("name", h.name), ("sizes", list(h.sizes) if h.sizes is not None else None)])
```

and in `place_json` add, after the `("marker", p.marker)` pair:

```python
            ("holds", [_bios_file_json(h) for h in p.holds] if p.holds is not None else None),
```

In the reading section, replace `_mover_from` and `_place_from` with:

```python
def _mover_from(data: dict[str, Any]) -> Mover:
    data = dict(data)
    key = data.pop("key", None)
    needs = tuple(_condition_from(c) for c in data.pop("needs", []))
    return Mover(**data, key=tuple(key) if key else None, needs=needs)


def _bios_file_from(data: dict[str, Any]) -> BiosFile:
    return BiosFile(data["name"], tuple(data["sizes"]) if "sizes" in data else None)


def _place_from(data: dict[str, Any]) -> Place:
    data = dict(data)
    at = tuple(_alternative_from(a) for a in data.pop("at", []))
    moved_by = tuple(_mover_from(c) for c in data.pop("moved_by", []))
    holds = data.pop("holds", None)
    return Place(**data, at=at, moved_by=moved_by, holds=tuple(_bios_file_from(h) for h in holds) if holds is not None else None)
```

- [ ] **Step 4: Write the implementation in `src/reap/scan/compare.py`**

In `_place_diff`, change the `fields` tuple to:

```python
    fields = ("kind", "purpose", "format", "keys_from", "takes", "keeps_foreign", "scope", "layering", "at", "moved_by", "marker", "holds")
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_cli.py tests/test_scan_retroarch.py tests/test_scan_esde.py tests/test_scan_ppsspp.py`
Expected: all pass. `tests/test_appdata.py::test_every_shipped_stored_scan_and_mapping_loads` fails until Step 9
re-accepts the three apps (their files still say `"format": 4`); that one failure is expected here.

- [ ] **Step 6: Update `docs/topics/scanning.md`**

Each edit names the text it replaces; wrap to the file's width.

1. The `format` row of the field table: ``the schema version, `4`.`` becomes ``the schema version, `5`.``.
2. The `picker_uri` row of the type table becomes: ``| `picker_uri` | a folder or file you pick, kept as the picker's URI. melonDS keeps each pick as a one-element string set in its preferences, which the `preferences` encoder owns. Writing it grants nothing ([writing.md](writing.md#moving-a-place-to-your-folder)) |``.
3. In the sentence that lists the formats (``Each place has a `kind`, `folder` or `file`. A file that holds keys also has its `format`: …``), the `preferences` entry becomes: ``preferences` (private SharedPreferences or DataStore, each key in the element Android uses: `boolean`, `int`, `long`, `string` or `set`; reap's `int` covers a `long`, and the encoder owns the element)``.
4. In the `when` list under `at`, after the `key` bullet, add: ``     - `in_roms`: the game is under the app's `roms` place. melonDS saves beside a ROM it found by scanning its ROM folder, and in its `Android/data` folder otherwise;``.
5. The `picker` bullet under `moved_by` gains, before its final semicolon: ``. A picker mover may carry `needs`, conditions (`file`, `key`, `is`, as under `if`) that must hold before the pick takes effect: melonDS's saves folder can be picked once `use_rom_dir` is `false```; the `first_run` bullet gains ``, and may carry `needs` the same way`` before ``: PPSSPP's "Skip for now"``.
6. The bold lead ``**Three facts describe where a place is and how it moves:**`` becomes ``**Four facts describe where a place is, how it moves, and what it must hold:**``, and after item 3 (`marker`) add item 4: ``4. **`holds`**, for a `bios` folder: the files the app looks for in it, each by `name` with the `sizes` in bytes the app accepts, or no `sizes` where any file of that name will do. BIOS placement copies these in. melonDS's DS folder holds `bios7.bin` (16 KiB), `bios9.bin` (4 KiB) and `firmware.bin` (128, 256 or 512 KiB); its DSi folder holds the same three names at other sizes, plus `nand.bin`.``
7. In "The cases behind it", replace the melonDS line (``- melonDS keeps saves beside the ROM (`beside_rom`) unless you pick a folder. It has two BIOS folders, for DS and DSi, each picked, so one purpose can take more than one place;``) with three lines: ``- melonDS has no data folder. Its ROM folder and its two BIOS folders (DS and DSi: one purpose, two places, each with its `holds`) are each picked in Android's folder picker and kept in the grant table; `nand.bin` marks the DSi folder, and nothing but file sizes tells the DS folder from it;``, ``- melonDS saves beside a ROM it found under its ROM folder (`beside_rom`, `when: in_roms`) and in `Android/data/<pkg>/files/saves` for a ROM launched from elsewhere; a picked saves folder takes effect once "Save next to ROM file" is off (a `picker` mover with `needs`); save states follow the saves folder unless a private preference moves them;`` and ``- melonDS keeps every key in private SharedPreferences, so its settings reach it by hand; its picks live in those keys as `picker_uri` and in the grant table;``.
8. In "The app scan", step 4, the place line of the Changed list becomes: ``     - a place's kind, format, purpose, `keeps_foreign`, `at`, `moved_by`, marker, `holds`, scope, `keys_from`, `takes` or layering Changed;``.
9. In RetroArch's abridged example, ``"format": 4,`` becomes ``"format": 5,``.

- [ ] **Step 7: Update `docs/topics/writing.md`**

1. In "Where a place is now", after the "Moved privately" bullet and its sub-list, add a bullet: ``- **With a condition reap can't read,** a `when: key` or a mover's `needs` on a key in a private file: reap can't tell whether it holds. It looks for the place's `marker` as for a place moved privately, and where there is none it lists what to do, once for each value, and records it.``
2. In "Where a place is now", before the "Moved by a key reap can read" bullet, add: ``- **Beside the ROM for games under the ROM place** (`beside_rom`, `when: in_roms`): each game's own folder for a game under the app's `roms` place, and the next alternative for any other game. `plan` says both.``
3. In "Moving a place to your folder", the `picker` row's "what reap does" cell becomes: ``an instruction: pick your folder in the app. Where the mover `needs` a key's value first, the instruction says what to set before picking. reap creates the folder first, and where the pick is kept in the grant table it reads the pick back afterwards``.

- [ ] **Step 8: Run the docs tests**

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [ ] **Step 9: Re-accept RetroArch, ES-DE and PPSSPP (network)**

Run, from the worktree root: `uv run reap-scan apps accept retroarch`
Expected: a note on stderr that the stored scan couldn't be read (format 4, not 5) and is being replaced, then
`retroarch: accepted v1.22.2 (69a4f0e): 5541 keys in 17 places`.

Run: `uv run reap-scan apps accept esde`
Expected: the same note, then `esde: accepted v3.5.0 (50e4b60): 204 keys in 6 places`.

Run: `uv run reap-scan apps accept ppsspp`
Expected: the same note, then `ppsspp: accepted v1.20.4 (fa50bb1): 885 keys in 7 places`.

Run: `uv run reap-scan apps scan retroarch --reviewed`, `uv run reap-scan apps scan esde --reviewed` and
`uv run reap-scan apps scan ppsspp --reviewed`
Expected: each prints `<app> <release>: reproduces the stored scan`, exit 0.

Run: `git diff --stat src/reap/data/apps/`
Expected: three files, each `1 insertion(+), 1 deletion(-)`: the `"format"` line and nothing else. If anything
else differs, stop and report: the schema change leaked into a stored app's facts.

- [ ] **Step 10: Write your task file and run the whole suite on both Pythons**

Write `tasks/2026-10-15-melonds-scanner-task-1-format-5.md` in the repo's task-file shape (see
`tasks/2026-10-15-ppsspp-scanner-task-1-format-3.md`; stamps from `date "+%Y-%m-%d %H:%M %Z"`), with Step 9's
output lines.

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; B + 4 new tests passed, 1 skipped (615 or 616).

- [ ] **Step 11: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/appdata.py src/reap/scan/compare.py tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_cli.py docs/topics/scanning.md docs/topics/writing.md src/reap/data/apps/retroarch.scan.json src/reap/data/apps/esde.scan.json src/reap/data/apps/ppsspp.scan.json tasks/2026-10-15-melonds-scanner-task-1-format-5.md
git commit -m "feat: stored scan format 5: saves beside scanned ROMs, a mover's needs, what a BIOS folder holds, picked files"
```

### Task 2: melonDS's scanner

**Files:**
- Create: `src/reap/scan/apps/melonds.py`
- Modify: `src/reap/scan/apps/__init__.py` (register `melonds`)
- Create: `tests/test_scan_melonds.py`
- Modify: `docs/architecture.md` (the `scan/apps/` Modules row, the Testing seams row)
- Create: `tasks/2026-10-15-melonds-scanner-task-2-scanner.md`

**Interfaces:**
- Consumes: `reap.appdata` at format 5 (Task 1): `Alternative`, `BiosFile`, `Build`, `Condition`, `Facts`,
  `Input`, `Key`, `Mover`, `Place`, `Scan`, `key_item`, `place_item`; `ScanError`; `find` from
  `reap.scan.apps.cpp`; `GitCache`, `Release`, `highest_tag`.
- Produces: `reap.scan.apps.melonds` with `SOURCE`, the file constants, `FLAVOR = "gitHubProd"`,
  `BIOS_PLACES = {"DS": "bios_ds", "DSi": "bios_dsi"}`, `newest(cache) -> Release`, `scan(read) -> Scan`,
  `is_secret(name)`; and `SCANNERS["melonds"]`.
- **How it reads:** screens are found from `pref_main.xml` through each `android:fragment`'s Kotlin file
  (`R.xml.<name>`) and each `app:ms_includedPrefScreen`; a `gitHub` screen replaces `main`'s of the same name.
  A fragment that names no `R.xml` screen is a scanner problem unless its element also includes one (melonDS's
  rewind switch). A screen key's type is its element's class: Android's `SwitchPreference` (bool), `ListPreference` (enum),
  `SeekBarPreference` (int), `EditTextPreference` (string), the library `MasterSwitchPreference` (bool); a custom
  class is read for its `persistStringSet(` (picker_uri), `persistInt(`, `persistString(` or `persistBoolean(`
  call, else for the class it extends. A plain `Preference` row stores nothing. Code keys come from the five
  classes that read or write a preference by name, with a key given as a constant resolved from `const val`
  lines. The default-file place is named after the package; the second file after `getSharedPreferences(…)`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_scan_melonds.py`:

```python
import pytest

from reap.appdata import Alternative, BiosFile, Condition, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, melonds

PREFS = "me.magnum.melonds_preferences.xml"
GITHUB = "preferences-github.xml"
XML = "app/src/main/res/xml/"
GITHUB_XML = "app/src/gitHub/res/xml/"
FRAGMENTS = "app/src/main/java/me/magnum/melonds/ui/settings/fragments/"
PREFERENCES = "app/src/main/java/me/magnum/melonds/ui/settings/preferences/"

APP_CONFIG_KT = """\
object AppConfig {
    const val compileSdkVersion = 36
    const val targetSdkVersion = compileSdkVersion
    const val minSdkVersion = 24
    const val ndkVersion = "28.0.13004108"

    const val versionCode = 40
    const val versionName = "2.0.1"
}
"""

GRADLE_KTS = """\
plugins {
    id("com.android.application")
}

android {
    namespace = "me.magnum.melonds"
    compileSdk = AppConfig.compileSdkVersion
    defaultConfig {
        applicationId = "me.magnum.melonds"
        minSdk = AppConfig.minSdkVersion
        targetSdk = AppConfig.targetSdkVersion
        versionCode = AppConfig.versionCode
        versionName = AppConfig.versionName
    }
    flavorDimensions.add("version")
    flavorDimensions.add("build")
    productFlavors {
        create("playStore") {
            dimension = "version"
        }
        create("gitHub") {
            dimension = "version"
            isDefault = true
        }
        create("prod") {
            dimension = "build"
            isDefault = true
        }
        create("nightly") {
            dimension = "build"
            applicationIdSuffix = ".nightly"
        }
    }
}
"""

WORKFLOW = """\
      - name: Build
        run: |
          chmod +x ./gradlew
          ./gradlew :app:assembleGitHubProdRelease
      - name: Create GitHub Release
        with:
          artifacts: app/build/outputs/apk/gitHubProd/release/app-gitHub-prod-release.apk
"""

HEAD = """\
<?xml version="1.0" encoding="utf-8"?>
<PreferenceScreen
        xmlns:android="http://schemas.android.com/apk/res/android"
        xmlns:app="http://schemas.android.com/apk/res-auto">
"""

PREF_MAIN = HEAD + """\
    <Preference
            android:title="@string/category_general"
            android:fragment="me.magnum.melonds.ui.settings.fragments.GeneralPreferencesFragment" />
    <Preference
            android:title="@string/category_roms"
            android:fragment="me.magnum.melonds.ui.settings.fragments.RomsPreferencesFragment" />
    <Preference
            android:title="@string/category_save_files"
            android:fragment="me.magnum.melonds.ui.settings.fragments.SaveFilesPreferencesFragment" />
    <Preference
            android:title="@string/category_system"
            android:fragment="me.magnum.melonds.ui.settings.fragments.SystemPreferencesFragment" />
</PreferenceScreen>
"""

PREF_GENERAL = HEAD + """\
    <ListPreference
            android:key="theme"
            android:title="@string/theme"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/theme_options"
            android:entryValues="@array/theme_values"
            android:defaultValue="light" />

    <com.smp.masterswitchpreference.MasterSwitchPreference
            android:key="enable_rewind"
            android:title="@string/rewind"
            app:iconSpaceReserved="false"
            android:fragment="me.magnum.melonds.ui.settings.fragments.RewindPreferencesFragment"
            android:defaultValue="false"
            app:ms_includedPrefScreen="xml/pref_rewind" />

    <Preference
            android:key="backup_settings"
            android:title="@string/backup_settings"
            app:isPreferenceVisible="@bool/settings_backup_restore_enabled"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
"""

PREF_REWIND = HEAD + """\
    <SeekBarPreference
            android:key="rewind_period"
            android:title="@string/rewind_period"
            app:iconSpaceReserved="false"
            android:defaultValue="10"
            app:min="1"
            android:max="60" />
</PreferenceScreen>
"""

PREF_ROMS = HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="rom_search_dirs"
            android:title="@string/rom_search_directory"
            app:iconSpaceReserved="false"
            app:selection="multi"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <SeekBarPreference
            android:key="rom_cache_max_size"
            android:title="@string/max_rom_cache_size"
            app:iconSpaceReserved="false"
            android:defaultValue="3"
            app:min="0"
            android:max="6" />

    <Preference
            android:key="rom_cache_clear"
            android:title="@string/clear_extracted_rom_cache"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
"""

PREF_SAVE_FILES = HEAD + """\
    <SwitchPreference
            android:key="use_rom_dir"
            android:title="@string/save_next_rom"
            app:iconSpaceReserved="false"
            android:defaultValue="true"
            android:disableDependentsState="true" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="sram_dir"
            android:title="@string/save_file_directory"
            android:dependency="use_rom_dir"
            app:iconSpaceReserved="false"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <ListPreference
            android:key="save_state_location"
            android:title="@string/save_state_location"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/save_state_locations"
            android:entryValues="@array/save_state_location_values"
            android:defaultValue="save_dir" />
</PreferenceScreen>
"""

PREF_SYSTEM = HEAD + """\
    <SwitchPreference
            android:key="enable_jit"
            android:title="@string/jit"
            app:iconSpaceReserved="false"
            android:defaultValue="true" />

    <Preference
            android:title="@string/custom_firmware"
            android:fragment="me.magnum.melonds.ui.settings.fragments.CustomFirmwarePreferencesFragment" />

    <Preference
            android:title="@string/internal_firmware_settings"
            android:fragment="me.magnum.melonds.ui.settings.fragments.FirmwarePreferencesFragment" />
</PreferenceScreen>
"""

PREF_CUSTOM_FIRMWARE = HEAD + """\
    <SwitchPreference
            android:key="use_custom_bios"
            android:title="@string/use_custom_bios"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />

    <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
            android:key="bios_dir"
            android:title="@string/bios_directory"
            app:iconSpaceReserved="false"
            app:consoleType="ds" />

    <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
            android:key="dsi_bios_dir"
            android:title="@string/dsi_bios_directory"
            app:iconSpaceReserved="false"
            app:consoleType="dsi" />
</PreferenceScreen>
"""

PREF_FIRMWARE = HEAD + """\
    <EditTextPreference
            android:key="firmware_settings_nickname"
            android:title="@string/firmware_nickname"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:defaultValue="Player" />

    <ListPreference
            android:key="firmware_settings_language"
            android:title="@string/firmware_language"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/firmware_settings_language_options"
            android:entryValues="@array/firmware_settings_language_values"
            android:defaultValue="1" />

    <me.magnum.melonds.ui.settings.preferences.FirmwareColourPickerPreference
            android:key="firmware_settings_colour"
            android:title="@string/firmware_favourite_colour"
            app:iconSpaceReserved="false" />

    <me.magnum.melonds.ui.settings.preferences.MacAddressPreference
            android:key="internal_mac_address"
            android:title="@string/mac_address"
            app:iconSpaceReserved="false"/>
</PreferenceScreen>
"""

PREF_UPDATES_MAIN = """\
<?xml version="1.0" encoding="utf-8"?>
<PreferenceScreen>
    <!-- Empty on purpose since not all builds have update options -->
</PreferenceScreen>
"""

PREF_UPDATES_GITHUB = HEAD + """\
    <SwitchPreference
        android:key="github_check_for_updates"
        android:title="@string/check_for_updates"
        app:iconSpaceReserved="false"
        android:defaultValue="true" />
</PreferenceScreen>
"""


def fragment(name, screen, extra=""):
    return f"""\
package me.magnum.melonds.ui.settings.fragments

class {name} : PreferenceFragmentCompat() {{
    override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {{
        setPreferencesFromResource(R.xml.{screen}, rootKey)
{extra}    }}
}}
"""


REWIND_FRAGMENT_KT = """\
package me.magnum.melonds.ui.settings.fragments

class RewindPreferencesFragment : MasterSwitchPreferenceFragment(), PreferenceFragmentTitleProvider {
    override fun getTitle() = getString(R.string.rewind)
}
"""

ARRAYS_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string-array name="theme_values">
        <item>light</item>
        <item>dark</item>
        <item>system</item>
    </string-array>
    <string-array name="save_state_location_values">
        <item>save_dir</item>
        <item>rom_dir</item>
        <item>internal_dir</item>
    </string-array>
    <string-array name="firmware_settings_language_values">
        <item>1</item>
        <item>2</item>
        <item>0</item>
    </string-array>
</resources>
"""

STRINGS_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="theme">Theme</string>
    <string name="rewind">Rewind</string>
    <string name="rewind_period">Rewind period</string>
    <string name="backup_settings">Backup settings</string>
    <string name="rom_search_directory">ROM search directory</string>
    <string name="max_rom_cache_size">Maximum ROM cache size</string>
    <string name="clear_extracted_rom_cache">Clear extracted ROM cache</string>
    <string name="save_next_rom">Save next to ROM file</string>
    <string name="save_file_directory">Save file directory</string>
    <string name="save_state_location">Save state location</string>
    <string name="jit">JIT</string>
    <string name="use_custom_bios">Use custom BIOS/firmware</string>
    <string name="bios_directory">DS BIOS directory</string>
    <string name="dsi_bios_directory">DSi BIOS directory</string>
    <string name="firmware_nickname">Nickname</string>
    <string name="firmware_language">Language</string>
    <string name="firmware_favourite_colour">Favourite colour</string>
    <string name="mac_address">MAC address</string>
    <string name="check_for_updates">Check for updates</string>
    <string name="theme_option_light">Light</string>
    <string name="theme_option_dark">Dark</string>
    <string name="theme_option_system_default">System default</string>
    <string name="category_general">General</string>
    <string name="category_roms">ROMs</string>
    <string name="category_save_files">Save files</string>
    <string name="category_system">System</string>
    <string name="custom_firmware">Custom firmware</string>
    <string name="internal_firmware_settings">Internal firmware settings</string>
    <string-array name="save_state_locations">
        <item>Save file directory</item>
        <item>ROM directory</item>
        <item>Internal directory</item>
    </string-array>
    <string-array name="firmware_settings_language_options">
        <item>English</item>
        <item>French</item>
        <item>Japanese</item>
    </string-array>
</resources>
"""

STRINGS_THEME_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools">
    <string-array name="theme_options" tools:ignore="InconsistentArrays">
        <item>@string/theme_option_light</item>
        <item>@string/theme_option_dark</item>
    </string-array>
</resources>
"""

STRINGS_THEME_V29_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools">
    <string-array name="theme_options" tools:ignore="InconsistentArrays">
        <item>@string/theme_option_light</item>
        <item>@string/theme_option_dark</item>
        <item>@string/theme_option_system_default</item>
    </string-array>
</resources>
"""

STORAGE_PICKER_KT = """\
package me.magnum.melonds.ui.settings.preferences

open class StoragePickerPreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    var persistPermissions: Boolean

    fun onDirectoryPicked(uri: Uri?) {
        if (uri != null) {
            val dirs = setOf(uri.toString())
            persistStringSet(dirs)
        }
    }
}
"""

BIOS_PICKER_KT = """\
package me.magnum.melonds.ui.settings.preferences

class BiosDirectoryPickerPreference(context: Context, attrs: AttributeSet?) : StoragePickerPreference(context, attrs) {
    init {
        persistPermissions = true
    }
}
"""

COLOUR_PICKER_KT = """\
package me.magnum.melonds.ui.settings.preferences

class FirmwareColourPickerPreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    override fun onClick() {
        persistInt(selectedColour)
    }
}
"""

MAC_ADDRESS_KT = """\
package me.magnum.melonds.ui.settings.preferences

class MacAddressPreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    override fun onClick() {
        persistString(address)
    }
}
"""

REPOSITORY_KT = """\
package me.magnum.melonds.impl

class SharedPreferencesSettingsRepository(
    private val context: Context,
    private val preferences: SharedPreferences,
) : SettingsRepository {

    companion object {
        private const val CONTROLLER_CONFIG_FILE = "controller_config.json"
    }

    private fun setDefaultThemeIfRequired() {
        if (preferences.getString("theme", null) != null)
            return

        val defaultTheme = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) "system" else "light"
        preferences.edit {
            putString("theme", defaultTheme)
        }
    }

    override fun getTheme(): Theme {
        val themePreference = preferences.getString("theme", "light")!!
        return Theme.valueOf(themePreference.uppercase())
    }

    override fun getRomSearchDirectories(): Array<Uri> {
        val dirPreference = preferences.getStringSet("rom_search_dirs", emptySet())
        return dirPreference?.map { it.toUri() }?.toTypedArray() ?: emptyArray()
    }

    override fun getRomCacheMaxSize(): SizeUnit {
        val cacheSizeStepPreference = preferences.getInt("rom_cache_max_size", 3)
        return SizeUnit.MB(128) * 2.0.pow(cacheSizeStepPreference)
    }

    override fun getFirmwareConfiguration(): FirmwareConfiguration {
        return FirmwareConfiguration(
                preferences.getString("firmware_settings_nickname", "Player")!!,
                preferences.getString("firmware_settings_language", "1")!!.toInt(),
                preferences.getInt("firmware_settings_colour", 0),
                preferences.getString("internal_mac_address", null),
        )
    }

    override fun useCustomBios(): Boolean {
        return preferences.getBoolean("use_custom_bios", false)
    }

    override fun getDsBiosDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("bios_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun getDsiBiosDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun isJitEnabled(): Boolean {
        val defaultJitEnabled = Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()
        return preferences.getBoolean("enable_jit", defaultJitEnabled)
    }

    override fun getRomSortingMode(): SortingMode {
        val sortingMode = preferences.getString("rom_sorting_mode", "alphabetically")!!
        return SortingMode.valueOf(sortingMode.uppercase())
    }

    override fun getRomSortingOrder(): SortingOrder {
        val sortingOrder = preferences.getString("rom_sorting_order", null)
        return if (sortingOrder == null) getRomSortingMode().defaultOrder else SortingOrder.valueOf(sortingOrder.uppercase())
    }

    override fun saveNextToRomFile(): Boolean {
        return preferences.getBoolean("use_rom_dir", true)
    }

    override fun getSaveFileDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("sram_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun getSaveFileDirectory(rom: Rom): Uri {
        return if (!saveNextToRomFile() && getSaveFileDirectory() != null) {
            getSaveFileDirectory()!!
        } else {
            if (rom.parentTreeUri != null) {
                getRomParentDirectory(rom)
            } else {
                val externalFilesDir = context.getExternalFilesDir(null)
                val saveFileDirectory = File(externalFilesDir, "saves")
                Uri.fromFile(saveFileDirectory)
            }
        }
    }

    override fun getSaveStateLocation(rom: Rom): SaveStateLocation {
        val locationPreference = preferences.getString("save_state_location", "save_dir")!!
        return SaveStateLocation.valueOf(locationPreference.uppercase())
    }

    override fun getSaveStateDirectory(rom: Rom): Uri? {
        return when (getSaveStateLocation(rom)) {
            SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)
            SaveStateLocation.ROM_DIR -> getRomParentDirectory(rom)
            SaveStateLocation.INTERNAL_DIR -> {
                val saveStateDir = File(context.getExternalFilesDir(null), "savestates")
                DocumentFile.fromFile(saveStateDir).uri
            }
        }
    }

    override fun getSelectedLayoutId(): UUID {
        val id = preferences.getString("input_layout_id", null)
        return id?.let { UUID.fromString(it) } ?: LayoutConfiguration.DEFAULT_ID
    }

    override fun setDsBiosDirectory(directoryUri: Uri) {
        preferences.edit {
            putStringSet("bios_dir", setOf(directoryUri.toString()))
        }
    }

    override fun setRomSortingMode(sortingMode: SortingMode) {
        preferences.edit {
            putString("rom_sorting_mode", sortingMode.toString().lowercase())
        }
    }

    override fun setSelectedLayoutId(layoutId: UUID) {
        preferences.edit {
            putString("input_layout_id", layoutId.toString())
        }
    }
}
"""

APP_MODULE_KT = """\
package me.magnum.melonds.di

object AppModule {
    @Provides
    @Singleton
    fun provideSharedPreferences(@ApplicationContext context: Context): SharedPreferences {
        return PreferenceManager.getDefaultSharedPreferences(context)
    }
}
"""

GITHUB_MODULE_KT = """\
package me.magnum.melonds.di

object GitHubProdModule {
    @Provides
    fun provideUpdatesRepository(@ApplicationContext context: Context): UpdatesRepository {
        val gitHubPreferences = context.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)
        return GitHubProdUpdatesRepository(gitHubPreferences)
    }
}
"""

UPDATES_KT = """\
package me.magnum.melonds.github.repositories

import me.magnum.melonds.github.PREF_KEY_GITHUB_CHECK_FOR_UPDATES

class GitHubProdUpdatesRepository(private val preferences: SharedPreferences) : UpdatesRepository {
    companion object {
        private const val KEY_SKIP_VERSION = "github_updates_skip_version"
        private const val KEY_LAST_UPDATE_CHECK = "github_updates_last_check"
    }

    override fun skipUpdate(update: AppUpdate) {
        preferences.edit {
            putString(KEY_SKIP_VERSION, update.newVersion.toString())
        }
    }

    private fun shouldCheckForUpdates(): Boolean {
        val updateCheckEnabled = preferences.getBoolean(PREF_KEY_GITHUB_CHECK_FOR_UPDATES, true)
        val lastCheckUpdateTimestamp = preferences.getLong(KEY_LAST_UPDATE_CHECK, -1)
        return updateCheckEnabled && lastCheckUpdateTimestamp < 0
    }

    private fun isUpdateSkipped(update: AppUpdate): Boolean {
        val skipVersionString = preferences.getString(KEY_SKIP_VERSION, null) ?: return false
        return skipVersionString == update.newVersion.toString()
    }

    private fun recordCheck(currentDate: Date) {
        preferences.edit {
            putLong(KEY_LAST_UPDATE_CHECK, currentDate.time)
        }
    }
}
"""

GITHUB_CONSTANTS_KT = """\
package me.magnum.melonds.github

const val APK_CONTENT_TYPE = "application/vnd.android.package-archive"

const val PREF_KEY_GITHUB_CHECK_FOR_UPDATES = "github_check_for_updates"
"""

RA_AUTH_KT = """\
package me.magnum.melonds.common.retroachievements

class AndroidRAUserAuthStore(private val sharedPreferences: SharedPreferences) : RAUserAuthStore {

    private companion object {
        const val USERNAME_KEY = "ra_username"
        const val TOKEN_KEY = "ra_token"
    }

    override suspend fun storeUserAuth(userAuth: RAUserAuth) {
        sharedPreferences.edit {
            putString(USERNAME_KEY, userAuth.username)
            putString(TOKEN_KEY, userAuth.token)
        }
    }

    override suspend fun getUserAuth(): RAUserAuth? {
        val username = sharedPreferences.getString(USERNAME_KEY, null) ?: return null
        val token = sharedPreferences.getString(TOKEN_KEY, null) ?: return null
        return RAUserAuth(username, token)
    }
}
"""

RA_REPOSITORY_KT = """\
package me.magnum.melonds.impl

class AndroidRetroAchievementsRepository(private val sharedPreferences: SharedPreferences) {
    companion object {
        const val RA_HASH_LIBRARY_LAST_UPDATED = "ra_hash_library_last_updated"
    }

    private fun recordUpdate() {
        sharedPreferences.edit {
            putLong(RA_HASH_LIBRARY_LAST_UPDATED, Clock.System.now().toEpochMilliseconds())
        }
    }

    private fun lastUpdate(): Long {
        val hashLibraryLastUpdateTimestamp = sharedPreferences.getLong(RA_HASH_LIBRARY_LAST_UPDATED, 0)
        return hashLibraryLastUpdateTimestamp
    }
}
"""

MIGRATOR_KT = """\
package me.magnum.melonds.migrations

class Migrator(private val sharedPreferences: SharedPreferences) {
    fun performMigrations() {
        sharedPreferences.edit {
            putLong("last_version", getCurrentVersion())
        }
    }

    private fun getLastVersion(): Long {
        // 6 is the version at which migrations started being supported
        return sharedPreferences.getLong("last_version", 6)
    }
}
"""

PICKER_CONTRACT_KT = """\
package me.magnum.melonds.common.contracts

class DirectoryPickerContract(private val permissions: Permission) : ActivityResultContract<Uri?, Uri?>() {
    override fun createIntent(context: Context, input: Uri?): Intent {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
        intent.addFlags(
            permissions.toFlags() or
            Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or
            Intent.FLAG_GRANT_PREFIX_URI_PERMISSION
        )
        return intent
    }
}
"""

PERMISSIONS_KT = """\
package me.magnum.melonds.common

class UriPermissionManager(private val context: Context) {
    fun persistDirectoryPermissions(directoryUri: Uri, permission: Permission) {
        val flags = permission.toFlags()
        context.contentResolver.takePersistableUriPermission(directoryUri, flags)
    }
}
"""

HELPER_KT = """\
package me.magnum.melonds.ui.settings

class PreferenceFragmentHelper(private val fragment: PreferenceFragmentCompat, private val uriPermissionManager: UriPermissionManager) {
    private fun setupStoragePickerPreference(storagePreference: StoragePickerPreference) {
        if (storagePreference.persistPermissions) {
            storagePreference.addOnPreferenceChangeListener { _, newValue ->
                (newValue as? Set<String>)?.firstOrNull()?.let {
                    uriPermissionManager.persistDirectoryPermissions(it.toUri(), storagePreference.permissions)
                }
                false
            }
        }
    }
}
"""

ROM_LIST_KT = """\
package me.magnum.melonds.ui.romlist

class RomListViewModel(private val settingsRepository: SettingsRepository, private val uriPermissionManager: UriPermissionManager) : ViewModel() {
    fun addRomSearchDirectory(directoryUri: Uri) {
        uriPermissionManager.persistDirectoryPermissions(directoryUri, Permission.READ_WRITE)
        settingsRepository.addRomSearchDirectory(directoryUri)
    }
}
"""

ROMS_REPOSITORY_KT = """\
package me.magnum.melonds.impl

class FileSystemRomsRepository : RomsRepository {
    override fun getRomAtUri(uri: Uri): Rom? {
        return romFileProcessorFactory.getFileRomProcessorForDocument(uri)?.getRomFromUri(uri, null)
    }

    private suspend fun findCachedRomFiles(directory: DocumentFile, collector: FlowCollector<Rom>) {
        for (file in directory.listFiles()) {
            romFileProcessorFactory.getFileRomProcessorForDocument(file)?.let { fileRomProcessor ->
                fileRomProcessor.getRomFromUri(file.uri, directory.uri)?.let { collector.emit(it) }
            }
        }
    }
}
"""

SRAM_KT = """\
package me.magnum.melonds.impl.emulator

class SramProvider(private val settingsRepository: SettingsRepository) {
    fun getSramForRom(rom: Rom): Uri {
        val romFileName = romDocument?.name ?: throw SramLoadException("Cannot determine SRAM file name")
        val sramFileName = romFileName.replaceAfterLast('.', "sav", "$romFileName.sav")
        return rootDocument.findFile(sramFileName)?.uri ?: throw SramLoadException("no save")
    }
}
"""

VERIFIER_KT = """\
package me.magnum.melonds.impl

class FileSystemConfigurationDirectoryVerifier(private val context: Context) : ConfigurationDirectoryVerifier {

    private fun getDSBios7Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios7.bin", 0x4000.toLong())
    }

    private fun getDSBios9Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios9.bin", 0x1000.toLong())
    }

    private fun getDSFirmwareStatus(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        val firmwareDocument = configurationDir.findFile("firmware.bin") ?: return ConfigurationDirResult.FileStatus.MISSING
        return when (it.length) {
            0x20000.toLong(),
            0x40000.toLong(),
            0x80000.toLong() -> ConfigurationDirResult.FileStatus.PRESENT
            else -> ConfigurationDirResult.FileStatus.INVALID
        }
    }

    private fun getDSiBios7Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios7.bin", 0x10000.toLong())
    }

    private fun getDSiBios9Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios9.bin", 0x10000.toLong())
    }

    private fun getDSiFirmwareStatus(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        val firmwareDocument = configurationDir.findFile("firmware.bin") ?: return ConfigurationDirResult.FileStatus.MISSING
        return when (it.length) {
            0x20000.toLong() -> ConfigurationDirResult.FileStatus.PRESENT
            else -> ConfigurationDirResult.FileStatus.INVALID
        }
    }

    private fun getDSiNandStatus(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        val firmwareDocument = configurationDir.findFile("nand.bin")
        return if (firmwareDocument?.isFile == true) ConfigurationDirResult.FileStatus.PRESENT else ConfigurationDirResult.FileStatus.MISSING
    }

    private fun getBiosFileStatus(configurationDir: DocumentFile, fileName: String, requiredSize: Long): ConfigurationDirResult.FileStatus {
        val biosDocument = configurationDir.findFile(fileName) ?: return ConfigurationDirResult.FileStatus.MISSING
        return if (biosDocument.length() == requiredSize) ConfigurationDirResult.FileStatus.PRESENT else ConfigurationDirResult.FileStatus.INVALID
    }

    private fun getRequiredFilesVerifiers(consoleType: ConsoleType): Map<String, (DocumentFile) -> ConfigurationDirResult.FileStatus> {
        return when(consoleType) {
            ConsoleType.DS -> mapOf(
                    "bios7.bin" to this::getDSBios7Status,
                    "bios9.bin" to this::getDSBios9Status,
                    "firmware.bin" to this::getDSFirmwareStatus
            )
            ConsoleType.DSi -> mapOf(
                    "bios7.bin" to this::getDSiBios7Status,
                    "bios9.bin" to this::getDSiBios9Status,
                    "firmware.bin" to this::getDSiFirmwareStatus,
                    "nand.bin" to this::getDSiNandStatus
            )
        }
    }
}
"""

INPUT_PROCESSOR_KT = """\
package me.magnum.melonds.ui.emulator.input

class InputProcessor(private val controllerConfiguration: ControllerConfiguration) : IInputListener {
    override fun onKeyEvent(keyEvent: KeyEvent): Boolean {
        val input = controllerConfiguration.keyToInput(keyEvent.keyCode) ?: return false
        return true
    }
}
"""

FILES = {
    melonds.APP_CONFIG: APP_CONFIG_KT,
    melonds.GRADLE: GRADLE_KTS,
    melonds.WORKFLOW: WORKFLOW,
    XML + "pref_main.xml": PREF_MAIN,
    XML + "pref_general.xml": PREF_GENERAL,
    XML + "pref_rewind.xml": PREF_REWIND,
    XML + "pref_roms.xml": PREF_ROMS,
    XML + "pref_save_files.xml": PREF_SAVE_FILES,
    XML + "pref_system.xml": PREF_SYSTEM,
    XML + "pref_custom_firmware.xml": PREF_CUSTOM_FIRMWARE,
    XML + "pref_internal_firmware_settings.xml": PREF_FIRMWARE,
    XML + "pref_general_updates.xml": PREF_UPDATES_MAIN,
    GITHUB_XML + "pref_general_updates.xml": PREF_UPDATES_GITHUB,
    FRAGMENTS + "GeneralPreferencesFragment.kt": fragment("GeneralPreferencesFragment", "pref_general", "        addPreferencesFromResource(R.xml.pref_general_updates)\n"),
    FRAGMENTS + "RomsPreferencesFragment.kt": fragment("RomsPreferencesFragment", "pref_roms"),
    FRAGMENTS + "SaveFilesPreferencesFragment.kt": fragment("SaveFilesPreferencesFragment", "pref_save_files"),
    FRAGMENTS + "SystemPreferencesFragment.kt": fragment("SystemPreferencesFragment", "pref_system"),
    FRAGMENTS + "CustomFirmwarePreferencesFragment.kt": fragment("CustomFirmwarePreferencesFragment", "pref_custom_firmware"),
    FRAGMENTS + "FirmwarePreferencesFragment.kt": fragment("FirmwarePreferencesFragment", "pref_internal_firmware_settings"),
    FRAGMENTS + "RewindPreferencesFragment.kt": REWIND_FRAGMENT_KT,
    melonds.ARRAYS: ARRAYS_XML,
    melonds.STRINGS: STRINGS_XML,
    melonds.THEME_STRINGS: STRINGS_THEME_XML,
    melonds.THEME_STRINGS_V29: STRINGS_THEME_V29_XML,
    PREFERENCES + "StoragePickerPreference.kt": STORAGE_PICKER_KT,
    melonds.BIOS_PICKER: BIOS_PICKER_KT,
    PREFERENCES + "FirmwareColourPickerPreference.kt": COLOUR_PICKER_KT,
    PREFERENCES + "MacAddressPreference.kt": MAC_ADDRESS_KT,
    melonds.REPOSITORY: REPOSITORY_KT,
    melonds.APP_MODULE: APP_MODULE_KT,
    melonds.GITHUB_MODULE: GITHUB_MODULE_KT,
    melonds.UPDATES: UPDATES_KT,
    melonds.GITHUB_CONSTANTS: GITHUB_CONSTANTS_KT,
    melonds.RA_AUTH: RA_AUTH_KT,
    melonds.RA_REPOSITORY: RA_REPOSITORY_KT,
    melonds.MIGRATOR: MIGRATOR_KT,
    melonds.PICKER_CONTRACT: PICKER_CONTRACT_KT,
    melonds.PERMISSIONS: PERMISSIONS_KT,
    melonds.PREFERENCE_HELPER: HELPER_KT,
    melonds.ROM_LIST: ROM_LIST_KT,
    melonds.ROMS_REPOSITORY: ROMS_REPOSITORY_KT,
    melonds.SRAM: SRAM_KT,
    melonds.VERIFIER: VERIFIER_KT,
    melonds.INPUT_PROCESSOR: INPUT_PROCESSOR_KT,
}

SCREEN_KEYS = {
    "theme", "enable_rewind", "rewind_period", "rom_search_dirs", "rom_cache_max_size", "use_rom_dir", "sram_dir",
    "save_state_location", "enable_jit", "use_custom_bios", "bios_dir", "dsi_bios_dir", "firmware_settings_nickname",
    "firmware_settings_language", "firmware_settings_colour", "internal_mac_address", "github_check_for_updates",
}
CODE_KEYS = {"rom_sorting_mode", "rom_sorting_order", "input_layout_id", "ra_username", "ra_token", "ra_hash_library_last_updated", "last_version"}
GITHUB_KEYS = {"github_check_for_updates", "github_updates_last_check", "github_updates_skip_version"}


def tree(files=None):
    files = FILES if files is None else files

    def read(path):
        if path not in files:
            raise ScanError(f"{path}: no such file")
        return files[path]

    return read


def edit(path, old, new):
    files = dict(FILES)
    assert files[path].count(old) == 1, (path, old)
    files[path] = files[path].replace(old, new)
    return files


def without(*paths):
    return {path: text for path, text in FILES.items() if path not in paths}


def key(scan, name, file=PREFS):
    return next(k for k in scan.facts.keys if k.file == file and k.key == (name,))


def names(scan, file=PREFS):
    return {k.key[0] for k in scan.facts.keys if k.file == file}


class Tags:
    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


def test_the_scanner_is_registered():
    assert SCANNERS["melonds"] is melonds
    assert melonds.SOURCE == "https://github.com/rafaelvcaetano/melonDS-android.git"


def test_newest_is_the_highest_nnn_tag():
    release = melonds.newest(Tags(["2.0.1", "2.0.0", "beta-1.10.0", "alpha-0.5", "1.0.0", "nightly-release"]))
    assert (release.name, release.ref, release.commit) == ("2.0.1", "refs/tags/2.0.1", "2.0.1-commit")


def test_screen_keys_come_with_types_defaults_labels_and_values():
    scan = melonds.scan(tree())
    assert names(scan) == SCREEN_KEYS | CODE_KEYS
    theme = key(scan, "theme")
    assert (theme.type, theme.default, theme.label) == ("enum", "light", "Theme")
    assert theme.values == (("light", "Light"), ("dark", "Dark"), ("system", "System default"))
    assert key(scan, "use_rom_dir") == Key(PREFS, ("use_rom_dir",), "bool", "true", label="Save next to ROM file")
    assert key(scan, "rom_cache_max_size") == Key(PREFS, ("rom_cache_max_size",), "int", "3", label="Maximum ROM cache size")
    assert key(scan, "enable_rewind") == Key(PREFS, ("enable_rewind",), "bool", "false", label="Rewind")
    assert key(scan, "firmware_settings_nickname") == Key(PREFS, ("firmware_settings_nickname",), "string", "Player", label="Nickname", secret=True)
    assert key(scan, "firmware_settings_language").values == (("1", "English"), ("2", "French"), ("0", "Japanese"))
    assert key(scan, "bios_dir") == Key(PREFS, ("bios_dir",), "picker_uri", label="DS BIOS directory")
    assert key(scan, "internal_mac_address") == Key(PREFS, ("internal_mac_address",), "string", label="MAC address")
    assert scan.where[key_item(PREFS, ("theme",))] == f"{XML}pref_general.xml:6"
    assert scan.where[key_item(PREFS, ("github_check_for_updates",))] == f"{GITHUB_XML}pref_general_updates.xml:6"


def test_a_screen_key_without_an_xml_default_takes_the_codes_literal():
    assert key(melonds.scan(tree()), "firmware_settings_colour") == Key(PREFS, ("firmware_settings_colour",), "int", "0", label="Favourite colour")


def test_screens_are_found_from_the_main_screen_through_fragments_and_includes():
    scan = melonds.scan(tree())
    assert key(scan, "rewind_period").default == "10"  # pref_rewind, through ms_includedPrefScreen
    assert key(scan, "use_custom_bios").default == "false"  # pref_custom_firmware, through pref_system's fragment row
    assert key(scan, "github_check_for_updates").default == "true"  # pref_general_updates, through addPreferencesFromResource
    files = edit(XML + "pref_system.xml", 'android:fragment="me.magnum.melonds.ui.settings.fragments.FirmwarePreferencesFragment"', 'android:fragment="me.magnum.melonds.ui.settings.fragments.SystemPreferencesFragment"')
    assert "firmware_settings_nickname" not in names(melonds.scan(tree(files)))


def test_a_github_screen_replaces_mains_of_the_same_name():
    scan = melonds.scan(tree(without(GITHUB_XML + "pref_general_updates.xml")))
    assert "github_check_for_updates" not in names(scan)
    assert "github_check_for_updates" in names(scan, GITHUB)  # the code still reads it from the second file


def test_a_master_switch_fragment_may_name_no_screen_when_the_switch_includes_one():
    scan = melonds.scan(tree())
    assert key(scan, "rewind_period").default == "10"  # RewindPreferencesFragment names no R.xml; the switch includes pref_rewind
    files = edit(XML + "pref_general.xml", '            app:ms_includedPrefScreen="xml/pref_rewind" />', " />")
    with pytest.raises(ScanError, match=r"RewindPreferencesFragment\.kt: .*names no R\.xml screen"):
        melonds.scan(tree(files))


def test_a_fragment_naming_no_screen_is_a_scanner_problem():
    files = edit(FRAGMENTS + "RomsPreferencesFragment.kt", "setPreferencesFromResource(R.xml.pref_roms, rootKey)", "setPreferencesFromResource(screenFor(this), rootKey)")
    with pytest.raises(ScanError, match=r"RomsPreferencesFragment\.kt: .*names no R\.xml screen"):
        melonds.scan(tree(files))
    files = edit(XML + "pref_general.xml", 'app:ms_includedPrefScreen="xml/pref_rewind"', 'app:ms_includedPrefScreen="pref_rewind"')
    with pytest.raises(ScanError, match="ms_includedPrefScreen"):
        melonds.scan(tree(files))


def test_an_unknown_preference_element_is_a_scanner_problem():
    files = edit(XML + "pref_system.xml", "<SwitchPreference\n            android:key=\"enable_jit\"", "<CheckBoxPreference\n            android:key=\"enable_jit\"")
    with pytest.raises(ScanError, match=r"pref_system\.xml: a CheckBoxPreference element"):
        melonds.scan(tree(files))


def test_a_custom_preference_class_is_read_for_what_it_persists():
    scan = melonds.scan(tree())
    assert key(scan, "dsi_bios_dir").type == "picker_uri"  # BiosDirectoryPickerPreference extends StoragePickerPreference
    assert key(scan, "firmware_settings_colour").type == "int"
    files = edit(PREFERENCES + "MacAddressPreference.kt", "persistString(address)", "store(address)")
    with pytest.raises(ScanError, match=r"MacAddressPreference\.kt: .*persists nothing this scanner knows"):
        melonds.scan(tree(files))


def test_a_plain_preference_row_stores_nothing():
    scan = melonds.scan(tree())
    assert "backup_settings" not in names(scan) and "rom_cache_clear" not in names(scan)
    files = edit(XML + "pref_roms.xml", 'android:key="rom_cache_clear"', 'android:key="rom_cache_clear"\n            android:defaultValue="1"')
    with pytest.raises(ScanError, match="rom_cache_clear is a plain Preference with a default"):
        melonds.scan(tree(files))


def test_an_unresolved_string_or_array_is_a_scanner_problem():
    with pytest.raises(ScanError, match="no string jit"):
        melonds.scan(tree(edit(melonds.STRINGS, '<string name="jit">JIT</string>\n', "")))
    with pytest.raises(ScanError, match="no array theme_values"):
        melonds.scan(tree(edit(melonds.ARRAYS, 'name="theme_values"', 'name="theme_choices"')))


def test_an_enum_whose_values_and_labels_disagree_is_a_scanner_problem():
    with pytest.raises(ScanError, match="save_state_location has 3 values and 2 labels"):
        melonds.scan(tree(edit(melonds.STRINGS, "        <item>Internal directory</item>\n", "")))
    with pytest.raises(ScanError, match="save_state_location's default 'cloud' isn't one of its values"):
        melonds.scan(tree(edit(XML + "pref_save_files.xml", 'android:defaultValue="save_dir"', 'android:defaultValue="cloud"')))


def test_a_key_declared_on_two_screens_is_a_scanner_problem():
    files = edit(XML + "pref_rewind.xml", 'android:key="rewind_period"', 'android:key="enable_jit"')
    with pytest.raises(ScanError, match="enable_jit is declared on two screens"):
        melonds.scan(tree(files))


def test_code_only_keys_with_types_and_code_defaults():
    scan = melonds.scan(tree())
    assert key(scan, "rom_sorting_mode") == Key(PREFS, ("rom_sorting_mode",), "string", "alphabetically")
    assert key(scan, "rom_sorting_order") == Key(PREFS, ("rom_sorting_order",), "string")
    assert key(scan, "input_layout_id") == Key(PREFS, ("input_layout_id",), "string")
    assert key(scan, "last_version") == Key(PREFS, ("last_version",), "int", "6")
    assert key(scan, "ra_hash_library_last_updated") == Key(PREFS, ("ra_hash_library_last_updated",), "int", "0")
    assert key(scan, "ra_token") == Key(PREFS, ("ra_token",), "string", secret=True)
    assert scan.where[key_item(PREFS, ("last_version",))] == f"{melonds.MIGRATOR}:6"


def test_the_github_preferences_file_and_its_keys():
    scan = melonds.scan(tree())
    assert names(scan, GITHUB) == GITHUB_KEYS
    assert key(scan, "github_check_for_updates", GITHUB) == Key(GITHUB, ("github_check_for_updates",), "bool", "true")
    assert key(scan, "github_updates_last_check", GITHUB) == Key(GITHUB, ("github_updates_last_check",), "int", "-1")
    assert key(scan, "github_updates_skip_version", GITHUB) == Key(GITHUB, ("github_updates_skip_version",), "string")
    assert scan.facts.places[GITHUB] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{GITHUB}"),))


def test_a_key_named_by_a_constant_resolves_and_an_unknown_one_is_a_scanner_problem():
    files = edit(melonds.RA_AUTH, "putString(USERNAME_KEY, userAuth.username)", "putString(userKey(), userAuth.username)")
    with pytest.raises(ScanError, match=r"AndroidRAUserAuthStore\.kt:12: the key is userKey"):
        melonds.scan(tree(files))


def test_a_code_type_that_disagrees_with_the_screen_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, 'preferences.getString("theme", "light")!!', 'preferences.getInt("theme", 1)')
    with pytest.raises(ScanError, match="theme is read as int, but its screen stores enum"):
        melonds.scan(tree(files))
    files = edit(melonds.RA_AUTH, "sharedPreferences.getString(TOKEN_KEY, null)", "sharedPreferences.getInt(TOKEN_KEY, 0)")
    with pytest.raises(ScanError, match="ra_token is read as int and elsewhere as string"):
        melonds.scan(tree(files))


def test_a_computed_code_default_is_none():
    files = edit(melonds.REPOSITORY, 'preferences.getString("rom_sorting_mode", "alphabetically")!!', 'preferences.getString("rom_sorting_mode", defaultSortingMode)!!')
    assert key(melonds.scan(tree(files)), "rom_sorting_mode").default is None


def test_secrets():
    scan = melonds.scan(tree())
    assert {k.key[0] for k in scan.facts.keys if k.secret} == {"ra_token", "ra_username", "firmware_settings_nickname"}
    assert melonds.is_secret("ra_token") and not melonds.is_secret("internal_mac_address")


def test_the_preference_files_are_private_places():
    scan = melonds.scan(tree())
    assert scan.facts.places[PREFS] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),))
    assert scan.where[place_item(PREFS)] == f"{melonds.APP_MODULE}:7"
    assert scan.where[place_item(GITHUB)] == f"{melonds.GITHUB_MODULE}:6"


def test_a_moved_default_preferences_file_is_a_scanner_problem():
    files = edit(melonds.APP_MODULE, "PreferenceManager.getDefaultSharedPreferences(context)", 'context.getSharedPreferences("settings", Context.MODE_PRIVATE)')
    with pytest.raises(ScanError, match="AppModule.kt: the preferences provider no longer has"):
        melonds.scan(tree(files))
    files = edit(melonds.GITHUB_MODULE, '"preferences-github", Context.MODE_PRIVATE', "name, Context.MODE_PRIVATE")
    with pytest.raises(ScanError, match="GitHubProdModule.kt: no getSharedPreferences"):
        melonds.scan(tree(files))


def test_the_rom_folder_is_picked_and_kept_in_the_grant_table():
    scan = melonds.scan(tree())
    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    assert scan.where[place_item("roms")] == f"{XML}pref_roms.xml:6"


def test_a_picker_that_no_longer_persists_its_grant_is_a_scanner_problem():
    files = edit(melonds.PERMISSIONS, "context.contentResolver.takePersistableUriPermission(directoryUri, flags)", "grants.add(directoryUri)")
    with pytest.raises(ScanError, match="UriPermissionManager.kt: the grant no longer has"):
        melonds.scan(tree(files))
    files = edit(XML + "pref_roms.xml", 'app:persistPermissions="true"', 'app:persistPermissions="false"')
    with pytest.raises(ScanError, match="rom_search_dirs isn't a directory pick with persistPermissions"):
        melonds.scan(tree(files))


def test_saves_beside_scanned_roms_with_the_fallback_and_the_switch_then_pick_mover():
    scan = melonds.scan(tree())
    assert scan.facts.places["saves"] == Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=(Condition(PREFS, ("use_rom_dir",), "false"),)),),
    )
    assert scan.where[place_item("saves")] == f"{melonds.REPOSITORY}:88"


def test_a_changed_saves_rule_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, "if (rom.parentTreeUri != null) {", "if (rom.parentTreeUri != null && saveNextToRomFile()) {")
    with pytest.raises(ScanError, match="the saves rule no longer has"):
        melonds.scan(tree(files))
    files = edit(melonds.ROMS_REPOSITORY, "getRomFromUri(uri, null)", "getRomFromUri(uri, uri.parent)")
    with pytest.raises(ScanError, match="a ROM opened by URI no longer has"):
        melonds.scan(tree(files))
    files = edit(XML + "pref_save_files.xml", 'android:dependency="use_rom_dir"\n', "")
    with pytest.raises(ScanError, match="sram_dir no longer depends on use_rom_dir"):
        melonds.scan(tree(files))


def test_states_follow_saves_and_move_by_a_preference():
    scan = melonds.scan(tree())
    assert scan.facts.places["states"] == Place("folder", purpose="states", at=(Alternative("saves"),), moved_by=(Mover("preference", name="save_state_location"),))
    assert scan.where[place_item("states")] == f"{melonds.REPOSITORY}:99"


def test_a_states_default_that_disagrees_with_the_screen_is_a_scanner_problem():
    files = edit(XML + "pref_save_files.xml", 'android:defaultValue="save_dir"', 'android:defaultValue="rom_dir"')
    with pytest.raises(ScanError, match="the states rule defaults to save_dir, but the screen's default is 'rom_dir'"):
        melonds.scan(tree(files))


def test_the_two_bios_folders_with_what_they_hold_and_the_dsi_marker():
    scan = melonds.scan(tree())
    picker = (Mover("picker", kept="grant"),)
    assert scan.facts.places["bios_ds"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=picker,
        holds=(BiosFile("bios7.bin", (0x4000,)), BiosFile("bios9.bin", (0x1000,)), BiosFile("firmware.bin", (0x20000, 0x40000, 0x80000))),
    )
    assert scan.facts.places["bios_dsi"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=picker, marker="nand.bin",
        holds=(BiosFile("bios7.bin", (0x10000,)), BiosFile("bios9.bin", (0x10000,)), BiosFile("firmware.bin", (0x20000,)), BiosFile("nand.bin")),
    )
    assert scan.where[place_item("bios_ds")] == f"{melonds.VERIFIER}:51"
    assert scan.where[place_item("bios_dsi")] == f"{melonds.VERIFIER}:56"


def test_a_bios_file_function_with_no_size_rule_is_a_scanner_problem():
    files = edit(melonds.VERIFIER, 'return getBiosFileStatus(configurationDir, "bios9.bin", 0x1000.toLong())', 'return getBiosFileStatus(configurationDir, "bios9.bin", expectedSize)')
    with pytest.raises(ScanError, match="getDSBios9Status has no size rule and no isFile check"):
        melonds.scan(tree(files))
    files = edit(melonds.VERIFIER, '"nand.bin" to this::getDSiNandStatus', '"nand.bin" to this::getDSiFirmwareStatus')
    with pytest.raises(ScanError, match=r"getDSiFirmwareStatus checks \['firmware.bin'\], not nand.bin"):
        melonds.scan(tree(files))
    files = edit(melonds.VERIFIER, "            ConsoleType.DSi -> mapOf(", "            ConsoleType.DSi -> emptyMap<String, (DocumentFile) -> ConfigurationDirResult.FileStatus>()\n            ConsoleType.GBA -> mapOf(")
    with pytest.raises(ScanError, match="BIOS tables for"):
        melonds.scan(tree(files))


def test_a_bios_picker_without_a_console_is_a_scanner_problem():
    files = edit(XML + "pref_custom_firmware.xml", 'app:consoleType="dsi"', 'app:consoleType="3ds"')
    with pytest.raises(ScanError, match="no screen picks the DSi BIOS folder"):
        melonds.scan(tree(files))


def test_build_version_and_input():
    scan = melonds.scan(tree())
    assert (scan.facts.build.package, scan.facts.build.flavor, scan.facts.build.target_sdk) == ("me.magnum.melonds", "gitHubProd", 36)
    assert scan.facts.version == "2.0.1"
    assert scan.facts.input == Input("by_keycode", None)
    assert scan.where["build"] == f"{melonds.GRADLE}:9"
    assert scan.where["version"] == f"{melonds.APP_CONFIG}:8"
    assert scan.where["input"] == f"{melonds.INPUT_PROCESSOR}:5"


def test_a_release_built_from_another_variant_is_a_scanner_problem():
    files = edit(melonds.WORKFLOW, ":app:assembleGitHubProdRelease", ":app:assembleGitHubNightlyRelease")
    with pytest.raises(ScanError, match="the release is built from gitHubNightly, not gitHubProd"):
        melonds.scan(tree(files))
    files = edit(melonds.GRADLE, 'create("prod")', 'create("production")')
    with pytest.raises(ScanError, match=r"the product flavors no longer has 'create\(\"prod\"\)'"):
        melonds.scan(tree(files))


def test_an_unresolved_target_sdk_is_a_scanner_problem():
    files = edit(melonds.APP_CONFIG, "const val compileSdkVersion = 36", "const val compileSdkVersion = latestSdk()")
    with pytest.raises(ScanError, match="can't resolve"):
        melonds.scan(tree(files))
    files = edit(melonds.GRADLE, "        targetSdk = AppConfig.targetSdkVersion\n", "")
    with pytest.raises(ScanError, match="defaultConfig has no applicationId or no targetSdk"):
        melonds.scan(tree(files))


def test_an_unhandled_input_processor_is_a_scanner_problem():
    files = edit(melonds.INPUT_PROCESSOR, "controllerConfiguration.keyToInput(keyEvent.keyCode)", "controllerConfiguration.keyToInput(keyEvent.deviceId, keyEvent.keyCode)")
    with pytest.raises(ScanError, match="InputProcessor.kt: the key handler no longer has"):
        melonds.scan(tree(files))


def test_a_missing_file_is_a_scanner_problem():
    with pytest.raises(ScanError, match="SramProvider.kt: no such file"):
        melonds.scan(tree(without(melonds.SRAM)))
    with pytest.raises(ScanError, match=r"pref_save_files\.xml: no such screen"):
        melonds.scan(tree(without(XML + "pref_save_files.xml")))


def test_the_places_are_exactly_seven_and_there_is_no_data_place():
    scan = melonds.scan(tree())
    assert set(scan.facts.places) == {"bios_ds", "bios_dsi", PREFS, GITHUB, "roms", "saves", "states"}
    assert scan.facts.systems is None


def test_where_covers_every_fact():
    scan = melonds.scan(tree())
    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(k.file, k.key) for k in scan.facts.keys}
    assert set(scan.where) == expected
    assert len(scan.facts.keys) == 27 and len(scan.facts.places) == 7
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_scan_melonds.py`
Expected: an import error (`reap.scan.apps` has no `melonds`), so every test fails.

- [ ] **Step 3: Write the implementation**

Create `src/reap/scan/apps/melonds.py`:

```python
"""melonDS's scanner: its keys and places, read from melonDS-android's source.

At the release's commit it reads:
- the preference screens under app/src/main/res/xml (a gitHub-flavor file of the same name replaces main's),
  found from pref_main.xml through each settings fragment's R.xml reference and each ms_includedPrefScreen:
  every key a screen declares, its stored type from the element's class (a custom class is read for its
  persist call), its default, its enum values (arrays.xml), their labels and its title (strings.xml, with
  values-v29's theme labels winning, since reap's devices are SDK 29 or later);
- impl/SharedPreferencesSettingsRepository.kt and the four other classes that read or write a preference by
  name: the keys no screen declares, their types from the getter and their literal defaults; the default
  file's name (di/AppModule.kt) and the gitHubProd build's second file (GitHubProdModule.kt);
- the saves and save-state rules in the repository, SramProvider.kt and FileSystemRomsRepository.kt;
- FileSystemConfigurationDirectoryVerifier.kt: the files each BIOS folder must hold and the sizes it accepts;
- DirectoryPickerContract.kt, UriPermissionManager.kt, PreferenceFragmentHelper.kt, RomListViewModel.kt and
  BiosDirectoryPickerPreference.kt: every picked folder is kept in Android's grant table;
- ui/emulator/input/InputProcessor.kt: binds match by keycode from any pad, with no modifier;
- buildSrc/src/main/kotlin/AppConfig.kt, app/build.gradle.kts and .github/workflows/release.yaml: the version,
  the package, the target SDK and the variant the release asset is built from.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner). The private binds file controller_config.json and the
per-ROM rom_data.json are not places: no reap setting reaches them.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Callable

from reap.appdata import Alternative, BiosFile, Build, Condition, Facts, Input, Key, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps.cpp import find
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

SOURCE = "https://github.com/rafaelvcaetano/melonDS-android.git"
JAVA = "app/src/main/java/"
PKG = JAVA + "me/magnum/melonds/"
APP_CONFIG = "buildSrc/src/main/kotlin/AppConfig.kt"
GRADLE = "app/build.gradle.kts"
WORKFLOW = ".github/workflows/release.yaml"
MAIN_SCREEN = "pref_main"
SCREEN_DIRS = ("app/src/gitHub/res/xml/", "app/src/main/res/xml/")  # a gitHub file replaces main's of the same name
ARRAYS = "app/src/main/res/values/arrays.xml"
STRINGS = "app/src/main/res/values/strings.xml"
THEME_STRINGS = "app/src/main/res/values/strings_theme.xml"
THEME_STRINGS_V29 = "app/src/main/res/values-v29/strings_theme.xml"  # wins: reap's devices are SDK 29 or later
REPOSITORY = PKG + "impl/SharedPreferencesSettingsRepository.kt"
APP_MODULE = PKG + "di/AppModule.kt"
GITHUB_MODULE = "app/src/gitHubProd/java/me/magnum/melonds/di/GitHubProdModule.kt"
UPDATES = "app/src/gitHubProd/java/me/magnum/melonds/github/repositories/GitHubProdUpdatesRepository.kt"
GITHUB_CONSTANTS = "app/src/gitHub/java/me/magnum/melonds/github/GitHubConstants.kt"
RA_AUTH = PKG + "common/retroachievements/AndroidRAUserAuthStore.kt"
RA_REPOSITORY = PKG + "impl/AndroidRetroAchievementsRepository.kt"
MIGRATOR = PKG + "migrations/Migrator.kt"
PICKER_CONTRACT = PKG + "common/contracts/DirectoryPickerContract.kt"
PERMISSIONS = PKG + "common/UriPermissionManager.kt"
PREFERENCE_HELPER = PKG + "ui/settings/PreferenceFragmentHelper.kt"
ROM_LIST = PKG + "ui/romlist/RomListViewModel.kt"
ROMS_REPOSITORY = PKG + "impl/FileSystemRomsRepository.kt"
SRAM = PKG + "impl/emulator/SramProvider.kt"
VERIFIER = PKG + "impl/FileSystemConfigurationDirectoryVerifier.kt"
BIOS_PICKER = PKG + "ui/settings/preferences/BiosDirectoryPickerPreference.kt"
INPUT_PROCESSOR = PKG + "ui/emulator/input/InputProcessor.kt"
FLAVOR = "gitHubProd"
SECRETS = frozenset({"ra_token", "ra_username", "firmware_settings_nickname"})
BIOS_PLACES = {"DS": "bios_ds", "DSi": "bios_dsi"}

ANDROID = "{http://schemas.android.com/apk/res/android}"
APP = "{http://schemas.android.com/apk/res-auto}"

# Android's own preference elements and what each stores; a custom class (a dotted tag) is read for its persist call.
_BUILT_IN = {"SwitchPreference": "bool", "ListPreference": "enum", "SeekBarPreference": "int", "EditTextPreference": "string"}
_LIBRARY = {"com.smp.masterswitchpreference.MasterSwitchPreference": "bool"}  # a library switch, not in the tree
_ROW = "Preference"  # opens a screen or runs an action; stores nothing
_CONTAINERS = frozenset({"PreferenceScreen", "PreferenceCategory"})
_PERSISTS = (("persistStringSet(", "picker_uri"), ("persistInt(", "int"), ("persistString(", "string"), ("persistBoolean(", "bool"))
_PARENT = re.compile(r"^(?:open )?class \w+\(context: Context, attrs: AttributeSet\?\) : (\w+)\(context, attrs\)", re.MULTILINE)
_SCREEN_REF = re.compile(r"\bR\.xml\.(\w+)")
_GETTER = re.compile(r"\.get(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_]\w*))\s*,\s*(.*)$")
_SETTER = re.compile(r"\bput(String|Boolean|Int|Long|StringSet)\(\s*(?:\"(\w+)\"|([A-Za-z_]\w*))\s*,")
_STRING_CONST = re.compile(r'\bconst val (\w+) = "([^"]*)"')
_INT_CONST = re.compile(r"\bconst val (\w+) = (\w+)\s*$", re.MULTILINE)
_LITERAL = re.compile(r'^(?:"((?:[^"\\]|\\.)*)"|(true|false)|(-?\d+)|null|emptySet\(\))\s*\)')
_KINDS = {"String": "string", "Boolean": "bool", "Int": "int", "Long": "int", "StringSet": "picker_uri"}
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"\s*$')
_TARGET = re.compile(r"^\s*targetSdk = (?:AppConfig\.(\w+)|(\d+))\s*$")
_VERSION = re.compile(r'\bconst val versionName = "([^"]+)"')
_ASSEMBLE = re.compile(r":app:assemble(\w+)Release\b")
_PREFS_NAME = re.compile(r'getSharedPreferences\("([^"]+)", Context\.MODE_PRIVATE\)')
_BIOS_BLOCK = re.compile(r"^\s*ConsoleType\.(\w+) -> mapOf\(\s*$")
_BIOS_ENTRY = re.compile(r'^\s*"([^"]+)" to this::(\w+),?\s*$')
_BIOS_FUNCTION = re.compile(r"^\s*private fun (\w+)\(configurationDir: DocumentFile\)")
_HEX_SIZE = re.compile(r"\b0x([0-9A-Fa-f]+)\.toLong\(\)")
_BIN_NAME = re.compile(r'"([\w.-]+\.bin)"')
_INT = re.compile(r"^-?\d+$")

# The files the code keys are read from, and which preferences file each writes.
_CODE_FILES = ((REPOSITORY, "default"), (RA_AUTH, "default"), (RA_REPOSITORY, "default"), (MIGRATOR, "default"), (UPDATES, "github"))
# The tokens the saves and states places rest on (docs/topics/scanning.md, melonDS's cases).
_SAVES_TOKENS = (
    'preferences.getBoolean("use_rom_dir", true)',
    'preferences.getStringSet("sram_dir", null)',
    "if (!saveNextToRomFile() && getSaveFileDirectory() != null) {",
    "if (rom.parentTreeUri != null) {",
    'File(externalFilesDir, "saves")',
)
_STATES_TOKENS = (
    'preferences.getString("save_state_location", "save_dir")!!',
    "SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)",
    'File(context.getExternalFilesDir(null), "savestates")',
)
# Every pick goes through the picker and persists its grant: the readable copy of the pick (kept: grant).
_GRANT_TOKENS = (
    (PICKER_CONTRACT, "Intent.ACTION_OPEN_DOCUMENT_TREE", "the folder picker"),
    (PICKER_CONTRACT, "Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION", "the folder picker"),
    (PERMISSIONS, "takePersistableUriPermission(", "the grant"),
    (PREFERENCE_HELPER, "persistDirectoryPermissions(", "a screen's pick"),
    (ROM_LIST, "persistDirectoryPermissions(", "the ROM list's pick"),
    (ROM_LIST, "addRomSearchDirectory(", "the ROM list's pick"),
    (BIOS_PICKER, "persistPermissions = true", "the BIOS picker"),
)


def newest(cache: GitCache) -> Release:
    """The highest N.N.N tag on GitHub; beta-N.N.N, alpha-N.N and nightly-release don't fit."""
    return highest_tag(cache, SOURCE, r"(\d+)\.(\d+)\.(\d+)")


def is_secret(name: str) -> bool:
    """The RetroAchievements token and user name, and the DS nickname other players see."""
    return name in SECRETS


def scan(read: Callable[[str], str]) -> Scan:
    where: dict[str, str] = {}
    app_config = read(APP_CONFIG).splitlines()
    build, where["build"] = _build(read(GRADLE).splitlines(), app_config, read(WORKFLOW).splitlines())
    version, where["version"] = _version(app_config)
    prefs = f"{build.package}_preferences.xml"
    places: dict[str, Place] = {}
    github_prefs = _preference_files(read, prefs, places, where)
    resources = _Resources(read)
    keys: list[Key] = []
    elements = _screen_keys(read, _screens(read), resources, prefs, keys, where)
    _code_keys(read, prefs, github_prefs, {key.key[0]: key.type for key in keys}, keys, where)
    _roms(read, elements, prefs, places, where)
    _saves_and_states(read, elements, prefs, keys, places, where)
    _bios(read, elements, places, where)
    input, where["input"] = _input(read(INPUT_PROCESSOR).splitlines())
    return Scan(Facts(build, version, places, input, tuple(keys)), where)


# --- reading the source ------------------------------------------------------------------------------


def _xml(text: str, file: str) -> ET.Element:
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScanError(f"{file}: not well-formed XML ({exc})") from exc


def _text(value: str | None) -> str:
    """A resource string as Android shows it: the XML text with its escaped quotes unescaped."""
    return (value or "").strip().replace("\\'", "'").replace('\\"', '"')


class _Resources:
    """The strings and string arrays the screens refer to. A later file's array replaces an earlier one's of
    the same name, so values-v29's three theme labels win over values' two."""

    def __init__(self, read: Callable[[str], str]) -> None:
        self.strings: dict[str, str] = {}
        self.arrays: dict[str, list[str]] = {}
        for path in (ARRAYS, STRINGS, THEME_STRINGS, THEME_STRINGS_V29):
            root = _xml(read(path), path)
            for element in root.findall("string"):
                self.strings[element.get("name", "")] = _text(element.text)
            for element in root.findall("string-array"):
                self.arrays[element.get("name", "")] = [_text(item.text) for item in element.findall("item")]

    def string(self, ref: str, file: str) -> str:
        if not ref.startswith("@string/"):
            raise ScanError(f"{file}: {ref!r} isn't a @string reference")
        name = ref[len("@string/") :]
        if name not in self.strings:
            raise ScanError(f"{STRINGS}: no string {name}, which {file} refers to")
        return self.strings[name]

    def array(self, ref: str | None, file: str, key: str) -> list[str]:
        if ref is None or not ref.startswith("@array/"):
            raise ScanError(f"{file}: {key} has no @array reference for its entries")
        name = ref[len("@array/") :]
        if name not in self.arrays:
            raise ScanError(f"{ARRAYS}: no array {name}, which {file} refers to for {key}")
        return [self.string(item, file) if item.startswith("@string/") else item for item in self.arrays[name]]


# --- screens -----------------------------------------------------------------------------------------


def _read_screen(read: Callable[[str], str], name: str) -> tuple[str, str]:
    for folder in SCREEN_DIRS:
        path = f"{folder}{name}.xml"
        try:
            return path, read(path)
        except ScanError:
            continue
    raise ScanError(f"{SCREEN_DIRS[-1]}{name}.xml: no such screen")


def _screens(read: Callable[[str], str]) -> dict[str, tuple[str, str]]:
    """Every preference screen, from pref_main.xml through each fragment's R.xml reference and each included
    screen: name -> (path, text). A fragment that names no screen is a scanner problem, unless the element that
    names it also includes a screen (a master switch's fragment shows the included screen)."""
    found: dict[str, tuple[str, str]] = {}
    pending = [MAIN_SCREEN]
    while pending:
        name = pending.pop(0)
        if name in found:
            continue
        path, text = _read_screen(read, name)
        found[name] = (path, text)
        for element in _xml(text, path).iter():
            included = element.get(APP + "ms_includedPrefScreen")
            if included is not None:
                if not included.startswith("xml/"):
                    raise ScanError(f"{path}: ms_includedPrefScreen {included!r} isn't xml/<screen>")
                pending.append(included[len("xml/") :])
            fragment = element.get(ANDROID + "fragment")
            if fragment:
                fragment_path = JAVA + fragment.replace(".", "/") + ".kt"
                refs = _SCREEN_REF.findall(read(fragment_path))
                if not refs and included is None:
                    raise ScanError(f"{fragment_path}: {fragment} names no R.xml screen")
                pending.extend(refs)
    return found


def _kind(tag: str, read: Callable[[str], str], custom: dict[str, str], file: str) -> str | None:
    """What a preference element stores: None for a plain row or a container. A custom class is read for its
    persist call, or for the class it extends."""
    if tag in _CONTAINERS or tag == _ROW:
        return None
    if tag in _BUILT_IN:
        return _BUILT_IN[tag]
    if tag in _LIBRARY:
        return _LIBRARY[tag]
    if "." not in tag:
        raise ScanError(f"{file}: a {tag} element, which this scanner doesn't know")
    if tag not in custom:
        custom[tag] = _custom_kind(tag, read, set())
    return custom[tag]


def _custom_kind(class_name: str, read: Callable[[str], str], seen: set[str]) -> str:
    path = JAVA + class_name.replace(".", "/") + ".kt"
    text = read(path)
    for token, kind in _PERSISTS:
        if token in text:
            return kind
    match = _PARENT.search(text)
    parent = match.group(1) if match else None
    if parent in _BUILT_IN:
        return _BUILT_IN[parent]
    if parent is None or parent == _ROW or parent in seen:
        raise ScanError(f"{path}: {class_name} persists nothing this scanner knows")
    seen.add(parent)
    return _custom_kind(class_name.rsplit(".", 1)[0] + "." + parent, read, seen)


def _screen_keys(
    read: Callable[[str], str], screens: dict[str, tuple[str, str]], resources: _Resources, prefs: str, keys: list[Key], where: dict[str, str]
) -> dict[str, tuple[str, ET.Element]]:
    """Every key a screen declares, with its type, default, values, labels and title. Returns each key's file
    and element, for the places that read a screen's attributes."""
    elements: dict[str, tuple[str, ET.Element]] = {}
    custom: dict[str, str] = {}
    for path, text in screens.values():
        lines = text.splitlines()
        for element in _xml(text, path).iter():
            key = element.get(ANDROID + "key")
            kind = _kind(element.tag, read, custom, path)
            if kind is None:
                if element.tag == _ROW and element.get(ANDROID + "defaultValue") is not None:
                    raise ScanError(f"{path}: {key} is a plain Preference with a default, which this scanner can't type")
                continue
            if not key:
                raise ScanError(f"{path}: a {element.tag} has no android:key")
            if key in elements:
                raise ScanError(f"{path}: {key} is declared on two screens")
            number = find(lines, f'android:key="{key}"', path, "the screen")
            default = element.get(ANDROID + "defaultValue")
            title = element.get(ANDROID + "title")
            values = None
            if kind == "enum":
                entry_values = resources.array(element.get(ANDROID + "entryValues"), path, key)
                entries = resources.array(element.get(ANDROID + "entries"), path, key)
                if len(entry_values) != len(entries):
                    raise ScanError(f"{path}: {key} has {len(entry_values)} values and {len(entries)} labels")
                if default is not None and default not in entry_values:
                    raise ScanError(f"{path}: {key}'s default {default!r} isn't one of its values")
                values = tuple(zip(entry_values, entries))
            elif kind == "bool" and default not in (None, "true", "false"):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't true or false")
            elif kind == "int" and default is not None and not _INT.match(default):
                raise ScanError(f"{path}: {key}'s default {default!r} isn't a whole number")
            elif kind == "picker_uri" and default is not None:
                raise ScanError(f"{path}: {key} is a pick, which has no default")
            label = resources.string(title, path) if title else None
            keys.append(Key(prefs, (key,), kind, default, values=values, label=label, secret=is_secret(key)))
            where[key_item(prefs, (key,))] = f"{path}:{number}"
            elements[key] = (path, element)
    if not elements:
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares a key")
    return elements


# --- keys the code names -------------------------------------------------------------------------------


def _constants(text: str) -> dict[str, str]:
    return dict(_STRING_CONST.findall(text))


def _literal(rest: str) -> str | None:
    """A getter's default where it is a literal; None for null, an empty set, or a computed value."""
    match = _LITERAL.match(rest.strip())
    if match is None:
        return None
    if match.group(1) is not None:
        return match.group(1).replace('\\"', '"')
    return match.group(2) or match.group(3)


def _compatible(screen: str, code: str) -> bool:
    return screen == code or (screen == "enum" and code == "string")


def _code_keys(read: Callable[[str], str], prefs: str, github_prefs: str, screen_kinds: dict[str, str], keys: list[Key], where: dict[str, str]) -> None:
    """The keys the code reads or writes by name. Those no screen declares join the keys, with their type from
    the getter or setter and their first literal default; those a screen declares must agree with it in type. A
    screen key's default comes from the screen, or from the code's literal where the screen gives none."""
    shared = _constants(read(GITHUB_CONSTANTS))
    found: dict[tuple[str, str], list] = {}  # (file, key) -> [kind, default, where]
    for path, which in _CODE_FILES:
        file = prefs if which == "default" else github_prefs
        text = read(path)
        constants = {**shared, **_constants(text)}
        for number, line in enumerate(text.splitlines(), 1):
            for pattern in (_GETTER, _SETTER):
                match = pattern.search(line)
                if match is None:
                    continue
                kind = _KINDS[match.group(1)]
                key = match.group(2) or constants.get(match.group(3) or "")
                if key is None:
                    raise ScanError(f"{path}:{number}: the key is {match.group(3)}, which isn't a string constant this scanner reads")
                default = _literal(match.group(4)) if pattern is _GETTER else None
                if file == prefs and key in screen_kinds:
                    if not _compatible(screen_kinds[key], kind):
                        raise ScanError(f"{path}:{number}: {key} is read as {kind}, but its screen stores {screen_kinds[key]}")
                    if default is not None:
                        _fill_default(keys, prefs, key, default)
                    continue
                entry = found.setdefault((file, key), [kind, None, f"{path}:{number}"])
                if entry[0] != kind:
                    raise ScanError(f"{path}:{number}: {key} is read as {kind} and elsewhere as {entry[0]}")
                if entry[1] is None and default is not None:
                    entry[1] = default
    for (file, key), (kind, default, at) in found.items():
        keys.append(Key(file, (key,), kind, default, secret=is_secret(key)))
        where[key_item(file, (key,))] = at


def _fill_default(keys: list[Key], prefs: str, name: str, default: str) -> None:
    """A screen key with no android:defaultValue takes the code's literal (firmware_settings_colour's 0)."""
    for index, key in enumerate(keys):
        if key.file == prefs and key.key == (name,) and key.default is None and key.type != "picker_uri":
            keys[index] = Key(key.file, key.key, key.type, default, values=key.values, label=key.label, secret=key.secret)
            return


# --- places ------------------------------------------------------------------------------------------


def _preference_files(read: Callable[[str], str], prefs: str, places: dict[str, Place], where: dict[str, str]) -> str:
    """The default SharedPreferences file, named after the package, and the gitHubProd build's second file.
    Both are private: adb can't read or write them."""
    module = read(APP_MODULE).splitlines()
    line = find(module, "PreferenceManager.getDefaultSharedPreferences(context)", APP_MODULE, "the preferences provider")
    places[prefs] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{prefs}"),))
    where[place_item(prefs)] = f"{APP_MODULE}:{line}"
    for number, text in enumerate(read(GITHUB_MODULE).splitlines(), 1):
        match = _PREFS_NAME.search(text)
        if match:
            name = f"{match.group(1)}.xml"
            places[name] = Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{name}"),))
            where[place_item(name)] = f"{GITHUB_MODULE}:{number}"
            return name
    raise ScanError(f'{GITHUB_MODULE}: no getSharedPreferences("…", Context.MODE_PRIVATE)')


def _declared(elements: dict[str, tuple[str, ET.Element]], key: str) -> tuple[str, ET.Element]:
    if key not in elements:
        raise ScanError(f"{SCREEN_DIRS[-1]}: no screen declares {key}")
    return elements[key]


def _roms(read: Callable[[str], str], elements: dict[str, tuple[str, ET.Element]], prefs: str, places: dict[str, Place], where: dict[str, str]) -> None:
    """The ROM folder: picked on the ROMs screen or from the ROM list, with the grant persisted. No default, no
    marker: melonDS writes nothing of its own into it."""
    path, element = _declared(elements, "rom_search_dirs")
    if element.get(APP + "persistPermissions") != "true" or element.get(APP + "type") != "directory":
        raise ScanError(f"{path}: rom_search_dirs isn't a directory pick with persistPermissions")
    for token_path, token, context in _GRANT_TOKENS:
        find(read(token_path).splitlines(), token, token_path, context)
    places["roms"] = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    where[place_item("roms")] = where[key_item(prefs, ("rom_search_dirs",))]


def _saves_and_states(
    read: Callable[[str], str], elements: dict[str, tuple[str, ET.Element]], prefs: str, keys: list[Key], places: dict[str, Place], where: dict[str, str]
) -> None:
    """Saves go beside a ROM melonDS found under its ROM folder, else to Android/data/<pkg>/files/saves; a
    picked folder takes effect once use_rom_dir is off. Save states follow the saves folder unless the private
    save_state_location moves them."""
    repository = read(REPOSITORY).splitlines()
    for token in _SAVES_TOKENS:
        find(repository, token, REPOSITORY, "the saves rule")
    for token in _STATES_TOKENS:
        find(repository, token, REPOSITORY, "the states rule")
    roms_repository = read(ROMS_REPOSITORY).splitlines()
    find(roms_repository, "getRomFromUri(uri, null)", ROMS_REPOSITORY, "a ROM opened by URI")
    find(roms_repository, "getRomFromUri(file.uri, directory.uri)", ROMS_REPOSITORY, "a scanned ROM")
    find(read(SRAM).splitlines(), "replaceAfterLast('.', \"sav\"", SRAM, "the save file's name")
    path, element = _declared(elements, "sram_dir")
    if element.get(ANDROID + "dependency") != "use_rom_dir":
        raise ScanError(f"{path}: sram_dir no longer depends on use_rom_dir")
    switch_path, switch = _declared(elements, "use_rom_dir")
    if switch.get(ANDROID + "disableDependentsState") != "true":
        raise ScanError(f"{switch_path}: use_rom_dir no longer disables its dependents while on")
    location = next((key for key in keys if key.file == prefs and key.key == ("save_state_location",)), None)
    if location is None or location.default != "save_dir":
        raise ScanError(f"{REPOSITORY}: the states rule defaults to save_dir, but the screen's default is {location.default if location else None!r}")
    needs = (Condition(prefs, ("use_rom_dir",), "false"),)
    places["saves"] = Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=needs),),
    )
    where[place_item("saves")] = f"{REPOSITORY}:{find(repository, _SAVES_TOKENS[3], REPOSITORY, 'the saves rule')}"
    places["states"] = Place("folder", purpose="states", at=(Alternative("saves"),), moved_by=(Mover("preference", name="save_state_location"),))
    where[place_item("states")] = f"{REPOSITORY}:{find(repository, _STATES_TOKENS[0], REPOSITORY, 'the states rule')}"


def _bios(read: Callable[[str], str], elements: dict[str, tuple[str, ET.Element]], places: dict[str, Place], where: dict[str, str]) -> None:
    """The DS and DSi BIOS folders, each picked, and the files each must hold, from the verifier's table. A file
    only one folder holds is that folder's marker."""
    verifier = read(VERIFIER).splitlines()
    tables: dict[str, dict[str, str]] = {}  # console -> file name -> function
    rows: dict[str, int] = {}
    console = None
    for number, line in enumerate(verifier, 1):
        match = _BIOS_BLOCK.match(line)
        if match:
            console = match.group(1)
            tables[console] = {}
            rows[console] = number
            continue
        if console is None:
            continue
        entry = _BIOS_ENTRY.match(line)
        if entry:
            tables[console][entry.group(1)] = entry.group(2)
        elif line.strip() == ")":
            console = None
        elif line.strip():
            raise ScanError(f"{VERIFIER}:{number}: can't read this line of the {console} BIOS table")
    if set(tables) != set(BIOS_PLACES):
        raise ScanError(f"{VERIFIER}: BIOS tables for {sorted(tables) or 'no console'}, not DS and DSi")
    holds = {console: tuple(BiosFile(name, _sizes(verifier, function, name)) for name, function in table.items()) for console, table in tables.items()}
    pickers = {element.get(APP + "consoleType"): path for path, element in elements.values() if element.get(APP + "consoleType")}
    for console, place in BIOS_PLACES.items():
        if console.lower() not in pickers:
            raise ScanError(f"{SCREEN_DIRS[-1]}: no screen picks the {console} BIOS folder (app:consoleType)")
        elsewhere = {entry.name for other, files in holds.items() if other != console for entry in files}
        unique = [entry.name for entry in holds[console] if entry.name not in elsewhere]
        places[place] = Place(
            "folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker=unique[0] if len(unique) == 1 else None, holds=holds[console]
        )
        where[place_item(place)] = f"{VERIFIER}:{rows[console]}"


def _sizes(verifier: list[str], function: str, name: str) -> tuple[int, ...] | None:
    """The sizes a verifier function accepts for its file, or None where it only checks the file exists."""
    start = find(verifier, f"private fun {function}(configurationDir: DocumentFile)", VERIFIER, "the BIOS table")
    end = next((index for index in range(start, len(verifier)) if _BIOS_FUNCTION.match(verifier[index]) or verifier[index].startswith("}")), len(verifier))
    body = "\n".join(verifier[start:end])
    names = set(_BIN_NAME.findall(body))
    if names != {name}:
        raise ScanError(f"{VERIFIER}:{start}: {function} checks {sorted(names) or 'no file'}, not {name}")
    sizes = tuple(int(size, 16) for size in _HEX_SIZE.findall(body))
    if sizes:
        return sizes
    if "isFile" in body:
        return None
    raise ScanError(f"{VERIFIER}:{start}: {function} has no size rule and no isFile check")


# --- build, version, input ---------------------------------------------------------------------


def _int_constant(app_config: list[str], name: str) -> int:
    constants = dict(_INT_CONST.findall("\n".join(app_config)))
    seen: set[str] = set()
    while name in constants and name not in seen:
        seen.add(name)
        name = constants[name]
    if _INT.match(name):
        return int(name)
    raise ScanError(f"{APP_CONFIG}: can't resolve {name} to a number")


def _build(gradle: list[str], app_config: list[str], workflow: list[str]) -> tuple[Build, str]:
    """The package and target SDK from defaultConfig, and the variant the release workflow assembles."""
    start = find(gradle, "defaultConfig {", GRADLE, "the Android build")
    package = target = number = None
    for index in range(start, len(gradle)):
        line = gradle[index]
        if line.startswith("    }"):
            break
        if (match := _APP_ID.match(line)) and package is None:
            package, number = match.group(1), index + 1
        if match := _TARGET.match(line):
            target = int(match.group(2)) if match.group(2) else _int_constant(app_config, match.group(1))
    if package is None or target is None:
        raise ScanError(f"{GRADLE}: defaultConfig has no applicationId or no targetSdk")
    variant = None
    for line in workflow:
        if match := _ASSEMBLE.search(line):
            variant = match.group(1)[0].lower() + match.group(1)[1:]
    if variant is None:
        raise ScanError(f"{WORKFLOW}: no :app:assemble<Variant>Release step")
    if variant != FLAVOR:
        raise ScanError(f"{WORKFLOW}: the release is built from {variant}, not {FLAVOR}")
    find(workflow, f"apk/{FLAVOR}/release/", WORKFLOW, "the release asset")
    for flavor in ("gitHub", "prod"):
        find(gradle, f'create("{flavor}")', GRADLE, "the product flavors")
    return Build(package, FLAVOR, target), f"{GRADLE}:{number}"


def _version(app_config: list[str]) -> tuple[str, str]:
    for number, line in enumerate(app_config, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{APP_CONFIG}:{number}"
    raise ScanError(f"{APP_CONFIG}: no versionName")


def _input(processor: list[str]) -> tuple[Input, str]:
    """A bind matches by keycode from any pad; nothing holds a modifier."""
    line = find(processor, "controllerConfiguration.keyToInput(keyEvent.keyCode)", INPUT_PROCESSOR, "the key handler")
    return Input("by_keycode", None), f"{INPUT_PROCESSOR}:{line}"
```

In `src/reap/scan/apps/__init__.py`, change the import to `from reap.scan.apps import esde, melonds, ppsspp, retroarch`
and `SCANNERS` to `{"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds}`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/test_scan_melonds.py`
Expected: 38 passed. The line-number assertions depend on the fixtures as written here (`where` for
`saves` at `REPOSITORY:88`, `states` at `:99`, `bios_ds` at `VERIFIER:51`, `bios_dsi` at `:56`, `theme` at
`pref_general.xml:6`, the two preference files at `:7` and `:6`, `last_version` at `MIGRATOR:6`, `rom_search_dirs`
at `pref_roms.xml:6`, `build` at `:9`, `version` at `:8`, `input` at `:5`, the constant key at
`AndroidRAUserAuthStore.kt:12`); if a fixture is reflowed, correct the number to the line the token is on, never
the scanner.

- [ ] **Step 5: Update `docs/architecture.md`**

Change the `scan/apps/` Modules row to: ``| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`), registered in `SCANNERS`; `cpp` holds the C++-reading helpers the C++ scanners share | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |``.
In the Testing seams table, the `app source` row's last cell becomes: ``` `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py` and `tests/test_scan_melonds.py`: `read` over a made-up source tree ```.

- [ ] **Step 6: Write your task file and run the whole suite on both Pythons**

Write `tasks/2026-10-15-melonds-scanner-task-2-scanner.md` in the repo's task-file shape (see
`tasks/2026-10-15-melonds-scanner-task-1-format-5.md` on this branch; stamps from `date "+%Y-%m-%d %H:%M %Z"`).

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; Task 1's count + 38 passed, 1 skipped.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/melonds.py src/reap/scan/apps/__init__.py tests/test_scan_melonds.py docs/architecture.md tasks/2026-10-15-melonds-scanner-task-2-scanner.md
git commit -m "feat: melonDS's scanner: its preference screens and code keys, its picked folders, saves beside scanned ROMs, the BIOS files"
```

### Task 3: Store melonDS's scan

This is the scanner's first real run. It fetches melonDS's source from GitHub, so it needs the network.

**Files:**
- Create (generated by `accept`): `src/reap/data/apps/melonds.scan.json`, `src/reap/data/apps/melonds.yaml`
- Modify: `docs/topics/scanning.md` (the Starting facts rows for melonDS and WatermelonDS), `docs/spec.md` (the
  Status paragraph), `docs/topics/writing.md` (the hotkeys note that lists melonDS among apps with none)
- Create: `tasks/2026-10-15-melonds-scanner-task-3-stored-scan.md` (the comparison with the earlier facts)

**Interfaces:**
- Consumes: everything from Tasks 1 and 2.
- Produces: melonDS's stored scan (60 keys in 7 places, no systems, at `2.0.1`) and mapping, which impl-07
  (raw-key validation, the mapping's schema) and the phase-3 gate (every melonDS route is by hand) build on. The
  mapping holds `reviewed` and `settings: {}` only.

- [ ] **Step 1: Scan melonDS**

Run, from the worktree root: `uv run python -m reap.scan apps scan melonds`
Expected, for `2.0.1`:

```text
melonds 2.0.1 (5ec3648) against no stored scan
  No stored scan yet: 60 keys in 7 places. Accept to store them.
```

That adds up as 50 screen keys and 7 code-only keys in `me.magnum.melonds_preferences.xml` (57: 18 bool, 16
enum, 9 int (7 ints and the 2 longs), 5 `picker_uri`, 9 string), and 3 keys in
`preferences-github.xml` (`github_check_for_updates` bool, `github_updates_last_check` int,
`github_updates_skip_version` string); the places `bios_ds`, `bios_dsi`, `me.magnum.melonds_preferences.xml`,
`preferences-github.xml`, `roms`, `saves`, `states`. If melonDS has tagged a newer `N.N.N` since, the release and
numbers differ: record what you got in the task file.

A failure here is a scanner problem with the real source. Fix the scanner and its test on a made-up tree in
the new shape, then rerun. If one round of fixing doesn't settle it, stop and report what's unknown.

- [ ] **Step 2: Compare with the earlier facts**

The earlier project recorded 52 melonDS keys in
`/Users/andy/Projects/retro-emulation-scripts/discovered/apps/melonds.json` (`settings`, a dict keyed by the
bare key name, each with `at`, `from`, and sometimes `type`, `default` and `domain`; none has a `file`). Compare
with a short script in your scratch folder, run with `python3 -I` from outside that repository, passing both file
paths as arguments (the scan's keys come from `src/reap/data/apps/melonds.scan.json` after Step 3; simplest is to
run the script after Step 3). Write in the task file how many keys each side has, which names are only on one
side, and why. These are the expected differences, to check rather than assume (the research measured them at the
same commit, `tasks/2026-10-15-melonds-research.md` H):

- **only in the scan, 7 names (8 entries):** `ra_username`, `ra_token`, `ra_hash_library_last_updated`,
  `last_version`, `github_updates_last_check`, `github_updates_skip_version`, and `github_check_for_updates` in
  both files. The earlier project read neither the RetroAchievements classes, the migrator nor the `gitHub` and
  `gitHubProd` source sets;
- **only in the earlier data: none.** Every one of its 52 is in the scan. (`input_show_soft`, a legacy key the
  first start removes, is in neither: the scanner reads no migration but `Migrator.kt`.)
- **types differ on 7,** all untyped in the earlier data: the 5 string sets (`picker_uri`), `firmware_settings_colour`
  (int), `internal_mac_address` (string). Every typed earlier key agrees;
- **defaults:** equal wherever the earlier data has one (its 43 are the 43 XML defaults; `rom_sorting_mode`
  differs only in quoting). The scan adds the code literals the earlier data lacked: `firmware_settings_colour`
  `0`, `rom_sorting_mode` `alphabetically`, `last_version` `6`, `ra_hash_library_last_updated` `0`,
  `github_check_for_updates` `true`, `github_updates_last_check` `-1`. Bools are `true`/`false`, as
  SharedPreferences writes them.

Record in the task file, for the melonDS route and impl-07: that `theme` declares `light` but the first start
writes `system` on SDK 29 and later, and `enable_jit` declares `true` but the code default is "a 64-bit ABI is
available", so the stored defaults are the declared ones (Global Constraints: a computed default is not a
default); that `audio_latency` is hidden by a feature switch and read by nothing; that `github_check_for_updates`
is written to the default file by its screen and read from `preferences-github` by the update check, where
nothing writes it; that every key is private, so melonDS's settings reach it by hand; and that the in-app
backup is switched off at `2.0.1` with no adb trigger, so it is not an import route.

If a group differs in a way that shows the scanner missing real keys, fix the scanner before accepting.

- [ ] **Step 3: Accept**

Run: `uv run python -m reap.scan apps accept melonds`
Expected: `melonds: accepted 2.0.1 (5ec3648): 60 keys in 7 places`.
`src/reap/data/apps/melonds.scan.json` and `melonds.yaml` now exist. The mapping holds the `reviewed` line and
`settings: {}`; its routes are later work, with the user.

Check the stored scan by eye: `format` is 5; `build` is `{"package": "me.magnum.melonds", "flavor": "gitHubProd",
"target_sdk": 36}`; `version` is `2.0.1`; `input` is `{"autodetect": "by_keycode", "modifier": null}`; `systems`
is `null`; `saves` has `"at": [{"base": "beside_rom", "when": "in_roms"}, {"base": "app_external", "path": "saves",
"when": "always"}]` and one `picker` mover with `"needs": [{"file": "me.magnum.melonds_preferences.xml", "key":
["use_rom_dir"], "is": "false"}]`; `states` is at `saves`, moved by the preference `save_state_location`;
`bios_ds` holds `bios7.bin` `[16384]`, `bios9.bin` `[4096]`, `firmware.bin` `[131072, 262144, 524288]` and has no
marker; `bios_dsi` holds `bios7.bin` `[65536]`, `bios9.bin` `[65536]`, `firmware.bin` `[131072]`, `nand.bin` with no
sizes, and `"marker": "nand.bin"`; `roms` is at `none`, moved by the picker kept in the grant table; the two
preference files are `private` under `shared_prefs/`; the three secrets (`firmware_settings_nickname`, `ra_token`,
`ra_username`) carry `"secret": true`; `theme` has three values with the labels `Light`, `Dark`, `System default`
and `"default": "light"`; `bios_dir`, `dsi_bios_dir`, `sram_dir`, `rom_search_dirs` and `dsi_camera_static_image`
are `picker_uri` with no default; `last_version`, `ra_hash_library_last_updated` and `github_updates_last_check`
are `int`; every screen key has a `label`; no key has `per_game`, `saved: false` or `list`.

- [ ] **Step 4: Check that the scan is deterministic**

Run: `uv run python -m reap.scan apps scan melonds --reviewed`
Expected: `melonds 2.0.1: reproduces the stored scan`.

Run: `uv run python -m reap.scan apps scan melonds`
Expected: the report ends with `No change.`

Run: `uv run python -m reap.scan apps scan retroarch --reviewed`, `… scan esde --reviewed` and `… scan ppsspp --reviewed`
Expected: each prints `<app> <release>: reproduces the stored scan` (the format-5 files from Task 1 still hold).

- [ ] **Step 5: Record the facts in the docs**

In `docs/topics/scanning.md`, "Starting facts", replace melonDS's row with:

``| melonDS | two private SharedPreferences files (`me.magnum.melonds_preferences.xml`, `preferences-github.xml`); the ROM, saves, DS BIOS and DSi BIOS folders are each picked in Android's folder picker, kept in the grant table and in a key | private | no storage permission; saves beside a scanned ROM, else `Android/data`; the in-app backup is switched off at `2.0.1` with no adb trigger, so no app-import route; 8 hotkey actions in a private binds file, no modifier. Scanned 2026-10-16 |``

and WatermelonDS's row with:

``| WatermelonDS | its own fork of melonDS (`SapphireRhodonite/WatermelonDS`, `0.8.0.rc2`), not a build of it | private | reap's `watermelonds` is `me.magnum.melondualds`; about 71 keys beyond melonDS's; its own scanner is later work |``

(Use the date `accept` ran, from `date +%F`.)

In `docs/spec.md`, the Status paragraph's sentence naming the built scanners gains melonDS: ``RetroArch's, ES-DE's, PPSSPP's and melonDS's scanners and stored scans are built``, and its `Updated` date becomes the day you commit.

In `docs/topics/writing.md`, "Hotkeys", the note ``An app with no hotkey keys at all gets one note. In the earlier project those were Dolphin, Eden, Vita3K, aPS3e, Xendroid, melonDS, Xemu and Pico8.`` becomes ``An app with no hotkey keys at all gets one note. In the earlier project those were Dolphin, Eden, Vita3K, aPS3e, Xendroid, Xemu and Pico8. melonDS has eight bindable actions in a private binds file reap doesn't store, and no modifier.``

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; Task 2's count, 1 skipped. The data files change no test except
`test_every_shipped_stored_scan_and_mapping_loads`, which now loads four apps. `tests/test_docs_terms.py` must
stay green.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

Write `tasks/2026-10-15-melonds-scanner-task-3-stored-scan.md` first (the Step 1 and 3 output lines, the Step 2
comparison and notes, the Step 4 lines).

```bash
git add src/reap/data/apps/melonds.scan.json src/reap/data/apps/melonds.yaml docs/topics/scanning.md docs/spec.md docs/topics/writing.md tasks/2026-10-15-melonds-scanner-task-3-stored-scan.md
git commit -m "feat: melonDS's stored scan, from 2.0.1"
```

If Step 1 or 2 changed the scanner or its test, add `src/reap/scan/apps/melonds.py` and
`tests/test_scan_melonds.py` to the same commit (scanning.md: an accepted scan and any change to its scanner
belong in one commit).

## After the run

- Copy the uncommitted `tasks/` and `plans/` files to the main checkout, and ask the user before removing the
  worktree. Merging needs the user's word.
- The schema has now reproduced on ES-DE, PPSSPP and melonDS, the three scanners phase 3 named. From here a
  `format` bump is the user's decision (`plans/2026-10-13-app-configuration.md`, phase 3).
- Next, per the user (2026-10-15): WatermelonDS's own scanner (a research pass, a design view and a plan), then
  coverage of the other pack apps over time; impl-06 and impl-07. Parked: labels for PPSSPP's keys;
  `keeps_foreign` for ES-DE's and RetroArch's files; `accept --reviewed`; the PPSSPP scanner-hardening minors
  in `tasks/2026-10-15-ppsspp-scanner-run.md`; melonDS's binds file and per-ROM config (design rows 3 and 10);
  the BIOS "in use" condition (row 7).

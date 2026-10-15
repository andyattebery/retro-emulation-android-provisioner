# PPSSPP Scanner Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task, on branch `ppsspp-scanner` created from `main` in a worktree (superpowers:using-git-worktrees), with a
> read-only pre-flight subagent applying Tasks 1–2's code in a scratch copy before Task 1, as the ES-DE plan
> was run (`tasks/2026-10-14-esde-scanner-run.md` has the mechanics a worktree session needs). Steps use
> checkbox (`- [ ]`) syntax for tracking.
>
> - **Tasks 1 and 3 need the network:** Task 1 re-accepts RetroArch (GitHub) and ES-DE (GitLab) after the schema
>   bump, and Task 3 scans PPSSPP's source from GitHub. A subagent can run all three; they aren't device steps.
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` that isn't committed on the
>   branch to the main checkout, then ask the user before removing it.
> - **Each implementer adds its own task file** (`tasks/2026-10-15-ppsspp-scanner-task-<N>-<slug>.md`) to its
>   commit by name, never `tasks/` as a whole (the controller's untracked run notes live there).

**Decided:** 2026-10-15, from `plans/2026-10-15-ppsspp-scanner-design.md` (the user: "the rest of your
recommendations for the decisions are fine"; the `when: offered` proposal was replaced by a `first_run` mover
with a `to` after the user asked for coherence with the existing `when` values), after the research in
`tasks/2026-10-15-ppsspp-research.md` (PPSSPP v1.20.4, commit `fa50bb1`).

**Goal:** Store PPSSPP's facts: its keys (885, in `ppsspp.ini` and `controls.ini`) and its places (the memstick
with its SDK-30 switch and two ways of choosing it, the two INI files, the per-game file as two places, saves and
states), read by a deterministic scanner from its source, after widening the stored scan's schema to the shapes
PPSSPP needs (`format` 3) and re-accepting RetroArch and ES-DE.

**Architecture:**
- **`reap.appdata` (layer 1), schema `format` 3:** a key's `per_game` (the app also writes it in its per-game
  file) and `written_as` (a template for an enum the app writes with more than its value); a file place's
  `keeps_foreign` (whether the app keeps lines it doesn't write; `saved: false` is redefined around it); a
  `first_run` mover's `to` (the one base a fixed first-run choice leads to); the type `binding`; a `list` whose
  `count` is `null`. `reap.scan.release.highest_tag` reads a missing third version number as 0.
  `reap.scan.compare` reports the new fields. RetroArch's and ES-DE's stored scans are re-accepted in the same
  change, as `scanning.md` requires of a `format` bump.
- **`reap.scan.apps.cpp` (layer 3):** the C++-reading helpers ES-DE's scanner has (a token's line, a method's
  body, a stripped comment, the lines a build compiles under `#if`s) move to one module both scanners import;
  the `#if` condition stays per app, because each app's macro model differs.
- **`reap.scan.apps.ppsspp` (layer 3):** a pure function from named files to a `Scan`. It reads
  `Core/Config.cpp`'s sixteen `ConfigSetting` tables under the `#if`s an Android `normal` arm64 build takes,
  with `g_sectionMeta` for each table's section(s), `Core/Config.h` for each member's C++ type and the struct
  initializers the three block tables reset to, and `Core/ConfigValues.h`, `Core/HLE/sceUtility.h` and
  `Common/Log.h` for named constants; `Common/Log/LogManager.cpp` for the `[Log]` keys; `Core/KeyMap.cpp` for
  `controls.ini`'s names under its `#if`s; the memstick's default, threshold, picker, grant and private file
  from `UI/NativeApp.cpp`, `android/jni/app-android.cpp`, the two Java activities, `Core/Util/MemStick.cpp` and
  `UI/MemStickScreen.cpp`; the folders and the per-game file from `Core/Util/PathUtil.cpp`; the build from
  `android/build.gradle.kts`; the version from `README.md` (the tree holds no version string). Tested on a
  made-up tree.
- **PPSSPP's stored scan and mapping,** from the real source, with the comparison against the earlier project's
  823 keys explained in the task file.

**Tech Stack:** Python ≥3.11, PyYAML, the `git` executable (maintainers only), pytest.

**Spec:**
- `docs/spec.md` feature 13;
- the mechanism: `docs/topics/scanning.md` ("The stored scan", "Places", "Building or fixing a scanner");
- what the facts serve: `docs/topics/settings.md` (folders, an app's data folder) and `docs/topics/writing.md`
  ("Where a place is now", "The file route", "Encoders and formats");
- the decisions: `plans/2026-10-15-ppsspp-scanner-design.md`; `plans/2026-10-13-app-configuration.md`, phase 3.

**Prerequisite:** `main` at or after `f243cb4` (the ES-DE scanner merged: `format` 2, `reap.scan.apps.esde`;
suite 532 passed, 2 skipped on 3.13 and 3.11).

**Not in this plan:**
- melonDS's scanner (the third phase-3 task; the schema may move again for it);
- the ES-DE and PPSSPP routes (impl-07's mapping schema, impl-09), `data_folder` validation (impl-07; the rule
  that PPSSPP's memstick must not be a folder named `PSP` is written into settings.md here and built there);
- labels for PPSSPP's keys (a later scanner change, no `format` bump);
- `keeps_foreign` for ES-DE's and RetroArch's files (each is a scanner fact to read from its writer; a later
  scanner change shows as Changed);
- `accept APP --reviewed` (parked by impl-05's final review).

## Global Constraints

- **Docs first** (project CLAUDE.md): every schema change lands in `docs/topics/scanning.md` in the same
  commit as `reap.appdata`; every task keeps `docs/architecture.md` true for the code it adds.
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`): `reap.appdata` is
  layer 1 (imports only `reap.errors` and PyYAML); `reap.scan` is layer 3 (imports only layers 0–2); modules
  inside `reap.scan.apps` may import each other; no unit imports `reap.scan`.
- **Closed schema:** every vocabulary lives once, as a tuple in `reap.appdata`, and a dataclass refuses any
  other value in `__post_init__`. The new values and fields are exactly: type `binding`; `Key.written_as`
  (only with `values`; must hold `{value}`) and `Key.per_game` (written only when `true`);
  `Place.keeps_foreign` (only on a file with a format; written only when stated); `Mover.to` (only on a
  `first_run` mover; a base or another place); `ListRule.count` may be `None` (written `null`).
- **`format` 3:** the top level is, in order, `format`, `app`, `build`, `source`, `version`, `places`,
  `input`, `systems`, `keys`. A key's fields are, in order, `file`, `key`, `type`, `default`, `values`,
  `values_from`, `written_as`, `label`, `secret`, `saved`, `per_game`, `list`, with `secret` written only when
  `true`, `saved` only when `false`, `per_game` only when `true`. A place's fields are, in order, `kind`,
  `purpose`, `format`, `keys_from`, `keeps_foreign`, `scope`, `layering`, `at`, `moved_by`, `marker`. A
  mover's are `by`, `file`, `key`, `name`, `kept`, `to`. A stored scan in another format is refused with the
  message to accept the app again, and `accept` replaces it.
- **Every `format` bump re-accepts every stored app in the same change** (`scanning.md`, phase 3): Task 1
  re-accepts RetroArch and ES-DE and commits the regenerated files; `reap-scan apps scan <app> --reviewed`
  then reproduces each. Each regenerated file changes by its `format` line and nothing else.
- **Determinism:** the same commit gives byte-identical stored-scan text; lines end in LF on every OS.
- **No line numbers in the stored scan;** `where` is for the report only, with an entry for `build`,
  `version`, `input`, every place and every key.
- **Values as the app writes them:** a `bool` default is `True`/`False`, a `float` has six decimals
  (`1.150000`), a `hex` has PPSSPP's `0x` prefix and width (`0x00000000`, `0x0000000000000000`), a `string` is
  its text; a `binding` has no default (the default map depends on the device).
- **No network in tests.** The scanner's tests run on a made-up tree; CLI and compare tests use fakes.
- **The earlier project's file** `retro-emulation-scripts/discovered/apps/ppsspp.json` is read only through a
  summarising script run with `python3 -I` from a directory outside that repository, passing the path as an
  argument; facts only, nothing copied into reap's data (memory `reference-projects-not-patterns`).
- **Python:** run the whole suite on both supported versions: `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`.
- **Git:** work on branch `ppsspp-scanner`, not `main`. Each implementer subagent (Opus) commits its own work
  on that branch without asking. The user's standing words for this repo: "sub agents should commit on their
  own in this repo and don't prompt me". Quote them in each implementer's brief. Short messages, no trailers.
  Merging into `main`, pushing, or opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **A `#if` in a `ConfigSetting` table naming a macro the scanner doesn't know** (a platform, an architecture
   or a `defined()` name outside the known sets). It must be a scanner problem, not a key silently kept or
   dropped. Test in Task 2, `test_an_unknown_macro_is_a_scanner_problem`.
2. **A `ConfigSetting(` line the parser can't read** (a new argument shape, a constructor of a C++ type the
   scanner doesn't map, a flag it doesn't know, a named constant it can't resolve). Each is a scanner problem
   naming the file and line, never a key with a guessed type or default. Tests in Task 2,
   `test_an_unreadable_setting_line_is_a_scanner_problem`, `test_an_unknown_member_type_is_a_scanner_problem`,
   `test_an_unknown_flag_is_a_scanner_problem`, `test_an_unresolved_constant_is_a_scanner_problem`.
3. **A table without a `g_sectionMeta` row, or a row naming a table that isn't there.** A scanner problem: a
   key's section comes only from that table. Test in Task 2, `test_a_table_without_a_section_row_is_a_scanner_problem`.
4. **The scoped-storage threshold changing** (`androidVersion >= 30` becoming 31). The number is read, so the
   memstick's `sdk` range changes and compare reports it; the tokens around it vanishing is a scanner problem.
   Tests in Task 2, `test_the_scoped_storage_threshold_is_read` and `test_a_moved_memstick_default_is_a_scanner_problem`.
5. **A block table's line literal that PPSSPP ignores.** The three block structs reset to their declaration's
   initializers, so `SwipeSmoothing` reads `0.3f` on its line but is `0.5` in effect: the scanner stores the
   struct's value. Test in Task 2, `test_a_block_struct_initializer_wins_over_the_line_literal`. And the
   schema side: `saved: false` plus `keeps_foreign` carry what a written value lives through
   (`test_keeps_foreign_is_written_only_when_stated` in Task 1, `test_never_saved_keys_and_the_files_that_keep_them`
   in Task 2).

---

## Run outcome (2026-10-15)

What the run corrected, each with the lines of this plan it amends (this file's line numbers). The code blocks
below are left as written; where they differ from it, the committed code on the branch is the reference. Each
ruling's reasoning is in the task files (`tasks/2026-10-15-ppsspp-scanner-task-*.md`).

- **Pre-flight I-1** (line 205): `place_json` joins `tests/test_appdata.py`'s imports, after `place_item`.
- **Pre-flight I-2** (lines 180, 244, 734): the two "another format" tests turn format 3 into 2 (the appdata
  test matches `format 2.*accept`); `tests/test_scan_cli.py` joins Task 1's Files and its commit.
- **Pre-flight I-3** (lines 1476–1504, 1841, 2610–2634): `_gradle_block` takes an `after` index and
  `_build` reads the flavor inside `productFlavors`; the made-up tree gains a `sourceSets` block; the build
  fact moves to `build.gradle.kts:16`.
- **Pre-flight I-4** (lines 2725, 2734–2741): Task 3 Step 2's groups are 24 only in the earlier data
  (3 + 17 + 4), 86 only in the scan, 95 type differences (the 68 `controls.ini` keys are `binding` vs `string`),
  21 function defaults, and the earlier data's `CfgFlag::PER_GAME` (36) and `0` (20) defaults explained.
- **Pre-flight I-5** (lines 729, 2670, 2803): Task 1 defines 11 tests; the suite counts became 543 after
  Task 1, 586 after Task 2 as planned, 590 after the review fixes.
- **Pre-flight M-1** (line 2662): architecture.md's Testing seams cell with balanced backticks.
- **Pre-flight M-2** (line 671): scanning.md's "Where it is now" sentence links writing.md's list.
- **Pre-flight M-3** (line 861): one helper message changed: an unterminated `#if` reads "a #if never ends".
- **Task 1 review** (lines 448–455, `Place.__post_init__`; 520–558, `Facts.__post_init__`): the shared-path
  check skips `none` bases and keys its map `(base, path) -> {keys_from: name}`; a `first_run` mover's `to`
  refuses its own place and `none`; `keeps_foreign` must be a bool (commit `bb6af9d`).
- **Task 2 review** (Task 2 Step 4, lines 2142–2144, 2398–2402, 2452; Step 2's tests): an unreadable enum
  line breaks its enum; a resetting struct's member with no initializer stores no default; a table line that
  isn't a `ConfigSetting(` line, blank or comment-only is a scanner problem; a negative test for the bounded
  flavor search (commit `ef8143c`).
- **Task 3** (line 692): writing.md's "App Private Data" phrase names the `Android/data` folder. Its ruling 3
  (no plan line): no enum in the four headers has an enumerator on its `enum … {` line.
- **Final review** (the final fix wave): scanning.md's `per_game` rule for a file with no `per_game` key,
  PPSSPP's free-keyed sections, PPSSPP's release rule and ES-DE's unread `keeps_foreign`; writing.md's link to
  the `binding` encoding; token checks for the two default rules and the `CanResetToDefault` form; ppsspp.py's
  docstring; the task-3 file's touch-`Scale` ruling.
- **Format 4** (no plan line): after the run, the user chose stored-scan `format` 4, where a place whose
  `keys_from` isn't `own` states which of its source's keys it `takes` (`all` or `per_game`), over the final
  review's `per_game` sentence in scanning.md. In the same change, the 60 touch `Scale` keys and
  `DisplayLayout.Portrait`'s `DisplayOffsetY` and `ImmersiveMode` store no default, a test loads every shipped
  stored scan and mapping, and all three apps are re-accepted (`tasks/2026-10-15-ppsspp-scanner-format-4.md`).

### Task 1: Schema `format` 3, and RetroArch and ES-DE re-accepted

**Files:**
- Modify: `src/reap/appdata.py` (`FORMAT`, `TYPES`, `Mover`, `Place`, `ListRule`, `Key`, `Facts`, the JSON
  forms, `_key_from`)
- Modify: `src/reap/scan/compare.py` (the diff fields)
- Modify: `src/reap/scan/release.py` (`highest_tag`)
- Modify: `tests/test_appdata.py`, `tests/test_scan_compare.py`
- Create: `tests/test_scan_release.py`
- Modify: `docs/topics/scanning.md`, `docs/topics/writing.md`, `docs/topics/settings.md`
- Regenerate (by `accept`, network): `src/reap/data/apps/retroarch.scan.json`, `src/reap/data/apps/esde.scan.json`
- Create: `tasks/2026-10-15-ppsspp-scanner-task-1-format-3.md`

**Interfaces:**
- Produces, in `reap.appdata`:
  - `FORMAT = 3`; `TYPES` gains `"binding"`
  - `Mover(by, file=None, key=None, name=None, kept=None, to=None)`: `to` only on `first_run`
  - `Place(kind, purpose=None, format=None, keys_from=None, keeps_foreign=None, scope=None, layering=None, at=(), moved_by=(), marker=None)`
  - `ListRule(first, count)` where `count: int | tuple[str, ...] | None`
  - `Key(file, key, type, default=None, values=None, values_from=None, written_as=None, label=None, secret=False, saved=True, per_game=False, list_=None)`
  - `Facts` refuses: a `per_game` key whose file no `game`-scoped place takes keys from (unless the key's own
    place is `game`-scoped); two file places sharing a base and path with the same `keys_from`; a mover's `to`
    that is neither a base nor a place
  - `dump_stored` writes `keeps_foreign` after `keys_from`, `written_as` after `values_from`, `per_game` after
    `saved`, `to` after `kept`, and `"count": null`
- Produces, in `reap.scan.release`: `highest_tag` reads a missing optional group as 0.
- Produces, in `reap.scan.compare`: `written_as`, `per_game` in a key's Changed fields; `keeps_foreign` in a
  place's.
- Consumed by Task 2 (the scanner builds these) and Task 3 (the CLI, unchanged, stores them).

- [ ] **Step 1: Write the failing tests**

In `tests/test_appdata.py`, extend the fixtures. Add to the import list `ListRule` if it isn't there (it is),
and add to `PLACES`, after the `"gamelist.xml"` entry:

```python
    "controls.ini": Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/controls.ini"),)),
    "game_controls": Place(
        "file", format="ini", keys_from="controls.ini", scope="game", layering="first", at=(Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini"),)
    ),
    "memstick": Place(
        "folder",
        at=(Alternative("shared", when="path_access"), Alternative("none", sdk=(30, None))),
        moved_by=(Mover("picker", kept="grant"), Mover("first_run", to="app_external")),
        marker="PSP/SYSTEM/ppsspp.ini",
    ),
```

Add to `KEYS`, after the `gamelist.xml` key:

```python
    Key("controls.ini", ("ControlMapping", "Cross"), "binding", per_game=True),
    Key(CFG, ("video_driver",), "enum", "3", values=(("0", "gl"), ("3", "vulkan")), written_as="{value} ({label})"),
    Key(CFG, ("recent{n}",), "string", list_=ListRule(0, None)),
```

In `test_the_stored_scan_is_laid_out_for_diffs`, change the first assertion's format line to `'  "format": 3,'`
and add these assertions after the `gamelist.xml` key assertion:

```python
    assert '    {"file": "controls.ini", "key": ["ControlMapping", "Cross"], "type": "binding", "per_game": true},' in lines
    assert '    {"file": "retroarch.cfg", "key": ["recent{n}"], "type": "string", "list": {"first": 0, "count": null}},' in lines
    assert (
        '    {"file": "retroarch.cfg", "key": ["video_driver"], "type": "enum", "default": "3", '
        '"values": [{"value": "0", "label": "gl"}, {"value": "3", "label": "vulkan"}], "written_as": "{value} ({label})"},'
    ) in lines
    assert '    "controls.ini": {"kind": "file", "format": "ini", "keys_from": "own", "keeps_foreign": true, "at": [{"base": "data", "path": "PSP/SYSTEM/controls.ini", "when": "always"}], "moved_by": []},' in lines
    assert (
        '    "memstick": {"kind": "folder", "at": [{"base": "shared", "when": "path_access"}, {"base": "none", "when": "always", "sdk": [30, null]}], '
        '"moved_by": [{"by": "picker", "kept": "grant"}, {"by": "first_run", "to": "app_external"}], "marker": "PSP/SYSTEM/ppsspp.ini"},'
    ) in lines
```

Add these tests after `test_a_stored_scan_has_no_at_volume_root`:

```python
def test_per_game_is_written_only_when_true():
    assert "per_game" not in key_json(Key(CFG, ("a",), "int"))
    assert key_json(Key(CFG, ("a",), "int", per_game=True))["per_game"] is True
    assert list(key_json(Key(CFG, ("a",), "int", "1", secret=True, saved=False, per_game=True))) == ["file", "key", "type", "default", "secret", "saved", "per_game"]


def test_written_as_needs_values_and_names_the_value():
    with pytest.raises(ValueError, match="written_as"):
        Key(CFG, ("a",), "int", written_as="{value}")
    with pytest.raises(ValueError, match="written_as"):
        Key(CFG, ("a",), "enum", values=(("1", "x"),), written_as="({label})")
    key = Key(CFG, ("a",), "enum", values=(("1", "x"),), written_as="{value} ({label})")
    assert list(key_json(key)) == ["file", "key", "type", "values", "written_as"]


def test_a_first_run_mover_may_name_where_it_leads():
    assert Mover("first_run", to="app_external").to == "app_external"
    with pytest.raises(ValueError, match="only a first_run mover has to"):
        Mover("picker", kept="grant", to="app_external")
    with pytest.raises(ValueError, match="isn't a base or a place"):
        Facts(FACTS.build, "1", {"d": Place("folder", at=(Alternative("none"),), moved_by=(Mover("first_run", to="elsewhere"),))}, None, ())
    place = Place("folder", at=(Alternative("none"),), moved_by=(Mover("first_run", to="app_external"),))
    assert place_json(place)["moved_by"] == [{"by": "first_run", "to": "app_external"}]


def test_a_list_count_may_be_null():
    key = Key(CFG, ("Path{n}",), "string", list_=ListRule(0, None))
    assert key_json(key)["list"] == {"first": 0, "count": None}
    text = dump_stored(StoredScan("retroarch", SOURCE, Facts(FACTS.build, "1", {CFG: PLACES[CFG]}, None, (key,))))
    assert '"list": {"first": 0, "count": null}' in text


def test_a_per_game_key_needs_a_game_place_taking_its_file():
    places = {CFG: PLACES[CFG]}
    with pytest.raises(ValueError, match="per_game, but no game place takes"):
        Facts(FACTS.build, "1", places, None, (Key(CFG, ("a",), "int", per_game=True),))
    places["game"] = Place("file", format="retroarch_cfg", keys_from=CFG, scope="game", layering="stack", at=(Alternative("app_external", "{game_id}.cfg"),))
    Facts(FACTS.build, "1", places, None, (Key(CFG, ("a",), "int", per_game=True),))


def test_two_file_places_sharing_a_path_take_keys_from_different_sources():
    same = Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini")
    places = dict(PLACES)
    places["game_config"] = Place("file", format="ini", keys_from="controls.ini", scope="game", layering="stack", at=(same,))
    with pytest.raises(ValueError, match="shares data/PSP/SYSTEM/{game_id}_ppsspp.ini with game_controls"):
        Facts(FACTS.build, "1", places, None, ())
    places["game_config"] = Place("file", format="ini", keys_from=CFG, scope="game", layering="stack", at=(same,))
    Facts(FACTS.build, "1", places, None, ())


def test_keeps_foreign_is_written_only_when_stated():
    file = Place("file", format="ini", keys_from="own", at=(Alternative("data", "a.ini"),))
    assert "keeps_foreign" not in place_json(file)
    assert place_json(Place("file", format="ini", keys_from="own", keeps_foreign=False, at=(Alternative("data", "a.ini"),)))["keeps_foreign"] is False
    with pytest.raises(ValueError, match="keeps_foreign"):
        Place("folder", keeps_foreign=True)
    with pytest.raises(ValueError, match="keeps_foreign"):
        Place("file", keeps_foreign=True, at=(Alternative("data", "bios.bin"),))


def test_binding_is_a_type_and_the_rest_stay_closed():
    assert Key("controls.ini", ("ControlMapping", "Cross"), "binding").type == "binding"
    with pytest.raises(ValueError, match="type must be one of"):
        Key("controls.ini", ("ControlMapping", "Cross"), "bindings")
```

In `tests/test_scan_compare.py`, add at the end of the file:

```python
def test_changed_written_as_per_game_and_keeps_foreign_are_reported():
    before = make_scan({"speed": ("int", "1")})
    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), before.facts)
    flagged = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("app_external", "a.cfg"),))
    game = Place("file", format="ini", keys_from="a.cfg", scope="game", layering="stack", at=(Alternative("app_external", "{game_id}.cfg"),))
    after = Scan(
        Facts(BUILD, "1.0", {"a.cfg": flagged, "game": game}, None, (Key("a.cfg", ("speed",), "int", "1", per_game=True),)),
        {key_item("a.cfg", ("speed",)): "Config.cpp:15", place_item("a.cfg"): "Paths.java:3", place_item("game"): "Paths.java:4", "build": "b:1", "version": "v:1"},
    )
    report = compare("app", "v2", "c2c2c2c2", stored, after, set())
    assert report.new == ["place game (Paths.java:4)"]
    assert report.changed == [
        "key a.cfg speed: per_game null -> true (Config.cpp:15)",
        "place a.cfg: keeps_foreign null -> true (Paths.java:3)",
    ]
    styled = Scan(
        Facts(BUILD, "1.0", {"a.cfg": FILE}, None, (Key("a.cfg", ("speed",), "enum", "1", values=(("1", "one"),), written_as="{value} ({label})"),)),
        {key_item("a.cfg", ("speed",)): "Config.cpp:16", place_item("a.cfg"): "Paths.java:3", "build": "b:1", "version": "v:1"},
    )
    report = compare("app", "v2", "c2c2c2c2", stored, styled, set())
    assert report.changed == ['key a.cfg speed: type "int" -> "enum", values null -> [{"value": "1", "label": "one"}], written_as null -> "{value} ({label})" (Config.cpp:16)']
```

The test needs `Place` and `Alternative` imported; the file's import line already has both.

Create `tests/test_scan_release.py`:

```python
from reap.scan.release import highest_tag

PATTERN = r"v(\d+)\.(\d+)(?:\.(\d+))?"


class Tags:
    """A cache whose tags are the names given; each commit is `<name>-commit`."""

    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


def test_a_missing_third_number_counts_as_zero():
    release = highest_tag(Tags(["v1.20", "v1.20.4", "v1.19", "v1.5.4-1041-ga16a7f0"]), "https://example.invalid/app.git", PATTERN)
    assert (release.name, release.ref, release.commit) == ("v1.20.4", "refs/tags/v1.20.4", "v1.20.4-commit")


def test_a_two_part_tag_above_every_three_part_one_wins():
    assert highest_tag(Tags(["v1.20.4", "v1.21"]), "https://example.invalid/app.git", PATTERN).name == "v1.21"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_release.py`
Expected: FAIL (`TypeError: ... unexpected keyword argument 'keeps_foreign'` at import of the fixtures in
`test_appdata.py`; `test_scan_release.py` fails on `int(None)`).

- [ ] **Step 3: Write the implementation in `src/reap/appdata.py`**

Change the constants:

```python
FORMAT = 3
```

```python
TYPES = ("bool", "int", "float", "hex", "string", "path", "picker_uri", "enum", "keyboard_key", "button", "axis", "mouse_button", "binding")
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

    def __post_init__(self) -> None:
        _check("by", self.by, MOVED_BY)
        if self.by == "picker":
            _check("kept", self.kept, KEPT)
        elif self.kept is not None:
            raise ValueError("only a picker mover has kept")
        if self.to is not None and self.by != "first_run":
            raise ValueError("only a first_run mover has to: the one base a fixed choice leads to")
        needs_key = self.by == "key" or self.kept == "key"
        if (self.file is not None, self.key is not None) != (needs_key, needs_key):
            raise ValueError(f"a {self.by} mover {'needs' if needs_key else 'takes no'} file and key")
        needs_name = self.by in ("preference", "launcher")
        if needs_name != (self.name is not None):
            raise ValueError(f"a {self.by} mover {'needs' if needs_name else 'takes no'} name")
        if self.key is not None:
            object.__setattr__(self, "key", _path(self.key))
```

Replace `Place` with:

```python
@dataclass(frozen=True)
class Place:
    """A folder or file the app uses and reap finds or changes (docs/topics/scanning.md#places)."""

    kind: str
    purpose: str | None = None
    format: str | None = None
    keys_from: str | None = None
    keeps_foreign: bool | None = None
    scope: str | None = None
    layering: str | None = None
    at: tuple[Alternative, ...] = ()
    moved_by: tuple[Mover, ...] = ()
    marker: str | None = None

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
        if self.kind == "folder" and (self.format or self.keys_from or self.scope or self.layering or self.keeps_foreign is not None):
            raise ValueError("a folder has no format, keys, keeps_foreign, scope or layering")
        if self.kind == "file" and self.purpose is not None:
            raise ValueError("a file has no purpose")
        if self.kind == "file" and (self.format is None) != (self.keys_from is None):
            raise ValueError("a config file has a format and keys_from; a picked file has neither")
        if self.keeps_foreign is not None and self.format is None:
            raise ValueError("only a config file says whether the app keeps lines it doesn't write (keeps_foreign)")
        if (self.scope is None) != (self.layering is None):
            raise ValueError("a scoped place has a layering, and only a scoped place does")
        if self.scope is not None:
            for alternative in self.at:
                if not any(mark in (alternative.path or "") for mark in _PLACEHOLDERS[self.scope]):
                    raise ValueError(f"a {self.scope} place's path holds {' or '.join(_PLACEHOLDERS[self.scope])}")
```

Replace `ListRule` with:

```python
@dataclass(frozen=True)
class ListRule:
    """A key that repeats with a number: the first number, and how many (a number, the count key's path, or
    None where the app writes as many as there are, numbered from `first` without gaps)."""

    first: int
    count: int | tuple[str, ...] | None

    def __post_init__(self) -> None:
        if self.count is not None and not isinstance(self.count, int):
            object.__setattr__(self, "count", _path(self.count))
```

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
    written_as: str | None = None
    label: str | None = None
    secret: bool = False
    saved: bool = True
    per_game: bool = False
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
        if self.written_as is not None and (self.values is None or "{value}" not in self.written_as):
            raise ValueError("written_as is a template over {value} and {label} for an enum with values")
        if (self.list_ is not None) != any("{n}" in part for part in self.key):
            raise ValueError("a list key holds {n}, and only a list key does")
```

In `Facts.__post_init__`, replace the body with:

```python
    def __post_init__(self) -> None:
        object.__setattr__(self, "keys", tuple(sorted(self.keys, key=lambda k: (k.file, k.key))))
        files = {name for name, place in self.places.items() if place.kind == "file"}
        game_files = {place.keys_from for place in self.places.values() if place.scope == "game"}
        shared: dict[tuple[str, str | None], str] = {}
        for name, place in self.places.items():
            for alternative in place.at:
                if alternative.base not in BASES and alternative.base not in self.places:
                    raise ValueError(f"place {name}: base {alternative.base} isn't a place")
                for condition in alternative.if_:
                    if condition.file not in files:
                        raise ValueError(f"place {name}: {condition.file} isn't a file place")
                if place.kind == "file":
                    other = shared.setdefault((alternative.base, alternative.path), name)
                    if other != name and self.places[other].keys_from == place.keys_from:
                        raise ValueError(f"place {name}: shares {alternative.base}/{alternative.path} with {other} and takes its keys from the same source")
            for mover in place.moved_by:
                if mover.file is not None and mover.file not in files:
                    raise ValueError(f"place {name}: {mover.file} isn't a file place")
                if mover.to is not None and mover.to not in BASES and mover.to not in self.places:
                    raise ValueError(f"place {name}: the first_run mover's to {mover.to} isn't a base or a place")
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
            if key.per_game and key.file not in game_files and self.places[key.file].scope != "game":
                raise ValueError(f"{item}: per_game, but no game place takes {key.file}'s keys")
            if (key.file, key.key) in seen:
                raise ValueError(f"{item}: listed twice")
            seen.add((key.file, key.key))
```

In the writing section, replace `_mover_json`, `place_json` and `key_json` with:

```python
def _mover_json(c: Mover) -> dict[str, Any]:
    return _drop_none([("by", c.by), ("file", c.file), ("key", list(c.key) if c.key else None), ("name", c.name), ("kept", c.kept), ("to", c.to)])


def place_json(p: Place) -> dict[str, Any]:
    return _drop_none(
        [
            ("kind", p.kind),
            ("purpose", p.purpose),
            ("format", p.format),
            ("keys_from", p.keys_from),
            ("keeps_foreign", p.keeps_foreign),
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
            ("written_as", k.written_as),
            ("label", k.label),
            ("secret", True if k.secret else None),
            ("saved", False if not k.saved else None),
            ("per_game", True if k.per_game else None),
            ("list", {"first": k.list_.first, "count": k.list_.count if isinstance(k.list_.count, int) or k.list_.count is None else list(k.list_.count)} if k.list_ else None),
        ]
    )
```

In the reading section, replace `_key_from` with:

```python
def _key_from(data: dict[str, Any]) -> Key:
    data = dict(data)
    values = data.pop("values", None)
    rule = data.pop("list", None)
    count = rule["count"] if rule else None
    return Key(
        **{k: v for k, v in data.items() if k != "key"},
        key=tuple(data["key"]),
        values=tuple((v["value"], v.get("label")) for v in values) if values is not None else None,
        list_=ListRule(rule["first"], count if isinstance(count, int) or count is None else tuple(count)) if rule else None,
    )
```

`_mover_from` and `_place_from` pass `**data` through, so `to` and `keeps_foreign` need no change.

- [ ] **Step 4: Write the implementation in `src/reap/scan/compare.py` and `src/reap/scan/release.py`**

In `compare.py`, change the two field tuples:

```python
    fields = ("type", "default", "values", "values_from", "written_as", "label", "secret", "saved", "per_game", "list")
```

```python
    fields = ("kind", "purpose", "format", "keys_from", "keeps_foreign", "scope", "layering", "at", "moved_by", "marker")
```

In `release.py`, replace `highest_tag` with:

```python
def highest_tag(cache: GitCache, url: str, pattern: str) -> Release:
    """The tag whose numbers, read from `pattern`'s groups, are highest. v1.10.0 beats v1.9.0, and a group the
    tag leaves out (PPSSPP's two-part v1.20) counts as 0, so v1.20.4 beats v1.20 and v1.21 beats both."""
    best = None
    for name, commit in cache.tags(url).items():
        match = re.fullmatch(pattern, name)
        if match:
            key = tuple(int(group) if group is not None else 0 for group in match.groups())
            if best is None or key > best[0]:
                best = (key, name, commit)
    if best is None:
        raise ScanError(f"{url}: no tag matches {pattern}")
    _key, name, commit = best
    return Release(name, f"refs/tags/{name}", commit)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_release.py tests/test_scan_cli.py tests/test_scan_retroarch.py tests/test_scan_esde.py`
Expected: all pass. The CLI's fake scanner, RetroArch's and ES-DE's build `Facts` without the new fields,
which default to "not stated".

- [ ] **Step 6: Update `docs/topics/scanning.md`**

Make these edits, each to the text as committed:

1. The `format` row of the field table: ``| `format` | the schema version, `3`. A stored scan in another version is refused, with a message to accept it again |``.
2. The types table: change the `hex` row to ``| `hex` | hexadecimal digits, written in the app's own form (PPSSPP writes a `0x` prefix and a fixed width); the encoder owns the form |`` and add, after the `keyboard_key` row: ``| `binding` | the app's own binding list for one control, in its own encoding: PPSSPP writes `<device>-<code>` inputs, `:` for a chord and `,` between alternatives, where a code of 4000 or more is an axis direction. The encoder owns that encoding |``.
3. After the `values_from` bullet: ``- **`written_as`,** for an enum the app writes with more than its value: a template over `{value}` and `{label}`, such as PPSSPP's `{value} ({label})`, which writes `3 (VULKAN)` and reads the value back from the leading number. The encoder writes the template; `values` keep the number.``
4. The `saved` bullet becomes: ``- **`saved`:** `false` for a key the app reads from its file but never writes back. What a value written to it lives through depends on its file's `keeps_foreign` ([Places](#places)): where the app keeps the lines it doesn't write, the value lasts; where it rewrites the file from its own state, or the scan doesn't say, the value lasts until the app next saves ([writing.md](writing.md#the-file-route)). Left out when the app saves it.``
5. After the `saved` bullet: ``- **`per_game`:** `true` for a key the app also writes in its per-game file, so that a `game` place's `keys_from` takes it ([Files per core, folder, game or system](#places)). Left out otherwise.``
6. The `list` bullet becomes: ``- **`list`:** for a key that repeats with a number in it, such as Dolphin's `["General", "ISOPath{n}"]`. It gives `first`, the first number, and `count`: the key path of the key that says how many, the number itself where the app fixes it, or `null` where the app writes as many as there are, numbered from `first` without gaps.``
7. The RetroArch example: `"format": 3,`.
8. In "Places", the sentence that starts "Each place has a `kind`" ends with "...is a `file` with no format and no `keys_from`." Add after it: ``A config file may also say whether the app keeps the lines it doesn't write, `keeps_foreign`: `true` where a save loads the file and changes only the app's own keys, as PPSSPP's does, `false` where the app rewrites the file from its own state, as ES-DE does; left out where the scanner doesn't read the writer.``
9. The `first_run` mover: ``- `first_run` (`to`, optional): a pick the app offers on its own screens when it first runs, kept privately. Where one of its choices leads to a fixed folder, `to` names that folder's base: PPSSPP's "Skip for now" puts the memstick in `app_external`;``
10. In "What reap does with them", the "Where it is now" bullet: ``- **Where it is now:** that comes from `at`, from a key reap can read, or from evidence, which is the `marker` found in a folder reap knows about: the place's `at` bases and the folder a mover's `to` names.``
11. In "The cases behind it", replace the PPSSPP line ("PPSSPP's data folder has no default from SDK 31 …") with two lines: ``- PPSSPP's memstick is the root of shared storage with path access (`PSP/` beneath it) and has no default from SDK 30 (`none`, with an `sdk` range); it moves by Android's folder picker, kept in the grant table, or by the first-run choice "Skip for now", which fixes it to `Android/data/<pkg>/files` (`first_run` with `to: app_external`); its marker is `PSP/SYSTEM/ppsspp.ini`;`` and ``- PPSSPP's per-game file `PSP/SYSTEM/<game id>_ppsspp.ini` takes the per-game subset of `ppsspp.ini`'s keys over the main file (`stack`) and its `[ControlMapping]` in place of `controls.ini`'s (`first`): two file places with one path, `game_config` and `game_controls`, each with its own `keys_from`;``
12. In "The app scan", step 4, the Changed list: the key line becomes ``- a key's type, default, values, `values_from`, `written_as`, label, `secret`, `saved`, `per_game` or `list` Changed;`` and the place line ``- a place's kind, format, purpose, `keeps_foreign`, `at`, `moved_by`, marker, scope, `keys_from` or layering Changed;``.

- [ ] **Step 7: Update `docs/topics/writing.md` and `docs/topics/settings.md`**

In `writing.md`, "The file route", replace the paragraph that begins "A key whose stored scan says `saved: false`"
with:

```markdown
A key whose stored scan says `saved: false` is one the app reads but never writes back. Where its file's
`keeps_foreign` is `true` (PPSSPP loads the file before saving and changes only its own keys), a value reap
writes lasts. Where it is `false` or not stated (ES-DE rewrites the file from its own state), the value lasts
only until the app next saves: reap writes it like any other key, and `plan` warns, so a second `plan` may list
it again.
```

In "The settings step" (the bullet "**The first run needs you,** such as PPSSPP's folder pick on Android 12+"),
change "Android 12+" to "Android 11+".

In "Where a place is now", the "Moved privately" bullet's list of folders reap knows about, add after "the
place's `at` alternatives;": ``  - the folder a `first_run` mover's `to` names (PPSSPP's App Private Data folder);``.

In "Encoders and formats", after the **Encoders** bullet's last sentence, add a bullet:
``- **A `binding`** is written in the app's own list encoding (PPSSPP: `<device>-<code>` inputs, `:` for a chord, `,` between alternatives, 4000 and up for an axis direction), by the encoder the mapping names.``

In `settings.md`, "An app's data folder", after the bullet "**Leaving it out** means reap looks where the app
keeps its data by default.", add:
``- **PPSSPP's memstick must not be a folder named `PSP`:** PPSSPP treats such a folder as the `PSP` folder itself and moves every path beneath it up a level, so validation refuses that `data_folder` with the reason.``

- [ ] **Step 8: Run the docs tests**

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`
Expected: pass.

- [ ] **Step 9: Re-accept RetroArch and ES-DE (network)**

Run, from the worktree root: `uv run reap-scan apps accept retroarch`
Expected: a note on stderr that the stored scan couldn't be read (format 2, not 3) and is being replaced, then
`retroarch: accepted v1.22.2 (69a4f0e): 5541 keys in 17 places`.

Run: `uv run reap-scan apps accept esde`
Expected: the same note, then `esde: accepted v3.5.0 (50e4b60): 204 keys in 6 places`.

Run: `uv run reap-scan apps scan retroarch --reviewed` and `uv run reap-scan apps scan esde --reviewed`
Expected: `retroarch v1.22.2: reproduces the stored scan` and `esde v3.5.0: reproduces the stored scan`, exit 0.

Run: `git diff --stat src/reap/data/apps/`
Expected: two files, each `1 insertion(+), 1 deletion(-)`: the `"format"` line and nothing else. If anything
else differs, stop and report: the schema change leaked into a stored app's facts.

- [ ] **Step 10: Write your task file and run the whole suite on both Pythons**

Write `tasks/2026-10-15-ppsspp-scanner-task-1-format-3.md` in the repo's task-file shape (see
`tasks/2026-10-14-esde-scanner-task-1-format-2.md`; stamps from `date "+%Y-%m-%d %H:%M %Z"`), with Step 9's
output lines.

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; 532 + 10 new tests = 542 passed, 2 skipped.

- [ ] **Step 11: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/appdata.py src/reap/scan/compare.py src/reap/scan/release.py tests/test_appdata.py tests/test_scan_compare.py tests/test_scan_release.py docs/topics/scanning.md docs/topics/writing.md docs/topics/settings.md src/reap/data/apps/retroarch.scan.json src/reap/data/apps/esde.scan.json tasks/2026-10-15-ppsspp-scanner-task-1-format-3.md
git commit -m "feat: stored scan format 3: per-game keys, written_as, keeps_foreign, a first_run mover's to, bindings, open lists"
```

### Task 2: PPSSPP's scanner

**Files:**
- Create: `src/reap/scan/apps/cpp.py` (the C++-reading helpers both scanners use)
- Modify: `src/reap/scan/apps/esde.py` (imports the helpers instead of holding its own copies)
- Create: `src/reap/scan/apps/ppsspp.py`
- Modify: `src/reap/scan/apps/__init__.py` (register `ppsspp`)
- Create: `tests/test_scan_ppsspp.py`
- Modify: `docs/architecture.md` (the `scan/apps/` Modules row, the Testing seams row)
- Create: `tasks/2026-10-15-ppsspp-scanner-task-2-scanner.md`

**Interfaces:**
- Consumes: `reap.appdata` at format 3 (Task 1): `Alternative`, `Build`, `Facts`, `Input`, `Key`, `ListRule`,
  `Mover`, `Place`, `Scan`, `key_item`, `place_item`; `ScanError`; `GitCache`, `Release`, `highest_tag`.
- Produces: `reap.scan.apps.cpp` with `find(lines, token, file, context) -> int`,
  `method(lines, signature, file) -> tuple[int, int]`, `strip_comment(line) -> str`,
  `compiled_lines(lines, start, end, condition, file) -> list[tuple[int, str]]` where
  `condition(expression, number) -> bool`; `reap.scan.apps.ppsspp` with `SOURCE`, the file constants, the
  place names `INI = "ppsspp.ini"`, `CONTROLS = "controls.ini"`, `GAME_CONFIG = "game_config"`,
  `GAME_CONTROLS = "game_controls"`, `newest(cache) -> Release`, `scan(read) -> Scan`, `is_secret(name)`; and
  `SCANNERS["ppsspp"]`.
- **How it reads:** keys come from the `ConfigSetting` tables in `Core/Config.cpp` under the `#if`s an Android
  `normal` arm64 build takes (`PPSSPP_PLATFORM(ANDROID)`, `PPSSPP_ARCH(ARM64)` and `PPSSPP_ARCH(64BIT)`,
  `defined(MOBILE_DEVICE)` hold; a name outside the known sets is a scanner problem); a key's type is its
  member's C++ type in `Core/Config.h`; its default is the line's, except in a table whose block struct resets
  to its declaration's initializers, where the initializer wins; named constants resolve from
  `Core/ConfigValues.h`, `Core/HLE/sceUtility.h` and `Common/Log.h`; its section(s) come from `g_sectionMeta`.
  The `where` has an entry for `build`, `version`, `input`, every place and every key.

- [ ] **Step 1: Move the C++ helpers into `src/reap/scan/apps/cpp.py` and make ES-DE's scanner use them**

Create `src/reap/scan/apps/cpp.py`:

```python
"""Reading C++ source the way the scanners need it: a token's line, a method's body, a line without its
comment, and the lines a build compiles under #if, #ifdef, #ifndef, #elif, #else and #endif. Each app's
scanner decides which macros its build defines; the walk is the same."""

from __future__ import annotations

import re
from typing import Callable

from reap.errors import ScanError

_DIRECTIVE = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")


def find(lines: list[str], token: str, file: str, context: str) -> int:
    """The 1-based line of the first line holding `token`; its absence is a scanner problem."""
    for number, line in enumerate(lines, 1):
        if token in line:
            return number
    raise ScanError(f"{file}: {context} no longer has {token!r}")


def method(lines: list[str], signature: str, file: str) -> tuple[int, int]:
    """0-based (start, end) of a method: its signature line to the next line that is a lone `}`."""
    for index, line in enumerate(lines):
        if line.strip() == signature:
            for end in range(index + 1, len(lines)):
                if lines[end].rstrip() == "}":
                    return index, end
            raise ScanError(f"{file}: {signature} never ends")
    raise ScanError(f"{file}: no {signature}")


def strip_comment(line: str) -> str:
    """The line without a trailing // comment, leaving // inside a string alone."""
    quoted = False
    for index, char in enumerate(line):
        if char == '"' and (index == 0 or line[index - 1] != "\\"):
            quoted = not quoted
        elif not quoted and line.startswith("//", index):
            return line[:index]
    return line


def compiled_lines(lines: list[str], start: int, end: int, condition: Callable[[str, int], bool], file: str) -> list[tuple[int, str]]:
    """(1-based line, text) of the lines the build compiles between two 0-based indices, following #if,
    #ifdef, #ifndef, #elif, #else and #endif. `condition(expression, number)` says whether the build takes a
    #if; #ifdef and #ifndef reach it as defined(NAME) and !defined(NAME)."""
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
            holds = condition(rest, number)
            stack.append([enclosing, holds, enclosing and holds])
        elif not stack:
            raise ScanError(f"{file}:{number}: #{word} without #if")
        elif word == "elif":
            enclosing, taken, _ = stack[-1]
            holds = condition(rest, number) and not taken
            stack[-1] = [enclosing, taken or holds, enclosing and holds]
        elif word == "else":
            enclosing, taken, _ = stack[-1]
            stack[-1] = [enclosing, True, enclosing and not taken]
        else:
            stack.pop()
    if stack:
        raise ScanError(f"{file}: a #if never ends")
    return out
```

In `src/reap/scan/apps/esde.py`:
- change the import block: add `from reap.scan.apps.cpp import compiled_lines, find, method, strip_comment`
  after the `reap.errors` import;
- delete the functions `_find`, `_method`, `_strip_comment` and `_android_lines` (the whole "reading the
  source" section except `_condition`), and the `_DIRECTIVE` constant;
- replace every call: `_find(` → `find(`, `_method(` → `method(`, `_strip_comment(` → `strip_comment(`, and
  the one `_android_lines(settings, start, end)` call in `_keys` → `compiled_lines(settings, start, end, _condition, SETTINGS)`.

Run: `uv run pytest -q tests/test_scan_esde.py tests/test_architecture.py`
Expected: 33 passed and the architecture test green (the helpers' messages are unchanged).

- [ ] **Step 2: Write the failing tests**

Create `tests/test_scan_ppsspp.py`:

```python
import pytest

from reap.appdata import Alternative, Build, Input, Key, ListRule, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, ppsspp

INI = ppsspp.INI
CONTROLS = ppsspp.CONTROLS

CONFIG_CPP = """\
#include "Core/Config.h"

#ifdef _DEBUG
static const std::string_view logSectionName = "LogDebug";
#else
static const std::string_view logSectionName = "Log";
#endif

template <typename T, std::string (*FTo)(T), T (*FFrom)(std::string_view)>
struct ConfigTranslator {
	static std::string To(int v) {
		return StringFromInt(v) + " (" + FTo(T(v)) + ")";
	}
};

typedef ConfigTranslator<GPUBackend, GPUBackendToString, GPUBackendFromString> GPUBackendTranslator;

static int DefaultScreenRotation() {
#if PPSSPP_PLATFORM(ANDROID)
	return ROTATION_LOCKED_HORIZONTAL;
#else
	return ROTATION_AUTO;
#endif
}

#define SETTING(a, x) &a, &a.x
#define SETTING_IDX(a, x, i) &a, &a.x[i]

// All relative to g_Config.
static const ConfigSetting generalSettings[] = {
	ConfigSetting("FirstRun", SETTING(g_Config, bFirstRun), true, CfgFlag::DEFAULT),
	ConfigSetting("RunCount", SETTING(g_Config, iRunCount), 0, CfgFlag::DEFAULT),
	ConfigSetting("AutoRun", SETTING(g_Config, bAutoRun), true, CfgFlag::DEFAULT),
	ConfigSetting("CurrentDirectory", SETTING(g_Config, currentDirectory), "", CfgFlag::DEFAULT),
	ConfigSetting("ShowImDebugger", SETTING(g_Config, bShowImDebugger), false, CfgFlag::DONT_SAVE),
	ConfigSetting("Language", SETTING(g_Config, sLanguageIni), &DefaultLangRegion, CfgFlag::DEFAULT),
	ConfigSetting("EnableCheats", SETTING(g_Config, bEnableCheats), false, CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("CwCheatScrollPosition", SETTING(g_Config, fCwCheatScrollPosition), 0.0f, CfgFlag::PER_GAME),
	ConfigSetting("RemoteISOSubdir", SETTING(g_Config, sRemoteISOSubdir), "/", CfgFlag::DEFAULT),
	ConfigSetting("RemoteISOShareType", SETTING(g_Config, iRemoteISOShareType), (int)RemoteISOShareType::RECENT, CfgFlag::DEFAULT),
#if PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(IOS)
	ConfigSetting("ScreenRotation", SETTING(g_Config, iScreenRotation), &DefaultScreenRotation, CfgFlag::DEFAULT),
#endif
	// ConfigSetting("SettingsCurrentTab", SETTING(g_Config, iSettingsCurrentTab), 0, CfgFlag::DEFAULT),
#if defined(USING_WIN_UI)
	ConfigSetting("TopMost", SETTING(g_Config, bTopMost), false, CfgFlag::DEFAULT),
#endif
#if !defined(MOBILE_DEVICE)
	ConfigSetting("WindowX", SETTING(g_Config, iWindowX), -1, CfgFlag::DEFAULT), // -1 tells us to center the window.
#endif
	ConfigSetting("AchievementsToken", SETTING(g_Config, sAchievementsToken), "", CfgFlag::DONT_SAVE),
	ConfigSetting("AchievementsUserName", SETTING(g_Config, sAchievementsUserName), "", CfgFlag::DEFAULT),
	ConfigSetting("AchievementsProgressPos", SETTING(g_Config, iAchievementsProgressPos), (int)ScreenEdgePosition::TOP_LEFT, CfgFlag::PER_GAME | CfgFlag::DEFAULT),
};

static const ConfigSetting cpuSettings[] = {
	ConfigSetting("IOTimingMethod", SETTING(g_Config, iIOTimingMethod), IOTIMING_FAST, CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("JitDisableFlags", SETTING(g_Config, uJitDisableFlags), (uint32_t)0, CfgFlag::PER_GAME),
};

static const ConfigSetting displayLayoutSettings[] = {
	ConfigSetting("BufferFiltering", SETTING(g_Config.displayLayoutLandscape, iDisplayFilter), CfgFlag::PER_GAME),
	ConfigSetting("DisplayOffsetX", SETTING(g_Config.displayLayoutLandscape, fDisplayOffsetX), CfgFlag::PER_GAME),
};

static const ConfigSetting gestureControlSettings[] = {
	ConfigSetting("SwipeSmoothing", SETTING(g_Config.gestureControls[0], fSwipeSmoothing), 0.3f, CfgFlag::PER_GAME),
};

static const ConfigSetting graphicsSettings[] = {
	ConfigSetting("GraphicsBackend", SETTING(g_Config, iGPUBackend), &DefaultGPUBackend, &GPUBackendTranslator::To, &GPUBackendTranslator::From, CfgFlag::DEFAULT | CfgFlag::REPORT),
#if PPSSPP_PLATFORM(ANDROID) && PPSSPP_ARCH(ARM64)
	ConfigSetting("CustomDriver", SETTING(g_Config, sCustomDriver), "", CfgFlag::DEFAULT),
#endif
#ifdef _WIN32
	ConfigSetting("D3D11Device", SETTING(g_Config, sD3D11Device), "", CfgFlag::DEFAULT),
#endif
	ConfigSetting("AutoFrameSkip", SETTING(g_Config, bAutoFrameSkip), IsVREnabled(), CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("DisplayRefreshRate", SETTING(g_Config, iDisplayRefreshRate), g_Config.iDisplayRefreshRate, CfgFlag::DEFAULT),
	ConfigSetting("HighQualityDepth", SETTING(g_Config, bHighQualityDepth), true, CfgFlag::PER_GAME | CfgFlag::REPORT),
};

static const float defaultControlScale = 1.15f;
static const ConfigTouchPos defaultTouchPosShow = { -1.0f, -1.0f, defaultControlScale, true };
static const ConfigTouchPos defaultTouchPosHide = { -1.0f, -1.0f, defaultControlScale, false };

static const ConfigSetting touchControlSettings[] = {
	ConfigSetting("ActionButtonCenterX", "ActionButtonCenterY", "ActionButtonScale", nullptr, SETTING(g_Config.touchControlsLandscape, touchActionButtonCenter), defaultTouchPosShow, CfgFlag::PER_GAME),
	ConfigSetting("DPadX", "DPadY", "DPadScale", "ShowTouchDpad", SETTING(g_Config.touchControlsLandscape, touchDpad), defaultTouchPosShow, CfgFlag::PER_GAME),
	ConfigSetting("fcombo0X", "fcombo0Y", "comboKeyScale0", "ShowComboKey0", SETTING_IDX(g_Config.touchControlsLandscape, touchCustom, 0), defaultTouchPosHide, CfgFlag::PER_GAME),
	ConfigSetting("LeftStickHeadScale", SETTING(g_Config.touchControlsLandscape, fLeftStickHeadScale), CfgFlag::PER_GAME),
};

static const ConfigSetting controlSettings[] = {
	ConfigSetting("Custom0Mapping", "Custom0Image", "Custom0Shape", "Custom0Toggle", "Custom0Repeat", SETTING_IDX(g_Config, CustomButton, 0), {0, 1, 0, false, true}, CfgFlag::PER_GAME),
	ConfigSetting("AllowMappingCombos", SETTING(g_Config, bAllowMappingCombos), false, CfgFlag::DEFAULT),
};

static const std::vector<std::string_view> emptyList;

static const ConfigSetting networkSettings[] = {
	ConfigSetting("InfrastructureUsername", SETTING(g_Config, sInfrastructureUsername), &DefaultInfrastructureUsername, CfgFlag::PER_GAME),
	ConfigSetting("proAdhocServerList", SETTING(g_Config, vCustomAdhocServerList), &emptyList, CfgFlag::DEFAULT),  // Customizable server list.
	ConfigSetting("QuickChat1", SETTING(g_Config, sQuickChat[0]), "Quick Chat 1", CfgFlag::PER_GAME),
};

static const ConfigSetting systemParamSettings[] = {
	ConfigSetting("PSPModel", SETTING(g_Config, iPSPModel), PSP_MODEL_SLIM, CfgFlag::PER_GAME | CfgFlag::REPORT),
	ConfigSetting("NickName", SETTING(g_Config, sNickName), "PPSSPP", CfgFlag::PER_GAME),
	ConfigSetting("DayLightSavings", SETTING(g_Config, bDayLightSavings), (bool) PSP_SYSTEMPARAM_DAYLIGHTSAVINGS_STD, CfgFlag::PER_GAME),
	ConfigSetting("ButtonPreference", SETTING(g_Config, iButtonPreference), PSP_SYSTEMPARAM_BUTTON_CROSS, CfgFlag::PER_GAME | CfgFlag::REPORT),
#if defined(USING_WIN_UI) || defined(USING_QT_UI) || PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(SWITCH)
	ConfigSetting("BypassOSKWithKeyboard", SETTING(g_Config, bBypassOSKWithKeyboard), false, CfgFlag::PER_GAME),
#endif
};

// The first column says what structure the parameters are relative to.
static const ConfigSectionMeta g_sectionMeta[] = {
	{ &g_Config, generalSettings, ARRAY_SIZE(generalSettings), "General" },
	{ &g_Config, cpuSettings, ARRAY_SIZE(cpuSettings), "CPU" },
	{ &g_Config, graphicsSettings, ARRAY_SIZE(graphicsSettings), "Graphics" },
	{ &g_Config, controlSettings, ARRAY_SIZE(controlSettings), "Control" },
	{ &g_Config, systemParamSettings, ARRAY_SIZE(systemParamSettings), "SystemParam" },
	{ &g_Config, networkSettings, ARRAY_SIZE(networkSettings), "Network" },
	{ &g_Config.displayLayoutLandscape, displayLayoutSettings, ARRAY_SIZE(displayLayoutSettings), "DisplayLayout.Landscape", "Graphics" },  // We read the old settings from [Graphics].
	{ &g_Config.displayLayoutPortrait, displayLayoutSettings, ARRAY_SIZE(displayLayoutSettings), "DisplayLayout.Portrait"},
	{ &g_Config.touchControlsLandscape, touchControlSettings, ARRAY_SIZE(touchControlSettings), "TouchControls.Landscape", "Control" },
	{ &g_Config.gestureControls[0], gestureControlSettings, ARRAY_SIZE(gestureControlSettings), "GestureControls.Left", "General"},
	{ &g_Config.gestureControls[1], gestureControlSettings, ARRAY_SIZE(gestureControlSettings), "GestureControls.Right", "General"},
};

void Config::UpdateIniLocation(const char *iniFileName, const char *controllerIniFilename) {
	const char *ppssppIniFilename = IsVREnabled() ? "ppssppvr.ini" : "ppsspp.ini";
	const char *controlsIniFilename = IsVREnabled() ? "controlsvr.ini" : "controls.ini";
}

void Config::Load() {
	Section *log = iniFile.GetOrCreateSection(logSectionName);
	g_logManager.LoadConfig(log);
	Section *recent = iniFile.GetOrCreateSection("Recent");
	iMaxRecent = 60;
	recent->Get("MaxRecent", &iMaxRecent);
}

bool Config::Save(const char *saveReason) {
	IniFile iniFile;
	if (!iniFile.Load(iniFilename_)) {
		WARN_LOG(Log::Loader, "Likely saving config for first time");
	}
	for (const ConfigSectionMeta &meta : g_sectionMeta) {
		for (size_t j = 0; j < meta.settingsCount; j++) {
			if (IsGameSpecific() && (meta.settings[j].Flags() & CfgFlag::PER_GAME)) {
				continue;
			}
		}
	}
	Section *pinnedPaths = iniFile.GetOrCreateSection("PinnedPaths");
	for (size_t i = 0; i < vPinnedPaths.size(); ++i) {
		snprintf(keyName, sizeof(keyName), "Path%d", (int)i);
	}
	Section *postShaderChain = iniFile.GetOrCreateSection("PostShaderList");
	for (size_t i = 0; i < vPostShaderNames.size(); ++i) {
		snprintf(keyName, sizeof(keyName), "PostShader%d", (int)i+1);
	}
	IniFile controllerIniFile;
	if (!controllerIniFile.Load(controllerIniFilename_)) {
		ERROR_LOG(Log::Loader, "Error saving controller config");
	}
	KeyMap::SaveToIni(controllerIniFile);
	return true;
}

bool Config::SaveGameConfig(const std::string &gameId, std::string_view titleForComment) {
	for (const ConfigSectionMeta &meta : g_sectionMeta) {
		for (size_t j = 0; j < meta.settingsCount; j++) {
			if (meta.settings[j].PerGame()) {
				meta.settings[j].WriteToIniSection(configBlock, section);
			}
		}
	}
	KeyMap::SaveToIni(iniFile);
	return true;
}

bool Config::LoadGameConfig(const std::string &gameId, std::string_view title) {
	KeyMap::LoadFromIni(iniFile);
	return true;
}
"""

CONFIG_H = """\
struct ConfigSectionMeta {
	ConfigBlock *configBlock;
	const ConfigSetting *settings;
};

struct DisplayLayoutConfig : public ConfigBlock {
	int iDisplayFilter = SCALE_LINEAR;    // 1 = linear, 2 = nearest
	bool bDisplayStretch = false;
	float fDisplayOffsetX = 0.5f;
	bool CanResetToDefault() const override { return true; }
	bool ResetToDefault(std::string_view blockName) override;
	size_t Size() const override { return sizeof(DisplayLayoutConfig); }
};

struct TouchControlConfig : public ConfigBlock {
	constexpr TouchControlConfig() {
		touchRightAnalogStick.show = false;
		for (size_t i = 0; i < CUSTOM_BUTTON_COUNT; i++) {
			touchCustom[i].show = false;
		}
	}
	ConfigTouchPos touchActionButtonCenter;
	ConfigTouchPos touchDpad;
	ConfigTouchPos touchRightAnalogStick;
	enum { CUSTOM_BUTTON_COUNT = 20 };
	ConfigTouchPos touchCustom[CUSTOM_BUTTON_COUNT];
	float fLeftStickHeadScale = 1.0f;
	bool CanResetToDefault() const override { return true; }
};

struct GestureControlConfig : public ConfigBlock {
	float fSwipeSmoothing = 0.5f;
	bool CanResetToDefault() const override { return true; }
};

struct Config : public ConfigBlock {
public:
	~Config();
	void Init();
	bool bFirstRun;
	int iRunCount; // To be used to for example check for updates every 10 runs and things like that.
	bool bAutoRun;  // start immediately
	bool bShowImDebugger;
	bool bEnableCheats;
	float fCwCheatScrollPosition;
	std::string sRemoteISOSubdir;
	int iRemoteISOShareType;
	int iScreenRotation;
	bool bTopMost;
	int iWindowX;
	std::string sAchievementsToken;  // Not saved
	std::string sAchievementsUserName;
	int iAchievementsProgressPos;
	int iIOTimingMethod;
	uint32_t uJitDisableFlags;
	int iGPUBackend;
	std::string sCustomDriver;
	std::string sD3D11Device;  // Windows only
	bool bAutoFrameSkip;
	int iDisplayRefreshRate = 60;
	int bHighQualityDepth;
	DisplayLayoutConfig displayLayoutLandscape;
	DisplayLayoutConfig displayLayoutPortrait;
	TouchControlConfig touchControlsLandscape;
	GestureControlConfig gestureControls[2];
	ConfigCustomButton CustomButton[TouchControlConfig::CUSTOM_BUTTON_COUNT];
	bool bAllowMappingCombos;
	std::string sInfrastructureUsername;
	std::vector<std::string> vCustomAdhocServerList;
	std::string sQuickChat[5];
	int iPSPModel;
	std::string sNickName;  // AdHoc and system nickname
	bool bDayLightSavings;
	int iButtonPreference;
	bool bBypassOSKWithKeyboard;
	std::string sLanguageIni;
	Path currentDirectory;  // The directory selected in the game browsing window.
	Path memStickDirectory;
	int iMaxRecent;
	std::vector<std::string> vPinnedPaths;
};
"""

SETTINGS_H = """\
enum class CfgFlag : u8 {
	DEFAULT = 0,
	DONT_SAVE = 1,  // normally don't like negative flags, but these are really not many.
	PER_GAME = 2,
	REPORT = 4,
};
"""

SETTINGS_CPP = """\
void ConfigSetting::WriteToIniSection(const ConfigBlock *configBlock, Section *section) const {
	if (!SaveSetting()) {
		return;
	}
}
"""

VALUES_H = """\
#pragma once
struct ConfigBlock {
	virtual bool CanResetToDefault() const { return false; }
};

constexpr int PSP_MODEL_FAT = 0;
constexpr int PSP_MODEL_SLIM = 1;

struct ConfigTouchPos {
	float x = -1.0f;
	float y = -1.0f;
	float scale = 1.0f;
	bool show = true;
};

struct ConfigCustomButton {
	uint64_t key;
	int image;
	int shape;
	bool toggle;
	bool repeat;
};

enum {
	ROTATION_AUTO = 0,
	ROTATION_LOCKED_HORIZONTAL = 1,
};

enum BufferFilter {
	SCALE_LINEAR = 1,
	SCALE_NEAREST = 2,
};

enum class GPUBackend {
	OPENGL = 0,
	DIRECT3D11 = 2,
	VULKAN = 3,
};

enum IOTimingMethods {
	IOTIMING_FAST = 0,
	IOTIMING_HOST = 1,
};

enum class ScreenEdgePosition {
	BOTTOM_LEFT = 0,
	BOTTOM_CENTER = 1,
	BOTTOM_RIGHT = 2,
	TOP_LEFT = 3,
	VALUE_COUNT,
};

enum class DebugOverlay : int {
	OFF,
	DEBUG_STATS,
#ifdef USE_PROFILER
	FRAME_PROFILE,
#endif
	CONTROL,
};

enum class RemoteISOShareType : int {
	RECENT,
	LOCAL_FOLDER,
};
"""

UTILITY_H = """\
#define PSP_SYSTEMPARAM_TIME_FORMAT_24HR    0
#define PSP_SYSTEMPARAM_DAYLIGHTSAVINGS_STD    0
#define PSP_SYSTEMPARAM_DAYLIGHTSAVINGS_SAVING 1
#define PSP_SYSTEMPARAM_BUTTON_CIRCLE  0
#define PSP_SYSTEMPARAM_BUTTON_CROSS   1
"""

LOG_H = """\
#define	NOTICE_LEVEL  1  // VERY important information that is NOT errors.
#define	ERROR_LEVEL   2  // Important errors.
#define	WARNING_LEVEL 3  // Something is suspicious.

enum class Log {
	System = 0,  // Catch-all for uncategorized things
	Boot,
	NUMBER_OF_LOGS,
};

enum class LogLevel : int {
	LNOTICE = NOTICE_LEVEL,
	LERROR = ERROR_LEVEL,
	LWARNING = WARNING_LEVEL,
};
"""

LOG_MANAGER_CPP = """\
// NOTE: Needs to be kept in sync with the Log enum.
static const char * const g_logTypeNames[] = {
	"SYSTEM",
	"BOOT",
};

void LogManager::SaveConfig(Section *section) {
	for (int i = 0; i < (int)Log::NUMBER_OF_LOGS; i++) {
		section->Set((std::string(g_logTypeNames[i]) + "Enabled"), g_log[i].enabled);
		section->Set((std::string(g_logTypeNames[i]) + "Level"), (int)g_log[i].level);
	}
}

void LogManager::LoadConfig(const Section *section) {
	for (int i = 0; i < (int)Log::NUMBER_OF_LOGS; i++) {
		bool enabled = true;
		int level = (int)LogLevel::LERROR;
		section->Get((std::string(g_logTypeNames[i]) + "Enabled"), &enabled);
		section->Get((std::string(g_logTypeNames[i]) + "Level"), &level);
	}
}
"""

KEYMAP_CPP = """\
const KeyMap_IntStrPair psp_button_names[] = {
	{CTRL_UP, "Up"},
	{CTRL_CROSS, "Cross"},
	{VIRTKEY_AXIS_Y_MAX, "An.Up"},
	{VIRTKEY_FASTFORWARD, "Fast-forward"},
#if !defined(MOBILE_DEVICE)
	{VIRTKEY_RECORD, "Audio/Video Recording" },
#endif
	{VIRTKEY_SAVE_STATE, "Save State"},
#ifdef OPENXR
	{VIRTKEY_VR_CAMERA_ADJUST, "VR camera adjust"},
#else
	{VIRTKEY_SCREEN_ROTATION_VERTICAL, "Display Portrait"},
#endif
	{CTRL_HOME, "Home"},
};

void RestoreDefault() {
	std::string name = System_GetProperty(SYSPROP_NAME);
	if (IsRetroid(name)) {
		SetDefaultKeyMap(DEFAULT_MAPPING_RETROID_CONTROLLER, false);
	} else {
		SetDefaultKeyMap(DEFAULT_MAPPING_ANDROID_PAD, false);
	}
}

void LoadFromIni(IniFile &file) {
	RestoreDefault();
	Section *controls = file.GetOrCreateSection("ControlMapping");
	for (size_t i = 0; i < ARRAY_SIZE(psp_button_names); i++) {
		std::vector<std::string> mappings;
		SplitString(value, ',', mappings);
	}
}

void SaveToIni(IniFile &file) {
	Section *controls = file.GetOrCreateSection("ControlMapping");
	for (size_t i = 0; i < ARRAY_SIZE(psp_button_names); i++) {
		controls->Set(psp_button_names[i].name, value, "");
	}
}

bool IsRetroid(std::string_view name) {
	return startsWith(name, "Retroid:");
}

MultiInputMapping MultiInputMapping::FromConfigString(std::string_view str) {
	std::vector<std::string_view> parts;
	SplitString(str, ':', parts);
}
"""

INPUT_STATE_H = """\
enum InputDeviceID {
	DEVICE_ID_DEFAULT = 0,  // Old Android
	DEVICE_ID_PAD_0 = 10,  // Generic joypads
};

static const int AXIS_BIND_NKCODE_START = 4000;
"""

INPUT_STATE_CPP = """\
InputMapping InputMapping::FromConfigString(const std::string_view str) {
	std::vector<std::string_view> parts;
	SplitString(str, '-', parts);
}

std::string InputMapping::ToConfigString() const {
	return StringFromFormat("%d-%d", (int)deviceId, keyCode);
}
"""

INPUT_DEVICE_JAVA = """\
	public InputDeviceState(InputDevice device, boolean fromConnectedNotification) {
		if ((sources & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD) {
			this.deviceId = NativeApp.DEVICE_ID_PAD_0;
		}
	}
"""

PATH_UTIL_CPP = """\
Path GetSysDirectory(PSPDirectories directoryType) {
	const Path &memStickDirectory = g_Config.memStickDirectory;
	Path pspDirectory;
	if (!strcasecmp(memStickDirectory.GetFilename().c_str(), "PSP")) {
		pspDirectory = memStickDirectory;
	} else {
		pspDirectory = memStickDirectory / "PSP";
	}
	switch (directoryType) {
	case DIRECTORY_SAVEDATA:
		return pspDirectory / "SAVEDATA";
	case DIRECTORY_SYSTEM:
		return pspDirectory / "SYSTEM";
	case DIRECTORY_SAVESTATE:
		return pspDirectory / "PPSSPP_STATE";
	}
}

Path GetGameConfigFilePath(const Path &searchPath, std::string_view gameId, bool *exists) {
	std::string_view ppssppIniFilename = IsVREnabled() ? "_ppssppvr.ini" : "_ppsspp.ini";
	std::string iniFileName = join(gameId, ppssppIniFilename);
	return FindConfigFile(searchPath, iniFileName, exists);
}
"""

RECENT_CPP = """\
void RecentFilesManager::Load(const Section *recent, int maxRecent) {
	for (int i = 0; i < maxRecent; i++) {
		snprintf(keyName, sizeof(keyName), "FileName%d", i);
	}
}
"""

NATIVE_APP_CPP = """\
void NativeInit(int argc, const char *argv[], const char *savegame_dir, const char *external_dir, const char *cache_dir) {
	g_Config.internalDataDirectory = Path(savegame_dir);
	if (System_GetPropertyBool(SYSPROP_ANDROID_SCOPED_STORAGE)) {
		g_Config.defaultCurrentDirectory.clear();
	} else {
		g_Config.memStickDirectory = Path(external_dir);
		g_Config.defaultCurrentDirectory = Path(external_dir);
	}
	Path memstickDirFile = g_Config.internalDataDirectory / "memstick_dir.txt";
	g_Config.SetSearchPath(GetSysDirectory(DIRECTORY_SYSTEM));
	if (g_Config.memStickDirectory.empty()) {
		g_screenManager->switchScreen(new LogoScreen(AfterLogoScreen::MEMSTICK_SCREEN_INITIAL_SETUP));
	}
}
"""

APP_ANDROID_CPP = """\
bool System_GetPropertyBool(SystemProperty prop) {
	switch (prop) {
	case SYSPROP_ANDROID_SCOPED_STORAGE:
		// We turn this on for Android 30+ (11) now that when we target Android 11+.
		if (androidVersion >= 30) {
			return !Android_IsExternalStoragePreservedLegacy();
		} else {
			return false;
		}
	case SYSPROP_HAS_KEYBOARD:
		return true;
	}
}
"""

ACTIVITY_JAVA = """\
	public void Initialize() {
		String extStorageDir = Environment.getExternalStorageDirectory().getAbsolutePath();
		File externalFiles = this.getExternalFilesDir(null);
		File filesDir = this.getFilesDir();
	}

	public boolean processCommand(String command, String params) {
		if (command.equals("browse_folder")) {
			Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
			intent.addFlags(Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
		}
		return true;
	}
"""

PROXY_JAVA = """\
	if (pickerIntent != null && Intent.ACTION_OPEN_DOCUMENT_TREE.equals(pickerIntent.getAction())) {
		getContentResolver().takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
	}
"""

MEMSTICK_CPP = """\
bool SwitchMemstickFolderTo(Path newMemstickFolder) {
	Path memStickDirFile = g_Config.internalDataDirectory / "memstick_dir.txt";
	std::string str = newMemstickFolder.ToString();
	return true;
}
"""

MEMSTICK_SCREEN_CPP = """\
void MemStickScreen::CreateViews() {
	leftColumn->Add(new RadioButton(&choice_, CHOICE_BROWSE_FOLDER, ms->T("Create or Choose a PSP folder")));
	leftColumn->Add(new RadioButton(&choice_, CHOICE_PRIVATE_DIRECTORY, privateString));
}

void MemStickScreen::UseInternalStorage(UI::EventParams &params) {
	Path pendingMemStickFolder = Path(g_extFilesDir);
}
"""

GRADLE_KTS = """\
android {
	namespace = "org.ppsspp.ppsspp"
	compileSdk = 36
	defaultConfig {
		applicationId = "org.ppsspp.ppsspp"
		minSdk = 21
		targetSdk = 36
	}
	productFlavors {
		create("normal") {
			applicationId = "org.ppsspp.ppsspp"
			dimension = "variant"
			ndk {
				abiFilters.addAll(listOf("armeabi-v7a", "arm64-v8a", "x86_64"))
			}
		}
		create("gold") {
			applicationId = "org.ppsspp.ppssppgold"
			dimension = "variant"
		}
		create("legacy") {
			applicationId = "org.ppsspp.ppsspplegacy"
			dimension = "variant"
			targetSdk = 29  // To avoid scoped storage, which is the point of the legacy APK
		}
	}
}
"""

README_MD = """\
PPSSPP - a fast and portable PSP emulator
=========================================

What's new in 1.20.4
--------------------
1.20.4 is an unusually big followup release.
"""

FILES = {
    ppsspp.CONFIG: CONFIG_CPP,
    ppsspp.CONFIG_H: CONFIG_H,
    ppsspp.SETTINGS_H: SETTINGS_H,
    ppsspp.SETTINGS_CPP: SETTINGS_CPP,
    ppsspp.VALUES_H: VALUES_H,
    ppsspp.UTILITY_H: UTILITY_H,
    ppsspp.LOG_H: LOG_H,
    ppsspp.LOG_MANAGER: LOG_MANAGER_CPP,
    ppsspp.KEYMAP: KEYMAP_CPP,
    ppsspp.INPUT_STATE_H: INPUT_STATE_H,
    ppsspp.INPUT_STATE: INPUT_STATE_CPP,
    ppsspp.INPUT_DEVICE: INPUT_DEVICE_JAVA,
    ppsspp.PATH_UTIL: PATH_UTIL_CPP,
    ppsspp.RECENT: RECENT_CPP,
    ppsspp.NATIVE_APP: NATIVE_APP_CPP,
    ppsspp.APP_ANDROID: APP_ANDROID_CPP,
    ppsspp.ACTIVITY: ACTIVITY_JAVA,
    ppsspp.PROXY: PROXY_JAVA,
    ppsspp.MEMSTICK: MEMSTICK_CPP,
    ppsspp.MEMSTICK_SCREEN: MEMSTICK_SCREEN_CPP,
    ppsspp.GRADLE: GRADLE_KTS,
    ppsspp.README: README_MD,
}


def tree(**changes):
    """read() over the made-up tree, with named files replaced (`tree(**{path: text})`); a file set to None
    is missing."""
    files = {path: text for path, text in {**FILES, **changes}.items() if text is not None}

    def read(path):
        if path not in files:
            raise ScanError(f"{path} isn't in the source")
        return files[path]

    return read


def edit(path, old, new):
    """The tree with one file's `old` text replaced by `new`; `old` must be there."""
    assert old in FILES[path], old
    return tree(**{path: FILES[path].replace(old, new)})


def keys_of(scan, file=INI):
    return {key.key: key for key in scan.facts.keys if key.file == file}
```

Then, in the same file, the tests:

```python

def test_the_scanner_is_registered():
    assert SCANNERS["ppsspp"] is ppsspp
    assert ppsspp.SOURCE == "https://github.com/hrydgard/ppsspp.git"


def test_newest_is_the_highest_two_or_three_part_tag():
    class Cache:
        def tags(self, url):
            return {"v1.20": "a", "v1.20.4": "b", "v1.19": "c", "v1.5.4-1041-ga16a7f0": "d"}

    assert ppsspp.newest(Cache()).name == "v1.20.4"


def test_keys_come_with_types_and_defaults_as_the_app_writes_them():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "FirstRun")] == Key(INI, ("General", "FirstRun"), "bool", "True")
    assert keys[("General", "RunCount")] == Key(INI, ("General", "RunCount"), "int", "0")
    assert keys[("General", "CwCheatScrollPosition")] == Key(INI, ("General", "CwCheatScrollPosition"), "float", "0.000000", per_game=True)
    assert keys[("General", "RemoteISOSubdir")] == Key(INI, ("General", "RemoteISOSubdir"), "string", "/")
    assert keys[("CPU", "JitDisableFlags")] == Key(INI, ("CPU", "JitDisableFlags"), "hex", "0x00000000", per_game=True)
    assert keys[("General", "CurrentDirectory")] == Key(INI, ("General", "CurrentDirectory"), "path", "")
    assert keys[("Network", "proAdhocServerList")] == Key(INI, ("Network", "proAdhocServerList"), "string", "")
    assert keys[("Network", "QuickChat1")] == Key(INI, ("Network", "QuickChat1"), "string", "Quick Chat 1", per_game=True)
    assert keys[("Graphics", "HighQualityDepth")] == Key(INI, ("Graphics", "HighQualityDepth"), "int", "1", per_game=True)


def test_a_callback_or_a_call_has_no_default():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "Language")].default is None
    assert keys[("General", "ScreenRotation")].default is None
    assert keys[("Graphics", "AutoFrameSkip")].default is None
    assert keys[("Network", "InfrastructureUsername")].default is None


def test_named_constants_resolve_from_the_headers():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "AchievementsProgressPos")].default == "3"
    assert keys[("General", "RemoteISOShareType")].default == "0"
    assert keys[("CPU", "IOTimingMethod")].default == "0"
    assert keys[("SystemParam", "PSPModel")].default == "1"
    assert keys[("SystemParam", "ButtonPreference")].default == "1"
    assert keys[("SystemParam", "DayLightSavings")] == Key(INI, ("SystemParam", "DayLightSavings"), "bool", "False", per_game=True)
    assert keys[("Graphics", "DisplayRefreshRate")].default == "60"


def test_an_unresolved_constant_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "IOTIMING_FAST, CfgFlag::PER_GAME", "IOTIMING_SLOWEST, CfgFlag::PER_GAME")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't resolve the default 'IOTIMING_SLOWEST'"):
        ppsspp.scan(read)


def test_never_saved_keys_and_the_files_that_keep_them():
    scan = ppsspp.scan(tree())
    keys = keys_of(scan)
    assert keys[("General", "ShowImDebugger")].saved is False
    assert keys[("General", "AchievementsToken")].saved is False
    assert keys[("General", "FirstRun")].saved is True
    assert scan.facts.places[INI].keeps_foreign is True
    assert scan.facts.places[CONTROLS].keeps_foreign is True


def test_per_game_keys_are_marked():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("General", "EnableCheats")].per_game is True
    assert keys[("General", "AutoRun")].per_game is False


def test_an_unknown_flag_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, 'ConfigSetting("FirstRun", SETTING(g_Config, bFirstRun), true, CfgFlag::DEFAULT)', 'ConfigSetting("FirstRun", SETTING(g_Config, bFirstRun), true, CfgFlag::SECRET)')
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: FirstRun has a flag this scanner doesn't know: SECRET"):
        ppsspp.scan(read)


def test_a_block_struct_initializer_wins_over_the_line_literal():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("GestureControls.Left", "SwipeSmoothing")].default == "0.500000"
    assert keys[("GestureControls.Right", "SwipeSmoothing")].default == "0.500000"


def test_a_block_form_line_reads_the_struct_initializer():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("DisplayLayout.Landscape", "BufferFiltering")] == Key(INI, ("DisplayLayout.Landscape", "BufferFiltering"), "int", "1", per_game=True)
    assert keys[("DisplayLayout.Portrait", "DisplayOffsetX")].default == "0.500000"
    assert keys[("TouchControls.Landscape", "LeftStickHeadScale")].default == "1.000000"


def test_a_touch_position_is_four_keys():
    keys = keys_of(ppsspp.scan(tree()))
    section = "TouchControls.Landscape"
    assert keys[(section, "DPadX")].default == "-1.000000"
    assert keys[(section, "DPadY")].default == "-1.000000"
    assert keys[(section, "DPadScale")] == Key(INI, (section, "DPadScale"), "float", "1.150000", per_game=True)
    assert keys[(section, "ShowTouchDpad")] == Key(INI, (section, "ShowTouchDpad"), "bool", None, per_game=True)
    assert keys[(section, "comboKeyScale0")].default == "1.150000"
    assert (section, "ActionButtonCenterX") in keys
    assert not any(name == "nullptr" for _, name in keys)


def test_a_custom_button_is_five_keys():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("Control", "Custom0Mapping")] == Key(INI, ("Control", "Custom0Mapping"), "hex", "0x0000000000000000", per_game=True)
    assert keys[("Control", "Custom0Image")].default == "1"
    assert keys[("Control", "Custom0Shape")].default == "0"
    assert keys[("Control", "Custom0Toggle")].default == "False"
    assert keys[("Control", "Custom0Repeat")].default == "True"


def test_the_graphics_backend_is_an_enum_written_with_its_label():
    key = keys_of(ppsspp.scan(tree()))[("Graphics", "GraphicsBackend")]
    assert key == Key(INI, ("Graphics", "GraphicsBackend"), "enum", None, values=(("0", "OPENGL"), ("2", "DIRECT3D11"), ("3", "VULKAN")), written_as="{value} ({label})")


def test_a_changed_translator_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, 'return StringFromInt(v) + " (" + FTo(T(v)) + ")";', "return FTo(T(v));")
    with pytest.raises(ScanError, match=r"Config\.cpp: the enum translator no longer has"):
        ppsspp.scan(read)


def test_sections_come_from_the_section_table():
    keys = keys_of(ppsspp.scan(tree()))
    assert ("DisplayLayout.Landscape", "BufferFiltering") in keys
    assert ("DisplayLayout.Portrait", "BufferFiltering") in keys
    assert ("GestureControls.Left", "SwipeSmoothing") in keys
    assert ("GestureControls.Right", "SwipeSmoothing") in keys
    assert ("Network", "QuickChat1") in keys


def test_a_table_without_a_section_row_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, '\t{ &g_Config, cpuSettings, ARRAY_SIZE(cpuSettings), "CPU" },\n', "")
    with pytest.raises(ScanError, match=r"Config\.cpp: the table cpuSettings has no g_sectionMeta row"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG, "cpuSettings, ARRAY_SIZE(cpuSettings)", "cpuSettingz, ARRAY_SIZE(cpuSettingz)")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: g_sectionMeta names cpuSettingz, which isn't a table"):
        ppsspp.scan(read)


def test_only_the_android_build_s_keys_are_read():
    keys = keys_of(ppsspp.scan(tree()))
    assert ("General", "ScreenRotation") in keys
    assert ("Graphics", "CustomDriver") in keys
    assert ("SystemParam", "BypassOSKWithKeyboard") in keys
    assert ("General", "TopMost") not in keys
    assert ("General", "WindowX") not in keys
    assert ("Graphics", "D3D11Device") not in keys
    assert ("General", "SettingsCurrentTab") not in keys


def test_an_unknown_macro_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "#if defined(USING_WIN_UI)\n", "#if defined(USING_HAIKU_UI)\n")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: #if names USING_HAIKU_UI, which this scanner doesn't know"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG, "PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(IOS)", "PPSSPP_PLATFORM(ANDROID) || PPSSPP_PLATFORM(HAIKU)")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: #if names HAIKU, which this scanner doesn't know"):
        ppsspp.scan(read)


def test_an_unreadable_setting_line_is_a_scanner_problem():
    read = edit(
        ppsspp.CONFIG,
        '\tConfigSetting("RunCount", SETTING(g_Config, iRunCount), 0, CfgFlag::DEFAULT),',
        '\tConfigSetting("RunCount", SETTING(g_Config, iRunCount), 0,\n\t\tCfgFlag::DEFAULT),',
    )
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: can't read this setting line"):
        ppsspp.scan(read)


def test_an_unknown_member_type_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG_H, "\tint iRunCount;", "\tint64_t iRunCount;")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: RunCount's member iRunCount has the C\+\+ type int64_t, which this scanner doesn't map"):
        ppsspp.scan(read)
    read = edit(ppsspp.CONFIG_H, "\tint iRunCount;", "")
    with pytest.raises(ScanError, match=r"Config\.cpp:\d+: RunCount's member iRunCount isn't declared in Config"):
        ppsspp.scan(read)


def test_the_log_keys():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("Log", "SYSTEMEnabled")] == Key(INI, ("Log", "SYSTEMEnabled"), "bool", "True")
    assert keys[("Log", "BOOTLevel")] == Key(INI, ("Log", "BOOTLevel"), "int", "2")


def test_the_numbered_keys():
    keys = keys_of(ppsspp.scan(tree()))
    assert keys[("Recent", "MaxRecent")] == Key(INI, ("Recent", "MaxRecent"), "int", "60")
    assert keys[("Recent", "FileName{n}")] == Key(INI, ("Recent", "FileName{n}"), "string", list_=ListRule(0, ("Recent", "MaxRecent")))
    assert keys[("PinnedPaths", "Path{n}")] == Key(INI, ("PinnedPaths", "Path{n}"), "string", list_=ListRule(0, None))
    assert keys[("PostShaderList", "PostShader{n}")] == Key(INI, ("PostShaderList", "PostShader{n}"), "string", per_game=True, list_=ListRule(1, None))


def test_the_control_keys_under_their_ifs():
    keys = keys_of(ppsspp.scan(tree()), CONTROLS)
    assert set(keys) == {("ControlMapping", name) for name in ("Up", "Cross", "An.Up", "Fast-forward", "Save State", "Display Portrait", "Home")}
    assert keys[("ControlMapping", "Cross")] == Key(CONTROLS, ("ControlMapping", "Cross"), "binding", per_game=True)


def test_a_changed_binding_encoding_is_a_scanner_problem():
    read = edit(ppsspp.INPUT_STATE, 'StringFromFormat("%d-%d", (int)deviceId, keyCode)', 'StringFromFormat("%d/%d", (int)deviceId, keyCode)')
    with pytest.raises(ScanError, match=r"InputState\.cpp: the binding encoding no longer has"):
        ppsspp.scan(read)


def test_secrets():
    keys = keys_of(ppsspp.scan(tree()))
    assert {name for (_, name), key in keys.items() if key.secret} == {"AchievementsToken", "AchievementsUserName", "NickName", "InfrastructureUsername"}


def test_the_memstick_place():
    scan = ppsspp.scan(tree())
    assert scan.facts.places["data"] == Place(
        "folder",
        purpose="data",
        at=(Alternative("shared", when="path_access"), Alternative("none", sdk=(30, None))),
        moved_by=(Mover("picker", kept="grant"), Mover("first_run", to="app_external")),
        marker="PSP/SYSTEM/ppsspp.ini",
    )
    assert scan.where[place_item("data")] == f"{ppsspp.NATIVE_APP}:3"


def test_the_scoped_storage_threshold_is_read():
    read = edit(ppsspp.APP_ANDROID, "if (androidVersion >= 30) {", "if (androidVersion >= 31) {")
    assert ppsspp.scan(read).facts.places["data"].at[1].sdk == (31, None)


def test_a_moved_memstick_default_is_a_scanner_problem():
    read = edit(ppsspp.NATIVE_APP, "\t\tg_Config.memStickDirectory = Path(external_dir);\n", "")
    with pytest.raises(ScanError, match=r"NativeApp\.cpp: NativeInit no longer has 'g_Config\.memStickDirectory = Path\(external_dir\);'"):
        ppsspp.scan(read)
    read = edit(ppsspp.APP_ANDROID, "if (androidVersion >= 30) {", "if (scoped) {")
    with pytest.raises(ScanError, match=r"app-android\.cpp: the storage mode no longer tests androidVersion"):
        ppsspp.scan(read)


def test_a_pick_kept_without_a_grant_is_a_scanner_problem():
    read = edit(
        ppsspp.PROXY,
        "takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION)",
        "takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)",
    )
    with pytest.raises(ScanError, match=r"DocumentResultProxyActivity\.java: the folder picker no longer has"):
        ppsspp.scan(read)


def test_the_folders_and_the_psp_name_rule():
    scan = ppsspp.scan(tree())
    assert scan.facts.places["saves"] == Place("folder", purpose="saves", at=(Alternative("data", "PSP/SAVEDATA"),))
    assert scan.facts.places["states"] == Place("folder", purpose="states", at=(Alternative("data", "PSP/PPSSPP_STATE"),))
    read = edit(ppsspp.PATH_UTIL, 'strcasecmp(memStickDirectory.GetFilename().c_str(), "PSP")', 'strcasecmp(memStickDirectory.GetFilename().c_str(), "MEMSTICK")')
    with pytest.raises(ScanError, match=r"PathUtil\.cpp: GetSysDirectory no longer has"):
        ppsspp.scan(read)


def test_the_files_and_the_per_game_places():
    places = ppsspp.scan(tree()).facts.places
    assert places[INI] == Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/ppsspp.ini"),))
    assert places[CONTROLS] == Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/controls.ini"),))
    game = Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini")
    assert places[ppsspp.GAME_CONFIG] == Place("file", format="ini", keys_from=INI, scope="game", layering="stack", at=(game,))
    assert places[ppsspp.GAME_CONTROLS] == Place("file", format="ini", keys_from=CONTROLS, scope="game", layering="first", at=(game,))
    assert set(places) == {"data", "saves", "states", INI, CONTROLS, ppsspp.GAME_CONFIG, ppsspp.GAME_CONTROLS}


def test_a_save_that_rewrites_the_file_is_a_scanner_problem():
    read = edit(ppsspp.CONFIG, "if (!iniFile.Load(iniFilename_)) {", "if (!iniFile.Reset(iniFilename_)) {")
    with pytest.raises(ScanError, match=r"Config\.cpp: Save no longer has 'iniFile\.Load\(iniFilename_\)'"):
        ppsspp.scan(read)


def test_build_version_and_input():
    scan = ppsspp.scan(tree())
    assert scan.facts.build == Build("org.ppsspp.ppsspp", "normal", 36)
    assert scan.facts.version == "v1.20.4"
    assert scan.facts.input == Input("by_keycode", None)
    assert scan.facts.systems is None
    assert scan.where["build"] == f"{ppsspp.GRADLE}:11"
    assert scan.where["version"] == f"{ppsspp.README}:4"


def test_the_normal_flavor_may_override_the_target_sdk():
    read = edit(ppsspp.GRADLE, '\t\t\tdimension = "variant"\n\t\t\tndk {', '\t\t\tdimension = "variant"\n\t\t\ttargetSdk = 33\n\t\t\tndk {')
    assert ppsspp.scan(read).facts.build.target_sdk == 33
    read = edit(ppsspp.GRADLE, 'create("normal")', 'create("regular")')
    with pytest.raises(ScanError, match=r"build\.gradle\.kts: the Android build no longer has 'create\(\"normal\"\) \{'"):
        ppsspp.scan(read)


def test_a_missing_version_heading_is_a_scanner_problem():
    read = edit(ppsspp.README, "What's new in 1.20.4", "What's new")
    with pytest.raises(ScanError, match=r"README\.md: no \"What's new in <version>\" heading"):
        ppsspp.scan(read)


def test_a_missing_file_is_a_scanner_problem():
    with pytest.raises(ScanError, match="KeyMap.cpp isn't in the source"):
        ppsspp.scan(tree(**{ppsspp.KEYMAP: None}))


def test_no_keys_is_a_scanner_problem():
    text = CONFIG_CPP
    for table in ("generalSettings", "cpuSettings", "displayLayoutSettings", "gestureControlSettings", "graphicsSettings", "touchControlSettings", "controlSettings", "networkSettings", "systemParamSettings"):
        start = text.index(f"static const ConfigSetting {table}[] = {{")
        end = text.index("};", start) + 2
        text = text[:start] + f"static const ConfigSetting {table}[] = {{\n}};" + text[end:]
    with pytest.raises(ScanError, match=r"Config\.cpp: no keys found in the ConfigSetting tables"):
        ppsspp.scan(tree(**{ppsspp.CONFIG: text}))


def test_where_covers_every_fact():
    scan = ppsspp.scan(tree())
    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
    assert set(scan.where) == expected
    assert len(scan.facts.keys) == 68
    assert scan.where[key_item(INI, ("General", "FirstRun"))] == f"{ppsspp.CONFIG}:31"
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/test_scan_ppsspp.py`
Expected: FAIL at import (`cannot import name 'ppsspp'`).

- [ ] **Step 4: Write the implementation**

Change `src/reap/scan/apps/__init__.py` to register the scanner (keep its docstring; the dict gains one entry):

```python
from reap.scan.apps import esde, ppsspp, retroarch

SCANNERS = {"retroarch": retroarch, "esde": esde, "ppsspp": ppsspp}
```

Create `src/reap/scan/apps/ppsspp.py`:

```python
"""PPSSPP's scanner: its keys and places, read from PPSSPP's source.

At the release's commit it reads:
- Core/Config.cpp: every ppsspp.ini key, from the ConfigSetting tables under the #ifs an Android `normal` arm64
  build takes, with g_sectionMeta for each table's section(s); the never-saved and per-game flags; the file
  names; that a save loads the file first (foreign lines stay); the numbered [Recent], [PinnedPaths] and
  [PostShaderList] keys; the GraphicsBackend translator;
- Core/ConfigSettings.h and .cpp: the flag values and the never-saved check;
- Core/Config.h: each member's C++ type, which is the key's type, and the initializers the three block structs
  reset to, which are their keys' defaults;
- Core/ConfigValues.h, Core/HLE/sceUtility.h and Common/Log.h: the named constants defaults use;
- Common/Log/LogManager.cpp: the [Log] keys;
- Core/KeyMap.cpp and Common/Input/InputState.{h,cpp}: controls.ini's names under their #ifs, and the
  binding encoding;
- UI/NativeApp.cpp, android/jni/app-android.cpp, PpssppActivity.java, DocumentResultProxyActivity.java,
  Core/Util/MemStick.cpp and UI/MemStickScreen.cpp: the memstick's default per storage mode, the SDK
  threshold, the picker with its persisted grant, the private memstick_dir.txt, and the "Skip for now" choice;
- Core/Util/PathUtil.cpp and Core/Util/RecentFiles.cpp: the folders under the memstick, the PSP folder-name
  rule, the per-game file, the recent-files keys;
- android/build.gradle.kts and README.md: the build, and the version. The tree holds no version string; the
  README's "What's new in" heading names the release, and the APK's versionName keeps the tag's v.

Facts the code states are checked by their tokens, and a token that has gone is a ScanError naming the file
(docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import re
from typing import Callable, NamedTuple

from reap.appdata import Alternative, Build, Facts, Input, Key, ListRule, Mover, Place, Scan, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps.cpp import compiled_lines, find, strip_comment
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

SOURCE = "https://github.com/hrydgard/ppsspp.git"
CONFIG = "Core/Config.cpp"
CONFIG_H = "Core/Config.h"
SETTINGS_H = "Core/ConfigSettings.h"
SETTINGS_CPP = "Core/ConfigSettings.cpp"
VALUES_H = "Core/ConfigValues.h"
UTILITY_H = "Core/HLE/sceUtility.h"
LOG_H = "Common/Log.h"
LOG_MANAGER = "Common/Log/LogManager.cpp"
KEYMAP = "Core/KeyMap.cpp"
INPUT_STATE_H = "Common/Input/InputState.h"
INPUT_STATE = "Common/Input/InputState.cpp"
INPUT_DEVICE = "android/src/org/ppsspp/ppsspp/InputDeviceState.java"
PATH_UTIL = "Core/Util/PathUtil.cpp"
RECENT = "Core/Util/RecentFiles.cpp"
NATIVE_APP = "UI/NativeApp.cpp"
APP_ANDROID = "android/jni/app-android.cpp"
ACTIVITY = "android/src/org/ppsspp/ppsspp/PpssppActivity.java"
PROXY = "android/src/org/ppsspp/ppsspp/DocumentResultProxyActivity.java"
MEMSTICK = "Core/Util/MemStick.cpp"
MEMSTICK_SCREEN = "UI/MemStickScreen.cpp"
GRADLE = "android/build.gradle.kts"
README = "README.md"
INI = "ppsspp.ini"
CONTROLS = "controls.ini"
GAME_CONFIG = "game_config"
GAME_CONTROLS = "game_controls"
FLAVOR = "normal"
SECRETS = frozenset({"AchievementsToken", "AchievementsUserName", "InfrastructureUsername", "NickName"})

# What an Android `normal` arm64 build defines: which PPSSPP_PLATFORM(), PPSSPP_ARCH() and defined() names hold.
# A name outside the known sets is a scanner problem.
ANDROID_PLATFORMS = frozenset({"ANDROID"})
KNOWN_PLATFORMS = ANDROID_PLATFORMS | {"IOS", "IOS_APP_STORE", "WINDOWS", "SWITCH", "MAC", "UWP", "LINUX"}
ANDROID_ARCHES = frozenset({"ARM64", "64BIT"})
KNOWN_ARCHES = ANDROID_ARCHES | {"ARM", "X86", "AMD64", "32BIT"}
ANDROID_DEFINED = frozenset({"MOBILE_DEVICE"})
KNOWN_DEFINED = ANDROID_DEFINED | {"USING_WIN_UI", "USING_QT_UI", "SDL", "_WIN32", "GOLD", "OPENXR", "ANDROID_LEGACY"}

_MACRO = re.compile(r"PPSSPP_(PLATFORM|ARCH)\s*\(\s*(\w+)\s*\)|defined\s*\(\s*(\w+)\s*\)")
_TABLE = re.compile(r"^static const ConfigSetting (\w+)\[\] = \{\s*$")
_META_START = "static const ConfigSectionMeta g_sectionMeta[] = {"
_META_ROW = re.compile(r'^\s*\{\s*&g_Config(?:\.\w+(?:\[\d+\])?)?,\s*(\w+),\s*ARRAY_SIZE\((\w+)\),\s*"([^"]+)"')
_SETTING = re.compile(r"^\s*ConfigSetting\((.*)\),\s*$")
_SETTING_MACRO = re.compile(r"^SETTING(?:_IDX)?\(\s*(g_Config(?:\.\w+(?:\[\d+\])?)?)\s*,\s*(\w+)(?:\[\d+\])?\s*(?:,\s*\d+\s*)?\)$")
_BLOCK = re.compile(r"^g_Config(?:\.(\w+)(?:\[\d+\])?)?$")
_FLAG = re.compile(r"^CfgFlag::(\w+)$")
_FLAGS = frozenset({"DEFAULT", "DONT_SAVE", "PER_GAME", "REPORT"})
_STRUCT = re.compile(r"^struct (\w+) : public ConfigBlock \{")
_MEMBER = re.compile(r"^\s*((?:std::)?[\w:]+(?:<[\w:<>\s]*>)?)\s+(\w+)(?:\[[^\]]*\])?(?:\s*=\s*([^;]+?))?\s*;")
_RESETS = "bool CanResetToDefault() const override { return true; }"
_CONSTEXPR = re.compile(r"^constexpr int (\w+) = (-?\d+);")
_DEFINE = re.compile(r"^#define\s+(\w+)\s+(-?\d+)\b")
_ENUM = re.compile(r"^enum(?: class)?(?: (\w+))?(?:\s*:\s*\w+)?\s*\{")
_ENUMERATOR = re.compile(r"^\s*(\w+)(?:\s*=\s*(.+?))?\s*,?\s*$")
_SHIFT = re.compile(r"^\(?\s*\d+\s*<<\s*\d+\s*\)?$")
_CAST = re.compile(r"^\((?:int|bool|float|uint32_t|uint64_t)\)\s*")
_INT = re.compile(r"^-?\d+$")
_FLOAT = re.compile(r"^-?\d+\.\d+f?$")
_TOUCH_DEFAULT = re.compile(r"^static const ConfigTouchPos (\w+) = \{\s*([^,]+?),\s*([^,]+?),\s*([^,]+?),\s*(?:true|false)\s*\};")
_CONTROL_SCALE = re.compile(r"^static const float defaultControlScale = (-?\d+\.\d+)f?;")
_TRANSLATOR = re.compile(r"^typedef ConfigTranslator<(\w+), \w+, \w+> (\w+);")
_WRITTEN_AS_TOKEN = 'return StringFromInt(v) + " (" + FTo(T(v)) + ")";'
_WRITTEN_AS = "{value} ({label})"
_LOG_NAMES = "static const char * const g_logTypeNames[] = {"
_QUOTED = re.compile(r'"([^"]*)"')
_BUTTON_NAMES = "const KeyMap_IntStrPair psp_button_names[] = {"
_BUTTON = re.compile(r'^\s*\{\s*\w+,\s*"([^"]+)"\s*\},?\s*$')
_THRESHOLD = re.compile(r"if \(androidVersion >= (\d+)\)")
_APP_ID = re.compile(r'^\s*applicationId = "([^"]+)"')
_TARGET = re.compile(r"^\s*targetSdk = (\d+)")
_VERSION = re.compile(r"^What's new in (\d+\.\d+(?:\.\d+)?)\s*$")

# A key's form from its member's C++ type. hex32 and hex64 are the type `hex` at PPSSPP's two widths.
_FORMS = {
    "bool": "bool",
    "int": "int",
    "float": "float",
    "uint32_t": "hex32",
    "uint64_t": "hex64",
    "std::string": "string",
    "std::vector<std::string>": "string",
    "Path": "path",
}
_TOUCH_FORMS = ("float", "float", "float", "bool")  # X, Y, Scale, Show
_BUTTON_FORMS = ("hex64", "int", "int", "bool", "bool")  # Mapping, Image, Shape, Toggle, Repeat


class _Member(NamedTuple):
    ctype: str
    init: str | None


def newest(cache: GitCache) -> Release:
    """The highest vN.N or vN.N.N tag on GitHub; git-describe shapes such as v1.5.4-1041-ga16a7f0 don't fit."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)(?:\.(\d+))?")


def is_secret(name: str) -> bool:
    """The RetroAchievements token and user name, the infrastructure user name, and the PSP nickname other
    players see."""
    return name in SECRETS


def scan(read: Callable[[str], str]) -> Scan:
    config = read(CONFIG).splitlines()
    where: dict[str, str] = {}
    constants = _constants((VALUES_H, read(VALUES_H).splitlines()), (UTILITY_H, read(UTILITY_H).splitlines()), (LOG_H, read(LOG_H).splitlines()))
    structs, resets = _structs(read(CONFIG_H).splitlines())
    _flags_and_writer(read(SETTINGS_H).splitlines(), read(SETTINGS_CPP).splitlines())
    keys: list[Key] = []
    _table_keys(config, constants, structs, resets, keys, where)
    _log_keys(read(LOG_MANAGER).splitlines(), config, constants, keys, where)
    _numbered_keys(config, read(RECENT).splitlines(), keys, where)
    keymap = read(KEYMAP).splitlines()
    _control_keys(keymap, config, read(INPUT_STATE).splitlines(), read(INPUT_STATE_H).splitlines(), keys, where)
    places: dict[str, Place] = {}
    path_util = read(PATH_UTIL).splitlines()
    _memstick(
        read(NATIVE_APP).splitlines(),
        read(APP_ANDROID).splitlines(),
        read(ACTIVITY).splitlines(),
        read(PROXY).splitlines(),
        read(MEMSTICK).splitlines(),
        read(MEMSTICK_SCREEN).splitlines(),
        path_util,
        places,
        where,
    )
    _files(config, path_util, places, where)
    build, where["build"] = _build(read(GRADLE).splitlines())
    version, where["version"] = _version(read(README).splitlines())
    input, where["input"] = _input(read(INPUT_DEVICE).splitlines(), keymap)
    return Scan(Facts(build, version, places, input, tuple(keys)), where)


# --- the build's #ifs ---------------------------------------------------------------------------------


def _condition_in(file: str) -> Callable[[str, int], bool]:
    """Whether an Android normal arm64 build takes a #if in `file`. A name the scanner doesn't know is a scanner
    problem, so a new platform can't silently keep or drop a key."""

    def condition(expression: str, number: int) -> bool:
        def macro(match: re.Match[str]) -> str:
            family, name, defined = match.group(1), match.group(2), match.group(3)
            if defined is not None:
                known, android, label = KNOWN_DEFINED, ANDROID_DEFINED, defined
            elif family == "PLATFORM":
                known, android, label = KNOWN_PLATFORMS, ANDROID_PLATFORMS, name
            else:
                known, android, label = KNOWN_ARCHES, ANDROID_ARCHES, name
            if label not in known:
                raise ScanError(f"{file}:{number}: #if names {label}, which this scanner doesn't know")
            return " True " if label in android else " False "

        text = _MACRO.sub(macro, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
        tokens = text.replace("(", " ( ").replace(")", " ) ").split()
        if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}")
        try:
            return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
        except SyntaxError as exc:
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}") from exc

    return condition


# --- the headers: constants, members, flags -----------------------------------------------------------


def _integer(expression: str, constants: dict[str, int]) -> int | None:
    """An enumerator's value: a number, a shift such as (1 << 3), or a constant already read; else None."""
    if _INT.match(expression):
        return int(expression)
    if _SHIFT.match(expression):
        return int(eval(expression, {"__builtins__": {}}))  # digits, spaces, parentheses and << only
    return constants.get(expression)


def _constants(*files: tuple[str, list[str]]) -> dict[str, int]:
    """Every `constexpr int`, integer `#define` and enumerator in the headers, by name and, for an enum, by
    `Enum::NAME` too. An enumerator the reader can't value (a macro inside the enum, an expression it doesn't
    read) stops that enum there, so a default naming it is a scanner problem rather than a guess."""
    values: dict[str, int] = {}
    for _file, lines in files:
        enum: str | None = None
        next_value, broken = 0, False
        for raw in lines:
            line = strip_comment(raw)
            if enum is None:
                for pattern in (_CONSTEXPR, _DEFINE):
                    match = pattern.match(line)
                    if match:
                        values[match.group(1)] = int(match.group(2))
                match = _ENUM.match(line)
                if match:
                    enum, next_value, broken = match.group(1) or "", 0, False
                continue
            if line.strip() == "};":
                enum = None
                continue
            if line.lstrip().startswith("#"):
                broken = True
                continue
            match = _ENUMERATOR.match(line)
            if not line.strip() or match is None or broken:
                continue
            name, expression = match.group(1), match.group(2)
            if expression is not None:
                value = _integer(expression.strip(), values)
                if value is None:
                    broken = True
                    continue
                next_value = value
            values[name] = next_value
            if enum:
                values[f"{enum}::{name}"] = next_value
            next_value += 1
    return values


def _structs(config_h: list[str]) -> tuple[dict[str, dict[str, _Member]], set[str]]:
    """Each ConfigBlock struct's members (C++ type and initializer), and which structs reset to their
    initializers (CanResetToDefault)."""
    structs: dict[str, dict[str, _Member]] = {}
    resets: set[str] = set()
    current: str | None = None
    for raw in config_h:
        line = strip_comment(raw)
        if current is None:
            match = _STRUCT.match(line)
            if match:
                current = match.group(1)
                structs[current] = {}
            continue
        if line.startswith("};"):
            current = None
            continue
        if _RESETS in line:
            resets.add(current)
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "enum", "constexpr", "virtual", "static", "public:", "private:")) or "(" in stripped.split("=")[0]:
            continue
        match = _MEMBER.match(line)
        if match:
            structs[current][match.group(2)] = _Member(match.group(1), match.group(3))
    if "Config" not in structs:
        raise ScanError(f"{CONFIG_H}: no struct Config")
    return structs, resets


def _flags_and_writer(settings_h: list[str], settings_cpp: list[str]) -> None:
    """The flag values the tables name, and that a never-saved key is skipped on write."""
    for token in ("enum class CfgFlag", "DONT_SAVE = 1,", "PER_GAME = 2,"):
        find(settings_h, token, SETTINGS_H, "the setting flags")
    find(settings_cpp, "if (!SaveSetting()) {", SETTINGS_CPP, "WriteToIniSection")


# --- the tables ---------------------------------------------------------------------------------------


def _args(text: str, number: int) -> list[str]:
    """A C++ argument list split at its top-level commas, quotes, parentheses and braces respected."""
    args: list[str] = []
    current, depth, quoted = "", 0, False
    for char in text:
        if char == '"':
            quoted = not quoted
        elif not quoted:
            if char in "({[":
                depth += 1
            elif char in ")}]":
                depth -= 1
            elif char == "," and depth == 0:
                args.append(current.strip())
                current = ""
                continue
        current += char
    if quoted or depth != 0:
        raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
    args.append(current.strip())
    return args


def _tables(config: list[str]) -> dict[str, tuple[int, int]]:
    """Each ConfigSetting table: 0-based indices of its `= {` line and its `};` line."""
    tables: dict[str, tuple[int, int]] = {}
    for index, line in enumerate(config):
        match = _TABLE.match(line)
        if match is None:
            continue
        end = next((i for i in range(index + 1, len(config)) if config[i].rstrip() == "};"), None)
        if end is None:
            raise ScanError(f"{CONFIG}:{index + 1}: the table {match.group(1)} never ends")
        tables[match.group(1)] = (index, end)
    if not tables:
        raise ScanError(f"{CONFIG}: no ConfigSetting tables")
    return tables


def _sections(config: list[str], tables: dict[str, tuple[int, int]]) -> dict[str, list[str]]:
    """Each table's section name(s), from g_sectionMeta: a table read into two blocks has two sections."""
    start = find(config, _META_START, CONFIG, "the section table")
    sections: dict[str, list[str]] = {name: [] for name in tables}
    for number, raw in enumerate(config[start:], start + 1):
        line = strip_comment(raw)
        if line.rstrip() == "};":
            break
        if not line.strip():
            continue
        match = _META_ROW.match(line)
        if match is None:
            raise ScanError(f"{CONFIG}:{number}: can't read this g_sectionMeta row")
        table, sized, section = match.groups()
        if table != sized:
            raise ScanError(f"{CONFIG}:{number}: g_sectionMeta sizes {table} by {sized}")
        if table not in tables:
            raise ScanError(f"{CONFIG}:{number}: g_sectionMeta names {table}, which isn't a table")
        sections[table].append(section)
    else:
        raise ScanError(f"{CONFIG}: g_sectionMeta never ends")
    for name, found in sections.items():
        if not found:
            raise ScanError(f"{CONFIG}: the table {name} has no g_sectionMeta row")
    return sections


def _translators(config: list[str]) -> dict[str, str]:
    """Each ConfigTranslator typedef's name and the enum it translates; the written form is checked once."""
    find(config, _WRITTEN_AS_TOKEN, CONFIG, "the enum translator")
    return {match.group(2): match.group(1) for line in config if (match := _TRANSLATOR.match(line))}


def _touch_defaults(config: list[str]) -> dict[str, tuple[float, float, float]]:
    """Each named ConfigTouchPos default's X, Y and Scale, with defaultControlScale resolved."""
    scale = next((float(match.group(1)) for line in config if (match := _CONTROL_SCALE.match(line))), None)
    defaults: dict[str, tuple[float, float, float]] = {}
    for number, line in enumerate(config, 1):
        match = _TOUCH_DEFAULT.match(line)
        if match is None:
            continue
        parts: list[float] = []
        for text in match.groups()[1:]:
            text = text.strip()
            if _FLOAT.match(text):
                parts.append(float(text.rstrip("f")))
            elif text == "defaultControlScale" and scale is not None:
                parts.append(scale)
            else:
                raise ScanError(f"{CONFIG}:{number}: can't read the touch default {text!r}")
        defaults[match.group(1)] = (parts[0], parts[1], parts[2])
    return defaults


def _written(form: str, value: object, number: int) -> str:
    """A value as PPSSPP's IniFile writes it: True/False, %d, %f, 0x%08x or 0x%016x, or the text."""
    if form == "bool":
        return "True" if value else "False"
    if form == "int":
        return str(int(value))  # type: ignore[call-overload]
    if form == "float":
        return f"{float(value):.6f}"  # type: ignore[arg-type]
    if form == "hex32":
        return f"0x{int(value):08x}"  # type: ignore[call-overload]
    if form == "hex64":
        return f"0x{int(value):016x}"  # type: ignore[call-overload]
    if form in ("string", "path"):
        return str(value)
    raise ScanError(f"{CONFIG}:{number}: no written form for {form}")


def _resolve(expression: str, form: str, constants: dict[str, int], structs: dict[str, dict[str, _Member]], number: int) -> str | None:
    """A default as PPSSPP writes it: a literal, a named constant, a g_Config member's initializer, or None
    where the source computes it on the device (a callback or a call)."""
    text = _CAST.sub("", expression.strip())
    if text == "&emptyList":
        return ""
    if text.startswith("&") or text.endswith("()"):
        return None
    if text.startswith('"'):
        if not text.endswith('"') or len(text) < 2:
            raise ScanError(f"{CONFIG}:{number}: can't read the string default {text!r}")
        return text[1:-1]
    if text in ("true", "false"):
        return _written(form, text == "true", number)
    if _INT.match(text):
        return _written(form, int(text), number)
    if _FLOAT.match(text):
        return _written(form, float(text.rstrip("f")), number)
    if text.startswith("g_Config."):
        member = structs["Config"].get(text[len("g_Config.") :])
        if member is None or member.init is None:
            raise ScanError(f"{CONFIG}:{number}: {text} has no initializer in {CONFIG_H}")
        return _resolve(member.init, form, constants, structs, number)
    if text in constants:
        return _written(form, constants[text], number)
    raise ScanError(f"{CONFIG}:{number}: can't resolve the default {text!r}")


def _flags(text: str, name: str, number: int) -> set[str]:
    flags: set[str] = set()
    for part in text.split("|"):
        match = _FLAG.match(part.strip())
        if match is None or match.group(1) not in _FLAGS:
            raise ScanError(f"{CONFIG}:{number}: {name} has a flag this scanner doesn't know: {part.strip().removeprefix('CfgFlag::')}")
        flags.add(match.group(1))
    return flags


def _block(expression: str, structs: dict[str, dict[str, _Member]], number: int) -> str:
    """The struct a SETTING's block expression names: g_Config is Config; g_Config.x[i] is x's type."""
    match = _BLOCK.match(expression)
    if match is None:
        raise ScanError(f"{CONFIG}:{number}: can't read the block {expression!r}")
    if match.group(1) is None:
        return "Config"
    member = structs["Config"].get(match.group(1))
    if member is None or member.ctype not in structs:
        raise ScanError(f"{CONFIG}:{number}: {expression} isn't a config block declared in {CONFIG_H}")
    return member.ctype


def _table_keys(config: list[str], constants: dict[str, int], structs: dict[str, dict[str, _Member]], resets: set[str], keys: list[Key], where: dict[str, str]) -> None:
    """Every key the ConfigSetting tables define in an Android build, with its section(s), type, default and
    flags. A line the parser can't read, a type it doesn't map, a flag or constant it doesn't know, or a
    table without a section, is a scanner problem."""
    for token in ("#define SETTING(a, x) &a, &a.x", "#define SETTING_IDX(a, x, i) &a, &a.x[i]", "static const std::vector<std::string_view> emptyList;"):
        find(config, token, CONFIG, "the tables")
    translators = _translators(config)
    touch_defaults = _touch_defaults(config)
    tables = _tables(config)
    sections = _sections(config, tables)
    condition = _condition_in(CONFIG)
    found: dict[tuple[str, str], int] = {}

    def add(section: str, name: str, form: str, default: str | None, flags: set[str], number: int, values: tuple[tuple[str, str | None], ...] | None = None, written_as: str | None = None) -> None:
        if (section, name) in found:
            raise ScanError(f"{CONFIG}:{number}: {section}'s {name} is defined twice (first at line {found[section, name]})")
        found[section, name] = number
        keys.append(
            Key(
                INI,
                (section, name),
                "enum" if values is not None else ("hex" if form.startswith("hex") else form),
                default,
                values=values,
                written_as=written_as,
                secret=is_secret(name),
                saved="DONT_SAVE" not in flags,
                per_game="PER_GAME" in flags,
            )
        )
        where[key_item(INI, (section, name))] = f"{CONFIG}:{number}"

    for table, (start, end) in tables.items():
        for number, raw in compiled_lines(config, start + 1, end - 1, condition, CONFIG):
            line = strip_comment(raw).rstrip()
            if not line.strip():
                continue
            match = _SETTING.match(line)
            if match is None:
                if "ConfigSetting(" in line:
                    raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
                continue
            args = _args(match.group(1), number)
            index = next((i for i, arg in enumerate(args) if arg.startswith("SETTING")), None)
            if index is None or index == 0 or index == len(args) - 1:
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            names, setting, after = args[:index], args[index], args[index + 1 :]
            if not all(name == "nullptr" or (name.startswith('"') and name.endswith('"')) for name in names):
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            names = [name.strip('"') for name in names]
            flags = _flags(after[-1], names[0], number)
            middle = after[:-1]
            macro = _SETTING_MACRO.match(setting)
            if macro is None:
                raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
            struct = _block(macro.group(1), structs, number)
            member_name = macro.group(2)
            member = structs[struct].get(member_name)
            if member is None:
                raise ScanError(f"{CONFIG}:{number}: {names[0]}'s member {member_name} isn't declared in {struct}")
            for section in sections[table]:
                if member.ctype == "ConfigTouchPos":
                    if len(names) != 4 or len(middle) != 1 or middle[0] not in touch_defaults:
                        raise ScanError(f"{CONFIG}:{number}: can't read this touch-position line")
                    for i, (name, form) in enumerate(zip(names, _TOUCH_FORMS)):
                        if name == "nullptr":
                            continue
                        default = _written(form, touch_defaults[middle[0]][i], number) if i < 3 else None
                        add(section, name, form, default, flags, number)
                elif member.ctype == "ConfigCustomButton":
                    if len(names) != 5 or len(middle) != 1 or not (middle[0].startswith("{") and middle[0].endswith("}")):
                        raise ScanError(f"{CONFIG}:{number}: can't read this custom-button line")
                    parts = [part.strip() for part in middle[0][1:-1].split(",")]
                    if len(parts) != 5:
                        raise ScanError(f"{CONFIG}:{number}: can't read this custom-button line")
                    for name, form, part in zip(names, _BUTTON_FORMS, parts):
                        add(section, name, form, _resolve(part, form, constants, structs, number), flags, number)
                elif member.ctype in _FORMS:
                    form = _FORMS[member.ctype]
                    if len(names) != 1 or len(middle) not in (0, 1, 3):
                        raise ScanError(f"{CONFIG}:{number}: can't read this setting line")
                    values = written_as = None
                    if len(middle) == 3:
                        translator = middle[1].lstrip("&").split("::")[0]
                        if form != "int" or translator not in translators:
                            raise ScanError(f"{CONFIG}:{number}: {names[0]} uses a translator this scanner doesn't know: {translator}")
                        prefix = translators[translator] + "::"
                        values = tuple((str(value), full[len(prefix) :]) for full, value in sorted(constants.items(), key=lambda item: item[1]) if full.startswith(prefix))
                        if not values:
                            raise ScanError(f"{CONFIG}:{number}: {names[0]}'s enum {translators[translator]} has no values in {VALUES_H}")
                        written_as = _WRITTEN_AS
                    if not middle or (struct in resets and member.init is not None):
                        default = _resolve(member.init, form, constants, structs, number) if member.init is not None else None
                    else:
                        default = _resolve(middle[0], form, constants, structs, number)
                    add(section, names[0], form, default, flags, number, values, written_as)
                else:
                    raise ScanError(f"{CONFIG}:{number}: {names[0]}'s member {member_name} has the C++ type {member.ctype}, which this scanner doesn't map")
    if not found:
        raise ScanError(f"{CONFIG}: no keys found in the ConfigSetting tables")


# --- the other keys -----------------------------------------------------------------------------------


def _log_keys(log_manager: list[str], config: list[str], constants: dict[str, int], keys: list[Key], where: dict[str, str]) -> None:
    """[Log]: <NAME>Enabled and <NAME>Level for every log type, with the defaults LoadConfig applies."""
    find(config, 'logSectionName = "Log";', CONFIG, "the log section")
    for token in ('+ "Enabled"', '+ "Level"', "bool enabled = true;", "int level = (int)LogLevel::LERROR;"):
        find(log_manager, token, LOG_MANAGER, "the log config")
    level = constants.get("LogLevel::LERROR")
    if level is None:
        raise ScanError(f"{LOG_H}: no LogLevel::LERROR")
    start = find(log_manager, _LOG_NAMES, LOG_MANAGER, "the log type names")
    names: list[tuple[str, int]] = []
    for number, raw in enumerate(log_manager[start:], start + 1):
        line = strip_comment(raw)
        if "};" in line:
            break
        names += [(name, number) for name in _QUOTED.findall(line)]
    else:
        raise ScanError(f"{LOG_MANAGER}: g_logTypeNames never ends")
    if not names:
        raise ScanError(f"{LOG_MANAGER}: no log type names")
    for name, number in names:
        for suffix, form, default in (("Enabled", "bool", "True"), ("Level", "int", str(level))):
            keys.append(Key(INI, ("Log", name + suffix), form, default))
            where[key_item(INI, ("Log", name + suffix))] = f"{LOG_MANAGER}:{number}"


def _numbered_keys(config: list[str], recent: list[str], keys: list[Key], where: dict[str, str]) -> None:
    """[Recent] MaxRecent and FileName{n}, [PinnedPaths] Path{n}, [PostShaderList] PostShader{n}."""
    find(config, 'GetOrCreateSection("Recent")', CONFIG, "the recent list")
    find(config, "iMaxRecent = 60;", CONFIG, "the recent list")
    max_line = find(config, 'recent->Get("MaxRecent", &iMaxRecent);', CONFIG, "the recent list")
    file_line = find(recent, '"FileName%d"', RECENT, "the recent files")
    path_line = find(config, '"Path%d"', CONFIG, "the pinned paths")
    shader_line = find(config, '"PostShader%d"', CONFIG, "the post-shader chain")
    find(config, "(int)i+1", CONFIG, "the post-shader chain")
    for key, file, line in (
        (Key(INI, ("Recent", "MaxRecent"), "int", "60"), CONFIG, max_line),
        (Key(INI, ("Recent", "FileName{n}"), "string", list_=ListRule(0, ("Recent", "MaxRecent"))), RECENT, file_line),
        (Key(INI, ("PinnedPaths", "Path{n}"), "string", list_=ListRule(0, None)), CONFIG, path_line),
        (Key(INI, ("PostShaderList", "PostShader{n}"), "string", per_game=True, list_=ListRule(1, None)), CONFIG, shader_line),
    ):
        keys.append(key)
        where[key_item(INI, key.key)] = f"{file}:{line}"


def _control_keys(keymap: list[str], config: list[str], input_state: list[str], input_state_h: list[str], keys: list[Key], where: dict[str, str]) -> None:
    """controls.ini's [ControlMapping] names, under the #ifs an Android build takes; each value is a binding
    list in PPSSPP's encoding, which the tokens pin."""
    for token in ('GetOrCreateSection("ControlMapping")', 'controls->Set(psp_button_names[i].name, value, "");', "SplitString(value, ',', mappings);", "SplitString(str, ':', parts);"):
        find(keymap, token, KEYMAP, "the control mapping")
    for token in ('StringFromFormat("%d-%d", (int)deviceId, keyCode)', "SplitString(str, '-', parts);"):
        find(input_state, token, INPUT_STATE, "the binding encoding")
    for token in ("AXIS_BIND_NKCODE_START = 4000", "DEVICE_ID_PAD_0 = 10"):
        find(input_state_h, token, INPUT_STATE_H, "the binding encoding")
    for token in ("KeyMap::SaveToIni(controllerIniFile);", "KeyMap::SaveToIni(iniFile);", "KeyMap::LoadFromIni(iniFile);"):
        find(config, token, CONFIG, "the control files")
    start = find(keymap, _BUTTON_NAMES, KEYMAP, "the control names") - 1
    end = next((i for i in range(start + 1, len(keymap)) if keymap[i].rstrip() == "};"), None)
    if end is None:
        raise ScanError(f"{KEYMAP}: psp_button_names never ends")
    found: set[str] = set()
    for number, raw in compiled_lines(keymap, start + 1, end - 1, _condition_in(KEYMAP), KEYMAP):
        line = strip_comment(raw).strip()
        if not line:
            continue
        match = _BUTTON.match(line)
        if match is None:
            raise ScanError(f"{KEYMAP}:{number}: can't read this control name")
        name = match.group(1)
        if name in found:
            raise ScanError(f"{KEYMAP}:{number}: the control name {name!r} is listed twice")
        found.add(name)
        keys.append(Key(CONTROLS, ("ControlMapping", name), "binding", per_game=True))
        where[key_item(CONTROLS, ("ControlMapping", name))] = f"{KEYMAP}:{number}"
    if not found:
        raise ScanError(f"{KEYMAP}: no control names")


# --- places -------------------------------------------------------------------------------------------


def _memstick(native_app: list[str], app_android: list[str], activity: list[str], proxy: list[str], memstick: list[str], screen: list[str], path_util: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """The memstick: the storage root with path access, nothing from the scoped-storage threshold on, chosen
    in Android's folder picker (a persisted grant) or by "Skip for now" (the app's own external folder); the
    pick itself is kept in the private memstick_dir.txt. Saves and states sit under it."""
    line = find(native_app, "if (System_GetPropertyBool(SYSPROP_ANDROID_SCOPED_STORAGE)) {", NATIVE_APP, "NativeInit")
    for token in ("g_Config.memStickDirectory = Path(external_dir);", '"memstick_dir.txt"', "g_Config.SetSearchPath(GetSysDirectory(DIRECTORY_SYSTEM));", "MEMSTICK_SCREEN_INITIAL_SETUP"):
        find(native_app, token, NATIVE_APP, "NativeInit")
    case = find(app_android, "case SYSPROP_ANDROID_SCOPED_STORAGE:", APP_ANDROID, "the storage mode")
    window = app_android[case : case + 20]
    threshold = next((int(match.group(1)) for raw in window if (match := _THRESHOLD.search(raw))), None)
    if threshold is None:
        raise ScanError(f"{APP_ANDROID}: the storage mode no longer tests androidVersion")
    find(window, "Android_IsExternalStoragePreservedLegacy()", APP_ANDROID, "the storage mode")
    for token in ("Environment.getExternalStorageDirectory()", "this.getFilesDir()", "this.getExternalFilesDir(null)"):
        find(activity, token, ACTIVITY, "the activity's folders")
    browse = find(activity, '"browse_folder"', ACTIVITY, "the folder picker")
    find(activity[browse - 1 : browse + 8], "Intent.ACTION_OPEN_DOCUMENT_TREE", ACTIVITY, "the folder picker")
    find(proxy, "takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION)", PROXY, "the folder picker")
    for token in ('"memstick_dir.txt"', "newMemstickFolder.ToString()"):
        find(memstick, token, MEMSTICK, "SwitchMemstickFolderTo")
    for token in ("CHOICE_BROWSE_FOLDER", "CHOICE_PRIVATE_DIRECTORY", "Path(g_extFilesDir)"):
        find(screen, token, MEMSTICK_SCREEN, "the memstick screen")
    find(path_util, 'strcasecmp(memStickDirectory.GetFilename().c_str(), "PSP")', PATH_UTIL, "GetSysDirectory")
    find(path_util, 'pspDirectory / "SYSTEM"', PATH_UTIL, "GetSysDirectory")
    saves = find(path_util, 'pspDirectory / "SAVEDATA"', PATH_UTIL, "GetSysDirectory")
    states = find(path_util, 'pspDirectory / "PPSSPP_STATE"', PATH_UTIL, "GetSysDirectory")
    places["data"] = Place(
        "folder",
        purpose="data",
        at=(Alternative("shared", when="path_access"), Alternative("none", sdk=(threshold, None))),
        moved_by=(Mover("picker", kept="grant"), Mover("first_run", to="app_external")),
        marker="PSP/SYSTEM/ppsspp.ini",
    )
    where[place_item("data")] = f"{NATIVE_APP}:{line}"
    places["saves"] = Place("folder", purpose="saves", at=(Alternative("data", "PSP/SAVEDATA"),))
    where[place_item("saves")] = f"{PATH_UTIL}:{saves}"
    places["states"] = Place("folder", purpose="states", at=(Alternative("data", "PSP/PPSSPP_STATE"),))
    where[place_item("states")] = f"{PATH_UTIL}:{states}"


def _files(config: list[str], path_util: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """ppsspp.ini and controls.ini under PSP/SYSTEM, both loaded before a save (foreign lines stay); the
    per-game file as two places with one path: the per-game subset of ppsspp.ini's keys layered over the main
    file, and a [ControlMapping] that replaces controls.ini's."""
    ini = find(config, '"ppsspp.ini"', CONFIG, "UpdateIniLocation")
    controls = find(config, '"controls.ini"', CONFIG, "UpdateIniLocation")
    for token in ("iniFile.Load(iniFilename_)", "controllerIniFile.Load(controllerIniFilename_)", "if (IsGameSpecific() && (meta.settings[j].Flags() & CfgFlag::PER_GAME))"):
        find(config, token, CONFIG, "Save")
    find(config, "if (meta.settings[j].PerGame())", CONFIG, "SaveGameConfig")
    game = find(path_util, '"_ppsspp.ini"', PATH_UTIL, "GetGameConfigFilePath")
    places[INI] = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/ppsspp.ini"),))
    where[place_item(INI)] = f"{CONFIG}:{ini}"
    places[CONTROLS] = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/controls.ini"),))
    where[place_item(CONTROLS)] = f"{CONFIG}:{controls}"
    path = Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini")
    places[GAME_CONFIG] = Place("file", format="ini", keys_from=INI, scope="game", layering="stack", at=(path,))
    where[place_item(GAME_CONFIG)] = f"{PATH_UTIL}:{game}"
    places[GAME_CONTROLS] = Place("file", format="ini", keys_from=CONTROLS, scope="game", layering="first", at=(path,))
    where[place_item(GAME_CONTROLS)] = f"{PATH_UTIL}:{game}"


# --- build, version, input ---------------------------------------------------------------------------


def _gradle_block(gradle: list[str], opener: str) -> tuple[int, int]:
    """0-based (start, end) of a Kotlin DSL block, from the line holding `opener` to its closing brace."""
    start = find(gradle, opener, GRADLE, "the Android build") - 1
    depth = 0
    for index in range(start, len(gradle)):
        depth += gradle[index].count("{") - gradle[index].count("}")
        if depth == 0:
            return start, index
    raise ScanError(f"{GRADLE}: the {opener} block never closes")


def _build(gradle: list[str]) -> tuple[Build, str]:
    """The normal flavor's application id, and the target SDK it or defaultConfig sets."""
    start, end = _gradle_block(gradle, f'create("{FLAVOR}") {{')
    flavor = gradle[start : end + 1]
    package = next(((match.group(1), start + i + 1) for i, line in enumerate(flavor) if (match := _APP_ID.match(line))), None)
    if package is None:
        raise ScanError(f"{GRADLE}: the {FLAVOR} flavor has no applicationId")
    target = next((int(match.group(1)) for line in flavor if (match := _TARGET.match(line))), None)
    if target is None:
        d_start, d_end = _gradle_block(gradle, "defaultConfig {")
        target = next((int(match.group(1)) for line in gradle[d_start : d_end + 1] if (match := _TARGET.match(line))), None)
    if target is None:
        raise ScanError(f"{GRADLE}: no targetSdk in the {FLAVOR} flavor or defaultConfig")
    return Build(package[0], FLAVOR, target), f"{GRADLE}:{package[1]}"


def _version(readme: list[str]) -> tuple[str, str]:
    """The release the README's "What's new in" heading names, with the v the APK's versionName keeps."""
    for number, line in enumerate(readme, 1):
        match = _VERSION.match(line)
        if match:
            return f"v{match.group(1)}", f"{README}:{number}"
    raise ScanError(f"{README}: no \"What's new in <version>\" heading")


def _input(input_device: list[str], keymap: list[str]) -> tuple[Input, str]:
    """Every pad is device 10, mapped by its standard keycodes; the default map is picked once by the device's
    model name (a Retroid gets its own). No hotkey modifier."""
    line = find(input_device, "this.deviceId = NativeApp.DEVICE_ID_PAD_0;", INPUT_DEVICE, "the pad device id")
    find(keymap, "bool IsRetroid(", KEYMAP, "the default map")
    find(keymap, 'startsWith(name, "Retroid:")', KEYMAP, "the default map")
    return Input("by_keycode", None), f"{INPUT_DEVICE}:{line}"
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/test_scan_ppsspp.py`
Expected: 39 passed.

- [ ] **Step 6: Update `docs/architecture.md`**

Change the `scan/apps/` Modules row to: ``| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`), registered in `SCANNERS`; `cpp` holds the C++-reading helpers the scanners share | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |``. In the Testing seams table, the `app source` row's last cell becomes: ``tests/test_scan_retroarch.py`, `tests/test_scan_esde.py` and `tests/test_scan_ppsspp.py`: `read` over a made-up source tree``.

- [ ] **Step 7: Write your task file and run the whole suite on both Pythons**

Write `tasks/2026-10-15-ppsspp-scanner-task-2-scanner.md` in the repo's task-file shape (stamps from
`date "+%Y-%m-%d %H:%M %Z"`), noting the helper move and anything the brief's code needed changed.

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; Task 1's count + 39 = 581 passed, 2 skipped.

- [ ] **Step 8: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/cpp.py src/reap/scan/apps/esde.py src/reap/scan/apps/ppsspp.py src/reap/scan/apps/__init__.py tests/test_scan_ppsspp.py docs/architecture.md tasks/2026-10-15-ppsspp-scanner-task-2-scanner.md
git commit -m "feat: PPSSPP's scanner: its keys, its memstick and per-game files; the C++ helpers shared"
```

### Task 3: Store PPSSPP's scan

This is the scanner's first real run. It fetches PPSSPP's source from GitHub, so it needs the network.

**Files:**
- Create (generated by `accept`): `src/reap/data/apps/ppsspp.scan.json`, `src/reap/data/apps/ppsspp.yaml`
- Modify: `docs/topics/scanning.md` (the Starting facts row for PPSSPP), `docs/spec.md` (the Status
  paragraph), `docs/topics/devices.md` (check 15's "how to check" cell)
- Create: `tasks/2026-10-15-ppsspp-scanner-task-3-stored-scan.md` (the comparison with the earlier facts)

**Interfaces:**
- Consumes: everything from Tasks 1 and 2.
- Produces: PPSSPP's stored scan (885 keys in 7 places, no systems, at v1.20.4) and mapping, which impl-07
  (raw-key validation, `data_folder` validation, the mapping's schema) and the PPSSPP route build on. The
  mapping holds `reviewed` and `settings: {}` only.

- [ ] **Step 1: Scan PPSSPP**

Run, from the worktree root: `uv run python -m reap.scan apps scan ppsspp`
Expected, for v1.20.4:

```text
ppsspp v1.20.4 (fa50bb1) against no stored scan
  No stored scan yet: 885 keys in 7 places. Accept to store them.
```

That adds up as 731 table keys of `ppsspp.ini` (275 bool, 164 int, 229 float, 36 string, 1 path, 2 string
lists stored as `string`, 24 hex, plus the one `enum`, `GraphicsBackend`, which is among the 164 ints' members
but typed `enum`: so 163 int and 1 enum), 82 `[Log]` keys, the 4 numbered keys (`MaxRecent`, `FileName{n}`,
`Path{n}`, `PostShader{n}`), and 68 `controls.ini` keys; the places `data`, `saves`, `states`, `ppsspp.ini`,
`controls.ini`, `game_config`, `game_controls`. If PPSSPP has tagged a newer `vN.N[.N]` since, the release and
numbers differ: record what you got in the task file.

A failure here is a scanner problem with the real source. Fix the scanner and its test on a made-up tree in
the new shape, then rerun. If one round of fixing doesn't settle it, stop and report what's unknown.

- [ ] **Step 2: Compare with the earlier facts**

The earlier project recorded 823 PPSSPP keys in
`/Users/andy/Projects/retro-emulation-scripts/discovered/apps/ppsspp.json` (`settings`, a dict keyed
`Section.Key`, each with `file`, `type` and sometimes `default`). Compare with a short script in your scratch
folder, run with `python3 -I` from outside that repository, passing both file paths as arguments (the scan's keys
come from `src/reap/data/apps/ppsspp.scan.json` after Step 3; simplest is to run the script after Step 3). Write
in the task file how many keys each side has, which names are only on one side, and why. These are the expected
differences, to check rather than assume:

- **only in the earlier data, 23:** 3 keys commented out in source (`General.SettingsCurrentTab`,
  `General.DeveloperSettingsCurrentTab`, `Control.KeyMapping`); 17 compiled out on Android (`TopMost`,
  `PauseOnLostFocus`, `WindowX`, `WindowY`, `WindowWidth`, `WindowHeight`, `WindowSizeState`,
  `ShrinkIfWindowSmall`, `D3D11Device`, `RestartRequired`, `FullScreen`, `FullScreenMulti`, `AppSwitchMode`,
  `IgnoreWindowsKey`, `AllowHIDInput`, `AllowXInput`, `AllowDInput`); 4 `controls.ini` names `#if`'d out on
  Android (`Audio/Video Recording`, `Toggle Fullscreen`, `VR camera adjust`, `VR camera reset`). Both sides read
  the same commit (`fa50bb1`), so no key was added or removed by a release;
- **only in the scan, 86:** the 82 `[Log]` keys and the 4 numbered keys, which the earlier data has no place
  for;
- **types differ on 28:** 20 custom-button `Mapping` keys and the 4 `JitDisableFlags`/`GEWindowTabs*` keys are
  `hex` (earlier `int`); the 2 server lists are `string` (same, but note them); `Graphics.HighQualityDepth` is
  `int` (earlier `bool`, from its `b` prefix); `General.CurrentDirectory` is `path` (earlier none);
  `Graphics.GraphicsBackend` is `enum` (earlier `int`);
- **defaults:** the earlier data took the line's literal for the block tables (`SwipeSmoothing` 0.3 where 0.5 is
  in effect) and recorded no default for the 22 function defaults nor most named constants; the scan has the
  struct's, the constants', and none for the functions. Floats differ in form (`1.15` vs `1.150000`), bools
  in case (`true` vs `True`).

Record in the task file, for the PPSSPP route and impl-07: the `PSP` folder-name rule (a memstick named `PSP`
holds `SYSTEM/` directly; settings.md now says validation refuses such a `data_folder`); that the two
`DisplayLayout.Portrait` keys `DisplayOffsetY` and `ImmersiveMode` have effective defaults (`0.25`, `false`)
set in `ResetToDefault` that the scanner doesn't read, so the stored defaults are the struct's (`0.5`, `true`);
that the touch-position `Show` keys have no stored default because `TouchControlConfig`'s constructor sets
them per member; and that the memstick's `path_access` alternative has no `path` because the memstick is the
storage root itself, with `PSP/` beneath it.

If a group differs in a way that shows the scanner missing real keys, fix the scanner before accepting.

- [ ] **Step 3: Accept**

Run: `uv run python -m reap.scan apps accept ppsspp`
Expected: `ppsspp: accepted v1.20.4 (fa50bb1): 885 keys in 7 places`.
`src/reap/data/apps/ppsspp.scan.json` and `ppsspp.yaml` now exist. The mapping holds the `reviewed` line and
`settings: {}`; its routes are later work, with the user.

Check the stored scan by eye: `format` is 3; `build` is `{"package": "org.ppsspp.ppsspp", "flavor": "normal",
"target_sdk": 36}`; `version` is `v1.20.4`; `input` is `{"autodetect": "by_keycode", "modifier": null}`;
`systems` is `null`; `data` is moved by `{"by": "picker", "kept": "grant"}` and `{"by": "first_run", "to":
"app_external"}` with `"sdk": [30, null]` on its `none` alternative and the marker `PSP/SYSTEM/ppsspp.ini`;
`ppsspp.ini` and `controls.ini` carry `"keeps_foreign": true`; `game_config` and `game_controls` share the path
`PSP/SYSTEM/{game_id}_ppsspp.ini` with `"scope": "game"`; the four secrets (`AchievementsToken`,
`AchievementsUserName`, `InfrastructureUsername`, `NickName`) carry `"secret": true`; 16 keys carry
`"saved": false`; `GraphicsBackend` has `"values"` for 0, 2 and 3 with `"written_as": "{value} ({label})"`;
`GestureControls.Left`'s `SwipeSmoothing` has `"default": "0.500000"`; `Control`'s `Custom0Mapping` has
`"default": "0x0000000000000000"`; `Recent`'s `FileName{n}` has `"list": {"first": 0, "count": ["Recent",
"MaxRecent"]}` and `PinnedPaths`'s `Path{n}` has `"count": null`; every `controls.ini` key is `"binding"` with
`"per_game": true`.

- [ ] **Step 4: Check that the scan is deterministic**

Run: `uv run python -m reap.scan apps scan ppsspp --reviewed`
Expected: `ppsspp v1.20.4: reproduces the stored scan`.

Run: `uv run python -m reap.scan apps scan ppsspp`
Expected: the report ends with `No change.`

Run: `uv run python -m reap.scan apps scan retroarch --reviewed` and `uv run python -m reap.scan apps scan esde --reviewed`
Expected: `retroarch v1.22.2: reproduces the stored scan` and `esde v3.5.0: reproduces the stored scan` (the
format-3 files from Task 1 still hold, and ES-DE's scanner still reproduces after the helper move).

- [ ] **Step 5: Record the facts in the docs**

In `docs/topics/scanning.md`, "Starting facts", replace PPSSPP's row with:

``| PPSSPP | `ppsspp.ini`, `controls.ini` in `<memstick>/PSP/SYSTEM`; the memstick is the root of shared storage with path access, else picked in Android's folder picker (kept in the grant table) or the app's own `Android/data` folder ("Skip for now") | file, once the memstick is set | no default memstick from Android 11 (SDK 30) on a fresh install; no hotkey modifier; no BIOS and no ROM folder. Scanned 2026-10-15 |``

In `docs/spec.md`, the Status paragraph: where it names the apps whose scanners and stored scans are built
("RetroArch's and ES-DE's scanners and stored scans are built"), make it "RetroArch's, ES-DE's and PPSSPP's
scanners and stored scans are built", and set its Updated date from `date +%F`.

In `docs/topics/devices.md`, open check 15's "how to check" cell says "After picking a folder in PPSSPP, look
for the folder's URI in `dumpsys activity permissions` for PPSSPP's uid." Append to it: ``PPSSPP takes a
persistable read-and-write grant on the tree it picks (`DocumentResultProxyActivity.java`, v1.20.4), and never
releases old ones.``

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass; 581 passed, 2 skipped. The data files change no test, because nothing reads them yet;
`tests/test_docs_terms.py` must stay green.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/data/apps/ppsspp.scan.json src/reap/data/apps/ppsspp.yaml docs/topics/scanning.md docs/spec.md docs/topics/devices.md tasks/2026-10-15-ppsspp-scanner-task-3-stored-scan.md
git commit -m "feat: PPSSPP's stored scan, from v1.20.4"
```

---

## After the run

- Copy the uncommitted `tasks/` and `plans/` files to the main checkout, and ask the user before removing the
  worktree. Merging needs the user's word.
- Next, per `plans/2026-10-13-app-configuration.md` phase 3: melonDS's scanner (`beside_rom`, two `bios`
  places, private preferences). The schema stays unstable until it reproduces; a bump re-accepts RetroArch,
  ES-DE and PPSSPP in the same change. Then impl-06 and impl-07, with writing-plans and a design view first.
- Parked: labels for PPSSPP's keys; `keeps_foreign` for ES-DE's and RetroArch's files; `accept --reviewed`.

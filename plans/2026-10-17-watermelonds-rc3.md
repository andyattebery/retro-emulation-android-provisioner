# WatermelonDS 0.8.0.rc3 Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task and per review, on branch `watermelonds-rc3` created from `main` (at or after `534f6ad`) in a worktree
> (superpowers:using-git-worktrees), with a read-only pre-flight subagent applying Tasks 1–3 in a scratch copy
> before Task 1, as the last four scanner plans were run (`tasks/2026-10-16-scanner-sweep-run.md` has the worktree
> mechanics and the ledger shape). Steps use checkbox (`- [ ]`) syntax for tracking.
>
> - **Task 4 needs the network** (the scan of rc3 through the pack's pick and the accept). Tasks 1–3 run on
>   made-up trees only.
> - **The pre-flight's offline runs** use three plain source trees, all read-only: melonDS `2.0.1` and WatermelonDS
>   `0.8.0.rc2` at the paths `plans/2026-10-16-scanner-sweep.md`'s header names (clone shallow at the tag if either
>   is gone), and WatermelonDS `0.8.0.rc3` (`9bd6a0db59f944cda961e1df7f6e692eb6d4e65b`), made from the git cache
>   without the network: `git --git-dir=.claude/worktrees/scanner-sweep/var/sources/github.com/SapphireRhodonite/WatermelonDS archive 9bd6a0d | tar -x -C <scratch>/rc3`
>   (if that worktree is gone, `git clone --depth 1 --branch 0.8.0.rc3 https://github.com/SapphireRhodonite/WatermelonDS.git`).
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` that isn't committed on the
>   branch to the main checkout, then ask the user before removing it.
> - **Each implementer adds its own task file** (`tasks/2026-10-17-watermelonds-rc3-task-<N>-<slug>.md`) to its
>   commit by name, never `tasks/` as a whole.

**Goal:** WatermelonDS's scanner reads `0.8.0.rc3`, the release the pack picks, and its stored scan is accepted at
that release: a type for a multi-select element's string set, the DSi BIOS folder found where rc3 keeps it, two
reader fixes, four files the sweep caught listed with their reasons, and twelve new keys.

**Architecture:** The closed schema gains the type `string_set` (a set of strings in the app's own element), with
no `format` bump. The Android readers map `MultiSelectListPreference` and code `getStringSet` reads to it, a
screen's `picker_uri` agreeing with a code `string_set` read; a `.getString(R.string…)` resource read is not a
preference read; a key helper is a `Helper` with its body token, the type its calls record and a fixed default or
one taken from the call. The BIOS reader takes each console's pick from a `BiosPick`: a screen picker kept in a
one-element string set, or a picker a fragment launches in code, kept in a JSON profile string; it reads whichever
shape the commit has, so the reviewed rc2 scan still reproduces until rc3 is accepted. The fork's `Spec` lists the
four new marked files, corrects one reason, and the stored scan grows by rc3's keys.

**Tech Stack:** Python ≥3.11, pytest, `git` (maintainers only).

**Spec:** `docs/spec.md` feature 13 and Maintenance (triage: "reads that one file: it becomes a code file of the
`Spec`, or an unread entry with its reason"); `docs/topics/scanning.md` "The two files for each app" (the type table;
"Closed: a scanner that needs a new one adds it to `reap.appdata`, and to this doc, in the same change"), Places
(the melonDS cases), "Building or fixing a scanner" ("When a release reshapes a file, the scanner reads both shapes
until the new release is accepted"), "Keeping up with releases" (the triage table). The user's decisions
(2026-10-17, in `tasks/2026-10-17-watermelonds-rc3-plan.md`): a new type, not named `set`; the DSi folder modelled
where rc3 keeps it, with no support for the legacy location; the WFC and screenshot folders are untracked grants,
not places. The facts: `tasks/2026-10-17-watermelonds-rc3-measurement.md` and
`tasks/2026-10-17-watermelonds-rc3-facts.md` (F1–F11, quoted source).

**Prerequisite:** `main` at or after `534f6ad` (the sweep merged; suite 738 passed, 1 skipped on 3.13 and 3.11).
Call that count **B**.

**Not in this plan:** the nightly run (plan 3); the `compare.py` report indent (parked in the sweep run).

## Design, for the user

- **`string_set`:** one new value in the schema's type list; a value is a set of strings, kept in Android's `<set>`
  of `<string>`s, which the `preferences` encoder owns. The source gives no values for it (the app fills them at
  runtime), so a key of this type carries none; a multi-select whose XML does declare entry values is a scanner
  problem until the readers record them.
- **The DSi folder:** the `bios_dsi` place's facts don't change (`at: none`; picked; kept in the grant table; marked
  by `nand.bin`; the same `holds`). What changes is where the scanner finds the pick: rc3 has no screen element for
  it, so the `Spec` names the fragment whose code launches the picker and persists the grant, and the key the
  profile JSON lives in (`dsi_profiles`, a `string` key). `dsi_bios_dir` stays in the scan as the code has it (a
  migration reads it): a code-only `string_set`, no label.
- **The two folder picks:** `screenshot_directory` and `wfc_settings_dir` are `picker_uri` keys, as every pick is,
  and not places; `wfc_settings_file` is a `string` key (a document URI the app writes itself).
- **Keys after the accept:** 129 + 12 = 141 in 9 places (the pre-flight measures it).

## Global Constraints

- **Docs first** (project CLAUDE.md): `docs/` states current facts only; the type table and the Places cases change
  in the task that changes the code; the Starting-facts row and the spec's feature-13 line say rc3 once it is
  accepted (Task 4).
- **Closed schema, `format` 5:** `TYPES` gains exactly `"string_set"`; no field changes; no `format` bump
  (scanning.md: a new value is added to `reap.appdata` and the doc in the same change; `format` versions the schema
  itself).
- **Stored scans don't change by accident:** RetroArch's, ES-DE's, PPSSPP's and melonDS's reproduce byte for byte
  after every task (offline: their suites plus melonDS's byte-identical check on the `2.0.1` clone); WatermelonDS's
  reproduces at rc2 after every task (offline on the rc2 clone), and changes only by Task 4's accept.
- **Never a key missed silently:** a multi-select with entry values, a helper called in a shape the rule doesn't
  read, a BIOS pick found in neither shape, each a scanner problem naming the file.
- **The reviewed commit still scans:** after Task 3 the fork's `Spec` reads rc2's and rc3's shapes of the DSi pick
  (scanning.md's rule), so `scan watermelonds --reviewed` reproduces until Task 4 accepts rc3.
- **No network in tests:** made-up trees (`DictTree`) only.
- **Python:** `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` after every task.
- **Git:** work on branch `watermelonds-rc3`, not `main`. Each implementer subagent commits its own work on that
  branch without asking; the user's standing words for this repo: "sub agents should commit on their own in this
  repo and don't prompt me". Quote them in each implementer's brief. Short messages, no trailers. Merging into
  `main`, pushing, or opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **A `getStringSet` read on a key no screen declares is typed `string_set` now, not `picker_uri`.** Both stored
   scans must hold no such key today (they don't: every `picker_uri` key in both has a label, i.e. a screen). Pinned
   by Task 1's offline byte-identity on both rc2 clones and `test_a_code_only_string_set_read_is_a_string_set`.
2. **A resource read that looks like a getter.** `context.getString(R.string.x)` must be skipped, but
   `preferences.getString("x", null)` and `getString(key, "d")` inside a helper must not. Task 2:
   `test_a_string_resource_read_is_not_a_preference_read`.
3. **A helper called in the wrong shape** (an enum helper with one argument, a fixed-default helper with two) must
   be loud, never read with a wrong default. Task 2: `test_a_helper_call_in_the_wrong_shape_is_a_scanner_problem`.
4. **The DSi pick in neither shape** (no screen picker and a fragment without the launch or the grant) must be a
   scanner problem naming the fragment, never a quietly missing place. Task 3:
   `test_a_profile_pick_without_its_launch_or_grant_is_a_scanner_problem`.
5. **The four new marked files on rc3** must each be listed, and the sweep quiet on the rc3 tree with every other
   marked file parsed, opened or listed. Pinned by the pre-flight's offline run on the rc3 tree and Task 4's real run.

---

### Task 1: The `string_set` type, in the schema and the readers

**Files:**
- Modify: `src/reap/appdata.py` (`TYPES`)
- Modify: `src/reap/scan/apps/android.py` (`_BUILT_IN`, `_KINDS`, `compatible`, `fill_default`, `screen_keys`'s
  entry-values guard)
- Modify: `tests/test_appdata.py`, `tests/test_scan_android.py`
- Modify: `docs/topics/scanning.md` (the type table)
- Create: `tasks/2026-10-17-watermelonds-rc3-task-1-string-set.md`

**Interfaces:**
- Produces: the type value `"string_set"` in `reap.appdata.TYPES`; `android._BUILT_IN["MultiSelectListPreference"] == "string_set"`;
  `android._KINDS["StringSet"] == "string_set"`; `android.compatible("picker_uri", "string_set") is True`.
- Consumed by Task 3 (the fork's multi-select element and its `getStringSet` reads) and Task 4 (the accept).

- [ ] **Step 1: Write the failing schema test**

In `tests/test_appdata.py`, beside `test_binding_is_a_type_and_the_rest_stay_closed` (read it first and follow its
shape), add:

```python
def test_string_set_is_a_type_and_carries_no_values():
    key = Key(CFG, ("input_cycle_layout_ids",), "string_set", label="Layouts for cycling")
    assert key.type == "string_set" and key.values is None
    with pytest.raises(ValueError, match="only an enum has values"):
        Key(CFG, ("input_cycle_layout_ids",), "string_set", values=(("a", None),))
```

(`CFG`, `Key`, `pytest` are already in the file.)

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest -q tests/test_appdata.py -k string_set`
Expected: FAIL, `ValueError: type 'string_set' …` (the closed-vocabulary check).

- [ ] **Step 3: Add the type**

In `src/reap/appdata.py`, `TYPES` gains `"string_set"` right after `"picker_uri"`. Nothing else in the module
changes.

- [ ] **Step 4: Run the schema tests**

Run: `uv run pytest -q tests/test_appdata.py`
Expected: all pass (the closed-vocabulary test lists the values it expects; if it enumerates `TYPES`, add
`string_set` there in the same change).

- [ ] **Step 5: Write the failing reader tests**

Append to `tests/test_scan_android.py` (`tree`, `spec`, `code_keys`, `CodeFile`, `Key`, `PREFS`, `PKG`, `REPO`,
`SCREEN`, `HEAD`, `RESOURCES`, `android`, `ScanError` are already there; the helper
`screen_keys(screen_text, extra_files=None, rows=())` prepends `HEAD` to the screen text, merges `extra_files`
over `RESOURCES`, and returns `(keys, elements)`):

```python
MULTI_SELECT = """\
    <MultiSelectListPreference
        android:key="input_cycle_layout_ids"
        android:title="@string/cycle_layouts"
        android:summary="@string/cycle_layouts_summary"
        app:iconSpaceReserved="false" />
</PreferenceScreen>
"""
MULTI_SELECT_STRINGS = {
    android.STRINGS: '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="cycle_layouts">Layouts for cycling</string>\n    <string name="cycle_layouts_summary">Choose the layouts used by the Cycle layout shortcut.</string>\n</resources>\n',
}


def test_a_multi_select_element_is_a_string_set_with_no_values_and_no_default():
    keys, _elements = screen_keys(MULTI_SELECT, MULTI_SELECT_STRINGS)
    assert keys == [Key(PREFS, ("input_cycle_layout_ids",), "string_set", label="Layouts for cycling")]


def test_a_multi_select_with_entry_values_is_a_scanner_problem():
    screen = MULTI_SELECT.replace('app:iconSpaceReserved="false" />', 'android:entryValues="@array/layouts"\n        app:iconSpaceReserved="false" />')
    with pytest.raises(ScanError, match=r"pref_one\.xml: input_cycle_layout_ids is a MultiSelectListPreference with entry values, which this scanner doesn't record"):
        screen_keys(screen, MULTI_SELECT_STRINGS)


def test_a_code_only_string_set_read_is_a_string_set():
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun ids() = preferences.getStringSet("input_cycle_layout_ids", null)\n}\n'}
    keys, _where = code_keys(files, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("input_cycle_layout_ids",), "string_set")]


def test_a_picker_screen_key_agrees_with_a_string_set_read():
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun dir() = preferences.getStringSet("sram_dir", emptySet())\n}\n'}
    keys, _where = code_keys(files, (CodeFile(REPO),), screen_kinds={"sram_dir": "picker_uri"})
    assert keys == []
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun ids() = preferences.getStringSet("input_cycle_layout_ids", null)\n}\n'}
    keys, _where = code_keys(files, (CodeFile(REPO),), screen_kinds={"input_cycle_layout_ids": "string_set"})
    assert keys == []
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun ids() = preferences.getString("input_cycle_layout_ids", null)\n}\n'}
    with pytest.raises(ScanError, match="input_cycle_layout_ids is read as string, but its screen stores string_set"):
        code_keys(files, (CodeFile(REPO),), screen_kinds={"input_cycle_layout_ids": "string_set"})
```

- [ ] **Step 6: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_android.py -k "multi_select or string_set or picker_screen_key"`
Expected: the first fails with "a MultiSelectListPreference element, which this scanner doesn't know"; the second
likewise; the third and fourth fail on `picker_uri` where `string_set` is expected.

- [ ] **Step 7: The readers**

In `src/reap/scan/apps/android.py`:

- `_BUILT_IN` gains `"MultiSelectListPreference": "string_set"`.
- `_KINDS["StringSet"]` becomes `"string_set"`; its comment: a string set the code reads is a `string_set` unless a
  screen declares the key a pick, which `compatible` allows.
- `compatible(screen, code)` returns `screen == code or (screen, code) in {("enum", "string"), ("picker_uri", "string_set")}`.
- `fill_default`'s condition excludes `"string_set"` as it excludes `"picker_uri"` (a set has no literal default).
- In `screen_keys`, where an element's kind is taken, a `MultiSelectListPreference` that carries
  `android:entries` or `android:entryValues` raises
  `ScanError(f"{path}: {key} is a MultiSelectListPreference with entry values, which this scanner doesn't record")`
  (the source gives the fork's none: the fragment fills them at runtime).
- Beside that guard, where a default is checked against its type, a `MultiSelectListPreference` with
  `android:defaultValue` raises
  `ScanError(f"{path}: {key} is a MultiSelectListPreference with a default, which this scanner doesn't record")`.

- [ ] **Step 8: Run the reader tests and the app tests**

Run: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py`
Expected: all pass (every `getStringSet` read in both made-up trees is on a `picker_uri` screen key).

- [ ] **Step 9: Docs**

`docs/topics/scanning.md`, the type table, a row after `picker_uri`:

``| `string_set` | a set of strings, in the app's own element: Android's `<set>` of `<string>`s in a preferences file, which the `preferences` encoder owns. The source gives no values for it (WatermelonDS fills its layout list at runtime) |``

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py` → pass.

- [ ] **Step 10: Offline byte-identity, task file, whole suite, commit**

Run `offline.py` (the sweep run's shape: a `Tree` over a clone; `dump_stored` compared with the stored scan) on
melonDS `2.0.1` and WatermelonDS `0.8.0.rc2`: both byte-identical. Write
`tasks/2026-10-17-watermelonds-rc3-task-1-string-set.md`. Run `uv run pytest -q` and
`uv run --isolated --python 3.11 pytest -q`: B + 6 passed (744), 1 skipped (expectations, not limits).

```bash
git add src/reap/appdata.py src/reap/scan/apps/android.py tests/test_appdata.py tests/test_scan_android.py docs/topics/scanning.md tasks/2026-10-17-watermelonds-rc3-task-1-string-set.md
git commit -m "feat: string_set, a set of strings in the app's own element; a multi-select element and a code string-set read are one"
```

---

### Task 2: A resource read is not a preference read; a key helper is a `Helper`

**Files:**
- Modify: `src/reap/scan/apps/android.py` (`_RESOURCE_READ`, `Helper`, `KNOWN_HELPERS`, `_HELPER_CALL`, `code_keys`,
  `_no_named_key`)
- Modify: `tests/test_scan_android.py`
- Create: `tasks/2026-10-17-watermelonds-rc3-task-2-readers.md`

**Interfaces:**
- Produces, in `reap.scan.apps.android`: `Helper(token: str, kind: str, default: str | None = None)` (frozen
  dataclass); `KNOWN_HELPERS: dict[str, Helper]` with `getEnumPreference` and `readScore`; `_HELPER_CALL` with
  groups (1 name, 2 quoted key, 3 identifier key, 4 enum constant or None).
- Consumed by Task 3 (the fork's `AndroidRAUserProfileStore.kt` fixture and the repository's migration line).

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_scan_android.py` (`HELPER_KT` is there; its tests at the lines
`grep -n getEnumPreference` shows keep their messages):

```python
RESOURCE_KT = """\
package me.magnum.melonds.impl

class Repository(private val context: Context, private val preferences: SharedPreferences) {
    private fun migrate() {
        val directory = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
        val profile = directory?.let { DSiProfile(UUID.randomUUID().toString(), context.getString(me.magnum.melonds.R.string.dsi_profile_initial), it) }
        val name = context.getString(R.string.dsi_profile_initial)
        val value = preferences.getString("dsi_profiles", null) ?: return
    }
}
"""
SCORE_KT = """\
package me.magnum.melonds.common.retroachievements

class AndroidRAUserProfileStore(private val sharedPreferences: SharedPreferences) : RAUserProfileStore {

    private companion object {
        const val SCORE_KEY = "ra_profile_score"
        const val SOFTCORE_SCORE_KEY = "ra_profile_softcore_score"
    }

    private fun readProfile(): RAUserProfile? {
        return RAUserProfile(
            score = readScore(SCORE_KEY),
            softcoreScore = readScore(SOFTCORE_SCORE_KEY),
        )
    }

    private fun readScore(key: String): Long = try {
        sharedPreferences.getLong(key, 0L)
    } catch (_: ClassCastException) {
        sharedPreferences.getInt(key, 0).toLong().also { score ->
            sharedPreferences.edit { putLong(key, score) }
        }
    }
}
"""
STORE = PKG + "common/retroachievements/AndroidRAUserProfileStore.kt"


def test_a_string_resource_read_is_not_a_preference_read():
    keys, where = code_keys({REPO: RESOURCE_KT}, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("dsi_bios_dir",), "string_set"), Key(PREFS, ("dsi_profiles",), "string")]
    assert where[key_item(PREFS, ("dsi_profiles",))] == f"{REPO}:8"


def test_a_fixed_default_helper_is_read_at_its_call_sites():
    keys, where = code_keys({STORE: SCORE_KT}, (CodeFile(STORE),))
    assert keys == [Key(PREFS, ("ra_profile_score",), "int", "0"), Key(PREFS, ("ra_profile_softcore_score",), "int", "0")]
    assert where[key_item(PREFS, ("ra_profile_score",))] == f"{STORE}:12"


def test_a_helper_call_in_the_wrong_shape_is_a_scanner_problem():
    files = {STORE: SCORE_KT.replace("readScore(SCORE_KEY)", "readScore(SCORE_KEY, Score.DEFAULT)")}
    with pytest.raises(ScanError, match=r"AndroidRAUserProfileStore\.kt:12: readScore is called with two arguments, not the one its rule reads"):
        code_keys(files, (CodeFile(STORE),))
    files = {REPO: HELPER_KT.replace('getEnumPreference("frameskip_mode", FrameskipMode.AUTO)', 'getEnumPreference("frameskip_mode")')}
    with pytest.raises(ScanError, match=r"Repository\.kt:18: getEnumPreference is called with one argument, not the two its rule reads"):
        code_keys(files, (CodeFile(REPO),))


def test_a_fixed_default_helper_without_its_token_is_a_scanner_problem():
    files = {STORE: SCORE_KT.replace("sharedPreferences.getLong(key, 0L)", "sharedPreferences.getLong(key, -1L)")}
    with pytest.raises(ScanError, match=r"AndroidRAUserProfileStore\.kt:17: readScore no longer reads getLong\(key, 0L\), so this scanner can't read its calls"):
        code_keys(files, (CodeFile(STORE),))
```

(`key_item` is imported in the file. The line numbers: `RESOURCE_KT`'s `dsi_profiles` getter is line 8;
`SCORE_KT`'s first `readScore(` call is line 12, its signature line 17.)

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_android.py -k "resource_read or fixed_default or wrong_shape"`
Expected: the first fails with "the key is me.magnum.melonds.R.string.dsi_profile_initial), it) }, which isn't a
string literal or constant"; the others with "readScore takes a key and reads a preference with it, a key helper
this scanner can't read".

- [ ] **Step 3: The readers**

In `src/reap/scan/apps/android.py`:

```python
_RESOURCE_READ = re.compile(r"\.getString\(\s*(?:[\w.]+\.)?R\.string\.\w+")  # a string resource (context.getString(R.string.x)), not a preference


@dataclass(frozen=True)
class Helper:
    """A key helper the readers know: a function taking `key: String` whose body holds `token`. Its calls record
    `kind`, with `default` fixed, or, when `default` is None, taken from the call's second argument, an
    Enum.CONST, lower-cased."""

    token: str
    kind: str
    default: str | None = None


KNOWN_HELPERS = {
    "getEnumPreference": Helper("getString(key, default.name.lowercase())", "string"),
    "readScore": Helper("getLong(key, 0L)", "int", "0"),  # a Long read with an Int fallback the store migrates on read
}
_HELPER_CALL = re.compile(r"\b(" + "|".join(KNOWN_HELPERS) + r")\(\s*(?:\"(\w+)\"|([A-Za-z_][\w.]*))\s*(?:,\s*\w+\.(\w+))?\s*\)")
```

`_ANY_HELPER_CALL` is unchanged. In `code_keys`:

- the helper-body check uses `KNOWN_HELPERS[name].token` (both messages keep their text, the second naming the
  token);
- in the `_CALL.finditer(line)` loop, before `_GETTER`/`_SETTER`: `if call.group(1) == "String" and _RESOURCE_READ.match(line, call.start()): continue`;
- in the `_ANY_HELPER_CALL.finditer(line)` loop: `helper = KNOWN_HELPERS[match.group(1)]`; if
  `(helper.default is None) != (match.group(4) is not None)`, raise
  `ScanError(f"{code.path}:{number}: {match.group(1)} is called with {'two arguments, not the one' if match.group(4) else 'one argument, not the two'} its rule reads")`;
  the key resolves from groups 2 and 3;
  `_record(..., helper.kind, key, helper.default if helper.default is not None else match.group(4).lower())` (the
  fixed default is tested with `is not None`, so an empty fixed default is recorded, not taken for a missing one);
- a known helper's calls are read only in a file whose own definition of it passed the token check: a call in any
  other file raises `ScanError(f"{code.path}:{number}: {name} is called here, but this file defines no {name} this scanner reads")`;
- `_no_named_key` also checks known helper calls (`_HELPER_CALL`) in a skipped or helper body, beside getters and
  setters.

`code_keys`'s docstring's sentence on key helpers says a known helper's calls record its rule's type and default.
The old comments on `KNOWN_HELPERS` and `_HELPER_CALL` go, the `Helper` docstring replacing them.

- [ ] **Step 4: Run the reader tests and the app tests**

Run: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py`
Expected: all pass; the existing enum-helper tests unchanged.

- [ ] **Step 5: Offline byte-identity, task file, whole suite, commit**

Both offline runs byte-identical (melonDS `2.0.1`; WatermelonDS `0.8.0.rc2`). Write
`tasks/2026-10-17-watermelonds-rc3-task-2-readers.md`. Run both suites: Task 1's count + 7 passed (751), 1 skipped.

```bash
git add src/reap/scan/apps/android.py tests/test_scan_android.py tasks/2026-10-17-watermelonds-rc3-task-2-readers.md
git commit -m "fix: a string-resource read isn't a preference read; a key helper is a Helper with its token, type and default"
```

---

### Task 3: The BIOS pick in two shapes; the fork's `Spec` at rc3

**Files:**
- Modify: `src/reap/scan/apps/android.py` (`BiosPick`, `Spec.bios_places`, `bios`)
- Modify: `src/reap/scan/apps/melonds.py` (`bios_places` as `BiosPick`s), `watermelonds.py` (the DSi pick, four
  unread entries, one reason, `CUSTOM_FIRMWARE_FRAGMENT`)
- Modify: `tests/melonds_tree.py` (nothing but the import line if `BiosPick` is named there), `tests/test_scan_melonds.py`
  (only if a test builds `bios_places`), `tests/test_scan_watermelonds.py` (the rc3 fixtures and tests)
- Modify: `docs/topics/scanning.md` (the Places cases)
- Create: `tasks/2026-10-17-watermelonds-rc3-task-3-rc3-spec.md`

**Interfaces:**
- Consumes Task 1's `string_set` and Task 2's `readScore` helper and resource-read skip.
- Produces: `android.BiosPick(console, place, key, profile=None, profile_key=None)`; `Spec.bios_places: tuple[BiosPick, ...]`;
  `watermelonds.CUSTOM_FIRMWARE_FRAGMENT = PKG + "ui/settings/fragments/CustomFirmwarePreferencesFragment.kt"`;
  the fork's made-up tree in rc3's shape (version `0.8.0.rc3`, 71 keys in 9 places).

- [ ] **Step 1: Write the failing fork tests**

In `tests/test_scan_watermelonds.py`:

1. `APP_CONFIG_KT` replaces `"0.8.0.rc2"` with `"0.8.0.rc3"`; `test_build_version_and_input` asserts `"0.8.0.rc3"`.
2. The fork's screens in rc3's shape (F8 of the facts file holds every element verbatim; mirror them):
   - `PREF_INPUT` gains, before `</PreferenceScreen>`:
     ```xml
         <MultiSelectListPreference
             android:key="input_cycle_layout_ids"
             android:title="@string/cycle_layouts"
             android:summary="@string/cycle_layouts_summary"
             app:iconSpaceReserved="false" />
     ```
   - `FILES[XML + "pref_roms.xml"]` = `base.PREF_ROMS` with a `SwitchPreference` `rom_covers_enabled`
     (title `@string/rom_covers_enabled`, summary `@string/rom_covers_enabled_summary`, default `true`) inserted
     before `</PreferenceScreen>`.
   - `FILES[XML + "pref_general.xml"]` = `base.PREF_GENERAL` with a `StoragePickerPreference` `screenshot_directory`
     (title `@string/screenshot_directory`, `app:type="directory"`, `app:permissions="read_write"`,
     `app:persistPermissions="true"`) inserted before `</PreferenceScreen>`.
   - `PREF_SYSTEM` gains a `SwitchPreference` `sync_rtc_on_resume` (default `true`, title and summary
     `@string/sync_rtc_on_resume`, `…_summary`) and a plain `Preference` `rtc_offset_minutes` (title
     `@string/emulated_clock`).
   - `PREF_VIDEO` gains an `InGameLockedSwitchPreference` `video_low_latency` (default `false`, title
     `@string/video_low_latency`, summary `…_summary`) and a non-persistent `PreferenceScreen`
     `video_freedreno_settings` (`android:persistent="false"`, title `@string/freedreno_settings`) holding three
     `EditTextPreference`s `video_freedreno_fd_dev_features`, `video_freedreno_tu_debug`,
     `video_freedreno_fd_mesa_debug` (each `android:defaultValue=""`, titles `@string/freedreno_name_<…>`).
   - `FILES[PREFERENCES + "InGameLockedSwitchPreference.kt"]` = `LOCKED_SWITCH_KT`, a class in `LOCKED_LIST_KT`'s
     shape extending `SwitchPreference(context, attrs, defStyleAttr)`, because the new `video_low_latency`
     element's class is read from the tree.
   - `FILES[XML + "pref_internal_firmware_settings.xml"]` = `base.PREF_FIRMWARE` with the header row, the
     `StoragePickerPreference` `wfc_settings_dir` and the plain `Preference` `wfc_settings_reset` of F8 inserted
     before `</PreferenceScreen>`.
   - `FILES[XML + "pref_custom_firmware.xml"]` = `base.PREF_CUSTOM_FIRMWARE` with the DSi
     `BiosDirectoryPickerPreference` element replaced by
     ```xml
         <Preference
                 android:key="dsi_profiles"
                 android:title="@string/dsi_profiles"
                 app:iconSpaceReserved="false" />
     ```
   - `STRINGS_XML` gains the strings each new `@string/` names, with F8's values (`cycle_layouts`,
     `cycle_layouts_summary`, `rom_covers_enabled`, `rom_covers_enabled_summary`, `screenshot_directory`,
     `sync_rtc_on_resume`, `sync_rtc_on_resume_summary`, `emulated_clock`, `video_low_latency`,
     `video_low_latency_summary`, `freedreno_settings`, `freedreno_name_fd_dev_features` = "FD_DEV_FEATURES",
     `freedreno_name_tu_debug` = "TU_DEBUG", `freedreno_name_fd_mesa_debug` = "FD_MESA_DEBUG",
     `wfc_settings_title`, `wfc_settings_summary`, `wfc_settings_directory` = "WFC settings folder",
     `wfc_settings_use_internal`, `wfc_settings_reset_summary`, `dsi_profiles` = "DSi profiles").
3. `REPOSITORY_KT`: the `getDsiBiosDirectory` function (its two-line body) becomes, verbatim from F1:
   ```kotlin
       override fun getDsiBiosDirectory(): Uri? = getDsiProfile()?.directoryUri?.toUri()

       private fun migrateDsiProfileIfRequired() {
           if (preferences.contains("dsi_profiles")) return
           val directory = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
           val profile = directory?.let { DSiProfile(UUID.randomUUID().toString(), context.getString(me.magnum.melonds.R.string.dsi_profile_initial), it) }
           writeDsiProfileSettings(DSiProfileSettings(listOfNotNull(profile), profile?.id))
       }

       override fun getDsiProfileSettings(): DSiProfileSettings {
           val value = preferences.getString("dsi_profiles", null) ?: return DSiProfileSettings()
           return runCatching { json.decodeFromString<DSiProfileSettings>(value) }.getOrDefault(DSiProfileSettings())
       }

       private fun writeDsiProfileSettings(settings: DSiProfileSettings) {
           preferences.edit { putString("dsi_profiles", json.encodeToString(DSiProfileSettings.serializer(), settings)) }
       }
   ```
   and, beside `useCustomBios`, the three reads of F5 (`lowLatencyEnabled = preferences.getBoolean("video_low_latency", false)`,
   `rtcOffsetMinutes = preferences.getInt("rtc_offset_minutes", 0).coerceIn(-1440, 1440)`,
   `wfcSettingsPath = preferences.getString("wfc_settings_file", null)`) inside a function, plus
   `preferences.getBoolean("sync_rtc_on_resume", true)`, `preferences.getBoolean("rom_covers_enabled", true)`,
   `preferences.getStringSet("screenshot_directory", null)?.firstOrNull()?.toUri()` and
   `preferences.getStringSet("input_cycle_layout_ids", null)?.mapNotNull { runCatching { UUID.fromString(it) }.getOrNull() }?.toSet()`,
   each in its own small function.
4. `RA_PROFILE_KT`: `readProfile`'s two `getLong` lines become `readScore(SCORE_KEY)` / `readScore(SOFTCORE_SCORE_KEY)`
   and the file gains `readScore` as F4 quotes it (Task 2's `SCORE_KT` has the exact text).
5. `FILES[FRAGMENTS + "CustomFirmwarePreferencesFragment.kt"]` = `base.fragment("CustomFirmwarePreferencesFragment", "pref_custom_firmware", PROFILE_PICKER)`
   with
   ```python
   PROFILE_PICKER = """\
           findPreference<Preference>("dsi_profiles")!!.setOnPreferenceClickListener {
               showProfiles()
               true
           }
   """
   ```
   and the class text gaining, before `onCreatePreferences` (append it to the fragment text with `.replace("    override fun onCreatePreferences", PICKER_FIELD + "    override fun onCreatePreferences")`):
   ```python
   PICKER_FIELD = """\
       private val profilePicker = registerForActivityResult(DirectoryPickerContract(Permission.READ_WRITE)) { uri ->
           if (uri != null) {
               uriPermissionManager.persistDirectoryPermissions(uri, Permission.READ_WRITE)
               editProfileName(DSiProfile(UUID.randomUUID().toString(), "", uri.toString()))
           }
       }

   """
   ```
6. The four new marked files, each a stub with its real first marked line: `FILES[PKG + "impl/FreedrenoSettings.kt"]`
   = `"package me.magnum.melonds.impl\n\nobject FreedrenoSettings {\n    fun applyAtStartup(context: Context) {\n        val preferences = PreferenceManager.getDefaultSharedPreferences(context)\n    }\n}\n"`;
   `FILES[FRAGMENTS + "FreedrenoRestartDialog.kt"]` = `"package me.magnum.melonds.ui.settings.fragments\n\nclass FreedrenoRestartDialog : DialogFragment() {\n    fun save() {\n        val preferences = PreferenceManager.getDefaultSharedPreferences(requireContext())\n    }\n}\n"`;
   `FILES[FRAGMENTS + "FirmwarePreferencesFragment.kt"]` = `base.fragment("FirmwarePreferencesFragment", "pref_internal_firmware_settings", '        PreferenceManager.getDefaultSharedPreferences(context).edit {\n            putString("wfc_settings_file", file.toString())\n        }\n')`
   (it replaces the base entry of the same path if base holds one; check `base.FILES`);
   `FILES[FRAGMENTS + "SystemPreferencesFragment.kt"]` = `base.fragment("SystemPreferencesFragment", "pref_system", '        clockPreference.sharedPreferences?.registerOnSharedPreferenceChangeListener(sharedPreferenceChangeListener)\n')`
   (replacing base's).
7. `SCREEN_KEYS` gains `input_cycle_layout_ids`, `rom_covers_enabled`, `screenshot_directory`, `sync_rtc_on_resume`,
   `video_low_latency`, `video_freedreno_fd_dev_features`, `video_freedreno_tu_debug`, `video_freedreno_fd_mesa_debug`,
   `wfc_settings_dir`; `CODE_KEYS` gains `dsi_profiles`, `rtc_offset_minutes`, `wfc_settings_file`; `dsi_bios_dir`
   moves from `SCREEN_KEYS` (base's) to the fork's `CODE_KEYS` (it is read only by the migration now), so the fork's
   `SCREEN_KEYS` is `(base.SCREEN_KEYS - {"dsi_bios_dir"}) | {…}`; `test_screen_and_code_keys_land_in_their_files`'s
   total becomes 71.
8. The tests:

```python
def test_rc3_keys_land_with_their_types():
    scan = watermelonds.scan(tree())
    assert key(scan, "input_cycle_layout_ids") == Key(PREFS, ("input_cycle_layout_ids",), "string_set", label="Layouts for cycling")
    assert key(scan, "dsi_profiles") == Key(PREFS, ("dsi_profiles",), "string")
    assert key(scan, "dsi_bios_dir") == Key(PREFS, ("dsi_bios_dir",), "string_set")
    assert key(scan, "rtc_offset_minutes") == Key(PREFS, ("rtc_offset_minutes",), "int", "0")
    assert key(scan, "wfc_settings_file") == Key(PREFS, ("wfc_settings_file",), "string")
    assert key(scan, "screenshot_directory").type == "picker_uri" and key(scan, "wfc_settings_dir").type == "picker_uri"
    assert key(scan, "video_freedreno_tu_debug") == Key(PREFS, ("video_freedreno_tu_debug",), "string", "", label="TU_DEBUG")
    assert key(scan, "ra_profile_score") == Key(PREFS, ("ra_profile_score",), "int", "0")


def test_the_dsi_folder_is_picked_from_the_profiles_dialog_and_kept_in_the_grant_table():
    scan = watermelonds.scan(tree())
    assert scan.facts.places["bios_dsi"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker="nand.bin",
        holds=(BiosFile("bios7.bin", (0x10000,)), BiosFile("bios9.bin", (0x10000,)), BiosFile("firmware.bin", (0x20000,)), BiosFile("nand.bin")),
    )
    assert scan.where[place_item("bios_dsi")].startswith(f"{melonds.VERIFIER}:")


def test_the_dsi_pick_still_reads_in_its_screen_shape():
    files = dict(FILES)
    files[XML + "pref_custom_firmware.xml"] = base.PREF_CUSTOM_FIRMWARE
    files[FRAGMENTS + "CustomFirmwarePreferencesFragment.kt"] = base.fragment("CustomFirmwarePreferencesFragment", "pref_custom_firmware")
    scan = watermelonds.scan(tree(files))
    assert scan.facts.places["bios_dsi"].marker == "nand.bin"
    assert key(scan, "dsi_bios_dir").type == "picker_uri"


def test_a_profile_pick_without_its_launch_or_grant_is_a_scanner_problem():
    files = edit(FRAGMENTS + "CustomFirmwarePreferencesFragment.kt", "DirectoryPickerContract(", "SomeOtherContract(")
    with pytest.raises(ScanError, match=r"CustomFirmwarePreferencesFragment\.kt: no screen picks the DSi BIOS folder \(app:consoleType\), and this fragment doesn't launch its picker \(DirectoryPickerContract\)"):
        watermelonds.scan(tree(files))
    files = edit(FRAGMENTS + "CustomFirmwarePreferencesFragment.kt", "persistDirectoryPermissions(uri", "forget(uri")
    with pytest.raises(ScanError, match=r"CustomFirmwarePreferencesFragment\.kt: the DSi profile picker doesn't persist its grant"):
        watermelonds.scan(tree(files))


def test_the_sweep_is_quiet_on_rc3s_four_new_files():
    watermelonds.scan(tree())
    for path in (melonds.PKG + "impl/FreedrenoSettings.kt", FRAGMENTS + "FreedrenoRestartDialog.kt", FRAGMENTS + "FirmwarePreferencesFragment.kt", FRAGMENTS + "SystemPreferencesFragment.kt"):
        assert any(entry.path == path for entry in watermelonds.SPEC.unread), path
        assert "sharedpreferences" in FILES[path].lower(), path
```

(`melonds.PKG` is `android.PKG` through the import the sweep plan settled; `Place`, `Alternative`, `Mover`,
`BiosFile`, `place_item`, `base`, `edit` are in the file.) The existing `test_the_two_bios_folders_are_melonds`
stays and must still pass.

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/test_scan_watermelonds.py`
Expected: the scan stops on "no screen picks the DSi BIOS folder (app:consoleType)" for most tests; the sweep test
fails on the DSi-pick ScanError too, since `scan()` calls `bios()` before `sweep()`.

- [ ] **Step 3: `BiosPick` and `bios()`**

In `src/reap/scan/apps/android.py`, after `Unread`:

```python
@dataclass(frozen=True)
class BiosPick:
    """Where one console's BIOS folder is picked. On a screen: a BiosDirectoryPickerPreference with app:consoleType,
    kept in `key` as a one-element string set the repository reads. Or in code: a picker `profile` (a fragment)
    launches and whose grant it persists, kept as a JSON profile's directoryUri in `profile_key`, which the
    repository reads. A commit is read in whichever shape it has, so a reviewed release still scans while the
    Spec also names the next release's shape."""

    console: str  # as the verifier names it: DS, DSi
    place: str  # bios_ds, bios_dsi
    key: str  # the screen shape's key
    profile: str | None = None  # the code shape's fragment
    profile_key: str | None = None  # the code shape's key

    def __post_init__(self) -> None:
        if (self.profile is None) != (self.profile_key is None):
            raise ValueError(f"{self.place}: a profile pick names its fragment and its key, or neither")
```

`Spec.bios_places: tuple[BiosPick, ...]`, with its comment updated. In `bios()`, the two loops over
`spec.bios_places` become one loop over `pick in spec.bios_places`, after the verifier tables and `pickers` are read:

```python
        if pick.console.lower() in pickers:  # the screen shape
            find(repository, f'preferences.getStringSet("{pick.key}", null)', REPOSITORY, f"the {pick.console} BIOS folder's getter")
        elif pick.profile is not None:  # the code shape: a profile's folder
            find(repository, f'preferences.getString("{pick.profile_key}", null)', REPOSITORY, f"the {pick.console} profiles' getter")
            fragment = read(pick.profile).splitlines()
            if not any("DirectoryPickerContract(" in line for line in fragment):
                raise ScanError(f"{pick.profile}: no screen picks the {pick.console} BIOS folder (app:consoleType), and this fragment doesn't launch its picker (DirectoryPickerContract)")
            if not any("persistDirectoryPermissions(uri" in line for line in fragment):
                raise ScanError(f"{pick.profile}: the {pick.console} profile picker doesn't persist its grant")
        else:
            raise ScanError(f"{SCREEN_DIRS[-1]}: no screen picks the {pick.console} BIOS folder (app:consoleType)")
        elsewhere = …  # unchanged from here: the Place with at none, picker kept grant, the marker, holds
```

The `consoles` list and the `set(tables) != set(consoles)` check use `pick.console`. The function's docstring
says the two shapes.

- [ ] **Step 4: The two `Spec`s**

`melonds.py`: `bios_places=(BiosPick("DS", "bios_ds", "bios_dir"), BiosPick("DSi", "bios_dsi", "dsi_bios_dir"))`;
import `BiosPick` from `android`.

`watermelonds.py`: `CUSTOM_FIRMWARE_FRAGMENT = PKG + "ui/settings/fragments/CustomFirmwarePreferencesFragment.kt"`;
`bios_places=(BiosPick("DS", "bios_ds", "bios_dir"), BiosPick("DSi", "bios_dsi", "dsi_bios_dir", profile=CUSTOM_FIRMWARE_FRAGMENT, profile_key="dsi_profiles"))`
with the comment "rc2 picks the DSi folder on the screen; rc3 from the DSi-profiles dialog, kept in the
`dsi_profiles` JSON"; the `unread` tuple gains, in path order with the others:

```python
        Unread(PKG + "impl/FreedrenoSettings.kt", "reads the three video_freedreno keys, which pref_video declares, by computed names through preferences.all, at startup"),
        Unread(PKG + "ui/settings/fragments/FirmwarePreferencesFragment.kt", "a screen fragment: it writes wfc_settings_file, a key the repository reads, after the WFC folder pick, and removes it on reset"),
        Unread(PKG + "ui/settings/fragments/FreedrenoRestartDialog.kt", "writes the video_freedreno key its arguments carry, which pref_video declares"),
        Unread(PKG + "ui/settings/fragments/SystemPreferencesFragment.kt", "a screen fragment: it reads and writes rtc_offset_minutes, a key the repository reads, through its element's key, and reads ra_hardcore_enabled, a key another screen declares"),
```

and `InputPreferencesFragment.kt`'s reason becomes
`"a screen fragment: it writes input_cycle_layout_ids, a key its screen declares, through the element, and reads by keys its screens declare"`.
`beyond` gains `"wfcsettings.bin in the picked WFC folder, which the app creates and reads itself"` and the
module docstring names it (the `beyond` confirm rule); the docstring also says the DSi folder is picked from the
profiles dialog at rc3 and kept in the `dsi_profiles` JSON and the grant table.

- [ ] **Step 5: Run the tests**

Run: `uv run pytest -q tests/test_scan_android.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py tests/test_scan_apps.py`
Expected: all pass; the fork's total 71 keys in 9 places.

- [ ] **Step 6: Docs**

`docs/topics/scanning.md`, the Places cases, after the melonDS bullet that ends "and nothing but file sizes tells
the DS folder from it;":

```
- WatermelonDS picks its DSi BIOS folder from a DSi-profiles dialog: the picked folder is kept in the grant table
  and as a profile's `directoryUri` inside the `dsi_profiles` JSON string, so the place is the same as melonDS's
  (`kept: grant`, marked by `nand.bin`) and the pick is set in the app;
```

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py` → pass.

- [ ] **Step 7: Offline runs on three trees**

`offline.py` over melonDS `2.0.1`: `60 keys in 7 places; byte-identical`. Over WatermelonDS `0.8.0.rc2`:
`129 keys in 9 places; byte-identical` (the screen shape; the unread paths rc2 lacks are ignored). Over WatermelonDS
`0.8.0.rc3`: `141 keys in 9 places`, no ScanError, and its keys minus the stored scan's: New 12 (the nine screen
keys and `dsi_profiles`, `rtc_offset_minutes`, `wfc_settings_file`), Changed 2 (`dsi_bios_dir`: `picker_uri` with
a label → `string_set` without; `system_app_log_file_enabled`'s label), Gone 0. A ScanError naming a file is a
finding: report it, don't add it blindly.

- [ ] **Step 8: Task file, whole suite, commit**

Write `tasks/2026-10-17-watermelonds-rc3-task-3-rc3-spec.md` with Step 7's lines. Run both suites: Task 2's
count + 5 passed (756), 1 skipped.

```bash
git add src/reap/scan/apps/android.py src/reap/scan/apps/melonds.py src/reap/scan/apps/watermelonds.py tests/melonds_tree.py tests/test_scan_melonds.py tests/test_scan_watermelonds.py docs/topics/scanning.md tasks/2026-10-17-watermelonds-rc3-task-3-rc3-spec.md
git commit -m "feat: a BIOS pick in two shapes; WatermelonDS's Spec reads 0.8.0.rc3: the DSi profiles, the four new files, the new keys"
```

(Drop from the `git add` any file the task didn't change.)

---

### Task 4: Scan and accept rc3; the docs say so

**Files:**
- Modify (generated by `accept`): `src/reap/data/apps/watermelonds.scan.json`, `watermelonds.yaml`
- Modify: `docs/topics/scanning.md` ("Starting facts", the WatermelonDS row), `docs/spec.md` (feature 13's Status
  line names the apps' scans; nothing else)
- Create: `tasks/2026-10-17-watermelonds-rc3-task-4-accept.md`

- [ ] **Step 1: Scan and accept (network)**

Run: `uv run python -m reap.scan apps scan watermelonds`
Expected: `watermelonds 0.8.0.rc3 (9bd6a0d) against the stored scan (0.8.0.rc2)` with `New (12):` naming the
twelve keys above with their files and lines, `Changed (3):` `dsi_bios_dir`, `system_app_log_file_enabled` and
`version: "0.8.0.rc2" -> "0.8.0.rc3"`, the line the compare prints for every new release (scanning.md's compare
list: "the build, version or input Changed"), nothing Gone, nothing Broken (the mapping uses no keys). Then
`uv run python -m reap.scan apps accept watermelonds`: `accepted 0.8.0.rc3 (9bd6a0d): 141 keys in 9 places`. Then
`… scan watermelonds --reviewed`: reproduces; `… scan watermelonds`: No change. If the pack's pick has moved past
rc3, record what you got and stop (one round of understanding, then report).

- [ ] **Step 2: The other four**

`uv run python -m reap.scan apps scan <app> --reviewed` for `melonds`, `retroarch`, `esde`, `ppsspp`: each reproduces.

- [ ] **Step 3: Docs**

`docs/topics/scanning.md`, "Starting facts", the WatermelonDS row: "Scanned 2026-10-16" takes the accept's date
(`date +%F`; the accept ran 2026-10-18); its notes clause "the DSi BIOS folders are each picked in Android's
folder picker, kept in the grant table and in a key" stays true for DS; add "the DSi folder from the DSi-profiles
dialog, kept in the grant table and a JSON profile string". "Release rules", the GitHub-release row: `0.8.0.rc2`
becomes `0.8.0.rc3`. `docs/spec.md`'s Status paragraph: no change unless it names a release.

Run: `uv run pytest -q tests/test_docs_terms.py tests/test_architecture.py`.

- [ ] **Step 4: Task file, whole suite, commit**

Write `tasks/2026-10-17-watermelonds-rc3-task-4-accept.md` with every command's output line. Run both suites:
Task 3's count (756), 1 skipped.

```bash
git add src/reap/data/apps/watermelonds.scan.json src/reap/data/apps/watermelonds.yaml docs/topics/scanning.md tasks/2026-10-17-watermelonds-rc3-task-4-accept.md
git commit -m "feat: WatermelonDS's stored scan at 0.8.0.rc3: the string set, the DSi profiles, the new keys"
```

## After the run

- Copy the uncommitted `tasks/` and `plans/` files to the main checkout; ask the user before removing the worktree.
  Merging needs the user's word.
- The fork's `Spec` keeps the DSi pick's screen shape after the accept: it is the readers' rule for the next
  reshape (`BiosPick` always reads the screen shape first, and `key` is required), so nothing is dropped.
- Next: plan 3, the nightly run.
- Parked, unchanged: the `compare.py` report indent; the DI-wiring pin; a DataStore marker; the sweep run's deferred
  minors.

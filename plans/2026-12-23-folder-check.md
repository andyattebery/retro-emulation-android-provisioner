# Folder Check Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `plan` keeps listing a folder to pick until the app holds it, names a wrong one, and lets you say no with `none`.

**Architecture:** three small changes to the settings step. `Instruction.repeats` (from system files) is set for every pick reap can
read back. A new setting type, `folder`, takes `none`. The wrong folder's name is a field of its own on `Instruction`.

**Tech Stack:** Python 3.11+, pytest, uv. No new dependency.

**Spec:** `plans/2026-12-22-folder-check-design.md`, approved 2026-12-23. Line numbers are `main` at `8a4bd33`.

**Tried:** the whole change was run on a throwaway copy of `main`. It did what the design says in every case below; that code isn't kept.

## Global Constraints

- Update `docs/` in the task that changes the behaviour, spec first. Docs hold current facts only.
- The settings code names no app.
- Never run `adb` against a device. Commit messages are one subject line.
- Suite on both Pythons, at the same time: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- **Existing tests:** Task 2 changes what about 60 existing cases expect. A changed expectation may only gain a pick nobody made,
  `repeats=True`, or (Task 3) the brackets. Anything else is a fault in the change, not in the test. Where a test is about something
  else and needs "nothing to do", give its config `settings: {folders: {roms: none}}`.

## Review Focus

1. The folder on the device differs only in case (`roms/PS2`): it counts as picked. Task 2.
2. `folders.roms: none` with a system file that goes beside the games (Neo Geo): nothing names a folder called `none`. Task 1.
3. `none` after reap already wrote RetroArch's folder key: the key stays as it is. Task 1.
4. The app holds `ROMs` and not the system's folder: still asked, with `(it has ROMs)`. Task 3.
5. `--move-files` compares a pick's recorded text: the brackets aren't part of it. Task 3.

---

### Task 1: `none` for a folder

**Files:** Modify `src/reap/data/settings.json`, `src/reap/appdata/settings.py:13,48-68`, `src/reap/appdata/mapping.py:697`,
`src/reap/settings/wanted.py:96,120-134`, `src/reap/settings/moving.py:172-190`, `src/reap/settings/scoped.py:57-65`,
`src/reap/settings/step.py:266-272,322-326`, `docs/spec.md` (feature 12), `docs/topics/settings.md` (Folders, the settings table),
`docs/topics/configuration.md`. Test: `tests/test_settings_step.py`, `tests/test_appdata.py`.

**Interfaces — Produces:** `wanted.your_folder(storage: str, value: Any) -> str | None`: the absolute path, or None for `none`.

- [ ] **Step 1: Write the failing tests**

```python
NO_FOLDERS = "settings: {folders: {roms: none, saves: none, states: none}}\n"

def test_none_leaves_a_folder_where_the_app_keeps_it(nova, tmp_path):  # nova: RetroArch, SNES
    b = bench(tmp_path, nova.dev, [planned(tmp_path, "retroarch", RETROARCH)], config=SNES + NO_FOLDERS)
    plan = b.step.plan(b.run, b.earlier)
    assert not [line for line in plan.lines if "savefile_directory" in line or "savestate_directory" in line]

def test_none_asks_for_no_pick(tmp_path):
    b = armsx2_bench(tmp_path, config="systems: {sony_playstation_2: {enabled: true}}\n" + NO_FOLDERS)
    assert not [line for line in b.step.plan(b.run, b.earlier).lines if line.startswith("  pick ")]

def test_none_is_never_a_folders_name(tmp_path):
    # RetroArch with snk_neo_geo enabled, BIOS/snk_neo_geo/neogeo.zip supplied, NO_FOLDERS: plan, then apply
    assert not any("/none" in text for text in [*plan.lines, *plan.notes, *dev.commands])

def test_only_a_folder_that_can_stay_put_takes_none():
    settings = load_settings()
    assert settings["folders.saves"].check("none") is None
    assert settings["folders.system_files"].check("none") == "expected a path on the device, not none"
```

`nova`, `bench` and `planned` are in `test_settings_step.py`; build the Neo Geo case from those in `test_settings_system_files_run.py`. Also:
DuckStation's by-hand lines leave out a folder set to `none`.

- [ ] **Step 2: Run them; each fails** (`none` is taken as a folder's name today).
- [ ] **Step 3: Implement.** `roms`, `saves` and `states` get type `folder` in `settings.json`; `system_files` stays `path`, which now
  refuses `none`. `mapping.py:697` treats `folder` as it treats `path`. Every reader of a `folders.*` value goes through `your_folder` and
  leaves out None: `step._reads` (so `ctx.folders` lacks the purpose), `step._work`'s `whole` and `rom_folders` (no ROM folder: `[]`),
  `moving._yours`, `moving._rom_roots`, `scoped._rom_folders` (`{}`), `wanted._by_hand`.
- [ ] **Step 4: Run both suites.** Only `test_a_setting_outside_the_vocabulary_is_refused` changes: its list of types gains `folder`.
- [ ] **Step 5: Docs, then commit:** `folders: none leaves a folder where the app keeps it`

### Task 2: A pick stays listed until it's there

**Files:** Modify `src/reap/settings/places.py:195-198,235-238,449`, `docs/spec.md` (feature 14), `docs/topics/writing.md` ("Moving a place to
your folder", "What reap records"), `docs/topics/devices.md` (checks 21 and 41 say a pick is listed once). Test: `tests/test_armsx2_plan.py`,
`tests/test_settings_dolphin.py`.

- [ ] **Step 1: Write the failing tests**

```python
PS2 = "systems: {sony_playstation_2: {enabled: true}}\n"

@pytest.mark.parametrize("picked, listed", [((), 1), (("ROMs/psx",), 1), (("ROMs/ps2",), 0), (("roms/PS2",), 0)])
def test_a_pick_is_listed_until_the_app_holds_it(tmp_path, picked, listed):
    b = armsx2_bench(tmp_path, config=PS2)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    if picked:
        holding(b, *picked)
    plan = b.step.plan(b.run, b.earlier)
    assert len([line for line in plan.lines if line.startswith("  pick ")]) == listed
    assert plan.changes == bool(listed)
```

In `test_settings_dolphin.py`, the same with the pick in `Dolphin.ini`'s `ISOPath0`, for no entry, `ROMs/gc` and `roms/GC`.

- [ ] **Step 2: Run them; the first two cases fail** (the second plan is empty today), and so do those that differ in case.
- [ ] **Step 3: Implement.** `_by`'s picker instruction gets `repeats=mover.kept in ("grant", "key")`. `_grant` and the list-key branch of `_read`
  compare folders with `casefold()` and still return the folder you set, so `move` sees it as in place.
- [ ] **Step 4: Update the existing expectations** by the rule in Global Constraints, then run both suites. They are in
  `test_settings_step.py`, `test_settings_system_files.py`, `test_settings_system_files_run.py`, `test_settings_places.py`,
  `test_settings_dolphin.py`, `test_armsx2_plan.py`, `test_obtainium_commands.py` and `test_plan_apply_commands.py`.
- [ ] **Step 5: Docs, then commit:** `a folder to pick stays listed until the app holds it`

### Task 3: Name the wrong folder

**Files:** Modify `src/reap/settings/wanted.py:69-76`, `src/reap/settings/places.py`, `src/reap/settings/moving.py:89-126`,
`src/reap/settings/step.py:184-185,266-287`, `docs/topics/writing.md`. Test: `tests/test_armsx2_plan.py`, `tests/test_settings_step.py`.

**Interfaces — Produces:** `Instruction.has: str | None = None`, printed by `_lines` as ` (it has <has>)` after the text;
`places.holds_instead(ctx: AppContext, name: str, known: set[str], asked: set[str]) -> list[str]`: the folders the app holds for the place, by
grant or list key, that are in `known` and not in `asked`, compared with `casefold()`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("picked, says", [
    (("ROMs/psx",), " (it has ROMs/psx)"), (("ROMs",), " (it has ROMs)"), (("Emulators/ARMSX2",), ""), ((), ""),
])
def test_a_wrong_folder_is_named(tmp_path, picked, says):
    b = armsx2_bench(tmp_path, config=PS2)
    if picked:
        holding(b, *picked)
    (line,) = [line for line in b.step.plan(b.run, b.earlier).lines if line.startswith("  pick ")]
    assert line.endswith(f"pick {STORAGE}/ROMs/ps2 as armsx2's roms folder{says}")

def test_the_brackets_are_not_in_what_is_recorded(tmp_path):
    b = armsx2_bench(tmp_path, config=PS2)
    holding(b, "ROMs/psx")
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert "(it has" not in "".join(b.run.state.listed("armsx2").values())
```

Also: WatermelonDS holding `Save Files` isn't told so in its ROM pick.

- [ ] **Step 2: Run them; the first two cases fail.**
- [ ] **Step 3: Implement.** `known` is your ROM folder and each system's folder in it (`apps.folders()`), built in `step._work` with each one's name
  relative to `device.storage`, and passed to `_moves`. Only a `roms` pick that repeats gets `has`; several are joined with `join_and`.
- [ ] **Step 4: Run both suites.** Existing cases where the app holds `ROMs` gain `(it has ROMs)`.
- [ ] **Step 5: Docs, then commit:** `a wrong ROM folder is named in the pick that's still to make`

## After the tasks

- `tasks/backlog.md`: the "folder check" line leaves. The RP5 run's plan makes its picks before the second `plan`.
- If checks 28 and 40 show that picking `ROMs` is enough, `asked` accepts it too. Not before.

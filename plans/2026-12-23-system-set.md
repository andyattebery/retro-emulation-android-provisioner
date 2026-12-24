# System set implementation plan

> For agentic workers: use superpowers:executing-plans to work through this task by task. Steps use checkboxes.

**Goal:** on an RP5 (and any 865 or 8 Gen 2 device) with no config, the 41 systems up to the sixth generation are enabled, and `plan`
installs their eight emulators and Obtainium, none of the newer emulators.

**Architecture:** a new built-in file names sets of systems. A new config key, `system_set`, merged through the seven tiers, picks one.
`resolve` puts the picked set in as a layer between the built-in tiers and yours, so its systems show their own source.

**Spec:** `plans/2026-12-23-system-set-design.md`.

## Global constraints

- Python 3.11 and 3.13. Docs before code: `docs/spec.md`, then the topic docs. `docs/` holds current facts only.
- The set is `up-to-sixth-gen`: the 49 systems less `microsoft_xbox_360`, `nintendo_3ds`, `nintendo_switch`, `nintendo_wiiu`,
  `nintendo_wii`, `pico_8`, `sony_playstation_3`, `sony_playstation_vita`. 41 systems.
- The profiles are named `snapdragon-865` and `snapdragon-8-gen-2`, the display design's names, so its plan 4 adds to them.
- No format number is bumped. No expected-output tests, none that restate the data. No device command.
- Commits: a subject line only.

## Review focus

1. A config that names a few systems on an 865 or 8 Gen 2 device now gets the whole set too. The docs must say
   `system_set: none`. (Task 1; test in Task 2: `none` turns the built-in pick off.)
2. `systems.X.enabled: false` at your top level while a higher tier of yours picks the set: the line must win. (Task 2)
3. A misspelt set name, `None`, an empty value or a list: a clear error at any level, not a traceback. (Task 2)
4. A chip in no family: nothing turned on, as today. (Task 2)
5. `reap doctor` with no config says "nothing enabled", which is no longer true. (Task 3)

## Pre-flight, 2026-12-24

A subagent carried out Tasks 2 and 3 on a scratch copy: 1952 passed, 1 skipped on both Pythons. Nine of its ten findings are worked into the
tasks. The tenth is the user's: `plan` doesn't name the set, so someone whose config names one system on an RP5 sees nine apps and 24 cores with
no word on why. It suggests one note naming the set and `system_set: none`.

## Task 1: the docs

**Files:** `docs/spec.md`, `docs/topics/configuration.md`, `docs/topics/defaults.md`, `docs/topics/cli.md`, `docs/architecture.md`.

- [ ] `spec.md`: Terms gains **System set** ("a named list of systems that ship with reap, such as `up-to-sixth-gen`;
  `system_set` picks one"), and **Profile** loses "and none for a chipset yet". Feature 4 says: a chipset profile picks a set, so a
  device of that family needs no config; `system_set: none` and `systems.<system>.enabled` change it; the why.
- [ ] `configuration.md`: a section "System sets" after "Merging", holding the rule: `system_set` is picked by the highest tier that has
  one; the set turns its systems on above tiers 1 to 3 and below 4 to 7; so your own line for a system beats the set, whichever tier
  picked it; a set changes `enabled` alone; the three configs people write (only a few systems, the set plus or minus one, the set on an
  unlisted chip). Validation gains the name check. The key table gains `system_set`; `systems.<system>.enabled`'s default says
  "`false`, or `true` when the set has it". The worked example's tier 2 and its output follow (the Thor is an 8 Gen 2).
- [ ] `defaults.md`: `system_sets.yaml` among the sources of truth; "Systems" says which ship on where; a "System sets" section with
  the set and the eight systems it leaves out; a "Chipset profiles" table replacing "There are no built-in chipset profiles".
- [ ] A set is neither a tier nor a profile: the sentences on what `config show` labels a value with (`configuration.md`, `cli.md`,
  `spec.md`) and on what the built-in data forms (`defaults.md`) say so. `configuration.md` and `devices.md` say that a part number added to
  a family brings its built-in profile's set.
- [ ] `cli.md`: the workspace table's `config.yaml` row. `architecture.md`: the module table's `config/builtin.py`, `validate.py`,
  `resolve.py` and data rows.
- [ ] `grep -rn "no built-in chipset\|none for a chipset\|You enable the ones\|no system is enabled\|nothing enabled" docs` finds
  nothing untrue. `pytest tests/test_docs_terms.py tests/test_architecture.py` passes. Commit: `System sets: the docs`.

## Task 2: the data, the key and the layer

**Files:** create `src/reap/data/system_sets.yaml`; change `src/reap/data/defaults.yaml`, `data/profiles.yaml`, `config/builtin.py`,
`config/validate.py`, `config/user.py`, `config/resolve.py`, `commands/common.py`. Tests: `tests/fakes.py`, `test_resolve.py`,
`test_validate.py`, `test_plan_apply_commands.py`, and the three fixed below.

**Interfaces it produces:**
- `Builtin.system_sets: dict[str, list[str]]`, set name to system ids, default empty.
- `validate.NO_SET = "none"`; `validate.check_system_sets(sets, where: str, system_ids: set[str]) -> None`, which refuses a set named
  `none`, one without exactly a text `description` and a non-empty list of `systems`, an id reap doesn't have, and an id listed twice.
- `validate_layer(…, system_ids, system_sets: Iterable[str] | None = None, settings=…, apps=…)` and
  `load_user(path, system_ids, *, system_sets=None, settings=None, apps=None)`; None means any name. `system_set` is in `TOP_KEYS`.
- `resolve._set_layer(builtin, layers) -> list[Layer]`: the picked set's `Layer(3, 'system set "<name>"', {"systems": {id: {"enabled": True}}})`,
  or `[]` for `none`. A name `builtin` has no set for is a `ConfigError`. `resolve` builds the built-in layers, then yours, and joins them with this between.

- [ ] **Failing tests.** `test_resolve.py`, over a `Builtin` with a chipset profile that picks a made-up set of two systems:
  - the set's systems are on, with the source `system set "both-handhelds"`, no others are, and `system_set`'s source is the profile; an
    unlisted SoC gets none;
  - your `system_set: none` turns nothing on, and your `system_set: old` gives that set alone;
  - with your **serial** profile picking the set, your **top level**'s `nintendo_ds: {enabled: false}` still wins.

  `test_validate.py`: at the top level and in a profile, `up-to-sixth` → ``system_set: `up-to-sixth` is not a system set (did you mean
  `up-to-sixth-gen`?)``; a name nothing is close to, such as copy-library's `up-to-gamecube-ps2`, lists the names; `"None"` suggests `none`; a null and a list → `system_set: expected the name of a system set, or none`;
  `system_sets:` in a config is an unknown key that suggests `system_set`; `check_system_sets` refuses an unknown id, a repeated one and
  the name `none`.

  `test_plan_apply_commands.py`: an RP5 (SM8250) and a Thor (QCS8550), no `config.yaml`, a fake pack with every catalog app and a core
  index with every core: the apps `plan` lists as `install` (not `install core`) are the set's emulators and Obtainium, and none of `azahar`, `cemu`, `eden`,
  `vita3k`, `aps3e`, `xendroid`, `pico8`.
- [ ] Run them; they fail on the missing `system_sets` and `check_system_sets`.
- [ ] **Data and code**, as above, with the comments that describe the tiers (`profiles.yaml:1-3`, `builtin.py:1`, `resolve.py:1`). In `defaults.yaml`, `system_set: none` goes before `extra_apks`. The error texts are the tests'.
- [ ] **The fake device.** The default `ro.soc.model` in `tests/fakes.py` becomes `SM0000`, a chip in no family. With SM8550, 105 tests that
  name one or two systems would get all 41 (measured). Then: `test_facts.test_read_facts`, `test_devices_command`'s
  `…lists_facts_and_matches` (now `built-in: snapdragon-8-gen-2`) and `…shows_the_chipset_description` pass `SM8550` themselves, and
  `test_adding_a_setting`'s data folder copies `system_sets.yaml` too.
- [ ] Both suites pass. Commit: `System sets: up-to-sixth-gen, picked by the 865 and 8 Gen 2 profiles`.

## Task 3: `reap doctor`

**Files:** `src/reap/commands/doctor.py:47-52`, `tests/test_doctor.py`.

- [ ] Failing tests: with no config, `ok    config: no config.yaml (built-in defaults only)`; with `system_set: up-to-sixth-gen` and
  Wii enabled, `(1 systems enabled by name at top level, system_set up-to-sixth-gen)`.
- [ ] Change the two lines; the set is named only when your top level has the key. Both suites pass. Commit:
  `Doctor: say which set the config picks, not "nothing enabled"`.

## Task 4: the check and the records

- [ ] A script outside the repo resolves each target model with no config through `reap config show` on a `FakeDevice`: 41 systems on, each
  with the source `system set "up-to-sixth-gen"`; the eight others off; an unlisted chip has none.
- [ ] `tasks/backlog.md`, under "Waits on a named plan": display plan 4 adds to the two chipset profiles, which exist now.
- [ ] The task file; both suites; commit.

# Device nomenclature, before running impl-00

## Status: Done
Started: 2026-10-12 14:36 CDT · Updated: 2026-10-12 15:31 CDT
The approved terms are applied across the docs and plans, and every check passes. The follow-up question
about impl-00 check 1 is settled too. Nothing is committed.

## Goal

The user: "lets work on impl-00. there needs to be some nomenclature clarity. what does device even mean. there
are different concepts now, the model and specific device serial".

impl-00 writes its results into the docs using these words, so the terms get settled first. Then impl-00 runs
with the user at the devices.

## Case set: what "device" means today (read from the docs and plans, 2026-10-12 14:36)

1. **One physical handheld,** identified by `ro.serialno`:
   - `reap devices`, `-d`, `var/devices/<serial>/`, tier 7 ("that one device");
   - in the code plans: `DeviceFacts`, `DeviceRun`, `DevicePlan`, `DeviceState`, `AdbDevice`, `FakeDevice`;
   - impl-00's `$ID`.
2. **A model:**
   - `docs/topics/devices.md`: "Target devices" (line 3), "Other devices" (line 17), "To add a device" (line 24);
   - `docs/topics/defaults.md`: "Device profiles", where all four are model profiles; its family table has a
     "target devices" column (line 167), and rows "marks it as a target device" (lines 180–182);
   - impl-00: "the four target devices", "one column per device" (the columns are models), and "Mark devices
     verified".
3. **Android's codename** `ro.product.device` (`thor`): the config match key `device`
   (`docs/topics/configuration.md` line 43) and `DeviceFacts.device` (impl-01 line 854).
4. **A config `devices:` entry,** which matches by chipset, model or serial, so it can cover a whole family
   (`docs/topics/configuration.md` tiers 5–7 and the key reference; `docs/topics/cli.md` line 32).

"Target" also collides:
- "target devices", meaning the four models;
- the install "Target set", meaning the apps a device should have (`docs/topics/install.md` line 20);
- the code's `Target(device, facts)`, meaning a connected device chosen for this run (impl-01 line 2212).

## Proposal (approved: "apply it", 2026-10-12, including the optional part)

| term | means | identified by |
|---|---|---|
| device | one physical handheld you connect | its serial, `ro.serialno` |
| model | a product, such as every Retroid Pocket 5 | `ro.product.model`, narrowed by `manufacturer` and `codename` |
| codename | Android's `ro.product.device`, such as `thor` | |
| chipset family | unchanged | `ro.soc.model` |
| profile | settings plus a `match:` on a chipset, model or serial | its `name` |
| target model | a model with a built-in profile; verified once the open checks pass on one device of it | |

Consequences:
- config `devices:` becomes `profiles:`;
- the match key `device` becomes `codename`;
- `-d` names exactly one device: a serial, or a serial profile's `name`;
- a Terms section goes into `spec.md`;
- devices.md says "Target models", and defaults.md says "Model profiles";
- impl-00 records results per target model;
- impl-01 renames the field, match key and config key;
- the optional part: "target set" becomes "wanted apps", and the code's `Target` becomes `Connected`.

## Decisions

- **Keep "device" for the physical unit.**
  - *Why:* adb already uses it that way (`adb devices`, `adb -s <serial>`), and reap's CLI mirrors adb.
  - Rejected: "unit" or "handheld" for the physical thing. Either would fight adb's vocabulary in every
    command.

- **Check 1 captures everything, and test machinery is built around none of it.**
  - The user, after the fixture idea: "well you can capture everything. my point is you shouldn't build
    pointless testing infrstructure around it".
  - So: no fixtures and no consistency test, and the placeholder assertion in impl-01 Task 4 is removed.
  - The values the code reads (model strings, part numbers) go straight into impl-01 Task 4's YAML blocks, the
    code's source.
  - The rest is recorded in `devices.md` for people to read. Serials stay out of committed docs and go in the
    run's task file instead.

## Progress

- 2026-10-12 14:36 CDT: counted the case set from devices.md, configuration.md, defaults.md, cli.md, impl-00 and
  impl-01. Proposal written here and presented.
- 2026-10-12 15:22 CDT, done (pre-edit copies of `docs/` and `plans/` are in the session scratchpad, under
  `pre-nomenclature/`):
  - **Docs:**
    - `spec.md`: a Terms section; "target models"; tiers 5–7 are now "your chipset / model / serial profiles";
      feature 3 and feature 11 wording;
    - `configuration.md`: 15 edits (tiers, the `codename` match key, `profiles:` in validation, the key
      reference and the worked example, provenance labels `config.yaml profile "x" (tier)`);
    - `cli.md`: `-d` names one device (serial, adb id, or a serial profile's name);
    - `devices.md`: "Target models" and "Other models", "To support another model", the codename row,
      check 1's wording;
    - `defaults.md`: "Model profiles", "target models";
    - `install.md`: "Wanted apps" (anchor `#wanted-apps`), and a profile instead of a `devices:` entry;
    - `architecture.md`: `install/wanted.py`.
  - **impl-01** (53 edits):
    - `DeviceFacts.codename`;
    - `match_tier` (was `entry_tier`), with codename asserts added to `test_every_key_must_match`;
    - `validate.py`: `profiles` / `PROFILE_TOP_KEYS` / `_check_profiles`, and `codename` in `MATCH_KEYS` and
      the narrowing rule, with a codename case added to the narrowing test;
    - `resolve.py`: user profiles are `yours`, labelled `config.yaml profile "…" (tier)`;
    - `common.py`: `Connected` (was `Target`), and `_by_profile_name`, which refuses a non-serial profile for
      `-d`. New test `test_select_refuses_a_profile_that_can_cover_several_devices`;
    - `reap devices` prints `codename …` and `profiles   built-in: …; config.yaml: …`.
  - **impl-02:** `install/wanted.py`, `tests/test_wanted.py` and `reap.install.wanted` (19 references); Task 11
    is "The wanted apps"; the `select()` results are now called `chosen`.
  - **impl-03:** `cores/fetch.py` uses `dest` instead of a variable named `target`; the manual step's
    wording.
  - **impl-04:** the `reap.install.wanted` import; the manual step's wording.
  - **impl-00:** the Goal, the Task 1 wording (one column per target model; "Model profiles"), and Task 8
    ("Mark target models verified", `#target-models`). Task 1's recording design is left for the open
    question below.
  - **Checks:**
    - imports: 453 names, 0 problems, also at each prefix;
    - layer test: 3 of 3 at each prefix;
    - counts: 31 of 31;
    - links: 310, with the same 7 `recorded-properties` misses;
    - old-term grep: only the new "Target model(s)" and the `reap devices` command registry.
  - **Two scripted runs stopped on an assert before writing** (wrong expected counts), then were re-run with
    counts from listings. Nothing was written wrongly.
- 2026-10-12 15:31 CDT, check 1 reworked per the decision above:
  - impl-00 Task 1: Step 3's table has no serial row, and the serials go to the run's task file. Step 4 writes
    into impl-01 Task 4's `profiles.yaml` placeholders and `defaults.yaml` chipsets, plus the defaults.md chipset
    table.
  - impl-01: the prerequisite, the Task 4 text and YAML comments, and the placeholders now read "impl-00 Task 1
    writes it here". `test_profiles_have_real_match_values` became `test_one_profile_per_target_model`, without
    the placeholder assertion, so still 10 tests.
  - devices.md check 1 and defaults.md's model-profile match column now point at the data instead of
    repeating it.
  - Checks: counts 31 of 31; imports 0 problems; links 303, 0 problems (the 7 `recorded-properties` references
    are gone).

## Open / blocked

- None. The question below is settled; see Decisions.
- **The user's question, mid-task (settled):** "so what is the purpose of recording all of this from a device anyway?
  because if its going to be referenced by code, then putting it in a md file isn't the solution".
  - **Facts:**
    - impl-00 Task 1 records 11 properties per target model, serials included, in a `devices.md` table.
    - impl-01 Task 4 then hand-copies the model strings into `profiles.yaml`.
    - Code needs only the model strings and the SoC part numbers (`ro.board.platform` only if `ro.soc.model`
      is empty).
    - The Android version is context for the check results.
    - The serial, ABIs, SDK and GLES have no consumer: reap reads them live from each device every run.
  - **First proposal, withdrawn.** It used a getprop test fixture plus a test that `profiles.yaml` matches it.
    The user asked "what's the point of the fixture". Answer: little.
    - The test compares the YAML with a second copy of the same one-time read, so it only catches later edits
      to the match strings, which are rare and reviewed.
    - It can't catch a vendor changing `ro.product.model` in an update. Only a live read does that:
      `reap devices`, which impl-01 Task 11 Step 5 already runs.
  - **Current proposal** (waiting on the user):
    - impl-01 Task 4 reads the model and SoC strings from one device of each target model and writes them
      straight into the YAML.
    - impl-01 Task 11 Step 5 verifies them live.
    - impl-00 keeps checks 2–8 only; they're decisions, recorded in `devices.md`. It must run before impl-03
      and impl-04, not before impl-01.
    - The "Recorded properties" plan is dropped, and `defaults.md` points at `profiles.yaml`.

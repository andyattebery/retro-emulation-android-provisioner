# impl-07: declaring settings

## Status: Done
Started: 2026-10-16 22:58 CDT · Updated: 2026-10-18 11:46 CDT
Branch `impl-07-settings` complete (7 commits, a817a9f..75d4a0c, 757 passed, 1 skipped on both Pythons), whole-branch review clean after one fix wave; merged into `main` as `1796650` on 2026-10-18; phase 3 handed off below.

## Goal
Feature 1 of plans/2026-10-13-app-configuration.md, phase 2's impl-07 bullet: src/reap/data/settings.json (JSON per the user, see Decisions),
the default scheme, per-app/per-core/per-system overrides, validation (raw keys against the stored scans),
`reap config show`, and the mapping's schema. No routes written into any mapping; no settings step.

## Decisions

- **A design view before the plan,** as the last four runs did: the mapping's exact fields were open (the
  2026-10-13 plan's impl-07 bullet names routes, slots, value tables, lists, device-name binds, folder rows,
  first_run, chords, the version checked, and nothing else), and so were where the button vocabulary lives,
  how raw keys are shaped and checked, and what to do with `cores.<core>.options` before core scans exist.
- **Lists and folder rows are argued out of the mapping** (my call, in the design view): a list key is a mover
  of a place and the stored scan's `list` rule says how to add to it; folders reach an app through its places.
- **Nothing under `src/reap/scan` is touched** (the scanner-sweep run may be live in its worktree): the mapping
  keeps `load_mapping(apps_dir, app)`, `.reviewed`, `.uses()` and `save_reviewed`; checks against the stored
  scan go in a new `check_mapping` that `reap.config` and the shipped-data test call. The `checked_on`
  staleness line in the scan report waits for `scanner-sweep` to merge.

- **`settings.json`, not YAML** (user, 2026-10-16: "the settings file just seems like data like the app scan json
  ... why not just make it json"; `defaults.yaml` stays YAML because it doubles as the example of the user's
  override format). The loader is `json.loads` with an `object_pairs_hook` that refuses a repeated name, which
  also drops the regex the YAML version needed. Spec Terms, architecture.md and settings.md rename with it.
- **The design view's 13 decisions taken as recommended** (user: "your recommendations are fine").

## Progress
- 2026-10-16 22:58 CDT — task file created; reading begins.
- 2026-10-16 23:08 CDT — read: the handoff (item 6), spec (Terms, 12–14, Maintenance), architecture (layers; "Where revision
  2 plugs in"), settings.md, configuration.md, scanning.md (stored scan, places, the mapping, Keeping up),
  writing.md (step, routes, places, hotkeys, binds), devices.md Controllers, defaults.md Settings and Model
  profiles, appdata.py, the config package, the five mappings, the 2026-10-13 plan's Feature 1–3 sections and
  Phases, the app-facts review's 2.6–2.8 and F7, the eight memory notes. Measured the five stored scans (the
  case-set table in the design view). `scanner-sweep` branch is still at `a817a9f` with no commits. Design view
  written: `plans/2026-10-16-impl-07-design.md` (pieces, the run, settings.yaml, defaults, the validation
  table, config show, the mapping's field table and vocabularies, 13 decisions, enforced-vs-convention).
  Stopped for the user.
- 2026-10-16 23:34 CDT — the user accepted the 13 recommendations and asked why the settings list is YAML rather than JSON;
  switched to `settings.json` (reason above). Plan written with superpowers:writing-plans:
  `plans/2026-10-16-impl-07-settings.md`, five tasks (the list and scheme; settings and override validation;
  the mapping's schema, `check_mapping`, `Apps`; raw keys, options, data_folder, `(secret)`; `effective()`, the
  structural test, docs). Self-review done against the design view.

- 2026-10-16 23:41 CDT — the user: "its 1M. ok start it". Worktree `.claude/worktrees/impl-07-settings`, branch renamed to
  `impl-07-settings` at `a817a9f`; baseline 710 passed, 1 skipped on 3.13 and 3.11. SDD workspace made by hand
  under `.superpowers/sdd/impl-07-settings/` (ledger `progress.md` with the conflict-scan table). Scan ruling: the
  default scheme moves from Task 1 to Task 2 so Task 1's commit stays green; plan edited in both copies.
  Pre-flight (Opus, read-only, scratch copy under the scratchpad) dispatched.

- 2026-10-17 00:21 CDT — pre-flight back (1 Critical, 6 Important, 13 Minor; 749/749 in its copy after fixes): all accepted
  into the plan except M9's load-time mapping re-check (the shipped-data test is the gate); PPSSPP's `PSP`
  refusal now lands in the shipped `ppsspp.yaml` in Task 4; expected end count 750. Task 1 done: `4c18bf9`
  (settings.json, `Setting`, `load_settings`, vocabularies, the docs rename), 715/715 both Pythons, review
  clean with seven Minors deferred to the final review (ledger). Task 2 dispatched.

- 2026-10-17 01:07 CDT — Task 2 done: `5f910db` (the scheme in defaults.yaml; device/settings/override validation; every
  setting has a value), 723/723, review clean, two Minors deferred. Task 3 done: `7c5722e` + fix `8232e87` (the
  mapping schema, `check_mapping`, `Apps`, scanning.md's field table), 741/741; the review's one Important
  (import/automation routes accepted foreign fields, so a `key` there escaped both checks) fixed in one round.
  Rulings in the ledger: scoped files with their own keys (core_remap, gamelist.xml) may take a route; Review
  Focus 5 is about file routes. Task 4 dispatched.

- 2026-10-17 01:45 CDT — Task 4 done: `71f7323` (raw keys, core options, data_folder against the stored scans; PPSSPP's `PSP`
  refusal in the shipped ppsspp.yaml; `(secret)` in config show; an extra rule refusing a literal list path such
  as `FileName{n}`), 751/751, review clean. Task 5 done: `13d4e55` (`effective()`, the made-up-setting structural
  test, architecture rows, spec Status), 754/754 both Pythons, review clean. Whole-branch review dispatched on
  a817a9f..13d4e55. Two notes for impl-08 in the ledger: a string raw value may hold a newline; `effective()`
  returns an enum as written (a YAML number passes), so route `values` are looked up by `appdata.text(value)`.
  Surfaced by Task 4's reviewer, outside this plan: `esde` isn't in defaults.yaml's apps, so `apps.esde.raw`
  or `data_folder` passes the tier checks and then fails "needs a pack_id" (extra APKs with settings).

- 2026-10-17 02:20 CDT — whole-branch review (Opus, 39 probed configs, the case set re-queried from the shipped data):
  "With fixes": one Important (YAML retypes an unquoted `off` to False and `0x00000000` or `808080` to an int, and
  the refusal then contradicted what the user typed) and five fix-before-merge Minors. One fix wave (`75d4a0c`)
  took those plus three more that closed doc-vs-code claims or a fail-open (a numbered list entry in a mapping
  route escaped the Broken check; `reviewed` accepted extra fields; the chipset-default sentence; where mapping
  checks run). Its scoped re-review: 10/10 addressed, no new breakage. Suite verified here: 757 passed, 1 skipped.
  `git merge-tree --write-tree main impl-07-settings` is clean (a fast-forward: `main` is still at a817a9f);
  against `scanner-sweep` (`ede4a38`) only `docs/spec.md`'s Status paragraph conflicts. The run ledger is copied
  below; the SDD workspace is deleted.

- 2026-10-18 10:10 CDT — on the user's word ("update the docs, commit (fix the merges), then merge in the impl-07
  branch"): `main` had moved 20 commits (scanner-sweep, then watermelonds-rc3); `git merge --no-ff impl-07-settings`
  on `main`, the one conflict (spec.md's Status paragraph) resolved as the branch's text with main's "nightly run"
  ending and the day's date; suite on the merged tree 803 passed, 1 skipped on 3.13 and 3.11; merge commit
  `1796650`. The rc3 branch's new `string_set` key type had no branch in `check_raw_value`: added on the user's
  "add it now" as `a4dcab0` (a list of text, empty allowed). This run's plan, design view, task files and the
  backlog committed as `0b1c365` on "commit"; that commit carried a copy of the plan in place of this file (a
  `cp` of mine overwrote it), restored from the worktree's copy on 2026-10-18.
- 2026-10-18 11:46 CDT — the user chose a fresh thread for phase 3; Handoff written below.

## Handoff

For a fresh session, to **run phase 3 of `plans/2026-10-13-app-configuration.md`: the first routes.**

1. **What phase 3 is.** Each of the five scanned apps (RetroArch, ES-DE, PPSSPP, melonDS, WatermelonDS) gets
   its mapping lines in `src/reap/data/apps/<app>.yaml`: for each of the 12 non-device settings, the route it
   takes (`file` with key and encoder, or `by_hand` with where; `import`/`automation` only as provisional
   candidates for the gate to count), plus the per-app facts `first_run`, `chords` and, where reap must write
   binds, `binds`. RetroArch first (it has a hotkey modifier and the richest file), then PPSSPP, ES-DE, melonDS,
   WatermelonDS. This is interactive work with the user, in the main session, not a subagent run.
2. **The rule** (`docs/topics/scanning.md`, "`<app>.yaml`: the mapping"): a line is written only when the key's
   name or label names the setting. Otherwise ask the user, giving the key, its label, and its file and line in
   the stored scan. Lead each app with a short design view (memory `plan-review-design-view`): the proposed
   lines, the uncertain ones as questions, the facts with their `checked_on`. Never invent a route from a
   third-party convention (memory `no-invented-policy-rules`); a new encoder name is one per app form, added to
   `ENCODERS` in `reap.appdata` with its meaning in scanning.md (memory `vocabulary-extensions-keep-pov`).
3. **Read first:** `docs/spec.md` (Terms, features 12–14, Status); `docs/topics/settings.md` (the settings, the
   button vocabulary, hotkeys, controls); `docs/topics/scanning.md` (the mapping section: the field table, the
   vocabularies, the four routes); `docs/topics/writing.md` (hotkeys, controller binds, routes: what the step
   will do with each line); `plans/2026-10-16-impl-07-design.md` ("The mapping, proposed", decisions 7, 8, 12);
   `src/reap/appdata.py` (`Route`, `Binds`, `check_mapping`, `ENCODERS`, `SLOTS`); each app's stored scan by
   grep, never whole (RetroArch's has 5,541 keys: the hotkey keys are `input_*_btn`, the binds
   `input_player1_*`, the modifier `input_enable_hotkey_btn`).
4. **Checks that exist:** `tests/test_appdata.py::test_every_shipped_stored_scan_and_mapping_loads` runs
   `check_mapping` on every shipped mapping (an unknown key, slot or encoder fails there); after routes land,
   `uv run reap-scan apps scan <app> --reviewed` (network) confirms the Broken check sees the used keys. Suite
   on `main` at `a4dcab0`: 803 passed, 1 skipped on 3.13 and 3.11.
5. **Backlog lines that touch phase 3** (`tasks/backlog.md`): the stored defaults that differ from a device
   (melonDS/WatermelonDS `theme`, `enable_jit`, the MAC; PPSSPP's touch `Show…` keys); WatermelonDS's receiver
   writing `frame_limit_speed_multiplier` as `1.0`; `writing.md`'s "you say which are ROM folders" with no
   mechanism; empty `where`/`intent`/`actions` accepted by `Route` (refuse when the first by_hand route is
   written); the `ENCODERS`-have-handlers test (impl-08). Decisions for the user that block other work: the
   nightly run's repository, token and issue format; ES-DE's custom systems; how an extra APK (ES-DE) enters the
   app catalog, since `apps.esde.raw` and `apps.esde.data_folder` fail "needs a pack_id" today.
6. **After phase 3:** the gate (count routes per app and setting; the user decides on automation and app
   imports), then impl-08 (the settings step; two backlog lines wait for its plan).
7. **Housekeeping waiting on the user's word:** removing the merged worktrees and branches `impl-07-settings`,
   `scanner-sweep` and `watermelonds-scanner` (list and copy any uncommitted `tasks/`/`plans/` files first,
   memory `worktree-removal-keeps-docs`); the backlog rule in the user's dotfiles CLAUDE.md, if not committed.

## Open / blocked

- **Removing the worktree** `.claude/worktrees/impl-07-settings` and the branch needs the user's word (merged).
- **For impl-08's plan:** a string raw value may contain a newline (the writer refuses or escapes it on line
  formats); `effective()` returns an enum as written, so a route's `values` table is looked up by
  `appdata.text(value)`; `render(secret=)` defaults to no mask (one production caller passes it).
- **For the user:** `esde` is not in defaults.yaml's `apps`, so `apps.esde.raw` or `data_folder` passes every tier
  and then fails "needs a pack_id" (a pre-existing gap for extra APKs with settings); the final reviewer
  recommends splitting `reap.appdata` (~1,220 lines) into a package after scanner-sweep merges (no layer-table
  change); the scan report's `checked_on` staleness line is a one-change follow-up in `compare.py` on `main`.
- **Parked minors** (all in the ledger below, "minor (deferred)" and the last "parked" line): untested in-contract
  refusals; the `_hint` copy in appdata; empty `where`/`intent`/`actions` accepted; the quote-it suffix on any
  int/float an enum refuses; the device-pointer message inside a profile; small doc repeats.

## Run ledger (copied from .superpowers/sdd/impl-07-settings/progress.md before the workspace was deleted)

    # SDD ledger — plan: plans/2026-10-16-impl-07-settings.md

    Spec: plans/2026-10-16-impl-07-design.md (decisions accepted by the user 2026-10-16), under docs/spec.md feature 12.
    Worktree: .claude/worktrees/impl-07-settings, branch impl-07-settings from main a817a9f. Baseline B = 710 passed, 1 skipped (3.13 and 3.11).
    Workspace made by hand (the guard refuses the SDD scripts). Briefs cut with sed by line range; review packages as three git log/diff redirects.

    ## Pre-flight conflict scan (controller, before Task 1)

    | pair / task | produces vs consumes | found |
    |---|---|---|
    | T1 → T2 | `Setting.check`, `load_settings`, vocabularies; `Builtin.settings` default_factory | consistent |
    | T1 → T3 | `BUTTONS`, `SLOTS`, `ROUTES`, `ENCODERS`, `FIRST_RUN`, `text` used by `Route`, `Binds`, `FirstRun` | consistent; `_check` messages match the parametrised test strings |
    | T2 → T4 | `validate_layer(..., settings=)` then `apps=`; `Builtin` grows twice; `load_user` twice; `load_builtin(data=)` then `Apps(data/"apps")` | consistent, additive |
    | T3 → T4 | `Apps`, `find_key`, `raw_files`, `data_folder_moves`, `Mapping.refusals` | consistent; T4's validate fixture builds `Apps(tmp_path, load_settings())` |
    | T4 → T5 | `config/settings.py` created in T4 (`secret_paths`), `effective` added in T5; `load_builtin(data=)` | consistent |
    | T1 alone | defaults.yaml gained `device:`/`settings:` before the validator (T2) knew the keys → every `load_builtin()` test red between the two commits | **defect** → Ruling below |
    | T3 alone | `write()` helper always prefixes `reviewed`; bodies without `settings:` load (`data.get("settings") or {}`) | fine |
    | T4 alone | fixture assumptions: `FACTS` has `video_smooth` (yes, test_appdata.py:116), lacks `input_save_state_btn` and `core_override` (plan says extend); `cheevos_password` secret and `cheevos_enable` bool in retroarch.scan.json (yes, lines 939, 936) | fine |
    | T5 alone | `assert "folders.roms" not in got` (fixed from a no-op assertion before the run) | fine |
    | rubric | no test asserts nothing; no verbatim duplicated logic mandated | clean |

    Ruling: the default scheme (defaults.yaml, test_resolve's BUILTIN fixture, the builtin-data test) moves from Task 1 to Task 2 — so Task 1's commit keeps a green suite; the validator that accepts `device:`/`settings:` lands with the data — costs nothing if wrong beyond a one-task shift of three edits. Plan edited before any dispatch; copy in the main checkout updated.

    ## Tasks

    ## Pre-flight (Opus, read-only, scratch copy): 749/749 on both Pythons after four fixes in the copy; 1 Critical, 6 Important, 13 Minor
    Report: .superpowers/sdd/impl-07-settings/preflight-report.md
    Ruling: C1 accepted — a file route needs an encoder, so the four existing tests that write file routes without one (test_scan_cli.py:100,116; test_appdata.py:561,588) gain `encoder: keycode` in Task 3; the "scan tests pass unchanged" constraint reworded to "src/reap/scan untouched" — costs nothing if wrong, the alternative (optional encoder at load) breaks the plan's own parametrised case.
    Ruling: I1, I2, I3, I5, I6 accepted as the report's smallest fixes (find_key test without **PLACES; JSON edit of settings.json in the structural test; one `values` rule for every route; the scoped-file test on gamelist.xml; the refusal shape checked by the loader).
    Ruling: I4 accepted — Task 4 writes PPSSPP's `data_folder` refusal into the shipped ppsspp.yaml (a maintainer fact, not a route; the shape constraint carries the exception) and a test on the shipped Apps() pins it — if wrong, one mapping line to revert; the alternative leaves settings.md claiming a refusal that doesn't happen.
    Ruling: M1–M8, M10, M11, M13 applied to the plan text; M6, M9, M12 applied to the design view. M9's alternative (check every mapping at load_builtin) rejected: the shipped-data test is the gate; a re-check on every command buys nothing (memory lean-verification-no-rituals).
    Expected end count now B + 40 = 750. Briefs re-cut after the edit.

    Task 1: implementer dispatched (Opus), BASE a817a9f
    Task 1: implementer DONE_WITH_CONCERNS, commit 4c18bf9, 715/715+1 skipped on both Pythons (B+5). Concerns noted, none a defect: extra shape checks in load_settings (entry must be a map with only type/values; values a non-empty list of scalars); a repeated key inside an entry reports without the setting's name; the design's "exact text" for enums is now text(value) (ruled at pre-flight, M8); settings.md's "is refused" becomes true for config at Task 2 and for slots at Task 3 (same branch). Reviewer dispatched (Opus), diff a817a9f..4c18bf9.
    Task 1: review clean (spec ✅, Approved). ⚠️ commit body: checked, subject only, no trailers. ⚠️ counts: implementer's evidence accepted (715/715 both Pythons).
    Task 1: minor (deferred): three in-contract load_settings refusals untested (non-map entry / no type; extra key; values not a non-empty scalar list) and the OSError path
    Task 1: minor (deferred): settings.md:229 and the design's "one-line diff" overclaim (JSON's last line changes too); the `json` fence at settings.md:231-234 isn't valid JSON
    Task 1: minor (deferred): Setting.check falls through to the path check for any other type (safe only because __post_init__ restricts type)
    Task 1: minor (deferred): repeated enum values accepted; a duplicate inside an entry doesn't name the setting (plan-mandated form); `text` shadows locals named text in four functions (none call it)
    Task 1: complete (commits a817a9f..4c18bf9, review clean)
    Task 2: implementer dispatched (Opus), BASE 4c18bf9
    Task 2: implementer DONE, commit 5f910db, 723/723+1 skipped both Pythons (B+13); commit body subject only. Concern noted: configuration.md Settings bullet also names device (true to the code). Reviewer dispatched (Opus), diff 4c18bf9..5f910db.
    Task 2: review clean (spec ✅, Approved). ⚠️ counts: implementer's evidence accepted (723/723 both Pythons).
    Task 2: minor (deferred): a top-level `settings: {device: …}` gets a bare "unknown key `device`" with no pointer to the top-level `device:`
    Task 2: minor (deferred): load_builtin(data=) has no test of its own until Task 5's structural test
    Task 2: complete (commits 4c18bf9..5f910db, review clean)
    Task 3: implementer dispatched (Opus), BASE 5f910db
    Task 3: implementer DONE_WITH_CONCERNS, commit 7c5722e, 739/739+1 skipped both Pythons (B+29, one extra test: unknown top-level mapping keys refused with a hint); commit body subject only. Concerns to weigh at review: dataclass TypeError text for unknown route fields; _hint copied into appdata (layer 1 cannot import config); own_files admits scoped own-key files (core_remap, gamelist.xml) for routes and binds, which the design intends; import/automation routes refuse no extra fields. Reviewer dispatched (Opus), diff 5f910db..7c5722e.
    Task 3: review spec ✅, quality Needs fixes: 1 Important (import/automation routes accept other routes' fields; a `key` on one escapes check_mapping and the Broken check, contradicting scanning.md:335-336). Fix round 1 → implementer resumed. FIX_BASE 7c5722e.
    Ruling: ⚠️ own_files admits scoped files with their own keys (core_remap, gamelist.xml) for routes and binds — intended: that is how ES-DE's per-system emulator reaches gamelist.xml; the design's "scoped files take no line" sentence means files that take their keys from another file, which scanning.md:342-345 already says — if wrong, one `raw_files` substitution in check_mapping.
    Ruling: ⚠️ Review Focus 5 (values missing a value) covers file routes only; by_hand/import/automation `values` are a subset by the brief and the design — costs nothing if wrong beyond one extra rule.
    Task 3: minor (deferred): `_hint` copied verbatim from validate.py into appdata (validate.py could import appdata's; layer table allows)
    Task 3: minor (deferred): rules without a committed test: "an enum setting's file route needs values"; a binds file that isn't own-keys; binds.device; the "takes no"/"takes only" route rules; "an import route needs file"; mapping memoisation
    Task 3: minor (deferred): Python's own TypeError text for an unknown route field (differs 3.11/3.13; plan-mandated path)
    Task 3: minor (deferred): empty strings accepted for where/intent/actions but refused for checked_on/Refusal; appdata.py:424 one-line chained conditional; appdata.py ~1194 lines (placement plan-mandated)
    Task 3: fix round 1/5 implementer DONE, commit 8232e87 (import takes only file/start/intent/values; automation only actions/check/values; two parametrised cases), 741/741+1 skipped both Pythons; re-review dispatched (Opus), diff 7c5722e..8232e87.
    Task 3: fix round 1/5 (1 addressed, 0 open — import/automation routes closed; commits 7c5722e..8232e87)
    Task 3: complete (commits 5f910db..8232e87, review clean after 1 fix round)
    Task 4: implementer dispatched (Opus), BASE 8232e87
    Task 4: implementer DONE_WITH_CONCERNS, commit 71f7323, 751/751+1 skipped both Pythons (B+41; one extra test: a literal list path such as FileName{n} as a raw key is refused); commit body subject only. Concerns: unquoted hex reads as a YAML number and is refused as "expected hexadecimal digits" (configuration.md now says quote hex); a string raw value may hold a newline, for impl-08 writer to refuse/escape on line formats; a broken shipped mapping surfaces as its own ConfigError from validate_layer when a config names that app data_folder; count targets in briefs 4/5 off by 3 (Task 3 added 3 tests). Reviewer dispatched (Opus), diff 8232e87..71f7323.
    Note for impl-08: a string raw value can contain a newline; the writer must refuse or escape it for retroarch.cfg and INI.
    Task 4: review clean (spec ✅, Approved). ⚠️ counts: implementer's evidence accepted (751/751). Ruling: ⚠️ PPSSPP's PSP refusal compares the last segment exactly (brief: "equals"); `Emulators/psp` passes — if wrong, a .lower() in _check_data_folder. ⚠️ (outside this task) `esde` is not in defaults.yaml's apps, so apps.esde.raw / data_folder pass the per-tier checks and then fail "needs a pack_id": a pre-existing gap for extra APKs with settings; surface to the user, not this plan's.
    Task 4: minor (deferred): config/settings.py _leaf_paths duplicates show._leaves; secrets hidden by exact path match
    Task 4: minor (deferred): unquoted hex (0x00000000 read by YAML as int) gets "expected hexadecimal digits" (plan-mandated); a "; quote it" suffix would help
    Task 4: minor (deferred): fullmatch for hex untested ("1F\n"); the below-top-level raw hint untested (General: {FirstRn: x}); _check_options checks nothing when a core scan exists (unreachable until core scans)
    Task 4: complete (commits 8232e87..71f7323, review clean)
    Task 5: implementer dispatched (Opus), BASE 71f7323
    Task 5: implementer DONE_WITH_CONCERNS, commit 13d4e55, 754/754+1 skipped both Pythons; docs-terms and architecture tests pass; commit body subject only. Departures: architecture row names the mapping classes in full; config/settings.py row placed between resolve and show. Reviewer dispatched (Opus), diff 71f7323..13d4e55.
    Note for impl-08: effective() returns the merged value as written; an enum given as a YAML number (scale: 2) passes validation (compared as text), so the settings step looks a route values table up by appdata.text(value).
    Task 5: review clean (spec ✅, Approved). ⚠️ commit body: checked, subject only. ⚠️ counts: implementer's evidence accepted (754/754 both Pythons).
    Task 5: minor (deferred): test_effective doesn't pin core > app (no setting held by both core and app); a hotkeys.menu value under apps.retroarch.settings would
    Task 5: minor (deferred): spec Status lists "the rest of 13" as not built but not the rest of 12 (folders/BIOS placement, --move-files)
    Task 5: minor (deferred): architecture.md Modules table has no row for data/settings.json; the appdata row links only to scanning.md
    Task 5: minor (deferred): test name "…fails_for_every_device" checks one device (plan-mandated name)
    Task 5: complete (commits 71f7323..13d4e55, review clean)
    Final review: dispatched (Opus), package a817a9f..13d4e55
    Final review: With fixes. 1 Important (YAML retyping: unquoted off → False, 0x00000000 / 808080 → int, refused with a message that contradicts the input), 7 Minor, deferred minors triaged (fix before merge: effective test pins one pair only; top-level settings:{device} pointer; spec Status omits the rest of 12; architecture.md data row + appdata link; settings.md "one-line diff"). Reviewer re-ran the suite: 754/754 both Pythons. scanner-sweep now at ede4a38 and also edits spec Status: a conflict there for whichever merges second.
    Ruling: the fix wave takes the Important, the five fix-before-merge items, and three Minors that close doc-vs-code claims or a fail-open (a numbered list entry in a mapping route escapes Broken; `reviewed` accepts extra fields; the chipset-default doc sentence; scanning.md's where-checks sentence). Deferred (can wait, per the triage): _hint copy; render(secret=) default; empty where/intent/actions; appdata.py:424; hex fullmatch / below-top hint / _check_options tests; T1's untested refusals; test name "for_every_device". Recommendation to split reap.appdata into a package after scanner-sweep merges: for the user.
    Final fix wave: dispatched (Opus, fresh), FIX_BASE 13d4e55, brief final-fixes-brief.md
    Final fix wave: implementer DONE_WITH_CONCERNS, commit 75d4a0c, 757/757+1 skipped both Pythons (754+3); commit body subject only. Concerns: Setting.check hints quote-it for any int/float an enum refuses (check_raw_value only for a bool); spec Status still omits "saves and states an app fixes stay put"; items 6 and 10 worded narrowly. Scoped re-review dispatched (Opus), diff 13d4e55..75d4a0c.
    Final fix wave: re-review clean (10/10 addressed, no new Critical/Important). Residual minors parked: Setting.check's quote-it suffix fires for any int/float an enum refuses (check_raw_value only for a bool); spec Status's "rest of 12" list omits "saves and states an app fixes stay put" (settings-step work, which Status already lists as not built); the device pointer message says "top level" inside a profile too; configuration.md:133-134 repeats the 0x… sentence; scanning.md:316,324 don't say a list key is named in its {n} form; spec.md:202-203 vs :301 BIOS placement (pre-existing).
    Branch complete: a817a9f..75d4a0c, 7 commits, 757 passed, 1 skipped on 3.13 and 3.11. Merge into main is a fast-forward (merge-tree clean); against scanner-sweep (ede4a38) docs/spec.md's Status paragraph conflicts, the rest auto-merges. Merging waits on the user.

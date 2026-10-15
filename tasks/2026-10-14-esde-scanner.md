# ES-DE's scanner (phase 3, first of three)

## Status: Blocked
Started: 2026-10-14 18:54 CDT · Updated: 2026-10-15 08:44 CDT
The plan was run on 2026-10-14/15 (`tasks/2026-10-14-esde-scanner-run.md`): branch `esde-scanner`, 7 commits, final review clean, 532 passed on both Pythons. Waiting on the user's word to merge.

## Goal

Phase 3 of `plans/2026-10-13-app-configuration.md`: a scanner, stored scan and mapping for ES-DE, the first
of the three apps that test the places model with shapes RetroArch doesn't use (`none`, `first_run`,
`at_volume_root`, a marker). The schema's `format` is unstable until ES-DE, PPSSPP and melonDS reproduce; a
scanner that needs a shape the schema lacks changes `reap.appdata` and `scanning.md`, bumps `format`, and
re-accepts RetroArch in the same change. Mapping questions go to the user. Run mode as impl-05: a plan
written with superpowers:writing-plans, run by subagents on a branch.

## Decisions

- **The user, 2026-10-14: "do the updates"** on the design view's recommendations: A1 (the scanner reads the
  repository's docs for the picker facts; the device check fixed the encoding), the schema changes with
  `format` 2 (ES-DE's two XML formats, scope `system`, a `systems` field, `saved: false`, `by_guid`, `kept:
  grant`, `at_volume_root` removed), app key `esde`, package `org.es_de.frontend` (both devices run it),
  `UIMode_passkey` secret, no name-based `path` typing, the never-saved keys kept, `accept --reviewed` later.
- **System names follow copy-library's ES-DE layout** (`retro-emulation-library-copy/layouts/esde.json`, 49
  systems, reviewed at v3.5.0; the user: reap may later call copy-library to copy a library to a device). So
  `sega_genesis` → `genesis`, `nintendo_snes` → `snes`, `sega_naomi` → `naomi`, arcade → `arcade` (MAME
  2003-Plus) and `fbneo`. **Then (same day):** "this app could use the library copy app as a dependency to
  re-use the systems and mappings". So the table is not copied into `esde.yaml`; a later plan adds copy-library
  as a dependency and reads the layout through it (memory `library-copy-integration`). The scanner's plan
  only checks that every layout folder is an ES-DE system name.

- **Research before the plan.** ES-DE has only been described from the earlier project's data; the plan
  must name the files the scanner reads and the tokens it checks, which needs the source read once
  (planned, by a subagent, into a report; never ad hoc into reap's data).
- **`accept --reviewed`** (parked by impl-05's final review) is not built first: every stored app is at its
  newest release and `format` is declared unstable, so a scanner change re-accepts at the newest release
  anyway. Revisit when a stored app's newest release moves past its reviewed one.

## Progress

- 2026-10-14 18:54 CDT: impl-05 merged (`a8ba628`). Research subagent dispatched: ES-DE's release rule and source layout on
  GitLab, the files behind its settings keys and defaults, its data folder and first-run flow on Android,
  the ROM folder, markers, and whether its Android build files are public; plus a scripted summary of the
  earlier project's `discovered/apps/esde.json` (facts only).


- 2026-10-14 19:19 CDT: research back (ES-DE v3.5.0, `50e4b60`). The Android layer is closed: the first-run picks of the data
  and ROM folders, and where they are kept, aren't in source; the ROM folder has no key on Android (the earlier
  project's `ROMDirectory` was wrong); each system's emulator lives in `gamelists/<system>/gamelist.xml`; eight
  shapes the schema lacks. Design view written with a recommendation per decision; stopping for the user.

## Handoff

For a fresh session, to **run `plans/2026-10-14-esde-scanner.md`** (the user approved the design view on
2026-10-14: "ok, the design is fine"; they asked for a fresh thread, this one being at 39% context).

1. **Read first:** `docs/spec.md` (Terms), `docs/architecture.md`, `docs/topics/scanning.md`, then the plan's
   header, Global Constraints and Review Focus. The decisions behind it are in
   `plans/2026-10-14-esde-scanner-design.md`; the source facts in `tasks/2026-10-14-esde-research.md`; the device
   check (the Thor's grant table, the Nova's wizard walk) is this file's Progress of 2026-10-14. The run record
   of impl-05, whose mode this plan copies, is `tasks/2026-10-14-impl-05-run.md`.
2. **Run as the plan's header says:** superpowers:subagent-driven-development, branch `esde-scanner` from `main`
   in a worktree (`.claude/worktrees/`, excluded by `.git/info/exclude`), one fresh Opus subagent per task and
   per review, a read-only Opus pre-flight that applies Tasks 1–2 verbatim in a scratch copy before Task 1.
   Tasks 1 and 3 need the network. Each implementer commits on the branch: the user's standing words are quoted
   in the plan's Global Constraints. Merging needs the user's word; "merge" means the merge only.
3. **Before the worktree is removed,** copy its uncommitted `tasks/` and `plans/` files to the main checkout
   (not the committed per-task files: as untracked duplicates they block the merge), then ask.
4. **Uncommitted on `main` right now,** for the user to commit: `tasks/2026-10-14-impl-05-run.md`,
   `plans/2026-10-13-impl-05-app-scan.md` (run-outcome note), `tasks/2026-10-13-app-configuration.md`,
   `plans/2026-10-14-esde-scanner-design.md`, `plans/2026-10-14-esde-scanner.md`,
   `tasks/2026-10-14-esde-research.md`, this file. Start the branch after they are committed, or the branch
   will lack them and the merge will have to carry them.
5. **Then** PPSSPP's and melonDS's scanners, one plan each (the schema stays unstable until both reproduce; a
   `format` bump re-accepts RetroArch and ES-DE), and after them impl-06 and impl-07 with writing-plans and a
   design view first. Parked for the user, from impl-05's final review: `accept --reviewed`, the ten
   `SETTING_PATH` keys; from this work: the copy-library dependency (memory `library-copy-integration`).

## Open / blocked

- A fresh session runs the plan (Handoff).
- The themes folder's place (`Android/data/org.es_de.frontend/files/themes` on the Thor; closed code sets it).
- How reap depends on copy-library, and whether its system list replaces reap's (a later plan).
- 2026-10-14 19:38 CDT: the user: the first-run wizard picks the data root and the ROM folder; "the question is if that is
  stored somewhere adb can read/write". Device check started (read-only over adb). **Thor** (ES-DE configured
  earlier): `Android/data/org.es_de.frontend/files/` holds only `themes/` (the theme downloader's folder, so
  `sExternalDataDirectory` is the app's external files dir); no readable file there holds a path or URI. **Nova**
  (ES-DE 3.5.0-65 just reinstalled, first-run state; targetSdk 36, minSdk 29 from the APK): no `Android/data`
  folder yet; no storage grants; `ES-DE` and `ROMs` exist on both internal storage and the SD card from the
  earlier install. Next: the user runs the wizard on the Nova; then the same reads again, and the diff says
  where the picks landed.
- 2026-10-14 19:39 CDT: **Thor, read-only (corrected):** `dumpsys activity permissions` lists every persisted picker grant,
  per app UID. ES-DE (UID 10128) holds two: `content://com.android.externalstorage.documents/tree/primary:ES-DE`
  (its data folder, on internal storage) and `tree/75D7-DC5F:ROMs` (its ROM folder, on the SD card), both
  `persisted=0x3`. Azahar, Cemu and DuckStation hold theirs too (`75D7-DC5F:Azahar`, `ROMs/n3ds`, `ROMs/wiiu`,
  `ROMs/psx`). So: the wizard is Android's folder picker with a persistable grant; the picked trees are the
  folders themselves (`ES-DE`, `ROMs`), and **adb can read where they are** from the system's grant table,
  though not write it (no adb command grants a URI permission without root). ES-DE also has all-files access
  (`appops MANAGE_EXTERNAL_STORAGE allow`), so its own private preference, not the grant, is what it uses to
  find the folders; the grant is the evidence reap can read. Settles devices.md's open check "whether dumpsys
  shows picker grants": yes. Schema implication: the picker mover's `kept` needs a value for "the system's
  grant table" beside a key and `private`. Nova pre-wizard snapshot taken (no grants); waiting on the user's
  "ready" after the wizard.
- 2026-10-14 20:53 CDT: **Nova, the wizard watched** (ES-DE 3.5.0-65, Android 13). The user's account: screen 1 asks for
  all-files access ("allow access to manage all files"); screen 2 "Application data directory" lets you choose
  any folder (the SD card's existing `ES-DE` was picked; Android then asked "Allow ES-DE to access files in
  ES-DE"); screen 3 "Games (ROMs) directory", any folder, same prompt for `ROMs`; screen 4 "Create system
  directories" (skipped, the folders exist); screen 5 "Setup complete!". **After:** `dumpsys activity
  permissions` shows two new grants held by `org.es_de.frontend/.ConfiguratorActivity`,
  `tree/6AA3-1574:ES-DE` and `tree/6AA3-1574:ROMs`, `persisted=0x3`; `appops MANAGE_EXTERNAL_STORAGE allow`;
  no `Android/data/org.es_de.frontend` folder was created; the internal `ES-DE` and `ROMs` stayed empty; the SD
  card's `settings/es_settings.xml` was accepted as is (its timestamp unchanged). **Conclusions:** the picker
  takes any folder, so `at_volume_root` is false for ES-DE and no app uses it; the data and ROM places are moved
  by `picker` with the pick offered at first run; adb reads the pick from the system's grant table; adb can't
  grant one. The log wasn't rewritten yet (ES-DE's main process hadn't run after the wizard at read time).
- 2026-10-14 21:16 CDT: plan written: `plans/2026-10-14-esde-scanner.md`. Task 1 bumps the schema to `format` 2 (ES-DE's two
  XML formats, scope `system`, a `systems` field, `saved` and `values_from` on keys, `kept: grant`, `by_guid`,
  `at_volume_root` removed), updates compare and the docs, and re-accepts RetroArch; Task 2 is the scanner with 26
  tests on a made-up tree; Task 3 the real scan, the comparison with the earlier project's 211 keys and
  copy-library's 49 folders, accept, and the device-check results in devices.md. The mapping holds no system
  table (the dependency decision). Every Python block in the plan compiles.
- 2026-10-14 21:59 CDT: the user: the plan is for an agent; the design view is what they review (memory
  `plan-review-design-view`). A pre-flight subagent applied Tasks 1–2 in a scratch copy and ran the scanner on
  the v3.5.0 clone offline (`tasks/2026-10-14-esde-preflight.md`): 204 keys, 6 places, 195 systems, reproduces;
  the earlier-data and copy-library comparisons come out as the plan predicts. It found one Critical (two regexes
  too narrow: `%EMULATOR_PLAY!%` and cores with a hyphen were stored without emulator or core), two Importants
  (two tests flipping `format` 1→2 test nothing once the format is 2; the `saved: false` warning in writing.md
  was promised but never added) and eight minors. All but two are fixed in the plan (the two go to Task 3's task
  file). The design view now leads with pieces, flow, file formats from the real output, decisions and
  enforcement. The Handoff still stands: a fresh session runs the plan after the user's review.
- 2026-10-14 22:42 CDT: the user: "ok, the design is fine". The plan is approved as it stands, with the pre-flight's fixes in it.
- 2026-10-15 08:44 CDT: the Handoff was run by a fresh session: `tasks/2026-10-14-esde-scanner-run.md` has the record, the rulings and the deferred minors; the plan carries a "Run outcome" section. Branch `esde-scanner` (`70bc363..09dabb0`) in `.claude/worktrees/esde-scanner` awaits the merge; Handoff step 4's seven files are still uncommitted on `main`.

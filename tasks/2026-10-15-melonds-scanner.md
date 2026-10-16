# melonDS's scanner (phase 3, third of three)

## Status: Done
Started: 2026-10-15 19:18 CDT · Updated: 2026-10-16 02:16 CDT
Run complete on branch `melonds-scanner` (five commits plus this wave's two); merge pending the user; record in
`tasks/2026-10-16-melonds-scanner-run.md`.

## Goal

Phase 3 of `plans/2026-10-13-app-configuration.md`, third scanner: a scanner, stored scan and mapping for melonDS
(`me.magnum.melonds`; WatermelonDS `me.magnum.melondualds` may be another build of the same repository, to confirm),
which tests the places model's `beside_rom` base, two `bios` places (DS and DSi), and keys kept in private
SharedPreferences. The schema is at `format` 4 (PPSSPP merged as `dd6840b`) and stays unstable until melonDS
reproduces; a shape the schema lacks changes `reap.appdata` and `scanning.md`, bumps `format`, and re-accepts
RetroArch, ES-DE and PPSSPP in the same change. Same mode as PPSSPP: research by a subagent into a report, a design
view for the user, a plan with superpowers:writing-plans, run by subagents on a branch
(`tasks/2026-10-15-ppsspp-scanner-run.md` is the model).

## Decisions

- **Continue in this session** (the user, 2026-10-15: "commit then continue with melonds", after the PPSSPP merge).
- **Read app source only through planned passes** (memory `planned-source-scanners`): the research subagent reads
  named files into a report; nothing goes into reap's data except through the scanner.
- **The earlier project's `discovered/apps/melonds.json`** is read only by script, facts only (memory
  `reference-projects-not-patterns`).

## Progress

- 2026-10-15 19:18 CDT: task file created.

## Open / blocked

- 2026-10-15 19:19 CDT: the earlier project's `melonds.json` summarised by script: source `rafaelvcaetano/melonDS-android` at
  `2.0.1` (`5ec3648d…`), nine files searched (`app/build.gradle.kts`, two manifests, `DirectoryPickerContract.kt`,
  `AppModule.kt`, `SharedPreferencesSettingsRepository.kt`, `res/values/arrays.xml`, `res/xml/`,
  `buildSrc/.../AppConfig.kt`); 52 settings, none with a file (22 string, 17 bool, 6 int, 7 untyped), plus
  `answers` (11), `enums` (16), `shared_access`, `no_config_file`, `identity`. Research brief written
  (scratchpad `melonds/research-brief.md`): sections A–I as PPSSPP's report, plus backup/restore (the app-import
  candidate) and the WatermelonDS relation; report to `tasks/2026-10-15-melonds-research.md`. Subagent (Opus)
  dispatched.

- 2026-10-15 20:08 CDT: research back (`tasks/2026-10-15-melonds-research.md`, 704 lines): melonDS-android `2.0.1` (`5ec3648d`),
  the commit the earlier project read; flavor `gitHubProd`, `me.magnum.melonds`, target SDK 36, no storage permission.
  61 keys in two private SharedPreferences files (58 + 3), counted by script, plus 21 binds in a private
  `controller_config.json`; two secrets. Places: `roms`, `bios_ds`, `bios_dsi` picked (`kept: grant`, the pick also in
  a private key); `saves` beside the ROM for scanned ROMs only, else `Android/data/<pkg>/files/saves`, movable by the
  picker once "Save next to ROM file" is off; `states` follow saves, moved by a private preference; no data folder.
  The in-app backup is feature-switched off at `2.0.1` and has no adb trigger: not an import route. melonDS has 8
  bindable hotkey actions, no modifier (writing.md says none). Ten schema gaps, thirteen open questions. Two findings
  beyond this plan: WatermelonDS is a separate fork (`SapphireRhodonite/WatermelonDS`, `0.8.0.rc2`), so one scan
  can't cover it; the pack's `v8.0.0` (today) ships one file and dropped the dual-screen variant, so the Thor profile's
  `dual-screen` pick errors on `pack.version: latest` (inferred from pack.md, not run).

- 2026-10-15 20:10 CDT: design view written: `plans/2026-10-15-melonds-scanner-design.md`: a `format` 5 proposal (a widened
  `picker_uri`; `when: in_roms` for saves beside scanned ROMs; a mover precondition `needs`), three doc rules, four
  deferrals, 13 decisions, and the two findings beyond the plan (WatermelonDS a separate fork; the pack's single
  file breaking the Thor's variant pick). Stopping for the user.

- 2026-10-15 23:40 CDT: the user's decisions on the design view: (1) melonDS only in this plan; WatermelonDS is the default DS
  emulator on every model (done in `fb38fff`) and gets its own scanner later, as should most of the pack's apps
  ("eventually i want coverage for most of the apps in the pack even if they aren't the defaults"); (2) the pack's
  single file fixed first (merged `fb38fff`); (3, 4, 5, 7–12) the recommendations; (6) `input` explained, stands as
  proposed; (13) "yes": `holds` (the files a `bios` place must contain, names and sizes) joins `format` 5 with melonDS
  as its first user; the "in use" condition stays with the BIOS placement spec. The in-app backup is not a route;
  writing.md's "no hotkeys" for melonDS is corrected in the plan.

- **Planned source reads for the plan's parser (2026-10-15 23:43 CDT):** to write the scanner's code verbatim into the plan, I read
  bounded excerpts of the `2.0.1` clone in the research subagent's scratch area (the preference screens
  `pref_general`, `pref_save_files`, `pref_custom_firmware`, `pref_roms`, `pref_video`, `pref_general_updates` in
  `main` and `gitHub`, and a tally of every element tag across all screens; `arrays.xml`, `strings.xml`,
  `strings_theme.xml` in `values` and `values-v29`, `feature_switches.xml`; `SharedPreferencesSettingsRepository.kt`'s
  preference calls and its init, BIOS-file, saves, states, folder-setter and controller-write functions;
  `FileSystemConfigurationDirectoryVerifier.kt`; `SramProvider.kt`; `FileSystemRomsRepository.kt`'s parent-folder
  logic; `FileSystemSaveStatesRepository.kt`; `AppConfig.kt`, `app/build.gradle.kts`, `release.yaml`;
  `DirectoryPickerContract.kt`, `UriPermissionManager.kt`, `PreferenceFragmentHelper.kt`, `RomListViewModel.kt`;
  `InputProcessor.kt`; `AppModule.kt`, `GitHubProdModule.kt`, `GitHubProdUpdatesRepository.kt`, `GitHubConstants.kt`,
  `AndroidRAUserAuthStore.kt`, `AndroidRetroAchievementsRepository.kt`, `Migrator.kt`; the six custom preference
  classes' persist calls; `.gitmodules`). Shapes only; every fact still enters reap's data through the scanner.

- 2026-10-16 00:06 CDT: plan written: `plans/2026-10-15-melonds-scanner.md` (2560 lines; Task 1 the `format` 5 schema with 4 tests
  and the three re-accepts; Task 2 the scanner and 38 tests on a made-up tree of 44 files; Task 3 the real scan, 60
  keys in 7 places expected, the comparison with the earlier project's 52 keys, accept, docs). Self-review: fences
  balanced, the two whole-file Python blocks compile, the line numbers the tests assert recomputed from the
  fixtures (four corrected), no placeholders, every Review Focus test defined. One real-source fact changed the
  discovery rule mid-review: the rewind fragment extends a master-switch fragment and names no `R.xml` screen, so a
  fragment may name none when its element includes a screen. Same run mode as PPSSPP (subagent-driven, a pre-flight
  on the research clone first); waiting on the user's review.

- 2026-10-16 00:08 CDT: the user: "you're about out of context. the plan is fine." Handoff written below; this session stops here.

- 2026-10-16 02:16 CDT: the plan ran in a fresh session on branch `melonds-scanner`, subagent-driven as the Handoff says:
  a pre-flight, Tasks 1–3 with their reviews (`dc81358`, `0077b3b`, `70be093`, `3e58841`, `e129a97`), a final
  whole-branch review and its fix wave (two commits). melonDS `2.0.1` is stored, 60 keys in 7 places. The run record
  is `tasks/2026-10-16-melonds-scanner-run.md`; the plan's Run outcome lists every correction with its commit.

## Handoff

For a fresh session, to **run `plans/2026-10-15-melonds-scanner.md`** (approved 2026-10-16 00:08 CDT).

1. **Read first:** `docs/spec.md` (Terms), `docs/architecture.md`, `docs/topics/scanning.md`, then the plan's
   header, Global Constraints and Review Focus (plan lines 1–134; Task 1 at 135, Task 2 at 519, Task 3 at 2414,
   After the run at 2554). The decisions are in
   `plans/2026-10-15-melonds-scanner-design.md`; the source facts in `tasks/2026-10-15-melonds-research.md`. The
   run record of the PPSSPP plan, whose mode this one copies, is `tasks/2026-10-15-ppsspp-scanner-run.md`; the
   memory note `plan-execution-mode` holds the worktree mechanics (EnterWorktree names the branch
   `worktree-<name>`, rename with `git branch -m`; the guard refuses the SDD scripts, `awk`, `git -C`, compound
   commands and any command whose text contains the word "git", heredoc prose included; make the workspace by
   hand, cut briefs with `sed -n` by line range, add task files by name, never `tasks/`).
2. **Run as the plan's header says:** superpowers:subagent-driven-development, branch `melonds-scanner` from
   `main` in a worktree, one fresh Opus subagent per task and per review, a read-only Opus pre-flight that applies
   Tasks 1–2 verbatim in a scratch copy before Task 1 and runs the scanner offline on the research clone at
   `/private/tmp/claude-501/-Users-andy-Projects-retro-emulation-android-provisioner/f8ade4b3-5759-4f57-8289-30cce31a0062/scratchpad/melonds/src/melonDS-android/`
   (read-only; if the scratchpad is gone, clone shallow at tag `2.0.1`). Tasks 1 and 3 need the network. Each
   implementer commits on the branch under the user's standing words quoted in the plan's Global Constraints.
   Merging needs the user's word; "merge" means the merge only.
3. **The plan's baseline count B** is 611 passed, 1 skipped on `main` at `fb38fff`, or 612 if `armsx-catalog`
   (below) has merged first.
4. **Before the worktree is removed,** copy its uncommitted `tasks/` and `plans/` files to the main checkout,
   then ask.
5. **Pending on the user, from the previous session:**
   - **`armsx-catalog`** (worktree `.claude/worktrees/armsx-catalog`, one commit `6dcf47f`, reviewed and
     approved, 612 passed, 1 skipped): ARMSX1–3 in the catalog, ARMSX2 the PS2 default. Merge needs the user's
     word. `main`'s uncommitted `docs/topics/defaults.md` (the docs refresh) touches lines next to the branch's
     new PS2 bullet, so the docs must be committed first and the merge may need one conflict resolved (keep the
     PS2 bullet and the refreshed Wii U text).
   - **Uncommitted on `main`,** for the user to commit: the docs refresh to pack v8.0.1 facts
     (`docs/topics/pack.md`, `obtainium.md`, `defaults.md`, `configuration.md`, `install.md`; docs-terms test
     green), `plans/2026-10-15-melonds-scanner-design.md`, `plans/2026-10-15-melonds-scanner.md`,
     `tasks/2026-10-15-melonds-research.md`, this file, `tasks/2026-10-15-pack-single-file.md`,
     `tasks/2026-10-15-cemu-ds-dual-screen.md`.
6. **Then,** per the user: WatermelonDS's own scanner (a separate fork, `SapphireRhodonite/WatermelonDS`), with a
   research pass, a design view and a plan; coverage of the other pack apps over time; impl-06 and impl-07.
   Parked: the PPSSPP scanner-hardening minors in `tasks/2026-10-15-ppsspp-scanner-run.md`; labels for
   PPSSPP's keys; `keeps_foreign` for ES-DE's and RetroArch's files; `accept --reviewed`; melonDS's binds file
   and per-ROM config; the BIOS "in use" condition.

## Open / blocked

- Merging `melonds-scanner` into `main` waits on the user's word.

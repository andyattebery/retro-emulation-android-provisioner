# WatermelonDS's scanner: design view before the plan

Written 2026-10-16, from `tasks/2026-10-16-watermelonds-research.md` (WatermelonDS `0.8.0.rc2`, commit `6f716d78`,
read through a planned research pass). WatermelonDS is the default DS emulator on every model; melonDS's scanner and
stored scan merged this morning (`d6143b9`, `format` 5). Phase 3 said the schema stabilises once ES-DE, PPSSPP and
melonDS reproduce, so a `format` bump from here is your decision. This view lists what the fork shares with melonDS,
what it changes, what the schema can't say, and the decisions that are yours. The plan follows your answers.

## Beyond this plan, found on the way

1. **A GitHub-release rule that git can't reproduce.** The pack installs `0.8.0.rc2` because GitHub marks that
   release as not-a-prerelease; the five `0.7.0.rcN` tags were prereleases. No tag pattern tells them apart: highest
   `N.N.N` picks `0.7.0`, and a pattern that admits `.rcN` ranks an rc above its own final. scanning.md:385's default
   row ("the release the pack resolver picks") has never been implemented (all four scanners use `highest_tag`), and
   scanning.md:499 says `reap-scan` reads tags with git only, so the API limit doesn't apply. One of the two sentences
   has to give (decision 2).
2. **The release asset isn't the workflow's.** The `0.8.0.rc2` APK was uploaded by hand a day after the tag; its
   manifest matches `gitHubProdRelease` (no suffix, the `gitHub` and `release` source sets' pieces), so the scanner's
   `build` reading holds, but nothing ties the asset to the tag's source but that manifest. For a fork with hand-built
   releases this is the normal case; reap's installed-version check (`0.8.0.rc2` starts with the reviewed version)
   is the only runtime tie.
3. **The fork lags upstream.** It carries melonDS up to about upstream `ae8790bd` (2026-05-18, just after `2.0.1`);
   the 18 upstream commits since are not in it. Not reap's problem, but it means melonDS's and WatermelonDS's
   scanners will drift apart, not together: upstream `master` shows none of the fork's new source shapes.

## Pieces

```
reap.scan (layer 3, maintainers only)                              reap.appdata (layer 1): format 5, unchanged
──────────────────────────────────────                              ──────────────────────────────────────────
apps/android.py (new)   the Kotlin + Android-XML readers melonDS     src/reap/data/apps/
                         wrote, lifted out: screens, resources,        watermelonds.scan.json  ◀── dump
                         custom classes, code calls, BIOS verifier,    watermelonds.yaml       ◀── save
                         grants, build, input                           melonds.scan.json        byte-identical after the lift
apps/melonds.py         constants, token set, places; uses android
apps/watermelonds.py (new)  its constants, token variants, extra files, places; uses android
release.py              + the pack's GitHub pick (decision 2)
```

| piece | owns | changed by |
|---|---|---|
| `reap.scan.apps.android` | the readers both scanners share (49 of melonDS's 56 file reads hold on the fork unchanged) | Task 1: lifted from `melonds.py`; melonDS must reproduce byte for byte |
| `reap.scan.apps.melonds` | what is melonDS's: source, tag rule, its token set, its places | Task 1 (shrinks) |
| `reap.scan.apps.watermelonds` | the fork's source and release rule; the 7 reads that differ (3 screen shapes, the `getEnumPreference` helper, two-file routing in one class, the `.srm` and ROM-scan tokens); ~12 more files for the 40 code-only keys and the 3 extra preference files | Task 2 |
| `reap.scan.release` | `pack_release(http, entry)`: the release `reap.pack.github.resolve_github` picks, at its tag's commit (decision 2) | Task 2 |
| `watermelonds.scan.json`, `watermelonds.yaml` | the stored scan (128 keys in 9 places, proposal below) and mapping | Task 3 |
| `scanning.md`, `architecture.md`, `writing.md`, `devices.md` | the release-rule rows and the git-only sentence; the module rows; the Starting facts row; check 8's prior question | Tasks 1–3 |

No schema change is proposed (the four gaps below are deferred or doc rules), so this would be the first scanner
since RetroArch's that bumps nothing and re-accepts nothing.

## A run, step by step

```
reap-scan apps scan watermelonds
1 newest        the pack entry me.magnum.melondualds, resolved as Obtainium would (GitHub releases API,
                not a prerelease, newest by date)                         -> 0.8.0.rc2 (6f716d78)   (decision 2)
2 fetch         shallow, blob-less; only the named files are downloaded
3 scan(read)    the 14 screens from pref_main.xml (melonDS's walk)        -> 89 screen keys, 3 of them through
                                                                             InGameLockedListPreference, 1 with no
                                                                             values (entries set in code)
                SharedPreferencesSettingsRepository.kt and 10 other classes -> 40 code-only keys; 14 through the
                                                                             getEnumPreference helper (default = the
                                                                             lowercased constant); 3 extra prefs files
                GitHubProdUpdatesRepository.kt                             -> two files in one class, routed by the
                                                                             receiver variable
                the saves rule (the .srm/.sav token), the states rule through the helper, the ROM scan token
                the BIOS verifier (same tables as melonDS), the grants, the picker, the build, the input
4 compare       against watermelonds.scan.json; the first run against melonDS's 60 keys (55 same, 4 changed,
                1 gone, 70 added) is the task file's record
5 accept        watermelonds.scan.json, watermelonds.yaml (reviewed line, settings: {})
```

## The stored scan, proposed (`format` 5 as it stands; the real output comes from the pre-flight)

- `build` `{"package": "me.magnum.melondualds", "flavor": "gitHubProd", "target_sdk": 36}`; `version` `0.8.0.rc2`;
  `input` `{"autodetect": "by_keycode", "modifier": null}` (one more bindable action than melonDS, "Fast Forward
  (Hold)"; still no modifier); `systems` null.
- **Places, 9:** `bios_ds`, `bios_dsi` (as melonDS's, `holds` identical; `nand.bin` now needs write access, which
  `holds` doesn't say); `roms` (as melonDS's shape; it is a set of folders, gap 1); `saves` (as melonDS's: beside a
  scanned ROM, else `Android/data`, picker with `needs use_rom_dir false`; the file may be `.srm`); `states` (as
  melonDS's); the default preferences file `me.magnum.melondualds_preferences.xml`, `preferences-github.xml`, and two
  new small private files `debug_command_state.xml` (1 key) and `hardcore_offline_loss_tracker.xml` (5 keys). Left
  out: the free-keyed `shader_compile_times.xml` (as PPSSPP's free-keyed sections), the DLDI SD folder and the shader
  root (no reap purpose), the per-ROM `<rom>.opts` (decision 7), the settings mirror (gap 2).
- **Keys, 128:** 121 in the default file (50 bool, 26 enum, 15 int, 23 string, 7 `picker_uri`) less the legacy
  `input_show_soft`, 2 in `preferences-github`, 1 and 5 in the two new files. Against melonDS's 60: 55 unchanged,
  4 changed (`audio_latency` default `low`, now a live setting; three enums grew), 1 gone (`github_check_for_updates`
  left `preferences-github`), 70 added, grouped in the research (dual screen 10, Vulkan 8, RetroArch shaders 6,
  RetroAchievements 17, …).

## Schema gaps (none taken; each a doc rule or deferred)

| # | what WatermelonDS has | why `format` 5 can't say it | recommended |
|---|---|---|---|
| 1 | `roms` is a **set** of picked folders; each pick adds one | a place is one folder; the picker's instruction says "pick your folder" | keep melonDS's shape; a doc rule in writing.md that "where it is now" takes every grant of a picked place as a candidate; an `adds` flag later if the instruction should say "add" |
| 2 | the settings mirror `melonDualDS.opts`: the default file's keys nested under `settings`, minus five, in a folder chosen by two keys and a fallback, only while a switch is on, restored by a dialog | `keys_from`/`takes` can't nest or exclude; `when: key` can't say "is set" or read a private fallback | not a place; a candidate app-import route, decided after a device check (decision 4) |
| 3 | 12 keys settable by an exported broadcast, behind `setprop debug.melonds.release_state_commands 1` and an explicit component | the stored scan records no way to set a key; routes live in the mapping | not now; the facts go in the task file and the mapping's notes for the gate (decision 3) |
| 4 | markers present only while a switch is on (`melonDualDS.opts`, `melonDualLog.log`) | `marker` is unconditional | no marker, as melonDS |

## Decisions for you

Each with my recommendation; the plan follows your answers.

1. **One module or two.** 49 of the 56 files melonDS's scanner reads hold on the fork; 7 differ in shape or token,
   and ~12 more are needed. Options: (a) one module with parameters; (b) `watermelonds.py` importing melonDS's
   private helpers; (c) lift the shared readers into `reap.scan.apps.android` (as `cpp` serves the C++ scanners) and
   keep two thin app modules. **Recommended:** (c). It costs a refactor of yesterday's `melonds.py` with its stored
   scan as the regression test (byte-identical, `--reviewed`), and it is the shape the next Kotlin app (Azahar,
   Flycast, Xemu, ARMSX1 all use `preferences`) will want. (a) would carry two token sets per fact; (b) imports
   underscored names across modules.
2. **Release rule.** The pack installs what GitHub marks a release; no tag pattern reproduces that (Beyond 1).
   Options: the pack's pick through the GitHub releases API (`reap.pack.github.resolve_github` exists; `reap.scan`
   may import `reap.pack`), or a git rule that orders `.rcN` below its final and accepts picking a prerelease the
   pack skips. **Recommended:** the pack's pick: the scan should read what reap installs. It is the first use of
   scanning.md's default row; scanning.md:499's "git only, so the API limit doesn't apply" becomes "git for tags and
   files; the GitHub API for apps whose release isn't told by its tag". The other four scanners don't change.
3. **The broadcast receiver as an automation route.** It sets 9 user-facing keys (renderer, internal resolution,
   JIT, frameskip ×2, speed limit, RetroAchievements ×2, mute on fast-forward) and 3 debug switches; nothing about
   folders, binds, dual screens or themes; no read-back; a `setprop` after every boot; `--include-stopped-packages`
   after reap's close; a debug facility a release may drop. **Recommended:** record the facts (task file, mapping
   notes), not in the stored scan (gap 3); the gate decides whether automation exists at all; a device check that
   the property can be set from the shell and a write lands with the app closed, when you next hold the Thor.
4. **The settings mirror as an import route.** With its switch on, every default-file key but five is written to a
   folder adb can reach and read back by a dialog tap after a folder pick. **Recommended:** a candidate route for
   WatermelonDS's by-hand settings, decided after a device check; not a place now (gap 2).
5. **Which keys.** 129 found; `input_show_soft` is the legacy key melonDS drops; `shader_compile_times.xml` is
   free-keyed. **Recommended:** 128, including the two small private files' 6 bookkeeping keys ("every key the app
   has"); leave the free-keyed file out, as PPSSPP's free-keyed sections are.
6. **Secrets.** `ra_token`, `ra_username`, `ra_profile_username`, `firmware_settings_nickname` as melonDS's rule;
   open: the tracker's `user_id` (an RA account id) and `ra_offline_proxy_client_host` (a host name).
   **Recommended:** the four, plus `user_id`; not the host (PPSSPP's server lists aren't secrets either).
7. **The per-ROM `.opts` file.** The one config file in a folder adb can reach, holding per-game renderer,
   resolution, filtering, shader, RA and binds, written only when a ROM's config differs from default.
   **Recommended:** not now; a `game` place when a reap setting is per-game (the same deferral as melonDS's
   `rom_data.json`).
8. **`roms` as a set (gap 1).** **Recommended:** melonDS's shape plus the doc rule; `adds` later.
9. **`build.flavor` when the asset isn't the workflow's.** **Recommended:** `gitHubProd`, checked as melonDS checks
   it (the workflow's variant among those assembled); the scanner claims nothing about the asset's name.
10. **DLDI SD folder and shader root.** Picked folders with no reap purpose. **Recommended:** not places; their keys
    stay (`system_dldi_sd_card_dir`, `video_retroarch_shader_root` as `picker_uri`).
11. **The Thor's dual screen (check 8).** The keys are `external_display_mode` (default `melon_dual_ds`: the
    emulator drives a secondary display when one exists) and the `dual_screen_*` group (default off, "manual
    layout"), all private; the receiver sets none. **Recommended:** answer check 8 on the Thor before deciding any
    setting; if one is needed it goes by hand or through the mirror (decision 4).

## Device checks this adds (`devices.md`)

- Check 8 gains a prior question: with `external_display_mode` at its default, does WatermelonDS drive the Thor's
  second screen without any setting change?
- New: `setprop debug.melonds.release_state_commands 1` from the shell and one `SET_IR` broadcast landing in the
  preferences file with the app closed (decision 3); the mirror's restore dialog appearing after a folder pick
  (decision 4); `dumpsys activity permissions` with several ROM-folder grants (gap 1).

## Enforced by code, or convention

| | how |
|---|---|
| **Enforced** | the shared readers' guards carry over (unknown element, custom class with no persist call, unread screen, unresolved key, per-call reading); new: a `ListPreference` with no `@array` entries is a `string` with no values only when its class is the code-entries one, else a scanner problem; `getEnumPreference` calls are read with their enum's constant; a class holding two preference files is routed by receiver, and an unrouted call is a scanner problem; melonDS's stored scan must reproduce after the lift (Task 1's test) |
| **Enforced, per release** | every token in the research's section G, the fork's variants included |
| **Convention** | which keys are stored (decision 5); the secrets (6); the places left out (7, 10); the release rule's dependence on GitHub's prerelease flag (2) |

## What the source can't show

Whether `debug.*` properties are settable from the shell on these devices and whether a receiver write lands with
the app closed (Android's rules, not checked); the mirror's dialog in use; whether the Thor's second screen is a
secondary display to the app; what `dumpsys` shows for several ROM-folder grants. Everything else above is in
public source at the tag.

## Decisions put to the user, and the answers

The user, 2026-10-16: "your recommendations for all of them are fine". So: (1) a shared `reap.scan.apps.android`
module lifted from melonDS's scanner, melonDS reproducing byte for byte; (2) the release rule is the pack's GitHub
pick, through `reap.pack.github.resolve_github`, and scanning.md's git-only sentence is corrected; (3) the receiver
and (4) the mirror are recorded for the gate and checked on a device, not stored; (5) 128 keys, the free-keyed file
left out; (6) secrets: `ra_token`, `ra_username`, `ra_profile_username`, `firmware_settings_nickname`, `user_id`;
(7) no per-ROM place; (8) `roms` keeps melonDS's shape plus the writing.md rule; (9) `gitHubProd`; (10) the DLDI and
shader folders are not places; (11) check 8 first. No `format` bump. The plan follows.

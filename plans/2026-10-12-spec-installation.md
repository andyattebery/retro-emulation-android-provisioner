# Plan: reap docs, revision 1 (installation): spec, topic docs, implementation plans

> **Executed 2026-10-12, 11:48–12:45 CDT.** Every deliverable below exists. Findings and line numbers
> are in `tasks/2026-10-12-spec-installation.md`. Where execution differed from this plan, the docs
> are right:
>
> - **Resolver:** Codeberg was dropped, because no v7.19.0 entry uses it. `verifyLatestTag` is
>   implemented, because Vita3K uses it. Obtainium's code, not the pack's `test-apps.py`, is the
>   authority.
> - **Sort rule:** the `sortMethodChoice` refusal applies to GitHub entries only. Applied to every
>   entry, it refused all 7 HTML entries.
> - **Cores:** staged in `/data/local/tmp/reap/`, with logcat read from a timestamp (never cleared).
> - **Cache:** `var/logs/` was dropped, because nothing writes it.
> - **Planned features:** "Verified devices" became "target devices" until the device checks pass.
> - **Follow-up, same day:** `docs/architecture.md` was added after this plan, and `CLAUDE.md` points to
>   it. It replaced the central device plan in impl-02 to impl-04 with steps, and impl-01 gained Task 12,
>   `tests/test_architecture.py`. The record is in `tasks/2026-10-12-architecture-doc.md`.
> - **Later, same day:** the topic docs moved to `docs/topics/`, with `spec.md` and `architecture.md`
>   staying in `docs/` (`tasks/2026-10-12-docs-topics-folder.md`). Paths below are as originally planned.

Drafted 2026-10-12 11:04 CDT. This revision reflects your feedback:
- `spec.md` is short, read every session to prevent drift, and is a feature list with how and why;
- details go in topic docs;
- implementation goes in separate plan docs;
- all three sets get written.

## Context

The repo is empty (only `.gitignore`). You want a **public** CLI, `reap`: well documented and fully configurable. It installs and configures emulation apps on Android retro handhelds. Coverage starts with your RP5, RP Nova, AYN Thor and Pocket DMG.

This revision covers **installation**:
1. The latest Obtainium Emulation Pack, with the variant (standard or dual-screen) configurable per device.
2. A configuration waterfall.
3. Built-in defaults from system to emulator or core.
4. Enabled systems decide which apps and cores get installed.
5. `extra-apks/`.
6. Obtainium installed, with an import into it.
7. Updates from reap or from Obtainium.

## Deliverables

| # | file | committed? | role |
|---|---|---|---|
| 1 | `docs/spec.md` | yes | **Read every session.** 11 features, each with what, how and why; commands; planned features; non-goals; links to the topic docs. ~120 lines. |
| 2 | `docs/configuration.md` | yes | The waterfall, matching, chipset families, merge rules, provenance, validation, key reference, worked Thor example |
| 3 | `docs/defaults.md` | yes | Built-in data: 49 systems, 17 apps, 24 cores, chipset families, device profiles |
| 4 | `docs/pack.md` | yes | The pack: releases, variants, entries, the `id` quirk, the resolver, APK choice, refusals, HTTP |
| 5 | `docs/install.md` | yes | Target set, outcomes, signer check, grants, order, `extra-apks/`, updates, errors, `var/` state and cache |
| 6 | `docs/retroarch.md` | yes | Cores: source, CRC, build choice, sideload procedure, record. RetroArch settings are added here in later revisions |
| 7 | `docs/obtainium.md` | yes | Install, grant, deep-link import, what can't be verified, how updates interact |
| 8 | `docs/devices.md` | yes | Verified devices, identification, unconfirmed facts (open device checks) |
| 9 | `docs/cli.md` | yes | Commands, device selection, exit codes, workspace |
| 10 | `plans/2026-10-12-impl-00-device-checks.md` … `impl-04-obtainium.md` | no (gitignored working docs) | Actionable work: tasks, tests, done criteria. They point to the topic docs for mechanism and don't repeat it. Written with the `superpowers:writing-plans` skill, saved to `plans/` |
| 11 | `CLAUDE.md` (project) | yes | **Proposed:** one instruction, "Read docs/spec.md before any work; change a feature there first." Comment if you don't want it |

Working notes under your global CLAUDE.md:
- the task file `tasks/2026-10-12-spec-installation.md`;
- a copy of this plan at `plans/2026-10-12-spec-installation.md`;
- a feedback memory: the spec is short, read every session, a feature list with how and why; details in topic docs; implementation in plan docs.

Rule against drift between the docs: a fact lives in exactly one topic doc. `spec.md` only summarizes it and links there. Plans reference topic docs and never copy them.

## 1. `docs/spec.md`, near-final content

- **Header:** read this first. Each feature lists what it does, how, and why. A change to a feature is made here first, then in its topic doc. Status: revision 1 (installation), with the date.
- **What reap is:**
  - A CLI on your computer that installs and configures emulation apps on Android retro handhelds over ADB.
  - Public: documented, and everything configurable.
  - Verified on RP5, RP Nova, AYN Thor and Pocket DMG.

### Features (each has a How, a Why and a link to its topic doc)

1. **Desired-state config** → `install.md`, `cli.md`.
   - *How:* `config.yaml` describes what each device should have. `reap plan` lists every change and its reason; `reap apply` makes exactly those changes after you confirm. A second `plan` afterwards is empty.
   - *Why:* re-running is safe, and nothing happens to a device that you didn't see first.
2. **Config waterfall** → `configuration.md`.
   - *How:* seven tiers, lowest first: built-in defaults → built-in chipset → built-in model → your top level → your chipset entries → model entries → serial entries. Your settings beat built-in ones; a more specific match beats a general one. `reap config show` names the tier behind each value.
   - *Why:* one config covers many devices. Shared hardware gets sensible defaults, you override at the level you mean, and the provenance answers "why did it do that?".
3. **Chipset families** → `configuration.md`, `defaults.md`.
   - *How:* a table maps SoC part numbers (`ro.soc.model`) to families, e.g. `snapdragon_8_gen_2` = SM8550, QCS8550, SG8275. Users can extend it.
   - *Why:* the same silicon ships under different part numbers (retail, IoT, gaming bins). Model profiles alone don't scale to a public device list.
4. **Systems with default emulators** → `defaults.md`.
   - *How:* 49 `<maker>_<system>` IDs. Each has a default emulator, plus a core when it's RetroArch. You enable systems and can override the emulator or core at any tier.
   - *Why:* people think in systems. It's one vocabulary across your tools, and the same IDs name ROM folders later. The defaults make a nearly empty config useful.
5. **Install from the Obtainium Emulation Pack** → `pack.md`, `install.md`.
   - *How:*
     - use the latest pack release (or a pinned tag), with the variant chosen per device (dual-screen for the Thor);
     - resolve each APK on the computer with the pack's own rules;
     - download over HTTPS, read package, version and signer from the APK, then `adb install`.
   - *Why:* the pack is a maintained catalog of official sources, tested daily, so reap doesn't maintain URLs. Installing from the computer needs no taps.
6. **Extra APKs** → `install.md`.
   - *How:* every `*.apk` in `extra-apks/` is installed on every device. Its identity comes from the APK, and it replaces a pack app with the same package.
   - *Why:* some apps aren't in the pack (ES-DE is paid). You bring the file; reap never downloads or redistributes paid apps.
7. **RetroArch cores** → `retroarch.md`.
   - *How:* each core comes from the libretro buildbot (where RetroArch's updater gets it), is checked against its CRC, and is handed to RetroArch's exported `CoreSideloadActivity`. Success is read from logcat, and a per-device record is kept on the computer.
   - *Why:* cores live in RetroArch's private storage, which only RetroArch can write without root. This is RetroArch's own route for installing cores over ADB.
8. **Obtainium hand-off** → `obtainium.md`.
   - *How:* install Obtainium and grant it install permission. Send one `obtainium://apps/` link with what reap installed, using real package ids, plus the pack's track-only entries. You tap Import once; reap can't see the tap and says so.
   - *Why:* the device can update itself without a computer. Importing only what's installed avoids polling ~65 apps, and the full pack is too big for one link.
9. **Updates from either side** → `install.md`, `obtainium.md`.
   - *How:* `reap apply` upgrades an app on a newer versionCode and re-sideloads a core whose CRC changed. Obtainium updates on the device. `hold` freezes one app, global switches turn updates off, and nothing is downgraded.
   - *Why:* you choose the workflow. versionCode is the one version number that compares across all sources.
10. **Safety** → `install.md`.
    - *How:* never uninstall, downgrade, clear app data, or delete device files other than reap's staged files. A signer mismatch blocks that app. HTTPS only, with reap's own User-Agent.
    - *Why:* saves live inside the apps, so uninstalling destroys them. A public tool must not do irreversible things on its own.
11. **Honest status** → `devices.md`.
    - *How:* anything reap can't check is labelled unverified. Unconfirmed device facts are listed as open checks, and facts about apps cite their source.
    - *Why:* a run must never report "done" for something that wasn't checked.

### The rest of `spec.md`

- **Commands:** `devices`, `config show`, `plan`, `apply`, `pack`, `doctor` → `cli.md`.
- **Planned, revision 2+ (what and why only):**
  - ROM folder;
  - BIOS placement;
  - saves/states folders;
  - hotkeys across apps;
  - RetroArch per-core settings (shaders, core options);
  - ES-DE setup (ROM folder, default emulator per system).
- **Not doing:** root, an on-device app, Play Store, downloading ROMs/BIOS/keys/firmware, uninstalling, downgrading.

## 2–9. Topic docs: contents

**`configuration.md`**
- **Tiers:** the 7. An entry's tier is the most specific key in its `match`.
- **Match keys:**
  - `chipset` is a family looked up from `ro.soc.model`, case-insensitive, in `chipsets.<family>.soc_models`. An unlisted SoC means a warning and no chipset tier.
  - `model` is `ro.product.model`, optionally narrowed by `manufacturer` and `device`.
  - `serial` is `ro.serialno`.
- **`chipsets:` source:** read from the built-in data and the user's top level only, before matching. *Why:* otherwise device entries could change their own match.
- **Merging:** maps deep-merge; scalars and lists replace. A user who sets only `systems.<id>.enabled` keeps a built-in emulator choice.
- **Consequence:** a user top-level `pack.variant` also applies to the Thor; to change other devices only, use a `devices:` entry.
- **`systems` is a map**, not a list. *Why:* a list can't be partly overridden per device.
- **Validation:** unknown keys and references are errors with a "did you mean" hint. `config show` shows provenance.
- **Key reference:**
  - `pack.version` (`latest`|tag), `pack.variant` (`standard`|`dual-screen`)
  - `chipsets.<f>.{description, soc_models}`
  - `systems.<id>.{enabled, emulator, core}`
  - `apps.<key>.{pack_id, package, install, hold}`
  - `cores.<key>.builds[].{id, min_gles}`
  - `extra_apks.dir`
  - `obtainium.{install, import}`
  - `updates.{apps, cores}`
  - `devices[].{name, match, …overrides}`
- **Worked Thor example:** every tier, with `config show` output.

**`defaults.md`**: the tables in the "Built-in data" section below. Once code exists, the data file is authoritative and this doc points to it.

**`pack.md`**
- **Releases:** GitHub `RJNY/Obtainium-Emulation-Pack`. `latest` via `releases/latest`, or a pinned tag. Assets `obtainium-emulation-pack-v{V}.json` / `obtainium-emulation-pack-dual-screen-v{V}.json`; release assets rather than files on `main`, because they're versioned. Cached by tag; the tag goes in state.
- **Facts at v7.19.0:**
  - 65 standard and 69 dual-screen entries. Dual-screen adds Emulnk, ES-DE Companion, Jarngreipr and Mjolnir, and swaps the Cemu fork under the same id.
  - Web-page sources: Dolphin, DuckStation (a third-party mirror), Eden, Play!, PPSSPP, RetroArch (buildbot), ScummVM; the rest are GitHub.
  - No `allowInsecure`. ES-DE isn't in the pack.
  - Entry fields: `id`, `url`, `author`, `name`, `preferredApkIndex`, `additionalSettings` (a JSON string), `categories`, `overrideSource`, `allowIdChange`.
- **`id` quirk:** not always a package name (RetroArch `487343354`). The installed package comes from the APK manifest and must match the catalog. `allowIdChange: true` means accept and warn.
- **Resolver:** a port of the pack's `scripts/test-apps.py` (Unlicense), covering GitHub, Codeberg and web-page sources: intermediate links, link filter and sort, version extraction.
- **APK choice** (Obtainium `source_provider.dart`, `apk_filter_service.dart`, `apps_provider_install.dart`):
  1. `apkFilterRegEx`, inverted if `invertAPKFilter` is set.
  2. If `autoApkFilterByArch` is set, filter by the device's ABIs in order with the aliases arm64-v8a→aarch64|arm64, armeabi-v7a→armv7|armeabi, x86_64→x64. Keep the first ABI that narrows the list.
  3. `apkUrls[preferredApkIndex]`, clamped to [0, n−1]; a missing value is −1, which becomes 0.
- **Refuses:** unknown source types, unimplemented non-default settings, xapk/apkm/apks, zips.
- **HTTP:** HTTPS only. User-Agent `reap/<ver> (+repo URL)`, replacing the pack's `User-Agent: Obtainium/1.0`. Optional `GITHUB_TOKEN`.

**`install.md`**
- **Device facts read:** getprop identity, ABIs, SDK, GLES, installed packages and versionCodes.
- **Target set:** emulators of enabled systems + `install: true` apps + every `extra-apks/*.apk` (wins over the pack on the same package) + Obtainium.
- **Outcomes:** install / upgrade (higher versionCode) / unchanged / held / newer installed (never downgrade) / blocked (signer mismatch via `pm path` + `adb pull`, minSdk, ABI).
- **Order:** apps, then cores, then the Obtainium import.
- **Grants:** RetroArch all-files access (`appops MANAGE_EXTERNAL_STORAGE`); Obtainium `REQUEST_INSTALL_PACKAGES`.
- **Updates:** versionCode only, because web-page sources use pseudo-versions. `hold`; `updates.apps` / `updates.cores`.
- **Error table:** includes `INSTALL_FAILED_UPDATE_INCOMPATIBLE` (explain, never uninstall) and the low-target-SDK block (report, never bypass).
- **Safety rules:** see feature 10.
- **`var/` layout:**
  - `cache/{packs,apks,cores}`, `devices/<serial>/state.json`, `logs/`;
  - `state.json` holds the pack tag and variant; per app the package, versionCode, source URL and sha256; per core the build and CRC; RetroArch `firstInstallTime`; and the Obtainium import set with when it was sent.

**`retroarch.md`**
- **Source:** cores come from `buildbot.libretro.com/nightly/android/latest/<abi>/` (`config.def.h`: Android uses nightly for every ABI).
- **Index:** `.index-extended` holds `date crc32 file`, with the CRC32 of the extracted `.so` (`task_core_updater.c`).
- **Build choice:** the first build whose `min_gles` is at most `ro.opengles.version >> 16`. `mupen64plus_next` has only `_gles3` and `_gles2`.
- **Procedure:**
  1. Grant all-files access.
  2. Launch RetroArch once, then force-stop it (the cores folder must exist).
  3. For each core:
     - push it to `/data/local/tmp/` and clear logcat;
     - run `am start -n <pkg>/com.retroarch.browser.debug.CoreSideloadActivity --es LIBRETRO <path>`;
     - success is `Running RetroArch with core` under logcat tag `sideload`; errors are on-screen only;
     - force-stop and delete the staged file.

  The activity is exported in stable 1.22.2 (`CoreSideloadActivity.java`).
- **Record:** CRC per core per device, on the computer. It's invalidated when `firstInstallTime` changes; `--reinstall-cores` forces a reinstall.
- **Why not other routes:** `InstalledCoresReceiver` is master-only (2026-03-29) and replies by broadcast ADB can't read; `RetroDocumentsProvider` requires `MANAGE_DOCUMENTS`; shared storage is noexec.
- **Ordering note for later settings revisions:** a sideload starts RetroArch, so configs are written after cores.

**`obtainium.md`**
- **Install and grant:** from `ImranR98/Obtainium` GitHub releases through an inline source entry, package `dev.imranr.obtainium`, then grant `REQUEST_INSTALL_PACKAGES`.
- **Deep links** (`home.dart` `interpretLink`): `add`, `app`, `apps`, `refresh`. `apps` shows one confirmation, then `import()`, which looks up the installed version by `id` (`apps_provider_import_export.dart`). Temporary ids are replaced on Obtainium's own install (`apps_provider_install.dart`).
- **Import:**
  - the pack entries reap installed, with ids rewritten to real packages, plus `Track Only` entries;
  - split above 100,000 B, then `obtainium://refresh`;
  - re-sent only when its contents change, or with `--reimport`;
  - the tap can't be verified.
- **Why not the whole pack:**
  - the pack's `settings` don't travel in a deep link;
  - the encoded size is 110,754 / 117,518 B against the 131,072 B single-argument limit.

  A full import by hand is still possible (pack README).
- **Updates:** Obtainium asks per update for apps ADB installed. The manifest declares `UPDATE_PACKAGES_WITHOUT_USER_ACTION` and `ENFORCE_UPDATE_OWNERSHIP`.

**`devices.md`**
- **Verified:**
  - RP5: SM8250 / snapdragon_865
  - RP Nova: QCS8550 / snapdragon_8_gen_2
  - Pocket DMG: SG8275 / snapdragon_8_gen_2
  - Thor: dual-screen; part number to be confirmed.
- **Identification:** the getprop keys used.
- **Open checks**, each with its consequence if it fails:
  1. getprop identity, including `ro.soc.model`. Empty → add a `board_platforms` fallback.
  2. `/data/local/tmp` readable by RetroArch on all four (seen on the Nova).
  3. The cores folder exists after the first launch.
  4. The Obtainium import shows the installed apps, has no false updates, and the dialog appears on a cold start.
  5. `adb install -r` works after an Obtainium update (Android 14+), and Obtainium prompts per update.
  6. The deep-link size limit.
  7. The appops grants take effect.
  8. WatermelonDS uses both screens on the Thor.

**`cli.md`**
- **Commands:** `devices`, `config show [-d]`, `plan [-d]`, `apply [-d|--all] [--yes] [--reimport] [--reinstall-cores]`, `pack [--resolve]`, `doctor`.
- **Device selection:** `-d <serial|alias>`. With exactly one device connected, it's the default.
- **Exit codes:** 0 converged; 1 a failure; 2 a user action is pending.
- **Workspace:** current directory or `--workspace`, holding `config.yaml`, `extra-apks/` and `var/`. The latter two are never committed.

## 10. Implementation plans: scope of each (details live in the topic docs)

- **impl-00-device-checks:**
  - run the `devices.md` open checks on all four devices;
  - record the results in `devices.md` and `defaults.md` (model match values, part numbers);
  - done when every check has a result.
- **impl-01-foundation:**
  - the package and `reap` CLI skeleton;
  - the device layer and a fake device;
  - the config loader and the built-in data;
  - `devices`, `config show`, `doctor`;
  - add `extra-apks/` to `.gitignore`;
  - tests: all 7 tiers with provenance, validation, chipset lookup.
- **impl-02-pack-and-install:**
  - pack fetch and cache, the resolver and APK choice, downloads, manifest and signer, `extra-apks/`, the target set, outcomes, state;
  - `plan`, `apply`, `pack --resolve`;
  - tests: the resolver against recorded HTTP fixtures (GitHub with `preferredApkIndex`; RetroArch, Dolphin and PPSSPP web pages), ABI choice, manifest parsing, outcome decisions, fake-device apply, and a second plan that comes back empty.
- **impl-03-retroarch-cores:**
  - the index, build choice, sideload, record and invalidation;
  - tests with a fake device's logcat;
  - an opt-in real-device run.
- **impl-04-obtainium:**
  - install, grant, building and splitting the import, refresh, `--reimport`;
  - tests on how the payload is built and split;
  - an opt-in real-device run.

## Built-in data (goes into `defaults.md`)

Every core below was confirmed on the arm64-v8a buildbot index on 2026-10-12. Every standalone app is a pack v7.19.0 entry.

The 49 systems map to defaults as follows (33 RetroArch, 16 standalone).

RetroArch, by core:

| core | systems |
|---|---|
| fbneo | arcade_finalburnneo, snk_neo_geo |
| mame2003_plus | arcade_mame2003plus |
| stella | atari_2600 |
| a5200 | atari_5200 |
| prosystem | atari_7800 |
| virtualjaguar | atari_jaguar |
| handy | atari_lynx |
| bluemsx | cbs_colecovision |
| vice_x64sc | commodore_64 |
| mednafen_supergrafx | nec_supergrafx |
| mednafen_pce_fast | nec_turbografx_16, nec_turbografx_cd |
| mupen64plus_next | nintendo_64 |
| mesen | nintendo_nes, nintendo_famicom_disk_system |
| mgba | nintendo_game_boy_advance |
| gambatte | nintendo_game_boy, nintendo_game_boy_color |
| pokemini | nintendo_pokemon_mini |
| snes9x | nintendo_snes |
| mesen-s | nintendo_super_game_boy |
| mednafen_vb | nintendo_virtual_boy |
| picodrive | sega_32x |
| genesis_plus_gx | sega_cd, sega_game_gear, sega_genesis, sega_master_system, sega_sg_1000 |
| yabasanshiro | sega_saturn |
| neocd | snk_neo_geo_cd |
| mednafen_ngp | snk_neo_geo_pocket, snk_neo_geo_pocket_color |

Standalone, by app:

| app | systems |
|---|---|
| xemu | microsoft_xbox |
| xendroid | microsoft_xbox_360 |
| azahar | nintendo_3ds |
| melonds | nintendo_ds (the Thor uses watermelonds) |
| dolphin | nintendo_gamecube, nintendo_wii |
| eden | nintendo_switch |
| cemu | nintendo_wiiu (the fork comes from the pack variant) |
| pico8 | pico_8 |
| flycast | sega_dreamcast, sega_naomi |
| nethersx2 | sony_playstation_2 |
| aps3e | sony_playstation_3 |
| ppsspp | sony_playstation_portable |
| vita3k | sony_playstation_vita |
| duckstation | sony_playstation |

Where the experimental systems have several pack apps (Xbox, Xbox 360, PS3, PICO-8), the default is one ES-DE already has a launch command for (ES-DE `resources/systems/android/es_systems.xml`).

App catalog (17 apps, pack v7.19.0 IDs):

| app | pack id | package |
|---|---|---|
| retroarch | `487343354` | `com.retroarch.aarch64` |
| duckstation | | `com.github.stenzek.duckstation` |
| nethersx2 | | `xyz.aethersx2.android` |
| aps3e | | `aenu.aps3e` |
| ppsspp | | `org.ppsspp.ppsspp` |
| vita3k | | `org.vita3k.emulator` |
| dolphin | | `org.dolphinemu.dolphinemu` |
| cemu | | `info.cemu.cemu` |
| azahar | | `org.azahar_emu.azahar` |
| melonds | | `me.magnum.melonds` |
| watermelonds | | `me.magnum.melondualds` |
| eden | | `dev.eden.eden_emulator` |
| flycast | | `com.flycast.emulator` |
| xemu | | `com.izzy2lost.x1box` |
| xendroid | | `xendroid.compose` |
| pico8 | | `io.wip.pico8` |
| obtainium | inline GitHub source `ImranR98/Obtainium` | `dev.imranr.obtainium` |

Where the pack id column is empty, the package doubles as the pack id.

Cores: the 24 in the RetroArch table above. `builds` defaults to `[{id: <key>}]`. `mupen64plus_next` lists `_gles3` (min_gles 3), then `_gles2`.

Chipset families:

| family | soc_models | verified devices |
|---|---|---|
| snapdragon_865 | SM8250 | RP5 |
| snapdragon_8_gen_2 | SM8550, QCS8550, SG8275 | RP Nova (QCS8550), Pocket DMG (SG8275), Thor (to be confirmed) |

Device profiles:
- **Thor:** `pack.variant: dual-screen` and `systems.nintendo_ds.emulator: watermelonds`.
- **RP5, RP Nova, Pocket DMG:** verified markers only.
- **Chipset profiles:** none in rev 1.

## Steps after approval

1. Take timestamps from the shell. Create the task file, copy this plan to `plans/2026-10-12-spec-installation.md`, and save the feedback memory with its `MEMORY.md` line.
2. Write `docs/spec.md`.
3. Write the eight topic docs.
4. Write the five implementation plans (writing-plans skill, saved to `plans/`), pointing to the topic docs.
5. Create the project `CLAUDE.md` pointer, unless you say no.
6. Self-review under the global "Reviews" rule:
   - Write down the case set first: 11 features, 7 requirements, 9 docs, 5 plans, 4 devices, 2 chipset families, 2 variants, 49 systems, 17 apps, 24 cores, 7 tiers.
   - Check that every requirement maps to a feature, then a topic doc, then a plan.
   - Check that every fact sits in exactly one topic doc, and that `spec.md` only summarizes and links.
   - Check that every emulator is in the apps table and every core is in the cores table.
   - Report findings per doc with line numbers in the task file, then fix them.
7. Hand over, starting with a "Written for:" line. **No commit:** I'll report what would be committed.
8. Bring the task file to its final state.

## Verification

- Each of the 11 features in `spec.md` has a How, a Why and a link that resolves to an existing doc.
- Running `grep` for `TBD` and `TODO` across `docs/`, `CLAUDE.md` and the new plans finds nothing. Open items exist only in `devices.md`'s open checks.
- The cross-references hold: requirement → feature → topic doc → plan; system → app/core.

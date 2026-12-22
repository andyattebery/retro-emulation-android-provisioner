# WatermelonDS 0.8.1: triage, scanner, accept

## Status: Done
Started: 2026-12-22 14:13 CST · Updated: 2026-12-22 14:22 CST
WatermelonDS's stored scan and mapping are at `0.8.1` (`5545a75`): 151 keys in 10 places. Nothing `plan` tells the user
changed. Committed on `claude/musing-saha-bc383d`, not merged.

## Goal

Bring WatermelonDS's scanner, stored scan and mapping from `0.8.0.rc3` to `0.8.1` (a worker of
`plans/2026-12-22-gc-ps2-rp5.md`). melonDS `2.0.1` must still reproduce its stored scan. Stop before accepting if
anything changes what reap tells the user.

## Triage: 0.8.0.rc3 (`9bd6a0d`) to 0.8.1 (`5545a75`)

Paths are under `app/src/main/java/me/magnum/melonds/`; lines are 0.8.1's.

**What stopped the scanner.** `impl/FileSystemRomsRepository.kt` no longer reads each ROM while it lists a folder. It
builds the `Rom` from the file listing (`parentTreeUri = fileState.parentUri`) and reads the title, icon and hash later,
through `RomMetadataLoader` (`getRomFromUri(rom.uri, rom.parentTreeUri)`). The parent folder still comes from the
listing (`parentUri = currentDirectoryUri`), so the saves rule holds. `impl/emulator/SramProvider.kt` renamed a variable
(`saveExtension` to `extension`) and takes a save folder from its caller.

**How ROM folders are picked and kept: no change.** Same key (`rom_search_dirs`, each pick adds one), same picker, same
persisted grant, same check that the grant is still held. What changed is what they're used for:

| a frontend's launch | 0.8.0.rc3 | 0.8.1 |
|---|---|---|
| a game under a picked folder | opened | opened, matched by its document id (`FileSystemRomsRepository.kt:230-247`, `:297-313`) |
| any other game | a URI the frontend had granted was opened as an unknown ROM (`getRomAtUri`, `getRomFromUri(uri, null)`) | refused: "WatermelonDS could not verify the file in a configured, accessible ROM folder" |
| "Save next to ROM file" off, no saves folder picked | saved beside the ROM | refused: "Choose a save file directory in Settings → Save Files, or enable Save next to ROM file." (`ui/emulator/EmulatorViewModel.kt:822-843`) |

By the source, a pick on `ROMs` and a pick on `ROMs/nds` both satisfy it: the check is a document-id prefix
(`readRomInConfiguredTree`). A pick on `ROMs` also lists every other system's archives.

**Newly marked files,** seven, all parsed:

| file | keeps |
|---|---|
| `MelonDSApplication.kt`, `ui/settings/fragments/RetroAchievementsPreferencesFragment.kt` | `ra_loss_alerts`, whose switch is `persistent="false"`: the code stores it |
| `impl/layout/SinglePanelPresetPreference.kt` | `single_panel_screen_preset_options`, a JSON string |
| `multiplayer/MultiplayerSession.kt`, `MultiplayerActivity.kt`, `MultiplayerDirectNetwork.kt`, `MultiplayerProfile.kt` | a new private file, `watermelon_multiplayer.xml`: `mac`, `permission_prompted`, `direct_network_name`, `symbol`; the profile also reads and writes the firmware nickname, message, colour and birthday |

**The listed unread files that changed** (`di/MelonModule.kt`, `impl/FreedrenoSettings.kt`, and the General, Input, System
and Video fragments) were read again; their reasons still hold. The Video one's now says its DS Lite presets set the
shader's keys. `SettingsBackupManager.restore` writes no key of its own any more, so it is read, not skipped.

**The release rule** needs no change: GitHub flags 0.8.1, 0.8.0, 0.8.0.rc4, rc3 and rc2 as releases and 0.7.0.rcN as
prereleases, and the pack's pick is 0.8.1.

## The report

New: ten keys and one place. Changed: three labels and the version. Gone, Broken: none.

- New keys: `foldable_layout_settings`, `mic_gain`, `ra_loss_alerts`, `same_screen_size`, `screen_gap`,
  `single_panel_screen_preset_options`, and the four in `watermelon_multiplayer.xml`. None matches a setting of reap's.
- New place: `watermelon_multiplayer.xml`, private.
- Labels: `external_display_mode` "Second display", `video_filtering` "Image filter", `video_vulkan_driver_mode`
  "Graphics driver".

## The mapping, line by line at 0.8.1

| line | checked | result |
|---|---|---|
| the five hotkeys | `res/values/strings.xml:602, 603, 611, 612, 1175` | same names |
| Settings > Input > Key mapping | `strings.xml:214, 466, 468`; `res/xml/pref_main.xml:53-54`; `pref_input.xml:6-8` | same path |
| `controls.layout`'s default map | `impl/input/DefaultControllerConfigurationFactory.kt`, identical to rc3 | same |
| `chords: true` | `domain/model/InputConfig.kt`, `ui/emulator/input/InputProcessor.kt`, `ui/inputsetup/`, all identical | same |
| `first_run: nothing` | `ui/romlist/RomListActivity.kt`, `MelonDSApplication.kt`: no new screen, permission request or pick at start | same |
| the picks and their grants | `DirectoryPickerContract.kt`, `UriPermissionManager.kt`, `PreferenceFragmentHelper.kt`, `CustomFirmwarePreferencesFragment.kt`, the BIOS verifier, all identical | same |
| the `saves` fallback, `Android/data/…/saves` | an installed DSiWare title has no parent folder (`ui/romlist/RomListViewModel.kt:557`) | still used, so the place stays |

`plan` for WatermelonDS 0.8.1 on the tests' made-up Nova, before and after the accept: the same lines, without the note
`0.8.1 is newer than its mapping (0.8.0.rc3); written anyway`.

## Decisions

- **Accepted with the scanner change, in one commit,** as scanning.md asks. The scanner reads 0.8.1's shapes only: no
  comparison needs rc3 once 0.8.1 is the reviewed release.
- **The multiplayer keys are parsed, not listed as unread:** they are real keys, and three of the four classes hold
  nothing else.
- **`android.py` changed, in `_route` only.** `MultiplayerProfile.kt` chains its calls on the call that opens the file
  (`getSharedPreferences("watermelon_multiplayer", …).getString("symbol", …)`), across two lines and beside calls on the
  default file. Listing the file as unread would have dropped `symbol`. A chained call now goes to the file its opener
  names; an opener naming a file the scanner doesn't know, and an `.edit` on anything else, are scanner problems. Before,
  such an `.edit` was passed over and an earlier one taken. hakuX's branch changes `code_keys`, `constants` and `Layout`
  and ARMSX2's changes `sweep`, so neither touches these lines.
- **Four classes, one file name:** files that share a role in `named_files` must open the same preferences file.
- **The frontend's launch is pinned** (`frontend_tokens`): the saves rule now has a second copy in the emulator's view
  model, and it's the one an ES-DE launch takes.
- **`mac` and `direct_network_name` aren't secrets:** neither is a password, a token, a stream key or a user name.

## For the orchestrator

- No sentence of the spec's Status paragraph changes.
- No count sentence in the shared docs changes. scanning.md's WatermelonDS row, its cases and defaults.md are done here.
- After hakuX's branch merges, run `uv run reap-scan apps scan watermelonds --reviewed` and the same for `melonds`: that
  branch reads defaults named by constants, which could fill a default either stored scan lacks.

## Progress

- 2026-12-22 14:13 CST: `uv run reap-scan apps scan watermelonds` reproduces the problem: `watermelonds 0.8.1
  (5545a75) against the stored scan (0.8.0.rc3)`, one scanner problem, `FileSystemRomsRepository.kt: a scanned ROM no
  longer has 'fileRomProcessor.getRomFromUri(fileState.uri, fileState.parentUri)'`.
- 2026-12-22 14:22 CST: triage done from shallow clones of both tags; tests written first and seen failing; the scanner reads 0.8.1; the
  report read; accepted. `scan` says No change, `--reviewed` reproduces for WatermelonDS and melonDS. 1216 passed,
  1 skipped on `uv run pytest -q` and on `uv run --isolated --python 3.11 pytest -q`.

## Open / blocked

- Nothing blocks. Device checks and what was left of the deferred lines are in `tasks/backlog.md`, dated 2026-12-22,
  "watermelonds-0-8-1".

# ARMSX2's scanner and mapping: design view before the plan

Written 2026-12-22 from `tasks/2026-12-22-armsx2-research.md` (ARMSX2 `3.0.5`, commit `c1bd6b2`). **Approved by the
user on 2026-12-22 and built:** the run is in `tasks/2026-12-22-armsx2-scanner-run.md`. Revised the same day after the orchestrator's cross-check: decisions 3 and 7,
the shared changes, the device checks' numbers.

## In short

- **ARMSX2 moved its settings.** `PCSX2-Android.ini`, which reap's notes name as its config file, is now an output: the app
  rewrites it from private storage at every game start. Hotkeys and controller binds are private too.
- **So all of reap's ARMSX2 hotkeys and its button layout are set by hand,** as for melonDS and WatermelonDS: `plan` lists
  each one once, with the menu it is in. On the RP5 that is 6 hotkeys. `plan` lists the button layout
  too, but the app's default is already right there.
- **What the scanner adds** is the rest: where memory cards, save states and BIOS files go, picking the ROM folder,
  `data_folder`, and a check on every release that the hotkeys reap names still exist.
- **No schema change and no `format` bump.** The proposed scan and mapping already load and pass reap's own checks.

## Pieces

| piece | owns | new or changed |
|---|---|---|
| `reap.scan.apps.armsx2` | ARMSX2's facts, from named files of its source at a release | new |
| `armsx2.scan.json` | the stored scan: 6 places, 124 keys | new, generated |
| `armsx2.yaml` | the mapping: 7 by-hand routes | new |
| `reap.scan.tree`, `reap.scan.cli` | tell a scanner which release it is reading | small change (Shared changes, 1) |
| `android.sweep`, `reap.scan.gitcache` | fetch only the files a sweep reads | small change (Shared changes, 2) |

It reads its keys from Kotlin with a few fixed patterns, not with `android.py`'s key readers: ARMSX2 has no preference
screens, and most of its keys are built from parts. It does use `android.py`'s sweep.

## What a scan does

```
reap-scan apps scan armsx2
1 newest   the release the pack installs, at its tag's commit                         -> 3.0.5 (c1bd6b2)
2 fetch    shallow, blob-less; only the named files are downloaded
3 scan     input/ControllerMappings.kt   enum SysHotkey  -> 48 hotkeys, each a key and its ".mod" key, with labels
                                         val actions     -> 25 controller binds, with labels and default keycodes
           runtime/MainActivityRuntime.kt -> the preferences file's name; systemDir, romsDirs, bios; the default data
                                             folder; the fixed BIOS folder
           ui/onboarding/*.kt            -> the data and ROM folder pickers and their grants
           ui/memorycards, ui/saves      -> memcards and sstates under the data folder
           config/Settings.kt, native-lib.cpp -> that a game start still pushes settings into PCSX2-Android.ini
           app/build.gradle.kts, tools/build-release-apk.sh -> com.armsx2, github, 37
4 sweep    every Kotlin and Java file the release builds -> any file that touches private preferences and that the
           scanner doesn't list is a problem (decision 7)
5 compare  against the stored scan
```

| fact | if the next release changes it |
|---|---|
| a hotkey or bind | New, Gone or Changed; a line in either list that doesn't fit the pattern is a scanner problem |
| a new file that touches private preferences | scanner problem, until someone reads it and lists it with a reason |
| the pickers, the grants, a folder's name | scanner problem |
| the push into the INI | scanner problem: if it goes, the INI may be writable again and the design should be looked at again |

## The stored scan

Real output of a scratch prototype run on the `3.0.5` source, abridged to 5 of its 124 keys:

```json
{
  "format": 5,
  "app": "armsx2",
  "build": {"package": "com.armsx2", "flavor": "github", "target_sdk": 37},
  "source": {"repository": "https://github.com/ARMSX2/ARMSX2.git", "release": "3.0.5", "commit": "c1bd6b2a6f3f5d1f204aa04a06629ce9177d1fe1"},
  "version": "3.0.5",
  "places": {
    "ARMSX2.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/ARMSX2.xml", "when": "always"}], "moved_by": []},
    "bios": {"kind": "folder", "purpose": "bios", "at": [{"base": "app_external", "path": "bios", "when": "always"}], "moved_by": []},
    "data": {"kind": "folder", "purpose": "data", "at": [{"base": "app_external", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}], "marker": "PCSX2-Android.ini"},
    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "saves": {"kind": "folder", "purpose": "saves", "at": [{"base": "data", "path": "memcards", "when": "always"}], "moved_by": []},
    "states": {"kind": "folder", "purpose": "states", "at": [{"base": "data", "path": "sstates", "when": "always"}], "moved_by": []}
  },
  "input": {"autodetect": "by_keycode", "modifier": null},
  "systems": null,
  "keys": [
    {"file": "ARMSX2.xml", "key": ["pad.fastforwardtoggle.keycode"], "type": "button", "default": "0", "label": "Fast Forward (toggle)"},
    {"file": "ARMSX2.xml", "key": ["pad.fastforwardtoggle.keycode.mod"], "type": "button", "default": "0", "label": "Fast Forward (toggle)"},
    {"file": "ARMSX2.xml", "key": ["pad.map.cross"], "type": "button", "default": "96", "label": "Cross"},
    {"file": "ARMSX2.xml", "key": ["pad.menu.keycode"], "type": "button", "default": "0", "label": "Menu / Pause"},
    {"file": "ARMSX2.xml", "key": ["romsDirs"], "type": "string"}
  ]
}
```

**Left out, and named in the scanner's `beyond`:** the 268 settings inside the one `config.global` string, every other
private key (the stick, gyro and trigger settings beside the hotkeys among them), the INI's keys (decision 2), player 2's and per-game binds, the per-game INIs, and `achievements.ini`, which
holds the RetroAchievements token and which reap must never read or print.

## The mapping

```yaml
first_run: {asks: pick, checked_on: "3.0.5"}
chords: {takes: true, checked_on: "3.0.5"}
settings:
  hotkeys.menu:         {route: by_hand, where: "Settings > Hotkeys: Menu / Pause"}
  hotkeys.save_state:   {route: by_hand, where: "Settings > Hotkeys: Quick Save State"}
  hotkeys.load_state:   {route: by_hand, where: "Settings > Hotkeys: Quick Load State"}
  hotkeys.fast_forward: {route: by_hand, where: "Settings > Hotkeys: Fast Forward (toggle)"}
  hotkeys.exit:         {route: by_hand, where: "Settings > Hotkeys: Close Game & Quit"}
  hotkeys.show_fps:     {route: by_hand, where: "Settings > Hotkeys: Cycle Perf Stats (OSD)"}
  controls.layout:      {route: by_hand, where: "Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle",
                         values: {xbox: "Cross on the south button, Circle east, Square west, Triangle north", nintendo: "Cross on the east button, Circle south, Square north, Triangle west"}}
```

Every setting in `settings.json`:

| setting | how it reaches ARMSX2 | why |
|---|---|---|
| `hotkeys.modifier` | no line; named in each hotkey's instruction (`select + r1`) | each hotkey keeps its own held button; there is no shared modifier key |
| `hotkeys.menu`, `save_state`, `load_state` | by hand | private preferences; the names match |
| `hotkeys.fast_forward` | by hand, the toggle | private; the setting turns fast-forward on and off, and the other hotkey is a hold |
| `hotkeys.exit` | by hand | private; which of four is decision 4 |
| `hotkeys.show_fps` | by hand | private; the hotkey steps through Full, Min, Custom and Off, the closest it has |
| `controls.layout` | by hand | private; `xbox` is already the default on the RP5 and Nova, not on the Thor or Pocket DMG |
| `folders.roms` | the folder picker, listed by `plan` | Android's grant is what gives access; reap reads the grant back |
| `folders.bios` | a note saying where it goes | system files are a later piece; the folder is fixed |
| `folders.saves`, `folders.states` | a note: fixed inside the data folder | decision 5; `data_folder` moves both |
| `device.controller_mode`, `device.storage` | not per app | |

There are no `binds` and no `unbound`: both need a file reap can write. In the app you hold Select, then press the other
button. Select also reaches the game.

**Setup's third choice, the SD card,** moves the data folder to the card's own `Android/data/com.armsx2/files`. It uses no
picker and leaves no grant, only a private key, so reap can't see it: `plan` would go on naming the internal folder for
memory cards and save states. The scanner's `beyond` says so. Internal and Custom folder are both
followed, but not a move back: the app keeps its grant on the folder picked before, and its files stay there, so reap would
go on naming that folder.

## Decisions for you

1. **Set ARMSX2 by hand, or build an import?** ARMSX2 can restore a backup `.zip` that includes its private preferences.
   reap could edit one, but you would export it, let reap change it, then import it, picking the file twice in Android's
   picker, and the zip holds your RetroAchievements token.
   **Recommended:** by hand. It is a one-time job of six hotkeys, and the import route isn't built for any app.
2. **Leave `PCSX2-Android.ini`'s keys out?** The cost: `apps.armsx2.raw` can't set the roughly 200 INI keys the app
   doesn't overwrite, which are mostly debug switches. Storing all of them would let you set another 252 that ARMSX2
   silently undoes. **Recommended:** leave them out; a raw INI key is refused.
3. **ARMSX2 gets `ROMs/ps2`, through the rule Dolphin's design proposes:** one pick for each enabled system an app runs.
   There is nothing to decide here beyond that rule. ARMSX2 adds a reason for it: it scans subfolders and shows any `.iso`
   or `.chd` it can't identify as a PS2 game, so with the whole `ROMs` folder picked, your GameCube and Xbox discs would
   appear in it. Dolphin's step thread builds the rule.
   **Until that merges,** ARMSX2's plan says `pick /storage/emulated/0/ROMs as armsx2's roms folder`. Setting
   `apps.armsx2.settings.folders.roms: ROMs/ps2` in your config makes it name the right folder.
4. **Which exit hotkey?** "Close Game" returns to where the game was started; "Close Game & Quit" leaves ARMSX2. Both ask
   first, and each has a no-confirm twin. **Recommended:** "Close Game & Quit": reap's exit quits RetroArch and PPSSPP
   too, and the question protects against a stray press.
5. **Leave memory cards and save states where the data folder puts them?** Two INI keys would move them for the emulator,
   but ARMSX2's own card and save managers would keep looking in the old place. **Recommended:** leave them. To keep them
   outside `Android/data`, which uninstalling wipes, set `apps.armsx2.data_folder`.
6. **Which release counts as newest?** ARMSX2 tags before it builds and publishes, so the highest tag may not be
   installable yet. **Recommended:** the release the pack picks, as for WatermelonDS. It needs the GitHub API.
7. **Keep the sweep for new settings code?** reap promises that an Android scanner notices any new file that touches
   private preferences. The usual mark, the text `sharedpreferences`, is in only 17 of ARMSX2's files. The rest go through
   one accessor, `MainActivityRuntime.prefs`, and the sweep can look for that too. With both, and one small helper
   (`RecentGamesAccess.prefs`), it catches 81 of the 503 source files in the release at `3.0.5`, and a separate search found no file
   that uses a `prefs` variable and escapes it.
   **Recommended:** keep it. The cost is a list of 81 files, each with a reason, and reading each new one a release
   adds: 10 in `3.0`, 3 more by `3.0.4`, none in `3.0.5`. The promise in `spec.md` stays as it is.

## Enforced by code, or convention

| | |
|---|---|
| **Enforced** | every hotkey and bind line parses; a new file that touches private preferences stops the scan; the stored scan is generated and closed; the mapping fits the scan and the settings list; a rename or removal of a hotkey shows in the next scan's report |
| **Not seen** | a new key in a file already listed; a file that reaches preferences through some new helper that carries none of the marks, or by the accessor written another way. The scanner's `beyond` says both |
| **Enforced, after `accept`** | that each hotkey a by-hand line names is a label in the stored scan: a renamed one is reported as Changed or Gone, not Broken, and the test suite then fails until the text follows |
| **Not enforced** | the menu a by-hand line names. `checked_on` says when someone last looked |
| **Convention** | which hotkey stands for which setting; what is left out; the menu paths |

## Device checks

On the RP5, with the user, during the end-to-end run. None blocks the build. The numbers are the ones
they take in `docs/topics/devices.md`.

19. The menu paths are as written, and holding Select then pressing R2 is captured and works in a game.
20. In the `xbox` arrangement, Cross is on the south button with no change made.
21. After setup, `dumpsys activity permissions` lists the ROM folder, and the data folder if one was picked, under ARMSX2.
22. With `data_folder` set, setup's "Custom folder" takes it, and `PCSX2-Android.ini` appears in it.
23. A BIOS that adb puts in `Android/data/com.armsx2/files/bios` shows in the app's BIOS Location screen. Setup's BIOS page
    still has to be passed, and it only takes a folder you pick.
24. The installed version name is `3.0.5`, with no suffix.

## Tasks, once approved

| # | task | size |
|---|---|---|
| 1 | Docs first: ARMSX2's own rows, the sweep's fetch, device checks 19 to 24 | small |
| 2 | Give a scanner its release's name; fetch only the files a sweep reads | small |
| 3 | `armsx2.py`, with its list of 81 swept files and a reason for each, and tests on a made-up source tree | medium |
| 4 | Accept the scan; write the mapping; shipped-data tests | small |
| 5 | Review, both test suites, backlog | small |

## Shared changes

What this design needs outside its own new files. **Stored-scan schema: no change, no `format` bump. Mapping schema: no
change. Format handlers and encoders: none.**

1. **A scanner needs the release's name** (`scan/tree.py`, `scan/cli.py`). ARMSX2's source names no version (its build file
   says a stale `2.6.1`); the APK's version is the tag. `scanner.scan(tree)` isn't told the tag. Proposed: `Tree` gets a
   `release`, set where the CLI makes the `GitTree`. Other scanners ignore it. This thread owns it.
2. **A sweep fetches only what it reads** (`android.sweep`, `scan/tree.py`, `scan/gitcache.py`). Today the first listing
   fetches the whole commit: 408 MB for ARMSX2, a full PCSX2 tree, where a scan of it needs about 2 MB. Proposed: listing fetches
   nothing, and the sweep asks for the files it is about to read, in one go. Tried on ARMSX2: the scan's
   whole cache is 2.4 MB. The rule that a file missing afterwards stops the scan stays. It changes no result for melonDS or WatermelonDS,
   which their reviewed scans will show. **hakuX's design uses the sweep too.** This thread can own it.
3. **`android.Layout`'s preference-screen fields get defaults.** ARMSX2 has no such screens; the sweep needs only
   `settings`. hakuX's design asks for the same, so whichever builds first adds it.
4. **`SCANNERS`** in `scan/apps/__init__.py` gains `armsx2`.
5. **Reused as they are:** `release.pack_release` (decision 6), `cpp.find`, `KEYCODES` in `reap.scan.models`.
6. **Docs.** This thread edits only ARMSX2's own rows in `scanning.md` (Starting facts, the release rule), the sentences
   on how a sweep fetches, and `devices.md`'s checks 19 to 24. The sentences it wants elsewhere are in its task file, for
   the orchestrator to write at the merge.

**No longer here:** the ROM folder rule. Dolphin's step thread owns it (decision 3).

**Considered and dropped:** a key on by-hand routes, so a renamed hotkey would be Broken. The report already shows it as
Changed or Gone, and nothing reap writes depends on it.

**For the system-files design:** ARMSX2's BIOS folder is fixed at `Android/data/com.armsx2/files/bios`, wherever its data
folder is. It accepts any file name, 4 to 8 MiB, checked by content, so the scan's `holds` (which needs names) can't
describe it. Setup demands a BIOS folder picked by hand and copies from it, so pointing you at `folders.bios` may be the
simplest route. **There may be a better one:** when a valid BIOS is already in that folder and the app is started with a
game, as a frontend does, ARMSX2 counts itself set up and skips the wizard (`adoptPreparedSetup`,
`MainActivityRuntime.kt:2111-2134`). It was written for launchers that prepare the install. Device check 23 covers it.

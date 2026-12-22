# hakuX's scanner and mapping: design view before the plan

Written 2026-12-22 and revised the same day after the orchestrator's cross-check, from
`tasks/2026-12-22-hakux-research.md` (hakuX `v1.3.0`, commit `a90f01ee`). hakuX is the default
Xbox app. This view says what its scan holds, what reap can and can't set in it, and what you need to decide. The
implementation plan follows your answers.

**In short:** hakuX keeps every setting in private storage, so reap can write none of them. It gets a scan, a mapping
with one by-hand line, and one folder for you to pick. It needs no BIOS. The work is small, with one exception that
reaches past hakuX: reap tells you to pick the wrong ROM folder.

## Found on the way

1. **reap asks for the wrong ROM folder, for hakuX and for apps already shipped.** `plan` says to pick `ROMs`. By ES-DE's
   guide, it then can't start a game in the app, because it hands over a link that only works when you picked that
   system's own folder, `ROMs/xbox` (`ANDROID.md:49`). hakuX opens the link as given. No device has confirmed it yet. melonDS,
   WatermelonDS and DuckStation get the same wrong instruction today, and PPSSPP gets none where ES-DE says one is
   needed. This is decision 1.
2. **hakuX needs no BIOS.** The goal's plan assumed Xbox can't start without one. That holds for xemu. hakuX replaced
   xemu's core at v1.0.0 and says "No BIOS, MCPX ROM or hard disk image is needed" (`README.md:26`). The system-files
   design has one app fewer to serve.
3. **Nothing about Xemu carries over.** hakuX shares only the name of its preferences file. `xemu.toml`, the three
   picked BIOS files and the disk image are gone.

## Pieces

```
reap.scan (maintainers only)                         reap.appdata: format 5, unchanged
────────────────────────────                         ─────────────────────────────────
apps/android.py    + a default given by a constant    src/reap/data/apps/
apps/hakux.py      new: its Spec, build, places,         hakux.scan.json   ◀── accept
                   input; uses android.py                hakux.yaml        ◀── you review, accept stamps it
apps/__init__.py   + one line
```

| piece | owns |
|---|---|
| `reap.scan.apps.hakux` | where hakuX is, its release rule, which files it reads and which it leaves, its build, places and input |
| `reap.scan.apps.android` | reading keys from Kotlin and sweeping for files nobody listed. It already reads hakuX; it gains two small things |
| `hakux.scan.json` | 35 keys and 4 places |
| `hakux.yaml` | one route, what the first run asks, and the reviewed release |

## A scan, step by step

```
reap-scan apps scan hakux
1 newest     the release the pack installs                       -> v1.3.0 (a90f01ee)
2 fetch      that commit's files, in one go
3 scan       android/app/build.gradle.kts                        -> package, target SDK 36, version 1.3.0; no flavor
             data/AppPrefs.kt, NativeCoreActivity.kt             -> 35 keys, with their types and defaults
             ui/setup/SetupScreen.kt, data/Storage.kt            -> the games folder: picked, and the pick kept by Android
             data/hdd/HddStore.kt, data/hdd/XboxHdd.kt           -> saves
             data/SaveStateStore.kt                              -> save states
             data/Controllers.kt                                 -> buttons read by keycode
             the sweep: every Kotlin and Java file in the build  -> any other file that touches preferences is a problem
4 compare    against the stored scan
5 accept     writes hakux.scan.json and the mapping's reviewed line
```

Four files touch preferences and aren't read, each listed with its reason: per-game overrides (their keys are built
from the game's ID), the one-time migration from 0.3.x, the old mods file, and SDL's device counter.

## The stored scan

This comes from a prototype run on the refactor branch (`752d881`), not from my notes. It passes reap's own loader. Keys
are abridged here; there are 35.

```json
{
  "format": 5,
  "app": "hakux",
  "build": {"package": "com.rfandango.haku_x", "flavor": null, "target_sdk": 36},
  "source": {"repository": "https://github.com/rfandango/hakuX.git", "release": "v1.3.0", "commit": "a90f01ee4629977b36a76175cbd781d383056293"},
  "version": "1.3.0",
  "places": {
    "roms": {"kind": "folder", "purpose": "roms", "at": [{"base": "none", "when": "always"}], "moved_by": [{"by": "picker", "kept": "grant"}]},
    "saves": {"kind": "folder", "purpose": "saves", "at": [{"base": "private", "path": "files/native/hdd/Partition1/UDATA", "when": "always"}], "moved_by": []},
    "states": {"kind": "folder", "purpose": "states", "at": [{"base": "private", "path": "files/native/states", "when": "always"}], "moved_by": []},
    "x1box_prefs.xml": {"kind": "file", "format": "preferences", "keys_from": "own", "at": [{"base": "private", "path": "shared_prefs/x1box_prefs.xml", "when": "always"}], "moved_by": []}
  },
  "input": {"autodetect": "by_keycode", "modifier": null},
  "systems": null,
  "keys": [
    {"file": "x1box_prefs.xml", "key": ["aspect_ratio"], "type": "string", "default": "auto"},
    {"file": "x1box_prefs.xml", "key": ["gamesFolders"], "type": "string"},
    {"file": "x1box_prefs.xml", "key": ["render_scale"], "type": "int", "default": "1"},
    {"file": "x1box_prefs.xml", "key": ["show_fps"], "type": "bool", "default": "true"}
  ]
}
```

There is no `data` place, because hakuX's data folder can't move, so it takes no `data_folder`. There is no `bios`
place, because it needs none (decision 3).

## The mapping

```yaml
# hakux's mapping (docs/topics/scanning.md#the-two-files-for-each-app).
reviewed: {"release": "v1.3.0", "commit": "a90f01ee4629977b36a76175cbd781d383056293", "version": "1.3.0"}
first_run: {asks: pick, checked_on: "1.3.0"}
settings:
  controls.layout:      {route: by_hand, where: "Settings > Physical controllers > your controller; tap Swap A/B and X/Y if it isn't already",
                         values: {xbox: "A on the south button, B east, X west, Y north", nintendo: "A on the east button, B south, X north, Y west"}}
```

Every setting in `settings.json` that applies to an app, 12 of the 14:

| setting | what hakuX has | route |
|---|---|---|
| `hotkeys.modifier` | no modifier | none |
| `hotkeys.menu` | the menu always opens on Back, or on a Guide button; it can't be moved to another button | none |
| `hotkeys.save_state`, `hotkeys.load_state` | only in the menu, each with a slot to choose | none |
| `hotkeys.fast_forward` | no such action; "uncapped" is a switch in Settings | none |
| `hotkeys.exit` | only in the menu | none |
| `hotkeys.show_fps` | a switch in Settings, on by default; no button | none |
| `controls.layout` | a button map per controller, in a private file, with one "Swap A/B and X/Y" action | **by hand** |
| `folders.roms` | a games folder picked in Android's picker | no line needed: `plan` lists the pick |
| `folders.bios` | not needed | none |
| `folders.saves`, `folders.states` | fixed, in private storage | none; `plan` says it can't see them |

`controls.layout` is by hand because the button map is in `files/controllers.json`, in private storage adb can't write.
On the RP5 and the Nova in the Xbox arrangement hakuX's own defaults are already right for all 24 controls, so you only
confirm it. On the Thor and the Pocket DMG you tap Swap.

What `plan` prints on a fresh RP5, from the real settings step with the prototype's files:

```
  by hand          hakux          controls.layout: Settings > Physical controllers > your controller; tap Swap A/B and X/Y if it isn't already = A on the south button, B east, X west, Y north
  pick             hakux          pick /storage/emulated/0/ROMs as hakux's roms folder        <- wrong folder: decision 1 makes it ROMs/xbox
  note             hakux: no hotkey keys
  note             hakux keeps its saves in a folder reap can't see
  note             hakux keeps its states in a folder reap can't see
```

After `apply`, a second `plan` lists nothing.

## Decisions for you

1. **Which ROM folder an app is told to pick.** Today it's `folders.roms` itself, and ES-DE then can't start games in
   apps that use Android's picker. The rule proposed for every app: one pick for each enabled system the app runs, and
   a frontend keeps the root. hakuX's stake is `ROMs/xbox`. **Recommended:** yes. The orchestrator found
   Dolphin's and ARMSX2's designs asking for it too, and the Dolphin step thread builds it if you approve. This thread only checks the result.
   - **Until it merges,** `plan` prints `pick /storage/emulated/0/ROMs as hakux's roms folder`. That is the wrong
     folder: hakuX accepts it, but its library lists other systems' images as Xbox games and, by ES-DE's guide, ES-DE
     can't start a game in it (check 40).
   - **Meanwhile,** `apps: {hakux: {settings: {folders: {roms: ROMs/xbox}}}}` in your config makes `plan` print the right
     folder.
   - **After it merges,** `plan` lists the right pick once more for anyone who had picked `ROMs`. I checked that on the
     fake RP5.
   - So the rule has to be in before the end-to-end run on the RP5. It doesn't have to be in before hakuX's scanner.
2. **`controls.layout` by hand, or no line?** **Recommended:** by hand. Without the line `plan` says hakuX can't take
   the setting, and on the Thor and the Pocket DMG the buttons are silently the other way round. The cost is one
   instruction on the RP5 for something that is already right.
3. **Leave the BIOS out of hakuX's scan?** It can use three console dumps, only to bring in saves from a real Xbox or
   xemu. **Recommended:** leave them out. With a `bios` place, `plan` would say hakuX "expects its system files", which
   is false. The facts, with a folder adb can use to supply them, are in the research (E.6).
4. **The scan's details.** **Recommended:** all 35 keys, as the source types them. Settings with a fixed set of values
   (aspect ratio, network, language) stay text, because the source has no list of the values a scanner could trust. No
   labels, because the source ties none to a key. Per-game overrides are left out, as melonDS's are.

**Settled, not a question: the release rule.** The scan reads the release the pack installs (`release.pack_release`,
entry `com.rfandango.haku_x`), as WatermelonDS's does and as ARMSX2's and Flycast's designs do. I first recommended the
highest `vN.N.N` tag, because git alone can read it. Nothing about hakuX makes that rule the better one:
- both rules pick `v1.3.0` today (run against pack v9.0.0), and all 10 of its tags have a release with an APK, so its
  history doesn't choose between them;
- the pack's rule reads what reap installs. A tag pushed before its APK, a prerelease or a withdrawn release would fool
  the tag rule. Each of hakuX's `v` releases was published up to 37 minutes after its commit;
- the cost is a request to GitHub's API and the pack file on each scan, which WatermelonDS's scan already makes.

## Shared changes

What this design needs outside its own new files.

| area | change |
|---|---|
| **Stored-scan schema** | none. No `format` bump, nothing re-accepted |
| **Mapping schema** | none |
| **Generic Android readers** (`scan/apps/android.py`, after the split) | one: `code_keys` takes a getter's default from a constant (`getString(KEY_THEME, THEME_SYSTEM)`), `Int` constants included. Without it 8 of the 35 keys lose their default. Tried in scratch: melonDS (60 keys) and WatermelonDS (141) still reproduce their stored scans exactly |
| | two: `Layout`'s preference-screen fields (`java`, `main_screen`, `screen_dirs`, `arrays`, `strings`, `values`) get defaults, since an app without such screens has nothing to put there |
| | `sweep` isn't touched. It already reads hakuX, whose Gradle project is under `android/`. The refactor's record says no test covers that case, so hakuX's scanner test will |
| **`src/reap/settings/`** | none. Decision 1's rule changes this, and it belongs to the Dolphin step thread |
| **Format handlers, encoders** | none |
| **Scanner registry** (`scan/apps/__init__.py`) | one line; each of the four designs adds one |
| **Docs, this thread's own rows** | `scanning.md`: hakuX's row in Starting facts (Xemu's stays) and its line among the cases under Places. `devices.md`: checks 40 to 45 |
| **Docs, sentences for the orchestrator** | `spec.md`'s Status, the Starting facts count, `architecture.md`'s `scan/apps/` and test rows, and two lists of apps in `writing.md`. The wording is in the research file, under "For the merge" |
| **Tests** | three in `tests/test_settings_step.py`. The shipped-data tests find a new app by themselves |

## Enforced by code, or convention

| | how |
|---|---|
| **Enforced on every scan** | every key is named by a constant or a literal, or the scan stops; a new file that touches preferences stops it, and so does a new module or source set; each place and the keycode defaults rest on a line of source that has to be there; product flavors, or a version that isn't a literal, stop it |
| **Enforced on every load** | the mapping names a real setting and gives a text for both layouts; the scan is in the form `accept` writes |
| **Not seen** | the button map and the on-screen layout are plain private files with no mark to sweep for; the by-hand line names no key, so if a release renames the screen or the Swap action, the text goes stale until someone follows it |
| **Convention** | the four unread files' reasons; the release rule's trust in GitHub's prerelease flag; `first_run`, read in the source and not yet on a device; that the release APK, which its author builds by hand, matches its tag |

## Device checks

They take numbers 40 to 45 in `devices.md`.

40. With `ROMs/xbox` picked, an Xbox game starts from ES-DE. With `ROMs` picked instead, it doesn't. This is the check
    decision 1 rests on, and nobody has seen it on a device.
41. Android's grant list shows hakuX's picked folder, so a second `plan` stops asking.
42. On the RP5 in the Xbox arrangement, A is on the south button with nothing changed (Settings > Physical controllers >
    the pad > Test).
43. The first start on the wiped RP5 shows only the setup screen, then perhaps one dialog recommending a Turnip GPU
    driver.
44. Starting a game from ES-DE before hakuX's setup opens the setup instead of the game.
45. The RP5's Back button opens hakuX's menu in a game.

## Tasks

| # | task | size | waits on |
|---|---|---|---|
| 1 | `code_keys` reads a constant default and `Layout`'s screen fields get defaults, with tests; melonDS and WatermelonDS reproduce | small: about 25 lines | the refactor merged |
| 2 | `hakux.py` and its tests on a made-up tree | medium: about 120 lines, and as much again in tests | 1 |
| 3 | `accept`, the mapping, the shipped-data tests, and a step test of what `plan` prints | small | 2, and the catalog change merged |
| 4 | docs: this thread's own rows | small | 3 |

Decision 1's rule isn't in this list. The RP5's end-to-end run needs both it and these four.

## Decisions put to the user, and the answers

The user, 2026-12-22, on this design with the four others: "Approve as recommended". So: (1) the general ROM-folder rule,
built by the Dolphin step thread; (2) `controls.layout` by hand; (3) no `bios` place; (4) all 35 keys, fixed choices as
text, no labels, no per-game overrides. The release rule is the pack's. The implementation plan is
`plans/2026-12-22-hakux-scanner.md`.

**Changed while planning,** none of it a decision above:
- **The scan is stricter than "Enforced" says.** It also refuses a second preferences file in the settings class or the
  core's activity, a line a place rests on that gained a fallback, and a new file that uses DataStore.
- **Task 1 reads constants more strictly** for keys and file names too, not only for defaults: one that is commented out,
  built from others or set to two values doesn't count. melonDS and WatermelonDS still reproduce.
- **The shipped-data tests need no change.** They find a new app by themselves.

**Changed in the final review:** the by-hand text for `controls.layout`. "Tap Swap if it isn't already" gave no way to tell,
and hakuX's button list shows keycode letters, which read wrong on the Nova. It now says `Settings > Physical
controllers > your controller (check with Test, change with Swap A/B and X/Y)`. Decision 2 stands.

# Writing settings

This doc covers how `reap plan` and `reap apply` write the settings you declared
([settings.md](settings.md)), following each app's mapping ([scanning.md](scanning.md)).

## The settings step

The settings step runs after the cores step and before the Obtainium import
([install.md](install.md#order-of-an-apply)):

- **After the cores step:** a core sideload starts RetroArch, and RetroArch rewrites `retroarch.cfg`
  when it exits normally ([retroarch.md](retroarch.md#note-for-the-settings-revisions)). Settings
  written before then could be lost.
- **Before the Obtainium import:** the import stays last, so that nothing reap starts afterwards covers
  its dialog.

Like every step, it plans from the device as it is, and checks again at apply time
([architecture.md](../architecture.md#steps)). An app installed in the same run may have no config
files until its first run ([Files that don't exist yet](#files-that-dont-exist-yet)).

Within the step:

1. **The controller mode** is set first, because the apps' binds depend on the arrangement.
2. **Each app with a mapping** that the device has once the apps step has run follows, in the apps
   step's order: catalog order, then extra APKs by file name, an extra under the catalog app's name it
   takes ([install.md](install.md#package-identity)), then the source apps, such as Obtainium. A blocked
   app is skipped. For each app, in this order:
   1. **Build:** whether the installed build is the one its stored scan describes. Another build gets a
      note, and is written to anyway ([The file route](#the-file-route)).
   2. **Access:** what the app can reach on this device ([install.md](install.md#storage-access)).
      - `plan` predicts it from the APK and from the grants step's plan;
      - `apply` reads it from the device, after the apps and grants steps have run.
   3. **Places:** where each of its places is now ([Where a place is now](#where-a-place-is-now)).
   4. **Read:** each file over adb, as it is. `apply` closes the app first and reads it again
      ([Closing an app](#closing-an-app)).
   5. **Changes:** each setting by its mapping's route, in the mapping's order, and each folder by
      [Moving a place to your folder](#moving-a-place-to-your-folder).
   6. **Write,** in `apply` only: the managed keys, then a read-back. An instruction is listed once for
      each text ([What reap records](#what-reap-records)).

   Steps 1 to 5 only read the device and work out changes, so `plan` runs them too; only `apply` writes.
   A failure in one app stops that app only.

`apply` works each app out again from the device as it is then, which decides the values, and keeps to
the files and instructions the plan listed, so you see every change first. A file or an instruction the
plan didn't list fails with "not in the plan; run plan again", and nothing is written for it. An app the
plan listed that is no longer installed gets one failed outcome.

`plan` warns, in one line naming them, which apps `apply` closes ([Closing an app](#closing-an-app)), so
that a game left open in one is saved first: an app with a file to write, one whose first run `apply`
launches, or, with `--move-files`, one whose files it moves. An app whose files wait for a first run that
needs you closes nothing.

What `plan` prints for the step, in the column style of every step (an action, the app, then the detail):

```
  controller mode  xbox           system flip_button_layout: 0 -> 1
  set              retroarch      retroarch.cfg    input_enable_hotkey_btn        (absent) -> '109'
  set              esde           es_settings.xml  InputSwapButtons               'false' -> 'true'
  warning          retroarch      2 items in /storage/emulated/0/RetroArch/saves won't be seen after the change; `reap apply --move-files` moves them
  pick             ppsspp         pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder
  by hand          melonds        controls.layout: Settings > Input > Key mapping: A, B, X, Y = A on the south button, B east, X west, Y north
  warning          writing settings closes retroarch and esde: save any game in progress first
  note             esde: no hotkey keys
```

- **`controller mode`:** the mode, then the switch's table and key, as read and as wanted.
- **`set`:** one managed key: the app, the file, the key path (sections joined by `/`, as in
  `ControlMapping/Pause`), and the value in the file, or `(absent)`, then the wanted value. A secret key
  prints `(secret)` on both sides.
- **`move`:** with `--move-files`, the items `apply` moves from a folder a place leaves to the new one
  ([Moving files when a folder changes](#moving-files-when-a-folder-changes)), in place of that folder's
  warning.
- **`pick`:** an instruction to pick a folder in the app's picker; reap creates the folder first.
- **`by hand`:** any other instruction.
- **`warning`:** for an app, the items left in a folder a place leaves; for the step, once, the apps
  `apply` closes.
- **`note`** and **`problem`:** as for every step. A problem stops only what it names: a file, or an app.

## The controller mode

`device.controller_mode` ([settings.md](settings.md#controls)) is applied through the switch in the
model's controller facts, `controller.switch`: a settings table, a key, and the key's value for each
arrangement ([devices.md](devices.md#controllers)):

- **`plan`** reads the switch with `settings get` and lists a change when it differs. A fresh device
  whose key was never written prints `null`, and text that is neither of the switch's values says nothing
  about the arrangement either: both count as a change, so `apply` writes the key.
- **`apply`** sets it with `settings put`, then reads it back; a value that didn't take fails the mode.
  On the Nova, the RP5 and the Thor, that's `settings put system flip_button_layout 1` for `xbox` and
  `0` for `retro`.
- **A model with one arrangement,** such as the Pocket DMG, has no switch (`controller.switch` is
  `null`); the probe names that arrangement `xbox`. A value that doesn't match the model's one
  arrangement gets a note, not a failure, and the binds use that one arrangement.
- **A model with no controller facts** (no `controller` in its profile) gets a note, and its apps get no
  binds ([Controller binds](#controller-binds)).

## Routes

Each setting reaches its app by the route its mapping names:

| route | `plan` | `apply` |
|---|---|---|
| **file** | reads the file over adb and lists each managed key, old → new | closes the app, writes only the managed keys, then reads the file back |
| **app import** | lists the import the first time, then only when a value in it changes | writes the import file to shared storage, then starts the import, or asks you to tap Import in the app |
| **automation** | lists the actions the first time, then only when the value changes | runs the mapping's actions over adb (`input`, `uiautomator`) |
| **by hand** | lists the setting, its value and where it is in the app, the first time and then only when that text changes | nothing on the device. The outcome is pending until you do it |

The app import and automation routes aren't built yet: a setting on one gets a note, `<app> <setting>:
the <route> route isn't built`, and nothing else. No shipped mapping uses either.

A route that waits on you makes `apply` exit 2 ([cli.md](cli.md#exit-codes)).

### The file route

1. **Check the build.** The facts describe the build in the stored scan's `build`. If the installed app's
   target SDK, from `dumpsys package`, differs from the stored scan's `build.target_sdk`, it's another
   build, such as RetroArch's Play Store build under the same package. reap writes anyway, and `plan`
   names both builds (`<app>: installed build targets SDK <n>, the facts describe SDK <m>; written
   anyway`), as it does for a newer version ([When the app is newer than its
   mapping](#when-the-app-is-newer-than-its-mapping)). Its places still hold, because where each is
   follows what the app can reach on this device. A stored scan with no `build.target_sdk` checks nothing.
2. **Find the file.** An app's file is a place, so it's wherever
   [Where a place is now](#where-a-place-is-now) finds it. Where it's under a data folder whose pick is
   still to come, it waits for the pick ([Files that don't exist yet](#files-that-dont-exist-yet)).
   If it's nowhere, and the first run doesn't create it ([Files that don't exist
   yet](#files-that-dont-exist-yet)), the outcome says where reap looked, and asks you to set that app's
   `data_folder` to where its data is. If its data folder is in two places, the outcome names both, and
   reap changes neither.
3. **Read it** with `adb exec-out cat`, which copes with any bytes, after a `[ -f ] && [ -r ]` check, so
   that a file that isn't there is told apart from one that can't be read without relying on
   `exec-out`'s exit status. A file that is there but can't be read is that file's problem, never
   "absent". Parse it with the handler for its format ([Encoders and formats](#encoders-and-formats)).
4. **Compare.** Each managed key's wanted value, after encoding, is compared with the one in the file.
   A key the file doesn't hold compares as the stored key's `default` where it has one, else, for a
   `button` or `binding` key, as the mapping's `unbound`, else as different from any value. So PPSSPP,
   which drops an unbound name from `controls.ini` when it saves, and RetroArch's unset binds both settle.
   `plan` lists every key that differs. A secret key's values print as `(secret)`.
5. **Write it,** in `apply`:
   1. check that what the plan predicted still holds: the app is installed and the file is still
      there;
   2. close the app ([Closing an app](#closing-an-app)), then read the file again, since closing can
      rewrite it;
   3. keep the original on the computer, if reap hasn't kept one for this file yet
      ([What reap records](#what-reap-records));
   4. push the new file next to the old one as `<file>.reap-tmp`, then copy its contents into the old file
      and remove the copy. The file keeps the app's owner and mode. In an app's `Android/data` folder a
      file adb creates belongs to the shell user, and the app couldn't write it back: RetroArch's
      `retroarch.cfg` on the Nova (check 13 in [devices.md](devices.md#open-checks)); files in shared
      storage weren't checked. A file reap can't write into fails, and is never replaced. The app is
      closed while this happens;
   5. read it back and compare it with the bytes written. A difference fails that file's settings, and
      the outcome names the first managed key that didn't read back, or says the other bytes differ.

Only the managed keys change. In a line-based format (RetroArch's cfg, INI), every other line stays as
it was. In a structured format (XML, YAML, TOML), every other key keeps its value.

A key whose stored scan says `saved: false` is one the app reads but never writes back. Where its file's
`keeps_foreign` is `true` (PPSSPP loads the file before saving and changes only its own keys), a value reap
writes lasts. Where it is `false` or not stated (ES-DE rewrites the file from its own state), the value
lasts only until the app next saves: reap writes it like any other key, and `plan` notes it, so a second
`plan` may list it again.

### The other routes

- **app import** (not built yet): the mapping names the import file and how the import starts. reap writes
  the file where the app imports from, then starts the import through an intent the app exports, when it
  has one. Otherwise `apply` asks you to tap Import, and says where.
- **automation** (not built yet): the mapping holds the actions. reap runs them, then checks the screen,
  through `uiautomator dump`, where the actions name what to look for. A setting reap can't see afterwards
  is reported as unverified.
- **by hand:** reap tells you the value and where it is in the app, as `<setting>: <where> = <value>`
  (for a hotkey on an app that takes chords, `<modifier> + <button>`), and records that it did.
- **every setting by hand:** an app whose mapping says `by_hand` (DuckStation, NetherSX2: no public source, no
  stored scan yet) gets no file read and no build check; `plan` lists each setting's value once, as
  `<setting> = <value>, <where>`, and records it as for a by-hand route. A wanted emulator (an app a system
  names as its `emulator`) with no mapping at all gets one note: `<app>: reap has no facts about its
  settings`. Any other app with no mapping, such as Obtainium, gets none.

reap can't read a setting from private storage, so for these routes it records the instruction it listed,
and lists it again only when that text changes ([What reap records](#what-reap-records)). That keeps a
second `plan` empty.

### Files that don't exist yet

An app may create its files only on its first run, and some only when they're closed: Cemu
writes `settings.xml` on exit, not at first launch (from the earlier project).

For a file that isn't there, `plan` lists every managed key as `(absent) -> <value>`. What `apply` does
follows the mapping's `first_run.asks`:

- **The first run needs no taps:** `apply` launches the app once, before it writes any of that app's
  files, gives it a few seconds, closes it ([Closing an app](#closing-an-app)), and checks for the file.
  `plan` notes that it will. If the file still isn't there, the outcome is pending and asks you to open the
  app once and leave it.
- **The first run needs you,** such as PPSSPP's folder pick on Android 11+: nothing is launched or closed,
  and the outcome is pending and asks you to open the app once and leave it. Where the pick that comes
  first is the data folder's, `plan` lists the pick instead, and notes that the file's settings follow on a
  later run. Where the app is installed in this run and reap can't place its data folder yet (PPSSPP with
  no `data_folder`), `plan` notes `<app>: its first run asks you to pick a folder; its settings follow on
  the next run` (`tap through its setup`, for a first run that needs you for anything but a pick), and the
  outcome is pending with the same text. In each case, they follow once the app has made the file.

### Closing an app

In `apply`, before reap writes an app's files, or moves them with `--move-files`, it closes the app gently,
once; an app whose first run needs no taps is launched once first, then closed the same way. A file waiting
for a first run that needs you closes nothing. `plan` changes nothing, so it reads files as they are and closes nothing. `apply` reads each file
again once the app is closed.

The gentle close:

1. It sends the app to the background with the Home key. The app then runs what it runs when you leave
   it, which is when many apps save.
2. It waits a few seconds.
3. It force-stops the app, so that nothing is running while reap writes.

A force-stop on its own skips the app's own saving, so a file written on exit would never appear. Whether
going to the background is enough for Cemu is open check 11 in [devices.md](devices.md#open-checks).

## Places

Every folder and file reap finds or changes is a place of its app ([scanning.md](scanning.md#places)).
Three rules use a place's facts, the same way for every app.

### What the app can reach

On each device, reap works out what the app can read and write by path, on each volume
([install.md](install.md#storage-access)). A folder you pick in the app's picker is readable and writable
through the pick, on either volume. The app's own folders always are.

### Where a place is now

- **Fixed, or moved only by a launcher:** its `at`, taking the first alternative whose `when` holds
  on this device. reap keeps every launcher it sets up passing what the app's own launcher passes. For
  example, RetroArch's icon and ES-DE both pass `Android/data/<pkg>/files/retroarch.cfg` as `CONFIGFILE`.
- **Beside the ROM for games under the ROM place** (`beside_rom`, `when: in_roms`): each game's own folder
  for a game under the app's `roms` place, and the next alternative for any other game. `plan` says both:
  `<app> keeps <purpose> for a game under its ROM folder beside the game; <folder> for the rest`, with `a
  folder it picks` where reap can't place the rest.
- **Moved by a key reap can read:** that key's value; a relative one is under the data folder. A key that
  is empty, at its stored `default`, or RetroArch's `default` leaves the place to its other movers and its
  `at`.
- **Moved by the picker, with the pick in a key reap can read:** the URI, decoded.
- **Moved by the picker, with the pick in Android's grant table** (`kept: grant`): the picked folder, read
  from `dumpsys activity permissions` for the app's uid ([devices.md](devices.md#open-checks), check 15).
  Where the app holds more than one grant, reap tells which grant is which place:
  - **a grant on the folder you set for the place's purpose** (or on your `data_folder`, for the data
    place) is that place, so the common case, you picked what `plan` told you to, needs no marker;
  - **otherwise the one grant holding the place's `marker`:** ES-DE's data folder holds
    `settings/es_settings.xml`, its ROM folder `.nomedia`;
  - **otherwise reap can't name it** (melonDS's `roms`, `saves` and `bios_ds` have no marker): the place is
    at its `at` where one holds here, else reap looks for its marker as for a place moved privately (below).
    Unless that finds your folder, the pick is listed as an instruction, once for each text, and recorded.

  Where the place is a set of folders, each pick adding one (WatermelonDS's ROM folders), reap treats it as
  one folder for now: the grant on your folder is it. Listing every other grant as a candidate ROM folder,
  which would include a picked folder reap doesn't track (WatermelonDS's DLDI SD card, shader, screenshot
  and WFC settings folders), isn't built.
- **Moved privately,** by a `preference`, a `first_run` pick, or the picker with the pick kept privately: reap
  can't read the pick. Where one of the place's `at` alternatives holds here, the place is there. Otherwise
  reap looks for evidence: the place's `marker`, in the folders reap knows about:
  - the folder you set;
  - each of the place's `at` alternatives that may hold on this device (a folder the app can't reach holds
    only a stale copy);
  - the folder a `first_run` mover's `to` names (PPSSPP's `Android/data` folder, `app_external`);
  - the folder where reap last found the marker, which `state.json` keeps.

  What it finds decides:
  - **the marker in your folder:** the place is there;
  - **only in another folder:** the place is there for now. reap uses it, and notes `<app>'s <purpose> is
    in <folder>, not yet in <your folder>`;
  - **in two folders:** reap reports both and changes neither;
  - **nowhere, or no marker to look for:** reap can't tell. It lists what to do, once for each text, and
    records it.
- **With a condition reap can't read,** a `when: key` or a mover's `needs` on a key in a private file: reap
  can't tell whether it holds, so it doesn't take that `at` or a later one. It looks for the place's
  `marker` as for a place moved privately, and where there is none it lists what to do, once for each
  text, and records it.
- **Inside another place:** wherever that place is now.

A copy found in a folder where the place isn't now is reported, never changed. It's likely left over from
an older install or another storage mode. reap never searches beyond the folders it knows about.

### Moving a place to your folder

reap takes the first of the place's `moved_by` that works on this device, for each place of a purpose
you set a folder for, and for the data place when you set `data_folder`. A place already in your folder
needs nothing:

| `by` | what reap does | it works when |
|---|---|---|
| `key` | writes your folder's path, by the file route. reap creates the folder first. On a `list` key, adding your folder to the list isn't built yet: `plan` notes it | the app can reach your folder by path: read for `roms`, read and write for the rest |
| `picker` | an instruction: `pick <folder> as <app>'s <purpose> folder`. Where the mover `needs` a key's value first, the instruction says what to set before picking. reap creates the folder first, and where the pick is kept in the grant table it reads the pick back on the next run | always, for a folder the picker takes ([install.md](install.md#by-volume) lists the ones it refuses); `plan` notes a refused folder instead |
| `preference` | an instruction: `set <app>'s <preference> to <folder> in the app` | always |
| `first_run` | an instruction for the app's first run: `when <app> first runs, choose <folder> as its <purpose> folder` | only while reap finds the place nowhere, which means the app hasn't run. Once it finds the place, `plan` notes that the folder can't move: reap never clears an app's data |
| `launcher` | nothing: reap keeps the default | never |

A place that nothing can move on this device stays put:
- **inside the data folder:** moving the data folder, where the app allows it, moves it too;
- **system files** (a `bios` or `firmware` place): never moved or written, even where a key could
  (RetroArch's `system_directory`). Placing them is a later revision
  ([spec.md](../spec.md#planned-later-revisions)). Until then `plan` notes, once for each app, where it
  expects them: `<app> expects its system files in <folder>`, or `in a folder you pick in the app`;
- **otherwise:** `plan` notes where the app keeps it: `<app> keeps its <purpose> in <folder>`.

With `--move-files`, the place's contents move too ([Moving files when a folder
changes](#moving-files-when-a-folder-changes)). For a place moved by hand, the marker moves with the files
before you've made the change. If the app then recreates its files in the old folder, the next run finds
both and reports it.

## Hotkeys

`settings.hotkeys` ([settings.md](settings.md#hotkeys)) reaches each app as the app allows. Its stored
scan says whether it has a hotkey modifier, and its mapping whether it takes two-button chords:

| the app has | reap writes |
|---|---|
| a hotkey modifier, such as RetroArch's and Azahar's hotkey-enable button | the modifier, and each action's button |
| two-button chords | each action as the modifier and its button together; under `hotkeys.modifier: none`, its button alone |
| neither | nothing, with a modifier set: one note for the app, `<app> can't hold <modifier> as a hotkey modifier; set apps.<app>.settings.hotkeys.modifier: none to bind each hotkey to its button alone`. With `hotkeys.modifier: none` for that app, each action is bound to its button alone |

- A modifier other than `none` that the app's encoder can't write on this model (a trigger that sends only
  an axis, where the encoder needs a keycode, or a model with no controller facts) gets one note, `<app>:
  <why>; its hotkeys aren't written without the modifier`, and none of the app's hotkeys are written: each
  action would fire on its button alone.
- A hotkey set to `none` is written as the app's own word for a button bound to nothing, the mapping's
  `unbound` ([scanning.md](scanning.md#appyaml-the-mapping)): `nul` for RetroArch. It's written like any other
  value, so a button bound on an earlier run is unbound, and the next `plan` reads it back and lists nothing.
- An action the app doesn't have gets a note, `<app> <setting>: no key for it`. Cemu, for example, has only
  menu and exit. An app without a modifier key gets no such note for `hotkeys.modifier`: a chord holds the
  modifier, or the note above says it can't be held.
- An app whose mapping routes no hotkey at all, such as ES-DE, gets one note for them all,
  `<app>: no hotkey keys`. In the earlier project the apps with no hotkey keys were Dolphin, Eden,
  Vita3K, aPS3e, Xendroid, melonDS, Xemu and Pico8. melonDS's and WatermelonDS's hotkey actions live in a private
  binds file reap can't write, so the ones that match a setting are by hand: melonDS's Pause, Quick Save, Quick
  Load and Fast Forward (Toggle), and WatermelonDS's those and Exit game. Neither has a modifier; WatermelonDS's
  binds take two-button chords, so its instructions name the modifier and the button together.

## Controller binds

The aim ([settings.md](settings.md#controls)) is that the same position does the same thing in every
app, on every model. Which binds an app needs for that is decided when its mapping is written, and the
mapping's `binds.slots` carry the decision ([scanning.md](scanning.md#appyaml-the-mapping)). The step
writes the slots it is given, on every model, and nothing else. A maintainer chooses them by these cases:

- **An app that detects the pad** takes the four face slots, since detecting the pad doesn't settle which
  way round it takes them: RetroArch detects the pad, but on the Nova in the Xbox arrangement its RetroPad
  stays Nintendo-shaped (A east), so `controls.layout: xbox` needs the four face binds written.
- **A model whose face buttons send the printed letter's keycode,** such as the Thor in both
  arrangements and the Pocket DMG ([devices.md](devices.md#controllers)), needs the four face binds
  even for an app that detects the pad, so the positions hold.
- **An app that doesn't detect the pad** takes every slot: every button, both sticks, the triggers and
  the d-pad.
- **An app with no binds file reap can write** has no `binds`: ES-DE, melonDS and WatermelonDS.

How the step writes them:

- **Each slot is encoded** from the model's controller facts, `controller.arrangements[mode].slots`: what
  the slot sends in the arrangement `device.controller_mode` sets ([scanning.md](scanning.md#the-facts)).
  A model with one arrangement uses that one, whatever the mode says. A slot the encoder can't write here
  (one that sends nothing, or only an axis where the encoder needs a keycode) gets a note, `<app> bind
  <slot>: <why>`, and the other slots are still written.
- **`controls.layout: nintendo`** goes through the app's own swap key when its mapping has a line for
  `controls.layout`. Otherwise the four face slots are swapped: south takes east's input and west takes
  north's, and the other way round.
- **A bind that already holds its value isn't listed,** so an app already set costs nothing.
- **A model with no controller facts** gives its apps no binds, with a note.
- **`binds.device`,** the key that ties an app's binds to the pad's name (Dolphin), isn't written yet; no
  shipped mapping has one.

A wrong full binding can leave an app with no input at all (Dolphin, for example, ties its binds to a
device name), so `plan` lists every bind before `apply` writes it.

## ES-DE and RetroArch's cores

The per-system emulator and the per-core, per-folder and per-game files below aren't built yet: today the
step writes each app's own-keys files only.

- **ES-DE** takes its ROM folder from `folders.roms` (by its picker, which is built), and the emulator for
  each enabled system from `systems.<system>.emulator` ([defaults.md](defaults.md#systems)). How ES-DE
  stores the emulator isn't in its mapping yet.
- **A core's options** (`cores.<core>.options`) and its own settings (`cores.<core>.settings`)
  go into RetroArch's per-core files, under the folder named by the core's `library_name`
  ([scanning.md](scanning.md#places)). They're places with `scope: core`.
- **A system's settings** (`systems.<system>.settings`) go into the files for its content folder, the places
  with `scope: content_folder`, where `{content_folder}` is the system's folder under `folders.roms`
  ([settings.md](settings.md#folders)). They beat the core's file. An app with no file per folder can't
  take them ([A setting an app can't express](#a-setting-an-app-cant-express)).
- **Files for a folder or a game** override the core's file, so reap reads them even though nothing in
  your config writes to them yet:
  - **layered files** (`stack`, such as overrides): a folder's or game's file can set a key reap manages
    for the core. `plan` names the file and the games it affects;
  - **most-specific files** (`first`, such as remaps): a folder's or game's file replaces the core's file
    for those games entirely. `plan` names it;
  - **switched off:** where a key stops the app reading them (`auto_overrides_enable`,
    `auto_remaps_enable`), `plan` says the core's settings won't take effect.

## Moving files when a folder changes

Pointing an app at a new folder doesn't move what's in the old one: the saves, save states or data stay where
they were, and the app stops seeing them. This applies to any folder setting, a `folders.*` value or an
app's `data_folder`, whose place moves by a key or a pick ([Moving a place to your
folder](#moving-a-place-to-your-folder)), when the folder the app uses now is there and holds anything. A
key's move counts only when the key is written in this run.

- **By default, reap warns.** `plan` names the old folder and how many items it holds (a file or a folder
  directly in it, each counting as one), and that the app won't see them after the change:

  ```
    warning          retroarch      2 items in /storage/emulated/0/RetroArch/saves won't be seen after the change; `reap apply --move-files` moves them
  ```

  `apply` prints the plan, warning included, before it asks, then makes the change and moves nothing. Once
  the app uses the new folder, reap no longer looks in the old one, so the warning is shown until the change
  is made: once for a key, and on every run for a pick you haven't made yet. A folder reap can't list gets a
  note, `<app>: can't list <old>, so reap can't say what's left in it: <why>`.
- **A folder that holds more than the moving place is never moved from.** The old folder may be, or hold,
  another of your folders (a `folders.*` value or an app's `data_folder`) or another place of any app in this
  run, one that isn't inside the moving place (ES-DE's `es_settings.xml` is inside its data folder) and isn't
  moving to the same folder. Then reap can't tell the moving place's items from the rest: PPSSPP's data
  folder picked as `Emulation` holds `Emulation/roms`, and two keys at one folder share it when only one
  moves. A volume's root is one case: it holds everything on the volume, and is never listed. In place of
  the warning or the move, `plan` notes `<app>'s <place> folder, <old>, also holds <what>: reap doesn't
  count or move what's in it` (`is a volume's root`, for a root). The change is still made.
- **`reap apply --move-files` moves them** ([cli.md](cli.md#commands)). The plan lists each move in place of
  its warning:

  ```
    move             retroarch      2 items /storage/emulated/0/RetroArch/saves -> /storage/emulated/0/Save Files
  ```

  `apply` closes the app ([Closing an app](#closing-an-app)), makes the new folder, and moves each item of
  the old folder into it by name with `adb shell mv`:
  - it never overwrites. A name the new folder already holds stays in the old folder, and the outcome names
    it: `<app>: <n> items left in <old>: already in <new>: <names>`;
  - for a folder a key changes, the items move before the key is written;
  - for a folder you pick, they move after the app's files are written, so a file reap writes inside the
    old folder (ES-DE's `es_settings.xml`, in its data folder) moves with them, and before the instruction is
    listed, so the folder you pick already holds them;
  - a new folder inside the old one stays where it is, rather than being moved into itself.

  The key or the pick waits until everything that could move has: the key isn't written and the pick isn't
  listed, so the app goes on seeing the items where they are, and the next `plan` lists the move again. That
  holds for an item the device refuses to move (reap moves the rest, and the outcome names what moved and
  what didn't), a close the device refuses (its own failure; nothing moves), a folder reap can't list (the
  app's problem, with the flag), and a move the plan didn't list (`moving <old> to <new>: not in the plan;
  run plan again`).

  The switch applies to one run.
- **Before you pick.** Once a pick's items have moved, the folder you're to pick holds the place's marker,
  while its grant (or its `at`) still names the old one. Until you pick, reap reads and writes none of the
  place's files, since the app still looks in the old folder, and `plan` notes `<app>: <place>'s files are in
  <new>; pick it in the app before its settings can be written`.

## When the app is newer than its mapping

When the installed version name doesn't start with the mapping's reviewed version (RetroArch 1.22.2
reports `1.22.2_GIT`, which starts with it), reap writes anyway, and `plan` names both versions:
`<app>: <version> is newer than its mapping (<reviewed>); written anyway`. If the new version renamed a
key, the setting doesn't stick and the next `plan` isn't empty. The maintainers' next scan finds the rename ([scanning.md](scanning.md#the-app-scan)).

## A setting an app can't express

A setting with no line in an app's mapping is skipped for that app, with a note in `plan`. It
isn't a failure, so the run's exit code doesn't change.

## Encoders and formats

- **Format handlers** read a file, change named keys, and write it back. Three are built, for the files
  the shipped mappings write:
  - `retroarch_cfg`, RetroArch's cfg;
  - `ini`, PPSSPP's `ppsspp.ini` and `controls.ini`, and the format of Dolphin's, Eden's, Flycast's,
    Azahar's and ARMSX2's files;
  - `es_settings_xml`, ES-DE's settings file, which has no root element and one element per key named after
    its type.

  Each keeps every other line, line ending and byte as it was; a repeated key reads as its last occurrence
  and is written at every occurrence. The other formats wait for the apps that need them: `xml` (Cemu),
  `es_gamelist_xml` (ES-DE's gamelist, which keeps the key in an element beside the `gameList` root,
  [scanning.md](scanning.md#places)), `yaml` (Vita3K, aPS3e and ARMSX3), `toml` (Xendroid) and `json`.
  `preferences` is never written: adb can't reach private storage.
- **Encoders** turn a value into the form one app writes. For example, a button can be written as the
  keycode the model sends, or as an app's own bind expression. Each mapping line names its encoder.
  The step itself knows nothing about any particular setting, which is what keeps a new setting free of
  code ([settings.md](settings.md#adding-a-setting)).
- **A `binding`** is written in the app's own list encoding (the `binding` row of
  [scanning.md](scanning.md#the-two-files-for-each-app)'s types), by the encoder the mapping names.

## What reap records

- **`settings` in `state.json`** ([install.md](install.md#state-and-cache)), by app key, for each
  instruction `apply` listed (a by-hand setting, a folder to pick, a preference to set):
  - `first_install_time`: the app's `firstInstallTime` when the records were made;
  - `listed.<setting>`: `text`, the instruction as `plan` printed it, and `at`, when it was listed. A
    folder move is recorded under its purpose's setting (`folders.roms`, or `folders.<purpose>.<place>`
    where the app has more than one place of that purpose), or `data_folder`.

  The text is what's compared: an instruction is listed again when its text differs from the one recorded,
  so a new value, a new modifier for a chord, or a new `where` in the mapping lists it once more. An app
  reinstalled since (another `firstInstallTime`) lost its settings, so its records are dropped and
  everything is listed again. An instruction that failed, because its folder couldn't be made or the
  device was lost, isn't recorded, so it's listed again.
- **`places` in `state.json`,** by app key and place, for each place of a purpose you set a folder for
  (and the data place, when you set `data_folder`) that reap found by its marker, a grant or a key:
  `found`, the folder, and `at`, when. It's something reap saw, not something it asked for, and the marker
  search looks there next time.
- **Originals,** in `var/devices/<serial>/originals/<package>/<path on the device>`: each file as it
  was before reap first changed it. reap never overwrites an original.

The controller mode and every setting with a file route are read from the device on each run, so they aren't
recorded.

## Errors

- **A setting that fails** stops only that setting. The app's other settings, and the other apps,
  carry on.
- **A file that can't be found, read, parsed or written** fails that file's settings.
- **A command the device refuses** (it exits non-zero while the device still answers) fails what it was
  for: a file, a folder's move, the controller mode, or, while `apply` works an app out again, that app. The
  rest carry on.
  After a failed command reap sends `true`; when that fails too, adb has lost the device.
- **An app's mapping that doesn't load** is that app's problem; the other apps carry on.
- **A failure every app shares,** such as reap's data being unreadable, is reported once as
  the step's own problem ([architecture.md](../architecture.md#steps)).
- **adb losing the device** stops that device. The file being written or the folder being moved fails, and
  the app's other files and moves, its instructions not yet listed and the apps reap hadn't reached are
  reported as not attempted, as for installs ([install.md](install.md#order-of-an-apply)).

## Safety

These add to the rules in [install.md](install.md#safety-rules):

- reap writes only the keys it manages, and keeps every file's original;
- it deletes no file on the device except its own temporary copies (`<file>.reap-tmp`, removed once copied
  into the file), and the files it moves with `--move-files`, never over a file already there and never
  from a folder that holds anything but the moving place. It writes into an app's file rather than replacing
  it, so the file keeps the app's owner and mode;
- it never writes a `bios` or `firmware` place;
- it never reaches into private storage. There's no root ([spec.md](../spec.md#not-doing)), so a
  private key goes by another route;
- in `apply`, it closes an app, ending with a force-stop, before it moves or writes the app's files, reads
  them again, and the app stays closed until reap is done. A normal exit can rewrite the app's files:
  RetroArch rewrites `retroarch.cfg` on exit, and Cemu writes `settings.xml` on exit.

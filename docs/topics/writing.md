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
2. **Each wanted app** with a mapping follows, in catalog order and then extra APKs by
   file name, as for installs. For each app, in this order:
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
      each value.

   Steps 1 to 5 only read the device and work out changes, so `plan` runs them too; only `apply` writes.
   A failure in one app stops that app only.

`plan` warns that writing an app's settings closes that app ([Closing an app](#closing-an-app)), so a
game left open in it is closed.

## The controller mode

`device.controller_mode` ([settings.md](settings.md#controls)) is applied through the switch in the
model's controller facts, `controller.switch`: a settings table, a key, and the key's value for each
arrangement ([devices.md](devices.md#controllers)):

- **`plan`** reads the switch with `settings get` and lists a change when it differs.
- **`apply`** sets it with `settings put`. On the Nova, the RP5 and the Thor, that's
  `settings put system flip_button_layout 1` for `xbox` and `0` for `retro`.
- **A model with one arrangement,** such as the Pocket DMG, has no switch (`controller.switch` is
  `null`); the probe names that arrangement `xbox`. A value that doesn't match the model's one
  arrangement gets a note, not a failure.
- **A model with no controller facts** (no `controller` in its profile) gets a note, and its apps get no
  binds ([Controller binds](#controller-binds)).

## Routes

Each setting reaches its app by the route its mapping names:

| route | `plan` | `apply` |
|---|---|---|
| **file** | reads the file over adb and lists each managed key, old → new | closes the app, writes only the managed keys, then reads the file back |
| **app import** | lists the import the first time, then only when a value in it changes | writes the import file to shared storage, then starts the import, or asks you to tap Import in the app |
| **automation** | lists the actions the first time, then only when the value changes | runs the mapping's actions over adb (`input`, `uiautomator`) |
| **by hand** | lists the app, the setting, its value and where it is in the app, the first time and then only when the value changes | nothing on the device. The outcome is pending until you do it |

A route that waits on you makes `apply` exit 2 ([cli.md](cli.md#exit-codes)).

### The file route

1. **Check the build.** The facts describe the build in the stored scan's `build`. If the installed app's
   target SDK, from `dumpsys package`, differs from the list's `build.target_sdk`, it's another build,
   such as RetroArch's Play Store build under the same package. reap writes anyway, and `plan` names
   both builds, as it does for a newer version ([When the app is newer than its
   mapping](#when-the-app-is-newer-than-its-mapping)). Its places still hold, because where each is
   follows what the app can reach on this device.
2. **Find the file.** An app's file is a place, so it's wherever
   [Where a place is now](#where-a-place-is-now) finds it. If it's nowhere, and the first run doesn't
   create it ([Files that don't exist yet](#files-that-dont-exist-yet)), the outcome says where reap
   looked, and asks you to set that app's `data_folder` to where its data is.
3. **Read it** with `adb exec-out cat`, which copes with any bytes, and parse it with the handler for
   its format ([Encoders and formats](#encoders-and-formats)).
4. **Compare.** Each managed key's wanted value, after encoding, is compared with the one in the file.
   `plan` lists every key that differs. A secret key's values print as `(secret)`.
5. **Write it,** in `apply`:
   1. check that what the plan predicted still holds: the app is installed and the file is still
      there;
   2. close the app ([Closing an app](#closing-an-app)), then read the file again, since closing can
      rewrite it;
   3. keep the original on the computer, if reap hasn't kept one for this file yet
      ([What reap records](#what-reap-records));
   4. push the new file next to the old one under a temporary name, then move it over the old one, so
      the app never reads a half-written file;
   5. read it back and compare it with what was written. A difference fails that file's settings.

Only the managed keys change. In a line-based format (RetroArch's cfg, INI), every other line stays as
it was. In a structured format (XML, YAML, TOML), every other key keeps its value.

A key whose stored scan says `saved: false` is one the app reads but never writes back. Where its file's
`keeps_foreign` is `true` (PPSSPP loads the file before saving and changes only its own keys), a value reap
writes lasts. Where it is `false` or not stated (ES-DE rewrites the file from its own state), the value
lasts only until the app next saves: reap writes it like any other key, and `plan` warns, so a second
`plan` may list it again.

### The other routes

- **app import:** the mapping names the import file and how the import starts. reap writes the file
  where the app imports from, then starts the import through an intent the app exports, when it has
  one. Otherwise `apply` asks you to tap Import, and says where.
- **automation:** the mapping holds the actions. reap runs them, then checks the screen, through
  `uiautomator dump`, where the actions name what to look for. A setting reap can't see afterwards is
  reported as unverified.
- **by hand:** reap tells you the value and where it is in the app, and records that it did.
- **every setting by hand:** an app whose mapping says `by_hand` (DuckStation, NetherSX2: no public source, no
  stored scan yet) gets no file read and no build check; `plan` lists each setting's value once, with the
  mapping's `where`, and records it as for a by-hand route. A wanted app with no mapping at all gets one note:
  reap has no facts about its settings.

reap can't read a setting from private storage, so for these routes it records the value it listed,
or sent, and lists it again only when the wanted value changes ([What reap records](#what-reap-records)).
That keeps a second `plan` empty.

### Files that don't exist yet

An app may create its files only on its first run, and some only when they're closed: Cemu
writes `settings.xml` on exit, not at first launch (from the earlier project).

- **The first run needs no taps** (from the mapping): `apply` launches the app once, closes it
  ([Closing an app](#closing-an-app)), and checks for the file. `plan` says it will. If the file still
  isn't there, the outcome is pending and asks you to open the app once and leave it.
- **The first run needs you,** such as PPSSPP's folder pick on Android 11+: the outcome is pending, and
  says what to do in the app. The app's settings follow on the next run.

### Closing an app

In `apply`, before reap writes an app's files, or waits for a file the app's first run creates, it closes
the app gently. `plan` changes nothing, so it reads files as they are and closes nothing. When the app was
running, `apply` reads the file again once the app is closed.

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
  for a game under the app's `roms` place, and the next alternative for any other game. `plan` says both.
- **Moved by a key reap can read:** that key's value, or its default when it's unset.
- **Moved by the picker, with the pick in a key reap can read:** the URI, decoded.
- **Moved by the picker, with the pick in Android's grant table** (`kept: grant`): the picked folder, read
  from `dumpsys activity permissions` for the app's uid ([devices.md](devices.md#open-checks), check 15).
  Where the app holds more than one grant, reap tells which grant is which place by the place's `marker`
  inside the granted folder: ES-DE's data folder holds `settings/es_settings.xml`, its ROM folder `.nomedia`.
  Where the place is a set of folders, each pick adding one (WatermelonDS's ROM folders), every
  folder grant that is no other place's is a candidate, and `plan` lists them all; the list may include a
  picked folder reap doesn't track (WatermelonDS's DLDI SD card, shader, screenshot and WFC settings
  folders), and you say which are ROM folders. Where `dumpsys` doesn't show the grant, reap looks for the
  place's `marker` instead, as for a place moved privately (below).
- **Moved privately,** by a `preference`, a `first_run` pick, or the picker with the pick kept privately: reap
  can't read the pick, so it looks for evidence. That's the place's `marker`, in the folders reap knows about:
  - the folder you set;
  - the place's `at` alternatives;
  - the folder a `first_run` mover's `to` names (PPSSPP's `Android/data` folder, `app_external`);
  - the folder where reap last found the marker, which `state.json` keeps.

  What it finds decides:
  - **the marker in your folder:** the place is there;
  - **only in another folder:** the place is there for now. reap uses it, and says your change is still
    due;
  - **in two folders:** reap reports both and changes neither;
  - **nowhere, or no marker to look for:** reap can't tell. It lists what to do, once for each value, and
    records it.
- **With a condition reap can't read,** a `when: key` or a mover's `needs` on a key in a private file: reap
  can't tell whether it holds. It looks for the place's `marker` as for a place moved privately, and where
  there is none it lists what to do, once for each value, and records it.
- **Inside another place:** wherever that place is now.

A copy found in a folder where the place isn't now is reported, never changed. It's likely left over from
an older install or another storage mode. reap never searches beyond the folders it knows about.

### Moving a place to your folder

reap takes the first of the place's `moved_by` that works on this device:

| `by` | what reap does | it works when |
|---|---|---|
| `key` | writes your folder's path, by the file route. On a `list` key, it adds your folder to the list | the app can reach your folder by path: read for `roms`, `bios` and `firmware`, read and write for the rest |
| `picker` | an instruction: pick your folder in the app. Where the mover `needs` a key's value first, the instruction says what to set before picking. reap creates the folder first, and where the pick is kept in the grant table it reads the pick back afterwards | always. The folder must be a subfolder, not the root of a volume, `Download` or `Android/data` |
| `preference` | an instruction that names your folder | always |
| `first_run` | an instruction for the app's first run: choose your folder | only before the app has first run. After that, `plan` says the folder can't move: reap never clears an app's data |
| `launcher` | nothing: reap keeps the default | never |

A place that nothing can move on this device stays put:
- **inside the data folder:** moving the data folder, where the app allows it, moves it too;
- **BIOS files:** BIOS placement, a later revision, copies yours in. Until then `plan` says where the app
  expects them;
- **otherwise:** `plan` says where the app keeps it.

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
| two-button chords | each action as the modifier and its button together |
| neither | nothing. `plan` notes that the app can't take a held modifier. `hotkeys.modifier: none` for that app binds each action to its button alone |

- A hotkey set to `none` is written as the app's own word for a button bound to nothing, the mapping's
  `unbound` ([scanning.md](scanning.md#appyaml-the-mapping)): `nul` for RetroArch. It's written like any other
  value, so a button bound on an earlier run is unbound, and the next `plan` reads it back and lists nothing.
- An action the app doesn't have gets a note. Cemu, for example, has only menu and exit.
- An app with no hotkey keys at all gets one note. In the earlier project those were Dolphin, Eden,
  Vita3K, aPS3e, Xendroid, melonDS, Xemu and Pico8. melonDS's and WatermelonDS's hotkey actions live in a private
  binds file reap can't write, so the ones that match a setting are by hand: melonDS's Pause, Quick Save, Quick
  Load and Fast Forward (Toggle), and WatermelonDS's those and Exit game. Neither has a modifier; WatermelonDS's
  binds take two-button chords, so its instructions name the modifier and the button together.

## Controller binds

The aim ([settings.md](settings.md#controls)) is that the same position does the same thing in every
app, on every model. reap writes binds only where an app wouldn't get there by itself. That depends
on the app and on the model, in the arrangement `device.controller_mode` sets:

- **An app that detects the pad,** on a model whose keycodes follow position in that arrangement,
  gets no binds. It only gets `controls.layout`.
- **A model whose face buttons send the printed letter's keycode,** such as the Thor in both
  arrangements and the Pocket DMG ([devices.md](devices.md#controllers)), gets the four face-button
  binds written, even for apps that detect the pad, so the positions hold.
- **An app that doesn't detect the pad** gets a full binding: every button, both sticks, the triggers and
  the d-pad.
- **`controls.layout: nintendo`** goes through the app's own swap key when its mapping has one.
  Otherwise it swaps the app's four face-button binds.

Binds are built from the model's controller facts: `controller.arrangements[mode].slots`, what each
slot sends in the arrangement `device.controller_mode` sets ([scanning.md](scanning.md#the-facts)). A
wrong full binding can leave an app with no input at all (Dolphin, for example, ties its binds to a
device name), so `plan` lists every bind before `apply` writes it.

## ES-DE and RetroArch's cores

- **ES-DE** takes its ROM folder from `folders.roms`, and the emulator for each enabled system from
  `systems.<system>.emulator` ([defaults.md](defaults.md#systems)). How ES-DE stores each one is in
  its mapping.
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
app's `data_folder`, whenever its new value differs from the folder the app uses now.

- **By default, reap warns.** `plan` names the old folder and how many files it holds, and that the app
  won't see them after the change. `apply` makes the change and repeats the warning.
- **`reap apply --move-files` moves them** ([cli.md](cli.md#commands)):
  - before the change is written, reap moves the old folder's contents into the new folder with
    `adb shell mv`;
  - it never overwrites a file already in the new folder. A name that's taken in both folders is
    reported and left where it was;
  - for a folder you pick by hand, the files are moved before the instruction is listed, so the folder you pick
    already holds them.

  The switch applies to one run. Without it, the next `plan` warns again for anything left behind.

## When the app is newer than its mapping

When the installed version name doesn't start with the mapping's reviewed version (RetroArch 1.22.2
reports `1.22.2_GIT`), reap writes anyway, and
`plan` names both versions. If the new version renamed a key, the setting doesn't stick and the next
`plan` isn't empty. The maintainers' next scan finds the rename ([scanning.md](scanning.md#the-app-scan)).

## A setting an app can't express

A setting with no line in an app's mapping is skipped for that app, with a note in `plan`. It
isn't a failure, so the run's exit code doesn't change.

## Encoders and formats

- **Format handlers** read a file, change named keys, and write it back. The formats are:
  - RetroArch's cfg, for RetroArch;
  - INI, for PPSSPP, Dolphin, Eden, Flycast, Azahar and ARMSX2;
  - XML, for Cemu;
  - `es_settings_xml` and `es_gamelist_xml`, for ES-DE: its settings file has no root element and one element
    per key named after its type, and its gamelist keeps the key in an element beside the `gameList` root
    ([scanning.md](scanning.md#places));
  - YAML, for Vita3K, aPS3e and ARMSX3;
  - TOML, for Xendroid.
- **Encoders** turn a value into the form one app writes. For example, a button can be written as the
  keycode the model sends, or as an app's own bind expression. Each mapping line names its encoder.
  The step itself knows nothing about any particular setting, which is what keeps a new setting free of
  code ([settings.md](settings.md#adding-a-setting)).
- **A `binding`** is written in the app's own list encoding (the `binding` row of
  [scanning.md](scanning.md#the-two-files-for-each-app)'s types), by the encoder the mapping names.

## What reap records

- **In `state.json`** ([install.md](install.md#state-and-cache)), for each setting reap can't check
  (app import, automation, by hand): the app, the setting, the value, and when reap listed it or sent
  it.
- **Also in `state.json`,** for each place moved privately: the folder where reap last found its marker.
  That's something reap saw, not something it asked for.
- **Originals,** in `var/devices/<serial>/originals/<package>/<path on the device>`: each file as it
  was before reap first changed it. reap never overwrites an original.

The controller mode and every setting with a file route are read from the device on each run, so they aren't
recorded.

## Errors

- **A setting that fails** stops only that setting. The app's other settings, and the other apps,
  carry on.
- **A file that can't be found, read or parsed** fails that file's settings.
- **A failure every app shares,** such as reap's data being unreadable, is reported once as
  the step's own problem ([architecture.md](../architecture.md#steps)).
- **adb losing the device** stops that device. The apps reap hadn't reached are reported as not
  attempted, as for installs ([install.md](install.md#order-of-an-apply)).

## Safety

These add to the rules in [install.md](install.md#safety-rules):

- reap writes only the keys it manages, and keeps every file's original;
- it deletes no file on the device except its own temporary copies, and the files it moves with
  `--move-files`;
- it never reaches into private storage. There's no root ([spec.md](../spec.md#not-doing)), so a
  private key goes by another route;
- it closes an app, ending with a force-stop, before it reads and writes the app's files, and the app
  stays closed until reap is done. A normal exit can rewrite the app's files: RetroArch rewrites
  `retroarch.cfg` on exit, and Cemu writes `settings.xml` on exit.

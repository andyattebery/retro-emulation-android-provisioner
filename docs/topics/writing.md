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
2. **Each wanted app** with a mapping follows, in catalog order and then extra APKs by file name, as for
   installs. Within an app, the settings go in the order of its mapping.

`plan` warns that writing an app's settings closes that app: reap force-stops it first, so a game
left open in it is closed.

## The controller mode

`device.controller_mode` ([settings.md](settings.md#controls)) is applied through the switch in the
model's controller facts ([devices.md](devices.md#controllers)):

- **`plan`** reads the switch with `settings get` and lists a change when it differs.
- **`apply`** sets it with `settings put`. On the Nova, the RP5 and the Thor, that's
  `settings put system flip_button_layout 1` for `xbox` and `0` for `retro`.
- **A model with one arrangement,** such as the Pocket DMG, has no switch. A value that doesn't match
  its arrangement gets a note, not a failure.
- **A model with no controller facts** gets a note, and its apps get no binds
  ([Controller binds](#controller-binds)).

## Routes

Each setting reaches its app by the route its mapping names:

| route | `plan` | `apply` |
|---|---|---|
| **file** | reads the file over adb and lists each managed key, old → new | force-stops the app, writes only the managed keys, then reads the file back |
| **app import** | lists the import the first time, then only when a value in it changes | writes the import file to shared storage, then starts the import, or asks you to tap Import in the app |
| **automation** | lists the steps the first time, then only when the value changes | runs the mapping's steps over adb (`input`, `uiautomator`) |
| **by hand** | lists the app, the setting, its value and where it is in the app, the first time and then only when the value changes | nothing on the device. The outcome is pending until you do it |

A route that waits on you makes `apply` exit 2 ([cli.md](cli.md#exit-codes)).

### The file route

1. **Find the file.** Each file in a mapping has one or more roots. reap uses the first root, in the
   mapping's order, under which the file exists:
   - an app's `Android/data` folder;
   - a folder on shared storage, such as `/sdcard/RetroArch`;
   - a folder you picked in the app ([settings.md](settings.md#folders-you-pick-in-the-app)).
2. **Read it** with `adb exec-out cat`, which copes with any bytes, and parse it with the handler for
   its format ([Encoders and formats](#encoders-and-formats)).
3. **Compare.** Each managed key's wanted value, after encoding, is compared with the one in the file.
   `plan` lists every key that differs.
4. **Write it,** in `apply`:
   1. check that what the plan predicted still holds: the app is installed and the file is still
      there;
   2. force-stop the app;
   3. keep the original on the computer, if reap hasn't kept one for this file yet
      ([What reap records](#what-reap-records));
   4. push the new file next to the old one under a temporary name, then move it over the old one, so
      the app never reads a half-written file;
   5. read it back and compare it with what was written. A difference fails that file's settings.

Only the managed keys change. In a line-based format (RetroArch's cfg, INI), every other line stays as
it was. In a structured format (XML, YAML, TOML), every other key keeps its value.

### The other routes

- **app import:** the mapping names the import file and how the import starts. reap writes the file
  where the app imports from, then starts the import through an intent the app exports, when it has
  one. Otherwise `apply` asks you to tap Import, and says where.
- **automation:** the mapping holds the steps. reap runs them, then checks the screen, through
  `uiautomator dump`, where the steps name what to look for. A setting reap can't see afterwards is
  reported as unverified.
- **by hand:** reap tells you the value and where it is in the app, and records that it did.

reap can't read a setting from private storage, so for these routes it records the value it listed,
or sent, and lists it again only when the wanted value changes ([What reap records](#what-reap-records)).
That keeps a second `plan` empty.

### Files that don't exist yet

An app may create its config files only on its first run:

- **The first run needs no taps** (from the mapping): `apply` launches the app once, waits for the
  file, and force-stops it, as the cores step does with RetroArch. `plan` says it will.
- **The first run needs you,** such as PPSSPP's folder pick on Android 12+: the outcome is pending, and
  says what to do in the app. The app's settings follow on the next run.

## Hotkeys

`settings.hotkeys` ([settings.md](settings.md#hotkeys)) reaches each app as its mapping allows:

| the app has | reap writes |
|---|---|
| a hotkey modifier, such as RetroArch's and Azahar's hotkey-enable button | the modifier, and each action's button |
| two-button chords | each action as the modifier and its button together |
| neither | nothing. `plan` notes that the app can't take a held modifier. `hotkeys.modifier: none` for that app binds each action to its button alone |

- An action the app doesn't have gets a note. Cemu, for example, has only menu and exit.
- An app with no hotkey keys at all gets one note. In the user's earlier work those were Dolphin, Eden,
  Vita3K, aPS3e, Xendroid, melonDS, Xemu and Pico8.

## Controller binds

The aim ([settings.md](settings.md#controls)) is that the same position does the same thing in every
app, on every model. reap writes binds only where an app wouldn't get there by itself. That depends
on the app and on the model, in the arrangement `device.controller_mode` sets:

- **An app that auto-maps the pad,** on a model whose keycodes follow position in that arrangement,
  gets no binds. It only gets `controls.layout`.
- **A model whose face buttons send the printed letter's keycode,** such as the Thor in both
  arrangements and the Pocket DMG ([devices.md](devices.md#controllers)), gets the four face-button
  binds written, even for apps that auto-map, so the positions hold.
- **An app that doesn't auto-map** gets a full binding: every button, both sticks, the triggers and
  the d-pad.
- **`controls.layout: nintendo`** goes through the app's own swap setting when its mapping has one.
  Otherwise it swaps the app's four face-button binds.

Binds are built from the model's controller facts: the keycode or axis for each position, in the
current arrangement. A wrong full binding can leave an app with no input at all (Dolphin, for example,
ties its binds to a device name), so `plan` lists every bind before `apply` writes it.

## ES-DE and RetroArch's cores

- **ES-DE** takes its ROM folder from `folders.roms`, and the emulator for each enabled system from
  `systems.<id>.emulator` ([defaults.md](defaults.md#systems)). How ES-DE stores each choice is in
  its mapping.
- **A core's options** (`cores.<key>.options`) and its own shared settings (`cores.<key>.settings`)
  go into RetroArch's per-core files, under the folder named by the core's `library_name`. RetroArch's
  mapping names those files ([scanning.md](scanning.md#cores)).

## When the app is newer than its mapping

When the installed versionCode differs from the mapping's `reviewed` one, reap writes anyway, and
`plan` names both versions. If the new version renamed a key, the setting doesn't stick and the next
`plan` isn't empty. The maintainers' next scan finds the rename ([scanning.md](scanning.md#the-app-scan)).

## A setting an app can't express

A shared setting with no line in an app's mapping is skipped for that app, with a note in `plan`. It
isn't a failure, so the run's exit code doesn't change.

## Encoders and formats

- **Format handlers** read a file, change named keys, and write it back. The formats are:
  - RetroArch's cfg, for RetroArch;
  - INI, for PPSSPP, Dolphin, Eden, Flycast, Azahar and ARMSX2;
  - XML, for ES-DE and Cemu;
  - YAML, for Vita3K, aPS3e and ARMSX3;
  - TOML, for Xendroid.
- **Encoders** turn a value into the form one app writes. For example, a button can be written as the
  keycode the model sends, or as an app's own bind expression. Each mapping line names its encoder.
  The step itself knows nothing about any particular setting, which is what keeps a new shared setting
  free of code ([settings.md](settings.md#adding-a-setting)).

## What reap records

- **In `state.json`** ([install.md](install.md#state-and-cache)), for each setting reap can't check
  (app import, automation, by hand): the app, the setting, the value, and when reap listed it or sent
  it.
- **Originals,** in `var/devices/<serial>/originals/<package>/<path on the device>`: each file as it
  was before reap first changed it. reap never overwrites an original.

The controller mode and every file-route setting are read from the device on each run, so they aren't
recorded.

## Errors

- **A setting that fails** stops only that setting. The app's other settings, and the other apps,
  carry on.
- **A file that can't be found, read or parsed** fails that file's settings.
- **A failure every app shares,** such as reap's settings data being unreadable, is reported once as
  the step's own problem ([architecture.md](../architecture.md#steps)).
- **adb losing the device** stops that device. The apps reap hadn't reached are reported as not
  attempted, as for installs ([install.md](install.md#order-of-an-apply)).

## Safety

These add to the rules in [install.md](install.md#safety-rules):

- reap writes only the keys it manages, and keeps every file's original;
- it deletes no file on the device except its own temporary copies;
- it never reaches into private storage. There's no root ([spec.md](../spec.md#not-doing)), so a
  private setting goes by another route;
- it force-stops an app before writing, because a normal exit can rewrite the config. RetroArch
  rewrites `retroarch.cfg` on exit, and Cemu writes `settings.xml` on exit.

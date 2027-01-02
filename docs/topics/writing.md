# Writing settings

This doc covers how `reap plan` and `reap apply` write the settings you declared
([settings.md](settings.md)), following each app's mapping ([scanning.md](scanning.md)), and bring each app your
system files ([System files](#system-files)).

## The settings step

The settings step runs after the cores step and your library's system files, and before the Obtainium import
([install.md](install.md#order-of-an-apply)):

- **After the cores step:** a core sideload starts RetroArch, and RetroArch rewrites `retroarch.cfg`
  when it exits normally ([retroarch.md](retroarch.md#note-for-the-settings-revisions)). Settings
  written before then could be lost.
- **Before the Obtainium import:** nothing reap opens on the device comes after the import, so nothing covers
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
      ([Closing an app](#closing-an-app)). A settings copy is read only for an instruction that names a key it carries
      ([Reading a setting back](#reading-a-setting-back)).
   5. **Changes:** each setting by its mapping's route, in the mapping's order, each folder by
      [Moving a place to your folder](#moving-a-place-to-your-folder), then the files it has one of per core,
      per folder or per system ([ES-DE and RetroArch's cores](#es-de-and-retroarchs-cores)), its shader presets, and
      your [system files](#system-files).
   6. **Write,** in `apply` only: a [theme](#a-theme-copied-from-your-computer) to copy; the managed keys, then a read-back; then the system
      files to copy. An instruction is
      listed once for each text, but one reap can see isn't done, such as a folder to pick, on every run until it's done
      ([What reap records](#what-reap-records)).

   Steps 1 to 5 only read the device and work out changes, so `plan` runs them too; only `apply` writes.
   A failure in one app stops that app only.

`apply` works each app out again from the device as it is then, which decides the values, and keeps to
the files, copies and instructions the plan listed, so you see every change first; each file of a core, a folder or a
system is matched on its own. A [core's options file](#retroarchs-core-options-files) is held to the plan by option, and [ES-DE's settings
file](#a-key-you-changed-on-the-device) by key. A file, a copy or an instruction the plan didn't list fails with "not in the plan; run
plan again", and nothing is written for it. An app the plan listed that is no longer installed gets one failed
outcome.

`plan` warns, in one line naming them, which apps `apply` closes ([Closing an app](#closing-an-app)), so
that a game left open in one is saved first: an app with a file to write, one whose first run `apply`
launches, or, with `--move-files`, one whose files it moves. An app whose files wait for a first run that
needs you closes nothing.

What `plan` prints for the step, in the column style of every step (an action, the app, then the detail):

```
  controller mode  xbox           system flip_button_layout: 0 -> 1
  set              retroarch      retroarch.cfg            input_enable_hotkey_btn        (absent) -> '109'
  set              retroarch      Snes9x/Snes9x.cfg        input_player1_a_btn            (absent) -> '97'
  set              esde           es_settings.xml          InputSwapButtons               'false' -> 'true'
  set              esde           psx/gamelist.xml         alternativeEmulator/label      (absent) -> 'DuckStation (Standalone)'
  warning          retroarch      2 items in /storage/emulated/0/RetroArch/saves won't be seen after the change; `reap apply --move-files` moves them
  pick             ppsspp         pick /storage/emulated/0/Emulators/PPSSPP as ppsspp's data folder
  pick             armsx2         pick /storage/emulated/0/ROMs/ps2 as armsx2's roms folder (it has ROMs/psx)
  copy             retroarch      3 files /storage/emulated/0/BIOS/sega_cd -> /storage/emulated/0/RetroArch/system   (once copied from your library)
  fetch theme      esde           art-book-next-es-de from esde's theme list (github.com/anthonycaccese/art-book-next-es-de), downloaded to this computer
  copy theme       esde           art-book-next-es-de -> /storage/emulated/0/ES-DE/themes   (318.0 MB, 4,180 files)
  warning          duckstation    sony_playstation may not work without a file of 512 KiB, 4089584 bytes or 4 MiB: none in /storage/emulated/0/BIOS/sony_playstation
  by hand          melonds        controls.layout: Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y = A on the south button, B east, X west, Y north
  warning          writing settings closes retroarch and esde: save any game in progress first
  note             ppsspp hotkeys.show_fps: no key for it
```

- **`controller mode`:** the mode, then the switch's table and key, as read and as wanted.
- **`set`:** one managed key: the app, the file, the key path (sections joined by `/`, as in
  `ControlMapping/Pause`), and the value in the file, or `(absent)`, then the wanted value. A secret key
  prints [what reap may say of it](#secrets). A file of a core, a folder or a system shows as the last two parts of its
  path, which tell it from the others of its kind: `Snes9x/Snes9x.cfg`, `psx/gamelist.xml`. A value a rule worked out has
  the rule's reason after it: `'false' -> 'true'   (4x is 93.4% of the screen)`, and an app's own key or an account's the line of your config it is from:
  `(apps.retroarch.raw)`. A shader preset's lines are in
  [RetroArch's shader presets](#retroarchs-shader-presets), and a core's options' in [RetroArch's core options
  files](#retroarchs-core-options-files).
- **`move`:** with `--move-files`, the items `apply` moves from a folder a place leaves to the new one
  ([Moving files when a folder changes](#moving-files-when-a-folder-changes)), in place of that folder's
  warning.
- **`record`:** what is as wanted already and goes on reap's record: a shader preset, a core's options, or keys [left once you change them on the
  device](#a-key-you-changed-on-the-device). Nothing on the device changes.
- **`fetch theme`:** a frontend's theme that this run downloaded from the frontend's own list, and from where
  ([A theme from the frontend's list](#a-theme-from-the-frontends-list)).
- **`copy theme`:** a frontend's theme that `apply` copies from your computer, where it goes, and its size
  ([A theme copied from your computer](#a-theme-copied-from-your-computer)).
- **`copy`:** one system's files that `apply` copies into the app's folder ([System files](#system-files)). `(once copied from your
  library)` at its end says they aren't on the device yet ([library.md](library.md#the-system-files)).
- **`pick`:** an instruction to pick a folder in the app's picker; reap creates the folder first. `(it has ROMs/psx)` at its
  end names a wrong ROM folder the app holds ([The ROM folder an app is asked for](#the-rom-folder-an-app-is-asked-for)).
- **`by hand`:** any other instruction. `(it has Auto)` at its end is the value the app has now, for a setting of yours a
  settings copy shows undone ([Reading a setting back](#reading-a-setting-back)).
- **`remove`:** a copy of a file, or of a theme, that a stopped run left, and **`empty`:** an original that still holds a secret
  ([Secrets](#secrets)). `apply` sees to both before the step's other work.
- **`warning`:** for an app, the items left in a folder a place leaves, a system that needs a system file and has none, and
  a system file of yours that can't be used as it is ([System files](#system-files)); for the step, once, the apps `apply`
  closes.
- **`note`** and **`problem`:** as for every step. A problem stops only what it names: a file, or an app. A device whose
  model has no screen facts gets one note, `no screen facts for this model: nothing that depends on the screen is worked
  out` ([settings.md](settings.md#values-reap-works-out)).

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
- **A model with no controller facts** (no `controller` in its profile) gets a note, and reap writes its apps no
  binds ([Controller binds](#controller-binds)).

## Routes

Each setting reaches its app by the route its mapping names:

| route | `plan` | `apply` |
|---|---|---|
| **file** | reads the file over adb and lists each managed key, old → new | closes the app, writes only the managed keys, then reads the file back |
| **app import** | lists the import the first time, then only when a value in it changes | writes the import file to shared storage, then starts the import, or asks you to tap Import in the app |
| **automation** | lists the actions the first time, then only when the value changes | runs the mapping's actions over adb (`input`, `uiautomator`) |
| **by hand** | lists the setting, its value and where it is in the app, the first time and then only when that text changes; where the app keeps a settings copy of the key, by [what the copy shows](#reading-a-setting-back) | nothing on the device. The outcome is pending until you do it |

The app import and automation routes aren't built yet: a setting on one gets a note, `<app> <setting>:
the <route> route isn't built`, and nothing else. No shipped mapping uses either.

A route that waits on you makes `apply` exit 2 ([cli.md](cli.md#exit-codes)).

### The file route

1. **Check the build.** The facts describe the build in the stored scan's `build`. If the installed app's
   target SDK, from `dumpsys package`, differs from the stored scan's `build.target_sdk`, it's another
   build, such as RetroArch's Play Store build under the same package. reap writes anyway, and `plan`
   names both builds (`<app>: installed build targets SDK <n>, the facts describe SDK <m>; written
   anyway`), as it does for another version ([When the app is another version than its mapping
   describes](#when-the-app-is-another-version-than-its-mapping-describes)). An app this run is to upgrade is judged by the build it gets. Its places still hold, because where each is
   follows what the app can reach on this device. A stored scan with no `build.target_sdk` checks nothing.
2. **Find the file.** An app's file is a place, so it's wherever
   [Where a place is now](#where-a-place-is-now) finds it. Where it's under a data folder whose pick is
   still to come, it waits for the pick ([Files that don't exist yet](#files-that-dont-exist-yet)).
   If it's nowhere, and the first run doesn't create it ([Files that don't exist
   yet](#files-that-dont-exist-yet)), the outcome says where reap looked, and asks you to set that app's
   `data_folder` to where its data is. If its data folder is in two places, the outcome names both, and
   reap changes neither. A file of a core, a folder or a system is found the same way, with its path's
   placeholders filled for that one ([ES-DE and RetroArch's cores](#es-de-and-retroarchs-cores)). One reap
   can't place is that file's problem (`retroarch: core_override for Snes9x is nowhere reap can see`), never a
   wait for a pick or a first run.
3. **Read it** with `adb exec-out cat`, which copes with any bytes, after a `[ -f ] && [ -r ]` check, so
   that a file that isn't there is told apart from one that can't be read without relying on
   `exec-out`'s exit status. A file that is there but can't be read is that file's problem, never
   "absent". Parse it with the handler for its format ([Encoders and formats](#encoders-and-formats)).
4. **Compare.** Each managed key's wanted value, after encoding, is compared with the one in the file.
   A key the file doesn't hold compares as the stored key's `default` where it has one, else, for a
   `button` or `binding` key, as the mapping's `unbound`, else as different from any value. So PPSSPP,
   which drops an unbound name from `controls.ini` when it saves, and RetroArch's unset binds both settle.
   In a file of a core, a folder or a system, it compares first as what applies without the file: the
   wanted value of the file below it, or, in ES-DE's gamelist, the label of the system's default command. A core's options
   file has rules of its own ([RetroArch's core options files](#retroarchs-core-options-files)), and so has a file whose keys are left once [you changed
   them on the device](#a-key-you-changed-on-the-device). A file of a core, a folder or a system
   that isn't there is compared the same way, key by key. `plan` lists every key that differs. A number is
   compared as one, since an app saves it in a form of its own: RetroArch's `0.75` is `0.750000`, and `60.0988` is `60.098801`.
   Of a secret key's value only [what it is beside yours](#secrets) is kept.
5. **Write it,** in `apply`:
   1. check that what the plan predicted still holds: the app is installed and the file is still
      there. A file of a core, a folder or a system that isn't there is created instead, as is [one the app makes only as
      it saves](#files-that-dont-exist-yet), but in a folder the app has made. For the first three, its folder is made
      first with `mkdir -p`;
   2. close the app ([Closing an app](#closing-an-app)), then read the file again, since closing can
      rewrite it. A file to create that is there by then is read, kept and written like any other;
   3. keep the original on the computer, if reap hasn't kept one for this file yet, each secret in it emptied
      ([What reap records](#what-reap-records)). A file reap creates has none;
   4. push the new file next to the old one as `<file>.reap-tmp`, then copy its contents into the old file
      and remove the copy, whether or not that worked. The file keeps the app's owner and mode. In an app's `Android/data` folder a
      file adb creates belongs to the shell user, and the app couldn't write it back: RetroArch's
      `retroarch.cfg` on the Nova (check 13 in [devices.md](devices.md#results)). A file reap can't write into
      fails, and is never replaced. A file to create
      is made by that copy, so it's the shell user's. Without path access RetroArch's data folder, and its
      `config/` with it, is its `Android/data/<pkg>/files`, so an override reap creates there is one RetroArch
      can't save over, as check 13's first try found for `retroarch.cfg`. In shared storage the app can save
      over it: RetroArch did, over a preset adb had made on the RP5 (checks 16 and 58 in
      [devices.md](devices.md#results)). The app is closed while this happens;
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
  (for a hotkey on an app that takes chords, `<modifier> + <button>`; `none` on the
  modifier's own button, [with a note](#hotkeys)), and records that it did. Where the app keeps a settings copy of the key,
  reap [reads the setting back](#reading-a-setting-back). Where the mapping's line names a key, its label, its value
  in the app and, for a key with a `menu_path`, the screen it's on come from the stored scan, and a value the app starts with isn't listed, unless an instruction for that setting is
  on record: then it's what puts it back. The same holds for a by-hand `binds` block, by the stored defaults of its slots'
  keys ([Controller binds](#controller-binds)).
- **every setting by hand:** an app whose mapping says `by_hand` (DuckStation, NetherSX2: no public source, no
  stored scan yet) gets no file read and no build check; `plan` lists each setting's value once, as
  `<setting> = <value>, <where>`, and records it as for a by-hand route. A folder set to `none` is left out. Its
  `folders.roms` names its systems' own folders ([The ROM folder an app is asked
  for](#the-rom-folder-an-app-is-asked-for)), and so does its `folders.system_files` ([System files](#system-files)). A
  wanted emulator (an app a system names as its `emulator`) with no mapping at all gets one note: `<app>: reap has no
  facts about its settings`. Any other app with no mapping gets none, and one whose mapping holds
  nothing but its review, such as Obtainium's, is passed over, with no build check.

reap can't read private storage, so for these routes it records the instruction it listed, and lists it again only when that
text changes ([What reap records](#what-reap-records)), unless a settings copy shows what the app has (below). That keeps
those lines out of a second `plan`; `reap by-hand` lists them all ([What is yours to do](#what-is-yours-to-do)).

### Reading a setting back

Some apps write their private keys to a file adb can reach as well: a settings copy, such as ARMSX2's
`armsx2-settings.json` ([scanning.md](scanning.md#places)). An instruction that names a key such a copy carries, whether a
by-hand line's or one of `apps.<app>.raw`, goes by what the copy shows:

| the copy shows | `plan` |
|---|---|
| the wanted value | lists nothing, recorded or not, whoever set the value |
| another value, and the wanted one is yours | lists the instruction on every run until the copy shows the wanted value, with the one the app has |
| another value, and the wanted one is built in | lists the instruction as if there were no copy |
| no such key, in an object that should have it, or no such object in the one above (`{}` or `{"global": {}}`) | goes by the key's stored `default`, as [the file route](#the-file-route) does for a key a file doesn't hold: the rows above say what it lists. With no stored default, as if there were no copy |
| an object, a list or `null` at the key, which is no one value; or anything but an object above it, `null` and a list included (`{"global": null}`) | lists the instruction as if there were no copy |
| no copy there, or one reap can't read or parse | lists the instruction [as any by-hand one](#the-other-routes): not where the app starts with the value, else once for each text |

```
  by hand          armsx2         display.aspect: All Settings > Renderer > Display & Resolution: Display Mode = 4:3 (it has Auto)
```

- **Only a value of yours makes a line repeat:** one your config sets, at any tier or for the app alone, or any key of
  `apps.<app>.raw`. It repeats even where it's the value the app starts with, since the app no longer has it. A built-in
  value doesn't, because you may have set the other one in the app on purpose.
- **A line that repeats is pending each time,** so `apply` exits 2 until it's done.
- **The value the app has** is shown as the instruction shows the wanted one: by the app's name for it, `on` or `off` for true
  or false, and `(empty)` for no text; for a secret key, `(empty)` or `(another)`. A number the app has no name for is shown to six places at
  most, so a custom scale of 110%, saved as `1.100000023841858`, is `1.1`. It isn't part of the text reap records.
- **Values are compared as the app takes them:** a number as a number, and true or false in the key's own words.
- **A copy reap can't read or parse** is a note, not a problem, since reap writes nothing to it: `armsx2:
  armsx2-settings.json: not JSON (…); it is armsx2's own copy of its settings, so what is by hand is listed as if it weren't
  there`. A copy that isn't there gets no note.
- **A copy the app writes only while keys have given values** (its `written` has conditions) isn't read back yet: reap doesn't
  judge the conditions, so it lists the instruction as if there were no copy.
- **What isn't read back:** an instruction that names no key, such as a hotkey's; a by-hand button layout; and a folder to pick
  or set, which goes by [where the place is now](#where-a-place-is-now). A raw key the stored scan has no name for keeps its
  note ([An app's own keys](#an-apps-own-keys)).
- **Two limits:** reap reads an old copy where the data has moved and reap can't see it. What it then lists goes by the old
  copy: a setting of yours you have done since is listed on every run. Delete the old `armsx2-settings.json` and it ends.
  - A data folder moved back to the app's own leaves its old copy behind, and the app keeps its grant on that folder, so reap
    takes the data to be there still.
  - ARMSX2's setup can put its data in the SD card's own `Android/data`, with no pick reap could see, so reap reads the copy
    left in the internal folder, where there is one.

### An app's own keys

A key under `apps.<app>.raw` ([settings.md](settings.md#an-apps-own-keys)) goes with the app's settings, by the file it's in:

```
  set              retroarch      retroarch.cfg            quit_press_twice               'true' -> 'false'   (apps.retroarch.raw)
  set              retroarch      retroarch.cfg            video_smooth                   'false' -> 'true'   (apps.retroarch.raw, over display.filter)
  by hand          armsx2         raw ARMSX2.xml config.global/displayBilinear: All Settings > Renderer > Display Effects: Display Filter = Nearest
```

- **A file adb can write:** a managed key like any other, by [the file route](#the-file-route).
- **A file in the app's own storage:** an instruction, with the app's name for the key, its name for the value and the screen it's on, from the
  stored scan. Where the scan has no screen, it ends `in <app>'s settings`. A key the scan has no name for gets a note on every
  run, `<app>: reap can't write <file> <key>, which is in the app's own storage, and doesn't know where the app shows it`. Either
  is left out for a value the app starts with, as for a setting, unless you were asked for another one before. Where the app
  keeps a settings copy of the key, the instruction goes by [what the copy shows](#reading-a-setting-back).
- **One record for one key:** where a setting's line names the same key, or a folder's preference is that key, a raw key is recorded as that setting, so going from
  either to the other lists what to do again.
- **A private key that a folder of yours would be set by** stands over that folder's instruction. One that is a choice of the
  app's own places, such as melonDS's `save_state_location`, has no such instruction: your raw value is the only step for it.
- **Over a setting for the same key:** the setting's change, or its instruction, is dropped, and the line names it. A setting of
  yours that is dropped gets a note, `<app> <setting>: apps.<app>.raw sets <key> instead`.
- **In a core's or a system's file:** a raw key beats a built-in setting there too, or that setting would put its own value
  back core by core. Your own value for that core or system is written. A raw key no setting writes goes in the app's own file
  alone, since `raw` has none for a core: where a core's or a system's file already holds another value for it, `plan` notes
  `retroarch: Snes9x/Snes9x.cfg sets <key> for the games it covers; reap leaves it`.
- **Spelling:** the app's own ([scanning.md](scanning.md#the-two-files-for-each-app)). True or false in a key the scan has no default for is
  spelled as most of its file's other keys are.

### Secrets

A secret key's value is looked up by the name your config gives it ([configuration.md](configuration.md#secrets)). `plan` compares it in memory
with what the app has, and says only this:

```
  set              esde           es_settings.xml          ScraperPasswordScreenScraper   (another) -> (secret)   (accounts.screenscraper)
```

| on the left | the app has |
|---|---|
| `(absent)` | no such key in its file |
| `(empty)` | the key, with no text |
| `(another)` | another value |
| no line at all | yours already |

- **On its way to the app** a secret is only ever inside a file reap made, never on a command line, where a list of processes would
  show it. There are two such files: one on the computer, in `var/tmp/<serial>/`, which only you can read, and `<file>.reap-tmp` beside
  the app's own. Each is removed when its step is over, however it ended.
- **What a stopped run leaves:** a device unplugged at the wrong moment keeps `<file>.reap-tmp`, and a reap that was killed can
  leave either. `plan` looks for both, beside each file it reads that can hold a secret, and lists them; the settings step of `apply` removes them before its other work:

  ```
    remove           esde           es_settings.xml.reap-tmp, a copy that a stopped run left
  ```
- **The original reap keeps** of a file has each secret emptied, whoever typed it. One kept by an older reap may still hold one:
  `plan` lists it until `apply` has emptied it. It is the only change reap makes to an original. A line the app doesn't read as the
  key, such as one commented out, stays as it was.

  ```
    empty            esde           2 secrets in the original kept of es_settings.xml
  ```
- **Run one `apply` at a time for a device.** A second one takes the first one's copies for what a stopped run left, and the first fails.
  Beside a long copy of your library a second is fine: that run is done with its settings ([library.md](library.md#a-second-run-beside-the-copy)).
- **No record holds one,** nor anything worked out from one. A secret that is yours to type in the app is listed and recorded as
  `(secret)`, so a changed password isn't listed again; `reap by-hand` has it.
- **Yours goes over the app's on every run where the two differ.** Name none, or `none`, and reap leaves what is there.
- **An error never quotes** a line of a file that may hold a secret: it gives the line's number.
- **In the app's own file** the secret is in whatever form the app keeps it, which for ES-DE and RetroArch is plain text.

For an app whose file reap can't read, there is one way to tell whether a secret is the one reap last handed over: a salted, slow
hash (`reap.secrets`). Nothing uses it yet. A random token can't be got back from it, but a short password could be guessed by someone
who has the hash.

### An account

An account your config names ([settings.md](settings.md#accounts)) goes into the keys that the `accounts` block of each app's mapping
gives its parts ([scanning.md](scanning.md#appyaml-the-mapping)). ScreenScraper's goes into two of ES-DE's `es_settings.xml`:

```
  set              esde           es_settings.xml          ScraperUsernameScreenScraper   (absent) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          ScraperPasswordScreenScraper   (another) -> (secret)   (accounts.screenscraper)
```

Each is a secret key like any other ([Secrets](#secrets)), so what the app has already is told from yours in the same way:

- **An account typed in the app, and none in your config,** or `none`: reap leaves it.
- **The same one in both:** nothing is listed.
- **Another in your config:** `plan` lists it and `apply` writes yours, on every run where the two differ. So one you type in the app later is
  replaced at the next `apply`.
- **The original reap keeps** of the file has the account's values emptied.

And for an account alone:

- **No half of it:** where a part can't be looked up, or the file can't hold it, the problem names the part, `esde: accounts.screenscraper.password:
  secrets.yaml has no screenscraper_password`, and no part is written. The app's other keys are.
- **Over it goes the app's own key** from your config: neither `plan` nor `apply` looks that part up, and `plan` notes `esde accounts.screenscraper: apps.esde.raw sets
  ScraperUsernameScreenScraper instead`. That key is written even where the account's other part can't be had. One that says `none`, or that can't be
  looked up itself, keeps the whole account back, since the app would have one account's name and another's password; for `none`, a note says so.

### A key you changed on the device

Most keys of a file are put back at each `apply`. A file the app's mapping lists in `kept_on_device` ([scanning.md](scanning.md#appyaml-the-mapping)) goes
by another rule, the one [a core's options](#retroarchs-core-options-files) have: a key you changed in the app since reap wrote it is left. Today that is
ES-DE's `es_settings.xml` alone. For each key reap records the value it last wrote, or found there as wanted ([What reap records](#what-reap-records)), and
goes by that.

A value you **typed**: under `raw`, under `apps.esde.theme`, or for a setting.

| the device has | on record | reap |
|---|---|---|
| the config's value | anything | changes nothing, and records it |
| another | nothing | writes the config's: the first time |
| another | another than the config's | writes the config's: you changed the config |
| another | the config's value | leaves it, with a note on every run: you changed it in ES-DE |

A value **nobody typed**: a built-in one, or one a rule worked out.

| the device has | on record | reap |
|---|---|---|
| the wanted value | anything | changes nothing, and records it, unless it is the app's default |
| the app's default | nothing | writes the wanted one |
| the value on record | that value, and the wanted one is another now | writes it |
| anything else | anything | leaves it, with a note on every run |

```
  record           esde           es_settings.xml          ThemeColorScheme, ScraperRegion   (as wanted already; reap records them)
  note             esde: es_settings.xml ThemeColorScheme is 'light' on the device and 'dark' in your config; left as set on the device
  note             esde: es_settings.xml InputSwapButtons is 'true' on the device and 'false' as reap's built-in value; left as set on the device
```

- **A `record` line** lists the keys that are as wanted and aren't on record yet; `apply` records them, and closes nothing for it. Without the record, reap
  would write its value over the next one you choose on the device.
- **To keep what you set on the device,** write it in the config, and the note goes. **To put the config's value back,** set it in the app, or
  change it in the config.
- **Three kinds of key in such a file are outside the rule,** and written at each `apply` like those of any other file:
  - a [secret](#secrets), which no record holds;
  - a key that moves a folder, such as `MediaDirectory`: the stored scan's `moved_by` says which those are;
  - a key the app reads and never saves (`saved: false`): the app drops it at its next save, which is no change of yours.
- **The emulator for each system** is in ES-DE's gamelists and not in this file, so it is [written as it was](#a-frontends-emulator-for-each-system).
- **A theme that is gone.** ES-DE puts `Theme` back to `linear-es-de` when it doesn't find the theme's folder, and that is no change of yours. So whenever reap
  finds the folder of the theme your config names missing from the device, it takes the theme's keys off its record, and writes them afresh once the theme is
  back, or in the run that copies it. They come off even in a run that can't read the settings file. Where nothing is copied in this run, a line says so once:

  ```
    record           esde           es_settings.xml          Theme, ThemeVariant   (off the record until the theme is back)
  ```

  reap can't tell a folder that went and came back between two runs, with ES-DE opened in between. That shows as the note above, and choosing the theme
  in ES-DE ends it.
- **A file that isn't there holds nothing of yours:** each key is listed, and written once the app has made the file again. To have every value of the config written, whatever ES-DE has,
  remove the file and run `apply` before you open ES-DE, and again after.
- **The record goes with the file.** It is by the file's path. Where the app's file is at a path with none, and a file on record isn't where it was any more, it has moved, with `--move-files`
  or by hand, and its record counts. One moved by hand keeps it unless an `apply` ran before you picked the folder in the app, and found no file. Where the one on record is still in the old folder, this is another file, and nothing is on record of it.
- **Settings ES-DE made afresh between two runs,** in the same place or in another once the old one is gone, look like ones you put back to their defaults: they are left, with the notes.
- **A card that is out is no change.** The record of a file on it stays as it is. An older file reap finds elsewhere meanwhile goes by a copy of that record.
- **A reinstalled app starts anew:** its records are dropped, as for the other sections of `state.json`, though ES-DE's file outlives it in shared storage. So the next `apply` writes the
  config's values, and `plan` lists them first.
- **`apply` writes no key that `plan` didn't list,** in such a file, those outside the rule included: one that comes up in between fails with `not in the plan; run plan again`. One `plan` listed that
  goes by the rule and has another value by then fails with `wasn't written: changed on the device since the plan; run plan again`. The file is read once more with
  the app closed, and where such a key has changed even then, nothing of the file is written.

### What is yours to do

`plan` lists an instruction reap can't check once, so that a second `plan` shows only what is new. `reap by-hand` lists every
instruction, whenever you ask:

```
RP5A0001 (Retroid Retroid Pocket 5): 4 things for you to do
`reap apply` still has changes of its own to make

watermelonds
  to do  pick /storage/emulated/0/ROMs/nds as watermelonds's roms folder
  check  hotkeys.menu: Settings > Input > Key mapping: Pause = select + west
  check  hotkeys.exit: Settings > Input > Key mapping: Exit game = select + start

obtainium
  to do  tap Continue in its Import apps dialog (pack v9.0.0, sent 2026-12-24); if it isn't open, reap apply opens it again

to do: reap can see it isn't done yet
check: reap can't see whether it's done
north, east, south and west are the four face buttons, by where they sit
```

- **It is for whoever holds the device,** who may not be the one who ran `apply`. It's plain text, to print or send.
- **`to do`** is what reap can see isn't done: a pick it can read back, a setting of yours a settings copy shows undone (with
  the value the app has, `(it has Auto)`), a BIOS the app lacks, an app to open once, an import missing from Obtainium's
  list. It comes first in each app, and goes when it's done.
- **`check`** is what reap can't see. It stays, whether or not you have done it: the line says what the app should show.
  reap keeps no record that you did it.
- **What it leaves out** is what `plan` leaves out for good: a value the app starts with, one a settings copy shows the app
  has, a folder set to `none`. A system file
  you have yet to supply is a warning in `plan`, and a private key reap has no name for is a note there.
- **It works out the whole plan,** apps still to be installed included, and says when `apply` still has changes of its own.
  Where part of the plan failed, it says that an app may be missing, and exits 1.
- **The reminders:** while there are instructions you were told before and reap can't check, `plan` notes how many, and that `reap
  by-hand` lists them; an `apply` that leaves anything pending ends by naming the command. `plan` doesn't count the Obtainium
  tap where reap can't read Obtainium's list, or that device would have the reminder for good.

### Files that don't exist yet

An app may create its files only on its first run, and some only when they're closed: Cemu
writes `settings.xml` on exit, not at first launch (from the earlier project).

For one of an app's own files that isn't there, `plan` lists every managed key as `(absent) -> <value>`.
What `apply` does follows the mapping's `first_run.asks`:

- **The first run needs no taps:** `apply` launches the app once, before it moves or writes any of that app's files, for the files
  that aren't there and the folders its [system files](#system-files) wait for. It looks once a second for all of them, for up
  to 30 seconds: Dolphin copies thousands of files before it makes its settings, while RetroArch makes `retroarch.cfg` as it
  starts. It then closes the app ([Closing an app](#closing-an-app)) and checks for each again, since an app may make one only
  as it closes, at the cost of the full 30 seconds. `plan` notes that it will. If a file or a folder still isn't there, the
  outcome is pending and asks you to open the app once and leave it. When the device refuses the launch, or refuses to close
  the app twice, that fails as `<app>: opening it once for its first run: <what the device said>`, and the rest goes on.
- **The first run needs you,** such as PPSSPP's folder pick on Android 11+: nothing is launched or closed,
  and the outcome is pending and asks you to open the app once and leave it. Where the pick that comes
  first is the data folder's, `plan` lists the pick instead, and notes that the file's settings follow on a
  later run. Where the app is installed in this run and reap can't place its data folder yet (PPSSPP with
  no `data_folder`), `plan` notes `<app>: its first run asks you to pick its data folder; its
  settings follow on the next run` (`tap through its setup`, for a first run that needs you for anything but a pick), and the
  outcome is pending with the same text. In each case, they follow once the app has made the file.
- **The file is named after the pad** ([scanning.md](scanning.md#places)), such as Flycast's: the app makes it as it
  first hears from the pad, not as it starts, so the outcome asks you to open the app once, press any button on the pad
  and leave it. After you change `device.controller_mode` the pad has another name, and needs one press again. reap
  doesn't make the file itself: the app replaces its own defaults with it, and may not be able to save over a file adb
  made ([devices.md](devices.md#results), check 13).

**A file the app makes only as it saves** (its place says `made: on_save`, [scanning.md](scanning.md#places)), such as
Dolphin's `Hotkeys.ini`, reap makes itself, holding only the keys whose wanted value differs from the app's default: with none, it
isn't made. It is made only in a folder that is there. Where the folder isn't, `apply` opens the app once and waits for the folder, as
it does for a file, or leaves the outcome pending: a folder adb made in the app's `Android/data` would be adb's, and the app couldn't
save its other settings there. The file itself may be adb's, since the app's saves put a new one in its place.

A file of a core, a folder or a system is another matter: an app writes one only when you ask it to
(RetroArch an override you save from its menu, ES-DE a system's gamelist when you scrape its games or change
something about it), so reap creates it ([The file route](#the-file-route)), and `plan` lists only the keys
whose wanted value differs from what applies without it. A file that needs no key isn't created.

None is created before the app's own files are there. While one of the own files reap writes for the app isn't
there, or can't be read (one in a folder you're still to pick aside), reap still works out the app's per-core and
per-system changes, from the config without listing any core's folder or reading any per-core or per-system file or
gamelist already there, and then lists none of them. Where that work wants any change, `plan` gives one note in
their place, `<app>: its own files aren't there yet; its per-core and per-system files follow on a later run`, and
the other notes the work gave (a core with no facts, say) are dropped with the changes. Where it wants none, its
notes are listed as usual. An app's shader presets and its cores' options files wait the same way. When the app's own files have appeared by the time
`apply` gets to it, as RetroArch's do once the cores step has opened it, those files still aren't written, since the
plan showed none of their changes: one pending outcome says `its per-core and per-system files follow on the next run;
run reap again`.

### Closing an app

In `apply`, before reap writes an app's files, or moves them with `--move-files`, it closes the app gently,
once. Where its first run has files or folders to make and needs no taps, it is launched once first, then closed the same
way. A file or a copy waiting for a first run that needs you closes nothing, and nor does a copy alone, whose file is new to
the app. `plan` changes nothing, so it reads files as they are and closes nothing. `apply` reads each file again once the
app is closed.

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
  A `when: key` condition reads the key in the app's file, and a key the file doesn't hold reads as its
  stored `default`: RetroArch reads its overrides while `auto_overrides_enable` is on, which it is when
  `retroarch.cfg` has no line for it.
- **Beside the ROM for games under the ROM place** (`beside_rom`, `when: in_roms`): each game's own folder
  for a game under the app's `roms` place, and the next alternative for any other game. `plan` says both:
  `<app> keeps <purpose> for a game under its ROM folder beside the game; <folder> for the rest`, with `a
  folder it picks` where reap can't place the rest.
- **Moved by a key reap can read:** that key's value; a relative one is under the data folder. A key that
  is empty, at its stored `default`, or RetroArch's `default` leaves the place to its other movers and its
  `at`.
- **Moved by the picker, with the pick in a key reap can read:** the URI, decoded. Where the key is a list, each pick
  adding an entry (Dolphin's `ISOPath{n}`), the place is your folder when one of the entries is that folder itself, by [any
  of its names](#moving-files-when-a-folder-changes), in any order. reap reads such a list and never writes it: an entry
  without the pick behind it gives the app nothing.
- **Moved by the picker, with the pick in Android's grant table** (`kept: grant`): the picked folder, read
  from `dumpsys activity permissions` for the app's uid ([devices.md](devices.md#results), check 15).
  A grant whose folder isn't there is ignored: Android keeps a grant on a folder that was renamed or picked
  again elsewhere (ES-DE runs its setup again when a picked folder is gone), so the place is found among the
  app's other grants, or else as one reap can't name (below). Where the app holds more than one grant, reap
  tells which grant is which place:
  - **a grant on the folder you set for the place's purpose** (or on your `data_folder`, for the data place) is that
    place, so the common case, you picked what `plan` told you to, needs no marker. The grant may have another of the
    folder's [names](#moving-files-when-a-folder-changes), and reap then uses the grant's;
  - **otherwise the one grant holding the place's `marker`:** ES-DE's data folder holds
    `settings/es_settings.xml`, its ROM folder `.nomedia`;
  - **otherwise reap can't name it** (melonDS's `roms`, `saves` and `bios_ds` have no marker): the place is
    at its `at` where one holds here, else reap looks for its marker as for a place moved privately (below).
    The pick is listed as an instruction, on every run until your folder is among the grants. The marker in your folder isn't
    enough: it says that the place's files are there, not that the app holds the folder. An app can use a data, saves or
    states folder without a pick where yours is the place's `at` or the app's own in `Android/data`, so none is listed then. A
    ROM folder always needs its pick: ES-DE is asked for `ROMs`, its default, until it holds it.

  Where the place is a set of folders, each pick adding one (WatermelonDS's ROM folders), reap asks only whether each
  folder it wants is among the grants. It leaves the others alone: they are folders you added yourself, picks of
  places reap doesn't track, or a wrong ROM folder, which [the pick still to make
  names](#the-rom-folder-an-app-is-asked-for).
- **Moved privately,** by a `preference`, a `first_run` pick, or the picker with the pick kept privately: reap
  can't read the pick. Where one of the place's `at` alternatives holds here, the place is there. Otherwise
  reap looks for evidence: the place's `marker`, in the folders reap knows about:
  - the folder you set;
  - each of the place's `at` alternatives that may hold on this device (a folder the app can't reach holds
    only a stale copy);
  - the folder a `first_run` mover's `to` names (PPSSPP's `Android/data` folder, `app_external`);
  - the folder where reap last found the marker, which `state.json` keeps.

  What it finds decides:
  - **the marker in your folder:** the place is there, except for a [system-files](#system-files) folder you pick, whose marker
    is a file you supplied yourself. A pick reap can read back is still listed until the app holds the folder;
  - **only in another folder:** the place is there for now. reap uses it, and notes `<app>'s <purpose> is
    in <folder>, not yet in <your folder>`;
  - **in two folders:** reap reports both and changes neither;
  - **nowhere, or no marker to look for:** reap can't tell. It lists what to do, once for each text, and
    records it.
- **With a condition reap can't read,** a `when: key` or a mover's `needs` on a key in a private file: reap
  can't tell whether it holds, so it doesn't take that `at` or a later one. It looks for the place's
  `marker` as for a place moved privately, and where there is none it lists what to do. melonDS's saves folder has such a
  condition, but its pick is in the grant table, so it's listed until it's made. What reap can't read back is listed once
  for each text, and recorded.
- **Inside another place:** wherever that place is now.

A copy found in a folder where the place isn't now is reported, never changed. It's likely left over from
an older install or another storage mode. reap never searches beyond the folders it knows about.

### Moving a place to your folder

reap takes the first of the place's `moved_by` that works on this device, for each place of a purpose
you set a folder for, and for the data place when you set `data_folder`. The data place's is listed
first: a fresh PPSSPP without path access asks for its data folder before you can pick a ROM folder in it.
A place already in your folder needs nothing. Where a pick moves it, the folder counts by [any of its
names](#moving-files-when-a-folder-changes). For a pick reap can read back, the app has to hold the folder: its marker there
isn't enough, and nor is it enough for a ROM folder to be the app's default. Any other folder needs no pick where it's the app's
default or its own in `Android/data`. A key that has another name for the folder is written again, as reap writes it. For any
other place:

| `by` | what reap does | it works when |
|---|---|---|
| `key` | writes your folder's path, by the file route. reap creates the folder first. On a `list` key, adding your folder to the list isn't built yet: `plan` notes it | the app can reach your folder by path: read for `roms`, read and write for the rest |
| `picker` | an instruction: `pick <folder> as <app>'s <purpose> folder`. Where the mover `needs` a key's value first, the instruction ends `; first set <label> = <value> in the app`, as the app's screen has them (melonDS's `Save next to ROM file = off`). reap creates the folder first. Where the pick is kept in the grant table or in a key it can read, it reads the pick back, and lists it on every run until the app holds the folder; one kept privately is listed once for each text | always, for a folder the picker takes ([install.md](install.md#by-volume) lists the ones it refuses); `plan` notes a refused folder instead |
| `preference` | an instruction: `set <app>'s <preference> to <folder> in the app`. Where the preference is a choice of the app's own places, which takes no folder (melonDS's and WatermelonDS's `Save state location`), there is nothing to ask for, and `plan` notes where the place is: `<app> keeps its <purpose> in <folder>, unless <label> in the app says otherwise`. The folder is `its saves folder` until reap can tell which one that is | always |
| `first_run` | an instruction for the app's first run: `when <app> first runs, choose <folder> as its <purpose> folder` | only while reap finds the place nowhere, which means the app hasn't run. Once it finds the place, `plan` notes that the folder can't move: reap never clears an app's data |
| `launcher` | nothing: reap keeps the default | never |

A place that nothing can move on this device stays put:
- **inside the data folder:** moving the data folder, where the app allows it, moves it too;
- **system files** (a `bios` or `firmware` place): a folder of the app's own is never moved, even where a key could
  (RetroArch's `system_directory`). Your files are brought to a `bios` place instead, and one with no folder until you pick it
  gets yours as a pick: see [System files](#system-files);
- **otherwise:** `plan` notes where the app keeps it: `<app> keeps its <purpose> in <folder>`.

A place whose folder you set to `none` ([settings.md](settings.md#folders)) stays put too: reap writes no key for it, lists
no instruction and gives it no note of its own. A key reap wrote for it earlier keeps its value.

A ROM folder that moves by the picker is asked for system by system ([The ROM folder an app is asked
for](#the-rom-folder-an-app-is-asked-for)).

With `--move-files`, the place's contents move too, unless they are ROMs ([Moving files when a folder
changes](#moving-files-when-a-folder-changes)). For a place moved by hand, the marker moves with the files
before you've made the change. If the app then recreates its files in the old folder, the next run finds
both and reports it.

### The ROM folder an app is asked for

An app that takes its ROM folder from Android's picker (a `roms` place whose first mover is the picker), or by hand (a
mapping's `by_hand` block), is asked for one folder for each enabled system it runs: `folders.roms`, then the system's
folder in the folder table ([scanning.md](scanning.md#the-folder-table)). Each pick is an instruction of its own; a
by-hand app gets one line naming them all:

```
  pick             dolphin        pick /storage/emulated/0/ROMs/gc as dolphin's roms folder
  pick             dolphin        pick /storage/emulated/0/ROMs/wii as dolphin's roms folder
  by hand          duckstation    folders.roms = /storage/emulated/0/ROMs/psx, in DuckStation's settings
```

- **An app that runs no enabled system** is asked for `folders.roms` itself, which covers a frontend such as ES-DE.
- **A `folders.roms` you set for one app** (`apps.<app>.settings`) is used as you wrote it.
- **With `folders.roms: none`,** for one app or for all, an app is asked for no ROM folder.
- **A wrong folder is named** at the end of a pick that's still to make, where reap can read the app's picks:
  `(it has ROMs/psx)`, or `(it has ROMs and ROMs/psx)`. A wrong one is a folder the app holds and isn't asked for:
  `folders.roms` itself, or any system's folder in it, by [any of its names](#moving-files-when-a-folder-changes). For an app
  with a `folders.roms` of its own, that goes for the one every app goes by too. It's shown by its path on `device.storage`, or
  by its whole path when it's elsewhere. reap takes any other folder for one you added yourself, and doesn't name it. Only the
  plan names a wrong one: `apply`'s outcome and what reap records are the pick alone.
- **A system the folder table has no folder for** gets the note `<app>: no folder known for <system>; reap-scan folders
  import`, as for any app that runs it, and the app's other systems are still asked for; with no other, the app is
  asked for `folders.roms`.
- **A ROM folder is never moved,** whatever changes it: `--move-files` leaves the ROMs where they are. When
  `folders.roms` changes and a frontend leaves a folder that holds anything, `plan` still warns that it won't see
  what's in it. There's no warning where the old folder is, or is in, one of the frontend's own systems' folders in the new
  one: ES-DE finds the games in `ROMs/snes` from `ROMs` too. An app asked for its systems' own folders gets no such warning:
  of the other folders picked in it, reap knows only those it has a name for, and the pick names them.

*Why:* ES-DE starts these apps with a document address in the system's own folder, and gives no access with it. Its
guide says that for most emulators the pick "has to be for the specific system" (`ANDROID.md:49`, v3.5.0). At
`folders.roms`, an app can also list other systems' discs as its own, and one that doesn't look in subfolders lists
nothing. Whether a pick of the system's folder is what ES-DE needs is open check 28, for Dolphin,
and whether it starts Flycast's and hakuX's games so is 37 and 40 ([devices.md](devices.md#open-checks)).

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
- A hotkey on the modifier's own button, in an app that takes chords, is left out, with a note, `<app> <setting>:
  <button> is the hotkey modifier itself`: a chord needs two buttons, and Flycast, for one, takes a button with itself
  for that button alone.
- **An app that gives an input one action,** as Flycast does, drops one of two that want the same input when it next
  saves. The first in the mapping's order gets it, a hotkey before a bind, and the other is left out, with a note,
  `<app> <setting>: <the first> has that button` (`<app> bind <slot>: …` for a bind). Under
  `hotkeys.modifier: none` that takes each hotkey's button from the game, which one more note says. If you change
  something on Flycast's controller screens meanwhile, it deletes those buttons' game binds; back under a modifier, reap
  restores the face buttons, and Start, L1, R1 and R2 are yours to map again in Flycast.
- A hotkey or a bind left out this way is unbound, as one set to `none` is, and a by-hand one is listed as `none`: left as it
  was, a bind from an earlier run, or one the app starts with, would still work.
- A hotkey set to `none` is written as the app's own word for a button bound to nothing, the mapping's
  `unbound` ([scanning.md](scanning.md#appyaml-the-mapping)): `nul` for RetroArch. It's written like any other
  value, so a button bound on an earlier run is unbound, and the next `plan` reads it back and lists nothing.
- An action the app doesn't have gets a note where you set it ([A setting an app can't
  express](#a-setting-an-app-cant-express)). Cemu, for example, has only
  menu and exit. An app without a modifier key gets no such note for `hotkeys.modifier`: a chord holds the
  modifier, or the note above says it can't be held.
- **An app that wants the pad's name beside a hotkey,** as Dolphin does in `Hotkeys.ini`, gets it as it does [beside a
  bind](#controller-binds). On a model with no controller facts none of its hotkeys is written, with one note, `<app>: no controller
  facts for this model, so no hotkeys`.
- An app whose mapping routes no hotkey at all, such as ES-DE, gets one note for all those you set,
  `<app>: no hotkey keys`. In the earlier project the apps with no hotkey keys were Eden,
  Vita3K, aPS3e, Xendroid, melonDS, Xemu and Pico8. melonDS's and WatermelonDS's hotkey actions live in a private
  binds file reap can't write, so the ones that match a setting are by hand: melonDS's Pause, Quick Save, Quick
  Load and Fast Forward (Toggle), and WatermelonDS's those and Exit game. Neither has a modifier; WatermelonDS's
  binds take two-button chords, so its instructions name the modifier and the button together. ARMSX2's hotkeys are private
  preferences, by hand too, each taking one button or two. hakuX has no hotkey keys: its menu opens on Back or Guide, and
  saving, loading and leaving are in that menu.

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
- **An app that doesn't detect the pad** takes every slot its console has a control for: the buttons, the sticks, the
  triggers and the d-pad. Dolphin's mapping is the GameCube pad on port 1. A Wii Remote's controls aren't mapped, and
  rumble is off once reap has written the pad's binds to a fresh install: you set both in Dolphin.
- **An app that keeps its binds in its own storage** takes the four face slots, by hand: melonDS, WatermelonDS, ARMSX2 and
  hakuX.
- **ES-DE** has no `binds`.

How the step writes them:

- **Each slot is encoded** from the model's controller facts, `controller.arrangements[mode].slots`: what
  the slot sends in the arrangement `device.controller_mode` sets ([scanning.md](scanning.md#the-facts)).
  A model with one arrangement uses that one, whatever the mode says. A slot the encoder can't write here
  (one that sends nothing, only an axis where the encoder needs a keycode, or a keycode the encoder has no name
  for) gets a note, `<app> bind <slot>: <why>`, and the other slots are still written.
- **`controls.layout: nintendo`** goes through the app's own swap key when its mapping has a line for
  `controls.layout`. Otherwise the four face slots are swapped: south takes east's input and west takes
  north's, and the other way round.
- **A bind that already holds its value isn't listed,** so an app already set costs nothing.
- **A model with no controller facts** gives an app whose binds reap writes none, with a note.
- **A slot with several keys** gets its input in each of them: a GameCube trigger has one key for the light press and
  one for the full press.
- **An app that ties its buttons to one pad** has a key for the pad's name in each file with buttons, the mapping's `pad`, such as
  Dolphin's `Device` in `GCPadNew.ini` and in `Hotkeys.ini`. reap writes it with the first button it binds in the file: the pad's
  name in the arrangement the mode sets, in the form the app has around it (`Android/1/Xbox Wireless Controller`). The app ignores
  every button in the file without it, so on a model with no controller facts, whose pad's name reap doesn't know, none is bound
  there, with a note.
- **An app that keeps a file for each pad,** as Flycast does, has the pad's name in the file's path instead. On a model
  with no controller facts, or a pad whose name holds a character no file name should, reap can't tell which file it is,
  and says so in a note.

**By hand.** Where the mapping's `binds` say `route: by_hand`, `plan` works each slot out the same way, and lists the layout as
one instruction in place of the binds: `controls.layout: <where> = <label> on the <position> button, <label> <position>, …`,
each `<label>` the app's own name for the slot's key (a slot's several keys are joined by `and`).

- **It's listed only where the app doesn't have the layout already:** when every slot's key starts, by its stored default, as
  what its position sends here, there is nothing to do, and the line is listed only to undo one listed before. A key with no
  stored default counts as different.
- **What reap can't tell:** it records the line's text, which is in positions, not the keycodes behind them. When
  `device.controller_mode` changes and changes back, or changes under a layout whose line was never listed, buttons you set by
  hand in the app send other keycodes, and the line may not be listed though the layout is now wrong. It's listed again
  when its text changes.
- **It names every slot** the encoder can write here, not only the ones that differ, so its text says the whole layout you want.
- **On a model with no controller facts** reap can't tell what the app starts with, so the line is listed. It names positions,
  which need no facts.
- **`apps.<app>.raw` can't set one of its buttons,** nor any key of a binds file only the app writes
  ([settings.md](settings.md#an-apps-own-keys)), so one line says it all.
- **A slot the encoder can't write here** is left out, with the same note as for a file.

A wrong full binding can leave an app with no input at all (Dolphin, for example, ties its binds to a
device name), so `plan` lists every bind before `apply` writes it.

## ES-DE and RetroArch's cores

Some apps keep a setting in a file they have one of per core, per content folder, per game or per system: a
place with a `scope` ([scanning.md](scanning.md#places)). reap writes four kinds: a frontend's emulator for each
enabled system (ES-DE's gamelists), a core's and a system's settings in the files an app layers over its own
(RetroArch's overrides), a core's own options, and shader presets. Each file is found like any other place, with its path's placeholders filled for one core,
folder or system (`{library_name}`, `{content_folder}`, `{system}`), and goes by the file route ([The file
route](#the-file-route)); one that isn't there is created ([Files that don't exist
yet](#files-that-dont-exist-yet)). The step takes only the places the four sections below describe, so no other
scoped place is written: not a remap or a game's file. A path holding a placeholder reap has no
value for, `{game}`, `{game_id}` or `{controller}`, is refused before it's used. The step names no app: what
follows comes from each app's places and mapping.

### A frontend's emulator for each system

ES-DE takes its ROM folder from `folders.roms`, by its picker, and the emulator for each enabled system from
`systems.<system>.emulator`, with its `core` for RetroArch ([defaults.md](defaults.md#systems)). Its mapping's
`emulator` block says where ES-DE keeps it ([scanning.md](scanning.md#appyaml-the-mapping)): as the label of one of
the system's commands, `alternativeEmulator/label` in `gamelists/<system>/gamelist.xml` under its data folder. For
each enabled system, whichever app runs it:

- **The system** is ES-DE's system whose folder is the system's folder in the folder table
  ([scanning.md](scanning.md#the-folder-table)). A system the table has no folder for gets a note, `esde: no folder
  known for <system>; reap-scan folders import`, and one whose folder is none of ES-DE's systems, `esde: no system
  of its own has the folder <folder> (<system>)`.
- **The command** is chosen from that system's commands ([scanning.md](scanning.md#systems)), among the ones
  that launch the system's emulator:
  - for an app whose commands load a core (RetroArch), the ones on the system's core, or on one of the core's
    build ids (`cores.<core>.builds`, such as `mupen64plus_next_gles3`);
  - for any other app, the ones that name the app's package; of several, those that name it first, where any
    do, since a command lists its packages in ES-DE's order of preference (its melonDS command names
    WatermelonDS's package second, so `nintendo_ds` on WatermelonDS takes WatermelonDS's own command).

  One: its label. Several: the mapping's `emulator.prefer.<app>` where it names one of them, else the first, with a
  note, such as `esde: 3 commands of ps3 launch aps3e (aPS3e Game Serial (Standalone), aPS3e Directory
  (Standalone), aPS3e ISO (Standalone)); writing the first; set esde's emulator.prefer.aps3e to choose`. None, or a
  system with no commands: a note, such as `esde: no command of snes launches ppsspp`, and nothing is written for
  that system.
- **Compared** with the label in the gamelist. A gamelist with no label compares as ES-DE's default, the system's
  first command, so a system on ES-DE's default emulator lists nothing on a fresh device, and its gamelist isn't
  created. On the built-in defaults, the wanted command is ES-DE's default for 34 of the 49 systems. That ES-DE
  accepts a gamelist reap created is open check 18 in [devices.md](devices.md#open-checks).
- **`LegacyGamelistFileLocation`:** reap always writes the data folder's gamelist. With ES-DE's
  `LegacyGamelistFileLocation` on and a `gamelist.xml` in the system's ROM folder, ES-DE reads that one instead,
  and the label reap wrote has no effect. reap writes no gamelist beside the ROMs.

### A frontend's theme

The theme in `apps.esde.theme` ([settings.md](settings.md#es-des-theme)) goes into keys of `es_settings.xml`, which the `theme` block
of ES-DE's mapping names ([scanning.md](scanning.md#appyaml-the-mapping)):

```
  set              esde           es_settings.xml          Theme                          'linear-es-de' -> 'art-book-next-es-de'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeColorScheme               '' -> 'dark'   (apps.esde.theme)
```

- **Only once the theme is on the device.** ES-DE replaces a `Theme` whose folder it doesn't find with its default, and saves that.
  So reap lists the theme's folders over adb, in the order ES-DE prefers them: first the one its downloader fills,
  `Android/data/org.es_de.frontend/files/themes`, then `themes/` in its data folder. A theme is there when its folder holds a
  `capabilities.xml`. adb can't list the folder inside the app, so the theme ES-DE falls back to, `linear-es-de`, counts as there.
- **One that isn't there and is in your workspace's `themes/`** is copied first ([below](#a-theme-copied-from-your-computer)).
- **One that is in neither and is in ES-DE's own theme list** is downloaded, then copied ([below](#a-theme-from-the-frontends-list)).
- **A theme that is nowhere** is an instruction on every run until it is there, `theme: Main menu > UI Settings > Theme downloader:
  download <name>`, with a note that the theme's settings wait for it. None of its keys is listed or written.
- **Each choice is checked** against what the theme declares: in the `capabilities.xml` reap read on the device; in the one on your
  computer, for a theme to be copied; or, for `linear-es-de` with no copy on the device, in the stored scan ([scanning.md](scanning.md#themes)). One it hasn't got is a problem, `esde:
  <name> has no variant 'grid'; it has: …`, and so is one it keeps from being chosen. That key isn't written, and the theme's others are.
- **A `capabilities.xml` reap can't read or follow** is a problem, and none of the theme's keys is written.
- **The name is written as the folder spells it,** whatever case the config has.
- **A theme that comes after `plan`** isn't chosen by the `apply` that follows: each of its keys fails with `not in the plan; run plan
  again`, since `plan` didn't list it, and the file's other keys are written.
- **Where the files of ES-DE's data folder are in the folder you want and you haven't picked it in ES-DE yet,** as after `--move-files`, nothing is
  said of the theme: its settings wait for the pick, which a note says ([Moving files when a folder
  changes](#moving-files-when-a-folder-changes)).
- **Afterwards they are keys like any other** in the file: one you change in ES-DE's menu is left, with a note ([A key you changed on the
  device](#a-key-you-changed-on-the-device)).

#### A theme copied from your computer

A theme that is in neither of the device's two folders, and isn't the one that ships in ES-DE, is looked for in `themes/` in your workspace
([cli.md](cli.md#workspace)), by its name in any case, and then among those reap [downloaded](#a-theme-from-the-frontends-list). One that is there with a `capabilities.xml` at its top is copied into `themes/` in
ES-DE's data folder, the place the mapping's `theme.copy_to` names, and its keys are listed with the copy:

```
  copy theme       esde           art-book-next-es-de -> /storage/emulated/0/ES-DE/themes   (318.0 MB, 4,180 files)
  set              esde           es_settings.xml          Theme                          'linear-es-de' -> 'art-book-next-es-de'   (apps.esde.theme)
```

- **When:** in `apply`, before any of ES-DE's files is written, and with ES-DE left as it is, since a theme that is new to it changes nothing it
  has open. The theme's keys are written only if the copy ended well; the file's other keys are written all the same.
- **Only once ES-DE has made `es_settings.xml`,** which is how reap knows where the data folder is, and only once you have picked the data folder your
  config names. Until then the line says what the copy waits for, `; once you have opened esde and it has made es_settings.xml` or
  `; once you have picked its data folder`, and so does the outcome of an `apply`, which copies nothing and is pending.
  The folder to be picked is where the theme goes, so the line names that one, and the check for room is of its storage. A theme that is in that
  folder already isn't copied.
- **Staged, then named:** the theme's files are pushed into `<name>.reap-tmp` beside its place, and each one's size is compared with the one on your
  computer. `capabilities.xml` goes last, once the others are whole, since ES-DE takes any folder that holds one for a theme. Then the folder gets its name.
- **A copy that fails** is removed, and is an outcome that fails. One that was stopped, by Ctrl-C or a device unplugged, leaves the staged folder.
  The next run lists it as `remove`, whichever theme your config names by then, removes it, and starts the copy again. One in a data folder ES-DE
  has left since isn't looked for.
- **Run nothing else of reap's on that device meanwhile:** a second run takes the copy that is going on for one that was stopped, as it does
  [a settings file's](#secrets), and a second `apply` removes it.
- **Never over a theme that is there.** Where the data folder's `themes/` has a folder of that name with no `capabilities.xml`, which is no theme to ES-DE,
  `plan` has a problem that says to remove it.
- **The check for room:** the files' sizes, with 1 GB to be left free on that storage, by what `df` says is free there. The 1 GB covers what a card
  takes beyond a file's own size, and what Android itself needs. A theme that doesn't fit is a problem, `esde: art-book-next-es-de needs
  318.0 MB and internal storage has 1.1 GB free, 1.0 GB of it to be left free: not copied`, and none of its keys is listed.
- **What is copied** is the whole folder but a `.git` at its top, which a theme got by `git clone` has and ES-DE has no use for. A folder that holds a link
  is a problem that names it: adb would send the link, and shared storage can't hold one.
- **A theme's folder in `themes/` without a `capabilities.xml`,** spelled so, at its top gets a note, since the theme may be one folder further down, and the
  theme is looked for in ES-DE's list as if the folder weren't there.

#### A theme from the frontend's list

A theme that is neither on the device nor in your workspace's `themes/` is looked up in the list ES-DE's own downloader uses, whose address is in the
stored scan ([scanning.md](scanning.md#themes)), and downloaded to your computer:

```
  fetch theme      esde           art-book-next-es-de from esde's theme list (github.com/anthonycaccese/art-book-next-es-de), downloaded to this computer
  copy theme       esde           art-book-next-es-de -> /storage/emulated/0/ES-DE/themes   (318.0 MB, 4,180 files)
```

- **In `plan`,** as an app's APK is: what the theme declares and how large it is are known only from the theme, and `plan` checks your choices by the one and
  the room by the other. `reap by-hand` works the plan out too, so it downloads as well. Nothing reaches the device before `apply`, which copies what `plan` downloaded and downloads nothing itself: a theme that is needed then and that `plan` didn't download fails, with `run plan again`. A message says that the download has begun, since it can take
  minutes.
- **Once.** reap takes the head of the repository's default branch, as ES-DE's downloader does, and keeps it in `var/cache/themes/<app>/<theme>/`. A theme that is there is copied from there on
  every later run, with no look at the list or for a newer version, and with no `fetch theme` line. Nor is there one where the theme came and can't be copied: the problem says why. Remove the folder to have it downloaded again.
- **A theme is found in the list** by its `reponame`, in any case. That is the folder ES-DE's downloader makes and the name the `Theme` key takes. Both parts of the list
  that an Android build reads count, `themes` and `themesAndroid`. The titles, variants and colour schemes the list has are names for people, so your choices are checked against the
  theme's own `capabilities.xml` and never against the list.
- **From the host's own archive of the repository,** over HTTPS, by the address in the list. Each host has its own form of it, and reap has code for two:

  | host | in the list | how |
  |---|---|---|
  | `github.com` | nearly every theme | its download pages, not its API: no token is sent, and GitHub's hourly limit on API requests doesn't count them |
  | `gitlab.com` | the list itself, and a theme or so | its archives, and its plain files for the list |
  | `git.es-de.org` | `modern-es-de` and `slate-es-de`, which only Android builds are offered | not downloaded: it gives no archive of a repository (404), only a `git clone`, which is how ES-DE gets them |

  A theme on a host without code is a problem that says to put its folder in `themes/`, with the `git clone` command that does.
- **A name the list doesn't have** is [an instruction](#a-frontends-theme), with a note that the list hasn't got it: the name may be wrong, or the theme one that goes in `themes/`. Where
  the config has the theme's title, such as `Art Book Next`, the note gives its name. The list is asked once in a run, and again in the next.
- **A list or a theme that can't be downloaded** is a problem with the host's answer, such as `HTTP 404`, and none of the theme's keys is listed. The problem for a theme also says where in ES-DE to get it. It is tried once in a run, for all its devices, and again in the next. The file's other keys are written all the same.
- **Nothing half there:** the archive and its files are in a folder of this run's own, `var/cache/themes/<app>.part-…/`, until the theme is whole, and get their place by one rename. That folder is
  removed however the download ends. One that a killed run left is removed by the first download a day later. Of two runs that download the same theme at once, the first to end keeps its copy, and both
  go on with that one. Two files whose names differ only by case are one on a Mac's disk, as they are on a handheld's storage.
- **What is refused:** an archive that is cut short or can't be unpacked, one with anything beside its one folder, one with a path that leads out of it or holds a `:` or a `\`, one that holds a link, and a
  theme with no `capabilities.xml` at its top. So is a name in the list that is no folder's. Each is a problem. A theme in `var/cache/themes/` that has lost its `capabilities.xml`, or has one that reap can't read, is one too, which says to remove the folder.
- **Not downloaded in vain:** with a folder of the theme's name in the way on the device, or the theme in the folder you are still to pick for ES-DE, nothing is downloaded.

### RetroArch's per-core and per-system files

RetroArch layers its overrides over `retroarch.cfg`: a core's file, `<library_name>/<library_name>.cfg` in its
config folder, then a content folder's, `<library_name>/<content folder>.cfg`, then a game's,
`<library_name>/<game>.cfg`, each read over the one before ([scanning.md](scanning.md#places)). reap writes the
first two, for each core of the enabled systems RetroArch runs. It does this for any app with a layered (`stack`)
place of scope `core` that takes its keys from a file the mapping writes, and the systems' files where the app
also has one of scope `content_folder`, as RetroArch's overrides are.

- **The core's folder** is named by its `library_name`, from the core's stored facts
  ([scanning.md](scanning.md#cores)). A core with none, whose settings or whose systems' settings the config sets,
  gets a note, `retroarch: no facts for core <core>; its settings aren't written`; with none set, there's no note.
  RetroArch reads its overrides there (check 17 in [devices.md](devices.md#results)).
- **The core's file** holds `cores.<core>.settings` ([settings.md](settings.md#overrides-for-one-app-core-or-system)):
  each key reap writes in `retroarch.cfg` for a setting or a bind (a folder's key isn't one), with the core's
  value. reap manages the file when any value it wants there differs from the one in `retroarch.cfg`, or when the file is
  there already. A key the file doesn't hold compares as `retroarch.cfg`'s wanted value, so only a key whose value for
  the core differs is added; a key it holds is rewritten to the core's value, so one left from an override you've
  since removed goes back to RetroArch's. So `cores.snes9x.settings.controls.layout: nintendo` writes the four face
  binds swapped into `Snes9x/Snes9x.cfg`, and removing the line swaps them back on the next run. reap never removes
  the file or a key.
- **A system's file** holds `systems.<system>.settings`, and any value a rule works out for the system
  ([settings.md](settings.md#values-reap-works-out)), for each enabled system on that core, named by the
  system's folder in the folder table (`{content_folder}`). It's managed the same way, when a value wanted there differs
  from the core's or the file is there, and a key it doesn't hold compares as the core's wanted value. Two
  systems on one core get a file each (`Gambatte/gb.cfg`, `Gambatte/gbc.cfg`), and the core gets none unless one of its
  values differs or its file is there. A system the table has no folder for gets the note `retroarch: no
  folder known for <system>; reap-scan folders import`. RetroArch picks this file by the folder the game itself
  is in, so a game in a subfolder of the system's folder, such as a multi-disc game kept in a folder of its own,
  doesn't take the system's settings.
- **A system whose folder has its core's name but for case** has no file of its own: Pokémon Mini's folder is `pokemini`
  and its core's `library_name` is `PokeMini`, so on storage that ignores case the two files are one. reap writes the core's,
  `PokeMini/PokeMini.cfg`, with the system's values, whether or not the storage ignores case.
- **A system reap knows no frame size for** on the core you chose: `retroarch (systems.<system>) <setting>: the size <core>
  draws <system> at isn't known`, and whole-number scaling is false there. At a share of 0, which needs no size, it's true, with no note.
- **A system whose frame size an option has changed** ([settings.md](settings.md#values-reap-works-out)) is treated the same, and the note names each such
  option with its value: `retroarch (systems.sega_game_gear) display.integer_scale: the size genesis_plus_gx draws sega_game_gear at isn't known with
  genesis_plus_gx_overscan at 'full'`. Where reap can't read the options file that would say, the note ends `isn't known: reap can't read <file>`; the plan
  fails for it only where your config names an option of that core, or named one that is still on record. reap reads these files for a core whose size goes by an option, whether or not your config names one.
- **A value one of these files can't take,** such as a hotkey on a button that sends only an axis on this model,
  gets the note the app's own value would, named by its level: `retroarch (cores.snes9x) hotkeys.menu: …`, or
  `retroarch (systems.nintendo_snes) …`. A note the level below gives already isn't repeated.
- **Switched off:** RetroArch reads its overrides only while `auto_overrides_enable` is on. While it's off, reap
  writes none of these files, and `plan` notes `retroarch: auto_overrides_enable is false, so the settings for
  <cores and systems> won't take effect`, naming each core and system that wants a value it doesn't have without its
  file: one other than reap wants in the file below, or, where reap wants none there, than `retroarch.cfg` holds. With none,
  there's no note.
- **Where reap wants no value for a key in the file below,** as with a setting nobody set there or one a rule can't work out, a
  key the file doesn't hold compares as what the file below holds now, or as RetroArch's default where that doesn't hold it
  either. Whole-number scaling is such a key in `retroarch.cfg` and in a core's file, unless you set it to `false` there
  ([settings.md](settings.md#values-reap-works-out)). So where you turned it on in RetroArch's menu, each system it doesn't suit gets
  `false` in its own file, and where you didn't, only the systems it suits get a file.
- **The rest of the core's folder** is read, never changed. reap lists the folder once, and reads each other file
  in it of the core file's kind (`.cfg`): a content folder's or a game's override, which beats the core's file for
  the games it covers. One that sets a key reap manages for the core or one of its systems gets a note, `retroarch: <path> sets <key>
  for the games it covers; reap leaves it`, and one reap can't read or parse, `retroarch: can't read <path> to see
  what it sets: <why>`. A folder reap can't list gets `retroarch: can't list <folder>, so reap can't see the files
  in it: <why>`, and its files are then managed only where a value wanted there differs from the level below.
- **An app with no file per folder** can't take a system's settings: `<app>: has no file per folder, so
  systems.<system>.settings don't apply to it` ([A setting an app can't express](#a-setting-an-app-cant-express)).

### RetroArch's core options files

A core's own options ([settings.md](settings.md#a-cores-options)), those you name and the one a setting reaches
([settings.md](settings.md#a-setting-that-reaches-a-cores-option)), are kept apart from RetroArch's settings, in the stored scan's
places whose `keys_from` is `cores` ([scanning.md](scanning.md#places)). RetroArch reads one of them, the first it finds: the
game's, the content folder's, then the core's, in the core's folder of its config folder. Nothing stacks: an option the file it reads
doesn't hold takes the core's default. So each file reap writes carries everything wanted at its level and below:

| file | holds | made when |
|---|---|---|
| a core's, `<library_name>/<library_name>.opt` | the options in effect for the core | a wanted value isn't what RetroArch would start the core at: the value in its one file for every core, `retroarch-core-options.cfg`, where that has one, else the core's default |
| a system's, `<library_name>/<folder>.opt` | the options in effect for the system, its core's among them | a value set for the system itself isn't what the core's file gives it |

- **Only the options in effect are changed; every other line stays.** After a game RetroArch has rewritten the file with every option
  the core has, and the ones your config doesn't name stay as they are. An option the file doesn't hold compares as the core's
  default, so one wanted at its default isn't added.
- **A system gets no file while it wants what its core wants.** A file it has already is managed, since RetroArch reads it in place of
  the core's.
- **A new system's file starts as its core's file on the device,** line for line, with the system's values laid over, as RetroArch's own
  "Save content directory options" makes one. Without that, every option you had changed for the core in RetroArch's menu would go
  back to its default for that system. From then on it's on its own: an option you change while playing another system on the core
  goes into the core's file and no longer reaches this one. `cores.<core>.options` in your config still reaches both.
- **A new core's file starts from RetroArch's one file for every core,** where the device has one: the lines there of the options the core has
  by its stored facts.
- **`plan`** lists each option as any other key, with `(new)` after the name of a file `apply` makes. A new file's first line
  says what it starts as, and for a system's, which games it covers: RetroArch picks the file by the folder the game itself is in, so a
  game in a subfolder takes the core's file. That is the usual case for the Famicom Disk System, whose games copy-library puts in
  category folders.

  ```
  set              retroarch      Gambatte/Gambatte.opt (new) gambatte_gb_colorization       (absent) -> 'internal'
  set              retroarch      Genesis Plus GX/gamegear.opt (new) genesis_plus_gx_lcd_filter     'disabled' -> 'enabled'   (starts as Genesis Plus GX.opt; for the games directly in ROMs/gamegear)
  set              retroarch      Virtual Jaguar/Virtual Jaguar.opt (new) virtualjaguar_internal_resolution (absent) -> '2x'   (5 reaches 0.95 of 1080 lines; ceiling 2)
  record           retroarch      Snes9x/Snes9x.opt: 2 options are as wanted already; reap records them
  record           retroarch      Handy/Handy.opt isn't needed: 1 option is as wanted without it; reap records it
  ```
- **A system whose folder has its core's name but for case** has one file, the core's, with the system's values, as for its override: Pokémon
  Mini.
- **An option whose choices the core makes when it runs** is written as you typed it, and the `plan` that writes it notes `retroarch: <file> <option>:
  reap can't check this value; the core makes its list when it runs`.
- **The rest of the core's folder,** a game's options file or a folder's that isn't an enabled system's, is never changed. Where reap wants
  an option of the core at a value you typed, or at another than its default, each gets the note `retroarch: <path> is the options file for the games it covers; reap leaves it`, and more than three get one
  note that counts them.
- **With `game_specific_options` false** RetroArch reads no folder's file. reap writes none and changes none, and one note names the systems that want
  a value their core's file doesn't give.
- **With `global_core_options` true** RetroArch keeps every core's options in its one file, and still reads a folder's or a game's file that is there. reap writes none of them, and one note
  names the cores and systems whose options that leaves out, but for a value nobody typed that is the option's default. Both switches are judged as this run leaves them, one you set under
  `apps.retroarch.raw` included.
- **A file made in RetroArch's own folder under `Android/data`,** where its config folder is without storage access, is one RetroArch can't save over
  ([The file route](#the-file-route), step 4), so the `plan` that makes it notes that an option changed in the menu won't last there.
- **An unused option of yours,** one the system's core hasn't got, or on a system outside RetroArch, gets a note
  ([settings.md](settings.md#a-cores-options)).

**When the device and the config disagree.** You try values in RetroArch's menu while a game runs, and RetroArch saves them when the core
closes. So an option is not put back like other keys. For each file and option reap records the value it last wrote there, or found there as
wanted ([What reap records](#what-reap-records)), and goes by that.

A value you **typed for that file**: one of yours in `cores.<core>.options`, in the core's file, or in `systems.<system>.options`, in the
system's. In a system's file reap made, one of yours for its core counts too. A number you gave a setting that reaches the option is typed in the same way: for
the system under `systems.<system>.settings`, else for the core.

| the file holds | reap |
|---|---|
| the wanted value | changes nothing, and records it |
| anything else, with no record of this option here | writes the wanted one |
| anything else, and your config's value isn't the one on record: you changed the config | writes the new one |
| anything else, and your config's value is the one on record | leaves it, with a note on every run |

A value **nobody typed for that file**: one a rule worked out, a built-in one, or a core's option in a system's file that was there before reap.

| the file holds | reap |
|---|---|
| the wanted value | changes nothing, and records it |
| the option's default or no line for it, with no record | writes the wanted one |
| the value on record, and the wanted one is another now | writes it |
| anything else | leaves it, with a note on every run |

Such a value for a system with no file of its own goes by its core's file and what is on record for that, so it makes no file over a value chosen there.

The notes say what differs:

```
retroarch: Gambatte/Gambatte.opt gambatte_gb_internal_palette was changed on the device ('GB - Light'; your config gives 'GB - Pocket'); reap leaves it
retroarch: Genesis Plus GX/gamegear.opt genesis_plus_gx_lcd_filter is 'enabled' on the device (cores.genesis_plus_gx.options gives 'disabled'); reap leaves it
retroarch: Mupen64Plus-Next/Mupen64Plus-Next.opt mupen64plus-43screensize is '960x720' on the device (reap works out '1280x960'); reap leaves it
retroarch: Gambatte/Gambatte.opt gambatte_gb_internal_palette is back at its default ('GB - DMG'; your config gives 'GB - Pocket'): set on the device, or the installed core doesn't take 'GB - Pocket'; reap leaves it
```

- **To keep what you set on the device,** write it in the config, and the note goes. To have reap write a value over yours that you didn't type for
  that file, name the option there.
- **The third note** is also how a run shows a core that has dropped a choice: RetroArch puts the option back at its default when the core closes.
- **A `record` line** lists the options that are as wanted and aren't on record yet; `apply` records them. Without the record, reap would
  write its value over the next one you choose on the device. A value nobody typed that is the option's default needs no record: reap does the same with one
  and without.
- **The record says which values nobody typed,** so that one you name later is new: reap then writes it once over what the device has.
- **An option left in the core's file is left for its systems too:** a new system's file starts with the value the device has. So is a value of yours
  for a system with no file of its own: once it's on record and the core's file gives another value, chosen on the device, reap leaves it and says so. Where
  your config is what changed the core's value, the system gets its file. The note names the core's file and what gives the value, such as
  `systems.sega_game_gear.options`.
- **A file that isn't there holds nothing of yours,** so one you remove is made again when a value wanted there needs it. So is a system's, where the file
  that gave it its value was its core's.
- **`apply` holds an options file to the plan by option.** It writes an option only where `plan` listed it and the device still has the value `plan` read,
  or the wanted one by now. The file's other options are written all the same, and what is held back doesn't go on record, so the next `plan` lists it or notes it as
  it then is:
  - one that comes up in between fails with `<file> <option>: not in the plan; run plan again`;
  - one `plan` listed that has another value by then fails with `<file> <option> wasn't written: changed on the device since the plan; run plan again`, whether
    reap would now write over it or leave it;
  - a system's new file is compared by the file it starts as, and isn't made where every value set for the system itself is held back.

  The file is read once more with RetroArch closed. Where an option to write has changed even then, nothing of the file is written: `<file>: <option> changed on the
  device since it was read; run plan again`. Nor is a system's new file made where the core's file it starts as is gone by then. Where a listed file is no longer one reap writes, such as after one of the two switches changed, it fails as one: `<file>
  wasn't written: what is on the device changed since the plan; run plan again`.

### RetroArch's shader presets

A look ([settings.md](settings.md#shaders)) reaches an app whose mapping has a `shader` block
([scanning.md](scanning.md#appyaml-the-mapping)), which is RetroArch. The block names the switch that turns the app's
shaders on, `video_shader_enable`, and where its shader pack is; the preset files are the stored scan's `shader_preset`
places ([scanning.md](scanning.md#places)).

**The levels.** RetroArch loads one preset, the first it finds: the game's, the content folder's, the core's, then
`global.slangp`, in its config folder. Nothing stacks, so a level's file carries the whole look and hides the one below. That
order is read from RetroArch's source, and a scan stops if a release changes it ([scanning.md](scanning.md#places)).
reap writes three of them:

| level | its look | its preset | the switch goes in |
|---|---|---|---|
| the app | `display.shader` under `apps.<app>.settings`, else `settings:` | `global.slangp` | `retroarch.cfg` |
| a core of an enabled system | the same with `cores.<core>.settings` first | `<library_name>/<library_name>.slangp` | the core's override |
| an enabled system | the same with `systems.<system>.settings` first | `<library_name>/<folder>.slangp` | the system's override |

A level's look is the value in effect there, yours before a built-in one
([settings.md](settings.md#overrides-for-one-app-core-or-system)), so a level inherits the look of the level below.
A system whose folder has its core's name but for case has no level of its own, as for its override: the core's
preset is that system's.

**Whether a level's preset can load.** The stored scan gives a preset place its conditions: `video_shader_enable` is
true, `auto_shaders_enable` is true, and `video_driver` is `vulkan`, since the pack's presets are Slang ones. An
override can set any of the three for one core or one folder, so each is judged by the value in effect at the level: what
reap wants in that level's file, else what that level's override holds on the device, then the core's, then
`retroarch.cfg`, then the key's stored default.

| the level's look | the conditions | reap |
|---|---|---|
| a name | all hold, the switch counted as true | decides the preset (below) and sets the switch to true in the level's file. Where the preset is a problem line, since the look doesn't load as it stands or the file there can't be read, it leaves the switch alone too |
| a built-in name | all hold, and a shader of yours covers the level | writes neither, with a note (below) |
| a name | one doesn't | writes neither, with one note for the app |
| `none` | either | sets the switch to false in the level's file. It never writes or removes a preset |
| no look at any level | either | touches nothing there: the switch and any preset stay as they are |

- **The switch is a key like any other** in the level's file ([RetroArch's per-core and per-system
  files](#retroarchs-per-core-and-per-system-files)): added where it differs from what applies without it, rewritten
  wherever the file already holds it. Where the level below has no look, what applies without it is what the device
  holds there. So `none` for one system switches it off on a device where you turned shaders on for everything.
- **While `auto_overrides_enable` is off,** a core's and a system's switch can't be written, so nor is their preset;
  that section's note names the cores and systems whose look your config set.
- **Where a name can't load,** the note depends on the key:
  - one a setting writes: `retroarch: a shader needs video_driver vulkan and it is gl here, so none is written;
    apps.retroarch.settings.display.backend: vulkan turns them on`. It prints once, for a built-in look too, since
    otherwise a device would get no shader and no word why. Where the app's own setting isn't what keeps a look out,
    as with a driver set for one core, or where only some levels are kept out, it names them and gives no advice: `… and
    it is gl for nintendo_64, so none is written for it`;
  - one no setting writes: `retroarch: auto_shaders_enable is false, so the shaders for nintendo_snes won't take effect`,
    naming only the levels whose look your config set.

**The preset at a level whose look can load.** For a look of one pack preset, the file reap writes is the form
RetroArch itself saves: a `#reference` to the pack's preset by its absolute path, then a line for each of the look's
numbers that isn't what the preset gives alone, sorted by id.

```
#reference "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/crt/crt-gdv-mini-ultra-trinitron.slangp"
sat = "1.000000"
warpY = "0.000000"
```

For a look of several presets, a `#reference` can't say it: RetroArch takes its passes from the first reference alone.
So the file lists every pass. `game-boy-color` with `brighten_lcd: 5.0`:

```
shaders = "3"
shader0 = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/pixel-art-scaling/shaders/pixel_aa/to_lin.slang"
filter_linear0 = "false"
float_framebuffer0 = "true"
scale_type0 = "source"
shader1 = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/pixel-art-scaling/shaders/pixel_aa/pixel_aa.slang"
filter_linear1 = "true"
scale_type1 = "viewport"
shader2 = "/data/user/0/com.retroarch.aarch64/shaders/shaders_slang/handheld/shaders/lcd3x.slang"
filter_linear2 = "false"
scale_type2 = "viewport"
brighten_lcd = "5.000000"
```

- **Each preset is resolved to its passes, and the passes are numbered through,** each with the lines its own preset
  gave it and its file's absolute path in the pack. A pass that was its preset's last runs, once another preset follows it, as
  under RetroArch's Append: with no scale line, at the size it is given; with one, at the size that says. `pixel_aa`'s says
  `viewport`, so `lcd3x` behind it is given a picture as large as the screen's.
- **A texture comes with its file's absolute path and its filter, wrap and mipmap lines;** of two with one id, the
  first, which validation has held to be the same.
- **A parameter's value is the one RetroArch's Append leaves:** the last preset's that declares the id, which is that
  preset's own line or else its shader's default; then the look's own number. A line is written only where the value
  isn't the shader's default, sorted by id.
- **Two things differ from what Append then Save would write, on purpose.** A texture keeps its lines, which Append
  drops; and there is no `feedback_pass`, which only RetroArch's OpenGL drivers read.
- **A list RetroArch wouldn't load whole is never written:** your looks are refused as the config loads
  ([configuration.md](configuration.md#validation)), and `plan` walks each look it writes, so a built-in one the shader
  facts no longer agree with is a problem line, `retroarch: shaders.<name> doesn't load as it stands: <why>`.

A preset isn't a file of independent keys: a line left over from another look changes this one. So reap writes the
whole file, never a line of it, and when it writes is the rule:

| the file | reap |
|---|---|
| isn't there, and the look isn't the level below's | creates it |
| isn't there, and the look is the level below's | nothing: the file below serves |
| loads what the config's look loads | nothing to write. Where it isn't on record as written, `plan` lists it, `record … is your config's look already; reap takes it as its own`, and `apply` records it, so it is reap's from then on |
| is the start of a preset reap was writing when the write failed, as on a full card, or nothing at all | writes it again |
| is the text reap last wrote there, or loads what that text loads, and not what the config's look loads | rewrites it, so a number you change in `shaders:` reaches the device, and a system's file from before follows a look you moved to its core |
| anything else: changed in RetroArch's menu, or there before reap wrote one | leaves it, with a note on every run |

- **"The level below has the look"** only where that level's own preset can load: with the app's look on a device
  whose driver is `gl` and one core on Vulkan, the core's file is written.
- **Compared by what RetroArch would load,** never by the text: the pack preset a `#reference` leads to, or the passes
  a full preset lists, each line a pass doesn't have as RetroArch's default for it; the textures; and every parameter
  the passes declare, as a number, one the file doesn't set at the value loading gives it. So `sat = "1.0"` and
  `sat = "1.000000"` are the same, and so is a full preset RetroArch saved with relative paths and every line spelt out.
  A look's own number counts as the six places the file keeps of it. Saved from RetroArch's menu over a look of
  several presets, the file is such a full preset: with nothing changed it is still the config's look, and with a
  number changed it is left, with that number in the note. That holds where RetroArch wrote each texture's path
  absolute or relative; one it abbreviated with `:` or `~` makes the file one reap can't follow (below).
- **A file reap can't follow is left,** unless it is byte for byte what reap last wrote there, which is reap's to
  rewrite whatever the pack has become: more than one `#reference`; a path outside the pack's folder, or one RetroArch
  abbreviates with `:` or `~`; a preset the pack doesn't have, or that reap can't use; a line RetroArch's own parser
  would refuse. The note says which.
- **The note for a preset reap leaves** says what differs: `retroarch: Snes9x/snes.slangp was changed on the device (sat
  0.95; your config gives 1); reap leaves it`. Several numbers are listed, three at most: `(sat 0.95, warpY 0.02; your
  config gives sat 1, warpY 0)`. Another preset: `(it loads crt/crt-royale; your config gives crt)`, or, for a file
  that lists other passes, `(it loads passes of its own; your config gives crt)`. A path reap never
  wrote starts `isn't one reap wrote`. To hand it back to reap, write those numbers under `shaders:`, or remove the
  preset in RetroArch (Shaders > Remove).
- **Other presets in the core's folder** are read by name only, never changed: one for a game, or for a folder that
  isn't an enabled system's, beats the level's for the games it covers. Where a level of that core has a look that
  loads: `retroarch: <path> is the shader for the games it covers; reap leaves it`.
- **A built-in look isn't written where a shader of yours covers the system.** That is where the first preset RetroArch finds
  for it, its core's before `global.slangp`, isn't one of reap's, and the switch is on there on the device. Neither the preset
  nor the switch is written, with a note on every run: `retroarch: your own shader global.slangp (handheld/lcd-grid-v2) stays
  for nintendo_nes and nintendo_snes; the built-in look isn't written there. To get it, set display.shader there in your
  config, or remove yours in the app`. A preset cut off part way counts as yours unless reap has it on record. The brackets hold what it loads, and are left out
  where reap can't follow or read it. A look your config sets is written all the same: its system's preset comes first, and
  your file stays as it is. A system that has its look from reap already keeps that when you save a shader for more than it.
- **A game in a subfolder of the system's folder** takes neither the system's override nor its preset.
- **The N64 and Saturn cores draw with OpenGL ES themselves.** RetroArch runs them under Vulkan
  on the Snapdragon 865 ([devices.md](devices.md#results), check 52); whether a Slang look shows for them hasn't been looked at.

**What `plan` lists.** A preset's lines are `set` lines, named by the last two parts of the path, or `global.slangp`:

```
  set              retroarch      Snes9x/snes.cfg          video_shader_enable            (absent) -> 'true'
  set              retroarch      Snes9x/snes.slangp       shader                         (absent) -> 'crt'   (sat 1, warpY 0)
  set              retroarch      Snes9x/snes.slangp       sat                            '1' -> '0.95'
  set              retroarch      Snes9x/snes.slangp       shader                         'handheld/lcd-grid-v2' -> 'crt'   (sat 1, warpY 0)
  record           retroarch      Snes9x/snes.slangp is your config's look already; reap takes it as its own
```

A new file is one `shader` line, the look's own numbers after its name. A file reap rewrites lists each number that
differs, or, where it loads another preset now, one `shader` line from that preset to the look. A `record` line
changes nothing on the device: `apply` notes in `state.json` that the preset is reap's.

**The pack on the device.** RetroArch unpacks the shaders in its APK into its own private folder on its first start:
`shaders/shaders_slang` under the package's `dataDir`, which `dumpsys package` prints. adb can name that folder and
can't list it, so reap goes by RetroArch's own record: `bundle_assets_extract_last_version` in `retroarch.cfg` is the
versionCode of the build whose bundle it last finished unpacking. On a `plan` that creates or rewrites a preset:

| the record | `plan` notes |
|---|---|
| the installed versionCode, which is the shader facts' | `retroarch: its shaders are in its own storage, where reap can't look; its record says it unpacked build <n>'s` |
| the installed versionCode, which isn't the shader facts' | `retroarch: build <n> is installed and reap's shader facts describe <m>; written anyway` |
| anything else: RetroArch was stopped while it unpacked, or hasn't started since an update, this run's among them | `retroarch: it hasn't unpacked its shaders yet; apply opens it once and waits` |

- **In the last case `apply` opens RetroArch,** reads `retroarch.cfg` once a second until the record is the build's, for
  up to 180 seconds, and closes it. RetroArch saves its config as the unpacking ends. If the record still isn't the
  build's, the presets are held, since they would name files that aren't there: one pending outcome says to open
  RetroArch and leave it until it has finished, and the app's other files are written as usual. Where the device reports that
  opening it failed, `apply` closes it all the same, since it may be open, and the presets are held with that failure.
- **The record means the unpacking ran to its end,** not that every file landed: RetroArch sets it after an error too.
- **RetroArch's own shader updater replaces the pack in place,** and nothing tells reap.
- **Where reap can't say where the pack is,** it's RetroArch's problem line, and no preset is written and no switch set
  for a look: no `dataDir` in `dumpsys package`; a `bundle_assets_dst_path` in `retroarch.cfg` that isn't the `dataDir`;
  no shader facts.

That a preset written this way loads, and that the switch works from a folder's override, was seen on the RP5 (checks 55 and 56 in
[devices.md](devices.md#results)).

## Moving files when a folder changes

Pointing an app at a new folder doesn't move what's in the old one: the saves, save states or data stay where
they were, and the app stops seeing them. This applies to any folder setting, a `folders.*` value or an
app's `data_folder`, whose place moves by a key or a pick ([Moving a place to your
folder](#moving-a-place-to-your-folder)), when the folder the app uses now is there and holds anything. A
key's move counts only when the key is written in this run. A ROM folder's items
are never moved ([The ROM folder an app is asked for](#the-rom-folder-an-app-is-asked-for)), so its warning is the
same with `--move-files` or without:

```
  warning          esde           2 items in /storage/emulated/0/ROMs won't be seen after the change; reap never moves ROMs
```

ES-DE's artwork isn't moved either, when `library.artwork` has ES-DE pointed at another storage
([library.md](library.md#where-the-artwork-goes)).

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
  another of your folders (a `folders.*` value or an app's `data_folder`), another place of any app in this
  run, one that isn't inside the moving place (ES-DE's `es_settings.xml` is inside its data folder) and isn't
  moving to the same folder, or a folder you picked in an app. Then reap can't tell the moving place's items
  from the rest: PPSSPP's data folder picked as `Emulation` holds `Emulation/roms`, and two keys at one folder
  share it when only one moves. A volume's root is one case: it holds everything on the volume, and is never
  listed. In place of the warning or the move, `plan` notes `<app>'s <place> folder, <old>, also holds <what>:
  reap doesn't count or move what's in it` (`is a volume's root`, for a root). The change is still made.
  - **What is in the folder the place moves to** doesn't count when that folder is inside the old one: it stays where
    it is. On a move up into a parent folder, from `Saves/retro` to `Saves`, everything in the old one counts.
  - **A place whose folder is `none` counts too.** With `folders.saves: none`, a folder that holds RetroArch's saves and its
    states isn't emptied when the states move: the note says it `also holds retroarch's saves`.
  - **The picks reap sees** are those Android's grant table holds for an app in this run whose stored scan keeps
    a pick there (`kept: grant`), whatever the folder is for: `also holds <folder>, picked in <app>`, or, for the old
    folder itself, `is also picked in <app>`. It sees none of an app set by hand, of one that isn't in your config,
    or of one that keeps its picks in a key (Dolphin's game folders).
  - **A pick of the old folder itself doesn't keep it** in an app with a place in the new folder or moving to it, as
    the moving app has: melonDS with RetroArch's saves folder picked for its own saves, or with that grant still
    there after you picked the new one. The folder is emptied whatever you picked it for, since reap can't tell: a DS
    set kept right in RetroArch's saves folder, and picked there, goes along.
  - **A folder is the same by any of its names:** `/sdcard` is `/storage/emulated/0`, a slash at the end or a second
    one in a row counts for nothing, and nor does case, as on Android's shared storage.
- **Nothing is moved out of a ROM folder reap knows,** nor is a folder that holds one: an app may keep its saves
  beside the games, in `ROMs/snes`, and reap can't tell the two apart. The ROM folders it knows are:
  - each app's `folders.roms`, unless it's `none`, with everything in it (with a volume's root as `folders.roms`,
    everything on the volume);
  - the folder a frontend's `roms` place is in now, such as the one ES-DE still has picked after `folders.roms`
    changed, or has with `folders.roms: none`;
  - any folder named as a system's is in the folder table, such as `snes` (not `SNES`: case counts for the name): it
    may be one from before `folders.roms` or `device.storage` changed.

  In place of the warning or the move, `plan` notes `<app>'s <place> folder, <old>, is in the ROM folder <folder>:
  reap doesn't count or move what's in it` (`holds the ROM folder <folder>`, for one around it; `has the name of a
  system's ROM folder`, for the last). The change is still made. A former ROM folder under any other name, which no
  frontend in the run still has, isn't one reap knows.
- **With `folders.roms: none`, files leave only a folder the app uses by default.** reap isn't told where your games are then,
  and any other folder may hold them: RetroArch's saves can be in `ROMs` itself.
  - By default an app uses the place's `at`, such as `RetroArch/saves`, whether or not its key or a pick names that folder, and
    its own storage, `Android/data/<package>` on the primary volume, where PPSSPP keeps its data when you skip its folder pick.
  - In place of the warning or the move, `plan` notes `<app>'s <place> folder, <old>, may hold your games too, since
    folders.roms is none: reap doesn't count or move what's in it`. The change is still made. A folder that one of the two rules
    above covers gets that rule's note.
  - What counts is the `folders.roms` of the app whose files would move, set for that app or for all. An app with a folder of its
    own there keeps to the two rules above, whatever the others have.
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
- **Before you pick.** Once a pick's items have moved, the folder you're to pick holds the place's marker, and the app
  still looks elsewhere. The same goes for a folder of yours that had the files already, such as PPSSPP's after a reinstall,
  or on a card from another handheld. From the run after the one that first lists the pick, reap reads and writes none of the
  place's files until you've made it. `plan` goes on listing the pick, and notes `<app>: <place>'s files are in <new>; pick it
  in the app before its settings can be written`.

## System files

System files are the BIOS, firmware and disk images an emulator needs. You supply them, in `folders.system_files`: a
folder for each system, named by its id ([settings.md](settings.md#folders)). For each enabled system, reap lists what you
put there, and an app's mapping says whose files each of its system-files places takes, and what a system can't do
without ([scanning.md](scanning.md#appyaml-the-mapping)). Hidden files, and those in a hidden folder, are passed over.

When `apply` is to copy your system files from your library first, `plan` counts those as there, by the name and size your copy tool gives
for each. Everything below then goes by your folder as it will be ([library.md](library.md#the-system-files)).

- **A system that needs a file and has none** gets a warning, `<system> may not work without <file>: none in <folders>`,
  naming the files that would do, with their size where the emulator takes only that. It's not a change or a failure: reap
  has nothing to do until you supply the file. "May", because some sets of games carry the file themselves.
  - A file of yours with a name and a size that would do, in a deeper folder than the app looks in, is named at the warning's
    end: `; <yours>/SCPH-90001/SCPH-90001.bin would do as <yours>/SCPH-90001.bin`. Up to three are, by path. Where the app looks
    for the file in a folder (ColecoVision's `Machines`), one of its files stands for the whole of a folder that is too deep:
    `; <yours>/blueMSX/Machines/<path> would do as <yours>/Machines/<path>`. A file that has a note of its own on this, where
    reap knows which files the app looks for (below), isn't named here too.
- **An app whose folder reap can write** gets them copied: RetroArch, into the folder `system_directory` names; Dolphin and
  Flycast, into their own.
  - Each file keeps its path under your folder for the system, inside the folder its core looks in where that has one of
    its own (`into`: `fbneo`, `neocd`), which `plan` and `apply` then name: `1 file <yours> -> <storage>/RetroArch/system/fbneo`.
    Yours may have that folder in it already: `fbneo/neogeo.zip` and `neogeo.zip` go to the same place. A core of RetroArch's,
    or a system on one, that the mapping has no entry for gets its files too.
  - Where the app's stored scan lists the files it looks for in a folder ([`holds`](scanning.md#places)), only those are copied,
    and any its mapping says the system needs: Dolphin and Flycast keep their saves in the same folders. The rest of yours is
    never compared with what's there. One note for each of your folders counts it: `2 files in <folder> not copied: dolphin looks
    only for IPL.bin there`, or, where the app looks for more than three names, `<app> doesn't look for them there`.
    A file with a name the app looks for, and of a size it takes, that is only in a deeper folder of yours is said by itself:
    `<yours> not copied: dolphin looks for IPL.bin only at the top of <folder>; move it there`. It counts with the rest when a
    good one of that name is at the top of your folder for this system or another, or in the app's folder. More than three of
    them share a note, which names one.
  - A file its core looks for only beside the games isn't copied (`only_beside_rom`: MAME 2003-Plus's ROM sets, a BIOS's among
    them). Until it's in one of the system's ROM folders, a note says so: `1 file in <folder> not copied: <system> looks for it
    only beside its games; put it in <ROM folder>`. With `folders.roms: none`, reap knows none of those folders: the note
    stays, and ends at `only beside its games`.
  - A file already there is never written over. `plan` compares it with yours, byte by byte on the device, and notes one
    that isn't the same: `<file> isn't the same file as <yours>; reap leaves it. Delete it to have yours copied`.
  - When two of your files go to one place, two systems' or one's own, the first is the one copied: by the systems' order, then
    by name. A second that isn't the same as what's there, or as the first while nothing is, gets a note on every run:
    `<yours> isn't copied: <the first> goes to the same place, and comes first`.
  - One of yours that is still to come from your library can't be compared, unless its size already says it is another file. `plan` notes
    how many: `<n> files in <yours> can't be compared yet with those of the same size that have their places in <folder>`.
  - Up to three such files of one of your folders get a note each. More share one, which names one of them.
  - Files and folders are matched without case, as Android's shared storage does (check 46 in
    [devices.md](devices.md#results)), and a file the app looks for is copied under the name the app writes.
  - A file of a size that no enabled system of the app takes isn't copied, with a warning: `<file> is 8208 bytes, not 8 KiB: not
    copied`. It would never work, and it would keep a good one out. Nor is an empty file: `<file> is empty: not copied`. One whose
    name the app doesn't look for is only counted, with the rest above. An empty file in the app's folder meets no need either.
  - `apply` copies each file beside its place, as `<file>.reap-tmp`, and looks at the copy's size. Only a copy of the right size
    gets the file's name, and only while nothing else has it; any other is removed and that file fails: `<file> not copied to
    <folder>: it came out as 12 bytes, not 9`, or `already there`. The system's other files go on. When the device refuses a
    command, that system's copying stops there, with how many files it got to, and the next system's goes on. A file the plan
    listed that can't be copied any more, since a card was taken out, a file has got there since, or your library didn't bring it, say, fails
    with `run plan again`.
  - When `system_directory` names `folders.system_files` itself or a folder in it, that is where the cores look, so your files
    are copied there. When it is your own folder for one system, the other systems' files are, and nothing is copied into it
    from itself. A core with a folder of its own then gets a note to move the files there, unless what the system needs is at
    the top of yours: FinalBurn Neo looks for `neogeo.zip` there too.
  - Nothing is copied, and a note says so, while reap can't tell where the app's folder is: the file whose key names it can't be
    read, say.
  - A need is met by a file that is there already, one to be copied, or, where the emulator looks beside the games
    (`beside_rom`), one in the system's ROM folder or at the top of any folder you picked in the app: Flycast looks in each game
    and BIOS folder you add. With `folders.roms: none`, reap looks only in those you picked. Such a file counts by its name
    alone, whatever its size, and only at the top of those folders. Where you picked any, the warning's list of folders ends
    with `a folder you picked in <app>`. When all that would meet the need is a file of yours that isn't copied, the warning
    says so: `<system> may not work without <file>: yours in <folder> isn't copied`. When that file is a bad one and a good one
    is in a deeper folder, it ends as the first warning above does: `; <yours>/fixed/disksys.rom would do as
    <yours>/disksys.rom`.
- **In an app's own storage** (`Android/data/<package>`, on any volume), only the app makes folders: it may not be able to write in one adb
  made, and Flycast keeps its saves in its BIOS folder. A file that would need a folder made is left out, with a note for each
  such folder: `1 file in <yours> not copied: it goes in <folder>, which isn't there, and only <app> makes folders in its own
  storage`. More than three such folders share one: `<n> files in <yours> not copied: they go in <n> folders that aren't there,
  <folder> for one, and only <app> makes folders in its own storage`. When the app's folder itself isn't there yet, the app's
  first run makes it, where that needs no taps ([Files that don't exist yet](#files-that-dont-exist-yet)) and the folder is
  where the app puts it by default, not one that a key names, which may be on a card that is out or in another app's storage.
  Otherwise, `plan` notes `<app>: its system files are copied once it has made <folder>; open <app> once and leave it, then run
  again`. While the folder isn't there, the outcome is pending, once for all the systems that wait for it: `open <app> once and
  leave it, then run again`.
- **An app that only takes them from inside the app** (`ask` in its mapping) gets an instruction, `pick <your folder>
  <where>`, once your folder holds, at its top, what the system needs and the app's folder doesn't have. reap sees the
  app's folder, so the instruction is listed on every run until all that's needed is in there, and not at all when it is
  already. Where reap can't tell which folder is the app's, or its mapping names no need, it's listed once. For a
  folder Android's picker refuses ([install.md](install.md#by-volume) lists which), `plan` notes why instead. An empty file of
  yours gets a warning, `<file> is empty`.
- **An app that takes a folder through Android's picker,** and has none until you pick one, gets the pick as an instruction,
  once your folder is complete: it holds, at its top, every file the app looks for there ([`holds`](scanning.md#places)), each
  by its exact name and of a size the app takes. melonDS starts DS games without a BIOS of yours, but not with its custom BIOS
  switched on and part of a set.
  - WatermelonDS and melonDS get one for the DS set in `nintendo_ds` and one for the DSi set in `nintendo_ds/dsi`, since the
    two share file names. The instruction says where in the app, what to turn on there (whether melonDS uses a BIOS of yours is
    a private setting reap can't read), and that a DSi console needs the DS set too.
  - Where some of the files are there, and not all as they must be, one warning says what's wrong, and there is no pick:
    `<yours> isn't complete: bios7.bin is 64 KiB, not 16 KiB, bios9.bin isn't there and firmware.bin is empty`. Case counts
    here, since the app looks in the folder by exact name: `BIOS7.BIN isn't named bios7.bin`.
  - Where the system's other set has a folder of its own in yours, the warning for a set that isn't complete, and the note that
    counts the files not used, end with it: `; the other set goes in <yours>/dsi`.
  - A pick reap can see is done isn't asked for: yours, or, for the DSi set, a folder of your own with a `nand.bin` in it. While
    yours is picked and isn't complete, even with none of the files in it, the warning is `<yours> is picked, but bios9.bin isn't
    there`. Nothing is said of yours while one of your own is picked. `nintendo_ds` is none of your own for the DSi set, whatever
    it holds. A DS set you picked elsewhere looks like any other folder, so yours stays listed: pick it, or take the files
    out of it.
  - A file the app doesn't look for gets the notes it gets where reap copies, with `not used`: `melonds: 2 files in <yours> not
    used: melonds looks only for bios7.bin, bios9.bin and firmware.bin there`, or `<file> not used: melonds looks for bios7.bin
    only at the top of <yours>; move it there`. What is in `dsi` isn't counted for `nintendo_ds`, nor is what is in a
    folder inside yours that you picked. An empty folder that isn't picked says nothing.
  - For a folder with files in it that the picker refuses, `plan` notes that alone.
- **A file of yours in none of the folders an app takes** gets a note, one for each system the app runs. Dolphin's files go in
  `USA`, `EUR` and `JAP` in `nintendo_gamecube`, one folder for each region, since every region's file is `IPL.bin`. One
  anywhere else in there: `dolphin: 1 file in <folder> not copied: dolphin takes only what is in USA, EUR and JAP there`. One in
  the folder of a system whose files the app doesn't take, as Dolphin takes no Wii ones: `dolphin takes none for nintendo_wii`.
  For an app whose folder you pick, or that asks for the files itself, the note says `not used`. An app whose mapping has no
  `system_files`, such as PPSSPP, doesn't get this note, nor does one set by hand, whose folder reap can't see.
- **Files of yours in no system's folder** get one note for the whole run, where an app in it takes system files: `<n> files in
  <folder> are in no system's folder: reap looks in one for each system, named by its id, such as <folder>/sega_cd`. The folder
  is `folders.system_files`, and the system is the first of those enabled, in reap's order.
  - It counts the files at the top of the folder, and those in a folder there that isn't named by a system's id, such as `gc`.
    The folder of a system you haven't enabled is a system's all the same.
  - It doesn't count the files in a folder there that is an app's, that you picked in one, or that is another of your folders.
    Where RetroArch's `system_directory` names `folders.system_files` itself, it leaves out those that reap copies there, and
    counts the rest.
  - A `folders.system_files` you set for one app has a note of its own.
- **An app set by hand** is told where your files are by its `folders.system_files` line ([Routes](#routes)). reap can't see
  its folder, so its warnings go by yours alone.
- **A place its mapping says nothing about** gets one note for the app: `<app> expects its system files in <folder>`, or `in
  a folder you pick in the app`.
- **A file is judged by its name and size,** never by a hash: an emulator takes more revisions of a BIOS than any list has,
  so a hash that isn't known says nothing. A file with the right name and size and the wrong contents isn't noticed.
- **A folder the device won't list,** yours or the app's, is a note, and what depends on it is left alone.
- **`--move-files` leaves them alone:** a folder that holds one of an app's system-files places isn't moved from, nor
  is one with a folder in it that reap sees you picked in an app, but for what [Moving files when a folder
  changes](#moving-files-when-a-folder-changes) lets through. Nothing in Android's grant table says what a picked folder is
  for, and a DS set looks like any other.

## When the app is another version than its mapping describes

When the app's version name doesn't start with the mapping's reviewed version (RetroArch 1.22.2
reports `1.22.2_GIT`, which starts with it), reap writes anyway, and `plan` names both versions:
`<app>: <version> isn't the version its mapping describes (<reviewed>); written anyway`. It may be newer or older. If that version has another
name for a key, the setting doesn't stick and the next `plan` isn't empty. The maintainers' next scan finds the rename ([scanning.md](scanning.md#the-app-scan)).

## A setting an app can't express

A setting with no line in an app's mapping is skipped for that app. Where the value in effect is one your config sets, at
any level, `plan` notes it, `<app> <setting>: no key for it`: something you asked for didn't reach the app. A built-in
default the app can't take is passed over in silence. Neither is a failure, so the run's exit code doesn't change.

`display.shader: none` is never noted: an app with no shader has none already. An app whose settings are all by hand
is never asked for a shader; a look of yours that reaches one gets the same note. A look you set for one system of an
app with no file per folder gets that app's note that a system's settings don't reach it ([RetroArch's per-core and
per-system files](#retroarchs-per-core-and-per-system-files)), and `none` there says nothing.

## Encoders and formats

- **Format handlers** read a file, change named keys, and write it back. Seven are built, for the files the shipped mappings
  write and the settings copies reap reads:
  - `retroarch_cfg`, RetroArch's cfg, its overrides and the cores' options files included;
  - `ini`, PPSSPP's `ppsspp.ini` and `controls.ini`, Dolphin's `Dolphin.ini`, `GFX.ini`, `GCPadNew.ini` and `Hotkeys.ini`, and Flycast's
    `emu.cfg`, and the format of Eden's and Azahar's files;
  - `es_settings_xml`, ES-DE's settings file, which has no root element and one element per key named after
    its type;
  - `es_gamelist_xml`, ES-DE's gamelist for one system, which holds one key reap reads,
    `alternativeEmulator/label`: the label in an `<alternativeEmulator>` element before the `<gameList>` root,
    where ES-DE writes it, or inside it, on one line or three ([scanning.md](scanning.md#places)). Every other
    line, each game's included, is kept unread. A label is rewritten where it is; a gamelist without one gets
    the element before its `<gameList>` line; an empty one becomes what ES-DE writes for a system with no
    games, less the `launchOnOtherScreen` ES-DE adds on its next save: the XML declaration, the element and an
    empty `<gameList />`. A gamelist with neither a label nor a `<gameList>`, which ES-DE refuses, fails when
    it's written;
  - `flycast_mapping`, Flycast's file for one pad, an INI file whose keys only count: `bind0 = 109,99:btn_menu:1`. reap
    reads it by action. A value goes to the section its form belongs to, `[digital]` for a keycode, `[analog]` for an
    axis, `[combo]` for a chord; it goes last there, since Flycast gives an input two binds want to the later one, and
    the section is numbered again from 0, since Flycast reads no further than a missing number. An action with no bind
    is unbound. A chord's inputs are pressed in order, unless you unticked that in Flycast. A file that isn't version 4 of the form is refused, and so is one edited by hand into something Flycast
    reads another way than reap does, such as a chord in `[digital]` or a comment after a section's name;
  - `shader_preset`, RetroArch's preset: `#reference` lines and `key = "value"` lines, read by the rules of RetroArch's
    own parser ([scanning.md](scanning.md#the-shader-pack)). It only reads: a preset is written whole
    ([RetroArch's shader presets](#retroarchs-shader-presets)), so changing one key is refused;
  - `json`, a settings copy ([Reading a setting back](#reading-a-setting-back)): an object, read by nested names. A value reads
    as text: `true` or `false`, a whole number without a point (`2.0` is `2`), and any other to six places at most. An
    object, a list or `null` is no one value. A file that isn't JSON, is nested too deeply to read, or whose top level isn't
    an object, is refused. It only reads, so changing a key is refused.

  Each of the first five keeps every other line, line ending and byte as it was; a repeated key reads as its last occurrence
  and is written at every occurrence. The other formats wait for the apps that need them: `xml` (Cemu),
  `yaml` (Vita3K, aPS3e and ARMSX3) and `toml` (Xendroid). `preferences` is never written: adb can't
  reach private storage.
- **Encoders** turn a value into the form one app writes. For example, a button can be written as the
  keycode the model sends, or as an app's own bind expression. Each mapping line names its encoder.
  The step treats every setting alike but for the few it has to name ([settings.md](settings.md#how-a-setting-is-defined)),
  which is what keeps a new setting free of code ([settings.md](settings.md#adding-a-setting)).
- **A `binding`** is written in the app's own list encoding (the `binding` row of
  [scanning.md](scanning.md#the-two-files-for-each-app)'s types), by the encoder the mapping names.

## What reap records

- **`settings` in `state.json`** ([install.md](install.md#state-and-cache)), by app key, for each
  instruction `apply` listed (a by-hand setting, a folder to pick, a preference to set):
  - `first_install_time`: the app's `firstInstallTime` when the records were made;
  - `listed.<setting>`, or `listed.raw[<file>/<key path>]` for a key of the app's own that no setting's line names: `text`, the instruction as `plan` printed it, less any wrong ROM folder it names, and `at`, when it
    was listed. A folder move is recorded under its purpose's setting (`folders.saves`, or `folders.<purpose>.<place>`
    where the app has more than one place of that purpose), or `data_folder`. A ROM folder asked for a system adds
    the system: `folders.roms.nintendo_gamecube`. A pick of your system files adds the system and the place:
    `folders.system_files.nintendo_ds.bios_dsi`.

  `folders.roms` and `folders.roms.<system>` ask for one place in two ways, so recording either drops the other: going
  back to the first way lists its pick again, even one reap can't read back.

  The text is what's compared: an instruction is listed again when its text differs from the one recorded,
  so a new value, a new modifier for a chord, or a new place or name for it, in the mapping or the stored scan, lists it once more. Going back from `none` to the
  folder there was before doesn't: its text is still on record. One that reap can see isn't done is listed on every run,
  recorded or not: a folder to pick that the app doesn't hold, where the pick is kept in the grant table or in a key reap can
  read, a setting of yours a settings copy shows undone ([Reading a setting back](#reading-a-setting-back)), and an app's own
  folder still without the BIOS a system needs ([System files](#system-files)). One a settings copy shows done isn't listed,
  and its record stays. An app reinstalled
  since (another `firstInstallTime`) lost its settings, so its records are dropped and everything is listed again, but a by-hand value it starts with
  ([The other routes](#the-other-routes)) or one a settings copy shows it has. An
  instruction that failed, because its folder couldn't be made or the device was lost, isn't recorded, so it's listed again.
- **`places` in `state.json`,** by app key and place, for each place of a purpose you set a folder for
  (and the data place, when you set `data_folder`), and each system-files place, that reap found by its marker, a grant or a
  key: `found`, the folder, and `at`, when. It's something reap saw, not something it asked for, and the marker
  search looks there next time. A system's own ROM folder isn't recorded: the place is then several folders, not one.
- **`presets` in `state.json`,** by app key: `first_install_time`, the app's when the records were made, and
  `written.<path on the device>`: `text`, the preset as reap wrote it, or as it stood when reap found it to be the
  config's look, and `at`. It's what tells a preset reap may rewrite from one you changed.
  `begun.<path on the device>` is the text of a preset reap began to write and hasn't seen finished: it tells what a failed
  write left from a file of yours, and goes once the preset is written. Records made under another
  `firstInstallTime` count for nothing: the app was reinstalled, and a preset still in its config folder is then one
  reap never wrote.
- **`options` in `state.json`,** by app key: `first_install_time`, as for `presets` and dropped with it on a reinstall, and
  `files.<path on the device>`: `values`, by option, the value reap last wrote there or found there as wanted; `made`, whether reap made the
  file; `there`, whether the file was there, since a value can be right with none; and `at`. `begun`, by option, is the value before, the one to
  come and whether you typed that, of a write reap hasn't seen finished: where the file then holds anything but the one before, reap takes it that the write landed. `untyped`, by option, is the value
  reap last wrote or found there that nobody typed for that file; one found at the option's default isn't recorded by itself. The next `apply` with anything to do for RetroArch moves the options
  your config no longer names for a file there too: one you put back counts as new, while the value in the file still counts as reap's. So does a value of reap's that a new
  system's file has from its core's. A file made again starts a new record
  ([RetroArch's core options files](#retroarchs-core-options-files)).
- **`kept` in `state.json`,** by app key: `first_install_time`, as for `options`, and `files.<path on the device>`: `place`, the file's name in the stored scan; `values`,
  `untyped` and `begun`, by key path, as in `options`; and `at`. No secret is in it ([A key you changed on the device](#a-key-you-changed-on-the-device)).
- **`themes` in `state.json`,** by app key: `copied.<theme>`, for each theme reap copied to the device: `from`, its folder in your workspace, one it downloaded under `var/cache/themes/`, and `at`, when. It
  says which themes came from reap; reap goes by the folders on the device, not by this.
- **Originals,** in `var/devices/<serial>/originals/<package>/<path on the device>`: each file as it
  was before reap first changed it, less its [secrets](#secrets). Apart from emptying those, reap never changes an original. So
  putting one back doesn't bring back an account you had typed in the app.

The controller mode and every setting with a file route are read from the device on each run, so they aren't
recorded. A core's options and the keys of a file in `kept_on_device` are the exceptions: they are read each run and recorded too.

## Errors

- **A setting that fails** stops only that setting. The app's other settings, and the other apps,
  carry on.
- **A file that can't be found, read, parsed or written** fails that file's settings, a theme's `capabilities.xml` the theme's keys. A settings copy that can't be is a note
  at most ([Reading a setting back](#reading-a-setting-back)).
- **A command the device refuses** (it exits non-zero while the device still answers) fails what it was
  for: a file, a folder's move, the copying of a system's files or of a theme, the controller mode, or, while `apply` works an app out
  again, that app. The rest carry on. After a failed command reap sends `true`; when that fails too, adb has lost the
  device.
- **An app's mapping that doesn't load** is that app's problem; the other apps carry on.
- **A failure every app shares,** such as reap's data being unreadable, is reported once as
  the step's own problem ([architecture.md](../architecture.md#steps)).
- **adb losing the device** stops that device. The file being written or copied or the folder being moved fails, and
  the app's other files, moves and copies, its instructions not yet listed and the apps reap hadn't reached are
  reported as not attempted, as for installs ([install.md](install.md#order-of-an-apply)).

## Safety

These add to the rules in [install.md](install.md#safety-rules):

- reap writes only the keys it manages, and keeps the original of every file it changes. A core's option you changed on the device is
  left ([RetroArch's core options files](#retroarchs-core-options-files)), and so is a key of ES-DE's settings file ([A key you changed on the
  device](#a-key-you-changed-on-the-device));
- a shader preset is the one file it writes whole, and only where the file isn't there or is the one reap last wrote
  there. One you changed between `plan` and `apply` is left, and its outcome fails: `wasn't written: it changed on the
  device since the plan; run plan again`. It is read once more with the app closed, and written only over the bytes it
  was decided on ([RetroArch's shader presets](#retroarchs-shader-presets));
- it deletes no file on the device except its own temporary copies (`<file>.reap-tmp`: a settings file's is removed
  whether or not it could be copied into the file, and one a lost device kept is removed by the next `apply` that reads the
  file and where it can hold a [secret](#secrets), and written over when reap next writes the file; a system file's takes the file's name,
  or is removed when the copy fails, and stays for the next copy to write over when the device is lost; a theme's is a folder, which takes the
  theme's name, or is removed when the copy fails or by the next `apply`), and the files it
  moves with `--move-files`, never over a file already there and never out of a folder something else uses ([Moving files when
  a folder changes](#moving-files-when-a-folder-changes)). It writes into an app's file rather than replacing it, so the file
  keeps the app's owner and mode; a file it creates, one of a core, a folder or a system or [one the app makes only as it
  saves](#files-that-dont-exist-yet), is the shell user's ([The file
  route](#the-file-route));
- it adds files to a `bios` place, never over one already there. It only reads your system-files folder, unless RetroArch's
  `system_directory` names that folder, where every system's files are then copied, or one in it: your own folder for a system
  gets the other systems' ([System files](#system-files)). It never writes a `firmware` place;
- it never reaches into private storage. There's no root ([spec.md](../spec.md#not-doing)), so a
  private key goes by another route;
- in `apply`, it closes an app, ending with a force-stop, before it moves or writes the app's files, reads
  them again, and the app stays closed until reap is done. A normal exit can rewrite the app's files:
  RetroArch rewrites `retroarch.cfg` on exit, and Cemu writes `settings.xml` on exit. A system file reap copies in is new to
  the app, and so is a theme, so a copy alone closes nothing.

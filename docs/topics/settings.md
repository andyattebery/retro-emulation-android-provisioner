# Settings

This doc covers the settings you declare:

- the settings and their defaults;
- the device's controller mode and storage;
- an app's own data folder;
- overrides for one app, one core or one system;
- shaders: the table of looks;
- ES-DE's theme;
- accounts, such as ScreenScraper's;
- an app's own keys, and a RetroArch core's own options;
- how a setting is defined, and how a new one is added.

How reap finds out what each app has, and how each setting reaches it, is in
[scanning.md](scanning.md). How reap writes the settings is in [writing.md](writing.md). Every key is
also listed in [configuration.md](configuration.md#key-reference).

## The shape

Every key below merges through the waterfall like any other ([configuration.md](configuration.md)).
The values shown are the built-in defaults ([defaults.md](defaults.md#settings)):

```yaml
device:                       # the handheld itself
  controller_mode: xbox
  storage: /storage/emulated/0
settings:                     # every app
  hotkeys:  {modifier: select, menu: west, save_state: r1, load_state: l1,
             fast_forward: r2, exit: start, show_fps: north}
  controls: {layout: xbox}
  folders:  {roms: ROMs, system_files: BIOS, saves: Save Files, states: Save States}
  display:  {aspect: original, integer_scale: true, integer_scale_share: 0.93,
             resolution_target: 1.0, resolution_scale_max: 8}
apps:
  <app>:
    settings: {controls: {layout: nintendo}}      # settings, for this app only
    raw: {<file>: {<section>: {<key>: <value>}}}  # the app's own keys
    data_folder: Emulators/<App>                  # only for an app that lets its data folder move
cores:
  <core>:
    settings: {controls: {layout: nintendo}}      # settings, for this core only
    options: {<option>: <value>}                  # the core's own options
systems:
  <system>:
    settings: {controls: {layout: nintendo}}      # settings, for this system only
    options: {<option>: <value>}                  # its core's options, for this system only
shaders:                      # the looks display.shader names
  <name>: {presets: [<pack preset>], parameters: {<id>: <number>}}
```

## The settings

| key | values | what it sets |
|---|---|---|
| `hotkeys.modifier` | a button, or `none` | the button held with each hotkey. With `none`, each hotkey is bound directly |
| `hotkeys.menu` | a button, or `none` | opens the app's menu |
| `hotkeys.save_state`, `hotkeys.load_state` | a button, or `none` | saves or loads the current state slot |
| `hotkeys.fast_forward` | a button, or `none` | turns fast-forward on and off |
| `hotkeys.exit` | a button, or `none` | leaves the game |
| `hotkeys.show_fps` | a button, or `none` | shows or hides the frame rate |
| `controls.layout` | `xbox`, `nintendo` | which way round the app takes the four face buttons |
| `controls.on_screen` | `shown`, `hidden` | whether the app draws its touch controls: an emulator's over the game, ES-DE's over its menus |
| `folders.roms`, `folders.saves`, `folders.states` | a path on the device, relative to `device.storage` unless it starts with `/`, or `none`; for `roms`, also `card:` and a folder on the SD card | where your games are, and where each app keeps saves and states. With `none`, the folder stays where the app keeps it |
| `folders.system_files` | a path on the device, relative to `device.storage` unless it starts with `/`, or `card:` and a folder on the SD card | where your system files (BIOS, firmware and disk images) are |
| `display.aspect` | `original`, `4:3`, `16:9`, `stretch` | the picture's shape. `original` is the one the system gave it. Quote the ratios, `"4:3"`: YAML reads them as numbers |
| `display.integer_scale` | `true`, `false` | `true` scales in whole steps wherever they nearly fill the screen; `false` fills it. reap writes it for RetroArch only |
| `display.integer_scale_share` | a number from 0 to 1 | how much of the picture that fills the screen whole steps must reach to be used; 0 uses them wherever one step fits |
| `display.filter` | `nearest`, `bilinear` | how pixels are smoothed when the picture is scaled |
| `display.backend` | `opengl`, `vulkan` | what the app draws with |
| `display.resolution_scale` | a whole number from 1 to 8, or `auto` | how many times its own resolution an app or a core draws at; `auto` fits it to the screen |
| `display.resolution_target` | a number from 0.5 to 2 | the height `auto` reaches, as a share of the height the picture is shown at. Above 1, the picture is drawn larger and scaled down |
| `display.resolution_scale_max` | a whole number from 1 to 8 | the most `auto` gives |
| `display.shader` | a look's name, or `none` | the shader: a look from the table of names ([Shaders](#shaders)); `none` is no shader |

`none` is a value, not a removal, so the waterfall's rule that there is no "unset"
([configuration.md](configuration.md#merging)) still holds.

### Buttons

A button is named by its position on the handheld, not by the letter printed on it:

- `north`, `south`, `east`, `west` for the four face buttons;
- `l1`, `r1`, `l2`, `r2`, `l3`, `r3` for the shoulders, triggers and stick clicks;
- `up`, `down`, `left`, `right` for the d-pad;
- `select`, `start`.

*Why:* the printed letters differ between handhelds. The Nova and the Thor print A on the east button,
and the RP5 prints it on the south button ([devices.md](devices.md#controllers)), so a letter would
name a different button on each. A position means the same position on every model.

On an Xbox pad, `west` is X and `north` is Y. Which keycode a position sends differs between models,
even in the same arrangement, and each model's controller facts record it
([devices.md](devices.md#controllers)).

### Hotkeys

A hotkey is the modifier held together with one other button. The defaults are the Retro Game Corps
guide's "Recommended RetroArch hotkeys", as the earlier project used them. With Select held:

- west (X) opens the menu;
- R1 saves a state, and L1 loads one;
- R2 fast-forwards;
- Start exits;
- north (Y) shows the frame rate.

Not every app can express a modifier. How each app gets its hotkeys, and the note `plan` shows when it
can't, is in [writing.md](writing.md#hotkeys).

**Select in RetroArch:** with `modifier: select`, RetroArch delays Select by a few frames
(`input_hotkey_block_delay`) to tell a hotkey from a plain press. A game that uses Select will feel
that delay. Setting `hotkeys.modifier: none` for RetroArch, or for one core, binds the hotkeys
directly, with no modifier, and each of those buttons then does only its hotkey. This comes from the
user's earlier work.

**Exit in RetroArch:** `hotkeys.exit` quits RetroArch (`input_exit_emulator_btn`), rather than closing the
game and staying in RetroArch's menu (`input_close_content_btn`). RetroArch's `quit_press_twice` is on by
default, so it quits on the second press. To quit on the first, turn that off: it's one of RetroArch's own
keys, `raw: {retroarch.cfg: {quit_press_twice: false}}` ([An app's own keys](#an-apps-own-keys)).

### Controls

- **`device.controller_mode`** picks the handheld's controller arrangement: `xbox` (the default) or
  `retro`, the names the vendors use. It applies to the whole handheld, so it has no per-app or
  per-core override. On a model with only one arrangement, such as the AYANEO Pocket DMG, there is
  nothing to switch ([writing.md](writing.md#the-controller-mode)).
- **`controls.layout`** says which way round an app takes the four face buttons:
  - with `xbox`, the console's A button is the south button, as on an Xbox pad;
  - with `nintendo`, it's the east button, as on a Nintendo pad;
  - B, X and Y move with it.

  The default is `xbox` everywhere. Set `nintendo` for one app or one core, such as the SNES core
  ([Overrides](#overrides-for-one-app-core-or-system)).

  On RetroArch the layout turns RetroArch's own pad, and the core decides which of that pad's buttons is the console's
  A. By their source, it's A in Mesen, Mesen-S, mGBA, Gambatte, PokeMini, Beetle VB and Snes9x. Mupen64Plus-Next puts the N64's A on RetroArch's B and
  its B on RetroArch's Y, so under `nintendo` A is south and B west, and under `xbox` A is east and B north. Genesis Plus GX
  puts the Genesis's A, B and C on RetroArch's Y, B and A: west, south and east under `nintendo`, north, east and south
  under `xbox`.
- **`controls.on_screen`** says whether an app draws its touch controls: RetroArch's overlay, Dolphin's, PPSSPP's and ES-DE's
  touch controls, and the DS apps' soft input, which is by hand. It has no built-in value
  ([A setting with no default](#a-setting-with-no-default)), so each app keeps its own until you set one. A Wii Remote has no
  binds from reap ([writing.md](writing.md#controller-binds)), so with Dolphin's hidden a Wii game has no controls until you
  bind some in Dolphin.

The same position does the same thing on every model, in every app. reap writes the controller binds each
app's mapping names, or lists them for you to set where the app keeps them to itself; they are the ones the app wouldn't get
right by itself
([writing.md](writing.md#controller-binds)).

### Folders

The four `folders.*` settings name the **purpose folders**: where your games and your system files are, and where
every app keeps saves and save states. For each app and each purpose:

- **The app lets reap move it:** reap points the app at your folder. It writes a key when the app can
  use paths on that device and its file can be reached; otherwise it lists an instruction, usually a
  folder to pick ([writing.md](writing.md#moving-a-place-to-your-folder)).
- **The app fixes it:** most apps keep BIOS files and saves in fixed folders inside their own data
  folder. In the earlier project's data, that's 9 of 19 apps for BIOS files and 7 for saves.
  - Saves and states stay where the app keeps them, and `plan` says where that is.
  - Moving the app's data folder, where it allows that, moves them too
    ([An app's data folder](#an-apps-data-folder)).
- **You set it to `none`:** the folder stays where the app keeps it. reap writes no key and lists no instruction for it. A
  key reap wrote earlier stays as it is: reap doesn't move the folder back.
  - `folders.roms`, `folders.saves` and `folders.states` take `none`, for every app under `settings`, or for one app:
    `apps: {melonds: {settings: {folders: {saves: none}}}}` leaves melonDS's saves beside the games in its ROM folder. Case
    doesn't count: `None` is the same.
  - `folders.system_files` doesn't: it says where your own files are.
  - With `folders.roms: none`, reap isn't told where your games are, so `reap apply --move-files` moves an app's files only
    out of a folder the app uses by default: any other may hold your games
    ([writing.md](writing.md#moving-files-when-a-folder-changes)).
- **System files** (BIOS, firmware and disk images) are yours to supply. reap copies them where the app looks, or says
  where in the app to pick your folder. `plan` warns when an app's mapping says a system can't work without one and none is
  there ([writing.md](writing.md#system-files)). An app whose settings are all by hand is told where yours are.

What each app allows is in its stored scan and mapping ([scanning.md](scanning.md#the-two-files-for-each-app)).

- **`folders.roms` is laid out as ES-DE's system folders:** one folder per system under it, the layout
  ES-DE scans, each named as ES-DE names it (`snes` for `nintendo_snes`; the folder table in
  [scanning.md](scanning.md#the-folder-table) holds all 49). That's what makes a per-system file of
  RetroArch's a content-folder file, and names ES-DE's system for each of reap's
  ([writing.md](writing.md#es-de-and-retroarchs-cores)).
- **`folders.system_files` has one folder per system too, named by reap's own name for the system:**
  `BIOS/sony_playstation_2`, `BIOS/sega_cd`. That is where copy-library puts them. Two systems have more than one set, each in a
  folder of its own: `nintendo_ds` holds the DS files, with the DSi's in `nintendo_ds/dsi`, and `nintendo_gamecube` holds `USA`,
  `EUR` and `JAP`. A `folders.system_files` you set for one app holds the same folders.
- **An app that takes its ROM folder by a pick, or by hand,** is asked for each enabled system's own folder under
  `folders.roms`, such as `ROMs/gc` for Dolphin, not for `ROMs` itself
  ([writing.md](writing.md#the-rom-folder-an-app-is-asked-for)). A `folders.roms` you set for that app is used as you
  wrote it: `apps: {dolphin: {settings: {folders: {roms: ROMs}}}}` asks for `ROMs`.
- **`device.storage`** is the storage the folders live on, `/storage/emulated/0` unless you say
  otherwise. Set it per device in a profile, for example to an SD card such as `/storage/1234-ABCD`.
  - The default is the path apps write themselves. `/sdcard` is a link to it, and writing another form
    risks an app normalising it, so that `plan` never settles.
  - A folder is relative to `device.storage` unless it starts with `/`, so `Save Files` means
    `/storage/emulated/0/Save Files`.
  - **With your games on a card and saves on internal storage,** which is where RetroArch can write them, leave
    `device.storage` alone and put the two folders on the card:
    `folders: {roms: card:ROMs, system_files: card:BIOS}` ([below](#a-folder-on-the-sd-card)).
- **A folder an app takes only through Android's folder picker** can't be set over adb. The pick is what
  gives the app access to the folder, so writing the folder's address into the app's config achieves
  nothing. reap creates the folder, and `plan` lists an instruction that names the path to pick. It stays listed until the
  app holds the folder, where reap can read the pick back ([writing.md](writing.md#moving-a-place-to-your-folder)). Such a
  folder must be one the picker takes ([install.md](install.md#by-volume) lists the folders it refuses); for one it would
  refuse, `plan` notes why instead of listing the pick.
- **Moving a folder doesn't move what's in it** unless you run `reap apply --move-files`, which moves nothing out of a
  ROM folder it knows: see [Moving files when a folder changes](writing.md#moving-files-when-a-folder-changes).

### A folder on the SD card

A card's path holds its id, `/storage/1234-ABCD`, which differs on every card. `card:` stands for it: `card:ROMs` is the folder `ROMs`
on the SD card of whichever device the run is for.

- **Where it can be written:** `folders.roms` and `folders.system_files`, for every app under `settings` or for one app under
  `apps.<app>.settings`. Any case will do, and `card:/ROMs` is the same folder. A folder has to follow it: the card itself can't be one.
- **Where it is refused:** `folders.saves`, `folders.states` and `apps.<app>.data_folder`, since an app writes there and Android may
  not let it write to a card ([install.md](install.md#by-volume)); `device.storage`, which would take the saves and states to the card with
  everything else; and [an app's own keys](#an-apps-own-keys), which are written as they are in the config. The card's whole path can be
  written in each of them, where the app's data folder can move and the key takes a path.
- **Which card:** the device's one removable volume, by Android's own list (`sm list-volumes public`), once its folder is there. reap asks for it
  only when the merged config has a `card:`, or a library's `artwork: card` ([library.md](library.md#where-the-artwork-goes)).
- **No card, one that isn't mounted, or more than one removable volume,** mounted or not, stops the device's `plan` with a problem that names each
  such key and changes nothing on the device: reap doesn't guess. A USB stick counts as a removable volume. For a handheld with no card, give the
  folders another path in a profile.
- **What you see is the path:** the merged config holds `/storage/1234-ABCD/ROMs`, and every line of `plan`, `apply` and `by-hand` prints
  that. `plan` and `by-hand` have a note for each such folder, `settings.folders.roms is /storage/1234-ABCD/ROMs, from card:ROMs`, and
  `reap config show` has both on the folder's row.
- **Another card in the device** is another path, so it counts as a folder that changed: apps are pointed at the new one, and what a pick grants is
  asked for again.

### Display

- **What each app takes** is in its mapping ([scanning.md](scanning.md#appyaml-the-mapping)). RetroArch takes the shape, whole steps, the
  filter, the backend and the shader; Dolphin the shape, the backend and the scale; PPSSPP the shape (`original` or `stretch`), the
  filter, the backend and the scale; Flycast the filter, the backend and the scale. melonDS and WatermelonDS take the
  filter, the backend and a scale of your own, by hand; ARMSX2 the shape, the filter, the backend and the scale, and hakuX
  the shape, the filter (`bilinear` alone) and the scale, by hand too. DuckStation and NetherSX2, whose every setting is by
  hand, are listed every value but one worked out. The scale reaches three RetroArch cores, each as one of the core's own options: the
  Nintendo 64's, the Jaguar's and the Saturn's ([below](#a-setting-that-reaches-a-cores-option)).
- **`filter`, `backend` and `resolution_scale` have no built-in default,** and `shader` has one only for thirteen systems: each app keeps its own until you set one
  ([A setting with no default](#a-setting-with-no-default)). On the two known chipsets a built-in profile sets the scale to
  `auto`, and on the Snapdragon 865 RetroArch's backend to `vulkan` ([defaults.md](defaults.md#chipset-profiles)).
- **`integer_scale: true` and `resolution_scale: auto`** are worked out for each system and each app
  ([Values reap works out](#values-reap-works-out)). The share, the target and the most are what those go by, so you can
  set each for one app, one core or one system too.
- **PPSSPP in portrait** has a layout of its own, which reap doesn't write.

### An app's data folder

Some apps let you choose where they keep their own data:

- ES-DE, PPSSPP's memstick and Azahar's user folder, which you choose in Android's folder picker;
- Vita3K's `pref-path`, which is a key in its `config.yml`;
- ARMSX1–3, whose onboarding offers internal storage, an SD card or a folder of your own. ARMSX2's can be reopened.

That's 7 of the 21 apps in [scanning.md](scanning.md#starting-facts). The rest decide where their data
goes. reap can move the data folder of the three it has a stored scan for, ES-DE, PPSSPP and ARMSX2, when you set
`apps.<app>.data_folder`:

```yaml
apps:
  ppsspp: {data_folder: Emulators/PPSSPP}
```

- **Only apps that support it:** validation accepts `data_folder` only for an app whose stored scan says
  its data folder can move ([scanning.md](scanning.md#places)), so it's refused for Azahar, Vita3K, ARMSX1 and ARMSX3
  until each has one.
- **No built-in value:** reap moves an app's data folder only when you set one.
- **How it's set:** by whatever moves that app's data place, a key reap writes or a pick you make. For ES-DE, PPSSPP and
  ARMSX2 it's a pick. Either way, reap then finds that app's files there ([writing.md](writing.md#the-file-route)).
- **Leaving it out** means reap looks where the app keeps its data by default, and leaves it there. `data_folder` doesn't take
  `none` for that: it would be a folder's name, so validation refuses it.
- **PPSSPP's memstick must not be a folder named `PSP`:** PPSSPP treats such a folder as the `PSP` folder
  itself and moves every path beneath it up a level, so validation refuses that `data_folder` with the
  reason.

## Overrides for one app, core or system

`apps.<app>.settings`, `cores.<core>.settings` and `systems.<system>.settings` take the same keys as
`settings:`, apart from `device` (and, for a core or a system, `folders`). They apply to that app, that core, or
that system, only. A `folders.*` setting applies to an app or to every app, never to one core or system, and
validation says so.

- **Precedence, key by key:** a system's setting beats its core's and its app's, a core's setting beats
  RetroArch's, and an app's setting beats `settings:`. The waterfall tiers apply within each, as usual.
- **Yours beat the built-in ones, at any level:** where your own tiers set a value, the most specific of yours is used.
  Only where you set none is the most specific built-in one. So your `settings: {controls: {layout: xbox}}` beats a
  `nintendo` that a built-in profile sets for one app.
- **Where a core's and a system's settings go:** into RetroArch's override files, layered over
  `retroarch.cfg`, for the systems you enable and their cores: a core's into the file for that core, and a
  system's into the file for its content folder, its folder under `folders.roms`. RetroArch picks that file by the
  folder the game itself is in, so a game in a subfolder of the system's folder doesn't take the system's
  settings. reap adds a key to one only where the core's or the system's value differs from the level below
  ([writing.md](writing.md#retroarchs-per-core-and-per-system-files)). An app with no file per folder can't
  take a system's settings, and `plan` says so.
- **Example:**

  ```yaml
  cores:
    snes9x: {settings: {controls: {layout: nintendo}}}
  apps:
    dolphin: {settings: {controls: {layout: nintendo}}}
  systems:
    sega_game_gear: {settings: {controls: {layout: nintendo}}}
  ```

- **Nintendo's layout for Nintendo's systems, Xbox's for the rest:** set it for the cores that run only Nintendo systems,
  which covers a game in a subfolder too, and for the apps that do. These are the built-in choices for the systems up to the
  Wii, less the 3DS:

  ```yaml
  apps:
    dolphin: {settings: {controls: {layout: nintendo}}}
    watermelonds: {settings: {controls: {layout: nintendo}}}
  cores:
    gambatte: {settings: {controls: {layout: nintendo}}}
    mednafen_vb: {settings: {controls: {layout: nintendo}}}
    mesen: {settings: {controls: {layout: nintendo}}}
    mesen-s: {settings: {controls: {layout: nintendo}}}
    mgba: {settings: {controls: {layout: nintendo}}}
    mupen64plus_next: {settings: {controls: {layout: nintendo}}}
    pokemini: {settings: {controls: {layout: nintendo}}}
    snes9x: {settings: {controls: {layout: nintendo}}}
  ```

## Shaders

A shader is chosen as a **look**: a name in `shaders:`, the table of shader names. `display.shader` names one, for every
app under `settings:`, or for one app, core or system. Only RetroArch takes a look: each is one preset, or several, of the Slang shader
pack inside RetroArch's own APK ([scanning.md](scanning.md#the-shader-pack)), which needs RetroArch's Vulkan driver,
`display.backend: vulkan`.

```yaml
shaders:
  crt:    {parameters: {sat: 0.95}}                    # one number of a built-in look, on every device
  royale: {presets: [crt/crt-royale]}                  # a look of your own
  paper:  {presets: [pixel-art-scaling/sharp-shimmerless, handheld/simpletex_lcd]}   # one of two presets
systems:
  sega_master_system: {settings: {display: {shader: crt}}}
  nintendo_snes:      {settings: {display: {shader: none}}}
```

| field | holds |
|---|---|
| `shaders.<name>` | a look. The name is reap's or yours: lower-case letters and digits in words joined by `-`, and never `none` |
| `presets` | one preset of the pack or several, each by its path in the pack without `.slangp`: `crt/crt-royale`. Several run in the order written, the first nearest the game |
| `parameters` | a number for a parameter of any of the look's presets, by its id, as RetroArch's Shader Parameters menu lists them. One map for the look: RetroArch has one set of ids for all the passes it loads |

- **The built-in looks** are `crt`, `lcd-grid`, `game-boy`, `game-boy-advance` and `game-boy-color`, and thirteen systems have one by default
  ([defaults.md](defaults.md#shaders)).
- **One number without restating the look:** the table merges like every map, so a tier gives `parameters` alone and
  the look keeps its preset and its other numbers. `reap config show` names the tier behind each number.
- **A tier that gives a look `presets` starts it afresh:** every number the tiers below gave it is dropped, since they
  are another preset's ([configuration.md](configuration.md#merging)).
- **A look of several presets** is what RetroArch's Shaders > Append makes of them: each preset's passes in turn. A
  parameter two of them declare has one value for both, the later preset's, which is its shader's own where that preset
  sets none; a number of yours goes over it. reap refuses a list RetroArch wouldn't load whole
  ([configuration.md](configuration.md#validation)), and writes the look as one file
  ([writing.md](writing.md#retroarchs-shader-presets)).
- **Not every preset works after another.** A shader that reads a pass by its number (`PassOutput1`, `PassFeedback1`)
  means a pass of its own preset, and behind another preset that number is another pass: the look loads and shows the
  wrong picture, as it does appended in RetroArch's menu. 38 of the pack's 1,343 usable presets hold such a shader,
  `crt/crt-geom-deluxe` and `crt/newpixie-crt` among them, and reap doesn't refuse them: its shader facts don't record
  what a shader samples. A shader that reads `Original`, the game's own picture, passes over the presets in front of
  it for that input. The built-in looks' presets do neither.
- **A number goes back to the pack's own** by writing that number: the waterfall has no "unset".
- **A number outside the parameter's own range is written as you gave it.** RetroArch doesn't check it, and the pack's
  own presets set such numbers.
- **`display.shader` takes a name only,** never a pack path: a pack preset is used by giving it a name, which is one line.
- **`none` is a value:** no shader at that level, whatever a lower level says. reap then switches shaders off there, and
  never removes a preset.
- **reap manages a shader only where a look is set.** A system, a core or an app with no `display.shader` at any level
  is left as it is, its switch and its presets both, so a shader you set up in RetroArch's menu keeps working there. A
  `none` under `settings:` reaches every system, and beats a built-in look ([Overrides](#overrides-for-one-app-core-or-system)).
- **A shader you set up in RetroArch keeps its systems.** Where one you saved for all of RetroArch, or for a core, is what a
  system shows, reap doesn't write that system's built-in look, and `plan` names your shader and the systems it stays for. For
  the look instead, set it in your config, `systems: {nintendo_snes: {settings: {display: {shader: crt}}}}`, or remove your
  shader in RetroArch (Shaders > Remove): the next run then writes the look. One you saved for the system's own folder is never
  replaced, by a look of either kind. All of this rests on RetroArch loading a folder's shader before a core's, and a core's
  before the one for everything, which reap's scanner reads from its source at every scan
  ([writing.md](writing.md#retroarchs-shader-presets)).
- **Checked when the config loads:** every `display.shader`, which must be `none` or a name in the table; and each look your
  own tiers touch. Its presets must be in the pack in a form reap can use, its parameters ones they declare, and its presets
  together a chain RetroArch loads whole, of which [configuration.md](configuration.md#validation) lists the checks. An unknown
  name, preset or parameter gets the closest spelling where one is close; the other errors say what is wrong. `plan` checks the
  chain of a built-in look it writes.
- **A preset you change on the device is left** ([writing.md](writing.md#retroarchs-shader-presets)): `plan` says what
  differs, and the numbers it lists are what to write under `parameters` to make the look yours everywhere.
- **Another app** has no shader reap can set. `none` says nothing there; a name you set that reaches such an app gets
  one of `plan`'s notes, `<app> display.shader: no key for it`, or, set for one system, that a system's settings don't
  reach that app ([writing.md](writing.md#a-setting-an-app-cant-express)).
- **A number is a plain one:** `.nan` and `.inf` are refused.

## ES-DE's theme

`apps.esde.theme` names the theme ES-DE uses, and which of its looks:

```yaml
apps:
  esde:
    theme:
      name: art-book-next-es-de      # the theme's folder name
      variant: gamelist-list-cover   # each of these five is optional
      color_scheme: dark-original
      font_size: medium
      aspect_ratio: '16:9'           # quoted: YAML reads a bare 16:9 as 969
      transitions: automatic
```

- **The theme has to be on the device.** `linear-es-de` ships in ES-DE. Any other gets there one of three ways, and reap looks in this order:
  - **From your computer:** put the theme's folder in `themes/` in your workspace, as `themes/slate-es-de/`, with its
    `capabilities.xml` at the top of it. `reap apply` copies it to each handheld that names it and hasn't got it
    ([writing.md](writing.md#a-theme-copied-from-your-computer)).
  - **From ES-DE's own theme list:** name it, and `reap plan` downloads it to your computer, once, for `reap apply` to copy
    ([writing.md](writing.md#a-theme-from-the-frontends-list)). The name is the one of its folder and of its repository, such as `art-book-next-es-de`, not the
    title ES-DE shows. Modern and Slate, `modern-es-de` and `slate-es-de`, are in the list and on a host that reap can't download from: `plan`
    says to put them in `themes/`, or to get them in ES-DE.
  - **In ES-DE:** you download it there, from the same list. A theme that reap finds in none of the three is listed as yours to get until its folder is on the device, with a note that
    the list hasn't got it: most often the name is wrong. Nothing of the theme is written meanwhile ([writing.md](writing.md#a-frontends-theme)).
- **reap never updates or replaces a theme that is on the device.** To have it copy a newer one, remove the folder on the device, and
  for a theme it downloaded also the one in `var/cache/themes/esde/`, and run `reap apply`. ES-DE's downloader doesn't know a theme reap copied, and lists it as not downloaded. Download it there too, and ES-DE takes
  its downloader's copy, and so does reap.
- **`name`** is the folder's name, as ES-DE's downloader makes it or as it is in your `themes/`, in any case. A name ES-DE passes over, `themes-list` or one that ends
  in `disabled`, is refused.
- **The choices take the names the theme itself declares** in its `capabilities.xml`, which aren't always the ones ES-DE shows on screen:

  | choice | takes |
  |---|---|
  | `variant`, `color_scheme`, `font_size` | a name the theme declares |
  | `aspect_ratio` | a name the theme declares, or `automatic` where it declares any |
  | `transitions` | a profile the theme declares; `automatic`; or one of ES-DE's own, `builtin-instant`, `builtin-slide` and `builtin-fade`, unless the theme switches that one off |

  They are checked against the theme on the device, or the one on your computer that is to be copied, so a wrong one shows in `plan`, with the names there are. One the theme keeps from
  being chosen is refused too: ES-DE goes to it by itself, as for a game with no media.
- **A choice you leave out** stays as ES-DE has it. One the theme hasn't got, left from another theme, does nothing: ES-DE picks for itself.
- **No built-in value:** reap leaves ES-DE's theme alone until you name one.
- **What you change in ES-DE afterwards stays:** reap writes the theme and its choices the first time and when you change them here, and leaves another theme or
  choice you picked in ES-DE since, with a note ([writing.md](writing.md#a-key-you-changed-on-the-device)).
- **It merges through the waterfall,** so a model's profile can give one handheld another variant. A profile that names another theme starts
  the choices afresh ([configuration.md](configuration.md#merging)).
- **A theme's language and its variant triggers** stay ES-DE's own keys, `ThemeLanguage` and `ThemeVariantTriggers`, under
  [`raw`](#an-apps-own-keys).

## Accounts

An account of yours that apps sign in to is named once, for every app that takes it:

```yaml
accounts:
  screenscraper:
    username: secret:screenscraper_username
    password: secret:screenscraper_password
```

| account | parts | the apps that take it |
|---|---|---|
| `screenscraper` | `username`, `password` | ES-DE, for its scraper |

- **Each part names a secret and never holds it:** it takes `secret:<name>`, `env:<NAME>`, `command:<command line>` or `none`
  ([configuration.md](configuration.md#secrets)).
- **An account has every part:** ES-DE sends it only when both the user name and the password are set, so one without the other is refused.
  A profile that names an account gives every part too, since a user name from one tier and a password from another would be no
  account of yours.
- **`none` for every part** leaves what the app has. It is how a profile opts one handheld out of an account your top level names.
- **It reaches only the apps that take it.** It is no setting: no other app gets a `no key for it` note, and it has no value for one app, core or system.
- **The app's own key goes before it:** `apps.esde.raw.es_settings.xml.ScraperUsernameScreenScraper` is written in place of the account's
  user name, and `plan` notes it. With `none` there, no part of the account is written ([writing.md](writing.md#an-account)).
- **ES-DE's "Use this account" switch** is on unless you turned it off in ES-DE, and reap leaves it. It is a key of ES-DE's own,
  `ScraperUseAccountScreenScraper`, under [`raw`](#an-apps-own-keys).
- **No built-in value:** reap leaves each app's account alone until you name one.

The accounts reap knows are the ones an app's mapping has a block for ([scanning.md](scanning.md#appyaml-the-mapping)).

## An app's own keys

Anything the settings don't cover, you write in the app's own terms. A RetroArch core's are its [options](#a-cores-options).

```yaml
apps:
  retroarch: {raw: {retroarch.cfg: {quit_press_twice: false}}}
  ppsspp:    {raw: {ppsspp.ini: {General: {FirstRun: false}}}}
```

- **`apps.<app>.raw`:** the file, then the key path. That's section and name for an INI file, nested
  names for YAML, TOML and XML and for a preference that holds JSON (ARMSX2's `config.global`), and just the name for
  RetroArch's `retroarch.cfg`. The names are the ones
  in the app's stored scan ([scanning.md](scanning.md#the-two-files-for-each-app)).

Rules:

- **Checked against the stored scan:** reap validates a raw key against every key that app has. An unknown key is an
  error, with the closest known key suggested, as for every other key
  ([configuration.md](configuration.md#validation)). A value is checked against the key's type, and against
  its values when it's an enum.
- **Secrets:** a key the stored scan marks `secret`, such as a password, takes the name of a secret and never the value:
  `cheevos_password: secret:retroachievements` ([configuration.md](configuration.md#secrets)). `plan` shows `(secret)` for it.
- **Written as a setting is:** where adb can write the file, `plan` lists the key old → new; one the app keeps in private
  storage is an instruction ([writing.md](writing.md#an-apps-own-keys)).
- **A raw key beats a setting that writes the same key,** and `plan` names both. Where the setting's value is yours, `plan`
  notes on every run that it does nothing. A value of yours for one core or system is the more specific, so it stands there.
- **You write the value plainly,** whatever the app's file looks like: `true` or `false` for a key that is one or the
  other, a choice by the app's own value as the stored scan lists it, a number as a number.
- **Six kinds of key are refused,** since another way does what you mean, or none does:
  - one that moves a folder reap has a setting for, such as RetroArch's `savefile_directory`: `folders.saves` also makes the
    folder and says what is left in the old one;
  - the switch that goes with a look, `video_shader_enable`: `display.shader` sets it, with the preset it needs;
  - ES-DE's `Theme` and the five keys of a theme's choices: [`apps.esde.theme`](#es-des-theme) sets them, once the theme is there;
  - one that names a folder or file only Android's picker grants, such as Dolphin's `ISOPath0`: the key alone gives the app
    nothing;
  - a button that an app's by-hand layout names, such as ARMSX2's `pad.map.cross`: `controls.layout` lists those buttons in one
    line ([writing.md](writing.md#controller-binds));
  - any key of a binds file that only the app writes: hakuX's `controllers.json`, and melonDS's and WatermelonDS's
    `controller_config.json`. A bind is stored there in a form no screen of the app shows, such as `97` or `15-,0-`. Set
    `controls.layout`, and the `hotkeys` settings the app takes.
- **A key that moves any other folder** (`rgui_config_directory`, `system_directory`) is written like the rest. reap goes by the
  folder the app has now until then, so run reap again after it for what goes in the new one. The same goes for
  `auto_overrides_enable`: a run that turns it on writes the files for cores and systems on the next. The two keys that decide which options
  files RetroArch reads, `global_core_options` and `game_specific_options`, count in the run that writes them.
- **Taking a raw key out of the config** leaves the app as it is, unless a setting goes to that key.
- **A key you change in the app afterwards** is put back by the next `apply`, but in ES-DE's `es_settings.xml`, where most are left, with a note
  ([writing.md](writing.md#a-key-you-changed-on-the-device)).

### Finding a key

`reap config keys <app>` lists the keys of an app reap has a stored scan of, a line for each: its file, its key path with `/` between the parts (a part that holds one itself is in quotes: `GCPad1/'Buttons/A'`), its menu and
name on screen, and what it takes. A word after the app keeps the keys whose file, path, menu or name holds it, in any case:

```
$ reap config keys esde region
esde: 2 of its 204 keys have 'region'; a key goes under apps.esde.raw.<file>

es_settings.xml  ScraperRegion          SCRAPER > OTHER SETTINGS: REGION                                 eu (EUROPE, default), jp (JAPAN), us (USA), …
es_settings.xml  ScraperRegionFallback  SCRAPER > OTHER SETTINGS: ENABLE FALLBACK TO ADDITIONAL REGIONS  true (default), false
```

- **A choice is shown as you'd type it,** with the app's name for it where that is another. `'no'` keeps its quotes, since YAML reads a bare `no` as false.
- **A key with no choices shows the kind of value it takes:** text, a whole number, a path on the device. So does a list the app makes as it runs, such as ES-DE's start-up
  system, and a slider, whose range isn't in the scan. Where the app's screen shows another unit than its file holds, the line says so: ES-DE's `ScreensaverTimer` takes
  60000 for each minute.
- **A key the app reads and never saves says so:** what you write there may last only until the app next saves ([writing.md](writing.md#the-file-route)).
- **An app reap sets nothing of says so in the first line,** Obtainium today: its keys are listed, and the config takes none of them.
- **A file reap can't write is named in the last lines,** one in the app's own storage, as ARMSX2's settings are. A key with a name on screen is then yours to set in the app, and `plan` lists it; one
  without says that reap can't set it.
- **A key `raw` refuses says so,** with what to set instead, and a secret says the forms it takes. A secret's default isn't shown.
- **What the scan hasn't got is said in the last lines:** how many of the app's keys have a name on screen, a menu and choices there. Only ES-DE's, ARMSX2's and
  hakuX's scans have menus, and RetroArch's has neither names nor choices.

## A core's options

A RetroArch core has options of its own, such as the Game Boy core's palettes. You name them for the core, or for one system on it:

```yaml
cores:
  gambatte:
    options: {gambatte_gb_colorization: internal, gambatte_gb_internal_palette: GB - Pocket}
systems:
  sega_game_gear:
    options: {genesis_plus_gx_lcd_filter: enabled}     # the Game Gear only, not the Genesis on the same core
```

reap checks them before anything reaches a device, and writes them to RetroArch's options files. It leaves an option you changed in
RetroArch's menu since, and says what differs ([writing.md](writing.md#retroarchs-core-options-files)).

- **An option goes by the core's own name for it, and a value by the core's own word.** `reap config options <core>` lists each
  option: its name, what RetroArch's menu calls it, its choices, each with the menu's word where that is another, and its default.
  It needs no device and doesn't read your config. A choice is shown as you'd type it, so one that needs quotes has them, and so has one with a bracket of its own:
  `'mame (ym2612)'` is all one choice, and in `cc (Cosine)` the bracket is the menu's word for `cc`.
- **Checked against the options reap has stored for the core** ([scanning.md](scanning.md#a-cores-options)), in every tier: an unknown option
  gets the core that has it, else the closest name where one is close, and the command that lists the core's. A value that isn't one of the
  option's choices gets the list, or its length where it is very long, and, where reap can tell, the choice you meant.
- **What a value means:**

  | you write | it means |
  |---|---|
  | text | the choice spelled exactly so |
  | a number: `60`, `1.0` | the one choice that reads as that number |
  | `false`, or YAML's other words for it (`off`, `No`) | the option's one choice that is a word for no: `disabled`, `off`, `false` or `no`, in any case |
  | `true`, or `on`, `Yes` | its one choice that is a word for yes: `enabled`, `on`, `true` or `yes`, in any case |

  An option with no such choice, or two, doesn't take that value. YAML reads an unquoted `4:3` as 243 and `0xd420` as 54304, so a number that is
  no choice is refused with the choice it stands for, `'4:3'`, or the one with a unit, `150%`, else with a hint to quote such a text. The merged config holds the core's word, so `reap config show` says `disabled`
  where you wrote `off`, but for a value that does nothing (below).
- **An option whose choices the core makes when it runs** (`open` in its stored facts) takes any text, which reap can't check, but for a line
  break or a double quote, which RetroArch's options file can't hold.
- **A system's options are for the core that system runs on,** whichever tier picked it, so they are checked once the tiers have merged. One that belongs to another
  of reap's cores does nothing, and neither does any where the system isn't on RetroArch: `reap config show` marks it `(unused)`, and `plan` notes it, with why, where the value is yours. Its value isn't checked. Only a
  name no core has is refused.
- **Which value is in effect** for a system: its own over its core's, and any of yours over a built-in one, as for a setting
  ([Overrides](#overrides-for-one-app-core-or-system)). `reap config show` marks a built-in one for a system `(unused)` where yours for its core beats it.
- **Nothing is ever unset.** To go back to the core's default, write the default. An option you take out of the config stays as it is on the
  device.
- **An option a core makes as it runs is refused, with what it's one for:** FinalBurn Neo's DIP switches, cheats, IPS patches, RomData and PGM2
  cards, and MAME 2003-Plus's clock scales ([scanning.md](scanning.md#keys-made-when-the-core-runs)). Each belongs to one game, and reap writes no file for one game.
- **A core reap knows no options of is refused, with why,** such as one you added yourself.

### A setting that reaches a core's option

A core's mapping says which of its options one of reap's settings sets ([scanning.md](scanning.md#a-cores-mapping)). Three cores have
one, each for `display.resolution_scale`:

| core | the option | the scales it has |
|---|---|---|
| `mupen64plus_next` | `mupen64plus-43screensize` | 1 to 8: `320x240` to `2560x1920`. It starts at `640x480`, which is 2 |
| `virtualjaguar` | `virtualjaguar_internal_resolution` | 1 and 2 |
| `yabasanshiro` | `yabasanshiro_resolution_mode` | 1, 2 and 4 |

So one line covers the apps and these cores, and the core's own options stay yours to name:

```yaml
settings: {display: {resolution_scale: auto}}                                # every app and core that has a size to go by
cores:
  mupen64plus_next: {settings: {display: {resolution_scale: 3}}}             # 960x720
  virtualjaguar:    {settings: {display: {resolution_scale_max: 1}}}         # the most `auto` gives this core
  yabasanshiro:     {options: {yabasanshiro_resolution_mode: 1080p}}         # a choice that is no scale
```

- **Which wins,** for one option of one system, most specific first:
  1. `systems.<system>.options`;
  2. the setting, under `systems.<system>.settings`;
  3. `cores.<core>.options`;
  4. the setting, for the core, for RetroArch or under `settings:`.

  Any of yours beats a built-in one, as for every setting. Where an option you named beats a setting you also set, `plan` names both on
  every run: `retroarch (cores.virtualjaguar) display.resolution_scale: cores.virtualjaguar.options sets virtualjaguar_internal_resolution instead`.
- **A scale the core hasn't got** is written as nothing, and `plan` notes it where the number is yours: `retroarch (cores.virtualjaguar)
  display.resolution_scale: it has no 3`. An option you named less specifically then stands.
- **`auto`** is worked out from the core's own size ([Values reap works out](#values-reap-works-out)). The Saturn core has no one size, since each game has
  its own, so `auto` gives it nothing. A number you set is still written.
- **A core with no mapping** keeps its own resolution, and `plan` says so only for a value you set for that core or one of its systems:
  `retroarch (cores.snes9x) display.resolution_scale: no key for it`. Where no enabled system runs on a core with a mapping, a value you set for every app
  reaches nothing of RetroArch's, and one note says that: `retroarch display.resolution_scale: no key for it`.
- **It is written as any option is** ([writing.md](writing.md#retroarchs-core-options-files)): a number of yours the first time and whenever you change it, and
  what `auto` comes to only over the option's default or reap's own last value, never over another size chosen on the device. The default itself counts as a choice only
  while reap has a record of writing there: without one, as after RetroArch is reinstalled, nothing tells it from a size nobody chose.
- **One option for each setting.** The Nintendo 64 core has a second size for a 16:9 picture, and other ways to scale: name those options yourself.

## How a setting is defined

The settings are data, not code. `src/reap/data/settings.json` lists each setting by its name,
`group.name`, with its value type and what that type takes. A setting in the `device` group applies
to the whole handheld, so it goes under `device:` and has no per-app, per-core or per-system override.
A setting's default sits in `src/reap/data/defaults.yaml`, like every other built-in value.
Validation, `reap config show` and the settings step all read that list. In code a setting is named only where its value
decides more than one key: the rules name the settings they read, and the settings step the hotkey modifier, the layout and
the folders.

The list is JSON: shipped data like the stored scans, not a file you edit. It holds the 24 settings,
one per line, so adding one is one added line and, when it goes last, a comma on the line before it,
since JSON has no trailing comma:

```json
  "hotkeys.menu": {"type": "button"},
  "controls.layout": {"type": "enum", "values": ["xbox", "nintendo"]},
```

| type | a value is | used by |
|---|---|---|
| `button` | one of the 16 positions in [Buttons](#buttons), or `none` | `hotkeys.*` |
| `enum` | one of the setting's `values`, compared as text (`2` matches `"2"`) | `device.controller_mode`, `controls.layout`, `controls.on_screen`, `display.aspect`, `display.filter`, `display.backend` |
| `path` | non-empty text other than `none`, in any case: a path on the device, relative to `device.storage` unless it starts with `/`; with `card`, also `card:` and a folder on the SD card | `folders.system_files` |
| `folder` | a path, as for `path`, or `none` | `folders.roms`, `folders.saves`, `folders.states` |
| `absolute_path` | text starting with `/` | `device.storage` |
| `bool` | `true` or `false` | `display.integer_scale` |
| `number` | a number from the setting's `min` to its `max`; with `whole`, one written with no decimal point | `display.integer_scale_share`, `display.resolution_scale`, `display.resolution_target`, `display.resolution_scale_max` |
| `shader` | `none`, or text in the form of a look's name. That the device's table of names has it is checked once the tiers merge | `display.shader` |

An entry may hold three more fields:

- **`card`**, on a `path` or a `folder`, says that `card:` can start its value ([A folder on the SD card](#a-folder-on-the-sd-card)).
- **`derived`** maps a value to the rule that works it out, for one app or one system on one device, giving one of the
  setting's plain values: `{"true": "integer_fit"}` on a `bool`, or a word a `number` takes beside its numbers,
  `{"auto": "resolution_fit"}`.
- **`input`** names the rule that reads the setting. Such a setting is a number, and reaches no app: no mapping routes it,
  `plan` never notes it, and no app set by hand is asked for it. It needs a built-in default.

The rules are a closed vocabulary in `reap.appdata`, `integer_fit` and `resolution_fit`, each with one handler in
`reap.settings.rules`, which a test checks.
The button positions, and the slots a mapping binds (the buttons and the eight stick directions), are
closed vocabularies in `reap.appdata`, like the stored scan's: a value outside them is refused.

### Values reap works out

A rule gives a derived value's plain one from the screen apps open on ([devices.md](devices.md#screens)), the size the
picture is drawn at ([scanning.md](scanning.md#native-sizes)), and the settings it reads, in effect for that app or system.

- **`integer_fit`** says whether to scale in whole steps, for one system on RetroArch. The picture's shape is the one
  `display.aspect` asks for, the core's own under `original`, and its width is its height times that, rounded. With `n` the
  largest whole multiple of the frame that fits the screen, and `f` the multiple that would fill it, the answer is true when
  `n / f` is at least `display.integer_scale_share`. It's false where not even one step fits, and under `stretch`. A system
  whose games each have their own size (both arcade systems, the Neo Geo and the Saturn) gets true at a share of 0, which
  needs no size, and false at any other. RetroArch itself and a core run many systems, so they get no answer: whole-number
  scaling you turned on in RetroArch's menu stays on there, and each enabled system it doesn't suit gets false in its own
  file, with why. This is RetroArch's own arithmetic while its two other whole-number keys, `video_scale_integer_axis` and
  `video_scale_integer_scaling`, are at their defaults; reap doesn't manage those.
- **`resolution_fit`** gives an app's resolution scale. The height its picture is shown at is the screen's, or the screen's
  width over the app's own shape where that is less. The scale is the smallest whole number whose multiple of the app's 1x
  height is at least `display.resolution_target` times that, and at most `display.resolution_scale_max` and the largest
  the app has, where its stored scan lists them (hakuX stops at 4). The ceiling
  bounds this answer only: a number you write is written as you wrote it.

  For a core with [a mapping](#a-setting-that-reaches-a-cores-option) it goes the same way, but for this:
  1. the core's 1x height is its stored frame's over the scale its option starts at. The Nintendo 64 core's frame is 640x480 and its option starts at 2, so
     1x is 240 lines;
  2. the scale wanted is the smallest whose multiple of that reaches the target;
  3. of the scales the core has that are no higher than the ceiling, the answer is the lowest that is at least the one wanted, else the highest;
  4. a core with no one size gets no answer.

A system on a core whose frame size reap doesn't know gets false from `integer_fit`, with a note, unless the share is 0 or the
picture is stretched, which need no size. There are three such cases:

- **the core has no stored size for the system;**
- **an option the size goes by isn't at the value the size was read at** ([scanning.md](scanning.md#native-sizes)). What counts is the value the system's games
  get once the run is done: the one in the options file RetroArch reads for them, with what reap writes there
  ([writing.md](writing.md#retroarchs-core-options-files)), else the core's default. So Genesis Plus GX's borders turned on in RetroArch's menu count
  as they do in your config, and an option reap leaves as you changed it on the device counts as the device has it. A game's own options file
  isn't looked at. Any value but the one the size was read at counts, one that wouldn't change the size included, and one reap doesn't have among the option's
  choices, which a newer core may have. The option a core's resolution is set by is the exception: at each scale its mapping gives, the frame is the 1x frame
  times the scale, so the Nintendo 64 core at `1280x960` draws 1280x960. At a choice that is no scale, `1440x1080`, reap doesn't know the size;
- **reap can't read the options file that would say.**

Otherwise, where a rule has nothing to go by, the setting is left alone:

- **no screen facts for the model:** one note for the device;
- **an app with no one size,** such as a DS app, which draws two screens as you lay them out, or RetroArch, whose systems each
  have their own: nothing is said;
- **an app whose size reap doesn't know,** since it has no stored scan (DuckStation, NetherSX2): one note, naming the
  settings left out.

### A setting with no default

A setting may have no built-in default. Until some tier gives it a value, reap doesn't manage it: no key is written, no
instruction is listed and no note is printed. Once a tier sets it, no higher one can hand it back to the app, since the
waterfall has no "unset" ([configuration.md](configuration.md#merging)): choose another value instead. A `device.*` or a
`folders.*` setting needs a default, since reap reads those itself.

## Adding a setting

A new setting needs one change in each of the three
features:

| feature | change | code? |
|---|---|---|
| declaring (this doc) | one entry in `settings.json`, and its default in `defaults.yaml` where it has one; a chipset profile may set or override it | no |
| knowing ([scanning.md](scanning.md)) | a line in each app's mapping, pointing at a key in that app's stored scan. The scans already hold every key, so nothing is rescanned. An app without such a key gets no line, and `plan` says so where you set it. A `shader` setting reaches an app through its mapping's `shader` block instead | no |
| writing ([writing.md](writing.md)) | nothing, unless the value needs an encoding no app uses yet. Then that one encoder is added ([writing.md](writing.md#encoders-and-formats)) | only a new encoder |

A setting of a new type, or one worked out by a new rule, needs that type or rule in code first.

A test enforces this. It defines a made-up setting in test data only, and maps it for a fake
app. It then checks that the setting is validated, resolved for an app and shown by `reap config show`,
and that the settings step plans it and writes it. If adding a setting of a known type ever needs code outside an
encoder, that test fails.

# App settings

This doc covers the settings you declare:

- the shared settings and their defaults;
- the device's controller mode;
- folders you pick inside an app;
- overrides for one app or one core;
- an app's own keys;
- how a shared setting is defined, and how a new one is added.

How reap finds out what each app has, and how each setting reaches it, is in
[scanning.md](scanning.md). How reap writes the settings is in [writing.md](writing.md). Every key is
also listed in [configuration.md](configuration.md#key-reference).

## The shape

Every key below merges through the waterfall like any other ([configuration.md](configuration.md)).
The values shown are the built-in defaults ([defaults.md](defaults.md#settings)):

```yaml
device:                       # the handheld itself
  controller_mode: xbox
settings:                     # every app
  hotkeys:  {modifier: select, menu: west, save_state: r1, load_state: l1,
             fast_forward: r2, exit: start, show_fps: north}
  controls: {layout: xbox}
  folders:  {roms: /sdcard/ROMs, bios: /sdcard/BIOS, saves: /sdcard/Saves, states: /sdcard/States}
apps:
  <app>:
    settings: {controls: {layout: nintendo}}      # shared settings, for this app only
    raw: {<file>: {<section>: {<key>: <value>}}}  # the app's own keys
cores:
  <core>:
    settings: {controls: {layout: nintendo}}      # shared settings, for this core only
    options: {<option>: <value>}                  # the core's options
```

## Shared settings

| key | values | what it sets |
|---|---|---|
| `hotkeys.modifier` | a button, or `none` | the button held with each hotkey. With `none`, each hotkey is bound directly |
| `hotkeys.menu` | a button, or `none` | opens the app's menu |
| `hotkeys.save_state`, `hotkeys.load_state` | a button, or `none` | saves or loads the current state slot |
| `hotkeys.fast_forward` | a button, or `none` | turns fast-forward on and off |
| `hotkeys.exit` | a button, or `none` | leaves the game |
| `hotkeys.show_fps` | a button, or `none` | shows or hides the frame rate |
| `controls.layout` | `xbox`, `nintendo` | which way round the app takes the four face buttons |
| `folders.roms`, `folders.bios`, `folders.saves`, `folders.states` | an absolute path on the device | where each app looks for games and BIOS files, and where it keeps saves and states |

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
name a different button on each. A position means the same place on every model.

On an Xbox pad, `west` is X and `north` is Y. Which keycode a position sends differs between models,
even in the same arrangement, and each model's controller facts record it
([devices.md](devices.md#controllers)).

### Hotkeys

A hotkey is the modifier held together with one other button. The defaults are the Retro Game Corps
guide's "Recommended RetroArch hotkeys", as the user's earlier work used them. With Select held:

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
  ([Overrides](#overrides-for-one-app-or-core)).

The same position does the same thing on every model, in every app. reap writes controller binds only
where an app wouldn't get that by itself ([writing.md](writing.md#controller-binds)).

### Folders

Each folder is an absolute path on the device, and reap points each app at it as given. "Folders"
means where each app looks; copying BIOS files you supply is the separately planned BIOS placement
([spec.md](../spec.md#planned-later-revisions)).

An app that reaches folders only through Android's folder picker can't be pointed at one over adb.
For that app, the folder is a by-hand setting, and `plan` names the path to pick
([writing.md](writing.md#routes)).

## Folders you pick in the app

Some apps keep their config in a folder you choose in the app, through Android's folder picker, and
remember that choice in private storage. Azahar's user folder and PPSSPP's memstick are two
([scanning.md](scanning.md#starting-facts)). reap can't read the choice, so you declare it:

```yaml
apps:
  azahar: {selected_folder: /sdcard/Azahar}
```

reap then finds that app's config files under the folder you declared ([writing.md](writing.md#the-file-route)).
Without it, the app's file settings can't be found, and `plan` asks you to pick a folder in the app
and declare it.

## Overrides for one app or core

`apps.<key>.settings` and `cores.<key>.settings` take the same keys as `settings:`, apart from
`device`. They apply to that app, or that core, only.

- **Precedence, key by key:** a core's setting beats RetroArch's, and an app's setting beats
  `settings:`. The waterfall tiers apply within each, as usual.
- **Example:**

  ```yaml
  cores:
    snes9x: {settings: {controls: {layout: nintendo}}}
  apps:
    dolphin: {settings: {controls: {layout: nintendo}}}
  ```

## An app's own keys

Anything the shared settings don't cover, you write in the app's or core's own terms:

- **`apps.<key>.raw`:** the file, then the key's place inside it. That's section and key for an INI
  file, nested keys for YAML, TOML and XML, and just the key for RetroArch's `retroarch.cfg`. The names
  are the ones in the app's stored list ([scanning.md](scanning.md#the-two-files-for-each-app)).
- **`cores.<key>.options`:** core option names and values, as the core defines them.

Rules:

- **Checked against the stored list:** reap validates these keys against the list of every setting
  that app or core has. An unknown key is an error, with the closest known key suggested, as for every
  other key ([configuration.md](configuration.md#validation)). A value is checked against the key's
  type and allowed values, where the list has them.
- **Beats a shared setting:** a raw key beats a shared setting that writes the same key, and `plan`
  names both.
- **Private keys:** a raw key that the app keeps in private storage can't be written over adb, so it
  becomes a by-hand setting ([writing.md](writing.md#routes)).

## How a shared setting is defined

The shared settings are data, not code. `src/reap/data/settings.yaml` lists each shared key, with its
value type and allowed values. Its default sits in `src/reap/data/defaults.yaml`, like every other
built-in value. Validation, `reap config show` and the settings step all read that list, and none of
them names a setting in code.

| value type | used by |
|---|---|
| a button, or `none` | `hotkeys.*` |
| a choice from a list | `device.controller_mode`, `controls.layout` |
| an absolute path on the device | `folders.*` |

## Adding a setting

A new shared setting, such as the planned display settings, needs one change in each of the three
features:

| feature | change | code? |
|---|---|---|
| declaring (this doc) | one entry in `settings.yaml`, and its default in `defaults.yaml`, or in a chipset profile for a value that depends on the chipset | no |
| knowing ([scanning.md](scanning.md)) | a line in each app's mapping, pointing at a key in that app's stored list. The lists already hold every setting, so nothing is rescanned. An app without such a key gets no line, and `plan` says so | no |
| writing ([writing.md](writing.md)) | nothing, unless the value needs an encoding no app uses yet. Then that one encoder is added ([writing.md](writing.md#encoders-and-formats)) | only a new encoder |

A test enforces this. It defines a made-up shared setting in test data only, and maps it for a fake
app. It then checks that the setting is validated, shown by `reap config show`, planned and written.
If adding a setting ever needs code outside an encoder, that test fails.

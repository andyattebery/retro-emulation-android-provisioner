# Configuration

reap merges two sources into a single resolved config for each device:

- **Built-in data,** which ships with reap. See [defaults.md](defaults.md).
- **Your `config.yaml`,** in the workspace. See [cli.md](cli.md#workspace).

This doc covers how they are merged, how a device is matched, how a merged config is checked, and
every key.

## The waterfall

Seven tiers, applied in order. Each one overrides the tiers above it:

| tier | source | applies to |
|---|---|---|
| 1 | built-in defaults | every device |
| 2 | built-in chipset profile | devices in that chipset family |
| 3 | built-in model profile | devices of that model |
| 4 | `config.yaml`, top level | every device |
| 5 | `config.yaml` profiles matched by chipset | devices in that family |
| 6 | `config.yaml` profiles matched by model | devices of that model |
| 7 | `config.yaml` profiles matched by serial | that one device |

Two rules produce this order:

- **Yours beat built-in.** Any user tier (4–7) overrides any built-in tier (1–3).
- **Specific beats general.** Within the built-in tiers and within the user tiers, chipset < model < serial.

The systems that a [system set](#system-sets) turns on come between tiers 3 and 4.

When several of your profiles match at the same tier, they apply in file order, so the later one wins.
A device can match at most one built-in model profile. If two match, the built-in data is wrong and
reap stops with an error.

## Matching a device

reap reads these properties with `adb shell getprop`:

| match key | property | compared |
|---|---|---|
| `chipset` | the chipset family that `ro.soc.model` belongs to (see below) | family name, exact |
| `model` | `ro.product.model` | exact |
| `manufacturer` | `ro.product.manufacturer` | exact; only narrows a `model` match |
| `codename` | `ro.product.device` | exact; only narrows a `model` match |
| `serial` | `ro.serialno` | exact |

A `match:` block matches a device when every key in it equals the device's value. Its tier is set by
the most specific key it uses: `serial` beats `model` (with `manufacturer` or `codename` alongside
it), which beats `chipset`. A profile with both `chipset` and `model` is therefore a model-tier profile
that also requires that chipset.

The serial is `ro.serialno`, not the ADB connection id. Under wireless debugging the connection id is
`ip:port` and changes from one session to the next. A serial of letters and digits can go unquoted, and
one written with leading zeros, such as `00123456`, is kept as written. Quote any other serial.

## Chipset families

A chipset family is a name such as `snapdragon_8_gen_2`. It stands for every part number built from
the same silicon:

- retail (SM8550)
- IoT (QCS8550)
- gaming bins (SG8275, sold as G3x Gen 2).

The `chipsets:` table lists each family's part numbers:

- A device belongs to the family whose `soc_models` contains its `ro.soc.model`, compared without
  regard to case.
- A part number may appear in only one family. Listing it in two is an error.
- An SoC that isn't listed belongs to no family, and no chipset tier applies. `reap devices` shows it
  as "no family", and `reap config show` prints a warning.
- `ro.soc.model` exists on Android 12 and later. All four target models report it
  ([devices.md](devices.md#recorded-properties)).

**`chipsets:` is read only from tier 1 (built-in) and tier 4 (your top level)**, and it is read before
any device is matched. You can add a family or more part numbers at your top level. Your part numbers
add to the family's own, so give only the new ones: with `chipsets: {snapdragon_865: {soc_models: [SM9999]}}`, SM8250 is still in the
family. A built-in number can't be taken out; to undo what its family's built-in profile sets, set your own values. A part number you
add to a family with a built-in profile brings what that profile sets, its [system set](#system-sets) included. No profile,
built-in or yours, can change the table. *Why:* if one could, it could change which chipset profiles
match the device, which is circular.

## Merging

- **Maps** merge key by key.
- **Scalars and lists** are replaced whole by the higher tier, all but the list in the next line.
- **A chipset family's `soc_models`** adds up: your numbers join the built-in ones. *Why:* replacing it would put every handheld
  whose number you left out in no family, and take away the systems and settings the family's profile gives it.
- **`controller` and `screen`,** a model's facts, are replaced whole too: each is one device's record.
- **A look in `shaders:`** merges as a map, so a tier can give one number of it. A tier that gives the look `presets`
  starts it afresh: what the tiers below gave that name is dropped. Otherwise `shaders: {crt: {presets: [crt/crt-royale]}}`
  would keep the built-in numbers, which that preset doesn't have ([settings.md](settings.md#shaders)).
- **`apps.esde.theme`** merges as a map, so a tier can give one choice of it. A tier that names another theme than the tiers below starts
  it afresh: their choices are the other theme's ([settings.md](settings.md#es-des-theme)).

So setting `systems.nintendo_snes.enabled: true` keeps the `emulator` and `core` that the lower tiers
chose. To undo a lower tier's value, set your own value. There is no "unset". A setting that should do
nothing takes the value `none` ([settings.md](settings.md#the-settings)).

**`systems` is a map, not a list.** *Why:* a list can only be replaced whole, so a tweak in one
profile would have to repeat the entire list.

## System sets

`system_set` picks a named list of systems to turn on ([defaults.md](defaults.md#system-sets) has the sets), or `none`. The
built-in chipset profiles pick one ([defaults.md](defaults.md#chipset-profiles)), and you can at any of your tiers.

1. The highest tier that has a `system_set` picks the set. Picking another replaces it whole.
2. The set turns its systems on, above the built-in tiers (1–3) and below yours (4–7). It changes `enabled` and nothing else.
3. So your own `systems.<system>.enabled`, at any of your tiers, beats the set, even one that a more specific tier of yours picked.

*Why:* `system_set` is for the bulk and a system's own line for an exception. An exception holds wherever you write it.

```yaml
# the set, plus Wii and less Xbox
systems:
  nintendo_wii: {enabled: true}
  microsoft_xbox: {enabled: false}
```

```yaml
# only the SNES, on a device whose chipset profile picks a set
system_set: none
systems:
  nintendo_snes: {enabled: true}
```

```yaml
# the set, on a device whose chipset has no built-in profile
system_set: up-to-sixth-gen
```

The sets are reap's own: a config picks one and can't define one. A list of your own is a `systems:` block, at the top level or in
a profile.

## Validation

reap validates each tier and each device's merged result before doing anything:

- **Unknown keys:** an unknown key at any level is an error. reap suggests the closest valid key
  ("did you mean `emulator`?"). For `obtainium.install`, which is now `apps.obtainium.install`, and
  `settings.folders.bios`, now `settings.folders.system_files`, it suggests the new key. For `pack.variant`, it
  says that the pack has shipped one file since `v8.0.0` and that the key should be removed
  ([pack.md](pack.md#releases)).
- **Repeated keys:** a key written twice in the same map is an error. Plain YAML would keep the last
  one and silently drop the others.
- **YAML that can't be read** is an error that gives the file, the line and the column, and never the line's text, since a
  password may be on it.
- **A value without quotes stays on one line.** YAML would join the next line to it where that is indented further, and a key with no
  space after its colon would vanish into the value above it.
- **A name reap doesn't know** is shown only where it has a value and holds no `:` or `=`: after a slip with a colon, YAML takes a password
  for a name, or for the end of one. Under `accounts:` it is never shown. The message gives the closest name reap knows.
- **One of GitHub's tokens,** told by how it starts (`ghp_`, `github_pat_`), is taken out of each of these errors, wherever a slip has put it.
- **Types:** a true/false value must be `true` or `false`. These must be text, so quote one that
  YAML would read as a number: the names of apps, cores and chipset families, a profile's `name`,
  `emulator`, `core`, `package`, `pack.version` and `extra_apks.dir`.
- **References:**
  - `systems.<system>.emulator` must be a name under `apps`.
  - `systems.<system>.core` must be a name under `cores`, and is required when the emulator is `retroarch`. With
    any other emulator it is **ignored**, and `config show` marks it `(unused)`. *Why:* merging keeps
    the built-in `core` when you change only `emulator`, and there is no "unset", so treating it as an
    error would make every switch away from RetroArch fail.
- **System IDs:** a system ID must be one of the 49 in [defaults.md](defaults.md#systems).
- **System sets:** `system_set` is `none` or the name of a set in [defaults.md](defaults.md#system-sets), and reap suggests the
  closest one, or lists them.
- **Allowed values:** `pack.version` is `latest` or a release tag.
- **`profiles:`**
  - each needs a unique `name` and a `match:` with at least one key;
  - none may contain `chipsets` or `profiles`.
- **`apps.<app>.source`:** only the built-in data may use it (see the key reference). In
  `config.yaml` it is an error, because apps outside the pack belong in `extra-apks/`.
- **Where an app comes from:** once the tiers merge, each app needs a `pack_id`, a `source` or a
  `package`. A `package` alone means the app comes only from `extra-apks/` ([install.md](install.md#wanted-apps)),
  as ES-DE's built-in entry does. With none of the three, the error says `needs a pack_id, a source, or a
  package (for an app that comes only from extra-apks/)`. A `pack_id` that isn't a package name needs a
  `package` too.
- **Settings:** each key and value under `device:`, `settings:`, `apps.<app>.settings`,
  `cores.<core>.settings` and `systems.<system>.settings` is checked against reap's settings
  ([settings.md](settings.md#how-a-setting-is-defined)). `device` isn't allowed under an app's,
  a core's or a system's `settings`, because it applies to the whole handheld. The error says "device
  applies to the whole handheld, so it has no per-app, per-core or per-system value". `folders` isn't
  allowed under a core's or a system's: "a folder setting applies to an app or to every app; set it under
  settings or apps.<app>.settings".
- **Shaders:** in each tier, a look's name has a name's form and isn't `none`, it holds only `presets` and `parameters`,
  `presets` is a list of pack presets, one at least, and each parameter is a finite number. Once the tiers merge, every look has `presets`,
  and every `display.shader` value is `none` or a name in the table. A look one of your tiers touches is then checked
  against RetroArch's shader facts ([scanning.md](scanning.md#the-shader-pack)): each preset is in the pack and usable,
  and a pass of one of them declares each parameter id. Its presets are also walked as the one chain RetroArch would
  load, and each of these is an error that names the look, for a look of one preset too:
  - a parameter two passes declare with a different text, default, lowest, highest or step: RetroArch loads no pass
    of such a chain;
  - two passes, or a pass and a texture, that go by one name. A pass's name is its preset's `alias`, else its shader's
    `#pragma name`; its last frame goes by that name and `Feedback`, so a pass called `XFeedback` beside one called `X`
    fails as well;
  - two textures with one id that aren't the same file read the same way: RetroArch keeps the first;
  - a texture's id that is a parameter's too: a preset file gives both on one line;
  - more than 64 passes or 64 textures, of which RetroArch reads the first 64, or more than 1,024 parameters, which
    it refuses.

  The built-in looks aren't checked on each config load: a test holds them to the facts, and `plan` walks the chain of each look it
  writes.
  A number isn't checked against the parameter's range ([settings.md](settings.md#shaders)).
- **A `device.*` setting, a `folders.*` setting and a number a rule reads** each have a value once the tiers merge; one with
  no built-in default is an error naming it. Any other setting may have none, and reap then leaves it alone
  ([settings.md](settings.md#a-setting-with-no-default)).
- **An app's own keys:** `apps.<app>.raw` is checked against that app's stored scan
  ([scanning.md](scanning.md#the-two-files-for-each-app)), with the closest key suggested. An app with no
  stored scan takes no raw keys, nor does one whose mapping holds nothing but its review, since reap sets nothing in it (Obtainium).
  - A raw key names a file with its own keys and no per-core, per-folder, per-game or per-system scope, and
    nests the key path under it: `raw: {ppsspp.ini: {General: {FirstRun: false}}}`.
  - A list key matches by its number, so `Recent: {FileName2: …}` is PPSSPP's `Recent/FileName{n}`.
  - The value is checked by the key's type: `true` or `false` for a bool, a whole number for an int, a number
    for a float, one of the key's values for an enum, a list of text for a string set (empty allowed), and a
    text or a whole number for anything else.
    In a file that keeps one key per line (RetroArch's cfg, INI, ES-DE's `es_settings.xml`), text with a line
    break, such as a YAML block scalar (`|`), is refused. So is text that starts or ends with a space in an INI
    file, and a double quote in RetroArch's cfg, where the app would read another value.
    Hexadecimal digits must be text, so quote them, because YAML reads `0x1F` as a number. Likewise an
    unquoted `off`, `on`, `yes` or `no` reads as true or false, and a bare number or `0x…` as a number, so
    quote such a value when it is meant as text, such as an enum's `off`. Where the key takes text, one YAML read as true, false
    or a decimal is refused, and so is any unquoted number for an axis, whose sign it drops: `'+6'`.
  - A key the stored scan marks `secret` takes the name of a secret, never the value ([Secrets](#secrets)). What the name gives is
    checked against the rules above once it's looked up.
  - A bind in Flycast's file for the pad is an input as Flycast names it, `109` or `18+`, or different ones joined by commas;
    anything else is refused, since Flycast or reap couldn't read the file again.
  - Six kinds of key are refused ([settings.md](settings.md#an-apps-own-keys)): one that moves a folder reap has a setting
    for, the switch a look goes with, a theme's name or choice, a button an app's by-hand layout names, and any key of a binds file only the app writes,
    each with what to set instead; and one that names a folder or file only a pick grants.
- **A theme:** `apps.<app>.theme` is for an app whose mapping has a `theme` block, which is ES-DE alone
  ([settings.md](settings.md#es-des-theme)). In each tier it holds only `name`, `variant`, `color_scheme`, `font_size`, `aspect_ratio` and
  `transitions`, each text, so quote an aspect ratio; `name` is a folder's name, not a path, and not one the app passes over. Once the
  tiers merge, a choice needs a `name`. Whether the theme has the choice is checked against the theme, in `plan`.
- **An account:** `accounts.<name>` is one an app's mapping has a block for, and a name none has is refused with the ones there are
  ([settings.md](settings.md#accounts)). In each tier that names it, it has every part the mappings name, each a secret's form
  ([Secrets](#secrets)), and `none` goes for every part or for no part.
- **A core's options:** `cores.<core>.options` is checked in each tier against the core's stored options, and
  `systems.<system>.options`, once the tiers merge, against those of the core the system then runs on
  ([settings.md](settings.md#a-cores-options)). So a mistake in a system's options, in a profile that matches no connected device, shows only
  when such a device is connected, as one in its `core` does. An option of another core, or on a system that isn't on
  RetroArch, is **ignored**, and `config show` marks it `(unused)`, for the reason a leftover `core` is.
- **Paths on the device:**
  - `device.storage` must be an absolute path;
  - `settings.folders.*` and `apps.<app>.data_folder` are relative to it unless they start with `/`
    ([settings.md](settings.md#folders));
  - `settings.folders.roms` and `settings.folders.system_files` also take `card:` and a folder on the device's SD card, `card:ROMs`; every
    other path refuses it, with why, and so does an app's own key. On a device with no card, or with more than one removable volume, a merged config that has one is an
    error that names the key ([settings.md](settings.md#a-folder-on-the-sd-card));
  - `roms`, `saves` and `states` under `settings.folders` also take `none` in place of a path, in any case (`None`).
    `system_files` and `data_folder` refuse it: to keep an app's data where it is, leave `data_folder` out;
  - `data_folder` is accepted only for an app whose stored scan says its data folder can move, and the
    mapping may refuse a folder name the app treats specially, with the reason
    ([settings.md](settings.md#an-apps-data-folder)).
- **`library`** ([library.md](library.md#what-you-write)): `command` is text that splits into words as a shell splits a line, and
  isn't empty; `copy` is a list of kinds, none twice; `artwork` is `card` or `internal`; `keep_free` gives `card` and `internal` a number of GB, 0 or
  more. `systems.<system>.library` holds `set` alone, text: your copy tool, not reap, knows the names. Once the
  tiers merge, a config with a `command` and with `games` in `copy` needs a `settings.folders.roms` other than `none`.
- **`controller` and `screen`:** each is allowed only in a profile that matches by model or by serial, because it
  describes one model's pad or screens, or one unit's ([devices.md](devices.md#controllers)). Each is checked as
  the same block of a models file is ([scanning.md](scanning.md#the-facts)).

## Secrets

A secret key takes one of these, and nothing else:

| you write | reap takes the value from |
|---|---|
| `secret:<name>` | the entry `<name>` of `secrets.yaml` |
| `env:<NAME>` | the environment variable |
| `command:<command line>` | what the command prints, less one line ending |
| `none` | nowhere: reap leaves what the app has |

```yaml
# config.yaml
apps:
  retroarch:
    raw:
      retroarch.cfg:
        cheevos_username: secret:retroachievements_name
        cheevos_password: command:pass show retroachievements
```

```yaml
# secrets.yaml, beside config.yaml, never committed
retroachievements_name: example
```

- **Which keys are secret:** each part of an [account](settings.md#accounts); each key under `apps.<app>.raw` that the app's stored scan marks
  `secret` ([scanning.md](scanning.md#the-two-files-for-each-app)), which are passwords, tokens, stream keys, user names, and a few nicknames; and
  `obtainium.github_token` ([obtainium.md](obtainium.md#your-github-token)).
- **A value typed there is refused** when the config loads. The message names the key and the forms, and never the value. So is one of GitHub's tokens after
  `secret:`, `env:` or `command:`.
- **There is no space after the first colon:** YAML reads `secret: name` as a map. Quote a command line that holds `: ` or ` #`.
- **They merge like any value,** so a profile for one serial can name another secret, or `none` where a lower tier names one. An account's
  parts go together: a tier that names one gives them all.

**`secrets.yaml`** is a flat map of names to text.

- A name takes letters, digits, `_`, `-` and `.`.
- Every value is the text as you typed it: `0123` and `yes` need no quotes. A value does need them where YAML itself does: one
  that holds ` #` or `: `, that goes on over more than one line, or that starts with a mark such as `*`, `&`, `!`, `@` or `%`. reap refuses what it can see is cut short,
  but ` #` starts a comment, so `a #b` without quotes is `a`.
- A list, a map, a name twice, or a name with nothing after it is refused, by its line.
- **Where the workspace is in git, git has to ignore the file.** Otherwise reap refuses to read it, and names the line to add to
  `.gitignore`. A file git already tracks is refused too, whatever `.gitignore` says, and a link goes by the file it leads to. Where `git` isn't installed, reap can't ask
  and reads the file.

**A command** is split into words as a shell splits a line, with `~` for your home folder, and started with no shell: `|`, `$VAR`
and `>` mean nothing in it. It gets no input, and what it says on standard error is dropped, so a password manager has to ask on
the terminal itself or in a window of its own, or be unlocked first. One that fails is reported by its exit code alone: run it
yourself to see why. A command that prints the secret somewhere else is beyond reap.

**When a secret is looked up:** `plan`, `apply` and `by-hand` look each one up once in a run, and only for a device with the app that
needs it. `config show` looks up nothing, and nor does any other command, but `reap doctor` checks what it can without running a
command ([cli.md](cli.md#commands)).

**A secret that can't be looked up,** or that comes out empty, is a problem that names the key and where reap looked. That key isn't
written, nor is the rest of its account where it is a part of one, and all else is. An empty value is never written: it would clear the one in the app. A value the app's file can't hold, or one with a control
character in it, is a problem too, which names the key and the rule it breaks. A key reap can only say it can't write, such as
melonDS's `ra_token`, is looked up nowhere, and nor is `obtainium.github_token`, which reap can't hand over yet, but by `reap doctor`.

Where a secret goes from there, and what `plan` says of it, is in [writing.md](writing.md#secrets).

## `reap config show`

This prints a device's merged config. Each value is labelled with what set it: the tier and profile, or the system set. The
shape is shown below; the exact format is up to the implementation.

```
pack.version                       latest           built-in defaults
system_set                         up-to-sixth-gen  built-in chipset profile "snapdragon-8-gen-2"
systems.nintendo_ds.emulator       watermelonds     built-in defaults
systems.nintendo_ds.enabled        true             system set "up-to-sixth-gen"
systems.nintendo_wii.enabled       true             config.yaml top level
```

A family's part numbers name every tier that gave one: `built-in defaults + config.yaml top level`.

A system that a set turned on names the set, and the `system_set` row names the tier that picked it.

A model's facts are one row for each block: `controller` shows the model probed and its arrangements, `screen` the
model and each screen's size as held.

Beside a `display.resolution_scale` of `auto` is what it comes to on this device
([settings.md](settings.md#values-reap-works-out)): `auto (dolphin 1, flycast 2)` where several wanted apps share the value,
`auto (3)` for one app's own. What it gives a RetroArch core, and what `display.integer_scale` gives each system, isn't shown: `reap plan` says it beside each file
it changes.

A folder written with `card:` shows its path on this device and what you wrote: `settings.folders.roms  /storage/1234-ABCD/ROMs (card:ROMs)
config.yaml top level` ([settings.md](settings.md#a-folder-on-the-sd-card)).

A look is a row for its `presets` and one for each number, each with the tier that set it: `shaders.crt.parameters.sat
1.1  built-in model profile "rp-nova"`.

A built-in setting for one app, core or system shows `(unused)` where you set that setting for every app, since any value of
yours beats a built-in one ([settings.md](settings.md#overrides-for-one-app-core-or-system)).

A core's option is a row with the core's own word for its value: `cores.gambatte.options.gambatte_gb_colorization  disabled
config.yaml top level`. A system's that does nothing shows `(unused)`, with
the value as YAML read it ([settings.md](settings.md#a-cores-options)), and so does a built-in one for a system where you set that option for its core.

A secret key shows the name you gave it, which isn't the secret: `apps.retroarch.raw.retroarch.cfg.cheevos_password
secret:retroachievements  config.yaml top level` ([Secrets](#secrets)). So does a part of an account.

## Key reference

| key | type | default | meaning |
|---|---|---|---|
| `pack.version` | `latest` or a tag | `latest` | Which pack release to use ([pack.md](pack.md)). |
| `chipsets.<family>.description` | string | built-in | Shown in `reap devices`. |
| `chipsets.<family>.soc_models` | list of strings | built-in | Part numbers in this family; yours add to the built-in ones ([Merging](#merging)). |
| `system_set` | a set's name, or `none` | `none`; `up-to-sixth-gen` on the chipsets with a built-in profile | The systems turned on together ([System sets](#system-sets)). |
| `systems.<system>.enabled` | bool | `true` when the set has the system, else `false` | Install what this system needs. |
| `systems.<system>.emulator` | an app's name | [defaults.md](defaults.md#systems) | The app that runs this system. |
| `systems.<system>.core` | a core's name | [defaults.md](defaults.md#systems) | The RetroArch core. Only used when `emulator` is `retroarch`. |
| `systems.<system>.settings` | the keys of `settings` | none, but a shader for thirteen systems ([defaults.md](defaults.md#shaders)) | Settings for this system only ([settings.md](settings.md#overrides-for-one-app-core-or-system)). |
| `systems.<system>.options` | map: option, value | none | The options of the core the system runs on, for this system only ([settings.md](settings.md#a-cores-options)). |
| `systems.<system>.library.set` | a set's name, or `none` | your copy tool's own choice | Which of your library's sets of this system's games to copy; `none` for no games ([library.md](library.md#what-you-write)). |
| `accounts.<name>.<part>` | `secret:<name>`, `env:<NAME>`, `command:<command line>` or `none` | none: each app keeps its own | An account of yours, for each app that takes it: `accounts.screenscraper` has `username` and `password` ([settings.md](settings.md#accounts)). |
| `apps.<app>.pack_id` | string | built-in | The pack entry's `id`. |
| `apps.<app>.package` | string | `pack_id` when that is a package name | The Android package the APK must have ([install.md](install.md#package-identity)). With no `pack_id` or `source`, the app comes only from `extra-apks/`. |
| `apps.<app>.source` | Obtainium-format entry | built-in only | For an app that isn't in the pack. Only Obtainium itself uses it. |
| `apps.<app>.install` | bool | `false` (`true` for Obtainium) | Install even when no enabled system uses this app. |
| `apps.<app>.hold` | bool | `false` | Never upgrade this app. |
| `apps.<app>.settings` | the keys of `settings` | none | Settings for this app only ([settings.md](settings.md#overrides-for-one-app-core-or-system)). |
| `apps.<app>.raw` | map: file, then key path | none | The app's own keys ([settings.md](settings.md#an-apps-own-keys)). `reap config keys <app>` lists them. A secret one takes `secret:<name>`, `env:<NAME>`, `command:<command line>` or `none` ([Secrets](#secrets)). |
| `apps.esde.theme.name` | a theme's folder name | none: ES-DE keeps its own | The theme ES-DE uses, which reap puts on the device where it can ([settings.md](settings.md#es-des-theme)). |
| `apps.esde.theme.<choice>` | a name the theme declares | none: ES-DE keeps its own | `<choice>` is `variant`, `color_scheme`, `font_size`, `aspect_ratio` or `transitions`; the last two also take `automatic` ([settings.md](settings.md#es-des-theme)). |
| `apps.<app>.data_folder` | path, relative to `device.storage` unless it starts with `/` | none | The app's own data folder, for an app that lets it move ([settings.md](settings.md#an-apps-data-folder)). |
| `cores.<core>.builds` | list of `{id, min_gles}` | `[{id: <core>}]` | Buildbot builds, in order of preference ([retroarch.md](retroarch.md#build-choice)). |
| `cores.<core>.settings` | the keys of `settings` | none | Settings for this core only. |
| `cores.<core>.options` | map: option, value | none | The core's own options, by its names and words for them ([settings.md](settings.md#a-cores-options)). `reap config options <core>` lists them. |
| `extra_apks.dir` | path | `extra-apks` | Relative to the workspace ([install.md](install.md#extra-apks)). |
| `obtainium.import` | bool | `true` | Send the import link to Obtainium. |
| `obtainium.github_token` | `secret:<name>`, `env:<NAME>`, `command:<command line>` or `none` | none | The GitHub token for Obtainium's own update checks ([Secrets](#secrets), [obtainium.md](obtainium.md#your-github-token)). reap can't hand it over yet. |
| `library.command` | a command line | none | How to start your copy tool. Without it reap asks and copies nothing ([library.md](library.md#what-you-write)). |
| `library.copy` | list of `games`, `system_files`, `artwork` | all three | The kinds to copy; `[]` for none. |
| `library.artwork` | `card` \| `internal` | none: where ES-DE keeps it | The storage ES-DE's artwork is on ([library.md](library.md#where-the-artwork-goes)). |
| `library.keep_free.<storage>` | GB | `10` | What a copy leaves free; `<storage>` is `card` or `internal` ([library.md](library.md#space)). |
| `updates.apps` | bool | `true` | Upgrade installed apps when a higher versionCode resolves. |
| `updates.cores` | bool | `true` | Re-sideload a core when its buildbot CRC changes. |
| `device.controller_mode` | `xbox` \| `retro` | `xbox` | The handheld's controller arrangement ([settings.md](settings.md#controls)). |
| `device.storage` | absolute path | `/storage/emulated/0` | The storage the folders live on; every relative folder is under it ([settings.md](settings.md#folders)). |
| `settings.hotkeys.<action>` | a button, or `none` | the default scheme ([defaults.md](defaults.md#settings)) | `<action>` is `modifier`, `menu`, `save_state`, `load_state`, `fast_forward`, `exit` or `show_fps` ([settings.md](settings.md#hotkeys)). |
| `settings.controls.layout` | `xbox` \| `nintendo` | `xbox` | Which way round apps take the four face buttons ([settings.md](settings.md#controls)). |
| `settings.controls.on_screen` | `shown` \| `hidden` | none: each app keeps its own | Whether apps draw their touch controls: an emulator's over the game, ES-DE's over its menus ([settings.md](settings.md#controls)). |
| `settings.folders.<name>` | path, relative to `device.storage` unless it starts with `/`; for `roms` and `system_files` also `card:<folder>`; or `none`, except for `system_files` | the default scheme | `<name>` is `roms`, `system_files`, `saves` or `states` ([settings.md](settings.md#folders)). |
| `settings.display.<name>` | by name ([settings.md](settings.md#the-settings)) | the default scheme, or none | `<name>` is `aspect`, `integer_scale`, `integer_scale_share`, `filter`, `backend`, `resolution_scale`, `resolution_target`, `resolution_scale_max` or `shader` ([settings.md](settings.md#display)). |
| `shaders.<name>.presets` | a list of pack presets | built in for five looks ([defaults.md](defaults.md#shaders)) | The presets a look loads, in the order their passes run, each by its path in RetroArch's shader pack ([settings.md](settings.md#shaders)). |
| `shaders.<name>.parameters.<id>` | number | the presets' own, but for `crt`'s two | A number for one of the look's parameters. |
| `profiles[].name` | string | — | A name for this profile. `config show` names it, and for a profile that matches by serial, `reap -d <name>` selects that device. |
| `profiles[].match` | map | — | The keys described under [Matching a device](#matching-a-device). |
| `profiles[].controller` | controller facts | built in for the target models, from `data/models/` ([defaults.md](defaults.md#model-profiles)) | A model's pad: its arrangement switch, and in each arrangement its identity and what each slot sends ([devices.md](devices.md#controllers); the fields are in [scanning.md](scanning.md#the-facts)). Only in a profile that matches by model or serial. |
| `profiles[].screen` | screen facts | built in for a target model that has been read, from `data/models/` ([defaults.md](defaults.md#model-profiles)) | A model's built-in screens: each one's size as held, its panel and its refresh rates ([devices.md](devices.md#screens); the fields are in [scanning.md](scanning.md#the-facts)). Only in a profile that matches by model or serial. |
| `profiles[].<any key above except chipsets, profiles>` | — | — | Values for the devices it matches. |

A string counts as a package name when it has the Java package form: two or more dot-separated
segments, each starting with a letter. RetroArch's pack id `487343354` isn't one, so its catalog entry
sets `package` explicitly.

## Worked example: the Thor

**Built-in data** (tiers 1–3):

```yaml
# tier 1, built-in defaults (excerpt)
pack: {version: latest}
system_set: none
systems:
  nintendo_ds:     {enabled: false, emulator: watermelonds}
  nintendo_switch: {enabled: false, emulator: eden}
  nintendo_3ds:    {enabled: false, emulator: azahar}
# tier 2, built-in chipset profile "snapdragon-8-gen-2"
system_set: up-to-sixth-gen                  # the DS is in it; the Switch and the 3DS aren't
settings: {display: {resolution_scale: auto, resolution_target: 1.5, resolution_scale_max: 4}}  # and two apps' own (defaults.md)
# tier 3, built-in model profile "thor": no settings, only its model's facts (data/models/thor.json); it marks the Thor as a target model
```

**Your `config.yaml`** (tiers 4–7):

```yaml
systems:
  sony_playstation_portable: {enabled: false}  # tier 4: every device
profiles:
  - name: sd8g2
    match: {chipset: snapdragon_8_gen_2}
    systems:
      nintendo_switch: {enabled: true}       # tier 5: only on capable silicon
  - name: thor
    match: {model: "AYN Thor"}
    systems:
      nintendo_3ds: {enabled: true}          # tier 6: two screens suit the 3DS
  - name: my-thor
    match: {serial: "<this unit's ro.serialno>"}
    apps:
      eden: {hold: true}                     # tier 7: freeze Eden on this unit
```

**What `reap config show -d my-thor` reports:**

```
system_set                                 up-to-sixth-gen  built-in chipset profile "snapdragon-8-gen-2"
systems.nintendo_ds.enabled                true             system set "up-to-sixth-gen"
systems.nintendo_ds.emulator               watermelonds     built-in defaults
systems.sony_playstation_portable.enabled  false            config.yaml top level
systems.nintendo_switch.enabled            true             config.yaml profile "sd8g2" (chipset)
systems.nintendo_switch.emulator           eden             built-in defaults
systems.nintendo_3ds.enabled               true             config.yaml profile "thor" (model)
systems.nintendo_3ds.emulator              azahar           built-in defaults
apps.eden.hold                             true             config.yaml profile "my-thor" (serial)
```

`AYN Thor` is the Thor's `ro.product.model` ([devices.md](devices.md#recorded-properties)). The serial is
a placeholder, because every unit has its own.

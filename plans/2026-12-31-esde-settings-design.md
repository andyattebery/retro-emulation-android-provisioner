# Configuring ES-DE: its theme, your ScreenScraper account, and the rest: design view

**Status:** proposed 2026-12-31. Nothing is built. The decisions at the end are the user's and aren't made yet.
**Facts behind it:** `tasks/2026-12-31-esde-settings-research.md` (reap's code and stored scan, ES-DE's source at v3.5.0
by file and line, ES-DE's theme list). Section numbers below as "research 3" point there.

## What it is for

Today reap sets three things in ES-DE: the emulator for each system, two keys for the controls, and where the artwork
is. The theme and the scraper's account are typed on each handheld.

After this, a config says which theme ES-DE uses and which of its looks, and names your ScreenScraper account without
holding it. `reap plan` shows the changes; `reap apply` puts the theme on the handheld and writes the settings.

Three things are in the way today (research 6):

1. **A password has nowhere to live.** A secret key's value sits in `config.yaml`, which you may commit. And the copy
   reap keeps of a file before it first changes it holds an account typed on the device, in the clear.
2. **ES-DE undoes a theme that isn't there.** It replaces `Theme` with `linear-es-de` and saves that. reap would write
   the name again on every run.
3. **reap knows ES-DE's 203 keys by name and type only.** No choices, no names: a mistyped region is written as typed.

## What is general, and what is ES-DE's

| general: every app | ES-DE's |
|---|---|
| a secret is named in the config, never written there (piece 1) | two lines of its mapping for the account (piece 2) |
| the `secret` value type, and an `accounts` group of settings (piece 2) | a `theme` block in its mapping, and the reader of its theme folders (piece 3) |
| a file whose keys are left when you change them on the device (piece 4): a switch per file, on for ES-DE's first | that switch, on for `es_settings.xml` |
| `reap config keys <app>`: an app's keys with their choices (piece 7) | its scanner reading its menus (piece 7) |

**Not covered: RetroAchievements.** It is the other account reap's apps have. Only RetroArch holds a password for it;
Dolphin, Flycast, PPSSPP and melonDS hold a user name and a token their own login makes (research 4), so for those it is
a login by hand. Piece 1 already lets `cheevos_username` and `cheevos_password` be RetroArch's own keys with a named
secret. An `accounts.retroachievements_*` setting waits for its own design.

## The pieces

| # | piece | what it does |
|---|---|---|
| 1 | **Secrets by name** | a secret key takes `secret:<name>`, `env:<NAME>` or `command:<…>`; the value never reaches `config.yaml`, a printed line, `state.json` or a kept original |
| 2 | **The account** | `settings.accounts.screenscraper_username` and `_password`, written to ES-DE's two keys |
| 3 | **The theme, selected** | `apps.esde.theme`: its name and its choices, checked against the theme itself; written only once the theme is on the device |
| 4 | **What you change on the device stays** | for `es_settings.xml`: reap writes a value the first time and when you change it in the config, and leaves one you changed in ES-DE since |
| 5 | **The theme, copied** | a theme folder on your computer goes to ES-DE's `themes/` |
| 6 | **The theme, fetched** | a theme named in ES-DE's own theme list is downloaded to your computer first |
| 7 | **ES-DE's menus, read** | each key's choices, its name on screen and its menu; `reap config keys esde` lists them |

## The flow

```
reap plan
  └─ settings, for ES-DE:
       1. es_settings.xml found?  ── no: its first run asks you to choose two folders ─► listed; the rest follows on the next run
       2. the account: each named secret looked up (secrets.yaml, the environment, or a command)
            ├─ can't be looked up ─► a problem naming the key and where it looked; that key isn't written
            └─ compared in memory with the file ─► `(none) -> (secret)`, `(another) -> (secret)`, or nothing
       3. the theme: is a folder of that name on the device?   (two folders adb can list; `linear-es-de` ships in the app)
            ├─ yes ─► its capabilities.xml read; each choice checked; the keys listed old -> new
            ├─ no, and themes/<name>/ is on your computer (piece 5) ─► `copy theme`, then the keys
            ├─ no, and ES-DE's list has it (piece 6) ─► `fetch theme`, `copy theme`, then the keys
            └─ no ─► by hand: download it in ES-DE; its keys wait, and `plan` says so
       4. each key of es_settings.xml: on the device as wanted? changed there since reap wrote it? (piece 4)

reap apply
  apps ─► grants ─► cores ─► library files ─► settings ─► …
                                                 └─ ES-DE: fetch and copy the theme ─► close ES-DE ─► write es_settings.xml ─► read back
```

The theme is copied before ES-DE's file is written, and the theme's keys are written only if the copy ended well.

## What you write

```yaml
# config.yaml
settings:
  accounts:
    screenscraper_username: secret:screenscraper_username
    screenscraper_password: secret:screenscraper_password

apps:
  esde:
    theme:
      name: art-book-next-es-de      # the theme's folder name, as ES-DE's list and its `Theme` key have it
      variant: <one of the theme's>  # each of these five is optional
      color_scheme: dark
      font_size: medium
      aspect_ratio: automatic
      transitions: automatic
    raw:
      es_settings.xml:               # everything else, by ES-DE's own key names, as today
        ScraperRegion: us
        StartupSystem: snes
```

```yaml
# secrets.yaml, beside config.yaml, never committed
screenscraper_username: …
screenscraper_password: …
```

### A secret's three forms

| you write | reap takes the value from |
|---|---|
| `secret:<name>` | the entry `<name>` of `secrets.yaml` in the workspace: a flat map of names to text |
| `env:<NAME>` | the environment variable |
| `command:<command line>` | what the command prints, less one line ending: a password manager's own command line |

- **Where it is accepted:** any key the stored scan marks `secret` under `apps.<app>.raw` (38 keys across eight apps
  today), and any reap setting of the `secret` type.
- **The value itself is refused there** when the config loads, with the three forms in the message and never the
  value (decision 1).
- **A user name is a secret too,** as the scans already mark it.
- **Like any value, it merges through the tiers:** a serial profile can name another account.
- **It is looked up in `plan` and `apply`,** only for an app this device has, once per run. `reap config show` prints
  the name (`secret:screenscraper_password`), which says where the value comes from and isn't secret.

### The theme

- **`name`** is the folder's name. It is the one thing checked only against the device, your `themes/` folder and
  ES-DE's list: a name found in none is a problem that names the three.
- **The five choices** take the names the theme itself declares in its `capabilities.xml`, plus `automatic` for
  `aspect_ratio` and `transitions`. reap reads that file from wherever it finds the theme: the device, your computer, or
  its stored scan for `linear-es-de`. A name the theme hasn't got is a problem that lists the theme's own; that key
  isn't written and the others are. A variant the theme marks as not selectable is refused the same way.
- **The names in ES-DE's theme list are not these.** The list says `Grid Covers`; the theme's file says the name the key
  takes. So a choice is never checked against the list.
- **`Theme` and the five choice keys are refused under `raw`,** with a pointer here, as `video_shader_enable` is for a
  look: written alone, they would skip the check that the theme is there. `ThemeLanguage` and `ThemeVariantTriggers`
  stay ES-DE's own keys.
- **It merges through the tiers,** so a model's profile can give one handheld another variant.

### Everything else: ES-DE's own keys

Nothing new to type. `apps.esde.raw.es_settings.xml.<Key>` takes each of the file's keys today. Piece 7 makes it
checked and discoverable:

```
$ reap config keys esde region
es_settings.xml  ScraperRegion   Scraper > Other settings: Region   eu (default), jp, us, ame, asi, wor, au, br, …
```

## What `plan` and `apply` show

An example; the sizes are made up.

```
  fetch theme      esde           art-book-next-es-de      from ES-DE's theme list (github.com/…)
  copy theme       esde           art-book-next-es-de      -> ES-DE/themes   (318 MB, 4,180 files)
  set              esde           es_settings.xml          Theme                          'linear-es-de' -> 'art-book-next-es-de'   (apps.esde.theme)
  set              esde           es_settings.xml          ThemeColorScheme               '' -> 'dark'   (apps.esde.theme)
  set              esde           es_settings.xml          ScraperUsernameScreenScraper   (none) -> (secret)   (accounts.screenscraper_username)
  set              esde           es_settings.xml          ScraperPasswordScreenScraper   (another) -> (secret)   (accounts.screenscraper_password)
  set              esde           es_settings.xml          ScraperRegion                  'eu' -> 'us'   (apps.esde.raw)
```

What else can appear:

| line | when |
|---|---|
| `by hand  esde  theme: Main menu > UI Settings > Theme downloader: download <name>` | the theme is nowhere reap can get it. Listed on every run until its folder is on the device, and pending, so `apply` exits 2 |
| `esde: its theme's settings wait for <name> to be on the device` | a note beside that line |
| `esde: <name> has no variant 'grid'; it has: …` | a problem; that key isn't written |
| `esde: es_settings.xml ScraperPasswordScreenScraper: secrets.yaml has no screenscraper_password` | a problem; that key isn't written, the rest are |
| `esde: es_settings.xml ThemeColorScheme is 'light' on the device and 'dark' in your config; left as set on the device` | a note, with piece 4 |

A second `plan` lists nothing once the theme is there and the keys hold their values.

## Secrets (piece 1)

### Where a value can and can't be

| place | today | after piece 1 |
|---|---|---|
| `config.yaml` | the value | a name; the value is refused |
| `secrets.yaml` | doesn't exist | the value. Never committed: reap refuses to read it while git tracks it, where the workspace is in git and `git` is installed |
| `reap config show` | `(secret)` | the name |
| `plan`, `apply`, `by-hand` | `(secret)` on both sides | `(none)`, `(another)` or nothing on the left; `(secret)` on the right |
| an error in a YAML file | prints the line (backlog line 988) | the file, the line number and the column; never the text. For `config.yaml` too |
| `state.json` | a by-hand line records `(secret)` | the same; with piece 4, a salted slow hash of the value last written, to tell a changed config from a changed device |
| the original kept before a file's first change | the whole file, so an account typed on the device is on the computer in the clear | the file with each secret key's value emptied |
| the staged copies | one under `var/tmp`, one beside the file on the device, each removed after use | the same |
| the device's own file | ES-DE keeps both in the clear in `es_settings.xml`, in shared storage | the same: it is ES-DE's format |
| a command's output | none | read from the command's standard output only; an error names the command's exit code and nothing it printed |

### How "already set" is told from "different"

reap reads the file over adb, looks the wanted value up, and compares the two in memory. Equal: no line. The file has
none: `(none) -> (secret)`. It has another: `(another) -> (secret)`. Nothing else about either value is printed.

### A device that already has an account typed in

- **Your config names none:** reap leaves it, as it leaves every setting nobody sets.
- **Your config names the same one:** nothing is listed.
- **Your config names another:** `plan` lists `(another) -> (secret)` and `apply` writes yours. With piece 4, that is
  the first time only: an account you type in ES-DE after that is left, and `plan` says the two differ.
- **The kept original** of `es_settings.xml` has the account's two values emptied. Putting the original back by hand
  therefore doesn't restore an account typed on the device.

## The theme (pieces 3, 5, 6)

### Where a theme is, and where reap puts one

ES-DE looks in three folders (research 3):

| folder | what is there | adb |
|---|---|---|
| inside the app | the themes that ship with it: `linear-es-de`, which the source falls back to | can't list it |
| `themes/` in ES-DE's data folder | themes "manually added", in ES-DE's guide's words | reads and writes, as it does ES-DE's gamelists |
| `Android/data/org.es_de.frontend/files/themes` | what ES-DE's downloader cloned | reads; a file adb made there the app can't change |

- **reap looks in the second and third,** and takes `linear-es-de` as there.
- **reap copies into the second.** It is where ES-DE's guide says to put a theme by hand, and where adb's files are
  like any other.
- **Staged, then named:** the folder is pushed as `<name>.reap-tmp` and renamed when whole, so ES-DE never sees half a
  theme under its name. A stopped copy leaves only the staged folder, which the next run removes and starts again.
- **Never over a theme that is there,** in either folder. reap doesn't update or replace a theme. To take a newer one,
  remove the folder on the device and run `apply`.
- **ES-DE's downloader doesn't know a theme reap copied.** It lists it as not downloaded. Downloading it there too
  makes a second copy in the third folder; ES-DE loads one of them, and which isn't worked out here.

### Against "Not doing"

`docs/spec.md` rules out "Downloading ROMs, BIOS, keys or firmware". A theme is none of the four. Its author publishes
it for download, ES-DE's own downloader fetches it from the same address, and reap redistributes nothing: it is what a
core is to RetroArch. So piece 6 changes no line of "Not doing"; the feature text would say that reap fetches a theme
from the list ES-DE's downloader uses.

### The three ways, each building on the one before (decision 3)

| | reap does | you do | adds |
|---|---|---|---|
| **selected** (piece 3) | checks the theme is there, checks its choices, writes its keys | download it in ES-DE on each handheld, once | the reader of theme folders and `capabilities.xml` |
| **copied** (piece 5) | also copies `themes/<name>/` from your workspace | get the theme onto your computer, once | a copy of a few hundred MB over adb, a check for room |
| **fetched** (piece 6) | also downloads it by name from ES-DE's list | nothing | a fetch of the list and of the repository's archive over HTTPS, a cache under `var/`, and code for each host the list uses |

Piece 6's limits: 79 of the list's 80 themes are on `github.com` and one on `gitlab.com`. `modern-es-de` and
`slate-es-de`, which Android builds are offered from `git.es-de.org`, are on a host reap hasn't fetched from; the
piece's plan finds out, and a host it can't fetch from is a problem that says to use `themes/`. reap fetches the
branch's head once and keeps it; it doesn't look for a newer one.

## What you change on the device (piece 4, decision 4)

Today every key of a file reap writes is put back at each `apply`. Shader presets and core options are the two
exceptions, by your answers of 2026-12-24 and 2026-12-25. ES-DE's look is tuned in ES-DE's own menu, so this design
proposes the same for its settings file.

For a value you typed in the config:

| the device has | reap last wrote | `plan` |
|---|---|---|
| the config's value | anything | nothing |
| another | nothing yet | writes the config's: the first time |
| another | the config's value | **leaves it,** and notes what differs: you changed it in ES-DE |
| another | another than the config's | writes the config's: you changed the config |

- **A value nobody typed** (a built-in default reaching `InputSwapButtons`, say) goes only over ES-DE's default or
  reap's own last write, as for core options.
- **`MediaDirectory` is always reap's:** the artwork copy depends on it.
- **The emulator for each system** is in the gamelists, not this file, and stays as today.
- **A secret** is recorded as a salted slow hash, which is enough for the second and third rows.
- **To put the config's value back,** set it in ES-DE, or change it in the config.
- **How it is built:** the record core options have, made to serve a file's keys, with a switch per file in the app's
  mapping. On for `es_settings.xml` alone. Turning it on for another app's file is the follow-up already in the backlog
  (line 506).

## A new device

ES-DE makes `es_settings.xml` after its setup, where you choose its data folder and its ROM folder. Until then:

| run | reap can | waits |
|---|---|---|
| first `apply` | install ES-DE from `extra-apks/`, grant its storage access, make the folders, list the two folders to choose | the account, the theme and every key: the file isn't there, and the data folder isn't known |
| you | open ES-DE and choose the two folders | |
| second `apply` | fetch and copy the theme, write the account, the theme's keys and the rest, with ES-DE closed | nothing |

That is the two runs a new handheld takes today; this design adds no third. Writing a settings file before ES-DE's
first run isn't proposed: whether its setup keeps a file that is already there isn't known, and reap finds the data
folder by that very file.

## File shapes

**`secrets.yaml`** (yours, in the workspace): a map of names to text. Anything else in it is refused.

**`src/reap/data/settings.json`**, two lines and one new type:

```json
  "accounts.screenscraper_username": {"type": "secret"},
  "accounts.screenscraper_password": {"type": "secret"},
```

**`src/reap/data/apps/esde.yaml`**, added:

```yaml
settings:
  accounts.screenscraper_username: {route: file, file: es_settings.xml, key: ScraperUsernameScreenScraper, encoder: text}
  accounts.screenscraper_password: {route: file, file: es_settings.xml, key: ScraperPasswordScreenScraper, encoder: text}
theme:
  file: es_settings.xml
  name: Theme
  choices: {variant: ThemeVariant, color_scheme: ThemeColorScheme, font_size: ThemeFontSize, aspect_ratio: ThemeAspectRatio, transitions: ThemeTransitions}
  folders: [themes, downloaded_themes]     # places in the stored scan; a copy goes to the first
  describes: capabilities.xml
  by_hand: "Main menu > UI Settings > Theme downloader"
  list: https://gitlab.com/es-de/themes/themes-list      # piece 6
kept_on_device: [es_settings.xml]                         # piece 4
```

**`esde.scan.json`**, added by the scanner (the `format` number doesn't move before reap's first release):

- two places, `themes` (under the data folder) and `downloaded_themes` (under the app's external files folder), read
  from `ThemeData.cpp` and `GuiThemeDownloader.cpp`;
- `themes`, the themes in the source tree with what each `capabilities.xml` declares, and which one the source falls
  back to:
  `{"fallback": "linear-es-de", "bundled": {"linear-es-de": {"variants": [{"name": "textlistWithVideos", "selectable": true}, …], "color_schemes": ["dark", …], "font_sizes": […], "aspect_ratios": […], "transitions": […]}}}`;
- with piece 7, `values`, `label` and `menu_path` on each key a menu declares; the fields exist in the schema.

**`state.json`**, per device: `themes.esde.copied.<name>: {at, from}` (piece 5), and for piece 4
`kept.esde.<file>.<key>: {value | hash, at}` beside the app's `first_install_time`, dropped on a reinstall as the
options record is.

## Enforced by code, or convention

| | |
|---|---|
| a secret's value isn't in `config.yaml` | code: a secret key or setting takes only the three forms, checked at load |
| `secrets.yaml` isn't committed | code where the workspace is in git and `git` is installed: reap refuses to read a tracked file. Elsewhere, and for a copy you make of it, convention |
| a secret isn't printed | code: one function shows a secret's side of a line; the YAML errors carry no text. A test puts a marked value through `plan`, `apply`, `config show`, `by-hand`, `state.json` and the original, and looks for it in everything written |
| a command you name doesn't print the secret itself | convention: reap reads its output and prints none of it |
| which keys are secret | the scanner's rule, by key name (`Password`, `Username`, `UIMode_passkey`). A secret under a new name is missed until someone reads the scan report's New lines |
| the theme is on the device before its keys are written | code: the keys are held back until a folder of that name with a `capabilities.xml` is found |
| a theme's choice exists | code: read from the theme's own file |
| a copied theme is whole | code: staged under another name, renamed last |
| a fetched theme is the author's | HTTPS from the address in ES-DE's list; no signature exists to check |
| ES-DE loads a theme from the data folder | ES-DE's source and guide; device check 1 |
| which themes the app ships | reasoned, not read: device check 4 |
| a value changed on the device is left | code: the record in `state.json` (piece 4) |
| ES-DE's `Use this account` switch is on | nothing: it is on unless you turned it off; `ScraperUseAccountScreenScraper` is yours to set under `raw` |
| a user name and a password are given together | nothing: one alone is written as given |

## Device checks

Each is for the piece that builds it; none changes the design's shape.

| # | check | piece | if it fails |
|---|---|---|---|
| 1 | ES-DE lists and loads a theme adb copied into the data folder's `themes/` | 5 | reap copies into the downloader's folder, where ES-DE can read it and its downloader can't change it |
| 2 | with the data folder on an exFAT card, ES-DE doesn't start or browse noticeably slower with the theme there | 5 | the same move, to internal storage |
| 3 | ES-DE scrapes one game with an account reap wrote | 2 | the form reap writes the two keys in is corrected from ES-DE's source |
| 4 | `Android/data/org.es_de.frontend/files/themes` and the data folder's `themes/` on a handheld with ES-DE set up: which themes are there without a download | 3 | `modern-es-de` and `slate-es-de` are taken as shipped too, from what the device shows |

Check 4 is a read. Checks 1 to 3 write to the handheld and wait for your "ready".

## The pieces, in build order

Sizes are against reap's earlier plans: small is one like the screen facts, large is one like the display settings.

| # | piece | size | needs | after it |
|---|---|---|---|---|
| 1 | secrets by name: the three forms, their checks at load, the look-up, `secrets.yaml` and the git check, the left side of a secret's line, emptied originals, YAML errors without text, `reap doctor`'s line | medium | | **usable:** any app's secret key, RetroArch's included, without a password in the config |
| 2 | the account: the `secret` type, the `accounts` group, ES-DE's two mapping lines | small | 1 | **usable:** the ScreenScraper account |
| 3 | the theme, selected: the scanner's theme places and source themes, the mapping's `theme` block, `apps.esde.theme` and its checks, the device read, the keys held back, the by-hand line | medium | | **usable:** a theme that is on the device, with its choices |
| 4 | what you change on the device stays: the record for a file's keys, the two tables, the switch in the mapping | medium | 1 for a secret's hash | ES-DE's settings behave as core options do |
| 5 | the theme, copied: `themes/` in the workspace, the staged copy, the check for room, the record | small to medium | 3 | a theme from your computer, with no taps |
| 6 | the theme, fetched: ES-DE's list, the archive from each host, the cache | medium | 5 | a theme by name alone |
| 7 | ES-DE's menus read into the scan, the scanner's sweep for a menu file it doesn't parse, and `reap config keys <app>` | medium | | a wrong choice is refused; an app's keys can be listed |

1 and 3 don't depend on each other and can be built side by side. 7 depends on nothing.

Docs each piece changes when it is built, `spec.md` first: features 12 to 14 and the status; `settings.md`,
`configuration.md`, `writing.md`, `scanning.md`, `cli.md`, `install.md` (the workspace and `state.json`),
`architecture.md` (the code that looks a secret up is a new unit, placed by piece 1's plan, and goes in the layer
table).

## The decisions that are yours

1. **Where a password lives.**
   - **Recommended: a name in the config, with three places it can point: `secrets.yaml`, an environment variable, a
     command; the value itself refused in `config.yaml`.** The config can be committed and shared as it is, and a
     password can stay in a password manager. **Cost:** a second file to make before the first run; a `command:` runs
     on each `plan` and `apply` for a device with ES-DE, and may ask you to unlock; a config that worked with the value
     typed in stops loading until it names it.
   - Or: `secrets.yaml` only. Less to build and explain; no password manager, no CI variable.
   - Or: the value may also be typed in `config.yaml`. Nothing new to learn; then nothing keeps it out of a commit.
2. **How you write the account.**
   - **Recommended: `settings.accounts.screenscraper_username` and `_password`.** An account is yours, not ES-DE's,
     and the same on every handheld, as a hotkey scheme is. **Cost:** a new group of settings and a new value type;
     the same two keys can then be written two ways, and the app's own key wins, as today.
   - Or: ES-DE's own keys only, `apps.esde.raw.es_settings.xml.ScraperUsernameScreenScraper`. Nothing to add beyond
     piece 1; longer to type, and each later account is each app's own keys again.
3. **How a theme gets onto a handheld.**
   - **Recommended: all three pieces: reap fetches a theme by its name, copies it, selects it.** A handheld comes out
     of two `apply` runs looking as the config says, with no taps for the theme. **Cost:** three pieces, not one; a
     few hundred MB over adb per handheld; a downloader in reap for each host the list uses; ES-DE's own downloader
     doesn't know the copy, and reap doesn't update it.
   - Or: stop at piece 5. You get the theme onto your computer once; reap copies it. No fetching code.
   - Or: stop at piece 3. You download the theme in ES-DE on each handheld; reap selects it and sets its choices.
     ES-DE's downloader keeps it up to date.
4. **A setting you change in ES-DE after reap wrote it.**
   - **Recommended: reap leaves it and says what differs,** as for core options and shader presets. **Cost:** a
     record per key in `state.json`; ES-DE's file then behaves unlike RetroArch's `retroarch.cfg`, whose keys are still
     put back, until the follow-up that adopts settings from a device; a value you typed still replaces the device's
     the first time.
   - Or: the config's value goes back at every `apply`, as for every other key in a file. One rule; a look you tried
     in ES-DE lasts until the next `apply`, and `plan` shows it going.
5. **The "etc".** Which of ES-DE's other settings you want set, so the config in your own workspace and the order of
   piece 7 follow it. This design gives none of them a key of reap's own: each is one key with one value, which
   `apps.esde.raw` already carries, and piece 7 is what makes that pleasant.

   | group | keys | examples |
   |---|---|---|
   | what the scraper fetches and from where | 34 | region, language, covers, videos, manuals, overwrite |
   | start-up and lists | about 25 | the system ES-DE opens on, sort order, favourites first, clock and battery |
   | sound and screensaver | 22 | volumes, navigation sounds, the screensaver's timer and kind |
   | collections | 3 | all games, favourites, last played |

Decided here without asking, each small; say if you'd have one otherwise:

- a user name is a secret, as the scans already have it;
- `secrets.yaml` is a flat map, one file for the workspace, not one per device;
- a kept original has its secret values emptied;
- the theme's block is `apps.esde.theme`, not a setting under `settings:`: a theme's name is ES-DE's own word;
- `Theme` and its five choice keys are refused under `raw`;
- reap copies a theme into the data folder's `themes/`, and never over one that is there;
- no built-in default is added: a handheld whose config names no theme and no account is left as it is.

## Not in these pieces

- Updating or removing a theme reap copied.
- A theme's language (`ThemeLanguage`), which stays ES-DE's own key.
- Custom collections' files, custom systems and find rules, event scripts, pad bindings (`es_input.xml`): files under
  ES-DE's data folder that reap doesn't write (backlog line 81 for custom systems).
- Gamelists beyond the emulator's label: names, descriptions and favourites are ES-DE's and yours.
- The range of a key set by a slider: such a key stays a number, unchecked.
- An `accounts` setting for RetroAchievements.
- Leaving other apps' keys when changed on the device, and reading a device's settings back into a config.
- Writing ES-DE's settings before its first run.

## What it leaves open

- Which copy ES-DE loads when a theme is in both of its folders on the device.
- How reap fetches from `git.es-de.org`: piece 6's plan.
- Whether ES-DE's menus tie every choice list to its key in a form one reader follows: piece 7's plan reads the five
  files first, and a list it can't tie is a scanner problem, not a guess.

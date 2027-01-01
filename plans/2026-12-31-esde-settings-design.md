# Configuring ES-DE: its theme, your ScreenScraper account, and the rest: design view

**Status:** proposed 2026-12-31, after one independent review ([its findings](#the-reviews-findings-and-what-became-of-each)).
All seven pieces are built: 1 (secrets by name, `tasks/2026-12-31-secrets-by-name.md`), 2 (the account, `tasks/2026-12-31-esde-account.md`), 3 (the theme, selected,
`tasks/2026-12-31-esde-theme-selected.md`), 4 (what you change on the device stays, `tasks/2027-01-01-esde-kept-on-device.md`), 5 (the theme, copied, `tasks/2026-12-31-esde-theme-copied.md`),
6 (the theme, fetched, `tasks/2027-01-01-esde-theme-fetched.md`) and 7 (ES-DE's menus, `tasks/2026-12-31-esde-menus-and-config-keys.md`). The user made its five decisions on 2026-12-31 ([The user's answers](#the-users-answers-2026-12-31)); each took the
recommended answer. The user approved it for building on 2026-12-31 (20:26 CST): "Approved".
**Facts behind it:** `tasks/2026-12-31-esde-settings-research.md` (reap's code and stored scan, ES-DE's source at v3.5.0
by file and line, ES-DE's theme list). "Research 3" below points at its section 3.
**Another design builds on piece 1:** Obtainium's settings (`plans/2026-12-31-obtainium-settings-design.md`, on its own
branch), whose GitHub token is the second secret. Its thread sent eight requirements; each is in
[Secrets](#secrets-piece-1).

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
| a secret is named in the config, never written there; how one travels, and what may be recorded of it (piece 1) | nothing |
| `accounts:` in the config, and an `accounts` block in an app's mapping (piece 2) | the two lines of that block for ScreenScraper |
| a file whose keys are left when you change them on the device: a switch per file in the mapping (piece 4) | that switch, on for `es_settings.xml` first |
| `reap config keys <app>`: an app's keys with their choices (piece 7) | its scanner reading its menus (piece 7) |
| | the `theme` block in its mapping, and the reader of its theme folders (pieces 3, 5, 6) |

**Not covered: RetroAchievements.** It is the other account reap's apps have. Only RetroArch holds a password for it;
Dolphin, Flycast, PPSSPP, melonDS and WatermelonDS hold a user name and a token their own login makes (research 4), so
for those it is a login by hand. Piece 1 already lets `cheevos_username` and `cheevos_password` be RetroArch's own keys
with a named secret. An account of that name in `accounts:` waits for its own design.

## The pieces

| # | piece | what it does |
|---|---|---|
| 1 | **Secrets by name** | a secret takes `secret:<name>`, `env:<NAME>` or `command:<…>`; the value never reaches `config.yaml`, a printed line, a command line, `state.json` or a kept original |
| 2 | **The account** | `accounts.screenscraper` in the config, written to ES-DE's two keys |
| 3 | **The theme, selected** | `apps.esde.theme`: its name and its choices, checked against the theme itself; written only once the theme is on the device |
| 4 | **What you change on the device stays** | for `es_settings.xml`: reap writes a value the first time and when you change it in the config, and leaves one you changed in ES-DE since |
| 5 | **The theme, copied** | a theme folder on your computer goes to ES-DE's `themes/` |
| 6 | **The theme, fetched** | a theme named in ES-DE's own theme list is downloaded to your computer first |
| 7 | **ES-DE's menus, read** | each key's choices, its name on screen and its menu; `reap config keys esde` lists them |

## The flow

```
reap plan
  └─ settings, for ES-DE:
       1. es_settings.xml there?  ── no: every key is listed `(absent) -> …`, and one line asks you to open ES-DE once
       2. the account: each named secret looked up (secrets.yaml, the environment, or a command)
            ├─ can't be looked up, or empty ─► a problem naming the key and where it looked; the account isn't written
            └─ compared in memory with the file ─► `(absent) -> (secret)`, `(another) -> (secret)`, or nothing
       3. the theme: is a folder of that name on the device?   (two folders adb can list; `linear-es-de` ships in the app)
            ├─ yes ─► its capabilities.xml read; each choice checked; the keys listed old -> new
            ├─ no, and themes/<name>/ is on your computer (piece 5) ─► `copy theme`, then the keys
            ├─ no, and ES-DE's list has it (piece 6) ─► `fetch theme`, `copy theme`, then the keys
            └─ no ─► by hand: download it in ES-DE, or put its folder in themes/; its keys wait, and `plan` says so
       4. each other key of es_settings.xml: on the device as wanted? changed there since reap wrote it? (piece 4)

reap apply
  apps ─► grants ─► cores ─► library files ─► settings ─► …
                                                 └─ ES-DE: fetch and copy the theme ─► close ES-DE ─► write es_settings.xml ─► read back
```

The theme is copied before ES-DE's file is written, and the theme's keys are written only if the copy ended well.

## What you write

```yaml
# config.yaml
accounts:
  screenscraper:
    username: secret:screenscraper_username
    password: secret:screenscraper_password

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

### A secret's forms

| you write | reap takes the value from |
|---|---|
| `secret:<name>` | the entry `<name>` of `secrets.yaml` in the workspace: a flat map of names to text |
| `env:<NAME>` | the environment variable |
| `command:<command line>` | what the command prints, less one line ending: a password manager's own command line. Split into words as `library.command` is, and run with no shell |
| `none` | nowhere: reap leaves what the app has. For one profile to opt out of a secret a lower tier names, since the tiers have no "unset" |

- **Where it is the only thing accepted:** each part of an account under `accounts:`; any key the stored scan marks
  `secret` under `apps.<app>.raw`; and any other config key reap's own list marks secret, such as the Obtainium design's
  `obtainium.github_token`.
- **The value itself is refused there** when the config loads, with the forms in the message and never the value
  (decision 1).
- **What "secret" covers today:** 38 keys across eight apps' scans. They are passwords, tokens and stream keys, and also
  user names, four nicknames (Dolphin's, PPSSPP's, melonDS's, WatermelonDS's) and ES-DE's kiosk passkey. A nickname under
  `raw` therefore needs a name too.
- **Like any value, it merges through the tiers:** a serial profile can name another account, or `none`.
- **It is looked up in `plan`, `apply` and `by-hand`,** which all work the plan out: only for a device that needs it,
  once per run. `reap config show` looks nothing up and prints the name (`secret:screenscraper_password`), which says
  where the value comes from and isn't secret.
- **A name that can't be looked up, or that gives empty text, is a problem line, never an empty value:** an empty
  value written would clear the one in the app.
- **The value found is checked as a typed one was:** no line break for a file with one key per line, and so on, with a
  message that names the key and the rule and not the value.

### The account

- **`accounts.<name>`** is an account an app's mapping has a block for. Today that is `screenscraper`, for ES-DE. A name
  no mapping has is refused, with the known ones.
- **Every part the mapping names is needed:** ES-DE sends the account only when both the user name and the password are
  set, so one without the other is refused.
- **It reaches only the apps that have it.** It isn't under `settings:`, so no other app is noted as having "no key for
  it", no by-hand app is asked for it, and it has no override for a core or a system.
- **ES-DE's `Use this account` switch** is on unless you turned it off; it stays yours, as `ScraperUseAccountScreenScraper`
  under `raw`.

### The theme

- **`name`** is the folder's name. reap looks for it on the device, then in your `themes/` folder, then in ES-DE's
  list. Found in none, it is yours to get: one by-hand line, listed until the folder is on the device.
- **Four of the five choices** take the names the theme itself declares in its `capabilities.xml`. `aspect_ratio` also
  takes `automatic`.
- **`transitions`** takes `automatic`, a transition profile the theme declares, or one of ES-DE's own three
  (`builtin-instant`, `builtin-slide`, `builtin-fade`) unless the theme switches that one off.
- **A name the theme hasn't got,** or one it marks as not selectable, is a problem that lists the theme's own. That key
  isn't written and the others are.
- reap reads `capabilities.xml` from wherever it finds the theme: the device, your computer, or its stored scan for
  `linear-es-de`.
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
  set              esde           es_settings.xml          ScraperUsernameScreenScraper   (absent) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          ScraperPasswordScreenScraper   (another) -> (secret)   (accounts.screenscraper)
  set              esde           es_settings.xml          ScraperRegion                  'eu' -> 'us'   (apps.esde.raw)
```

What else can appear:

| line | when |
|---|---|
| `by hand  esde  theme: Main menu > UI Settings > Theme downloader: download <name>` | the theme is nowhere reap can get it. Listed on every run until its folder is on the device, and pending, so `apply` exits 2 |
| `esde: its theme's settings wait for <name> to be on the device` | a note beside that line |
| `esde: <name> has no variant 'grid'; it has: …` | a problem; that key isn't written |
| `esde: accounts.screenscraper.password: secrets.yaml has no screenscraper_password` | a problem; neither key of the account is written, the rest are |
| `record  esde  es_settings.xml  ThemeColorScheme, ScraperRegion` | with piece 4: keys that are as wanted and not on record yet; `apply` records them |
| `esde: es_settings.xml ThemeColorScheme is 'light' on the device and 'dark' in your config; left as set on the device` | a note, with piece 4, on every run |

A second `plan` lists nothing once the theme is there and the keys hold their values.

## Secrets (piece 1)

### Where a value can and can't be

| place | today | after piece 1 |
|---|---|---|
| `config.yaml` | the value | a name; the value is refused |
| `secrets.yaml` | doesn't exist | the value. Where the workspace is in git, reap refuses to read it unless git ignores it, and names the `.gitignore` line to add |
| `reap config show` | `(secret)` | the name |
| `plan`, `apply`, `by-hand` | `(secret)` on both sides | `(absent)`, `(empty)`, `(another)` or no line on the left; `(secret)` on the right |
| any error | a YAML error prints the line (backlog line 988) | no error quotes a file's text or a command's output where a secret may be: a YAML error gives the file, the line number and the column, for `config.yaml` too; a failed `command:` gives its exit code |
| a command line | not at all | never: not an argument of a command on the computer or on the device, where a process list shows them. A secret moves inside a file |
| a file on its way to an app | reap's two staged copies: one under `var/tmp`, one beside the file on the device. The second stays when the copy into the file fails | **the rule for every piece:** only in a file reap made, only while the step needs it, removed however the step ends, a failed copy included; one a lost device left behind is removed first by the next run |
| a file read back from a device | compared, printed as `(secret)` | compared in the reader and dropped there; it reaches no line and no record |
| `state.json` | a by-hand line records `(secret)` | the same. Nothing worked out from a secret is recorded where reap can read the app's file, as it can ES-DE's |
| the original kept before a file's first change | the whole file, so an account typed on the device is on the computer in the clear | each secret key's value emptied. An original already kept is rewritten that way once, the one change reap makes to an original |
| the device's own file | ES-DE keeps both in the clear in `es_settings.xml`, in shared storage | the same: it is ES-DE's format |

### "Is this the one I handed over?", for an app reap can't read

ES-DE's file can be read, so each run compares. Obtainium keeps its token where adb can't read, so that design needs to
know whether the config's secret is the one it last handed over. Piece 1 has one function for that and no other: a
salted slow hash (scrypt, a salt per record) kept in `state.json`.

Its cost, plainly: a random token can't be got back from it; a short password could be, by guessing, by someone who has
`state.json`. Where the value comes from `secrets.yaml` that is no new exposure, since the file sits beside it. Where it
comes from `env:` or `command:`, the hash is the one thing on disk. A piece that can do without it does: this design
never calls it.

### How "already set" is told from "different"

reap reads the file over adb, looks the wanted value up, and compares the two in memory. Equal: no line. The file has
none: `(absent) -> (secret)`. It has another: `(another) -> (secret)`. Nothing else about either value is printed.

### A device that already has an account typed in

- **Your config names none, or `none`:** reap leaves it, as it leaves every setting nobody sets.
- **Your config names the same one:** nothing is listed.
- **Your config names another:** `plan` lists `(another) -> (secret)` and `apply` writes yours, on every run where the
  two differ. A secret is outside piece 4: an account you type in ES-DE later is replaced by the config's at the next
  `apply`, and `plan` shows it first. A changed password goes where the config says the password is.
- **The kept original** of `es_settings.xml` has the account's two values emptied. Putting the original back by hand
  therefore doesn't restore an account typed on the device.

## The theme (pieces 3, 5, 6)

### Where a theme is, and where reap puts one

ES-DE looks in three folders, and a theme found in a later one replaces the same name from an earlier one (research 3):

| | folder | what is there | adb |
|---|---|---|---|
| 1 | inside the app | the themes that ship with it: `linear-es-de`, which the source falls back to | can't list it |
| 2 | `themes/` in ES-DE's data folder | themes "manually added", in ES-DE's guide's words | reads and writes, as it does ES-DE's gamelists |
| 3 | `Android/data/org.es_de.frontend/files/themes` | what ES-DE's downloader cloned | reads; a file adb made there the app can't change |

- **reap looks in 3, then 2,** which is the copy ES-DE loads, and takes `linear-es-de` as there.
- **reap copies into 2.** It is where ES-DE's guide says to put a theme by hand, and where adb's files are like any
  other.
- **Only once ES-DE has made its settings file,** which is how reap knows where the data folder is.
- **Staged, then named:** the folder is pushed as `<name>.reap-tmp` and renamed when whole, so ES-DE never sees half a
  theme under its name. A stopped copy leaves only the staged folder, which the next run removes and starts again.
- **Never over a theme that is there,** in either folder. reap doesn't update or replace a theme. To take a newer one,
  remove the folder on the device and run `apply`.
- **ES-DE's downloader doesn't know a theme reap copied.** It lists it as not downloaded. Downloading it there too puts
  a second copy in folder 3, which ES-DE then loads, and which its downloader keeps up to date. reap then reads that
  one.

### Against "Not doing"

`docs/spec.md` rules out "Downloading ROMs, BIOS, keys or firmware". A theme is none of the four. Its author publishes
it for download, ES-DE's own downloader fetches it from the same address, and reap redistributes nothing: it is what a
core is to RetroArch. So piece 6 changes no line of "Not doing"; the feature text would say that reap fetches a theme
from the list ES-DE's downloader uses. The list's address is read from ES-DE's source by the scanner, as a key is, so
reap still keeps no address typed by hand.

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
proposes the core options' rule for its settings file.

For a value you typed in the config:

| the device has | on record | `plan` |
|---|---|---|
| the config's value | anything | changes nothing, and records it (the `record` line, where it wasn't on record) |
| another | nothing | writes the config's: the first time |
| another | another than the config's | writes the config's: you changed the config |
| another | the config's value | **leaves it,** with a note on every run: you changed it in ES-DE |

- **A value nobody typed** (a built-in default reaching `InputSwapButtons`, say) goes only over ES-DE's default or
  reap's own last write, as for core options.
- **Four kinds of key are outside it,** and written as today:
  - a secret, which reap keeps no record of;
  - a key that moves a folder (`MediaDirectory`): the artwork copy depends on it. The stored scan says which keys those
    are, so the mapping lists none;
  - a key ES-DE reads and never saves (26 of them): ES-DE drops it at its next save, which is no change of yours;
  - the emulator for each system, which is in the gamelists and not in this file.
- **The theme, when ES-DE itself changed it.** ES-DE puts `Theme` back to `linear-es-de` when the theme's folder is
  gone. So whenever reap finds the theme's folder missing, it drops its record of the theme's keys, and writes them
  afresh once the theme is back. What reap can't tell apart: a folder that went and came back between two runs, with
  ES-DE opened in between. That shows as the note above, and choosing the theme in ES-DE ends it.
- **To put the config's value back,** set it in ES-DE, or change it in the config.
- **How it is built:** the record core options have, made to serve a file's keys, with a switch per file in the app's
  mapping. On for `es_settings.xml` alone. Turning it on for another app's file is the follow-up already in the backlog
  (line 506).

## A new device

ES-DE makes `es_settings.xml` after its setup, where you choose its data folder and its ROM folder. reap takes the data
folder to be `ES-DE` until the file shows otherwise.

| run | what happens |
|---|---|
| first `plan` | as today for a file that isn't there: each key reap would write is listed `(absent) -> …`, the account's as `(absent) -> (secret)`, the theme's copy and keys with them. The ROM folder to choose is listed; the data folder too, where you set `apps.esde.data_folder` |
| first `apply` | installs ES-DE from `extra-apks/`, grants its storage access, makes the folders. Nothing of ES-DE's is written or copied: the outcome is pending and asks you to open ES-DE once |
| you | open ES-DE and choose the two folders |
| second `apply` | fetches and copies the theme, then writes the account, the theme's keys and the rest, with ES-DE closed |

That is the two runs a new handheld takes today; this design adds no third. Writing a settings file before ES-DE's
first run isn't proposed: whether its setup keeps a file that is already there isn't known, and reap finds the data
folder by that very file.

## File shapes

**`secrets.yaml`** (yours, in the workspace): a map of names to text. Anything else in it is refused.

**`src/reap/data/apps/esde.yaml`**, added:

```yaml
accounts:
  screenscraper:
    username: {file: es_settings.xml, key: ScraperUsernameScreenScraper}
    password: {file: es_settings.xml, key: ScraperPasswordScreenScraper}
theme:
  file: es_settings.xml
  name: Theme
  choices: {variant: ThemeVariant, color_scheme: ThemeColorScheme, font_size: ThemeFontSize, aspect_ratio: ThemeAspectRatio, transitions: ThemeTransitions}
  folders: [downloaded_themes, themes]     # places in the stored scan, in the order ES-DE prefers them
  copy_to: themes
  describes: capabilities.xml
  by_hand: "Main menu > UI Settings > Theme downloader"
kept_on_device: [es_settings.xml]          # piece 4
```

The accounts reap knows are the ones its mappings have a block for: no list of them is kept anywhere else.

**`esde.scan.json`**, added by the scanner (the `format` number doesn't move before reap's first release):

- two places, `themes` (under the data folder) and `downloaded_themes` (under the app's external files folder), read
  from `ThemeData.cpp` and `GuiThemeDownloader.cpp`;
- `themes`, what the source says of themes: the one it falls back to, the transitions that are ES-DE's own, the
  address of its theme list, and each theme in the source tree with what its `capabilities.xml` declares:
  `{"fallback": "linear-es-de", "own_transitions": ["builtin-instant", "builtin-slide", "builtin-fade"], "list": "https://gitlab.com/es-de/themes/themes-list.git", "bundled": {"linear-es-de": {"variants": [{"name": "textlistWithVideos", "selectable": true}, …], "color_schemes": ["dark", …], "font_sizes": […], "aspect_ratios": […], "transitions": [{"name": "instantAndSlide", "selectable": true}, …], "suppressed_transitions": […]}}}`;
- with piece 7, `values`, `label` and `menu_path` on each key a menu declares; the fields exist in the schema.

**`state.json`**, per device: `themes.esde.copied.<name>: {at, from}` (piece 5), and for piece 4
`kept.esde.<file>.<key>: {value, typed, at}` beside the app's `first_install_time`, dropped on a reinstall as the
options record is. No secret and nothing made from one is in either.

## Enforced by code, or convention

| | |
|---|---|
| a secret's value isn't in `config.yaml` | code: a secret takes only the forms, checked at load |
| `secrets.yaml` isn't committed | code where the workspace is in git and `git` is installed: reap refuses to read it unless git ignores it. Elsewhere, and for a copy you make of it, convention |
| a secret isn't printed or recorded | code: one function shows a secret's side of a line; errors carry no text. A test puts a marked value through `plan`, `apply`, `by-hand`, `config show`, `state.json`, the original and every error path it can reach, and looks for it in everything written |
| a secret isn't on a command line | code: the look-up hands it only to code that writes a file; the same test reads every adb command the fake device was sent |
| a command you name doesn't show the secret itself | convention: reap reads its standard output and prints none of it |
| which keys are secret | each scanner's rule, by key name. A secret under a new name is missed until someone reads the scan report's New lines |
| an account has every part | code: checked against the mapping's block when the config loads |
| the theme is on the device before its keys are written | code: the keys are held back until a folder of that name with a `capabilities.xml` is found |
| a theme's choice exists | code: read from the theme's own file |
| a copied theme is whole | code: staged under another name, renamed last |
| a fetched theme is the author's | HTTPS from the address in ES-DE's list; no signature exists to check |
| ES-DE loads a theme from the data folder | ES-DE's source and guide; device check 1 |
| which themes the app ships | reasoned, not read: device check 4 |
| a value changed on the device is left | code: the record in `state.json` (piece 4) |
| a change ES-DE made itself isn't taken for yours | code for the two cases known: a key it never saves, and the theme whose folder reap saw missing. Any other is the note, which tells you |
| ES-DE's `Use this account` switch is on | nothing: it is on unless you turned it off |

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
| 1 | secrets by name: the forms and `none`, their checks at load and after the look-up, the look-up itself, `secrets.yaml` and the git check, the left side of a secret's line, the rules for a secret on its way and read back, emptied originals, errors without text, the hash function, `reap doctor`'s line | medium | | **usable:** any app's secret key, RetroArch's included, without a password in the config; the Obtainium design can build on it |
| 2 | the account: `accounts:` in the config and its checks, the mapping's block, ES-DE's two lines | small to medium | 1 | **usable:** the ScreenScraper account |
| 3 | the theme, selected: the scanner's theme places and facts, the mapping's `theme` block, `apps.esde.theme` and its checks, the device read, the keys held back, the by-hand line | medium | | **usable:** a theme that is on the device, with its choices |
| 4 | what you change on the device stays: the record for a file's keys, the table, the `record` line, the keys outside it, the switch in the mapping | medium | 3 for the theme's case | ES-DE's settings behave as core options do |
| 5 | the theme, copied: `themes/` in the workspace, the staged copy, the check for room, the record | small to medium | 3 | a theme from your computer, with no taps |
| 6 | the theme, fetched: ES-DE's list, the archive from each host, the cache | medium | 5 | a theme by name alone |
| 7 | ES-DE's menus read into the scan, the scanner's sweep for a menu file it doesn't parse, and `reap config keys <app>` | medium | | a wrong choice is refused; an app's keys can be listed |

1 and 3 don't depend on each other and can be built side by side. 7 depends on nothing. **Piece 1 is first.**

Docs each piece changes when it is built, `spec.md` first: features 12 to 14 and the status; `settings.md`,
`configuration.md`, `writing.md`, `scanning.md`, `cli.md` (the workspace's `secrets.yaml` and `themes/`, and
`reap config keys`), `install.md` (`state.json`), `architecture.md` (the code that looks a secret up is a new unit,
placed by piece 1's plan, and goes in the layer table).

## The user's answers (2026-12-31)

Given on selection cards (2026-12-31 20:23 CST); the words are the option each picked.

| # | asked | answered |
|---|---|---|
| 1 | where the password itself is kept | "Named, kept elsewhere (Recommended)" |
| 2 | how the ScreenScraper account is written | "An accounts block (Recommended)" |
| 3 | how a theme other than the built-in one gets onto a handheld | "reap downloads and copies it (Recommended)" |
| 4 | what the next `apply` does with a setting changed in ES-DE's menu | "Leave my change (Recommended)" |
| 5 | which of ES-DE's other settings reap should set | "Scraper choices, Start-up and lists, Sound and screensaver, Collections": all four groups |

So all seven pieces are to be built, and every "recommended" below is the design. What answer 5 comes to: the four
groups are spread over all five of ES-DE's menu files, so piece 7 reads all five, and it is wanted as much as the theme
is; it depends on nothing and is built beside pieces 1 and 3. None of the four groups gets a key of reap's own.

## The decisions that are yours

The options as they were put, kept for the reasons and the costs.

1. **Where a password lives.**
   - **Recommended: a name in the config, with three places it can point: `secrets.yaml`, an environment variable, a
     command; the value itself refused in `config.yaml`.** The config can be committed and shared as it is, and a
     password can stay in a password manager. **Cost:** a second file to make before the first run; a `command:` runs
     on each `plan`, `apply` and `by-hand` for a device with ES-DE, and may ask you to unlock; a config that worked with
     the value typed in stops loading until it names it; and the rule takes in everything the scans mark secret, so a
     nickname under `raw` needs a name too.
   - Or: `secrets.yaml` only. Less to build and explain; no password manager, no CI variable.
   - Or: the value may also be typed in `config.yaml`. Nothing new to learn; then nothing keeps it out of a commit.
2. **How you write the account.**
   - **Recommended: `accounts.screenscraper`, with `username` and `password`.** An account is yours, not ES-DE's, and
     the same on every handheld; reap can check that both parts are there. **Cost:** a new block in the config and in a
     mapping, with their checks; the same two keys can then be written two ways, and the app's own key wins, as today.
   - Or: ES-DE's own keys only, `apps.esde.raw.es_settings.xml.ScraperUsernameScreenScraper`. Nothing to add beyond
     piece 1; longer to type, nothing checks that both are there, and each later account is each app's own keys again.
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
     the first time; and a change ES-DE makes by itself can pass for yours, outside the two cases reap knows.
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
- a kept original has its secret values emptied, one already kept included;
- a secret is always the config's: it is outside decision 4's rule, and reap records nothing made from it;
- a `command:` is run with no shell;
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
- A RetroAchievements account under `accounts:`.
- Leaving other apps' keys when changed on the device, and reading a device's settings back into a config.
- Writing ES-DE's settings before its first run.
- Splitting what the scans call secret into "never printed" and "must be named": one flag does both.

## What it leaves open

- How reap fetches from `git.es-de.org`: answered by piece 6. It doesn't: the host gives no archive on its web pages, and a theme there is a problem line that says to use `themes/`.
- Whether ES-DE's menus tie every choice list to its key in a form one reader follows: piece 7's plan reads the five
  files first, and a list it can't tie is a scanner problem, not a guess.

## The review's findings, and what became of each

One fresh reviewer read the first draft against the code, the docs and ES-DE's source (2026-12-31). Each finding was
checked against its cited lines before it was taken in.

| # | finding | became |
|---|---|---|
| 1 | an account as a setting under `settings:` reaches every app: a "no key for it" note from eight, a by-hand line from DuckStation and NetherSX2 that would print the value, and overrides for a core or a system (`settings/wanted.py:139-159`, `:266-286`) | `accounts:` is its own block, reaching only the apps whose mapping has it |
| 2 | piece 4 takes ES-DE's own changes for yours: `Theme` put back to `linear-es-de` (`ThemeData.cpp:983-1000`), and the 26 keys ES-DE never saves | the theme's record is dropped when its folder is missing; never-saved keys are outside the rule; the cost is in decision 4 |
| 3 | a value found right wasn't recorded, so the next change on the device would count as "the first time" (`writing.md:837`, `:865-867`) | recorded, with the `record` line |
| 4 | `transitions` refused ES-DE's own three, and ignored a profile that isn't selectable (`ThemeData.cpp:54-57`, `:1101-1105`; `GuiMenu.cpp:461`, `:482-502`) | both taken in; the scan stores the three and what a theme switches off |
| 5 | refusing the value also covers nicknames and the kiosk passkey | said under "What secret covers" and in decision 1's cost; no second flag |
| 6 | the new-device table was wrong: the data folder is taken as `ES-DE`, the keys are listed `(absent) -> …`, and only the ROM folder is always listed (`settings/places.py:423-430`, `writing.md:342`) | the table rewritten |
| 7 | a value found by look-up was never checked as a typed one is (`appdata/scan.py:824-829`) | checked after the look-up, without the value in the message |
| 8 | originals already kept stay in the clear (`settings/files.py:308-310`) | rewritten once |
| 9 | refusing only a tracked `secrets.yaml` misses one that is untracked and not ignored | refused unless git ignores it |
| 10 | which copy of a theme ES-DE loads is in the source: the downloader's (`ThemeData.cpp:886-888`, `:960`) | said; reap reads that copy first |
| 11 | `command:` left open: shell or not, and that `by-hand` runs it | no shell; `plan`, `apply` and `by-hand` |
| | smaller: `(absent)` is today's word; a failed copy leaves `.reap-tmp`; WatermelonDS has a token too; ES-DE needs both parts of the account (`ScreenScraper.cpp:898`); `MediaDirectory`'s exception had no field; `spec.md:169` says reap keeps no download address of its own | each corrected: the folder-moving keys come from the scan, and the list's address from the scanner |

Not checked by the reviewer: the theme list's counts and hosts (no network), anything on a device, the two older
projects, and the source themes' `capabilities.xml`. The research gives how each of those was read.

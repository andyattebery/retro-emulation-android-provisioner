# ES-DE settings: research

Facts behind `plans/2026-12-31-esde-settings-design.md`. Working notes, written 2026-12-31 for whoever builds the pieces.
The task file is `tasks/2026-12-31-esde-settings-design.md`.

**Where each fact comes from.** Three sources, kept apart:

- **reap:** its stored scan, mapping, code and docs at `5b6bb1c`.
- **ES-DE's source at v3.5.0** (`50e4b600`, the commit of reap's stored scan), read from reap's own git cache
  (`var/sources/gitlab.com/es-de/emulationstation-de`), by named file and token. This was a planned read to find out
  **which files a scanner extension would parse**. None of it was typed into reap's data. Each such fact carries its
  file and line so the piece that builds the reader starts there.
- **ES-DE's public theme list** (`themes.json` of `gitlab.com/es-de/themes/themes-list`, fetched 2026-12-31).

No credential was read. Lines that name a user name or password were masked before any file of the two older projects
was printed; none of those lines existed.

## 1. What reap knows and sets for ES-DE today

### The stored scan (`src/reap/data/apps/esde.scan.json`, format 5, ES-DE 3.5.0)

| | count | notes |
|---|---|---|
| keys in `es_settings.xml` | 203 | 119 bool, 55 text, 29 whole numbers |
| of them never saved by ES-DE (`saved: false`) | 26 | command-line and debug switches, `Transitions*` |
| of them `secret` | 3 | `ScraperUsernameScreenScraper`, `ScraperPasswordScreenScraper`, `UIMode_passkey` |
| keys in `gamelist.xml` | 1 | `alternativeEmulator/label`, `values_from: systems` |
| systems | 195 | each with its folder and commands |
| places | 6 | `data` (picker), `roms` (picker), `es_settings.xml`, `gamelist.xml` (one per system), `downloaded_media` (moved by `MediaDirectory`), `custom_systems` |

**What a key has:** `file`, `key`, `type`, `default`, and `saved` or `secret` where they apply. **What no key has:**
`values`, `label`, `menu_path`. So a text key such as `ScraperRegion` takes any text today, reap can't say what ES-DE
calls it, and a by-hand line could not name its screen. The scan's schema already has all three fields
(`docs/topics/scanning.md:93-101`); ES-DE's scanner doesn't fill them.

**What the scanner reads** (`src/reap/scan/apps/esde.py:3-16`): `Settings.cpp` (keys, defaults, never-saved, how the
file is written), `ApplicationVersion.h`, `CMakeLists.txt`, `main.cpp` and `ANDROID.md` (the two picked folders),
`FileData.cpp`, `SystemData.cpp`, `GamelistFileParser.cpp`, `InputManager.cpp`, `es_systems.xml`, `es_find_rules.xml`.

**What it says it doesn't read** (`esde.py:35`, `BEYOND`): `es_input.xml`, and "collections and theme files under the
data folder". It reads no menu file, so no choices and no names.

**`is_secret`** (`esde.py:96-98`): a name holding `Password` or `Username`, or `UIMode_passkey`.

### The mapping (`src/reap/data/apps/esde.yaml`)

Seven lines: `first_run: {asks: pick}`; `emulator: {file: gamelist.xml, key: [alternativeEmulator, label]}`; two
settings, `controls.layout` → `InputSwapButtons` and `controls.on_screen` → `InputTouchOverlay`.

### What reap writes in ES-DE today

| what | how | doc |
|---|---|---|
| the emulator for each enabled system | `alternativeEmulator/label` in `gamelists/<system>/gamelist.xml`, created where missing | `writing.md:680-712` |
| `controls.layout`, `controls.on_screen` | two keys of `es_settings.xml` | `writing.md:137-200` |
| the artwork's storage (`library.artwork`) | `MediaDirectory`, by the `library artwork` step | `library.md`, `settings/artwork.py` |
| the data folder and the ROM folder | instructions: a folder to choose in ES-DE's own setup; read back from Android's grant table | `writing.md:416-452` |
| any key of `es_settings.xml` you name | `apps.esde.raw.es_settings.xml.<Key>`, checked against the scan by name and type | `settings.md:393-438` |

So **the theme and the account can be typed today** as raw keys (`Theme`, `ThemeVariant`,
`ScraperUsernameScreenScraper`, …) and reap would write them. What is missing is in section 6.

### How reap writes `es_settings.xml`

The file route (`writing.md:137-200`, `settings/files.py:289-340`): read over adb, compare each managed key, in `apply`
close ES-DE (Home, wait, force-stop), read again, keep the original, change only the managed keys, push beside the file,
copy into it, read back. ES-DE "rewrites the file from its own state" (`writing.md:197`), which is why it is closed
first. A key the file lacks compares as the scan's `default`.

**The file doesn't exist before ES-DE's first run,** and the first run asks for two folders. `first_run.asks: pick`
means `plan` lists the choice of folder and notes that the file's settings follow on a later run
(`writing.md:337-360`). Nothing is launched.

**Every key in the file is put back at each `apply`** when the device differs from the config. Only shader presets and
core options are left when changed on the device (`writing.md:1383-1397`; backlog line 506: "every other key in a file
is still put back; that follow-up is where the two meet").

## 2. What ES-DE has to configure

### The settings file: 203 keys, grouped by ES-DE's own menus

Counts are from the stored scan; the grouping is by key name and by which menu file reads the key.

| group | keys | examples |
|---|---|---|
| scraper: account | 3 | `ScraperUsernameScreenScraper`, `ScraperPasswordScreenScraper`, `ScraperUseAccountScreenScraper` |
| scraper: source, region, language | 4 | `Scraper` (`screenscraper`), `ScraperRegion` (`eu`), `ScraperLanguage` (`en`), `ScraperRegionFallback` |
| scraper: what to fetch | 13 | `ScrapeCovers`, `ScrapeVideos`, `ScrapeManuals`, … all `true` |
| scraper: behaviour | 17 | `ScraperOverwriteData`, `ScraperInteractive`, `ScraperSearchFileHash`, timeouts, retries; one of them never saved |
| scraper: mix images | 18 | `MiximageGenerate`, `MiximageResolution`, … |
| theme | 8 | `Theme` (`linear-es-de`), `ThemeVariant`, `ThemeColorScheme`, `ThemeFontSize`, `ThemeAspectRatio`, `ThemeTransitions`, `ThemeLanguage`, `ThemeVariantTriggers` |
| look of the menus and lists | about 25 | `MenuColorScheme`, `StartupSystem`, `StartupView`, `SystemsSorting`, `DefaultSortOrder`, `QuickSystemSelect`, `FavoritesFirst`, `FoldersOnTop`, `ShowHelpPrompts`, `DisplayClock`, `SystemStatus*`, `LaunchScreenDuration` |
| media viewer | 8 | `MediaViewer*` |
| screensaver | 18 | `ScreensaverTimer`, `ScreensaverType`, … |
| sound | 5 | `SoundVolumeNavigation`, `SoundVolumeVideos`, `NavigationSounds`, `ViewsVideoAudio`, `ScreensaverVideoAudio` |
| input | 9 | `InputControllerType` (the button pictures: `xbox`), `InputSwapButtons` and `InputTouchOverlay` (mapped), `InputTouchOverlaySize`, … |
| collections | 3 | `CollectionSystemsAuto`, `CollectionSystemsCustom`, `CollectionCustomGrouping` |
| folders | 3 | `MediaDirectory` (reap writes it), `ScreensaverSlideshowCustomDir`, `ApplicationUpdaterDownloadDirectory` |
| the app itself | about 20 | `ApplicationUpdaterFrequency`, `ApplicationLanguage`, `SaveGamelistsMode`, `UIMode`, `UIMode_passkey`, `MaxVRAM`, `BackEventAppExit`, `ShowHiddenGames`, `LegacyGamelistFileLocation`, `CustomEventScripts*`, `RetroArchSAFMode` |
| importer (ES-DE's gamelist import) | 7 | `Importer*` |
| never saved (counted in the rows above where they fall) | 26 | `Debug`, `Force*`, `ScreenWidth`, `Transitions*`, `VSync`, `ScraperFilter` |

### Where the choices of a key are, in ES-DE's source

Read to size a scanner extension, not to store.

- ES-DE's menus declare a choice as one call: `scraperRegion->add(_("EUROPE"), "eu", selectedScraperRegion == "eu");`
  (`es-app/src/guis/GuiScraperMenu.cpp:817`). The first argument is the name on screen, the second the value in the file.
- Five files hold them: `GuiMenu.cpp` (2,784 lines, 115 such calls, 6 sliders, reads 80 keys), `GuiScraperMenu.cpp`
  (1,438 lines, 72 calls, 3 sliders, 53 keys), `GuiCollectionSystemsOptions.cpp` (6 calls), `GuiScreensaverOptions.cpp`
  (4 calls, 3 sliders), `GuiMediaViewerOptions.cpp` (3 calls).
- The menu's titles are `addEntry(_("UI SETTINGS"), …)` in `GuiMenu.cpp` and `GuiScraperMenu.cpp` (`ACCOUNT SETTINGS`,
  `CONTENT SETTINGS`, `MIXIMAGE SETTINGS`, `OTHER SETTINGS`).
- **Not there:** a theme's own choices (its variants and colour schemes), which ES-DE builds from the theme on disk as
  it runs.

### State outside the settings file

All under the data folder (the one chosen at ES-DE's setup; `ES-DE` by default), except where said.

| what | where | whose |
|---|---|---|
| gamelists: names, descriptions, ratings, favourites, play counts, hidden flags, and the emulator label reap writes | `gamelists/<system>/gamelist.xml` | ES-DE's and yours; reap writes one key |
| scraped artwork | `downloaded_media/<system>/…`, or `MediaDirectory` | your library's copy, or ES-DE's scraper |
| custom collections | `collections/custom-<name>.cfg` (`CollectionSystemsManager.cpp:1686-1692`), listed in `CollectionSystemsCustom` | yours |
| custom systems and find rules | `custom_systems/es_systems.xml`, `es_find_rules.xml` | yours; reap has the folder as a place and writes nothing |
| pad bindings | `settings/es_input.xml` | ES-DE's |
| themes | three folders, section 3 | ES-DE's downloader, or copied by hand |
| scripts for events | `scripts/` (with `CustomEventScripts`) | yours |
| a custom slideshow | `ScreensaverSlideshowCustomDir` | yours |

copy-library copies artwork and no gamelist (`retro-emulation-library-copy/config/android.yaml:6-9`; nothing in its
docs names a gamelist). So on a handheld set up by reap and copy-library, the pictures arrive and **the names and
descriptions don't**: those come from scraping on the device, which is what the account is for.

## 3. How a theme gets onto a device

### Where ES-DE looks (ES-DE's source, `es-core/src/ThemeData.cpp:853-888`)

On Android, three folders, in this order:

1. `getProgramDataPath() + "/themes"`: the app's private storage (`FileSystemUtil.cpp:428-431`), where the themes that
   ship in the APK are. adb can't list it.
2. `getAppDataDirectory() + "/themes"`: `themes/` in the data folder. `USERGUIDE.md:711`: "you can also manually add
   them to your ES-DE home directory, i.e. `ES-DE/themes/`. By just adding them there, one folder each, they will be
   found during startup".
3. `getInternalAppDataDirectory() + "/themes"`: the app's external files folder (`FileSystemUtil.cpp:287-290`),
   `Android/data/org.es_de.frontend/files/themes`, seen on a Thor on 2026-10-14
   (`tasks/2026-10-14-esde-scanner.md:85`). The downloader writes only here (`GuiThemeDownloader.cpp:186-187`).

A theme found in a later folder replaces one of the same name from an earlier folder (`sThemes[theme.getName()] = theme`,
`ThemeData.cpp:960`), so the downloader's copy is the one ES-DE loads.

A folder is a theme when it holds a `capabilities.xml` (`ThemeData.cpp:1203`, `:1756`). A folder named `themes-list`,
or ending in `disabled` in any case, is passed over (`:916-920`). The `UserThemeDirectory` key is not in an Android
build.

### How one is selected

- `Theme` holds the **folder's name** (`ThemeData.cpp:651`). Default `linear-es-de`.
- **A name that isn't on the device is replaced.** `ThemeData.cpp:983-1000`: ES-DE loads `linear-es-de`, or the first
  theme it finds, and **sets `Theme` to that name**, which its next save writes to the file. So reap must not write a
  `Theme` whose folder isn't there: ES-DE would undo it, and `plan` would list it again on every run.
- `ThemeVariant`, `ThemeColorScheme`, `ThemeFontSize`, `ThemeAspectRatio`: each is used when the theme's
  `capabilities.xml` declares that name, else the theme's first (`ThemeData.cpp:694-746`). The key isn't rewritten.
  `ThemeAspectRatio` also takes `automatic`.
- `ThemeTransitions` takes `automatic`, a transition profile the theme declares and marks selectable
  (`GuiMenu.cpp:461`), or one of ES-DE's own three, `builtin-instant`, `builtin-slide`, `builtin-fade`
  (`ThemeData.cpp:54-57`), unless the theme's `suppressTransitionProfiles` names it (`ThemeData.cpp:1101-1105`,
  `GuiMenu.cpp:482-502`). Found by the design's review.

### A theme's own choices: `capabilities.xml`

Read from the three themes in ES-DE's source tree (`themes/<name>/capabilities.xml` at v3.5.0):

| theme | variants | colour schemes | font sizes | aspect ratios | transitions |
|---|---|---|---|---|---|
| `linear-es-de` | `textlistWithVideos`, `textlistWithoutVideos`, `simpleTextlistWithVideos`, `simpleTextlistWithoutVideos`, `carousel`, `simpleCarousel` | `dark`, `light`, `oled`, `nso`, `live`, `psn` | `medium`, `large` | `16:9`, `16:10`, `4:3`, `21:9` | `instantAndSlide`, `instant`, `fade` |
| `modern-es-de` | `withVideos`, `withoutVideos`, `withVideosLegacy`, `withoutVideosLegacy`, `noGameMedia` (not selectable) | `dark`, `light` | `medium`, `large` | `16:9`, `16:10`, `4:3`, `21:9` | `instant`, `instantAndSlide`, `instantAndFade` |
| `slate-es-de` | `withVideos`, `withoutVideos`, `noGameMedia` (not selectable) | `dark`, `light` | `medium`, `large` | `16:9`, `16:9_vertical`, `4:3`, `4:3_vertical` | `slide`, `instant`, `fade` |

A variant has `<selectable>`; one that isn't is chosen by ES-DE itself (`noGameMedia`, when a game has no media).

**Which themes the Android APK ships isn't in the source** (the Android build files are closed, `esde.py:366-367`). The
theme list's `themesAndroid` part offers `modern-es-de` and `slate-es-de` for download on Android, so the APK most
likely ships `linear-es-de` alone. `linear-es-de` is the one name the source itself falls back to (`ThemeData.cpp:988`)
and the default of `Theme`.

### ES-DE's theme downloader (`es-app/src/guis/GuiThemeDownloader.cpp`, `USERGUIDE.md:725-743`)

- Main menu > UI Settings > Theme downloader.
- It clones `https://gitlab.com/es-de/themes/themes-list.git` (`:1487`) into `themes/themes-list` and reads its
  `themes.json` (`:673`), then clones the chosen theme's repository with libgit2 (`:1566-1618`) into
  `themes/<reponame>`. Updates are a fetch.
- **A theme folder with no git repository in it** is "manually downloaded" (`:550-559`): the downloader offers to
  rename it `<name>_DISABLED` and clone afresh (`:844-856`). On Android it deletes `_DISABLED` folders each time it
  starts (`USERGUIDE.md:737`).
- It only looks in its own folder (3 above). A theme in the data folder's `themes/` (2) is used by ES-DE and unknown to
  the downloader.
- `USERGUIDE.md:743`: the downloader fails on exFAT, and "using this filesystem is strongly discouraged anyway as it
  offers very poor disk I/O performance". Its folder is on internal storage, so that is about a data folder on an exFAT
  card.
- `ANDROID.md:214`, `:226`: on some devices (Odin 3, Retroid Pocket G2 in its table) the downloader doesn't work until
  a system setting is changed. The four target models aren't among those named.

### The theme list (`themes.json`, fetched 2026-12-31)

- Top level: `comment`, `website`, `latestStableRelease` (`52`), `themes` (80 entries), `themesAndroid` (2 entries). An
  Android build reads both lists (`GuiThemeDownloader.cpp:714`).
- An entry: `name` (`Adroit`), `reponame` (`adroit-es-de`, the folder's name and so the value of `Theme`), `url`
  (`https://github.com/…/adroit-es-de.git`), `author`, `newEntry`, `screenshots`, and for the downloader's screen
  `variants`, `colorSchemes`, `fontSizes`, `aspectRatios`, `transitions`, `languages`.
- **Those lists of choices are names for people** (`Grid Covers`, `Dark`), not the names `capabilities.xml` declares and
  `ThemeVariant` takes. Only the theme's own `capabilities.xml` gives those.
- Hosts: 79 on `github.com`, 1 on `gitlab.com`; the two Android entries on `git.es-de.org`.

### What adb can do with each folder

- **The data folder's `themes/`:** shared storage or the card, where reap already writes (ES-DE's gamelists, check 12
  in `docs/topics/devices.md`). An app saves over a file adb made in shared storage (checks 16 and 58).
- **The downloader's folder:** in `Android/data`. adb can read and write there (RetroArch's `retroarch.cfg`, check 13),
  but a file adb makes is the shell user's and the app can't write it. A theme there would be readable, and the
  downloader could neither update nor rename it.

## 4. The ScreenScraper account, and ES-DE's other secrets

- **Three keys of `es_settings.xml`,** written as every text key is, in the clear: `<string name="…" value="…" />`
  (`Settings.cpp`, `saveFile`; the scanner checks the writer's tokens, `esde.py:79-88`). ES-DE sends them with each
  request (`ScreenScraper.cpp:892-903`) only while `ScraperUseAccountScreenScraper` is true, which is its default, and
  neither the user name nor the password is empty (`:898`).
- **In ES-DE:** Main menu > Scraper > Account settings: "ScreenScraper username", "ScreenScraper password", "Use this
  account for ScreenScraper" (`GuiScraperMenu.cpp:173-221`).
- **No token, no login step.** The password stays in the file; nothing is traded for it. So reap can compare what is
  there with what is wanted.
- **Other secrets in the file:** `UIMode_passkey`, the button sequence that leaves kiosk or kid mode (default
  `uuddlrlrba`). Nothing else: TheGamesDB takes no account.
- **Other apps, from their stored scans** (keys marked `secret`): RetroArch 12 (`cheevos_username`,
  `cheevos_password`, `cheevos_token`, three stream keys, `webdav_*`, `netplay_*password`, two menu passwords);
  Dolphin 6, PPSSPP 5, Flycast 3, melonDS 3, WatermelonDS 5, ARMSX2 1, hakuX 0. **RetroAchievements is a user name and a
  token everywhere but RetroArch,** which alone has a password key: Dolphin `Achievements/Username` and `ApiToken`,
  Flycast `achievements/UserName` and `Token`, PPSSPP `AchievementsUserName` and `AchievementsToken`, melonDS
  `ra_username` and `ra_token`, WatermelonDS the same two. A token is made by the app's own login, so reap can't set one from a password.

## 5. What the two older projects know about ES-DE

Read for facts and past choices only.

- **`~/Projects/retro-emulation-scripts`:** no theme, no scraper setting and no account anywhere in `user_config.yaml`,
  `config/` or `src/`. Its ES-DE facts (`discovered/apps/esde.json`, v3.4.1) are 211 keys from `Settings.cpp` with
  type and default, the same reading reap has, and one device note: on a Nova (2026-09-17) ES-DE's data folder was
  chosen on the SD card. `tests/fixtures/es_settings.xml` is a made-up four-line file. It installed ES-DE from a local
  APK and set nothing in it.
- **`~/Projects/retro-emulation-library-copy`:** copies ES-DE's scraped media into `downloaded_media` on the storage
  its `esde_dir` names; no gamelists, no themes, no settings.
- **No design of theirs is a candidate here.**

## 6. What is missing, and where a secret could show today

### For a theme

1. `Theme` takes any text. A name that isn't on the device is written, undone by ES-DE, and listed again.
2. A theme's choices aren't checked: reap doesn't know them.
3. Nothing puts a theme on a device.

### For any key

4. No choices, no names: a wrong `ScraperRegion` is written as typed. No way to list an app's keys from reap.

### For a secret (traced in the code)

| where | today | file |
|---|---|---|
| `config.yaml` | a secret raw key holds the value itself; the file is "your choice" to commit | `docs/topics/cli.md`, Workspace |
| `reap config show`, `plan`, `apply` | `(secret)` on both sides, whether the device has none or another | `config/show.py:78`, `settings/files.py:94` |
| a by-hand line and its record in `state.json` | `(secret)` | `settings/raw.py:39`, `writing.md:287` |
| the original reap keeps before it first changes a file | **the whole file, so an account typed on the device is stored in the clear** under `var/devices/<serial>/originals/…` | `settings/files.py:308-310` |
| the staged copy on the computer | a temporary file under `var/tmp`, removed after the push | `settings/files.py:318-325` |
| the staged copy on the device | `<file>.reap-tmp`, removed after it is copied in | `settings/files.py:321-337` |
| a YAML syntax error on a line holding a password | **prints the line** | backlog line 988, `config/user.py` |
| a read-back that differs | names the key, not the value | `settings/files.py:345-347` |

## 7. What only a device can show

None of these changes the design's shape; each is a check for the piece that builds it. The Nova checks thread wasn't
asked: every one needs something written to the device.

1. ES-DE lists and loads a theme adb copied into the data folder's `themes/` (the source says it looks there).
2. Whether a theme on an exFAT card makes ES-DE start or browse noticeably slower than one on internal storage.
3. ES-DE scrapes with an account reap wrote (the keys are read at each request, so it should).
4. Which themes the Android APK ships (section 3 reasons that it is `linear-es-de` alone).

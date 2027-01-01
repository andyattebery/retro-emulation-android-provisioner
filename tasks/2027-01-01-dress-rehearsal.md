# Dress rehearsal of everything built since 2026-12-25

## Status: Done
Started: 2027-01-01 17:13 CST · Updated: 2027-01-01 17:30 CST
The pieces work together: no crash in reap, no `apply` that fails on something `plan` didn't list (but for a card pulled during it), no change of reap's own that a second `plan` lists again, no secret anywhere but ES-DE's own file. Eleven findings, two more fixed here.

## Goal
One config that uses every feature built since 2026-12-25, through `plan`, `apply`, a second `plan` and `by-hand` on the tests' simulated Nova, to find what breaks or reads wrongly where the
pieces meet, before the user tests on the real handheld.

## Report

### What ran clean

Every command and what it printed is in [the transcript](2027-01-01-dress-rehearsal-output.md), by the scene's name.

| scene | result |
|---|---|
| a new device | two `apply`s and the picks; then `plan` lists only what is the user's: a resolution and a BIOS pick in ARMSX2. A third `apply` changes nothing |
| a device in use | the config's theme, region, account, palette and N64 size are written the first time, as designed. An option the config doesn't name, a shader saved for all of RetroArch and one saved for the SNES stay, and `plan` names them |
| then changed on the device | region, theme variant, touch overlay, palette and a shader's number are left, each with both values in a note. Another account typed in ES-DE is replaced, as designed |
| ES-DE's data on the card, an older PPSSPP never given a folder | found where they are, with or without `data_folder`. The theme goes to the card, ES-DE's artwork folder isn't touched since it is right already, PPSSPP is upgraded and set up |
| library unreachable, a theme not in the list, a list that can't be read, a wrong variant, a missing secret, ES-DE never opened | each stops only its own part and says so. The next `apply` goes on |
| Ctrl-C in either copy; the device gone during one | what is left is named, and the next `apply` sends the rest |
| the card pulled before, during and after; another card; a USB stick beside it | nothing is written elsewhere, and every line names the card. Put back, `plan` is as before |
| a second `apply` beside the games' copy | sets up the apps, leaves the library alone, and its record survives the first run's end |
| the config changed afterwards | another variant, theme, palette and core, and lines taken out: each settles in one `apply` |
| `--move-files`, data folders of one's own, a RetroArch slow to unpack its shaders | as the docs say |
| an RP5 with no card, a Thor, a Pocket DMG | no card: one problem that names both folders and the fix, and with a profile's own folders it runs. Without screen facts: one note |
| `config show`, `config options`, `config keys`, `doctor`, `devices` | no finding |

**Two steps write ES-DE's `es_settings.xml` in one run** (the settings step, then the artwork's folder), and a theme's copy comes between. Each key is listed once and the record holds after both.

**Secrets:** made-up values were looked for in everything printed, every command to the device, every file left in the workspace and on the device, after each scene with one. They are in `es_settings.xml` alone.
An account typed in ES-DE before reap came isn't in the kept original.

**For real, once:** ES-DE's theme list, `art-book-next-es-de` (226.7 MB, 1,414 files), and `doctor`'s requests to GitHub with no token and with a made-up one. The choices in settings.md's
example are ones that theme has. GitHub takes `doctor`'s question without a token and refuses the made-up one, which `doctor` says by its name.

### Findings, the most serious for a first real run first

Nothing here loses data or stops a run.

1. **On the Nova, whole-number scaling and every worked-out resolution do nothing, because its screen hasn't been read.** With the screen given (1280x960) and the built-in settings, 20 systems get
   whole-number scaling, Dolphin gets 3x, PPSSPP 4x and Flycast 3x. As shipped, none gets any of it. `plan` says only `no screen facts for this model: nothing that depends on the screen is worked out`, also where the config
   has `integer_scale: true`. The missing read is known, and on the Nova checks' list. **Do first:** `reap-scan models probe --screen`, which only reads. (scene "The built-in display settings on the Nova")
2. **On a new handheld, `plan` fails until PPSSPP has been opened.** After the first `apply`: two problems, `ppsspp: controls.ini is nowhere reap can see (…); set apps.ppsspp.data_folder to where its data is`, exit 1, and two
   FAIL lines from the next `apply`. `by-hand` says the right thing, `open ppsspp and pick its data folder`, under `something failed in this device's plan`. Known since 2026-12-22. writing.md describes the message, but for a file that is
   lost, not for an app nobody has opened. With `apps.ppsspp.data_folder` set it doesn't happen. Opening PPSSPP once ends it.
3. **WatermelonDS: one thing `by-hand` asks for can't be done.** `set watermelonds's save_state_location to /storage/emulated/0/Save States in the app`: the stored scan has that setting, `Save state location`, as a choice of three
   places, none of them a folder of yours. Beside it, `first set use_rom_dir = false in the app` is what the app shows as `Save next to ROM file`. Skip the first, and turn the second off.
4. **Games that don't fit are easy to miss in `apply`.** The plan has a clear problem line. After it come some 100 `ok` lines and exit 1, and no line at the end says that no games were copied. (scene "Games that don't fit")
5. **On a new handheld the first `apply` goes into the games' copy, for hours, before the shaders, the core options, ES-DE, PPSSPP and Flycast are set up.** A second `apply` from another terminal does that meanwhile, and works.
   Only library.md says so, nothing on screen.
6. **Ctrl-C while the settings are being written** doesn't say which files were written by then. Nothing is left half done, and the next `plan` is right.
7. **The notes bury what matters.** A `plan` with nothing left for reap is 73 lines: 34 `unchanged`, 32 notes that are the same on every run, and the two things to do. Eleven notes are `no key for it`, seven of them for one
   `integer_scale: true`. The notes worth reading, `left as set on the device`, are among them.
8. **`something failed in this device's plan, so an app may be missing here`** heads `by-hand` also when a secret is missing or the games don't fit, when no app is missing.
9. **A theme's title in place of its name:** the line to do says `download A Title`, the note beside it that `made-up-es-de` is the name to write. Downloading it doesn't end the line.
10. **On an empty card,** games that don't fit come with the note that games `of a set you no longer copy` take up room.
11. **Another card in a handheld that is set up:** 12 notes say that a folder's files `can't be compared yet`, one for each.

Worth knowing, and as designed: `apply` marks with `ok` what is yours to do too (48 of the 107 `ok` lines of a first `apply`), so read `by-hand` afterwards, not the `ok`s. `library.artwork: card` needs one more `apply`
after ES-DE was opened. With the card out, a config with `card:` folders does nothing at all on that device, and `config show` prints only the problem.

### Fixed on this branch

- **An app older than reap's mapping was called newer,** `ppsspp: v1.20.4 is newer than its mapping (v2.0.2)`, even in the run that upgrades it. The user's Nova would have shown it on its first `plan`. Four runs had left it in the backlog.
  The note says `isn't the version its mapping describes` now, and an app about to be upgraded is judged by the build it gets.
- **Ctrl-C anywhere but in a library copy ended in a Python traceback** of 20 to 40 lines, such as while `plan` waits for the copy tool or downloads a theme, which it says can take minutes. Now it is one line and exit 1.

Both suites on the branch: 4365 passed, 1 skipped, on 3.13.18 and on 3.11.18.

### What this couldn't show

The apps are stand-ins that make their files at the stored scans' defaults: how a real app saves, when ES-DE writes its settings, whether a shader shows, how long anything takes. The copy tool is a stand-in too; no real library was
asked. Windows, and two devices at once with `--all`, weren't run.

## An example config to start from

Names only; the values go in `secrets.yaml`, beside it. It loads, and in the rehearsal it settles: the last `plan` lists only what is the user's to do. A `#` after a value starts a comment.

```yaml
# config.yaml: reap plan, then reap apply. A new handheld needs the apply twice or three times: once to install,
# again after you have opened the apps and made the picks that `reap by-hand` lists.
settings:
  folders: {roms: card:ROMs, system_files: card:BIOS}   # saves and states stay on internal storage
  controls: {on_screen: hidden}
  display: {integer_scale: true}                        # does nothing on a Nova until its screen is read

shaders:
  crt: {parameters: {sat: 1.05}}                        # one number of a built-in look

library:
  command: copy-library          # however you start it; `reap doctor` says whether it starts
  artwork: card

accounts:
  screenscraper:
    username: secret:screenscraper_username             # names of entries in secrets.yaml, never the values
    password: secret:screenscraper_password

obtainium:
  github_token: secret:obtainium_github                 # checked by `reap doctor`; not handed to Obtainium yet

systems:
  sega_master_system: {settings: {display: {shader: crt}}}
  # sony_playstation: {library: {set: <a set of yours>}}  # `plan` names the sets when the games don't fit
  # snk_neo_geo_cd: {library: {set: none}}                # none of its games

cores:
  gambatte: {options: {gambatte_gb_colorization: internal, gambatte_gb_internal_palette: GB - Pocket}}
  snes9x: {settings: {controls: {layout: nintendo}}}

apps:
  retroarch:
    settings: {display: {backend: vulkan}}              # the shaders need it
    raw: {retroarch.cfg: {quit_press_twice: false}}
  # ppsspp: {data_folder: Emulators/PPSSPP}             # on a new handheld: the folder to pick when it first opens
  # esde: {data_folder: <where ES-DE's folder is, if you have picked one>}
  esde:
    theme: {name: art-book-next-es-de, variant: gamelist-list-cover, color_scheme: dark-original}
    raw: {es_settings.xml: {ScraperRegion: us}}
```

```yaml
# secrets.yaml: never committed; where the folder is in git, .gitignore needs the line `secrets.yaml`
screenscraper_username:
screenscraper_password:
obtainium_github:
```

On a handheld already in use, run `plan` first and look for what it would change that you want kept: a folder you use for saves (`folders.saves`), or a palette or theme your config names otherwise.

## Decisions

- **The driver** calls `reap.cli.main` with the tests' `InstallingDevice`, `FakeWeb` and `FakeLibrary`, as the pieces' own threads did; none of their scripts was in the repository. Added around them: the real pack `v9.0.0` from a
  sibling worktree's cache, each app's files at its stored scan's defaults, the picks, RetroArch's sideload as `tests/fakeretroarch.py` has it, and a copy tool whose files land on the device.
- **A card's own scene for the real Nova's setup** (ES-DE's data on the card, PPSSPP 1.20.4 with no pick): the Nova checks' notes record that state, and the new-device scenes don't meet it. It found the wrong note.
- **Not fixed: PPSSPP's problem line (2) and the silent exit 1 (4).** The first is pinned by a test and described in writing.md, the second is how every step treats a planned problem. Each is a design choice to change.
- **The transcript is a file of its own,** and a line an earlier command printed is counted there, not repeated: whole, the logs are some 10,000 lines. The scripts and the whole logs are in the shared notes folder, `dress-rehearsal/`.

## Progress

- 2027-01-01 17:13 CST: read the docs, the designs and the pieces' task files.
- ~2027-01-01 17:20 CST: the driver and the config; the new-device run. Two gaps in the stand-ins mended (reap's staging folder, PPSSPP's data folder) before anything was counted as a finding.
- ~2027-01-01 17:25 CST: a device in use, the failures, the other models, edits afterwards, the commands, Ctrl-C, and the real theme and `doctor`.
- 2027-01-01 17:27 CST: two fixes with tests; both suites pass.
- 2027-01-01 17:29 CST: the second `apply` beside a copy; the backlog: two lines of the version note gone, two shortened, one extended, eleven new.
- 2027-01-01 17:30 CST: the example config through `plan` and `config show`; this report.

## Open / blocked

- Nothing waits here. The leftovers are in `tasks/backlog.md`, under "From the dress rehearsal of 2027-01-01".

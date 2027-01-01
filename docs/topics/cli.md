# Command line

## Requirements

- Python 3.11 or later on Windows, macOS or Linux.
- `adb` from Android platform-tools, on your `PATH`.
- Each device needs USB debugging or wireless debugging turned on, and must have authorized this
  computer.
- `GITHUB_TOKEN` is optional; it raises the GitHub API limit ([pack.md](pack.md#http)).

## Commands

| command | does |
|---|---|
| `reap devices` | Lists the connected devices: serial (`ro.serialno`), ADB connection id, model, SoC part number with its chipset family (or "no family"), the built-in profiles and your profiles that match, Android SDK and ABIs. |
| `reap config show [-d DEVICE]` | Prints the device's merged config, with the tier and entry, or the system set, behind every value ([configuration.md](configuration.md#reap-config-show)). |
| `reap config options CORE` | Lists a RetroArch core's own options: each one's name, what RetroArch's menu calls it, its choices and its default ([settings.md](settings.md#a-cores-options)). It needs no device and reads no config. |
| `reap config keys APP [WORD]` | Lists the keys of an app reap has a scan of: each one's file, key path, menu and name on screen, and its choices with the default marked ([settings.md](settings.md#finding-a-key)). `WORD` keeps the keys whose file, path, menu or name holds it, in any case. It needs no device and reads no config. |
| `reap plan [-d DEVICE \| --all] [--no-library]` | Prints what `apply` would do and changes nothing on the device. That covers each app's outcome and source URL, grants, cores, the apps' settings ([writing.md](writing.md#the-settings-step)), the Obtainium import ([install.md](install.md#outcomes)), and what is left to copy of your library ([library.md](library.md)). |
| `reap apply [-d DEVICE \| --all] [--yes] [--reimport] [--reinstall-cores] [--move-files] [--no-library]` | Prints the plan, asks for confirmation, then carries it out, printing what each step did as it ends ([install.md](install.md#order-of-an-apply)). |
| `reap by-hand [-d DEVICE \| --all] [--no-library]` | Lists everything there is for you to do on the device, by app. It changes nothing on the device, and doesn't record what it lists ([writing.md](writing.md#what-is-yours-to-do)). It works out the same plan as `reap plan`, so it takes as long. |
| `reap pack [-d DEVICE] [--resolve]` | Shows the pack release for the device and its number of entries. With `--resolve`, it resolves every app the device needs to its APK URL and version, without installing anything ([pack.md](pack.md)). |
| `reap doctor` | Checks `adb` (present, version), connected and authorized devices, access to the GitHub API and the libretro buildbot, the GitHub rate limit remaining, the workspace (`config.yaml` parses, `extra-apks/` exists), your [secrets](configuration.md#secrets) (`secrets.yaml` can be read and has each name your config uses, each environment variable is set, and each command's program is there; it runs none of them), each different [GitHub token for Obtainium](obtainium.md#your-github-token) in your config, but for one a command gives, by asking GitHub how much it has left, and that your copy tool starts, when your config names one ([library.md](library.md#reap-doctor)). |

`apply` options:

- `--yes`: don't ask before applying.
- `--reimport`: send the whole pack to Obtainium whatever its app list holds, for example to get back apps you
  removed there. After a missed tap you don't need it: `plan` still lists the import
  ([obtainium.md](obtainium.md#when-it-is-sent)).
- `--reinstall-cores`: sideload every needed core again, for example after clearing RetroArch's data
  ([retroarch.md](retroarch.md#the-record)).
- `--move-files`: when a folder setting changes, move the files in the old folder into the new one, never
  over a file already there ([writing.md](writing.md#moving-files-when-a-folder-changes)). Without it,
  `plan` and `apply` warn about the files left behind. Even with it, nothing leaves a ROM folder reap knows, or, with
  `folders.roms: none`, a folder that may hold your games.

`--no-library`, which `plan`, `apply` and `by-hand` all take, leaves your library out of the run: the copy tool isn't started,
and nothing is said of what is left to copy ([library.md](library.md)).

## Choosing a device

- **`-d`** names one device: its serial (`ro.serialno`), its ADB connection id, or the `name` of one
  of your profiles that matches by serial. A profile that matches by chipset or model can cover several
  devices, so `-d` refuses its name and asks for a serial.
- **Without `-d`:** when exactly one device is connected, that one is used. Otherwise reap lists the
  connected devices and asks for `-d` or `--all`.
- **`--all`** (`plan`, `apply` and `by-hand`) works through every connected device in turn. Downloads and
  resolution are shared between them.
- **A connected device reap can't use** still counts as connected: one that is unauthorized, offline,
  without USB permissions, or whose properties can't be read. reap never skips it or picks around it.
  `--all`, and a run without `-d`, stop and list it with what to do; `-d` naming it says why it can't
  be used.

## Exit codes

| code | meaning |
|---|---|
| 0 | nothing to do, or everything done, your library left to a copy that another run has going included |
| 1 | at least one failure, including any app that is **blocked**, a copy of your library that was stopped or left something out, any command you ended with Ctrl-C, and a command line reap can't parse |
| 2 | nothing failed, but something is pending: `plan` found changes, you answered no to `apply`, or `apply` sent an Obtainium import that you haven't tapped yet, or that it can't check, or listed a setting for you to make in an app ([writing.md](writing.md#routes)), or couldn't check a copy that ended well ([library.md](library.md#the-long-copy)). `reap by-hand` never exits 2: it lists, and 0 says nothing failed on the way |

## Workspace

The workspace is the folder reap works in. It is the current directory unless you pass
`--workspace PATH`, which every command accepts. It holds:

| path | what | committed? |
|---|---|---|
| `config.yaml` | your config ([configuration.md](configuration.md)). Optional: without it a device gets the systems its chipset's profile picks ([defaults.md](defaults.md#chipset-profiles)), and one with no such profile gets only Obtainium and any extra APKs | your choice |
| `secrets.yaml` | the secrets your config names ([configuration.md](configuration.md#secrets)). Optional | never: reap refuses to read it where git doesn't ignore it |
| `extra-apks/` | APKs you supply ([install.md](install.md#extra-apks)) | never |
| `themes/` | ES-DE themes for reap to copy to your handhelds, one folder each, by the theme's name ([settings.md](settings.md#es-des-theme)). Optional: reap downloads one that isn't here, where ES-DE's own list has it | your choice: each is its author's work, and can be hundreds of MB |
| `var/` | cache and per-device state ([install.md](install.md#state-and-cache)) | never |

If you keep your workspace in git, add `secrets.yaml`, `extra-apks/` and `var/` to `.gitignore`.

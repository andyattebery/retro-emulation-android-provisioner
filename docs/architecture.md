# Architecture

This doc covers how reap's code is organised. Read it before changing code. [spec.md](spec.md) says
what reap does and why, and the topic docs in [topics/](topics/) hold each mechanism. This doc holds
what neither does: where code goes, what may depend on what, and where new work plugs in.

**Enforced vs. descriptive:** `tests/test_architecture.py` checks the [layer table](#layers). Every
package and top-level module under `src/reap/` must appear in it, and every import of `reap` code must
point to a lower layer. The rest of this doc is description, kept current by hand.

**Terms:** the docs use each word in [spec.md's Terms](spec.md#terms) in one sense. `tests/test_docs_terms.py`
greps `docs/` for the phrasings dropped when the terms were settled, so they can't creep back.

## Shape

reap is one Python package with two entry points (`reap`, and `reap-scan` for maintainers), one device
layer and one HTTP client. The work for one device is a pipeline of **steps**. Each step plans its part,
prints it, and carries it out.

```
config.yaml + built-in data ──resolve──┐
adb getprop ──────read_facts──────────┼──►  DeviceRun   (one device, one run)
pack release ──────fetch──────────────┘          │
                                                 ▼
          apps ──► grants ──► cores ──► library files ──► settings ──► library artwork ──► obtainium import ──► library games
          each step:  plan(run, earlier)        -> StepPlan   printed by `reap plan`
                      apply(run, plan, earlier) -> Outcomes   printed by `reap apply`
```

## Layers

<!-- layers:begin -->
| layer | units | holds |
|---|---|---|
| 0 | `reap`, `reap.errors`, `reap.workspace`, `reap.state` | version and constants; error types; workspace paths; the per-device state file |
| 1 | `reap.context`, `reap.net`, `reap.device`, `reap.appdata` | what every command gets; the only HTTP client; the only adb code, and device facts; reap's stored facts about apps and models |
| 2 | `reap.config`, `reap.pack`, `reap.apk`, `reap.buildbot`, `reap.themelist` | the config waterfall; the pack and its resolver; reading APK files; the libretro buildbot's cores; a frontend's theme list and the themes downloaded from it |
| 3 | `reap.run`, `reap.scan`, `reap.access`, `reap.secrets` | the step contract; `reap-scan`, the maintainer command; what an app can reach on a device by path and through its picker; looking up the secrets your config names |
| 4 | `reap.install`, `reap.library` | the apps and grants steps; the library's steps: your copy tool's caller, its report, the checks on it, and the record and lock of a copy |
| 5 | `reap.cores`, `reap.obtainium`, `reap.settings` | the cores and Obtainium-import steps; the settings step: formats, encoders, wanted values, places, the controller mode |
| 6 | `reap.pipeline` | the ordered step list; planning, applying and printing a device |
| 7 | `reap.commands` | one module per command |
| 8 | `reap.cli` | argument parsing and dispatch |
| 9 | `reap.__main__` | `python -m reap`, which calls `reap.cli` |
<!-- layers:end -->

- **The rule:** code may import from a lower layer only. Two units in the same layer may not import each
  other. Modules inside one package may import each other freely.
- **A unit** is a package (`reap.config`) or a top-level module (`reap.errors`). `from reap import X`
  counts as an import of `reap.X` when `X` is a module, and of `reap` (layer 0) otherwise.
- **`reap.data`** holds YAML and JSON (the stored scans, the settings list, the cores' facts, the folder table, the
  models' facts and the shader facts), not Python, so it has no layer.
- **Why cores and Obtainium sit above install:** their steps read the apps step's plan.
- **Why the secrets sit at layer 3:** they read your config's forms and its YAML (`reap.config`), and the steps that write a secret
  and `reap doctor` read them.
- **Why the library sits below settings:** the settings step runs after `library files` and may read its plan. `library artwork` and `library games`
  need something back, where ES-DE's artwork folder is and to have ES-DE pointed at another, and `pipeline.py` hands them functions of `reap.settings` for that.

## Modules

| module | responsibility | details |
|---|---|---|
| `__init__.py` | `__version__` | |
| `errors.py` | `ReapError` and its subclasses. A `ReapError` reaching the CLI prints `reap: error: …` and exits 1 | [cli.md](topics/cli.md#exit-codes) |
| `workspace.py` | paths under the workspace, `themes_dir`, where you keep a frontend's themes, `downloaded_themes`, where reap keeps those it downloaded, and `staging`, where a file for a device waits, among them | [cli.md](topics/cli.md#workspace) |
| `state.py` | `DeviceState`: reads `state.json` and writes it atomically, with what the settings step listed, where it found each place, each shader preset it wrote, each core option it wrote or found right, the same for each key of a file whose keys are left once you changed them on the device (an `OptionsRecord` for each file, by its path, for both), and each theme it copied; `now()`; `write_json_atomic`, which the APK cache index and the signer records also use | [install.md](topics/install.md#state-and-cache) |
| `context.py` | `Context`: workspace, adb, http, output streams, the yes/no prompt | |
| `net.py` | `Http`: HTTPS only, browser headers, `GITHUB_TOKEN`, conditional downloads; `with_token`, the same client with another token in its place | [pack.md](topics/pack.md#http) |
| `appdata/__init__.py` | the names the rest of reap imports, all from `reap.appdata`; the modules below are the package's own business | |
| `appdata/scan.py` | the stored scans, `data/apps/<app>.scan.json`: the closed schema (`Place`, with `Carried`, `Written` and `Read` for a settings copy, `Key`, `Facts`, `Scan`, `StoredScan`), reading them (`load_stored`) and writing them deterministically (`dump_stored`, `save_stored`); what is asked of the facts (`own_files`, `raw_files`, `is_private`, `data_folder_moves`, `you_pick`, `find_key`, `check_raw_value`, and `written_copies`, the settings copies the app writes of a key, with its path in each), how the app writes a value in a key (`bool_words`, `spelled`, `raw_text`), and whether two texts are one value to it (`same_value`) | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
| `appdata/settings.py` | the settings list, `data/settings.json` (`Setting`, with `rule_for`, the rule that works a derived value out; `load_settings`), the rules' names (`RULES`), and a shader name's form (`shader_name`; `NO_SHADER`, the value for none) | [settings.md](topics/settings.md#how-a-setting-is-defined) |
| `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `PadName`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`, `Shader`, `ThemeKeys`, `KeyRef`, which an account's parts are; `kept_on_device`, the files whose keys are left once you changed them there), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), whether it holds nothing but its review (`sets_nothing`), the keys a mapping uses and those it sends you to (`uses`, `shows`: a by-hand route's and a by-hand `binds` block's), `raw_refusal`, why a raw key can't be set, and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
| `appdata/themes.py` | a frontend's themes: the stored scan's `themes` block (`Themes`; `themes_json`, `themes_from`), what one theme declares (`Theme`, with `takes`, the names a choice takes), reading that from a theme's `capabilities.xml` (`read_capabilities`; `UnreadableTheme`), for the scanner and for a theme on a device, and what is wrong with one line of `apps.<app>.theme` by its form (`theme_line`) | [scanning.md](topics/scanning.md#themes) |
| `appdata/model.py` | the models' stored facts, `data/models/`: a file's two blocks (`StoredModel`; `model_from`), writing them deterministically (`dump_model`, `save_model`), and reading them back, refusing a file edited by hand (`load_model`) | [scanning.md](topics/scanning.md#the-facts) |
| `appdata/controller.py` | a model's controller facts: their closed schema (`Controller`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`) and a profile's `controller` block (`controller_json`) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
| `appdata/screen.py` | a model's screen facts: their closed schema (`ScreenFacts`, `Screen`; `screen_from`), a profile's `screen` block (`screen_json`), and a refresh rate as reap stores it (`stored_rate`) | [devices.md](topics/devices.md#screens) |
| `appdata/folders.py` | the folder table, `data/folders.json` (`Folders`; `dump_folders`, `save_folders`, and `load_folders`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#the-folder-table) |
| `appdata/native.py` | a native size, a core's for one system or an app's: `Native`, `native_json`, `native_from` | [scanning.md](topics/scanning.md#native-sizes) |
| `appdata/cores.py` | the cores' facts, `data/cores/` (`StoredCore`, `CoreSource`, `CoreFrame`, the frame a core draws a system at with the options it was read at, and `CoreOption`, one of a core's own options, which says what a config's value means for it, `choice`, what is wrong with one, `check`, and how a choice is typed, `typed`; `StoredCore.made_key`, what a core makes a key one for as it runs; `dump_core`, `save_core`, and `load_core`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#cores) |
| `appdata/coremap.py` | the cores' mappings, `data/cores/<core>.yaml`: which of a core's options a setting sets (`CoreMapping`, a `MappedOption` for each setting), reading one (`load_core_mapping`), and what is wrong with one against the core's options and the settings list (`core_mapping_problems`); `scales`, the scale each choice of an option is, for the setting that multiplies a frame | [scanning.md](topics/scanning.md#a-cores-mapping) |
| `appdata/shaders.py` | an app's shader facts, `data/shaders/<app>.json`: their closed schema (`ShaderFacts`, with `ShaderBuild`, `ShaderPreset`, `ShaderPass`, `ShaderTexture`, `ShaderValues`, `ShaderFile`, `ShaderParameter`; `declared`, a pass file's parameters through the files it reads), writing them deterministically (`dump_shaders`, `save_shaders`) and `load_shaders`, refusing a file edited by hand; `resolve_preset`, a preset as RetroArch loads it by itself (a `ResolvedPreset`: the root's passes and textures, each declared parameter and its value), or why reap can't use it (`UnusablePreset`; `OddPreset` for a chain RetroArch refuses in a way no preset of the pack shows); `shader_path`, a path written in one of the pack's files; `float32`, a number as RetroArch holds it, and `number`, a value's text as RetroArch reads one | [scanning.md](topics/scanning.md#the-shader-pack) |
| `appdata/presets.py` | a shader preset file by what RetroArch would load from it: `parse_lines`, a preset's lines by the rules of RetroArch's parser, which `reap-scan shaders` reads the pack with too; `Loaded` (its passes, each line read, a missing one as RetroArch's default, its textures, and every declared parameter's value), from a look's presets with its numbers laid over (`loaded_look`; `loaded_pack` for one preset) or from a file's text on a device (`loaded_text`; `Unfollowed`, with why, for one reap can't follow); `look_text`, the file reap writes for a look: a `#reference` for one preset (`preset_text`), every pass listed for several; `chain_problems`, what RetroArch would refuse or drop of a look's presets loaded as one chain; `differences`, the numbers two differ in; `number_line` and `number_text`, a number as RetroArch writes it and as a message shows it | [writing.md](topics/writing.md#retroarchs-shader-presets) |
| `appdata/apps.py` | `Apps`, the memoised lookup of the stored scans, the mappings, the settings list, the folder table, the cores' facts and mappings, the shader facts, and the accounts the mappings have a block for (`stored`, `scanned`, `mapping`, `accounts`, `settings`, `core`, `core_mapping`, `cores`, `folders`, `shader_pack`) | |
| `appdata/common.py` | what they share: `BUTTONS` and `SLOTS`, the checks of one value, what a model's facts were read from (`Probed`), `text`, `no_folder` (whether a folder's value is `none`), `on_the_card` (the folder a value written with `card:` names), the JSON forms, the atomic write, `data_dir` | |
| `device/adb.py` | `Adb`, `AdbDevice`, `DeviceLike`, `InstallResult`; a device file's bytes (`read`, through `exec-out cat` after a `[ -f ] && [ -r ]` check, `MissingFile` when it isn't there or can't be read) and whether a path exists (`exists`) | [writing.md](topics/writing.md#the-file-route) |
| `device/staged.py` | `staged`, a file's new bytes on the device beside it as `<file>.reap-tmp` while a block runs, and on the computer only while they are pushed; both gone however it ends | [writing.md](topics/writing.md#secrets) |
| `device/facts.py` | `DeviceFacts`, `read_facts`, `installed_packages`, `package_info` (`PackageInfo`, with an installed app's target SDK, uid, requested and granted permissions, and `dataDir`); `uri_grants`, the folders Android's grant table holds for a uid, each tree URI decoded by `uri_to_path`; `removable_volumes`, each SD card or USB stick Android knows, with its state (`Volume`) | [devices.md](topics/devices.md#how-a-device-is-identified), [install.md](topics/install.md#storage-access), [writing.md](topics/writing.md#where-a-place-is-now) |
| `config/builtin.py`, `config/user.py` | loading the built-in data (the system sets with it, and each `data/models/` file's blocks attached to its profile as `controller` and `screen`), and `config.yaml`; `read_text`, `yaml_place` and `over_lines`, a file of yours read, where YAML stopped in it, without quoting it, and a value YAML would join from two lines | [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md#model-profiles) |
| `config/validate.py` | checks on each tier, on the system sets and on the resolved config; the table of shader names: its shape in a tier, each `display.shader` value against the merged table, and `shader_problems`, a look against the shader facts, asked only for the looks your tiers touch; a core's options in a tier, a system's in the resolved config, and `no_options`, why reap knows none of a core's | [configuration.md](topics/configuration.md#validation), [settings.md](topics/settings.md#shaders) |
| `config/merge.py`, `config/match.py`, `config/resolve.py` | the seven tiers and where each value came from (`Resolved`), with the paths your own tiers set (`yours`); `resolve` puts the picked system set in between the built-in tiers and yours; `merge` starts a look afresh at a tier that gives it `presets`, and a theme's choices at one that names another theme | [configuration.md](topics/configuration.md#the-waterfall), [configuration.md](topics/configuration.md#system-sets) |
| `config/secrets.py` | what a config may say for a secret: a `Reference` to one (`secret:`, `env:`, `command:`) or `none`, and `secret_problem`, what is wrong with anything else, without quoting it; `SECRET_KEYS`, reap's own config keys that take one; `without_tokens`, a message with GitHub's tokens taken out | [configuration.md](topics/configuration.md#secrets) |
| `secrets.py` | `Secrets`, one run's look-ups, each made once: `look_up`, a secret's value or why there is none (`SecretError`); `missing`, what `reap doctor` can tell without running a command; `secrets.yaml`, read only where git ignores it. `handed_over` and `is_handed_over`, the salted slow hash of a secret, for an app whose file reap can't read; nothing calls them yet | [configuration.md](topics/configuration.md#secrets), [writing.md](topics/writing.md#secrets) |
| `config/settings.py` | `effective`, the value each setting takes (`InEffect`: the value, where it's from, and whether it's yours): the overrides' precedence, yours before a built-in one; `effective_options`, the same for a core's own options; `named_secrets`, each secret a tier names, an account's parts included, by its key, for `reap doctor` | [settings.md](topics/settings.md#overrides-for-one-app-core-or-system) |
| `config/options.py` | the cores' own options in a merged config: `options_of` a core, the `owner` of a name, the `running_core` of a system, `unused_options` with why, and `settle`, which puts each value in its core's own word; `listing`, the text of `reap config options` | [settings.md](topics/settings.md#a-cores-options) |
| `config/library.py` | the `library` block of a merged config, `library_of` (a `Library`: the command's words, the kinds, the GB kept free, with their defaults, the storage the artwork is to be on, and each system's set, `without_games` for `none`), and the words a config may use, `KINDS` and `STORAGES`; `ARTWORK_FOLDER`, a copy tool's folder for artwork on a storage; `command_words`, a command line split | [library.md](topics/library.md#what-you-write) |
| `config/paths.py` | a path on a device: `absolute`, one of yours under `device.storage`; `your_folder`, a `folders.*` value there, or None for `none`; `plain`, a folder as reap writes it; `alike`, as reap compares it, equal for any of its names; `volume_of`; `PRIMARY` | [settings.md](topics/settings.md#folders) |
| `config/card.py` | `put_on_card`, each folder of a merged config written with `card:` as its path on the device's one card, asked for only when there is such a folder; `card_root`, the device's one card, or a problem that names who asked; `card_notes`, what `plan` and `by-hand` say of them | [settings.md](topics/settings.md#a-folder-on-the-sd-card) |
| `config/keys.py` | the text of `reap config keys`: `listing`, an app's own keys with their menus, choices and defaults, and what its scan hasn't got; `no_keys`, why reap can't list an app's | [settings.md](topics/settings.md#finding-a-key) |
| `config/show.py` | the text of `reap config show`, given what the rules come to and the unused options | [configuration.md](topics/configuration.md#reap-config-show) |
| `data/defaults.yaml`, `data/system_sets.yaml`, `data/profiles.yaml` | the built-in data | [defaults.md](topics/defaults.md) |
| `data/settings.json` | the settings list: each setting's value type and allowed values | [settings.md](topics/settings.md#how-a-setting-is-defined) |
| `data/apps/<app>.scan.json`, `data/apps/<app>.yaml` | each app's stored scan (generated by `reap-scan apps accept`) and its mapping | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
| `data/cores/<core>.scan.json` | each core's stored facts: its `library_name`, the frame it draws each system at and its own options, with the branch and commit they were read at (generated by `reap-scan cores accept`) | [scanning.md](topics/scanning.md#cores) |
| `data/cores/<core>.yaml` | a core's mapping, for the three that have one: the option a setting sets, and its choice for each value | [scanning.md](topics/scanning.md#a-cores-mapping) |
| `data/folders.json` | the folder table: each system's folder under the ROM folder (generated by `reap-scan folders import`) | [scanning.md](topics/scanning.md#the-folder-table) |
| `data/shaders/<app>.json` | an app's shader facts: every preset of the shader pack in its APK, the values files they reference and each pass file's parameters, with the build they were read from (generated by `reap-scan shaders accept`; RetroArch's only) | [scanning.md](topics/scanning.md#the-shader-pack) |
| `data/models/<profile>.json` | each model profile's controller facts and screen facts, either `null` until it's probed (generated by `reap-scan models accept`; the four target models' controller facts imported from the earlier probe) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
| `pack/model.py`, `pack/settings.py` | pack entries and the refusal rules | [pack.md](topics/pack.md#settings-reap-refuses) |
| `pack/fetch.py` | a release's pack file and its cache | [pack.md](topics/pack.md#releases) |
| `pack/github.py`, `pack/html.py`, `pack/links.py`, `pack/compare.py` | Obtainium's GitHub and HTML sources, ported | [pack.md](topics/pack.md#resolving-an-entry-to-one-apk) |
| `pack/choose.py`, `pack/resolve.py` | choosing one APK; the resolver, memoised per run | [pack.md](topics/pack.md#choosing-one-apk) |
| `apk/axml.py`, `apk/signing.py`, `apk/inspect.py` | manifest (package, versions, min and target SDK, each `uses-permission` with its `maxSdkVersion`, the legacy-storage flag), signers, `ApkInfo` | [install.md](topics/install.md#download-and-inspect), [install.md](topics/install.md#storage-access) |
| `buildbot/index.py`, `buildbot/fetch.py` | the libretro buildbot's cores, for the cores step and `reap-scan`: its index (each build's CRC and day) and the choice of a build, and CRC-checked downloads | [retroarch.md](topics/retroarch.md#index-and-crc) |
| `themelist.py` | `ThemeList`, one run's look at the frontends' own lists of themes: `find`, a theme that is kept from an earlier run or that the list has (`Listed`), or None; `titled`, the name of the theme the list shows people under a title; `download`, one that isn't kept yet, whole or not at all, a failure once in a run; each error a `ThemeError`; each host's addresses (`_ARCHIVES`, `_LIST_FILES`); `holds`, whether a folder on the computer is a theme's | [writing.md](topics/writing.md#a-theme-from-the-frontends-list) |
| `run.py` | `DeviceRun`, `StepPlan`, `Asked`, `Outcome`, `Step` | [Steps](#steps) |
| `access.py` | `Access` (an app's storage model, whether it's granted, and what it can read and write by path on each volume); `storage_model`, Android's rules; `predict`, from an APK and the planned grants; `read`, from the device (`dumpsys package`, `appops get`); `op_allowed`, an app op's state, which the grants step also reads | [install.md](topics/install.md#storage-access), [install.md](topics/install.md#by-volume) |
| `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, a branch's head (`branch`) and when a commit was made (`committed`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the GitHub pick of a pack entry (`pack_release`) or of an app's own source in `defaults.yaml` (`source_release`), through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
| `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`, `obtainium`), registered in `SCANNERS`; `dart` holds the Dart readers, over a file's tokens, which `obtainium` uses; `esdemenus` reads ES-DE's menus for `esde` (each key's name on screen, menu and choices) and sweeps its source for a file that sets a key, `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin`, `flycastoptions` and `retroarch` use, `compiled`, the same walk a line at a time, and `code_only`, a text without its comments and quoted texts, which the core options reader uses, `if_holds`, whether a `#if` holds by C's rules, which `retroarch` and that reader use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, `armsx2`, `dolphin` and `flycast` the sweep alone, and `armsx2settings` its constants; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
| `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report (`Report`, which the cores' and the shader facts' reports extend) | [scanning.md](topics/scanning.md#the-app-scan) |
| `scan/coreoptions.py` | the reader of a core's own options: `read_options`, from the list RetroArch takes, as the core's Android arm64 build compiles it; the options its list has and the build leaves out; `Found`, which settles each option's choices and default for every reader; and what a `Spec` says for it (`Options`, `Set`, `Unset`, `Table`, `Open`, `Family`, and `Structs`, `Texts` and `Calls` for the next module's) | [scanning.md](topics/scanning.md#a-cores-options) |
| `scan/assembled.py` | `read_assembled`, the options of a core that puts its list together as it runs, from the statements of the function that does: a struct for each option (FinalBurn Neo, MAME 2003-Plus) or one filled again for each (NeoCD) | [scanning.md](topics/scanning.md#a-core-that-puts-its-list-together) |
| `scan/builtcore.py` | `check`, the options read against the built core: a `BuiltCore`, whose `holds` finds a key as a whole text, and `BuiltCores`, the buildbot's, kept under `var/sources/cores/` | [scanning.md](topics/scanning.md#the-check-against-the-built-core) |
| `scan/corespecs.py` | `Spec` and `SPECS`: each of the 24 cores' repository, branch and file, where its name's value is, the `Frame` of each system it may run with the options it goes by, the `Options` its own options are read by, and the build they're checked against | [scanning.md](topics/scanning.md#cores) |
| `scan/cores.py` | the core scanner: `newest`, the head of the core's branch; `library_name`, the reader of a core's name; `options`, its own options by its `Spec`; `off_default`, what is wrong with the options its frames were read at; `broken` and `gone_from_frames`, what reap's own data uses of a core's options and has gone; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
| `scan/folders.py` | the folder table's import: `read_layout`, a layout file's one folder for each of reap's systems; `check_against_scan`, each folder a system of the frontend's stored scan; `layout_label`, the layout's own name for the report | [scanning.md](topics/scanning.md#the-folder-table) |
| `scan/models.py` | the model probe's readers: the input nodes in `/proc/bus/input/devices`; the pad's descriptor, key layout file and classes in `dumpsys input`; key layout files; `getevent -p`'s ranges and numeric `getevent` events; the signal a press sent, through `KEYCODES` and `AXES`, Android's numbers; the `settings list` tables and the keys that changed between two reads. The session that drives them and reads the screens (`probe`, a `Session` of the facts, the raw texts and the warnings; `Refused` and `Aborted`, which carry the raw texts read before it stopped; `choose_device`), its folders under `var/probes/` (`write_session`, `write_refused`, `write_aborted`, `latest_session`, `session_facts`), what a probe of a part copies (`known_facts`, a `Known`), and `compare_model` | [scanning.md](topics/scanning.md#the-model-probe) |
| `scan/shaderpack.py` | the shader pack inside an APK: `pack_apk`, the APK the pack's rules give for an entry, resolved through `reap.pack` and kept under `var/sources/apks/`; `parse_lines`, a preset's or a values file's lines, `reap.appdata`'s reader with a scanner's error; `Files`, the pack's files; `declarations`, a pass file's `#pragma name` and `#pragma parameter` lines with its includes; `read_pack`, an APK's `ShaderFacts`, each preset's `unusable` worked out by `resolve_preset`; `compare_shaders` and `ShaderReport`, the report against the stored facts, with `Use`, what a built-in name uses of the pack, which `scan/cli.py` reads from `defaults.yaml` and `profiles.yaml` | [scanning.md](topics/scanning.md#the-shader-pack) |
| `scan/display.py` | the model probe's reader of `dumpsys display`: `parse_screens`, each built-in screen (`Shown`: a `Screen` and the rotation it was read at) and a warning for each display that isn't built in | [scanning.md](topics/scanning.md#the-model-probe) |
| `scan/cli.py`, `scan/__main__.py` | `reap-scan apps scan` and `accept`, `reap-scan cores scan` and `accept`, `reap-scan folders import`, `reap-scan models probe` and `accept`, `reap-scan shaders scan` and `accept`, and `python -m reap.scan` | [scanning.md](topics/scanning.md#running-it) |
| `install/wanted.py`, `cache.py`, `plan.py`, `grants.py`, `apply.py` | the wanted apps, the APK cache, per-app outcomes and the signer check, grants (each APK's storage grants, from its storage model on this device, and Obtainium's by key), installing | [install.md](topics/install.md) |
| `install/step.py` | `AppsStep`, `AppsPlan`, `GrantsStep` | [Steps](#steps) |
| `library/report.py` | your copy tool's report: its closed schema (`Report`, `Storage`, `Transfer`, `NotCopied`) in reap's words, `read_report`, and the `Refusal` that comes in its place; `Report.missing`, whether your library had none of a kind's folders | [library.md](topics/library.md#the-report) |
| `library/tool.py` | the tool's caller, the only code that knows its command line: `arguments`, `ask`, a report for one device, `copy`, one kind copied with the terminal handed over, and how that `Ended`, and `starts`, for `reap doctor` | [library.md](topics/library.md#the-command-reap-runs) |
| `library/check.py` | what reap works out from a report, with no device call: `disagreement`, whether the tool's folders are reap's, and `room`, whether a kind fits its storage (`Room`); `would_fit`, whether it would fit the other one, and `largest`, the systems to name when the games don't; `size` and `duration`, bytes and a time in words | [library.md](topics/library.md#how-the-two-tools-stay-in-step), [library.md](topics/library.md#space) |
| `library/record.py` | `library.json`, what the last reports had left and the last copy's speed (`load`, `save`), and `library.lock`, which one copy at a time holds (`hold`, `holder`) | [library.md](topics/library.md#what-reap-records) |
| `library/step.py` | `LibraryFilesStep`, `LibraryArtworkStep`, `LibraryGamesStep`, and the `LibraryPlan` each gives: its report, the `Copying` of each kind there is something left of, what they take on each storage, and the system files your library has (`system_files`), for the settings step; `ArtworkFolder`, where ES-DE looks for its artwork or is to look, or why none is copied | [Steps](#steps) |
| `cores/plan.py`, `sideload.py` | the core plan, sideloading | [retroarch.md](topics/retroarch.md) |
| `cores/step.py` | `CoresStep` | [Steps](#steps) |
| `obtainium/link.py` | the pack as deep links, as few as Android's argument limit allows, and sending one from a staged script | [obtainium.md](topics/obtainium.md#import) |
| `obtainium/applist.py` | Obtainium's own app list, read over adb, and what it lacks of the pack; which sent links arrived | [obtainium.md](topics/obtainium.md#reading-the-list-back) |
| `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
| `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`, `shader_preset`, `json`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `without_values`, a file's bytes with some keys emptied; a `shader_preset` only reads, since a preset is written whole, and so does `json`, a settings copy, which also says whether it `lacks` a key; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
| `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `ppsspp_binding`, `dolphin_expression`, `flycast_binding`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
| `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the bind slots, with the pad's name in each file that needs it (`_with_pad_names`), swapped by `SWAP` for `controls.layout: nintendo`, or, for a by-hand `binds` block, one instruction for the layout, which is the app's default where every slot's key starts so (`_binds_by_hand`), the app's own keys from the config over the settings that write the same ones (`_with_raw`), each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s (one that names a key with its `value`, and whether that is `yours`, for the step to read back) and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
| `settings/raw.py` | an app's own keys from the config, `with_secrets`, each secret they name looked up, or why it can't be had (`secret_value`, which `accounts` uses too); `raw_wanted`: each a `KeyChange` for a file adb can write, else an `Instruction`, or a `Note` where reap doesn't know the app's name for it | [writing.md](topics/writing.md#an-apps-own-keys) |
| `settings/accounts.py` | the accounts your config names that an app's mapping has a block for (`accounts_wanted`): a `KeyChange` for each part, looked up, all of an account's or none; a part whose key the config's raw keys name, as a `Note` | [writing.md](topics/writing.md#an-account) |
| `settings/rules.py` | the rules that work a derived value out, one handler per `RULES` name in `HANDLERS` (`integer_fit`, `resolution_fit`): `work_out` gives a `Derived` (the plain value and why) from a `Fit` (the screen, the native size, and why that isn't known where it should be) and the values in effect; `screen_of` and `app_fit` give a device's screen and an app's `Fit`, and `for_route` what the app's own setting goes up to; `core_fit` is a core's; `answers` is what each app's rules come to, for `config show` | [settings.md](topics/settings.md#values-reap-works-out) |
| `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value, and `conditions`, the keys a place is in use under, both judged, as `locate` is, by values `Given` for the level a scoped file is for where there are any; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `is_default`, whether the app uses a folder for a place by itself; `_picked`, the folders the app holds by a pick reap can read, and `holds_instead`, those of them reap knows by name and the app isn't asked for; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `picker_refuses`, the note for a folder Android's picker won't grant; `volume_of`, `is_volume_root`; `_plain`, a folder as reap writes it, and `_alike`, as reap compares it, equal for any of its names | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
| `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
| `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there, and `copy`, a settings copy, whose failure to read is no problem but a note (`unread`); `same`, whether a key holds its wanted value, an absent key by what it `reads_as` (the value below it, its default or the unbound word); `held_secret`, all that is said or kept of a secret the app has; `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file, or one the app makes only as it saves, created, then read back and compared with the bytes pushed; `FileWork`, one file's work, its every byte for a file written `whole`, which is written only over the bytes it was decided on, `OptionsFile`, what a core options file has beside its changes: what it starts as, what to record, and whether an option has `changed` since it was read, `KeptKeys`, what a file's keys count as until they are written, and `KeptFile`, what is to become of its record, `Copies`, one system's files to copy, `ThemeCopy`, a theme to copy, `AppWork`, one app's work, which the step, `scoped`, `moving`, `system_files` and `copying` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
| `settings/on_record.py` | a value you changed on the device: `decide`, whether one is right, to write or to leave, by the device's value and the one on record, for a core's options and for a file's keys; and `FileKeys`, one such file in one run: which of its keys go by the rule, by the stored scan, what becomes of each, the notes on those left, what is to go on record, and the theme's keys that come off it; `held_to_plan`, in `apply`, the keys `plan` didn't list or showed with another value | [writing.md](topics/writing.md#a-key-you-changed-on-the-device) |
| `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`), with the wrong ones the app holds; `_refusals`, the folders never moved from, since another place of any app, or a folder you picked in one, uses them, one of your folders (`_yours`) is in them, they are in or around a ROM folder (`_rom_roots`, `_roms_in`), or they may hold your games, since `folders.roms` is `none` and the app doesn't use them by default, each compared by any of its names; `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
| `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder), from what reap wants at each `_Level`, the core's and each of its systems' (`_levels`, with `_frame`, the size a rule goes by, which `options` gives), each with its look, whose switch `_looks` adds to the level's changes; the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_known_rom_folders` (those reap knows by name, for a pick to say which the app has instead), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes`; `_own_missing`, whether a file of the app's own isn't there yet, and `_shares_core_file`, which `options` uses too | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
| `settings/theme.py` | a frontend's theme (`theme_wanted`): the theme's folder found on the device, or the one that ships in the app; or the one that is to be copied, from your workspace or as `reap.themelist` downloads it; its keys, each choice checked against what the theme declares; or, for one that is nowhere, the instruction to get it; whether it is missing from the device, for its keys to come off the record; and `named_keys`, the keys your config has a line for | [writing.md](topics/writing.md#a-frontends-theme) |
| `settings/theme_copy.py` | a theme copied from your computer: in `plan`, its folder in your workspace (`on_computer`), where it goes and what stands in its way there (`place_for`), its files with their sizes and what it waits for (`theme_copy`), and how much is free on a storage (`free_on`); in `apply`, the copy (`copy_theme`), pushed beside its place first and given its name when whole; and the folders a stopped copy left (`left_themes`) | [writing.md](topics/writing.md#a-theme-copied-from-your-computer) |
| `settings/shaders.py` | an app's looks from its own shader pack, for an app whose mapping has a `shader` block: `Looks`, one app's run, which gives each level (the app, a core, a system) its switch and decides its preset: whether the preset's place is in use there, by the place's stored conditions (`_judge`); where the pack is on this device (`_prepare`); the preset created, rewritten when it loads what reap last wrote, recorded when it is the config's already, or left with a note (`_preset`); a shader of yours that covers a level, which a built-in look leaves alone (`_yours_below`, `_whose`); the other presets in a core's folder (`others`); and the app's notes, among them what its own record says of its pack (`close`) | [writing.md](topics/writing.md#retroarchs-shader-presets) |
| `settings/mapped.py` | each option of a core in effect at one level, as a `Wanted`: from the config's options and from the settings the core's mapping has a line for, the most specific first (`wanted_options`), with a note where an option you named beats a setting of yours, or the core hasn't got the scale; and `reached`, the settings that reach a core of an app, which `scoped` and the step leave the note `no key for it` out for | [settings.md](topics/settings.md#a-setting-that-reaches-a-cores-option) |
| `settings/options.py` | the cores' own options, for an app with places that take their keys from the cores: `core_options` gives each core of the enabled systems its options file, and a system one where it wants another value than its core's file gives, from the options in effect at each `_Level`, each one right, to write or to leave by `on_record`'s `decide`; `_Start`, what a new file starts as; and the notes, one for a switch of the app's that keeps the files from being read. It gives them as a `CoreOptions`, worked out before `scoped` runs and added to the app's work after it (`add_to`): `frame` gives the frame a system's core draws at the options its games get, scaled where the core's mapping says how, or why it isn't known. `options_held_to_plan`, in `apply`, holds back the options `plan` didn't list or showed with another value | [writing.md](topics/writing.md#retroarchs-core-options-files) |
| `settings/system_files.py` | your system files and the app that needs them: `_system_files`, for each place the mapping's `system_files` covers, the files to copy (`_copied`, into a `_Filling`, less those a core looks for only beside its games, `_beside_games`, and those the app doesn't look for there, `_sought`, which `_passed_over` says; the systems' needs are judged by `_still_needs` once every system's files are known), or the instruction for one you pick, once yours is complete (`_picks`, with what's `_wrong` with it until then, and what `_passed_over` says), or only the app can fill (`_asked`), and the warning for a system that needs a file and has none (`_unmet`, `_lacks`), with those of yours that would do but for the folder they are in (`_would_do`); `_tree`, the files in a folder with their sizes, `system_files_to_come`, those your library has and the device hasn't, on their way or late (`Arriving`), `_differ`, which of some pairs aren't the same, `_taken`, the notes on your files whose place another has, `_not_compared`, those on the ones that can't be compared until they have come, `_untaken`, those on your files in none of the folders the app takes, and `_loose_notes`, the run's one on those in no system's folder; `_own`, whether a folder is in an app's own storage, where only the app makes folders | [writing.md](topics/writing.md#system-files) |
| `settings/copying.py` | `apply`'s copies of your system files, those `system_files` worked out: kept to the plan's (`_planned_copies`) and made (`_copy`), each beside its place first, never over a file already there and never in a folder made in an app's own storage | [writing.md](topics/writing.md#system-files) |
| `settings/arriving.py` | `Arriving`: your system files where your library has others than the device does. Those on their way count as there in `plan` (`brings`, `holds`, `fills`); those that are late don't, at another size either (`lacks`). `added`, what a folder holds with both taken in | [library.md](topics/library.md#the-system-files) |
| `settings/artwork.py` | a frontend's artwork folder, for the library's games step: `plan_artwork`, one app's, with where it is or will be, and, where `library.artwork` names another storage, the key that points the app there (`AppWork.pointing`), which the settings step leaves to the `library artwork` step; `artwork_folder`, the one a settings plan has, or why there is none; `artwork_missed`, in `apply`, whether the app looks there by then | [library.md](topics/library.md#where-the-artwork-goes) |
| `settings/kept.py` | what earlier runs left that holds a secret (`Leftovers`), which `plan` lists and `clear` sees to in `apply`: `to_empty`, the originals kept before their secrets were emptied; `left_on_computer` and `left_on_device`, the copies a stopped run left, a theme's among them; `without_secrets`, a file's bytes with each secret emptied | [writing.md](topics/writing.md#secrets) |
| `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file, and each instruction that names a key judged by the app's settings copy of it (`_read_back`, with `_copy_shows`, the value the copy shows, and `_in_words`, that value as the app shows it); `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed: it launches the app once for a first run and waits for the files and folders it makes (`_to_make`, `_open_once`, `_wait_for`), or else closes it, opens it once more where a shader preset waits for the app to unpack its bundle (`_await_unpack`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, copies a theme before its keys are written, writes each file, copies the system files, and lists and records the instructions; `_option_notes`, the config's core options that do nothing | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#reading-a-setting-back), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
| `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing a plan, its outcomes, and what is yours to do (`render_by_hand`) | [Steps](#steps) |
| `commands/` | `common` (loading config, choosing devices), `devices`, `config`, `doctor`, `plan_apply`, `by_hand`, `pack` | [cli.md](topics/cli.md) |
| `cli.py`, `__main__.py` | parsing, dispatch, turning a `ReapError` into exit code 1 | [cli.md](topics/cli.md) |

## Steps

The contract lives in `reap/run.py`:

- **`DeviceRun`:** one device in one run. It holds the context, the device, its facts, the resolved
  config, the pack, the installed packages and the device's state. The installed packages are read
  once for planning. During apply, the pipeline re-reads them before each step, so
  each step sees what the earlier steps actually did.
- **`Step.plan(run, earlier) -> StepPlan`:** decides and changes nothing. Earlier steps haven't run
  yet, so a plan is a prediction: the device as it is, plus what earlier steps plan to change.
  `earlier` maps the names of the steps before it to their plans, and is read-only.
- **`StepPlan`:** the step's own data, the lines `reap plan` prints, and `changes`, `failed`,
  `problems` and `notes`; `asked`, everything the step has for you to do, whether or not `lines` has it, for `reap by-hand`;
  `waiting`, that its changes are all yours to make, with nothing for `apply` to change first, a folder to pick included; and
  `idle`, that the step has no part in this run, so `apply` passes it over and never names it. A later step can still read its plan;
  and `unchecked`, that it couldn't look at something, so `plan` doesn't end with `nothing to do`.
- **`Step.apply(run, plan, earlier) -> list[Outcome]`:** carries out its own plan and nothing else,
  but first checks that what the plan predicted still holds, because an earlier step may have failed.
  Work whose precondition is gone becomes a failed `Outcome`, not an action. For example, a grant for
  an app whose install failed isn't attempted. It records what it did in `run.state`.
- **`Outcome(ok, message, pending, stopped)`:** one line of `reap apply` output. `pending` means it waits on
  you, for example the Obtainium import tap, and makes the run exit 2
  ([cli.md](topics/cli.md#exit-codes)). `stopped` means you pressed Ctrl-C in a step that catches it, as a copy of your library
  does: no later step runs, and no further device.

The steps, in the order [install.md](topics/install.md#order-of-an-apply) gives and why:

| step | class | reads from earlier steps |
|---|---|---|
| `apps` | `install.step.AppsStep` | nothing |
| `grants` | `install.step.GrantsStep` | `apps` |
| `cores` | `cores.step.CoresStep` | `apps` (RetroArch's plan) |
| `library files` | `library.step.LibraryFilesStep` | nothing |
| `settings` | `settings.step.SettingsStep` | `apps` (the plan), `grants` (the planned grants), `library files` (the system files your library has, and whether they are being copied) |
| `library artwork` | `library.step.LibraryArtworkStep` | `library files` (what it takes, and whether it stopped), `settings` (ES-DE's artwork folder, and in `apply` the key that points ES-DE at it, which `SettingsStep.point_artwork` writes; both through the functions `pipeline.py` hands it). Its plan holds that of `library games`, since only the report on both kinds says whether the artwork will come |
| `obtainium import` | `obtainium.step.ObtainiumImportStep` | `apps` |
| `library games` | `library.step.LibraryGamesStep` | `library artwork` (its plan), `settings` (in `apply`, whether ES-DE looks where the artwork goes, through the function `pipeline.py` hands it) |

The apps step's plan data is an `AppsPlan` (`reap.install.step`). Later steps ask it about apps:
`get(key)` for one app, `failure(key)` for why a wanted app has no plan (so "RetroArch failed" is told
apart from "RetroArch isn't wanted"), and `installed_after(installed)` for what the device will have
once the apps step has run. They don't work these out from `AppPlan` fields themselves.

Rules:

- **Order:** the order lives in `pipeline.default_steps` and nowhere else.
- **Outcomes are printed as each step ends:** `apply_device` hands them to the command's `show`, and also returns them all for the exit code.
- **State is saved after each step, and written only when it changed** (`DeviceState.save`). `library games` records nothing in it, so a
  second run beside a long copy never has its `state.json` overwritten. The library's own record and lock are `reap.library.record`'s.
- **Reading other steps:** a step reads only earlier steps' plans, by name (`earlier["apps"].data`),
  and never a later step.
- **Flags:** a flag belongs to the step that uses it, for example `CoresStep(reinstall=…)` or
  `ObtainiumImportStep(reimport=…)`. That way `plan_device` never grows a parameter. `--no-library` leaves the library's
  steps out of `default_steps`.
- **Run-wide caches:** they belong to the step object, such as the apps step's `Resolver` and the cores
  step's index cache. `default_steps` builds the steps once per run, and every device shares them.
- **Hooks between features** go through constructor arguments assembled in `pipeline.py`, never
  through imports, because a lower layer can't import a higher one.
- **Errors:** a step reports what it can pin on one item (an app, a core, a grant) in its own plan
  or outcomes, and carries on with the rest. A failure that all of one step's items share, such as an
  unreadable core index or a blocked RetroArch, is reported once as that step's own problem, and the
  other steps carry on. Anything else it raises as a `ReapError`, and the pipeline stops that device:
  - in planning, the device's plan shows the error and nothing is applied to it;
  - in apply, the outcomes so far are kept, and the step's failure names the steps that didn't run.

  Either way the run goes on to the next device ([install.md](topics/install.md#order-of-an-apply)). The
  pipeline keeps outcomes only from steps that finished, which is why the apps and cores steps catch
  errors per app and per core.

## Testing seams

| seam | in code | in tests |
|---|---|---|
| devices | everything takes a `DeviceLike` | `tests/fakes.py` (`FakeDevice`, whose files are `remote_files` and `remote_dirs`, read, pushed, listed by `ls -A1` (files and folders) and by `find` with each file's size, compared by `cmp -s`, and changed by `mkdir -p`, `cp`, a `mv` of a file or folder onto a path that isn't there, a `mv -n`, and an `rm -f` of a `.reap-tmp` copy, the only removal it allows, with `deleted` listing each copy removed, and which with `shared_storage` finds a path by any of its names, as Android's shared storage does; `InstallingDevice`, whose installs show up in its package list and in `dumpsys package`, whose `pm grant` and `appops set` take effect, and which answers the settings step's other commands quietly; `FakeAdb`), `tests/fakeretroarch.py` |
| network | `Http(transport=…)` | `tests/fakenet.py` (`FakeWeb`, which fails on any URL it doesn't know). The one live test runs only with `REAP_LIVE=1` |
| time | `reap.state.now`, `reap.cores.sideload.sleep`, `reap.settings.step.sleep` | replaced with `monkeypatch` (the settings step's for every test, in `tests/conftest.py`) |
| APK files | parsed by `reap.apk` | built by `tests/apkbuild.py` (no Android SDK), with any other members given as `files` |
| a secret | `Secrets(path, env=…)`; `command:` and `git` are started as they are | `tests/test_secrets.py`: a made-up environment, a made-up command run by this Python, a git repository made for the test |
| your copy tool | `library.command` in the config | `tests/fakelibrary.py`: a script that prints the report a test gave it, by the sets and the artwork's storage it is told, pretends to copy so that the next report has less left, can be stopped part-way as by Ctrl-C, and writes down how it was started |
| the CLI | `reap.cli.main(argv, adb=…, http=…, out=…, err=…, ask=…)` | called directly |
| the maintainer CLI | `reap.scan.cli.main(argv, out=…, err=…, cache=…, scanners=…, data=…, adb=…, ask=…, clock=…, specs=…, http=…)` | called directly in `tests/test_scan_cli.py`, with a fake cache (`FakeCache`), a fake scanner, a temporary `data/`, for `cores` a cache of branch heads (`BranchCache`) and made-up `Spec`s, for `folders` a made-up layout, for `models` a `FakeAdb`, scripted answers and a fixed date, and for `shaders` a made-up APK and a `FakeWeb` |
| a shader pack | `reap.scan.shaderpack.read_pack(apk)`; `declarations(files, shader)` over a `Files` | `tests/test_scan_shaderpack.py`: a made-up APK from `tests/apkbuild.py` with a few presets, values files and shader files under the pack's folder, never RetroArch's own; a `Files` over a dict for one shader; `tests/test_appdata_shaders.py`: made-up `ShaderFacts` for the resolver and the loader |
| the model probe | `probe(dev, ask, …)`; `reap.scan.models.sleep` between reads while the pad comes back | `tests/test_scan_models.py`: a `FakeDevice` scripted as a Nova whose pad re-enumerates after each change and which prints a `dumpsys display`, and answers scripted by prompt; `sleep` replaced with `monkeypatch` |
| git | `GitCache(root, run=…)` | `tests/test_scan_git.py`: a made-up local repository, fetched by `file://` URL, its branch heads listed, and runners that count fetches, move a tag mid-fetch, swallow the one-go fetch so its files never arrive, or fail as a missing `git` does |
| app source | each scanner's `scan(tree)` | `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py`, `tests/test_scan_melonds.py`, `tests/test_scan_watermelonds.py`, `tests/test_scan_hakux.py`, `tests/test_scan_armsx2.py`, `tests/test_scan_dolphin.py`, `tests/test_scan_flycast.py` and `tests/test_scan_flycastoptions.py`: a `DictTree` over a made-up source tree; melonDS's tree lives in `tests/melonds_tree.py`, and WatermelonDS's tests overlay it with the fork's files; Flycast's lives in `tests/flycast_tree.py`; ARMSX2's settings files live in `tests/armsx2_tree.py`, which `tests/test_scan_armsx2settings.py` reads on their own |
| native sizes | `reap.scan.apps.native.read_natives(tree, frames)` | `tests/test_scan_native.py`: a `DictTree` of a made-up file or a few, and a `Frame` for each way a number is given |
| a core's options | `reap.scan.coreoptions.read_options(tree, options)` | `tests/test_scan_coreoptions.py`: a `DictTree` with a made-up options file, its headers and its build file |
| the options of a core that puts its list together | `reap.scan.assembled.read_assembled(tree, options)` | `tests/test_scan_assembled.py`: a `DictTree` with a made-up core for each of the three ways, and `Options` for each |
| a built core | `reap.scan.builtcore.check(read, core, commit, committed, names_commit)`; `BuiltCores(http, folder)` | `tests/test_scan_builtcore.py`: a `BuiltCore` of a few made-up bytes, and a `FakeWeb` buildbot that serves one, which `tests/test_scan_cli.py` uses too |
| core source | `reap.scan.cores.library_name(tree, spec)` | `tests/test_scan_cores.py`: a `DictTree` per shape of `retro_get_system_info` (a literal, a same-file `#define`, a macro in another file, a build define, a call) and a made-up `Spec` for each |

## Where revision 2 plugs in

Revision 2 adds three features ([spec.md](spec.md#12-app-settings-in-config), features 12–14):

- declaring settings ([settings.md](topics/settings.md));
- knowing each app's settings ([scanning.md](topics/scanning.md));
- writing them ([writing.md](topics/writing.md)).

Every unit below exists and is in the [layer table](#layers). What the settings step doesn't do yet is in
[spec.md's Status](spec.md).

```
FEATURE 2 · KNOWING                maintainer: `reap-scan` (reap.scan)
  app source at a release ── reap-scan apps ───► data/apps/<app>.scan.json  every key, place and system, generated
    (bare git cache)            + you map ─────► data/apps/<app>.yaml       a route per setting
  core source at its branch ─ reap-scan cores ─► data/cores/<core>.scan.json name, frame sizes and options, generated
                                + you map ─────► data/cores/<core>.yaml      the option a setting sets (three cores)
  a library layout ─ reap-scan folders import ─► data/folders.json          each system's ROM folder, imported
  a device you hold ──────── reap-scan models ─► data/models/<profile>.json a profile's controller: and screen: facts, generated
  RetroArch's APK ───────── reap-scan shaders ─► data/shaders/retroarch.json every preset and parameter of its shader pack, generated
                                                       │
                                                       │ read through reap.appdata, by
                                                       │ features 1 and 3
                                                       ▼
FEATURE 1 · DECLARING              you: `config.yaml` (reap.config)
  data/settings.json  the settings, types ──┐
  data/defaults.yaml  the default scheme ───┼──► waterfall ──► validate ──► resolved settings
  config.yaml         device:, settings:, ──┘    7 tiers       settings against      │
                      apps.<k>.settings|raw,                   settings.json; raw    │
                      cores.<k>.settings|options               keys and core options │
                      systems.<k>.settings|options             against stored facts  │
                                                                                     ▼
FEATURE 3 · WRITING                `reap plan` / `reap apply` (reap.settings)
  apps ──► grants ──► cores ──► library files ──► settings ──► library artwork ──► obtainium import ──► library games
   │         │                                       │
   │         │                                       ├─ 1. device.controller_mode, through the model's switch
   │         │                                       └─ 2. each app, in this order:
   │         │                                             build ─► access ─► places ─► read ─► changes ─► write
   │         │                                                        ▲
   │         └── grants what each app asks for ───────────────────────┤ reap.access: what an app can reach here
   └── each APK says what its app asks for ───────────────────────────┘   (plan: APK + planned grants;
                                                                           apply: the device)
       changes go by each setting's route:
         file        diff the managed keys ─► close, write, read back; a core's, a folder's or a
                     system's file that isn't there is created, and
                     so is one the app makes only as it saves
         by hand     listed once per text, recorded in state.json; pending, as it needs you; `reap by-hand` lists all;
                     a key the app's settings copy carries is read back: gone when done, else listed while it's yours
         a pick      the same, but listed until the app holds the folder, where reap can read that
         import      ┐ not built yet: a note
         automation  ┘
         an encoder writes each value in the app's encoding; folders go by their places
         a look     a preset written whole for the system, the core or the app, and the switch in that level's file
         an option  a core's own, yours or one a setting reaches, in its options file or a system's; one changed on the device since is left,
                    and so is a key of a file the mapping lists in kept_on_device
```

| unit | layer | holds | reads | writes |
|---|---|---|---|---|
| `reap.appdata` | 1 | loading the settings list, the stored scans, the mappings, the cores' facts and mappings, the folder table, the models' facts and the shader facts; a shader preset as RetroArch loads it, from the pack or from a file on a device | `data/settings.json`, `data/apps/`, `data/cores/` (`load_core`), `data/folders.json` (`load_folders`), `data/models/` (`load_model`), `data/shaders/` (`load_shaders`) | for `reap-scan apps accept`, the stored scan (`save_stored`) and the mapping's one `reviewed` line (`save_reviewed`); for `reap-scan cores accept`, the core's facts (`save_core`); for `reap-scan folders import`, the folder table (`save_folders`); for `reap-scan models accept`, the models file (`save_model`); for `reap-scan shaders accept`, the shader facts (`save_shaders`) |
| `reap.config` (already exists) | 2 | the settings, their overrides and raw keys, merged and validated | built-in data, `config.yaml`, `reap.appdata` | nothing |
| `reap.scan` | 3 | the maintainer command `reap-scan`: release rules, git caches, scanners, the core scanner, the folder import, the check against the built cores, the model probe, the shader pack's reader, compare and accept | app and core source through `git`, a library layout file, a device, the pack resolver, RetroArch's APK through `reap.apk`, the built cores through `reap.buildbot` | `data/apps/`, `data/cores/`, `data/folders.json`, `data/models/<profile>.json` (attached to its profile as `controller:` and `screen:` at load), `data/shaders/retroarch.json`; the caches under `var/sources/`, the downloaded APKs and cores among them, and the probe sessions under `var/probes/` |
| `reap.access` | 3 | what an app can read and write by path on each volume of a device, and through its picker ([install.md](topics/install.md#by-volume)): predicted from its APK and the planned grants, or read from the device | `reap.apk`'s facts, `reap.device` (`dumpsys package`, `appops get`) | nothing |
| `reap.settings` | 5 | `SettingsStep`: format handlers, encoders, wanted values, places, the controller mode, the files, the looks, the cores' options | the resolved config, `reap.appdata`, `reap.access`, the device, `state.json`, the plans of the apps, grants and `library files` steps | files and the controller switch on the device (a core's, a folder's or a system's file, or one the app makes only as it saves, created where it isn't there, a shader preset whole), copies of your system files in the apps' folders, `state.json` (`settings`, `places`, `presets`, `options`, `kept`, `themes`), originals under `var/devices/<serial>/` |

- **`reap.appdata` sits at layer 1,** because `reap.config`, `reap.scan` and `reap.settings` all read
  it, and a unit imports only from lower layers.
- **`reap.scan` sits at layer 3,** beside `reap.run`, and neither imports the other. It's the only
  unit that needs `git`: `reap.secrets` asks it one thing, whether your workspace's `secrets.yaml` is ignored, and does without where
  it isn't installed. It also adds the second entry point, `reap-scan`. Its shader
  reader downloads RetroArch's APK itself, into a cache of its own: the apps step's APK cache is `reap.install`'s, a
  layer above.
- **There is no class per app; the concerns stay separate.** The user decided this on 2026-10-14
  ("keep them separate"), on the reasons in
  [the review](../plans/2026-10-14-app-facts-review.md#74-one-class-per-app-or-separate-concerns):
  - **Different times and people:** scanning is maintainer-only and needs `git`, and `reap` never
    imports it.
  - **Data is checked on every release:** a key a mapping uses goes Broken in the report. A key in code
    wouldn't.
  - **New settings stay code-free** ([settings.md](topics/settings.md#adding-a-setting)).
  - **No drift:** every app goes through the same tested code to locate, close, read and write.

  So an app is data: its stored scan and its mapping. The only code per app is its scanner. A quirk the
  data can't express gets a named handler, such as an encoder that the mapping names, not an app class.
- **`reap.access` sits at layer 3,** because it reads `reap.apk`'s facts (layer 2), and both the grants
  step (layer 4) and the settings step (layer 5) use it. The grants step uses it for the all-files app op
  and the storage permissions each app asks for.
- **The units below serve it too:**
  - `reap.apk` reads what an APK asks for in storage access: target SDK, storage permissions with their
    `maxSdkVersion`, and the legacy flag;
  - `reap.device` reads an installed package's storage state, a file's bytes, whether a path exists, and
    Android's grant table;
  - `reap.install`'s grants step takes each app's storage grants from its APK, through `reap.access`.
- **`SettingsStep` goes in `default_steps`** between the cores step and the Obtainium import
  ([writing.md](topics/writing.md#the-settings-step)):
  - a sideload starts RetroArch, and a normal exit rewrites its config
    ([retroarch.md](topics/retroarch.md#note-for-the-settings-revisions)), so the step closes each app
    before writing ([writing.md](topics/writing.md#closing-an-app));
  - like every step, it plans from the device as it is and re-checks at apply time. For each app it goes
    build, access, places, read, changes, write
    ([writing.md](topics/writing.md#the-settings-step));
  - an app installed in the same run may have no files until it first runs.
- **Its testing seams** ([Testing seams](#testing-seams)):
  - made-up source trees for the scanners, and a local git repository for the caches;
  - `getevent`, `dumpsys input` and `settings list` output on `FakeDevice` for the probe;
  - `dumpsys package`, `appops get`, `dumpsys activity permissions` and `settings get` output, and device
    files, on `FakeDevice` for `reap.access` and the settings step;
  - a made-up setting in test data, for the structural check in
    [settings.md](topics/settings.md#adding-a-setting), planned and written by the step.

## Changing the architecture

- **A new package or top-level module:** add it to the layer table in the same change, or the test
  fails.
- **A new step:** implement `Step`, add it to `default_steps` at its place in the order, and update
  [install.md](topics/install.md#order-of-an-apply).
- **An import that would point upward:** that's a design change. Change this doc first.

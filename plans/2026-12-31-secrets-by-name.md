# Secrets by name: implementation plan

> **For agentic workers:** use superpowers:executing-plans, or superpowers:subagent-driven-development, task by task. Each task's code
> is a patch, complete: take it out of this file with the command in the task and apply it with `git apply`.

**Status:** built 2026-12-31 (`5e28462`, `ae5a3b8`, `d09cfb6`). The patches below are as they were built from; what the builder and the review
changed since is in `tasks/2026-12-31-secrets-by-name.md` and in git.

**Goal:** a secret key of an app's own takes a name in `config.yaml` and never the value, and the value shows nowhere on its way to the
app.

**Architecture:** what a config may say is `reap.config.secrets` (layer 2), checked as the config loads. Looking a name up is a new unit,
`reap.secrets` (layer 3). The settings step fills the names in just before it works out an app's own keys, so everything after that treats
the value as it treats any other, but for three places: what `plan` says of the app's side (`held_secret`), the copy on its way
(`reap.device.staged`), and the original kept (`reap.settings.kept`).

**Tech stack:** Python 3.11+, PyYAML, pytest. No new dependency: `hashlib.scrypt` is the standard library's.

**Spec:** `plans/2026-12-31-esde-settings-design.md`, piece 1: "A secret's forms", "Secrets (piece 1)" with its table, the `secrets.yaml`
shape, the secret rows of "Enforced by code, or convention", and row 1 of the build order. The docs are changed already (`docs/spec.md`
features 12 and 14, `docs/topics/configuration.md#secrets`, `docs/topics/writing.md#secrets`).

## Global constraints

- Only piece 1. No `accounts:` block, no Obtainium token.
- Every secret in a test or a trial is made up and says so. No real credential is read, from anywhere.
- Nothing runs against the main checkout's `var/`, and no handheld is touched.
- No stored-file format number changes. No golden or expected-output tests.
- No message quotes a file's text or a command's output where a secret may be: a place (file, line, column) or an exit code instead.
- A commit is a subject line only: no body, no trailers.
- Both Pythons pass before a task is done: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.

## Files

| file | change | task |
|---|---|---|
| `src/reap/config/secrets.py` | new: `Reference`, `reference`, `secret_problem`, `NONE`, `SECRET_NAME` | 1 |
| `src/reap/secrets.py` | new: `Secrets` (`look_up`, `missing`, `named`), `handed_over`, `is_handed_over` | 1 |
| `src/reap/config/user.py` | `read_text`, `yaml_place`; no error quotes the file | 1 |
| `src/reap/errors.py`, `src/reap/workspace.py` | `SecretError`; `secrets_path`, `staging` | 1 |
| `docs/architecture.md`, `docs/topics/configuration.md`, `docs/topics/writing.md`, `.gitignore` | the new units and modules; what the pre-flight changed; `secrets.yaml` ignored | 1 |
| `src/reap/device/staged.py` | new: `staged`, a copy that is gone however its step ends | 2 |
| `src/reap/settings/kept.py` | new: what earlier runs left, listed and cleared | 2 |
| `src/reap/device/adb.py`, `src/reap/settings/formats.py` | errors without the file's text; `without_values` | 2 |
| `src/reap/settings/files.py`, `src/reap/settings/step.py` | `rewrite` uses `staged` and keeps an emptied original; the step lists and clears leftovers | 2 |
| `src/reap/config/validate.py`, `show.py`, `settings.py`, `commands/config.py` | the value refused, the name shown, `named_secrets` | 3 |
| `src/reap/settings/raw.py`, `files.py`, `step.py` | `with_secrets`, `held_secret`, one `Secrets` for a run | 3 |
| `src/reap/appdata/scan.py`, `src/reap/commands/doctor.py` | a check's message without a secret; the doctor's line | 3 |

## Decisions

- **`netplay_nickname` is not a secret,** so the old backlog question ends: it's the name RetroArch shows everyone in a netplay lobby.
- **The pre-flight's findings are in the patches** (2026-12-31): a link to a file git tracks is refused; a copy left beside a core's or a
  folder's file is found; a value cut short by YAML's `!` or `&` is refused; a private key reap can only note is looked up nowhere.
- **Left for the backlog:** a refused `rm` after the copy landed still fails the file; originals kept under a package name an app no
  longer has; a secret in a commented-out line of an original; a copy on the device of an app that is no longer wanted.

## Review focus

What a person will meet that the design doesn't spell out. Each has its test, in the task named.

1. A password that YAML trips over, such as `*abc` or `a: b`, typed in either file: the error gives the place and none of it (1, 3).
2. A PIN or a `yes` in `secrets.yaml` without quotes: it's the text as typed (1).
3. A device unplugged between the copy and its removal, with the file already right: the next `plan` still lists the leftover (2).
4. `secrets.yaml` tracked by git although `.gitignore` names it: refused, with what to do (1).
5. A password manager behind a `command:`: asked once for all devices and for both halves of an `apply` (1, 3).

## Task 1: The forms, and looking a name up

**Produces:** `secret_problem(value) -> str | None`, `reference(value: str) -> Reference(form, name)`, `NONE`; `Secrets(path, env=None)` with
`look_up(value: str) -> str` (raises `SecretError`), `missing(value: str) -> str | None`, `named() -> dict[str, str]`;
`handed_over(value) -> dict[str, str]`, `is_handed_over(value, record) -> bool`; `read_text(path) -> str`, `yaml_place(exc, text) -> str`;
`Workspace.secrets_path`, `Workspace.staging(serial)`.

Nothing uses the forms yet, so a config behaves as before, but for its YAML errors.

- [ ] Take the patch out and apply its tests alone, then run them: they fail, or don't import.

```bash
awk '/^~~~~diff task-1$/{f=1;next} /^~~~~$/{f=0} f' plans/2026-12-31-secrets-by-name.md > /tmp/task-1.patch && git apply --include='tests/*' /tmp/task-1.patch
```

- [ ] Apply the rest, and run them again: they pass.

```bash
git apply --exclude='tests/*' /tmp/task-1.patch && uv run --isolated --python 3.13 pytest -q tests/test_secrets.py tests/test_validate.py tests/test_architecture.py
```

- [ ] Run the suite on both Pythons, then commit: `Secrets by name: the forms, and looking one up`

~~~~diff task-1
diff --git a/.gitignore b/.gitignore
index 26d8f00..f8eb458 100644
--- a/.gitignore
+++ b/.gitignore
@@ -8,3 +8,6 @@ var/
 
 # APKs the user supplies (may be paid software; never committed)
 extra-apks/
+
+# the values of secrets a config names; never committed
+secrets.yaml
diff --git a/docs/architecture.md b/docs/architecture.md
index a7f8714..42bf401 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -62,7 +62,7 @@ pack release ──────fetch──────────────
 |---|---|---|
 | `__init__.py` | `__version__` | |
 | `errors.py` | `ReapError` and its subclasses. A `ReapError` reaching the CLI prints `reap: error: …` and exits 1 | [cli.md](topics/cli.md#exit-codes) |
-| `workspace.py` | paths under the workspace | [cli.md](topics/cli.md#workspace) |
+| `workspace.py` | paths under the workspace, `staging`, where a file for a device waits, among them | [cli.md](topics/cli.md#workspace) |
 | `state.py` | `DeviceState`: reads `state.json` and writes it atomically, with what the settings step listed, where it found each place, each shader preset it wrote, and each core option it wrote or found right (`OptionsRecord`); `now()`; `write_json_atomic`, which the APK cache index and the signer records also use | [install.md](topics/install.md#state-and-cache) |
 | `context.py` | `Context`: workspace, adb, http, output streams, the yes/no prompt | |
 | `net.py` | `Http`: HTTPS only, browser headers, `GITHUB_TOKEN`, conditional downloads | [pack.md](topics/pack.md#http) |
@@ -84,7 +84,7 @@ pack release ──────fetch──────────────
 | `device/adb.py` | `Adb`, `AdbDevice`, `DeviceLike`, `InstallResult`; a device file's bytes (`read`, through `exec-out cat` after a `[ -f ] && [ -r ]` check, `MissingFile` when it isn't there or can't be read) and whether a path exists (`exists`) | [writing.md](topics/writing.md#the-file-route) |
 | `device/staged.py` | `staged`, a file's new bytes on the device beside it as `<file>.reap-tmp` while a block runs, and on the computer only while they are pushed; both gone however it ends | [writing.md](topics/writing.md#secrets) |
 | `device/facts.py` | `DeviceFacts`, `read_facts`, `installed_packages`, `package_info` (`PackageInfo`, with an installed app's target SDK, uid, requested and granted permissions, and `dataDir`); `uri_grants`, the folders Android's grant table holds for a uid, each tree URI decoded by `uri_to_path`; `removable_volumes`, each SD card or USB stick Android knows, with its state (`Volume`) | [devices.md](topics/devices.md#how-a-device-is-identified), [install.md](topics/install.md#storage-access), [writing.md](topics/writing.md#where-a-place-is-now) |
-| `config/builtin.py`, `config/user.py` | loading the built-in data (the system sets with it, and each `data/models/` file's blocks attached to its profile as `controller` and `screen`), and `config.yaml` | [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md#model-profiles) |
+| `config/builtin.py`, `config/user.py` | loading the built-in data (the system sets with it, and each `data/models/` file's blocks attached to its profile as `controller` and `screen`), and `config.yaml`; `read_text` and `yaml_place`, a file of yours read, and where YAML stopped in it, without quoting it | [configuration.md](topics/configuration.md), [defaults.md](topics/defaults.md#model-profiles) |
 | `config/validate.py` | checks on each tier, on the system sets and on the resolved config; the table of shader names: its shape in a tier, each `display.shader` value against the merged table, and `shader_problems`, a look against the shader facts, asked only for the looks your tiers touch; a core's options in a tier, a system's in the resolved config, and `no_options`, why reap knows none of a core's | [configuration.md](topics/configuration.md#validation), [settings.md](topics/settings.md#shaders) |
 | `config/merge.py`, `config/match.py`, `config/resolve.py` | the seven tiers and where each value came from (`Resolved`), with the paths your own tiers set (`yours`); `resolve` puts the picked system set in between the built-in tiers and yours; `merge` starts a look afresh at a tier that gives it `presets` | [configuration.md](topics/configuration.md#the-waterfall), [configuration.md](topics/configuration.md#system-sets) |
 | `config/secrets.py` | what a config may say for a secret: a `Reference` to one (`secret:`, `env:`, `command:`) or `none`, and `secret_problem`, what is wrong with anything else, without quoting it | [configuration.md](topics/configuration.md#secrets) |
@@ -137,14 +137,14 @@ pack release ──────fetch──────────────
 | `obtainium/link.py` | the pack as deep links, as few as Android's argument limit allows, and sending one from a staged script | [obtainium.md](topics/obtainium.md#import) |
 | `obtainium/applist.py` | Obtainium's own app list, read over adb, and what it lacks of the pack; which sent links arrived | [obtainium.md](topics/obtainium.md#reading-the-list-back) |
 | `obtainium/step.py` | `ObtainiumImportStep` | [Steps](#steps) |
-| `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`, `shader_preset`, `json`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; a `shader_preset` only reads, since a preset is written whole, and so does `json`, a settings copy, which also says whether it `lacks` a key; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
+| `settings/formats.py` | the format handlers (`retroarch_cfg`, `ini`, `es_settings_xml`, `es_gamelist_xml`, `flycast_mapping`, `shader_preset`, `json`): `parse` a file's bytes into a `Document` that reads, changes and adds keys and renders every other line, ending and byte as it was; `without_values`, a file's bytes with some keys emptied; a `shader_preset` only reads, since a preset is written whole, and so does `json`, a settings copy, which also says whether it `lacks` a key; `FormatError` | [writing.md](topics/writing.md#encoders-and-formats) |
 | `settings/encoders.py` | the encoders, one handler per `ENCODERS` name in `HANDLERS` (`text`, `keycode`, `ppsspp_binding`, `dolphin_expression`, `flycast_binding`): `encode` a value or a slot from the route's `values`, the mapping's `unbound` and the arrangement's slots and pad; `_axis_first`, a slot that sends a key and an axis as its axis, for the encoders that write it so; `Unencodable`, whose message is the plan's note | [writing.md](topics/writing.md#encoders-and-formats), [scanning.md](topics/scanning.md#appyaml-the-mapping) |
 | `settings/wanted.py` | each app's wanted values: `app_wanted` puts the values in effect through the mapping's routes, the hotkey shape (modifier, chords or neither), the bind slots, with the pad's name in each file that needs it (`_with_pad_names`), swapped by `SWAP` for `controls.layout: nintendo`, or, for a by-hand `binds` block, one instruction for the layout, which is the app's default where every slot's key starts so (`_binds_by_hand`), the app's own keys from the config over the settings that write the same ones (`_with_raw`), each input given to one of them where the app takes one action for it (`_one_action_each`), giving `KeyChange`s, `Instruction`s (one that names a key with its `value`, and whether that is `yours`, for the step to read back) and `Note`s; a `by_hand` block's one instruction per setting, its ROM and system-files folders its systems' own; `join_and` and `join_or`, a list in words; `arrangement_for`, the arrangement the binds use; `Scoped`, which file of a scoped place a change is for (the values that fill its path's placeholders), carried by a `KeyChange` with `below`, what a key the file doesn't hold compares as; `rescope`, an app's changes moved to a core's or a content folder's file; `frontend_changes`, a frontend's emulator label for each enabled system | [writing.md](topics/writing.md#routes), [writing.md](topics/writing.md#hotkeys), [writing.md](topics/writing.md#controller-binds), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
-| `settings/raw.py` | an app's own keys from the config, `raw_wanted`: each a `KeyChange` for a file adb can write, else an `Instruction`, or a `Note` where reap doesn't know the app's name for it | [writing.md](topics/writing.md#an-apps-own-keys) |
+| `settings/raw.py` | an app's own keys from the config, `with_secrets`, each secret they name looked up, or why it can't be had; `raw_wanted`: each a `KeyChange` for a file adb can write, else an `Instruction`, or a `Note` where reap doesn't know the app's name for it | [writing.md](topics/writing.md#an-apps-own-keys) |
 | `settings/rules.py` | the rules that work a derived value out, one handler per `RULES` name in `HANDLERS` (`integer_fit`, `resolution_fit`): `work_out` gives a `Derived` (the plain value and why) from a `Fit` (the screen, the native size, and why that isn't known where it should be) and the values in effect; `screen_of` and `app_fit` give a device's screen and an app's `Fit`, and `for_route` what the app's own setting goes up to; `core_fit` is a core's; `answers` is what each app's rules come to, for `config show` | [settings.md](topics/settings.md#values-reap-works-out) |
 | `settings/places.py` | each place of an app: `locate` says where it is now (`Located`: a key reap reads, your folder among the picks in a list key, the grant table, its `at` here, or its marker in the folders reap knows about), a scoped place's one file at a time, from an `AppContext` (the app's facts, its access, the keys read, its grants, the device's paths, where reap last found it, the pad's name); `named_after_pad`, whether a file has the pad's name in its path; `switched_off`, the key that keeps a place out of use here, with its value, and `conditions`, the keys a place is in use under, both judged, as `locate` is, by values `Given` for the level a scoped file is for where there are any; `move` gives the first mover that works here as a `KeyChange`, an `Instruction` or a `Note`; `is_default`, whether the app uses a folder for a place by itself; `_picked`, the folders the app holds by a pick reap can read, and `holds_instead`, those of them reap knows by name and the app isn't asked for; `FolderMove`, the items a key or a pick leaves in the old folder; `within`, whether one place is inside another by its facts; `system_files`, the one note for an app's system-files places; `picker_refuses`, the note for a folder Android's picker won't grant; `volume_of`, `is_volume_root`; `_plain`, a folder as reap writes it, and `_alike`, as reap compares it, equal for any of its names | [writing.md](topics/writing.md#where-a-place-is-now), [writing.md](topics/writing.md#moving-a-place-to-your-folder), [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/controller.py` | the controller mode: `plan_mode` reads the model's switch into a `ModePlan` (its change and plan line, or the note for no switch), `apply_mode` puts it and reads it back | [writing.md](topics/writing.md#the-controller-mode) |
-| `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there, and `copy`, a settings copy, whose failure to read is no problem but a note (`unread`); `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file, or one the app makes only as it saves, created, then read back and compared with the bytes pushed; `FileWork`, one file's work, its every byte for a file written `whole`, which is written only over the bytes it was decided on, `OptionsFile`, what a core options file has beside its changes: what it starts as and what to record, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving`, `system_files` and `copying` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
+| `settings/files.py` | an app's files on the device, a scoped place's by each of its files: `Reads`, each file read and parsed once, with where each place is (and `found`, those it has placed) and whether a path is there, and `copy`, a settings copy, whose failure to read is no problem but a note (`unread`); `same`, whether a key holds its wanted value (an absent key as the value below it, its default or the unbound word); `held_secret`, all that is said or kept of a secret the app has; `rewrite`, one file with only its managed keys changed, its original kept, pushed beside the old one and copied into it (keeping the app's owner), or a scoped file, or one the app makes only as it saves, created, then read back and compared with the bytes pushed; `FileWork`, one file's work, its every byte for a file written `whole`, which is written only over the bytes it was decided on, `OptionsFile`, what a core options file has beside its changes: what it starts as and what to record, `Copies`, one system's files to copy, `AppWork`, one app's work, which the step, `scoped`, `moving`, `system_files` and `copying` pass between them, and `shown_name`, a file as `plan` names it | [writing.md](topics/writing.md#the-file-route) |
 | `settings/moving.py` | moving an app's files when a folder changes: `_moves`, each place your folders move, with the key or the instruction that moves it and what it leaves behind, a picked ROM folder once for each system the app runs (`_asked`), with the wrong ones the app holds; `_refusals`, the folders never moved from, since another place of any app, or a folder you picked in one, uses them, one of your folders (`_yours`) is in them, they are in or around a ROM folder (`_rom_roots`, `_roms_in`), or they may hold your games, since `folders.roms` is `none` and the app doesn't use them by default, each compared by any of its names; `_key_folders` and `_keeping`, the keys held back until a folder's items have all moved; `_move_folders`, `--move-files`' moves, never over a file already there | [writing.md](topics/writing.md#moving-files-when-a-folder-changes) |
 | `settings/scoped.py` | the files with one per core, content folder or system (`_scoped`, once the app's own files are there): a frontend's emulator for each enabled system (`_frontend`), and the cores' and systems' files of a layered place (`_layered`, `_core_files`, with `_listed` and `_layers` reading the rest of each core's folder), from what reap wants at each `_Level`, the core's and each of its systems' (`_levels`, with `_frame`, the size a rule goes by, which `options` gives), each with its look, whose switch `_looks` adds to the level's changes; the helpers that work out which files, folders and values from the config and the facts alone, with no device call: `_written`, `_stacked`, `_enabled`, `_runs`, `_system_folders` (the systems an app runs, each with its folder under a given root), `_rom_folders` (the ROM folders an app is asked for), `_known_rom_folders` (those reap knows by name, for a pick to say which the app has instead), `_system_file_folders` (the folders your system files for them are in), `_cores`, `_below`, `_sets`, `_no_folder_notes`, which a `by_hand` app gets too, `_no_folder_known`, `_with_settings`, `_level_notes`; `_own_missing`, whether a file of the app's own isn't there yet, and `_shares_core_file`, which `options` uses too | [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `settings/shaders.py` | an app's looks from its own shader pack, for an app whose mapping has a `shader` block: `Looks`, one app's run, which gives each level (the app, a core, a system) its switch and decides its preset: whether the preset's place is in use there, by the place's stored conditions (`_judge`); where the pack is on this device (`_prepare`); the preset created, rewritten when it loads what reap last wrote, recorded when it is the config's already, or left with a note (`_preset`); a shader of yours that covers a level, which a built-in look leaves alone (`_yours_below`, `_whose`); the other presets in a core's folder (`others`); and the app's notes, among them what its own record says of its pack (`close`) | [writing.md](topics/writing.md#retroarchs-shader-presets) |
@@ -154,7 +154,7 @@ pack release ──────fetch──────────────
 | `settings/copying.py` | `apply`'s copies of your system files, those `system_files` worked out: kept to the plan's (`_planned_copies`) and made (`_copy`), each beside its place first, never over a file already there and never in a folder made in an app's own storage | [writing.md](topics/writing.md#system-files) |
 | `settings/arriving.py` | `Arriving`: your system files where your library has others than the device does. Those on their way count as there in `plan` (`brings`, `holds`, `fills`); those that are late don't, at another size either (`lacks`). `added`, what a folder holds with both taken in | [library.md](topics/library.md#the-system-files) |
 | `settings/artwork.py` | a frontend's artwork folder, for the library's games step: `plan_artwork`, one app's, with where it is or will be, and, where `library.artwork` names another storage, the key that points the app there (`AppWork.pointing`), which the settings step leaves to the `library artwork` step; `artwork_folder`, the one a settings plan has, or why there is none; `artwork_missed`, in `apply`, whether the app looks there by then | [library.md](topics/library.md#where-the-artwork-goes) |
-| `settings/kept.py` | what earlier runs left that holds a secret: `without_secrets`, a file's bytes with each secret emptied; `to_empty`, the originals kept before that was done; `left_on_computer` and `left_on_device`, the copies a stopped run left | [writing.md](topics/writing.md#secrets) |
+| `settings/kept.py` | what earlier runs left that holds a secret (`Leftovers`), which `plan` lists and `clear` sees to in `apply`: `to_empty`, the originals kept before their secrets were emptied; `left_on_computer` and `left_on_device`, the copies a stopped run left; `without_secrets`, a file's bytes with each secret emptied | [writing.md](topics/writing.md#secrets) |
 | `settings/step.py` | `SettingsStep`: the controller mode, then each wanted app with a mapping (`AppWork`): its build, its access (predicted in `plan`, read in `apply`), its places, its files, its changes by file, and each instruction that names a key judged by the app's settings copy of it (`_read_back`, with `_copy_shows`, the value the copy shows, and `_in_words`, that value as the app shows it); `apply` works each app out again, kept to the files, instructions, moves and copies the plan listed: it launches the app once for a first run and waits for the files and folders it makes (`_to_make`, `_open_once`, `_wait_for`), or else closes it, opens it once more where a shader preset waits for the app to unpack its bundle (`_await_unpack`), with `--move-files` moves a key's folder before the file and a pick's after it, holding back a key or a pick whose folder didn't all move, writes each file, copies the system files, and lists and records the instructions; `_option_notes`, the config's core options that do nothing | [writing.md](topics/writing.md#the-settings-step), [writing.md](topics/writing.md#reading-a-setting-back), [writing.md](topics/writing.md#es-de-and-retroarchs-cores) |
 | `pipeline.py` | `default_steps` (the only place the step order lives), `plan_device`, `apply_device`, printing a plan, its outcomes, and what is yours to do (`render_by_hand`) | [Steps](#steps) |
 | `commands/` | `common` (loading config, choosing devices), `devices`, `config`, `doctor`, `plan_apply`, `by_hand`, `pack` | [cli.md](topics/cli.md) |
diff --git a/docs/topics/configuration.md b/docs/topics/configuration.md
index cdf695a..2dd8914 100644
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -281,10 +281,11 @@ retroachievements_name: example
 
 - A name takes letters, digits, `_`, `-` and `.`.
 - Every value is the text as you typed it: `0123` and `yes` need no quotes. A value does need them where YAML itself does: one
-  that holds ` #` or `: `, or that starts with a mark such as `*`, `&`, `!`, `@` or `%`.
+  that holds ` #` or `: `, or that starts with a mark such as `*`, `&`, `!`, `@` or `%`. reap refuses what it can see is cut short,
+  but ` #` starts a comment, so `a #b` without quotes is `a`.
 - A list, a map, a name twice, or a name with nothing after it is refused, by its line.
 - **Where the workspace is in git, git has to ignore the file.** Otherwise reap refuses to read it, and names the line to add to
-  `.gitignore`. A file git already tracks is refused too, whatever `.gitignore` says. Where `git` isn't installed, reap can't ask
+  `.gitignore`. A file git already tracks is refused too, whatever `.gitignore` says, and a link goes by the file it leads to. Where `git` isn't installed, reap can't ask
   and reads the file.
 
 **A command** is split into words as a shell splits a line, with `~` for your home folder, and started with no shell: `|`, `$VAR`
@@ -297,8 +298,9 @@ needs it. `config show` looks up nothing, and nor does any other command, but `r
 command ([cli.md](cli.md#commands)).
 
 **A secret that can't be looked up,** or that comes out empty, is a problem that names the key and where reap looked. That key isn't
-written, and the rest are. An empty value is never written: it would clear the one in the app. So is a value the app's file can't hold
-a problem, which names the key and the rule it breaks, and one that holds a control character.
+written, and the rest are. An empty value is never written: it would clear the one in the app. A value the app's file can't hold, or one with a control
+character in it, is a problem too, which names the key and the rule it breaks. A key reap can only say it can't write, such as
+melonDS's `ra_token`, is looked up nowhere.
 
 Where a secret goes from there, and what `plan` says of it, is in [writing.md](writing.md#secrets).
 
diff --git a/docs/topics/writing.md b/docs/topics/writing.md
index 554373e..8108e77 100644
--- a/docs/topics/writing.md
+++ b/docs/topics/writing.md
@@ -318,7 +318,7 @@ with what the app has, and says only this:
   show it. There are two such files: one on the computer, in `var/tmp/<serial>/`, which only you can read, and `<file>.reap-tmp` beside
   the app's own. Each is removed when its step is over, however it ended.
 - **What a stopped run leaves:** a device unplugged at the wrong moment keeps `<file>.reap-tmp`, and a reap that was killed can
-  leave either. `plan` looks for both, beside each file of an app that has a secret key, and lists them; `apply` removes them first:
+  leave either. `plan` looks for both, beside each file that can hold a secret, and lists them; `apply` removes them first:
 
   ```
     remove           esde           es_settings.xml.reap-tmp, a copy that a stopped run left
@@ -1472,7 +1472,8 @@ These add to the rules in [install.md](install.md#safety-rules):
   device since the plan; run plan again`. It is read once more with the app closed, and written only over the bytes it
   was decided on ([RetroArch's shader presets](#retroarchs-shader-presets));
 - it deletes no file on the device except its own temporary copies (`<file>.reap-tmp`: a settings file's is removed
-  whether or not it could be copied into the file, and one a lost device kept is removed by the next `apply`; a system file's takes the file's name,
+  whether or not it could be copied into the file, and one a lost device kept is removed by the next `apply`, or, beside a file that
+  can't hold a [secret](#secrets), written over when reap next writes that file; a system file's takes the file's name,
   or is removed when the copy fails, and stays for the next copy to write over when the device is lost), and the files it
   moves with `--move-files`, never over a file already there and never out of a folder something else uses ([Moving files when
   a folder changes](#moving-files-when-a-folder-changes)). It writes into an app's file rather than replacing it, so the file
diff --git a/src/reap/config/secrets.py b/src/reap/config/secrets.py
new file mode 100644
index 0000000..0a8bf17
--- /dev/null
+++ b/src/reap/config/secrets.py
@@ -0,0 +1,48 @@
+"""What your config may say for a secret (docs/topics/configuration.md#secrets): where its value is, and never the value.
+Looking one up is reap.secrets' work. No message here holds what was written, since that may be the value itself."""
+
+from __future__ import annotations
+
+import re
+from typing import Any, NamedTuple
+
+from reap.config.library import command_words
+
+NONE = "none"  # reap leaves what the app has
+_TYPED = (
+    "this key is a secret, so its value can't be in this file: put it in secrets.yaml, beside config.yaml, as `<name>: <the value>`, and write"
+    " `secret:<name>` here, with no space after the colon; or write `env:<NAME>`, `command:<command line>`, or `none` to leave what the app has"
+)
+SECRET_NAME = re.compile(r"[A-Za-z0-9_.-]+")
+_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
+
+
+class Reference(NamedTuple):
+    """Where a secret is: its `form`, `secret`, `env` or `command`, and the `name` after the colon."""
+
+    form: str
+    name: str
+
+
+def reference(value: str) -> Reference:
+    """A value that secret_problem passed, other than `none`, as a Reference."""
+    form, _colon, name = value.partition(":")
+    return Reference(form, name)
+
+
+def secret_problem(value: Any) -> str | None:
+    """What is wrong with what a config says for a secret, without quoting it; None when it's one of the forms."""
+    if value == NONE:
+        return None
+    form, colon, name = value.partition(":") if isinstance(value, str) else ("", "", "")
+    if not colon or form not in ("secret", "env", "command"):
+        return _TYPED
+    if form == "secret":
+        return None if SECRET_NAME.fullmatch(name) else "`secret:` takes a name of letters, digits, `_`, `-` and `.`, with no space before it"
+    if form == "env":
+        return None if _ENV_NAME.fullmatch(name) else "`env:` takes the name of an environment variable, with no space before it"
+    try:
+        words = command_words(name)
+    except ValueError:
+        return "`command:` has a quote that is never closed"
+    return None if words else "`command:` takes a command line"
diff --git a/src/reap/config/user.py b/src/reap/config/user.py
index fc7681d..68e70ca 100644
--- a/src/reap/config/user.py
+++ b/src/reap/config/user.py
@@ -3,7 +3,7 @@
 from __future__ import annotations
 
 from pathlib import Path
-from typing import Iterable
+from typing import Any, Iterable
 
 import yaml
 
@@ -12,13 +12,23 @@ from reap.config.validate import validate_layer
 from reap.errors import ConfigError
 
 
+_TWICE = "a key appears twice in the same map"
+
+
 class _Loader(yaml.SafeLoader):
-    """Two changes to plain YAML loading.
+    """Three changes to plain YAML loading.
 
     - YAML 1.1 reads `00123456` as an octal number; this keeps it as written, so such a serial still matches.
     - A key written twice in one map is an error. Plain loading keeps the last one and silently drops the rest.
+    - A value YAML can't make what it looks like (`2026-02-30`, or a tag's own) is an error of YAML's with its place, like any other.
     """
 
+    def construct_object(self, node: yaml.Node, deep: bool = False) -> Any:
+        try:
+            return super().construct_object(node, deep=deep)
+        except (ValueError, TypeError, AttributeError, LookupError, OverflowError):
+            raise yaml.constructor.ConstructorError(None, None, None, node.start_mark) from None
+
     def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
         seen = set()
         for key_node, _value_node in node.value:
@@ -28,7 +38,7 @@ class _Loader(yaml.SafeLoader):
             try:
                 if key in seen:
                     raise yaml.constructor.ConstructorError(
-                        None, None, f"`{key}` appears twice in the same map", key_node.start_mark
+                        None, None, _TWICE, key_node.start_mark
                     )
                 seen.add(key)
             except TypeError:
@@ -46,6 +56,25 @@ def _int_or_text(loader: _Loader, node: yaml.ScalarNode) -> int | str:
 _Loader.add_constructor("tag:yaml.org,2002:int", _int_or_text)
 
 
+def read_text(path: Path) -> str:
+    """A file of yours. A ConfigError says what is wrong with it."""
+    try:
+        return path.read_text(encoding="utf-8")
+    except UnicodeDecodeError:
+        raise ConfigError(f"{path}: not UTF-8 text; save it as UTF-8") from None
+    except OSError as exc:
+        raise ConfigError(f"{path}: can't read it: {exc.strerror or exc}") from exc
+
+
+def yaml_place(exc: yaml.YAMLError, text: str) -> str:
+    """Where in `text` YAML stopped, and never what is there: a password may be on the line, and YAML's own message quotes it."""
+    mark = getattr(exc, "problem_mark", None) or getattr(exc, "context_mark", None)
+    if mark is not None:
+        return f"line {mark.line + 1}, column {mark.column + 1}"
+    before = text[: getattr(exc, "position", 0)]  # a character YAML takes nowhere: it gives only how far in that is
+    return f"line {before.count(chr(10)) + 1}, column {len(before) - before.rfind(chr(10))}"
+
+
 def load_user(
     path: Path,
     system_ids: set[str],
@@ -58,16 +87,14 @@ def load_user(
     (None means the shipped ones); {} when there is none."""
     if not path.exists():
         return {}
-    try:
-        text = path.read_text(encoding="utf-8")
-    except UnicodeDecodeError as exc:
-        raise ConfigError(f"{path}: not UTF-8 text; save it as UTF-8") from exc
-    except OSError as exc:
-        raise ConfigError(f"{path}: can't read it: {exc.strerror or exc}") from exc
+    text = read_text(path)
     try:
         data = yaml.load(text, Loader=_Loader)
     except yaml.YAMLError as exc:
-        raise ConfigError(f"{path}: not valid YAML: {exc}") from exc
+        what = f"{_TWICE}: " if getattr(exc, "problem", None) == _TWICE else ""
+        raise ConfigError(f"{path}: not valid YAML: {what}{yaml_place(exc, text)}") from None
+    except RecursionError:
+        raise ConfigError(f"{path}: not valid YAML: nested too deeply") from None
     if data is None:
         return {}
     if not isinstance(data, dict):
diff --git a/src/reap/errors.py b/src/reap/errors.py
index c017f9d..e986c8d 100644
--- a/src/reap/errors.py
+++ b/src/reap/errors.py
@@ -30,6 +30,10 @@ class LibraryError(ReapError):
     """Your copy tool couldn't be started, or its answer isn't a report reap can go by."""
 
 
+class SecretError(ReapError):
+    """A secret your config names can't be looked up. Its text never holds the secret, nor text of a file or a command that may."""
+
+
 class CacheError(ReapError):
     """A file in reap's download cache can't be read or written."""
 
diff --git a/src/reap/secrets.py b/src/reap/secrets.py
new file mode 100644
index 0000000..74a7aad
--- /dev/null
+++ b/src/reap/secrets.py
@@ -0,0 +1,185 @@
+"""Looking up the secrets your config names (docs/topics/configuration.md#secrets), and the one way to tell whether a secret is the one
+reap handed over to an app whose file it can't read (docs/topics/writing.md#secrets).
+
+No error here quotes the text of `secrets.yaml` or what a command printed. Each says where reap looked and what was wrong there. A value
+goes only to the code that writes it into a file."""
+
+from __future__ import annotations
+
+import hashlib
+import hmac
+import os
+import shutil
+import subprocess
+import unicodedata
+from collections.abc import Mapping
+from pathlib import Path
+
+import yaml
+
+from reap.config.library import command_words
+from reap.config.secrets import SECRET_NAME, reference
+from reap.config.user import read_text, yaml_place
+from reap.errors import ConfigError, SecretError
+
+_ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")  # what would point git at another repository than the workspace's
+_SCRYPT = {"n": 2**15, "r": 8, "p": 1, "maxmem": 2**26}  # 32 MB and some 0.1 s for each guess
+
+
+class Secrets:
+    """One run's look-ups: each secret is looked up once, however many devices and keys ask for it, so a password manager asks you once.
+    `path` is the workspace's `secrets.yaml`, read only when a name asks for it."""
+
+    def __init__(self, path: Path, env: Mapping[str, str] | None = None):
+        self._path = Path(path).absolute()
+        self._env = os.environ if env is None else env
+        self._found: dict[str, str | SecretError] = {}
+        self._named: dict[str, str] | SecretError | None = None
+
+    def look_up(self, value: str) -> str:
+        """The value of a secret as your config names it (`secret:…`, `env:…` or `command:…`, never `none`). SecretError when there is
+        none, when it's empty, or when it holds what no app's file can."""
+        if value not in self._found:
+            try:
+                self._found[value] = self._look_up(value)
+            except SecretError as exc:
+                self._found[value] = exc
+        found = self._found[value]
+        if isinstance(found, SecretError):
+            raise found
+        return found
+
+    def missing(self, value: str) -> str | None:
+        """Why a secret can't be looked up, as far as reap can tell without running a command; None when nothing is wrong."""
+        where = reference(value)
+        if where.form == "command":
+            program = command_words(where.name)[0]
+            return None if shutil.which(program) else f"{program} isn't a program reap can find"
+        try:
+            self.look_up(value)
+        except SecretError as exc:
+            return str(exc)
+        return None
+
+    def named(self) -> dict[str, str]:
+        """Each entry of `secrets.yaml`. SecretError when it isn't there, can't be read, or git could commit it."""
+        if self._named is None:
+            try:
+                self._named = _read(self._path)
+            except SecretError as exc:
+                self._named = exc
+        if isinstance(self._named, SecretError):
+            raise self._named
+        return self._named
+
+    def _look_up(self, value: str) -> str:
+        form, name = reference(value)
+        if form == "secret":
+            named = self.named()
+            if name not in named:
+                raise SecretError(f"secrets.yaml has no {name}")
+            found, where = named[name], f"{name} in secrets.yaml"
+        elif form == "env":
+            if name not in self._env:
+                raise SecretError(f"the environment has no {name}")
+            found, where = self._env[name], f"{name} in the environment"
+        else:
+            found, where = _printed(command_words(name)), "what its command printed"
+        if not found:
+            raise SecretError(f"{where} is empty")
+        if any(unicodedata.category(char) in ("Cc", "Cs") and char not in "\t\r\n" for char in found):
+            raise SecretError(f"{where} holds a control character or a byte that isn't UTF-8 text")
+        return found
+
+
+def _printed(words: tuple[str, ...]) -> str:
+    """What a command prints, less one line ending. It gets no input, and what it says on standard error is dropped: either could hold the
+    secret, or wait for an answer nobody sees it ask for. A password manager asks on the terminal itself."""
+    try:
+        done = subprocess.run(list(words), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
+    except OSError as exc:
+        raise SecretError(f"its command can't be started: {words[0]}: {exc.strerror or 'not a program'}") from None
+    if done.returncode != 0:
+        raise SecretError(f"its command failed (exit {done.returncode}); run it yourself to see why")
+    try:
+        text = done.stdout.decode("utf-8")
+    except UnicodeDecodeError:
+        raise SecretError("what its command printed isn't UTF-8 text") from None
+    return text.removesuffix("\n").removesuffix("\r") if text.endswith("\n") else text
+
+
+def _read(path: Path) -> dict[str, str]:
+    """`secrets.yaml`: a flat map of names to text, each value the text as it was typed."""
+    if not path.exists():
+        raise SecretError("there is no secrets.yaml beside config.yaml")
+    if (why := _could_be_committed(path.resolve())) is not None:
+        raise SecretError(f"reap won't read {path}: {why}")
+    try:
+        text = read_text(path)
+    except ConfigError as exc:
+        raise SecretError(str(exc)) from None
+    try:
+        root = yaml.compose(text, Loader=yaml.SafeLoader)
+    except yaml.YAMLError as exc:
+        raise SecretError(f"{path}: not valid YAML: {yaml_place(exc, text)}") from None
+    except RecursionError:
+        raise SecretError(f"{path}: expected a map of names to text") from None
+    if root is None:
+        return {}
+    if not isinstance(root, yaml.MappingNode):
+        raise SecretError(f"{path}: expected a map of names to text")
+    named: dict[str, str] = {}
+    for key, value in root.value:
+        line = f"{path}: line {key.start_mark.line + 1}"
+        if not isinstance(key, yaml.ScalarNode) or not SECRET_NAME.fullmatch(key.value):
+            raise SecretError(f"{line}: a name takes letters, digits, `_`, `-` and `.`")
+        if key.value in named:
+            raise SecretError(f"{line}: a name that is in the file already")
+        if not isinstance(value, yaml.ScalarNode):
+            raise SecretError(f"{line}: expected text after the name, not a map or a list")
+        if value.tag == "tag:yaml.org,2002:null":
+            raise SecretError(f"{line}: nothing after the name; where the value starts with # or is null, quote it")
+        if text[value.start_mark.index] in "!&":  # the rest of the value, up to a space, would be lost without a word
+            raise SecretError(f"{line}: the value starts with a mark that YAML takes for its own; quote the value")
+        named[key.value] = value.value
+    return named
+
+
+def _could_be_committed(path: Path) -> str | None:
+    """Why git could commit a file, the one a link leads to, or None where it can't: it ignores the file, the folder is in no repository, or there's no git here to ask."""
+    if not any((folder / ".git").exists() for folder in path.parents):
+        return None
+    env = {name: value for name, value in os.environ.items() if name not in _ELSEWHERE}
+
+    def git(*words: str) -> int:
+        quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
+        return subprocess.run(["git", *words, "--", path.name], cwd=path.parent, env=env, check=False, **quiet).returncode
+
+    try:
+        ignored = git("check-ignore", "-q")
+        if ignored == 0:
+            return None
+        if ignored != 1:
+            return f"git can't say whether it ignores it (exit {ignored}); run `git check-ignore {path.name}` there to see why"
+        if git("ls-files", "--error-unmatch") == 0:
+            return f"git tracks it, so its secrets are in your history; run `git rm --cached {path.name}`, add the line `{path.name}` to" \
+                   f" {path.parent / '.gitignore'}, and change the secrets"
+    except OSError:
+        return None
+    return f"git doesn't ignore it, so it could be committed; add the line `{path.name}` to {path.parent / '.gitignore'}"
+
+
+def handed_over(value: str) -> dict[str, str]:
+    """A record of a secret handed to an app whose file reap can't read: a salted, slow hash. A random token can't be got back from it; a
+    short password could be guessed by someone who has the record. So it's only for an app reap can't read the secret back from."""
+    salt = os.urandom(16)
+    return {"salt": salt.hex(), "scrypt": _hashed(value, salt).hex()}
+
+
+def is_handed_over(value: str, record: Mapping[str, str]) -> bool:
+    """Whether a secret is the one a record of `handed_over` was made from."""
+    return hmac.compare_digest(_hashed(value, bytes.fromhex(record["salt"])), bytes.fromhex(record["scrypt"]))
+
+
+def _hashed(value: str, salt: bytes) -> bytes:
+    return hashlib.scrypt(value.encode("utf-8"), salt=salt, **_SCRYPT)
diff --git a/src/reap/workspace.py b/src/reap/workspace.py
index 2310669..8a49846 100644
--- a/src/reap/workspace.py
+++ b/src/reap/workspace.py
@@ -12,10 +12,18 @@ class Workspace:
     def config_path(self) -> Path:
         return self.root / "config.yaml"
 
+    @property
+    def secrets_path(self) -> Path:
+        return self.root / "secrets.yaml"
+
     @property
     def var(self) -> Path:
         return self.root / "var"
 
+    def staging(self, serial: str) -> Path:
+        """Where a settings file for one device is while it's on its way there (reap.device.staged)."""
+        return self.var / "tmp" / serial
+
     @property
     def cache(self) -> Path:
         return self.var / "cache"
diff --git a/tests/test_secrets.py b/tests/test_secrets.py
new file mode 100644
index 0000000..343f005
--- /dev/null
+++ b/tests/test_secrets.py
@@ -0,0 +1,175 @@
+"""Looking a secret up (docs/topics/configuration.md#secrets). Every value here is made up. MARK stands for a secret's text: no message may
+hold it."""
+
+import json
+import shlex
+import subprocess
+import sys
+
+import pytest
+
+from reap.config.secrets import Reference, reference, secret_problem
+from reap.errors import SecretError
+from reap.secrets import Secrets, handed_over, is_handed_over
+
+MARK = "zqMARKEDzq"
+
+
+def python(code):
+    return f"command:{shlex.quote(sys.executable)} -c {shlex.quote(code)}"
+
+
+def refused(secrets, value):
+    with pytest.raises(SecretError) as info:
+        secrets.look_up(value)
+    assert MARK not in str(info.value)
+    return str(info.value)
+
+
+def in_git(folder, *ignored):
+    subprocess.run(["git", "init", "-q", str(folder)], check=True)
+    (folder / ".gitignore").write_text("".join(f"{line}\n" for line in ignored), encoding="utf-8")
+
+
+@pytest.mark.parametrize("value", ["secret:screen.scraper_1-a", "env:MY_TOKEN", "command:op read 'op://x/y z/password'", "none"])
+def test_the_forms_a_config_may_use(value):
+    assert secret_problem(value) is None
+
+
+@pytest.mark.parametrize("value, says", [
+    (MARK, "this key is a secret, so its value can't be in this file: put it in secrets.yaml"),
+    (f"https://{MARK}", "can't be in this file"), (f"Secret:{MARK}", "can't be in this file"), (1234, "can't be in this file"),
+    (None, "can't be in this file"), ("", "can't be in this file"), ({"secret": MARK}, "with no space after the colon"),
+    (f"secret: {MARK}", "`secret:` takes a name of letters"), ("secret:", "`secret:` takes a name of letters"),
+    (f"env:{MARK}-1", "`env:` takes the name of an environment variable"),
+    (f"command:echo '{MARK}", "`command:` has a quote that is never closed"), ("command:  ", "`command:` takes a command line"),
+])
+def test_anything_else_is_refused_without_quoting_it(value, says):
+    message = secret_problem(value)
+    assert says in message and MARK not in message
+
+
+def test_a_reference_is_split_at_its_first_colon():
+    assert reference("command:op read op://a/b") == Reference("command", "op read op://a/b")
+
+
+def test_each_form_is_looked_up(tmp_path):
+    (tmp_path / "secrets.yaml").write_text("pin: 0123\nyes_no: yes\nquoted: 'a # b: c'\nemoji: pä🎮\n", encoding="utf-8")
+    secrets = Secrets(tmp_path / "secrets.yaml", env={"TOKEN": "from env "})
+    assert [secrets.look_up(f"secret:{name}") for name in ("pin", "yes_no", "quoted", "emoji")] == ["0123", "yes", "a # b: c", "pä🎮"]
+    assert secrets.look_up("env:TOKEN") == "from env "
+    for printed, taken in ((r"a b\n", "a b"), (r"a\r\n", "a"), (r"a\n\n", "a\n"), ("a", "a")):  # less one line ending
+        assert secrets.look_up(python(f"import sys; sys.stdout.buffer.write(b'{printed}')")) == taken
+
+
+def test_a_secret_is_looked_up_once_found_or_not(tmp_path):
+    def asks(name, ends):
+        return python(f"open({str(tmp_path / name)!r}, 'a').write('x'); print('v'); raise SystemExit({ends})")
+
+    secrets = Secrets(tmp_path / "secrets.yaml")
+    for _device in range(3):
+        assert secrets.look_up(asks("good", 0)) == "v"
+        refused(secrets, asks("bad", 3))
+    assert (tmp_path / "good").read_text() == (tmp_path / "bad").read_text() == "x"
+
+
+def test_what_cant_be_looked_up_says_where_reap_looked_and_no_more(tmp_path):
+    path = tmp_path / "secrets.yaml"
+    assert refused(Secrets(path), "secret:mine") == "there is no secrets.yaml beside config.yaml"
+    path.write_text(f"other: {MARK}\nblank: ''\nbell: \"{MARK}\\a\"\n", encoding="utf-8")
+    secrets = Secrets(path, env={"EMPTY": "", "ESC": f"\x1b[1m{MARK}", "BYTE": f"{MARK}\udcff"})
+    assert refused(secrets, "secret:mine") == "secrets.yaml has no mine"
+    assert refused(secrets, "secret:blank") == "blank in secrets.yaml is empty"
+    assert refused(secrets, "secret:bell").startswith("bell in secrets.yaml holds a control character")
+    assert refused(secrets, "env:NOT_SET") == "the environment has no NOT_SET"
+    assert refused(secrets, "env:EMPTY") == "EMPTY in the environment is empty"
+    for name in ("ESC", "BYTE"):
+        assert refused(secrets, f"env:{name}").startswith(f"{name} in the environment holds a control character or a byte")
+    assert refused(secrets, "command:no-such-program-here get x") == "its command can't be started: no-such-program-here: No such file or directory"
+    noisy = f"import sys; print('{MARK}'); print('{MARK}', file=sys.stderr); raise SystemExit(7)"
+    assert refused(secrets, python(noisy.replace(MARK, "zq' 'MARKEDzq"))) == "its command failed (exit 7); run it yourself to see why"
+    assert refused(secrets, python("print()")) == "what its command printed is empty"
+    assert refused(secrets, python(r"import sys; sys.stdout.buffer.write(b'\xff')")) == "what its command printed isn't UTF-8 text"
+
+
+def test_a_commands_standard_error_isnt_shown_and_it_gets_no_input(tmp_path, capfd):
+    assert Secrets(tmp_path / "secrets.yaml").look_up(python("import sys; sys.stderr.write('loud'); print(len(sys.stdin.read()))")) == "0"
+    assert capfd.readouterr() == ("", "")
+
+
+@pytest.mark.parametrize("text, says", [
+    (f"a: x\nmine: *{MARK}\n", "not valid YAML: line 2, column 7"), (f"mine: {MARK}: x\n", "not valid YAML: line 1, column 17"),
+    (f"mine: '{MARK}\n", "not valid YAML: line 2, column 1"), (f"a: x\nb: {MARK}\x07\n", "not valid YAML: line 2, column 14"),
+    (MARK, "expected a map of names to text"), (f"- {MARK}\n", "expected a map of names to text"),
+    (f"a: x\nmine: [{MARK}]\n", "line 2: expected text after the name, not a map or a list"),
+    (f"mine:\n  {MARK}: x\n", "line 1: expected text after the name, not a map or a list"),
+    (f"mine: {MARK}\nmine: x\n", "line 2: a name that is in the file already"), (f"{MARK} x: y\n", "line 1: a name takes letters"),
+    (f"a: x\nmine: !{MARK} rest\n", "line 2: the value starts with a mark that YAML takes for its own; quote"),
+    (f"mine: &{MARK} rest\n", "line 1: the value starts with a mark"), ("mine: " + "[" * 5000, "expected a map of names to text"),
+    ("a: x\nmine:\n", "line 2: nothing after the name"), ("mine: #x\n", "line 1: nothing after the name"),
+])
+def test_a_secrets_file_that_isnt_a_map_of_names_to_text_is_refused_by_its_line(tmp_path, text, says):
+    path = tmp_path / "secrets.yaml"
+    path.write_text(text, encoding="utf-8")
+    assert refused(Secrets(path), "secret:mine").startswith(f"{path}: {says}")
+
+
+def test_an_empty_secrets_file_has_no_names_and_one_that_isnt_utf8_is_refused(tmp_path):
+    path = tmp_path / "secrets.yaml"
+    path.write_text("# none yet\n", encoding="utf-8")
+    assert refused(Secrets(path), "secret:mine") == "secrets.yaml has no mine"
+    path.write_bytes(b"mine: \xff\n")
+    assert refused(Secrets(path), "secret:mine") == f"{path}: not UTF-8 text; save it as UTF-8"
+
+
+def test_in_git_the_file_is_read_only_where_git_ignores_it(tmp_path, monkeypatch):
+    workspace = tmp_path / "repo" / "handhelds"  # the workspace may be a folder of the repository
+    workspace.mkdir(parents=True)
+    path = workspace / "secrets.yaml"
+    path.write_text(f"mine: {MARK}\n", encoding="utf-8")
+    in_git(tmp_path / "repo")
+    line = f"add the line `secrets.yaml` to {workspace / '.gitignore'}"
+    assert refused(Secrets(path), "secret:mine") == f"reap won't read {path}: git doesn't ignore it, so it could be committed; {line}"
+    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere"))  # as inside a git hook: the workspace's own repository is asked all the same
+    (workspace / ".gitignore").write_text("secrets.yaml\n", encoding="utf-8")
+    assert Secrets(path).look_up("secret:mine") == MARK
+    monkeypatch.delenv("GIT_DIR")
+    subprocess.run(["git", "-C", str(workspace), "add", "-f", "secrets.yaml"], check=True)
+    assert "git tracks it, so its secrets are in your history" in refused(Secrets(path), "secret:mine")  # whatever .gitignore says
+
+
+def test_a_link_to_a_file_git_tracks_is_refused(tmp_path):
+    dotfiles, workspace = tmp_path / "dotfiles", tmp_path / "workspace"
+    for folder in (dotfiles, workspace):
+        folder.mkdir()
+    in_git(dotfiles)
+    (dotfiles / "secrets.yaml").write_text(f"mine: {MARK}\n", encoding="utf-8")
+    subprocess.run(["git", "-C", str(dotfiles), "add", "secrets.yaml"], check=True)
+    (workspace / "secrets.yaml").symlink_to(dotfiles / "secrets.yaml")
+    said = refused(Secrets(workspace / "secrets.yaml"), "secret:mine")
+    assert "git tracks it" in said and str(dotfiles / ".gitignore") in said
+
+
+def test_without_git_here_or_where_git_cant_tell(tmp_path, monkeypatch):
+    path = tmp_path / "secrets.yaml"
+    path.write_text("mine: x\n", encoding="utf-8")
+    (tmp_path / ".git").write_text("gitdir: nowhere\n", encoding="utf-8")  # a repository git can't read: it can't say, so reap doesn't read
+    assert "git can't say whether it ignores it (exit 128)" in refused(Secrets(path), "secret:mine")
+    monkeypatch.setenv("PATH", str(tmp_path))
+    assert Secrets(path).look_up("secret:mine") == "x"
+
+
+def test_what_is_missing_is_told_without_running_a_command(tmp_path):
+    secrets = Secrets(tmp_path / "secrets.yaml", env={"SET": "x"})
+    ran = tmp_path / "ran"
+    assert secrets.missing(python(f"open({str(ran)!r}, 'w')")) is None and not ran.exists()
+    assert secrets.missing("command:no-such-program-here x") == "no-such-program-here isn't a program reap can find"
+    assert secrets.missing("env:SET") is None and secrets.missing("env:UNSET") == "the environment has no UNSET"
+    assert secrets.missing("secret:a") == "there is no secrets.yaml beside config.yaml"
+
+
+def test_a_record_of_what_was_handed_over_tells_it_from_another_and_doesnt_hold_it():
+    one, two = handed_over(MARK), handed_over(MARK)
+    assert is_handed_over(MARK, one) and is_handed_over(MARK, two) and not is_handed_over(MARK + "x", one)
+    assert one["salt"] != two["salt"] and one["scrypt"] != two["scrypt"]  # so two records of one secret don't show they are
+    assert MARK not in json.dumps(one) and MARK.encode().hex() not in json.dumps(one)
diff --git a/tests/test_validate.py b/tests/test_validate.py
index a8f0bbe..b57f973 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -182,7 +182,7 @@ def test_a_key_written_twice_is_an_error(tmp_path):
     (tmp_path / "config.yaml").write_text(
         "systems:\n  nintendo_snes: {enabled: true}\nsystems:\n  nintendo_ds: {enabled: true}\n", encoding="utf-8"
     )
-    with pytest.raises(ConfigError, match="`systems` appears twice"):
+    with pytest.raises(ConfigError, match=r"config\.yaml: not valid YAML: a key appears twice in the same map: line 3, column 1$"):
         load_user(tmp_path / "config.yaml", IDS)
 
 
@@ -192,6 +192,19 @@ def test_a_key_that_is_a_list_is_a_config_error(tmp_path):
         load_user(tmp_path / "config.yaml", IDS)
 
 
+@pytest.mark.parametrize("line, place", [
+    ("x: *hunter2", "line 2, column 4"), ("x: hunter2: y", "line 2, column 11"), ("x: !hunter2 y", "line 2, column 4"), ("x: '\\hunter2", "line 3, column 1"),
+    ('x: "\\hunter2"', "line 2, column 6"), ("x: !!int hunter2", "line 2, column 4"), ("x: 2026-02-30", "line 2, column 4"),
+    ("x: hunter2\x07", "line 2, column 11"), ("hunter2: 1\nhunter2: 2", "line 3, column 1"), ("? [hunter2]\n: 1", "line 2, column 3"),
+])
+def test_a_yaml_error_gives_the_place_and_never_the_line(tmp_path, line, place):
+    (tmp_path / "config.yaml").write_text(f"a: 1\n{line}\n", encoding="utf-8")
+    with pytest.raises(ConfigError) as info:
+        load_user(tmp_path / "config.yaml", IDS)
+    message = str(info.value)
+    assert "config.yaml: not valid YAML: " in message and message.endswith(place) and "hunter2" not in message
+
+
 def test_a_config_that_cannot_be_read_is_a_config_error(tmp_path):
     (tmp_path / "config.yaml").mkdir()
     with pytest.raises(ConfigError, match="can't read"):
~~~~

## Task 2: The copy on its way, the original, and what a stopped run left

**Consumes:** `Workspace.staging` from task 1.
**Produces:** `staged(dev, data, path, folder)`, a context manager that gives the copy's path; `without_values(format, data, keys) -> (bytes, count)`;
`without_secrets(facts, place, data) -> (bytes, count)`, `to_empty`, `left_on_computer`, `left_on_device`, `Leftovers`, `clear`; `rewrite(…, keep, writing)`.

It stands alone: it mends how every settings file is written, whether or not a config names a secret.

- [ ] Take the patch out and apply its tests alone, then run them: they fail, or don't import.

```bash
awk '/^~~~~diff task-2$/{f=1;next} /^~~~~$/{f=0} f' plans/2026-12-31-secrets-by-name.md > /tmp/task-2.patch && git apply --include='tests/*' /tmp/task-2.patch
```

- [ ] Apply the rest, and run them again: they pass.

```bash
git apply --exclude='tests/*' /tmp/task-2.patch && uv run --isolated --python 3.13 pytest -q tests/test_secrets.py tests/test_settings_secrets.py tests/test_settings_step.py tests/test_settings_formats.py
```

- [ ] Run the suite on both Pythons, then commit: `Secrets by name: the copy on its way, the original, and what a stopped run left`

~~~~diff task-2
diff --git a/src/reap/device/adb.py b/src/reap/device/adb.py
index ed6da31..152416f0 100644
--- a/src/reap/device/adb.py
+++ b/src/reap/device/adb.py
@@ -214,7 +214,8 @@ class AdbDevice:
             raise MissingFile(f"{self.connection_id}: {remote} doesn't exist, or can't be read")
         result = self._adb.run_bytes("-s", self.connection_id, "exec-out", f"cat {shlex.quote(remote)}")
         if result.returncode != 0:
-            detail = (result.stderr or result.stdout).decode("utf-8", "replace").strip()
+            # never what came on stdout: that is the file's text, and a device lost part way through leaves the start of it
+            detail = result.stderr.decode("utf-8", "replace").strip() or f"exit {result.returncode}"
             raise DeviceError(f"{self.connection_id}: reading {remote} failed: {detail}")
         return result.stdout
 
diff --git a/src/reap/device/staged.py b/src/reap/device/staged.py
new file mode 100644
index 0000000..56487cb
--- /dev/null
+++ b/src/reap/device/staged.py
@@ -0,0 +1,41 @@
+"""A file's new bytes on their way to a device (docs/topics/writing.md#secrets): they may hold a secret, so each copy is there only while
+it's needed."""
+
+from __future__ import annotations
+
+import shlex
+import tempfile
+from collections.abc import Iterator
+from contextlib import contextmanager, suppress
+from pathlib import Path
+
+from reap.device.adb import DeviceLike
+from reap.errors import DeviceError
+
+STAGED = ".reap-tmp"  # what a staged copy's name ends in, on a device
+
+
+@contextmanager
+def staged(dev: DeviceLike, data: bytes, path: str, folder: Path) -> Iterator[str]:
+    """`data` on the device beside `path`, as `<path>.reap-tmp`, while the block runs: the copy's path. On the computer it is in `folder`
+    only while it's pushed, in a file that only you can read. Both are removed however this ends. A device lost by then keeps its copy, for
+    the next run to remove (reap.settings.kept)."""
+    copy = f"{path}{STAGED}"
+    try:
+        folder.mkdir(parents=True, exist_ok=True)
+        # Closed before the push and removed after it: Windows can't reopen a file that is deleted on close.
+        handle = tempfile.NamedTemporaryFile(dir=folder, delete=False)
+        try:
+            with handle:
+                handle.write(data)
+            dev.push(Path(handle.name), copy)
+        finally:
+            Path(handle.name).unlink(missing_ok=True)
+            with suppress(OSError):  # another file is in it
+                folder.rmdir()
+        yield copy
+    except BaseException:
+        with suppress(DeviceError):  # what went wrong first is what to report
+            dev.shell(f"rm -f {shlex.quote(copy)}")
+        raise
+    dev.shell(f"rm -f {shlex.quote(copy)}")
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index b3bab69..33aa570 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -7,13 +7,13 @@ one app's files and the rest of its work, is what the step, `scoped` and `moving
 from __future__ import annotations
 
 import shlex
-import tempfile
 from collections.abc import Callable
 from dataclasses import dataclass, field
 from pathlib import Path
 
 from reap.appdata import Facts, Key, Mapping, find_key, same_value
 from reap.device.adb import DeviceLike, MissingFile
+from reap.device.staged import staged
 from reap.errors import DeviceError
 from reap.library.step import ArtworkFolder
 from reap.run import Asked
@@ -144,7 +144,7 @@ class AppWork:
     maps a core options file to its options that are as wanted already and aren't on record so: `plan` lists it and `apply` records
     them. `in_effect` maps each options file's path to the options in effect for it, each with whether you typed it for that file, and `right`
     holds the paths of those that need nothing written: all is as the config wants. `arriving` holds the system files your library is
-    about to bring, which count as there, and those that are late, which don't."""
+    about to bring, which count as there, and those that are late, which don't. `left` are the copies a stopped run left beside the app's files."""
 
     key: str
     package: str
@@ -178,6 +178,7 @@ class AppWork:
     in_effect: dict[str, dict[str, bool]] = field(default_factory=dict)
     right: set[str] = field(default_factory=set)
     arriving: Arriving = field(default_factory=Arriving)
+    left: list[str] = field(default_factory=list)
 
 
 def _lost(dev: DeviceLike) -> bool:
@@ -210,6 +211,7 @@ class Reads:
         self._exists: dict[str, bool] = {}
         self._located: dict[tuple, Located] = {}
         self._docs: dict[tuple[str, Scoped | None], Document | None] = {}
+        self.scoped_files: dict[str, str] = {}  # each scoped place's file read so far: its path, and its place
 
     def exists(self, path: str) -> bool:
         if path not in self._exists:
@@ -244,6 +246,8 @@ class Reads:
         shown = shown_name(file, path, scoped)
         try:
             self._docs[(file, scoped)] = parse(self.facts.places[file].format, self.dev.read(path))
+            if scoped is not None:
+                self.scoped_files[path] = file
         except MissingFile:  # not there, or there and unreadable: only the first is absent
             if self.exists(path):
                 self.problems[shown] = f"{self.app}: {shown} is at {path}, but reap can't read it"
@@ -287,11 +291,12 @@ def _first_lines(dev: DeviceLike, file: FileWork) -> bytes:
 
 
 def rewrite(
-    dev: DeviceLike, file: FileWork, facts: Facts, original: Path, tmp: Path, writing: Callable[[], None] = lambda: None
+    dev: DeviceLike, file: FileWork, facts: Facts, original: Path, tmp: Path, keep: Callable[[bytes], bytes],
+    writing: Callable[[], None] = lambda: None,
 ) -> str | None:
-    """The file read again and kept at `original` the first time (reap never overwrites an original), its managed keys
-    changed, or, for a file written `whole`, its every byte replaced, pushed beside the old one as `<path>.reap-tmp`,
-    copied into the old one and the copy removed, then read back. A file written whole is written only over the bytes
+    """The file read again and kept at `original` the first time, as `keep` gives it (reap never overwrites an original), its managed keys
+    changed, or, for a file written `whole`, its every byte replaced, pushed by way of `tmp` beside the old one as `<path>.reap-tmp`,
+    copied into the old one and read back, and the copy removed whether or not that worked (reap.device.staged). A file written whole is written only over the bytes
     it was decided on (`was`); another is a FormatError, and the file is left. A scoped file that wasn't there when the
     work was planned, and still isn't, starts empty, or a core options file as another (`_first_lines`), and is created,
     with no original to keep; one that appeared since (closing the app can write it) is read like any other. `writing` is
@@ -307,32 +312,22 @@ def rewrite(
     doc = parse(file.format, data)
     if not created and not original.exists():
         original.parent.mkdir(parents=True, exist_ok=True)
-        original.write_bytes(data)
+        original.write_bytes(keep(data))
     if file.whole is None:
         for change in file.changes:  # a place that takes another file's keys has no stored keys of its own: no key_type
             stored = find_key(facts, file.place, change.key)
             doc.set(change.key, change.value, key_type=stored.type if stored is not None else None)
     pushed = file.whole if file.whole is not None else doc.render()
-    tmp.mkdir(parents=True, exist_ok=True)
-    # Closed before the push and removed after it: Windows can't reopen a file that is deleted on close.
-    with tempfile.NamedTemporaryFile(dir=tmp, delete=False) as handle:
-        handle.write(pushed)
-    local = Path(handle.name)
-    staged = f"{file.path}.reap-tmp"
-    try:
-        dev.push(local, staged)
-    finally:
-        local.unlink(missing_ok=True)
     # Copied into the file, not moved over it: cp writes into the file that is there, which keeps the app's owner and
     # mode, where a file adb creates belongs to the shell user and the app can't write it back (devices.md, open
     # check 13). No -f: with it, cp deletes a file it can't open for writing and makes a new one, the shell user's;
     # without it, that file fails. A file read above is there; a created scoped file isn't, and cp makes it: it is the
     # shell user's, and whether the app can save over it is the device step's check. The app is closed, so it never
     # reads half a file.
-    writing()
-    dev.shell(f"cp {shlex.quote(staged)} {shlex.quote(file.path)}")
-    dev.shell(f"rm -f {shlex.quote(staged)}")
-    data = dev.read(file.path)
+    with staged(dev, pushed, file.path, tmp) as copy:
+        writing()
+        dev.shell(f"cp {shlex.quote(copy)} {shlex.quote(file.path)}")
+        data = dev.read(file.path)
     if data == pushed:
         return None
     if file.whole is not None:
diff --git a/src/reap/settings/formats.py b/src/reap/settings/formats.py
index 0ce9800..0c6f152 100644
--- a/src/reap/settings/formats.py
+++ b/src/reap/settings/formats.py
@@ -7,7 +7,7 @@ from __future__ import annotations
 
 import json
 import re
-from collections.abc import Iterator
+from collections.abc import Collection, Iterator
 from typing import Protocol
 from xml.sax.saxutils import escape, unescape
 
@@ -70,6 +70,16 @@ def parse(format: str, data: bytes) -> Document:
     return handler(data)
 
 
+def without_values(format: str, data: bytes, keys: Collection[tuple[str, ...]]) -> tuple[bytes, int]:
+    """`data`, a file in `format`, with every one of `keys` that has a value emptied, and how many had one; the bytes as they were where
+    none had. Only a format whose handler goes key by key (`_Handler`) holds such keys; another is a FormatError."""
+    doc = parse(format, data)
+    if not isinstance(doc, _Handler):
+        raise FormatError(f"{format}: reap can't empty a key in this format")
+    emptied = doc.empty(keys)
+    return (doc.render() if emptied else data), emptied
+
+
 class _Lines:
     """A file's lines, each as (text, ending), so every ending survives; a last line without one stays so until a line
     is added after it. A line ends at CRLF, CR or LF and nowhere else. A new line takes the first line's ending when
@@ -140,6 +150,13 @@ class _Handler:
         if not occurrences:
             self._add(key, value, key_type)
 
+    def empty(self, keys: Collection[tuple[str, ...]]) -> int:
+        """Every line of these keys that holds a value, given none; of how many keys."""
+        held = [(index, found, match) for index, found, match in self._entries() if found in keys and self._read(match)]
+        for index, found, match in held:
+            self._lines.replace(index, self._rewrite(found, "", match))
+        return len({found for _index, found, _match in held})
+
     def keys(self) -> list[tuple[str, ...]]:
         return list(dict.fromkeys(found for _index, found, _match in self._entries()))
 
@@ -230,7 +247,7 @@ class _EsSettingsXml(_Handler):
         super().__init__(data)
         for number, (text, _ending) in enumerate(self._lines.lines, 1):
             if not _ES_ELEMENT.match(text) and not any(other.match(text) for other in _ES_OTHER):
-                raise FormatError(f"es_settings_xml: can't follow line {number}: {_shown(text)}")
+                raise FormatError(f"es_settings_xml: can't follow line {number}")  # not its text: an account may be on it
 
     def _entries(self):
         for index, (text, _ending) in enumerate(self._lines.lines):
@@ -454,8 +471,12 @@ class _Json:
     def __init__(self, data: bytes):
         try:
             loaded = json.loads(data.decode("utf-8"))
-        except (ValueError, RecursionError) as exc:  # UnicodeDecodeError and JSONDecodeError are both a ValueError
-            raise FormatError(f"not JSON ({exc})") from None
+        except json.JSONDecodeError as exc:  # where, and not what is there
+            raise FormatError(f"not JSON (line {exc.lineno}, column {exc.colno})") from None
+        except UnicodeDecodeError:
+            raise FormatError("not JSON (not UTF-8 text)") from None
+        except RecursionError:
+            raise FormatError("not JSON (nested too deeply)") from None
         if not isinstance(loaded, dict):
             raise FormatError("not a JSON object")
         self._loaded, self._data = loaded, data
diff --git a/src/reap/settings/kept.py b/src/reap/settings/kept.py
new file mode 100644
index 0000000..58e902f
--- /dev/null
+++ b/src/reap/settings/kept.py
@@ -0,0 +1,144 @@
+"""What earlier runs left that holds a secret (docs/topics/writing.md#secrets): the originals reap kept before it emptied the secrets in
+them, and the copies of a run that was stopped. `plan` lists them, and `apply` sees to them before anything else."""
+
+from __future__ import annotations
+
+import os
+import posixpath
+import re
+import shlex
+from collections.abc import Mapping
+from dataclasses import dataclass, field
+from pathlib import Path
+
+from reap.appdata import Facts
+from reap.device.adb import DeviceLike
+from reap.device.staged import STAGED
+from reap.errors import DeviceError
+from reap.run import Outcome
+from reap.settings.files import Reads
+from reap.settings.formats import FormatError, without_values
+
+_LEFT = "a copy that a stopped run left"
+
+
+@dataclass(frozen=True)
+class Original:
+    """An original that still holds `count` secrets, and the bytes it is to have."""
+
+    app: str
+    path: Path
+    count: int
+    emptied: bytes
+
+    def __str__(self) -> str:
+        return f"{self.count} secret{'' if self.count == 1 else 's'} in the original kept of {self.path.name}"
+
+
+@dataclass(frozen=True)
+class Leftovers:
+    """What a run found of earlier ones: files of reap's on the `computer`, copies on the `device`, each with its app, and `originals`.
+    `notes` name an original reap can't read."""
+
+    computer: list[Path] = field(default_factory=list)
+    device: list[tuple[str, str]] = field(default_factory=list)
+    originals: list[Original] = field(default_factory=list)
+    notes: list[str] = field(default_factory=list)
+
+    def __bool__(self) -> bool:
+        return bool(self.computer or self.device or self.originals)
+
+    def lines(self) -> list[str]:
+        """What `plan` prints of them."""
+        got = [f"  {'remove':<16} {'reap':<14} {path.name} in var/tmp, {_LEFT}" for path in self.computer]
+        got += [f"  {'remove':<16} {app:<14} {posixpath.basename(path)}, {_LEFT}" for app, path in self.device]
+        return got + [f"  {'empty':<16} {original.app:<14} {original}" for original in self.originals]
+
+
+def secrets_of(facts: Facts, place: str) -> set[tuple[str, ...]]:
+    """The secret keys a file place can hold: its own, or those of the file whose keys it takes."""
+    source = facts.places[place].keys_from
+    file = place if source == "own" else source
+    return {key.key for key in facts.keys if key.file == file and key.secret}
+
+
+def without_secrets(facts: Facts, place: str, data: bytes) -> tuple[bytes, int]:
+    """A file's bytes with each secret that has a value emptied, and how many that was. FormatError for a file reap can't follow."""
+    secret = secrets_of(facts, place)
+    return without_values(facts.places[place].format, data, secret) if secret else (data, 0)
+
+
+def _place_of(facts: Facts, name: str) -> str | None:
+    """The file place, of those that can hold a secret, whose file has this name on a device."""
+    for place, each in sorted(facts.places.items(), key=lambda item: item[1].scope is not None):  # the app's own files first
+        if each.kind != "file" or not secrets_of(facts, place):
+            continue
+        for alternative in each.at:
+            parts = re.split(r"(\{\w+\})", posixpath.basename(alternative.path or place))
+            if re.fullmatch("".join(".*" if part.startswith("{") else re.escape(part) for part in parts), name):
+                return place
+    return None
+
+
+def to_empty(originals: Path, apps: Mapping[str, tuple[str, Facts]]) -> tuple[list[Original], list[str]]:
+    """The originals kept for a device that still hold a secret, and a note for each that reap can't read. `apps` has each package's app
+    and its facts."""
+    got, notes = [], []
+    for package, (app, facts) in apps.items():
+        for path in sorted(each for each in (originals / package).rglob("*") if each.is_file()):
+            place = _place_of(facts, path.name)
+            if place is None:
+                continue
+            try:
+                emptied, count = without_secrets(facts, place, path.read_bytes())
+            except (FormatError, OSError) as exc:
+                notes.append(f"{app}: reap can't look for a secret in {path}: {getattr(exc, 'strerror', None) or exc}")
+                continue
+            if count:
+                got.append(Original(app, path, count, emptied))
+    return got, notes
+
+
+def left_on_computer(tmp: Path, serial: str) -> list[Path]:
+    """The files of reap's own that a killed run left under `var/tmp`: this device's, and those of a reap that kept no folder for each."""
+    return sorted(path for path in (*tmp.glob("tmp*"), *(tmp / serial).glob("tmp*")) if path.is_file())
+
+
+def left_on_device(dev: DeviceLike, reads: Reads) -> list[str]:
+    """The copies a stopped run left beside the app's files that can hold a secret: its own, and each file of a core or a folder that is there. One
+    that isn't there yet is still to be written, and its copy goes with that."""
+    paths = [path for path, name in reads.scoped_files.items() if secrets_of(reads.facts, name)]
+    for name, place in reads.facts.places.items():
+        if place.kind != "file" or place.scope is not None or not secrets_of(reads.facts, name):
+            continue
+        if all(alternative.base == "private" for alternative in place.at):
+            continue
+        if (path := reads.located(name).path) is not None:
+            paths.append(path)
+    return [f"{path}{STAGED}" for path in paths if dev.exists(f"{path}{STAGED}")]
+
+
+def clear(dev: DeviceLike, left: Leftovers) -> list[Outcome]:
+    """Each leftover removed, and each original emptied (`apply`)."""
+    outcomes = []
+    for path in left.computer:
+        try:
+            path.unlink(missing_ok=True)
+            outcomes.append(Outcome(True, f"removed {path.name} in var/tmp, {_LEFT}"))
+        except OSError as exc:
+            outcomes.append(Outcome(False, f"{path}: can't remove {_LEFT}: {exc.strerror}"))
+    for original in left.originals:
+        new = original.path.with_name(f"{original.path.name}.new")
+        try:
+            new.write_bytes(original.emptied)
+            os.replace(new, original.path)
+            outcomes.append(Outcome(True, f"{original.app}: emptied {original}"))
+        except OSError as exc:
+            outcomes.append(Outcome(False, f"{original.app}: can't empty {original}: {exc.strerror}"))
+    for app, path in left.device:
+        try:
+            dev.shell(f"rm -f {shlex.quote(path)}")
+            outcomes.append(Outcome(True, f"{app}: removed {posixpath.basename(path)}, {_LEFT}"))
+        except DeviceError as exc:
+            outcomes.append(Outcome(False, f"{app}: {posixpath.basename(path)}, {_LEFT}: {exc}"))
+    return outcomes
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 262a970..2ac6a71 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -33,6 +33,7 @@ from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
 from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same, shown_name
 from reap.settings.formats import FormatError, parse
+from reap.settings.kept import Leftovers, clear, left_on_computer, left_on_device, to_empty, without_secrets
 from reap.settings.mapped import reached
 from reap.settings.moving import _count, _keeping, _key_folders, _move_folders, _moves, _refusals, _waits, _yours
 from reap.settings.options import core_options
@@ -60,6 +61,7 @@ _FROM_LIBRARY = "once copied from your library"  # said of what waits for files
 class SettingsWork:
     mode: ModePlan
     apps: list[AppWork]
+    left: Leftovers
 
 
 def _controller(run: DeviceRun) -> tuple[Controller | None, str]:
@@ -350,6 +352,18 @@ class SettingsStep:
         self._settings = settings
         self._move_files = move_files
 
+    def _left(self, run: DeviceRun, works: list[AppWork]) -> Leftovers:
+        """What earlier runs left that holds a secret, this device's: in the originals of every app reap has facts of, wanted or not."""
+        workspace, serial = run.ctx.workspace, run.facts.serial
+        folder, known = workspace.device_dir(serial) / "originals", {}
+        for app, entry in run.values["apps"].items():
+            package = str(entry.get("package") or entry.get("pack_id"))
+            if (folder / package).is_dir() and (stored := self.apps.stored(app)) is not None:
+                known[package] = (app, stored.facts)
+        originals, notes = to_empty(folder, known)
+        device = [(work.key, path) for work in works for path in work.left]
+        return Leftovers(left_on_computer(workspace.var / "tmp", serial), device, originals, notes)
+
     @property
     def settings(self) -> dict[str, Setting]:
         return self._settings if self._settings is not None else self.apps.settings
@@ -394,7 +408,9 @@ class SettingsStep:
             work.moves = [folder for folder in work.moves if folder not in refused]
             notes += refused.values()
         notes += _loose_notes(run, works, _yours(run, self.settings))
-        lines = [mode_plan.line] if mode_plan.line else []
+        left = self._left(run, works)
+        notes += left.notes
+        lines = left.lines() + ([mode_plan.line] if mode_plan.line else [])
         moving = self._move_files
         for work in works:
             lines += _lines(work, moving)
@@ -406,14 +422,14 @@ class SettingsStep:
             if work.pointing is not None and work.key not in closes:
                 closing = f"  {'warning':<16} {work.key:<14} is closed for this change"
                 work.artwork = replace(work.artwork, lines=(*work.artwork.lines, closing))
-        own = mode_plan.changes or any(
+        own = mode_plan.changes or bool(left) or any(
             work.files or work.copies or work.adopt or work.recorded or _to_move(work, moving) for work in works
         )
         own = own or any(not run.device.exists(folder) for work in works for folder in work.folders)  # apply makes them
         yours = any(work.instructions for work in works)
         return StepPlan(
             self.name,
-            data=SettingsWork(mode_plan, works),
+            data=SettingsWork(mode_plan, works, left),
             lines=lines,
             changes=own or yours,
             asked=[each for work in works for each in work.asked],
@@ -505,6 +521,7 @@ class SettingsStep:
             work.moves = [folder for folder in work.moves if folder.by != "key" or folder.new in keyed]
             work.files = _keeping(work.files, held)
             work.located = reads.found()
+            work.left = left_on_device(run.device, reads) if predicted else []  # `plan` lists them, and `apply` goes by its list
             placed = set(work.located.values())
             work.picked = [grant for grant in reads.ctx.grants if grant not in placed and reads.exists(grant)]
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
@@ -640,13 +657,16 @@ class SettingsStep:
             if app.files or app.instructions or app.found or app.waits or app.copies or app.adopt or app.recorded
             or _to_move(app, moving)
         ]
+        cleared = clear(run.device, work.left)
+        if not all(outcome.ok for outcome in cleared) and _lost(run.device):
+            return [*cleared, *(Outcome(False, f"{app.key}: {NOT_ATTEMPTED}") for app in todo)]
         try:
             mode = apply_mode(run.device, work.mode)
         except DeviceError as exc:  # refused, the mode fails and the apps go on; lost, nothing more is attempted
             mode = Outcome(False, f"controller mode: {exc}")
             if _lost(run.device):
-                return [mode, *(Outcome(False, f"{app.key}: {NOT_ATTEMPTED}") for app in todo)]
-        outcomes = [mode] if mode is not None else []
+                return [*cleared, mode, *(Outcome(False, f"{app.key}: {NOT_ATTEMPTED}") for app in todo)]
+        outcomes = cleared + ([mode] if mode is not None else [])
         for index, planned in enumerate(todo):
             done, lost = self._apply_app(run, planned, earlier, work.apps, arriving)
             outcomes += done
@@ -886,7 +906,10 @@ class SettingsStep:
                 run.state.begin_options(work.key, file.path, changes, work.first_install_time, made=made)
 
         try:
-            differs = rewrite(run.device, file, self.apps.stored(work.key).facts, original, workspace.var / "tmp", writing)
+            facts = self.apps.stored(work.key).facts
+            differs = rewrite(
+                run.device, file, facts, original, workspace.staging(run.facts.serial), lambda data: without_secrets(facts, file.place, data)[0], writing,
+            )
         except (MissingFile, FormatError) as exc:  # this file fails; the device is still there
             return Outcome(False, f"{work.key}: {file.shown}: {exc}")
         if differs is not None:
diff --git a/tests/test_secrets.py b/tests/test_secrets.py
index 343f005..76be68a 100644
--- a/tests/test_secrets.py
+++ b/tests/test_secrets.py
@@ -9,8 +9,11 @@ import sys
 import pytest
 
 from reap.config.secrets import Reference, reference, secret_problem
-from reap.errors import SecretError
+from reap.device.adb import Adb
+from reap.device.staged import staged
+from reap.errors import DeviceError, SecretError
 from reap.secrets import Secrets, handed_over, is_handed_over
+from tests.fakes import FakeDevice
 
 MARK = "zqMARKEDzq"
 
@@ -173,3 +176,58 @@ def test_a_record_of_what_was_handed_over_tells_it_from_another_and_doesnt_hold_
     assert is_handed_over(MARK, one) and is_handed_over(MARK, two) and not is_handed_over(MARK + "x", one)
     assert one["salt"] != two["salt"] and one["scrypt"] != two["scrypt"]  # so two records of one secret don't show they are
     assert MARK not in json.dumps(one) and MARK.encode().hex() not in json.dumps(one)
+
+
+class Interrupted(FakeDevice):
+    """A device whose push, or whose block, ends badly."""
+
+    def push(self, local, remote):
+        super().push(local, remote)
+        self.seen = (local, local.read_bytes(), local.stat().st_mode & 0o777)
+        if getattr(self, "fails", None):
+            raise self.fails
+
+
+@pytest.mark.parametrize("fails", [DeviceError("lost"), KeyboardInterrupt(), OSError("disk")])
+def test_a_staged_copy_is_gone_however_the_push_ends(tmp_path, fails):
+    dev = Interrupted()
+    dev.fails = fails
+    with pytest.raises(type(fails)):
+        with staged(dev, b"new", "/sdcard/a b.cfg", tmp_path / "tmp" / "S1"):
+            raise AssertionError("the block doesn't run")
+    assert dev.deleted == ["/sdcard/a b.cfg.reap-tmp"] and dev.remote_files == {} and list((tmp_path / "tmp").iterdir()) == []
+
+
+@pytest.mark.parametrize("fails", [None, DeviceError("refused"), KeyboardInterrupt()])
+def test_a_staged_copy_is_there_for_the_block_alone_and_on_the_computer_only_for_the_push(tmp_path, fails):
+    dev, folder = Interrupted(), tmp_path / "tmp" / "S1"
+    try:
+        with staged(dev, b"new", "/sdcard/a.cfg", folder) as copy:
+            assert dev.remote_files == {copy: b"new"} and not folder.exists()
+            if fails is not None:
+                raise fails
+    except type(fails) if fails is not None else ():
+        pass
+    local, data, mode = dev.seen
+    assert data == b"new" and mode == 0o600 and local.parent == folder
+    assert dev.remote_files == {} and not local.exists()
+
+
+def test_when_the_device_is_lost_what_went_wrong_first_is_reported(tmp_path):
+    dev = FakeDevice()
+
+    def gone(command):
+        raise DeviceError("rm: no device")
+
+    dev.on("rm -f ", gone)
+    with pytest.raises(DeviceError, match="^first$"):
+        with staged(dev, b"new", "/sdcard/a.cfg", tmp_path):
+            raise DeviceError("first")
+
+
+def test_a_read_that_stops_part_way_never_says_what_it_had_read():
+    answer = subprocess.CompletedProcess([], 0, "yes\n", "")
+    partial = subprocess.CompletedProcess([], 1, f'cheevos_password = "{MARK}"'.encode(), b"")
+    dev = Adb(runner=lambda args: answer, binary_runner=lambda args: partial).device("X")
+    with pytest.raises(DeviceError, match=r"^X: reading /sdcard/x\.cfg failed: exit 1$"):
+        dev.read("/sdcard/x.cfg")
diff --git a/tests/test_settings_formats.py b/tests/test_settings_formats.py
index e1a95b9..9eadc20 100644
--- a/tests/test_settings_formats.py
+++ b/tests/test_settings_formats.py
@@ -1,7 +1,7 @@
 import pytest
 
 from reap.appdata import _LINE_FORMATS, FORMATS
-from reap.settings.formats import FORMATS_HANDLED, FormatError, parse
+from reap.settings.formats import FORMATS_HANDLED, FormatError, parse, without_values
 
 CFG = b'# comment\ninput_enable_hotkey_btn = "109"\nsavefile_directory = "default"\nvideo_driver = "gl"\n'
 
@@ -289,11 +289,32 @@ def test_a_file_that_is_no_json_object_is_refused(data, message):
 
 def test_a_line_that_is_not_utf8_is_named_with_its_bytes_escaped():
     with pytest.raises(FormatError) as info:
-        parse("es_settings_xml", b"<root \xff>\n")
-    assert str(info.value).endswith(r"line 1: <root \xff>")
+        parse("flycast_mapping", b"[emulator]\nversion = 4\n[digital]\nbind0 = \xff\n")
+    assert str(info.value).endswith(r"line 4: bind0 = \xff")
     str(info.value).encode("utf-8")  # printable: no lone surrogate from the bad byte
 
 
+def test_an_error_about_a_file_that_may_hold_an_account_says_where_and_not_what():
+    line = b'<string name="ScraperPasswordScreenScraper" value="hunter2">\n'  # not closed as ES-DE closes it
+    with pytest.raises(FormatError, match="^es_settings_xml: can't follow line 2$"):
+        parse("es_settings_xml", b'<?xml version="1.0"?>\n' + line)
+    for data, where in ((b'{"a": "hunter2', "line 1, column 7"), (b'{\n"a": "\\hunter2"}', "line 2, column 7"), (b'{"a": "\xff"}', "not UTF-8 text")):
+        with pytest.raises(FormatError, match=rf"^not JSON \({where}\)$"):
+            parse("json", data)
+
+
+def test_emptying_keys_leaves_every_other_byte():
+    cfg = b'a = "1"\r\ncheevos_password = "one"\r\n# cheevos_password\r\ncheevos_password = two\r\ncheevos_token = ""\xff'
+    keys = {("cheevos_password",), ("cheevos_token",)}
+    emptied = b'a = "1"\r\ncheevos_password = ""\r\n# cheevos_password\r\ncheevos_password = ""\r\ncheevos_token = ""\xff'
+    assert without_values("retroarch_cfg", cfg, {("cheevos_password",)}) == (emptied, 1)
+    plain = b'Token=\n[achievements]\nToken =\n'  # nothing to empty: not one space changes
+    assert without_values("ini", plain, {("achievements", "Token")}) == (plain, 0)
+    assert without_values("ini", b"[achievements]\nToken = t\n[x]\nToken = t\n", {("achievements", "Token")}) == (b"[achievements]\nToken = \n[x]\nToken = t\n", 1)
+    with pytest.raises(FormatError, match="can't empty a key in this format"):
+        without_values("json", b"{}", keys)
+
+
 @pytest.mark.parametrize("format", sorted(set(FORMATS) - set(FORMATS_HANDLED)))
 def test_every_other_format_has_no_handler(format):
     assert set(FORMATS_HANDLED) <= set(FORMATS)
diff --git a/tests/test_settings_secrets.py b/tests/test_settings_secrets.py
new file mode 100644
index 0000000..cfefe7b
--- /dev/null
+++ b/tests/test_settings_secrets.py
@@ -0,0 +1,128 @@
+"""A secret on its way to an app's file, and what earlier runs left (docs/topics/writing.md#secrets), through the settings step. Every value
+is made up."""
+
+from reap.errors import DeviceError
+from reap.install.apply import NOT_ATTEMPTED
+from reap.run import Outcome
+from reap.settings.kept import left_on_computer
+from tests.test_settings_step import CFG, CFG_PATH, ES_SETTINGS, ESDE, PPSSPP, RA_CONFIG, RETROARCH, STORAGE, nova_bench, original_of
+
+THEIRS = "zqTHEIRSzq"
+
+
+def test_the_original_is_kept_without_its_secrets_and_the_file_itself_keeps_them(tmp_path):
+    b = nova_bench(tmp_path)  # no secret in the config: the account was typed on the device
+    b.dev.remote_files[CFG_PATH] = CFG + f'cheevos_password = "{THEIRS}"\nmenu_driver = "ozone"\n'.encode()
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    assert original_of(b, RETROARCH, CFG_PATH).read_bytes() == CFG + b'cheevos_password = ""\nmenu_driver = "ozone"\n'
+    assert f'cheevos_password = "{THEIRS}"\n'.encode() in b.dev.remote_files[CFG_PATH]
+
+
+def test_originals_kept_before_are_emptied_once_an_override_of_a_core_and_an_app_not_wanted_now_included(tmp_path):
+    b = nova_bench(tmp_path)
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    override = f"{RA_CONFIG}/mGBA/mGBA.cfg"
+    psp = f"{STORAGE}/PSP/SYSTEM/ppsspp.ini"
+    kept = {
+        original_of(b, RETROARCH, CFG_PATH): f'cheevos_password = "{THEIRS}"\ncheevos_username = "{THEIRS}"\nx = "1"\n',
+        original_of(b, RETROARCH, override): f'netplay_password = "{THEIRS}"\n',
+        original_of(b, PPSSPP, psp): f"[Achievements]\nAchievementsToken = {THEIRS}\n[General]\nFirstRun = False\n",
+        original_of(b, RETROARCH, f"{RA_CONFIG}/mGBA/gba.slangp"): "shaders = 1\n",
+        original_of(b, "org.example.unknown", "/sdcard/x.ini"): "x = 1\n",
+    }
+    for path, text in kept.items():
+        path.parent.mkdir(parents=True, exist_ok=True)
+        path.write_text(text, encoding="utf-8")
+    plan = b.step.plan(b.run, b.earlier)
+    assert plan.changes and plan.lines == [
+        "  empty            retroarch      2 secrets in the original kept of retroarch.cfg",
+        "  empty            retroarch      1 secret in the original kept of mGBA.cfg",
+        "  empty            ppsspp         1 secret in the original kept of ppsspp.ini",
+    ]
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert outcomes[0] == Outcome(True, "retroarch: emptied 2 secrets in the original kept of retroarch.cfg") and all(each.ok for each in outcomes)
+    now = [path.read_text(encoding="utf-8") for path in kept]
+    assert now == [
+        'cheevos_password = ""\ncheevos_username = ""\nx = "1"\n', 'netplay_password = ""\n',
+        "[Achievements]\nAchievementsToken = \n[General]\nFirstRun = False\n", "shaders = 1\n", "x = 1\n",
+    ]
+    again = b.step.plan(b.run, b.earlier)
+    assert again.lines == [] and not again.changes
+
+
+def test_an_original_reap_cant_follow_is_a_note_and_stays(tmp_path):
+    b = nova_bench(tmp_path)
+    original = original_of(b, ESDE, ES_SETTINGS)
+    original.parent.mkdir(parents=True)
+    original.write_text(f"<root>{THEIRS}", encoding="utf-8")
+    [note] = [note for note in b.step.plan(b.run, b.earlier).notes if "original" in note]
+    assert note == f"esde: reap can't look for a secret in {original}: es_settings_xml: can't follow line 1"
+
+
+def test_what_a_stopped_run_left_is_listed_and_goes_first_even_with_nothing_else_to_do(tmp_path):
+    b = nova_bench(tmp_path)
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    b.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = THEIRS.encode()
+    mine, older, another = b.ws.staging("NOVA0001") / "tmpa", b.ws.var / "tmp" / "tmpb", b.ws.staging("OTHER1") / "tmpc"
+    for path in (mine, older, another):
+        path.parent.mkdir(parents=True, exist_ok=True)
+        path.write_text(THEIRS, encoding="utf-8")
+    plan = b.step.plan(b.run, b.earlier)
+    left = "a copy that a stopped run left"
+    assert plan.changes and plan.lines == [
+        f"  remove           reap           tmpa in var/tmp, {left}", f"  remove           reap           tmpb in var/tmp, {left}",
+        f"  remove           retroarch      retroarch.cfg.reap-tmp, {left}",
+    ]
+    assert mine.exists() and f"{CFG_PATH}.reap-tmp" in b.dev.remote_files  # plan changes nothing
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert outcomes[-1] == Outcome(True, f"retroarch: removed retroarch.cfg.reap-tmp, {left}")
+    assert not mine.exists() and not older.exists() and f"{CFG_PATH}.reap-tmp" not in b.dev.remote_files
+    assert another.exists()  # another device's run may be using it now
+    assert b.step.plan(b.run, b.earlier).lines == [] and left_on_computer(b.ws.var / "tmp", "NOVA0001") == []
+
+
+def test_a_copy_left_beside_a_cores_file_is_found_too(tmp_path):
+    b = nova_bench(tmp_path)
+    core = f"{RA_CONFIG}/Snes9x/Snes9x.cfg"
+    b.dev.remote_files[core] = f'netplay_password = "{THEIRS}"\n'.encode()
+    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
+    b.dev.remote_files[f"{core}.reap-tmp"] = b.dev.remote_files[core]
+    plan = b.step.plan(b.run, b.earlier)
+    assert plan.changes and plan.lines == ["  remove           retroarch      Snes9x.cfg.reap-tmp, a copy that a stopped run left"]
+    b.step.apply(b.run, plan, b.earlier)
+    assert f"{core}.reap-tmp" not in b.dev.remote_files and not b.step.plan(b.run, b.earlier).changes
+
+
+def test_a_leftover_the_device_wont_remove_fails_and_the_rest_goes_on_unless_the_device_is_lost(tmp_path):
+    b = nova_bench(tmp_path)
+    b.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = b"x"
+    plan = b.step.plan(b.run, b.earlier)
+    refusals = [DeviceError("refused")]
+
+    def remove(command):
+        if refusals:
+            raise refusals[0]
+        b.dev.remote_files.pop(f"{CFG_PATH}.reap-tmp", None)
+        return ""
+
+    def alive(command):
+        """The probe: the device answers, and refuses nothing more."""
+        refusals.clear()
+        return ""
+
+    b.dev.on("rm -f ", remove)
+    b.dev.on("true", alive)
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert not outcomes[0].ok and outcomes[0].message.endswith("a copy that a stopped run left: refused")
+    assert outcomes[-1].ok and outcomes[-1].message.startswith("retroarch: wrote")
+
+    def gone(command):
+        raise DeviceError("gone")
+
+    c = nova_bench(tmp_path / "lost")
+    c.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = b"x"
+    plan = c.step.plan(c.run, c.earlier)
+    for command in ("rm -f ", "true"):
+        c.dev.on(command, gone)
+    lost = c.step.apply(c.run, plan, c.earlier)
+    assert [each.ok for each in lost] == [False, False] and lost[1].message == f"retroarch: {NOT_ATTEMPTED}"
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index 1105082..ff9cb4d 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -457,9 +457,9 @@ def test_a_refused_copy_fails_that_file_leaves_it_as_it_was_and_the_next_app_is_
     assert b.step.apply(b.run, plan, b.earlier) == REFUSED_CFG
     cmds = b.dev.commands
     copy = cmds.index(f"cp {CFG_PATH}.reap-tmp {CFG_PATH}")
-    assert cmds[copy + 1] == "true" and f"rm -f {CFG_PATH}.reap-tmp" not in cmds  # the probe: the device answers
+    assert cmds[copy + 1 : copy + 3] == [f"rm -f {CFG_PATH}.reap-tmp", "true"]  # its copy goes; the probe: the device answers
     assert b.dev.remote_files[CFG_PATH] == CFG  # neither written nor replaced
-    assert f"{CFG_PATH}.reap-tmp" in b.dev.remote_files  # the copy stays behind (tasks/backlog.md)
+    assert f"{CFG_PATH}.reap-tmp" not in b.dev.remote_files
     assert b"Pause = 10-109:10-99\n" in b.dev.remote_files[f"{system}/controls.ini"]
 
 
@@ -1134,7 +1134,7 @@ def test_a_file_that_cannot_be_parsed_fails_that_file_only(nova, tmp_path):
     nova.earlier["apps"] = StepPlan("apps", data=AppsPlan((*nova.earlier["apps"].data, esde)))
     nova.run.installed = installed_packages(nova.dev)
     plan = nova.step.plan(nova.run, nova.earlier)
-    assert plan.failed and plan.problems == ["esde: es_settings.xml: es_settings_xml: can't follow line 2: <root>"]
+    assert plan.failed and plan.problems == ["esde: es_settings.xml: es_settings_xml: can't follow line 2"]
     assert not any("es_settings.xml" in l for l in plan.lines) and len(set_lines(plan)) == 13  # RetroArch's lines
     assert plan.lines[-1] == "  warning          writing settings closes retroarch: save any game in progress first"
     outcomes = nova.step.apply(nova.run, plan, nova.earlier)
@@ -1229,8 +1229,8 @@ def test_a_lost_device_fails_the_file_and_marks_the_rest_not_attempted(tmp_path)
     def gone(command):
         raise DeviceError(lost)
 
-    b.dev.on("cp ", gone)
-    b.dev.on("true", gone)  # the probe: the device doesn't answer either
+    for command in ("cp ", "rm -f ", "true"):  # the last is the probe: the device doesn't answer either
+        b.dev.on(command, gone)
     outcomes = b.step.apply(b.run, plan, b.earlier)  # returns: the next step's installed_packages stops the device
     assert outcomes == [
         Outcome(False, f"fakeapp: a.ini: {lost}"),
@@ -1238,7 +1238,9 @@ def test_a_lost_device_fails_the_file_and_marks_the_rest_not_attempted(tmp_path)
         Outcome(False, f"fakeapp: {PICK_FAKE_SAVES}: {NOT_ATTEMPTED}"),  # its instruction doesn't vanish
         Outcome(False, f"retroarch: {NOT_ATTEMPTED}"),
     ]
-    assert b.dev.commands[-2:] == [f"cp {FAKE_FILES}/a.ini.reap-tmp {FAKE_FILES}/a.ini", "true"]  # nothing sent after
+    assert b.dev.commands[-3:] == [
+        f"cp {FAKE_FILES}/a.ini.reap-tmp {FAKE_FILES}/a.ini", f"rm -f {FAKE_FILES}/a.ini.reap-tmp", "true",
+    ]  # nothing sent after
     assert b.run.state.listed("fakeapp") == {}
 
 
@@ -1373,7 +1375,7 @@ def test_rewrite_creates_a_scoped_file_and_keeps_no_original(tmp_path, nova):
     path = f"{STORAGE}/RetroArch/config/Snes9x/Snes9x.cfg"
     file = FileWork("core_override", path, "retroarch_cfg", [KeyChange("core_override", ("input_player1_a_btn",), "97", "bind south", scoped=Scoped(library_name="Snes9x"))], present=False, scoped=Scoped(library_name="Snes9x"))
     sent, read = len(nova.dev.commands), len(nova.dev.reads)
-    assert rewrite(nova.dev, file, Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp") is None
+    assert rewrite(nova.dev, file, Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp", bytes) is None
     assert nova.dev.remote_files[path] == b'input_player1_a_btn = "97"\n' and not (tmp_path / "orig").exists()
     assert nova.dev.commands[sent:] == [f"cp {path}.reap-tmp {path}", f"rm -f {path}.reap-tmp"]  # cp makes the file
     assert nova.dev.reads[read:] == [path]  # the read-back only
@@ -1381,7 +1383,7 @@ def test_rewrite_creates_a_scoped_file_and_keeps_no_original(tmp_path, nova):
 
 def test_rewrite_reads_a_scoped_file_that_appeared_since_it_was_planned(tmp_path, nova):  # closing the app made it
     nova.dev.remote_files[SNES9X_CFG] = b'video_driver = "gl"\n'
-    assert rewrite(nova.dev, core_file(SNES9X, False), Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp") is None
+    assert rewrite(nova.dev, core_file(SNES9X, False), Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp", bytes) is None
     assert nova.dev.remote_files[SNES9X_CFG] == b'video_driver = "gl"\ninput_player1_a_btn = "97"\n'
     assert (tmp_path / "orig").read_bytes() == b'video_driver = "gl"\n'  # read like any file: its original kept
 
~~~~

## Task 3: The config names a secret, and reap looks it up

**Consumes:** everything above.
**Produces:** `with_secrets(app, raw, stored, look_up) -> (raw, problems)`; `held_secret(current) -> str`; `named_secrets(values, apps) -> dict[path, str]`;
`SettingsStep(…, secrets=None)`.

This is the switch: from here a value typed into `config.yaml` is refused.

- [ ] Take the patch out and apply its tests alone, then run them: they fail, or don't import.

```bash
awk '/^~~~~diff task-3$/{f=1;next} /^~~~~$/{f=0} f' plans/2026-12-31-secrets-by-name.md > /tmp/task-3.patch && git apply --include='tests/*' /tmp/task-3.patch
```

- [ ] Apply the rest, and run them again: they pass.

```bash
git apply --exclude='tests/*' /tmp/task-3.patch && uv run --isolated --python 3.13 pytest -q tests/test_settings_secrets.py tests/test_settings_raw.py tests/test_config_show.py tests/test_validate.py tests/test_doctor.py
```

- [ ] Run the suite on both Pythons, then commit: `Secrets by name: a config names a secret, and reap looks it up`

~~~~diff task-3
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index 19c16e5..52ec123 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -819,8 +819,8 @@ def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | No
     """What is wrong with a raw key's value for the stored key's type, or None when it fits: a YAML bool for a bool,
     a whole number for an int, a number for a float, one of an enum's values (compared as text), hex digits as text
     for a hex, a list of text for a string_set (empty allowed), and text or a whole number for every other type, which reap
-    writes as text: a value YAML read as something else has lost what you typed, and so may a whole number for a secret, which
-    `plan` can't show, or for an axis, whose sign counts. In a file whose `format` keeps one key per line, text holds no line break."""
+    writes as text: a value YAML read as something else has lost what you typed, and so may a whole number for an axis, whose sign
+    counts. A secret's value, checked once it's looked up, is in no message. In a file whose `format` keeps one key per line, text holds no line break."""
     if format in _LINE_FORMATS and isinstance(value, str) and ("\n" in value or "\r" in value):
         return "a value on a line format can't hold a line break"
     if format == "ini" and isinstance(value, str) and value != value.strip():
@@ -841,7 +841,8 @@ def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | No
         allowed = [v for v, _label in key.values]
         if isinstance(value, (str, int, float)) and text(value) in allowed:
             return None
-        return f"expected one of {', '.join(allowed)}, not {value!r}" + (_QUOTE_IT if isinstance(value, bool) else "")
+        given = "" if key.secret else f", not {value!r}"
+        return f"expected one of {', '.join(allowed)}{given}" + (_QUOTE_IT if isinstance(value, bool) else "")
     if key.type == "hex":
         if isinstance(value, str) and _HEX.fullmatch(value):
             return None
@@ -850,6 +851,6 @@ def check_raw_value(key: Key, value: Any, format: str | None = None) -> str | No
         return None if isinstance(value, list) and all(isinstance(item, str) for item in value) else "expected a list of text"
     if key.type == "axis" and not isinstance(value, str):
         return "expected an axis and its way as text, such as '+6': YAML reads an unquoted +6 as 6, so quote it"
-    if (key.secret or isinstance(value, (bool, float))) and not isinstance(value, str):
+    if isinstance(value, (bool, float)):
         return "expected text; YAML changes an unquoted yes, 1.10 or 12:30, so quote it"
     return None if isinstance(value, (str, int)) else "expected text"
diff --git a/src/reap/commands/config.py b/src/reap/commands/config.py
index 82a7ad1..5fd5658 100644
--- a/src/reap/commands/config.py
+++ b/src/reap/commands/config.py
@@ -7,7 +7,6 @@ from reap.commands.common import add_device_options, load_configs, select
 from reap.config.card import put_on_card
 from reap.config.options import listing, options_of, unused_options
 from reap.config.resolve import resolve
-from reap.config.settings import secret_paths
 from reap.config.show import render
 from reap.config.validate import no_options
 from reap.errors import ConfigError
@@ -47,6 +46,5 @@ def _show(ctx, args) -> int:
             file=ctx.err,
         )
     worked_out = answers(resolved, builtin.settings, builtin.apps)
-    secret, unused = secret_paths(resolved.values, builtin.apps), unused_options(resolved.values, builtin.apps)
-    print(render(resolved, secret, worked_out, unused), file=ctx.out)
+    print(render(resolved, worked_out, unused_options(resolved.values, builtin.apps)), file=ctx.out)
     return 0
diff --git a/src/reap/commands/doctor.py b/src/reap/commands/doctor.py
index 122bf1a..147578b 100644
--- a/src/reap/commands/doctor.py
+++ b/src/reap/commands/doctor.py
@@ -6,9 +6,11 @@ from dataclasses import dataclass
 
 from reap.commands.common import connected, load_configs, why_unusable
 from reap.config.library import command_words
-from reap.errors import NetError, ReapError
+from reap.config.settings import named_secrets
+from reap.errors import NetError, ReapError, SecretError
 from reap.install.wanted import extra_apk_files
 from reap.library.tool import starts
+from reap.secrets import Secrets
 
 
 @dataclass(frozen=True)
@@ -22,6 +24,25 @@ def add_parser(sub) -> None:
     sub.add_parser("doctor", help="check adb, devices, network and the workspace")
 
 
+def _secrets_checks(ctx, builtin, user) -> list[Check]:
+    """One line for the secrets, or one for each that is wrong (docs/topics/configuration.md#secrets). No command is run: it could ask you
+    to unlock something."""
+    secrets = Secrets(ctx.workspace.secrets_path)
+    named = dict.fromkeys(value for tier in (user, *user.get("profiles", [])) for value in named_secrets(tier, builtin.apps).values())
+    wrong = [why for value in named if (why := secrets.missing(value)) is not None]
+    said = "your config names none"
+    if named:
+        said = f"{len(named)} named in your config"
+        if commands := sum(value.startswith("command:") for value in named):
+            said += f", {commands} by a command, which wasn't run"
+    if ctx.workspace.secrets_path.exists():
+        try:
+            said += f"; {len(secrets.named())} in {ctx.workspace.secrets_path}"
+        except SecretError as exc:
+            wrong.append(str(exc))
+    return [Check(False, "secrets", why) for why in dict.fromkeys(wrong)] or [Check(True, "secrets", said)]
+
+
 def local_checks(ctx) -> list[Check]:
     checks = []
     version = ctx.adb.version()
@@ -53,6 +74,7 @@ def local_checks(ctx) -> list[Check]:
             checks.append(Check(True, "config", f"{ctx.workspace.config_path} ({len(enabled)} systems enabled by name at top level{picked})"))
         else:
             checks.append(Check(True, "config", "no config.yaml (built-in defaults only)"))
+        checks += _secrets_checks(ctx, builtin, user)
         configured = user.get("extra_apks", {}).get("dir", builtin.defaults["extra_apks"]["dir"])
         folder = ctx.workspace.extra_apks_dir(configured)
         if not folder.is_dir():
diff --git a/src/reap/config/settings.py b/src/reap/config/settings.py
index a54632b..3a47ae9 100644
--- a/src/reap/config/settings.py
+++ b/src/reap/config/settings.py
@@ -1,5 +1,5 @@
 """reap's settings and an app's own keys in a resolved config (docs/topics/settings.md): the value each setting
-takes for one app, core or system, and which raw keys are secret."""
+takes for one app, core or system, and the secrets a config names."""
 
 from __future__ import annotations
 
@@ -8,6 +8,7 @@ from typing import Any, Iterator, NamedTuple
 
 from reap.appdata import Apps, Setting, find_key
 from reap.config.resolve import Resolved
+from reap.config.secrets import NONE
 
 
 class InEffect(NamedTuple):
@@ -85,10 +86,10 @@ def _leaf_paths(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[st
             yield prefix + (name,)
 
 
-def secret_paths(values: dict, apps: Apps) -> set[tuple[str, ...]]:
-    """The leaf paths under apps.<app>.raw.<file> whose key the app's stored scan marks secret, so `config show`
-    prints (secret) for them (docs/topics/settings.md#an-apps-own-keys)."""
-    secret: set[tuple[str, ...]] = set()
+def named_secrets(values: dict, apps: Apps) -> dict[tuple[str, ...], str]:
+    """Each secret a tier or a merged config names (docs/topics/configuration.md#secrets), by the path of its key:
+    `secret:…`, `env:…` or `command:…`. A key that says `none` names none."""
+    named: dict[tuple[str, ...], str] = {}
     for app, spec in (values.get("apps") or {}).items():
         raw = spec.get("raw") if isinstance(spec, dict) else None
         if not isinstance(raw, dict) or (stored := apps.stored(app)) is None:
@@ -98,6 +99,6 @@ def secret_paths(values: dict, apps: Apps) -> set[tuple[str, ...]]:
                 continue
             for path in _leaf_paths(keys):
                 key = find_key(stored.facts, file, path)
-                if key is not None and key.secret:
-                    secret.add(("apps", app, "raw", file) + path)
-    return secret
+                if key is not None and key.secret and (value := _at(keys, path)) != NONE:
+                    named[("apps", app, "raw", file) + path] = value
+    return named
diff --git a/src/reap/config/show.py b/src/reap/config/show.py
index b5f4a03..e4f8a3c 100644
--- a/src/reap/config/show.py
+++ b/src/reap/config/show.py
@@ -65,19 +65,15 @@ def _unused(path: tuple[str, ...], resolved: Resolved) -> bool:
 
 def render(
     resolved: Resolved,
-    secret: set[tuple[str, ...]] | frozenset[tuple[str, ...]] = frozenset(),
     answers: Mapping[tuple[str, ...], str] = MappingProxyType({}),
     unused: Collection[tuple[str, ...]] = (),
 ) -> str:
-    """One row per leaf, and one for each block of a model's facts: its path, its value, and the tier that set it. A path in
-    `secret` (a raw key the stored scan marks secret: reap.config.settings.secret_paths) shows (secret) in place of
-    its value. `answers` is what a value reap works out comes to (reap.settings.rules.answers), shown after it. `unused` is the
+    """One row per leaf, and one for each block of a model's facts: its path, its value, and the tier that set it. A
+    secret shows as your config has it, which is its name. `answers` is what a value reap works out comes to (reap.settings.rules.answers), shown after it. `unused` is the
     systems' options that do nothing (reap.config.options.unused_options)."""
     rows = []
     for path, value in _leaves(resolved.values):
-        if path in secret:
-            text = "(secret)"
-        elif path in MODEL_ROWS:
+        if path in MODEL_ROWS:
             text = MODEL_ROWS[path](value)
         else:
             text = _text(value) + (" (unused)" if path in unused or _unused(path, resolved) else "")
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index d5f083f..e69d634 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -32,6 +32,7 @@ from reap.appdata import (
 from reap.config.library import KINDS, STORAGES, command_words, library_of
 from reap.config.match import match_tier
 from reap.config.options import options_of, owner, running_core
+from reap.config.secrets import secret_problem
 from reap.errors import ConfigError
 
 TOP_KEYS = (
@@ -401,7 +402,7 @@ def _check_raw(value, here, app, problems, apps) -> None:
 
 def _check_raw_level(level, path, prefix, facts, file, paths, problems, format, refusal) -> None:
     """The names at key path `prefix` of a raw file: each a key, whose value is checked by its type and the file's
-    `format`, or a section that some key path goes on into, checked a level down. `paths` are the file's key paths;
+    `format` (a secret's, which names where the value is, by its form), or a section that some key path goes on into, checked a level down. `paths` are the file's key paths;
     an unknown name is hinted among their next parts after `prefix`, a list key's as stored (`FileName{n}`). `refusal`
     says why reap won't set a key it knows."""
     for part, value in level.items():
@@ -411,7 +412,10 @@ def _check_raw_level(level, path, prefix, facts, file, paths, problems, format,
             # find_key also finds a list key by its stored path, as a mapping names it; a raw key names one entry
             problems.add(f"{path}: `{part}` is a list key; name an entry by its number in place of {{n}}")
         elif key is not None:
-            if isinstance(value, dict):
+            if key.secret:
+                if (message := refusal(key) or secret_problem(value)) is not None:
+                    problems.add(f"{path}.{part}: {message}")
+            elif isinstance(value, dict):
                 problems.add(f"{path}: `{part}` is a key, not a section")
             elif (message := refusal(key) or check_raw_value(key, value, format)) is not None:
                 problems.add(f"{path}.{part}: {message}")
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 33aa570..5be721a 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -32,6 +32,11 @@ def shown_name(place: str, path: str, scoped: Scoped | None, whole: bool = False
     return "/".join(path.split("/")[-2:])
 
 
+def held_secret(current: str | None) -> str:
+    """All reap says, or keeps, of what an app has for a secret that isn't yours: never the value (writing.md#secrets)."""
+    return "(absent)" if current is None else "(another)" if current else "(empty)"
+
+
 @dataclass(frozen=True)
 class OptionsFile:
     """What a core options file has beside its changes (reap.settings.options): `records`, the value to have on record for each option once
@@ -60,7 +65,7 @@ class Recorded:
 @dataclass
 class FileWork:
     """One of an app's files with keys to change. `old` holds each changed key's value in the file now (None: absent),
-    for `plan`'s lines, and `secret` the changed keys whose values never print; `present` is whether the file is
+    for `plan`'s lines, and `secret` the changed keys whose values never print: `old` holds `held_secret` for one; `present` is whether the file is
     there. `scoped` names which of a scoped place's files it is: one that isn't there is created. `whole` is the file's
     every byte, for a file that is written whole and never key by key (a shader preset): its changes are then what
     `plan` lists, and `was` the bytes of the file the decision to write was made on, None for one that wasn't there.
@@ -91,7 +96,7 @@ class FileWork:
         for change in self.changes:
             old = self.old.get(change.key)
             was = "(absent)" if old is None else repr(old)
-            was, now = ("(secret)", "(secret)") if change.key in self.secret else (was, repr(change.value))
+            was, now = (old, "(secret)") if change.key in self.secret else (was, repr(change.value))
             why = f"   ({change.why})" if change.why is not None else ""
             shown = f"{self.shown} (new)" if self.options is not None and self.created else self.shown
             got.append(f"  {'set':<16} {app:<14} {shown:<24} {'/'.join(change.key):<30} {was} -> {now}{why}")
diff --git a/src/reap/settings/raw.py b/src/reap/settings/raw.py
index 5bc8d43..fc78946 100644
--- a/src/reap/settings/raw.py
+++ b/src/reap/settings/raw.py
@@ -4,10 +4,12 @@ them over the settings that write the same keys. Nothing here names an app."""
 
 from __future__ import annotations
 
-from collections.abc import Iterator
+from collections.abc import Callable, Iterator
 from typing import Any
 
-from reap.appdata import Facts, Key, StoredScan, find_key, raw_text, same_value, text
+from reap.appdata import Facts, Key, StoredScan, check_raw_value, find_key, raw_text, same_value, text
+from reap.config.secrets import NONE
+from reap.errors import SecretError
 from reap.settings.wanted import Instruction, KeyChange, Note
 
 
@@ -22,6 +24,37 @@ def _keys(level: dict, facts: Facts, file: str, prefix: tuple[str, ...] = ()) ->
             yield from _keys(value, facts, file, path)
 
 
+def with_secrets(
+    app: str, raw: dict[str, dict] | None, stored: StoredScan | None, look_up: Callable[[str], str]
+) -> tuple[dict[str, dict], list[str]]:
+    """`apps.<app>.raw` with each secret its config names looked up, and a problem for each that can't be had or that its file can't hold
+    (docs/topics/configuration.md#secrets), which names the key and never the value. That key is left out, as one that says `none` is."""
+    problems: list[str] = []
+
+    def filled(level: dict, file: str, prefix: tuple[str, ...]) -> dict:
+        got = {}
+        for name, value in level.items():
+            path = (*prefix, name)
+            key = find_key(stored.facts, file, path)
+            if key is None and isinstance(value, dict):
+                got[name] = filled(value, file, path)
+            elif key is None or not key.secret or (_is_private(stored.facts, file) and key.label is None):
+                got[name] = value  # the last: a key reap can only say it can't write, so its value is asked of nobody
+            elif value != NONE:
+                try:
+                    found = look_up(value)
+                    why = check_raw_value(key, found, stored.facts.places[file].format)
+                except SecretError as exc:
+                    why = str(exc)
+                if why is None:
+                    got[name] = found
+                else:
+                    problems.append(f"{app}: apps.{app}.raw.{file}.{'.'.join(path)}: {why}")
+        return got
+
+    return {file: filled(level, file, ()) for file, level in (raw or {}).items()}, problems
+
+
 def _is_private(facts: Facts, file: str) -> bool:
     """Whether a file is in the app's own storage wherever the app keeps it, so adb never reaches it."""
     return all(alternative.base == "private" for alternative in facts.places[file].at)
@@ -48,7 +81,7 @@ def _by_hand(app: str, file: str, path: tuple[str, ...], key: Key, value: Any, w
 
 
 def raw_wanted(app: str, raw: dict[str, dict] | None, stored: StoredScan | None) -> list[KeyChange | Instruction | Note]:
-    """`apps.<app>.raw`, checked as the config loaded: what each key asks for, in the config's order."""
+    """`apps.<app>.raw`, checked as the config loaded and its secrets looked up (`with_secrets`): what each key asks for, in the config's order."""
     got: list[KeyChange | Instruction | Note] = []
     for file, level in (raw or {}).items():
         for path, key, value in _keys(level, stored.facts, file):
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index 2ac6a71..a22dbad 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -27,11 +27,12 @@ from reap.install.grants import Grant
 from reap.install.plan import AppPlan
 from reap.install.step import CHANGES, AppsPlan
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
+from reap.secrets import Secrets
 from reap.settings.arriving import Arriving
 from reap.settings.artwork import plan_artwork
 from reap.settings.controller import ModePlan, apply_mode, plan_mode
 from reap.settings.copying import _copy, _planned_copies
-from reap.settings.files import AppWork, FileWork, Reads, _lost, rewrite, same, shown_name
+from reap.settings.files import AppWork, FileWork, Reads, _lost, held_secret, rewrite, same, shown_name
 from reap.settings.formats import FormatError, parse
 from reap.settings.kept import Leftovers, clear, left_on_computer, left_on_device, to_empty, without_secrets
 from reap.settings.mapped import reached
@@ -40,7 +41,7 @@ from reap.settings.options import core_options
 from reap.settings.places import (
     DATA_FOLDER, AppContext, FolderMove, _plain, data_place, join_and, named_after_pad, preference_labels, within,
 )
-from reap.settings.raw import raw_wanted
+from reap.settings.raw import raw_wanted, with_secrets
 from reap.settings.rules import app_fit, screen_of
 from reap.settings.scoped import (
     LATER, _known_rom_folders, _no_folder_known, _no_folder_notes, _own_missing, _rom_folders, _runs, _scoped,
@@ -317,7 +318,7 @@ def _copy_shows(reads: Reads, facts: Facts, file: str, key: tuple[str, ...]) ->
 def _in_words(facts: Facts, key: Key, value: str) -> str:
     """A key's value as the app shows it, by its stored scan, as an instruction for it says the wanted one."""
     if key.secret:
-        return "(secret)"
+        return held_secret(value)
     if key.type == "bool":
         for state, word in ((True, "on"), (False, "off")):
             if value == raw_text(facts, key, state):
@@ -347,10 +348,19 @@ def _read_back(
 class SettingsStep:
     name = "settings"
 
-    def __init__(self, apps: Apps | None = None, settings: dict[str, Setting] | None = None, move_files: bool = False):
+    def __init__(
+        self, apps: Apps | None = None, settings: dict[str, Setting] | None = None, move_files: bool = False, secrets: Secrets | None = None,
+    ):
         self.apps = apps if apps is not None else Apps()
         self._settings = settings
         self._move_files = move_files
+        self._secrets = secrets  # None: the workspace's own, from the first look-up on
+
+    def _look_up(self, run: DeviceRun, value: str) -> str:
+        """A secret's value, looked up once for all the devices of a run, in `plan` and in `apply`."""
+        if self._secrets is None:
+            self._secrets = Secrets(run.ctx.workspace.secrets_path)
+        return self._secrets.look_up(value)
 
     def _left(self, run: DeviceRun, works: list[AppWork]) -> Leftovers:
         """What earlier runs left that holds a secret, this device's: in the originals of every app reap has facts of, wanted or not."""
@@ -471,7 +481,10 @@ class SettingsStep:
                 return []
             return [roms[system]] if system in roms else [whole, *([f"{whole}/{table[system]}"] if system in table else [])]
 
-        raw = raw_wanted(key, (run.values["apps"].get(key) or {}).get("raw"), stored)
+        named = (run.values["apps"].get(key) or {}).get("raw")
+        found, missing = with_secrets(key, named, stored, lambda value: self._look_up(run, value))
+        work.problems += missing
+        raw = raw_wanted(key, found, stored)
         work.raw = [item for item in raw if isinstance(item, KeyChange)]
         reach = reached(self.apps, run.values, key, stored.facts) if stored is not None else frozenset()
         wanted = app_wanted(
@@ -637,6 +650,7 @@ class SettingsStep:
                 old[change.key] = current
                 if stored is not None and stored.secret:
                     secret.add(change.key)
+                    old[change.key] = held_secret(current)  # the value itself goes no further than this
                 if stored is not None and not stored.saved and place.keeps_foreign is not True:
                     work.notes.append(f"{key}: {'/'.join(change.key)} in {shown} lasts only until {key} next saves its"
                                       " settings; a later plan may list it again")
diff --git a/tests/test_config_show.py b/tests/test_config_show.py
index 27c7e8b..d0ac578 100644
--- a/tests/test_config_show.py
+++ b/tests/test_config_show.py
@@ -57,14 +57,13 @@ def test_config_show_command_resolves_the_selected_device(tmp_path):
     assert [l.split()[0] for l in lines if l.startswith("pack.")] == ["pack.version"]
 
 
-def test_config_show_masks_the_shipped_secret_keys(tmp_path):
+def test_config_show_prints_a_secrets_name_and_looks_nothing_up(tmp_path):
     (tmp_path / "config.yaml").write_text(
-        "apps:\n  retroarch: {raw: {retroarch.cfg: {cheevos_password: hunter2, cheevos_enable: true}}}\n", encoding="utf-8")
+        "apps:\n  retroarch: {raw: {retroarch.cfg: {cheevos_password: secret:mine, cheevos_enable: true}}}\n", encoding="utf-8")
     out = io.StringIO()
     assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out) == 0
-    assert "hunter2" not in out.getvalue()
     rows = {line.split()[0]: line.split()[1] for line in out.getvalue().splitlines()}
-    assert rows["apps.retroarch.raw.retroarch.cfg.cheevos_password"] == "(secret)"
+    assert rows["apps.retroarch.raw.retroarch.cfg.cheevos_password"] == "secret:mine"  # and there is no secrets.yaml
     assert rows["apps.retroarch.raw.retroarch.cfg.cheevos_enable"] == "true"
 
 
diff --git a/tests/test_doctor.py b/tests/test_doctor.py
index fb9db97..1b68ccc 100644
--- a/tests/test_doctor.py
+++ b/tests/test_doctor.py
@@ -1,4 +1,5 @@
 import io
+import sys
 
 from reap import cli
 from reap.errors import NetError
@@ -108,3 +109,23 @@ def test_the_config_line_names_the_set_your_top_level_picks(tmp_path):
     (tmp_path / "config.yaml").write_text("system_set: up-to-sixth-gen\nsystems: {nintendo_wii: {enabled: true}}\n", encoding="utf-8")
     _, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
     assert "(1 systems enabled by name at top level, system_set up-to-sixth-gen)" in text
+
+
+def test_the_secrets_line_says_what_is_missing_and_runs_no_command(tmp_path):
+    def named(*values):
+        keys = ", ".join(f"{key}: '{value}'" for key, value in zip(("cheevos_password", "cheevos_token", "webdav_password"), values))
+        profile = "profiles: [{name: a, match: {model: X}, apps: {esde: {raw: {es_settings.xml: {UIMode_passkey: 'secret:in_a_profile'}}}}}]\n"
+        (tmp_path / "config.yaml").write_text(f"apps: {{retroarch: {{raw: {{retroarch.cfg: {{{keys}}}}}}}}}\n{profile}", encoding="utf-8")
+        code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]))
+        return code, [line for line in text.splitlines() if "secrets:" in line]
+
+    assert named("secret:a", "env:REAP_TEST_UNSET", "command:no-such-program-here x") == (1, [
+        "FAIL  secrets: there is no secrets.yaml beside config.yaml", "FAIL  secrets: the environment has no REAP_TEST_UNSET",
+        "FAIL  secrets: no-such-program-here isn't a program reap can find",
+    ])
+    (tmp_path / "secrets.yaml").write_text("a: zqMARKEDzq\nin_a_profile: x\nspare: x\n", encoding="utf-8")
+    python = f'command:"{sys.executable}" -c "open(1/0)"'  # it would fail if it ran
+    assert named("secret:a", "none", python) == (0, [
+        f"ok    secrets: 3 named in your config, 1 by a command, which wasn't run; 3 in {tmp_path / 'secrets.yaml'}"])
+    (tmp_path / "secrets.yaml").write_text("a: [zqMARKEDzq]\n", encoding="utf-8")
+    assert named("none") == (1, [f"FAIL  secrets: {tmp_path / 'secrets.yaml'}: line 1: expected text after the name, not a map or a list"])
diff --git a/tests/test_settings_raw.py b/tests/test_settings_raw.py
index e9d8680..e6c7c11 100644
--- a/tests/test_settings_raw.py
+++ b/tests/test_settings_raw.py
@@ -20,18 +20,25 @@ def raw(app, file, keys):
     return f"apps: {{{app}: {{raw: {{{file}: {json.dumps(keys)}}}}}}}\n"
 
 
+def secrets(tmp_path, **named):
+    """The workspace's secrets.yaml."""
+    tmp_path.mkdir(parents=True, exist_ok=True)
+    (tmp_path / "secrets.yaml").write_text("".join(f"{name}: {json.dumps(value)}\n" for name, value in named.items()), encoding="utf-8")
+
+
 def line_for(plan, key):
     (line,) = [line for line in set_lines(plan) if key_of(line) == key]
     return line
 
 
 def test_a_raw_key_is_listed_written_read_back_and_quiet_once_the_app_saves_it_its_own_way(tmp_path):
-    keys = {"quit_press_twice": False, "menu_scale_factor": 0.5, "cheevos_password": "hunter2"}
+    keys = {"quit_press_twice": False, "menu_scale_factor": 0.5, "cheevos_password": "secret:cheevos"}
+    secrets(tmp_path, cheevos="hunter2")
     b = nova_bench(tmp_path, config=SNES + raw("retroarch", "retroarch.cfg", keys))
     b.dev.remote_files[CFG_PATH] += b'quit_press_twice = "true"\n'
     plan = b.step.plan(b.run, b.earlier)
     assert line_for(plan, "quit_press_twice").endswith("'true' -> 'false'   (apps.retroarch.raw)")
-    assert line_for(plan, "cheevos_password").endswith("(secret) -> (secret)   (apps.retroarch.raw)")
+    assert line_for(plan, "cheevos_password").endswith("(absent) -> (secret)   (apps.retroarch.raw)")
     assert "hunter2" not in "\n".join([*plan.lines, *plan.notes])
     outcomes = b.step.apply(b.run, plan, b.earlier)
     assert outcomes[-1] == Outcome(True, "retroarch: wrote 16 keys in retroarch.cfg")  # 13 of the settings' and these
@@ -102,7 +109,8 @@ def test_a_private_key_is_yours_to_do_and_the_setting_it_beats_is_not_asked_for_
 
 def test_a_private_key_with_no_name_in_the_app_is_a_note_and_a_secret_one_is_never_recorded(tmp_path):
     file = "me.magnum.melonds_preferences.xml"
-    keys = {"firmware_settings_nickname": "hunter2", "ra_token": "hunter2"}
+    keys = {"firmware_settings_nickname": "secret:mine", "ra_token": "secret:mine"}
+    secrets(tmp_path, mine="hunter2")
     b = melonds_bench(tmp_path, "apps: {melonds: {install: true, raw: {%s: %s}}}\n" % (file, json.dumps(keys)))
     plan = b.step.plan(b.run, b.earlier)
     assert [line[34:] for line in plan.lines if "nickname" in line][0].endswith("= (secret), in melonds's settings")
@@ -356,11 +364,12 @@ def test_a_secret_in_the_settings_copy_is_never_shown(tmp_path, monkeypatch):
     keys = tuple(dataclasses.replace(key, label="Room code") if key.secret else key for key in stored.facts.keys)
     changed = dataclasses.replace(stored, facts=dataclasses.replace(stored.facts, keys=keys))
     monkeypatch.setattr(Apps, "stored", lambda self, app: changed)
-    b = rom_bench(tmp_path, "armsx2", PS2 + raw("armsx2", "ARMSX2.xml", {"config.global": {"localLinkRoomCode": "hunter2"}}))
+    secrets(tmp_path, room="hunter2")
+    b = rom_bench(tmp_path, "armsx2", PS2 + raw("armsx2", "ARMSX2.xml", {"config.global": {"localLinkRoomCode": "secret:room"}}))
     copied(b, {"global": {"localLinkRoomCode": "swordfish"}})
     plan = b.step.plan(b.run, b.earlier)
     said = "\n".join([*plan.lines, *plan.notes, *(each.text for each in plan.asked)])
-    assert "= (secret), in armsx2's settings (it has (secret))" in said and "hunter2" not in said and "swordfish" not in said
+    assert "= (secret), in armsx2's settings (it has (another))" in said and "hunter2" not in said and "swordfish" not in said
 
 
 def test_a_raw_key_with_no_name_keeps_its_note_whatever_the_settings_copy_shows(tmp_path):
diff --git a/tests/test_settings_secrets.py b/tests/test_settings_secrets.py
index cfefe7b..14062fe 100644
--- a/tests/test_settings_secrets.py
+++ b/tests/test_settings_secrets.py
@@ -1,13 +1,72 @@
-"""A secret on its way to an app's file, and what earlier runs left (docs/topics/writing.md#secrets), through the settings step. Every value
-is made up."""
+"""A secret on its way from the config to an app's file (docs/topics/writing.md#secrets), through the settings step and through the whole
+command line. Every value is made up; MARK is the config's and THEIRS the device's, and neither may show anywhere but where it belongs."""
 
+import io
+import json
+import shlex
+import subprocess
+import sys
+
+import pytest
+
+from reap import cli
 from reap.errors import DeviceError
 from reap.install.apply import NOT_ATTEMPTED
+from reap.pack.fetch import PACK_API
 from reap.run import Outcome
 from reap.settings.kept import left_on_computer
-from tests.test_settings_step import CFG, CFG_PATH, ES_SETTINGS, ESDE, PPSSPP, RA_CONFIG, RETROARCH, STORAGE, nova_bench, original_of
+from reap.settings.step import SettingsStep
+from tests.apkbuild import make_apk
+from tests.fakenet import FakeWeb
+from tests.fakes import FakeAdb, InstallingDevice, device_props
+from tests.test_doctor import NET
+from tests.test_settings_raw import line_for, raw, secrets
+from tests.test_settings_step import (
+    CFG, CFG_PATH, ES_SETTINGS, ESDE, MANAGE, PPSSPP, RA_CONFIG, RETROARCH, SNES, STORAGE, TREE, melonds_bench, nova_bench, original_of,
+)
 
-THEIRS = "zqTHEIRSzq"
+MARK, THEIRS = "zqMARKEDzq", "zqTHEIRSzq"
+PASSWORD = "cheevos_password"
+
+
+def cheevos(**keys):
+    return SNES + raw("retroarch", "retroarch.cfg", keys)
+
+
+def test_what_plan_says_of_the_apps_own_value(tmp_path):
+    secrets(tmp_path, mine=MARK)
+    b = nova_bench(tmp_path, config=cheevos(cheevos_password="secret:mine"))
+    for line, left in ((b"", "(absent)"), (b'cheevos_password = ""\n', "(empty)"), (f'cheevos_password = "{THEIRS}"\n'.encode(), "(another)")):
+        b.dev.remote_files[CFG_PATH] = CFG + line
+        plan = b.step.plan(b.run, b.earlier)
+        assert line_for(plan, PASSWORD).endswith(f"{left} -> (secret)   (apps.retroarch.raw)")
+        assert MARK not in repr(plan.data.apps[0].files[0].old) and THEIRS not in repr(plan)  # nothing of theirs is carried on
+    b.dev.remote_files[CFG_PATH] = CFG + f'cheevos_password = "{MARK}"\n'.encode()
+    assert not any(PASSWORD in line for line in b.step.plan(b.run, b.earlier).lines)
+
+
+def test_none_leaves_what_the_app_has_and_a_higher_tier_may_say_it(tmp_path):
+    profile = 'profiles: [{name: mine, match: {serial: NOVA0001}, apps: {retroarch: {raw: {retroarch.cfg: {cheevos_password: none}}}}}]\n'
+    b = nova_bench(tmp_path, config=cheevos(cheevos_password="secret:never_asked_for") + profile)
+    plan = b.step.plan(b.run, b.earlier)
+    assert not any(PASSWORD in line for line in plan.lines) and plan.problems == []
+
+
+def test_a_secret_that_cant_be_had_is_a_problem_and_the_other_keys_are_written(tmp_path):
+    secrets(tmp_path, quoted=f'{MARK}"x', lines=f"{MARK}\nx")
+    keys = {PASSWORD: "secret:gone", "cheevos_token": "secret:quoted", "webdav_password": "secret:lines", "quit_press_twice": False}
+    b = nova_bench(tmp_path, config=cheevos(**keys))
+    plan = b.step.plan(b.run, b.earlier)
+    where = "retroarch: apps.retroarch.raw.retroarch.cfg"
+    assert plan.failed and plan.problems == [
+        f"{where}.cheevos_password: secrets.yaml has no gone",
+        f"{where}.cheevos_token: a value in this file can't hold a double quote",
+        f"{where}.webdav_password: a value on a line format can't hold a line break",
+    ]
+    outcomes = b.step.apply(b.run, plan, b.earlier)
+    assert [Outcome(False, problem) for problem in plan.problems] == [each for each in outcomes if not each.ok]
+    written = b.dev.remote_files[CFG_PATH]
+    assert b'quit_press_twice = "false"\n' in written and b"cheevos_password" not in written and MARK.encode() not in written
 
 
 def test_the_original_is_kept_without_its_secrets_and_the_file_itself_keeps_them(tmp_path):
@@ -126,3 +185,142 @@ def test_a_leftover_the_device_wont_remove_fails_and_the_rest_goes_on_unless_the
         c.dev.on(command, gone)
     lost = c.step.apply(c.run, plan, c.earlier)
     assert [each.ok for each in lost] == [False, False] and lost[1].message == f"retroarch: {NOT_ATTEMPTED}"
+
+
+def test_one_look_up_serves_every_device_and_both_halves_of_an_apply(tmp_path):
+    count = tmp_path / "asked"
+    asks = f"open({str(count)!r}, 'a').write('x'); print('v')"
+    command = f"command:{shlex.quote(sys.executable)} -c {shlex.quote(asks)}"
+    step = SettingsStep()
+    for name in ("one", "two"):
+        b = nova_bench(tmp_path / name, config=cheevos(cheevos_password=command))
+        step.apply(b.run, step.plan(b.run, b.earlier), b.earlier)
+        assert b'cheevos_password = "v"\n' in b.dev.remote_files[CFG_PATH]
+    assert count.read_text() == "x"
+
+
+def test_a_private_key_reap_can_only_note_asks_for_no_secret(tmp_path):
+    keys = {"ra_token": "secret:gone", "firmware_settings_nickname": "secret:gone"}
+    config = "apps: {melonds: {install: true, raw: {me.magnum.melonds_preferences.xml: %s}}}\n" % json.dumps(keys)
+    b = melonds_bench(tmp_path, config)
+    [problem] = b.step.plan(b.run, b.earlier).problems
+    assert "firmware_settings_nickname: there is no secrets.yaml" in problem
+
+
+def test_an_app_that_isnt_on_the_device_looks_nothing_up(tmp_path):
+    config = SNES + raw("esde", "es_settings.xml", {"ScraperPasswordScreenScraper": "secret:gone"})
+    b = nova_bench(tmp_path, config=config)
+    assert b.step.plan(b.run, b.earlier).problems == []
+
+
+# --- the whole command line: nothing it prints, writes or sends holds a secret -----------------------------------------------------------
+
+
+ES = f'''<?xml version="1.0"?>
+<string name="ScraperUsernameScreenScraper" value="{THEIRS}" />
+<string name="ScraperPasswordScreenScraper" value="{THEIRS}" />
+<string name="ScraperRegion" value="eu" />
+'''
+KEYS = {"ScraperUsernameScreenScraper": "secret:name", "ScraperPasswordScreenScraper": "env:REAP_TEST_PASSWORD", "ScraperRegion": "us"}
+
+
+class Handheld(InstallingDevice):
+    """ES-DE set up on a made-up handheld, with an account typed in it."""
+
+    def __init__(self):
+        super().__init__(props=device_props(**{"ro.serialno": "HAND0001"}))
+        self.on("dumpsys activity permissions", lambda command: "  * UID 10001 holds:\n" + "".join(
+            f"    UriPermission{{1a {TREE}primary%3A{folder} [user 0]}}\n" for folder in ("ES-DE", "ROMs")))
+        self.remote_files.update({ES_SETTINGS: ES.encode(), f"{STORAGE}/ROMs/.nomedia": b""})
+
+
+def workspace(folder, keys, **named):
+    (folder / "extra-apks").mkdir(parents=True)
+    (folder / "extra-apks" / "esde.apk").write_bytes(make_apk(ESDE, 1, target_sdk=34, permissions=((MANAGE, None),)))
+    (folder / "config.yaml").write_text("apps: {obtainium: {install: false}, esde: {raw: {es_settings.xml: %s}}}\n" % json.dumps(keys), encoding="utf-8")
+    secrets(folder, **named)
+    return folder
+
+
+def reap(folder, dev, *args):
+    """A command's exit code and all it printed, tracebacks of a crash included."""
+    web = FakeWeb({
+        **NET,
+        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v1", "assets": [{"name": "obtainium-emulation-pack-v1.json", "browser_download_url": "https://dl.example/p.json"}]}),
+        "https://dl.example/p.json": json.dumps({"apps": [], "settings": {}}),
+    })
+    out = io.StringIO()
+    code = cli.main(["--workspace", str(folder), *args], adb=FakeAdb([dev]), http=web, out=out, err=out)
+    return code, out.getvalue()
+
+
+def leaks(folder, dev, *printed):
+    """Where either secret shows, of everything printed, every file reap wrote on the computer and every command the device was sent."""
+    seen = {f"printed {number}": text.encode() for number, text in enumerate(printed)}
+    seen |= {str(path): path.read_bytes() for path in (folder / "var").rglob("*") if path.is_file()}
+    seen |= {f"command {command}": command.encode() for command in dev.commands} | {f"pushed {path}": path.encode() for path in dev.pushed}
+    return [where for where, data in seen.items() if MARK.encode() in data or THEIRS.encode() in data]
+
+
+def test_a_secret_shows_nowhere_on_its_way_to_the_app(tmp_path, monkeypatch):
+    folder, dev = workspace(tmp_path / "ws", KEYS, name=MARK), Handheld()
+    monkeypatch.setenv("REAP_TEST_PASSWORD", f"{MARK}<&>")
+    assert reap(folder, dev, "apply", "--yes")[0] == 0  # installs ES-DE and sets it up in one go: its files are there
+    dev.remote_files[ES_SETTINGS] = ES.encode()  # an account typed in on the device since
+    shown = reap(folder, dev, "config", "show")
+    planned_, asked = reap(folder, dev, "plan"), reap(folder, dev, "by-hand")
+    applied, again = reap(folder, dev, "apply", "--yes"), reap(folder, dev, "plan")
+    doctor = reap(folder, dev, "doctor")
+    assert "secret:name" in shown[1] and "env:REAP_TEST_PASSWORD" in shown[1]
+    for name in ("Username", "Password"):
+        assert f"Scraper{name}ScreenScraper   (another) -> (secret)   (apps.esde.raw)" in planned_[1]
+    assert applied[0] == 0 and "esde: wrote 3 keys in es_settings.xml" in applied[1] and again[0] == 0
+    written = dev.remote_files[ES_SETTINGS].decode()
+    assert f'ScreenScraper" value="{MARK}&lt;&amp;&gt;"' in written and THEIRS not in written
+    assert "ok    secrets: 2 named in your config; 1 in" in doctor[1]
+    assert (folder / "var/devices/HAND0001/originals" / ESDE / ES_SETTINGS.lstrip("/")).is_file()
+    assert leaks(folder, dev, *(each[1] for each in (shown, planned_, asked, applied, again, doctor))) == []
+    assert not [path for path in dev.remote_files if path.endswith(".reap-tmp")] and not list((folder / "var/tmp").iterdir())
+
+
+def breaking(monkeypatch, dev, folder, what):
+    """One thing gone wrong, each at a point where a secret is at hand."""
+    def fails(command):
+        raise DeviceError(f"{command.split()[0]}: no")
+
+    if what == "cp":
+        dev.on("cp ", fails)
+    elif what == "rm":
+        dev.on("rm -f ", fails)
+    elif what == "push":
+        monkeypatch.setattr(dev, "push", lambda local, remote: fails("push"))
+    elif what == "a file changed by something else":
+        dev.on("cp ", lambda command: dev.remote_files.update({ES_SETTINGS: ES.encode()}) or "")
+    elif what == "a line reap can't follow":
+        dev.remote_files[ES_SETTINGS] = ES.replace('ScreenScraper" value="', 'ScreenScraper" worth="').encode()
+    elif what == "config.yaml":
+        (folder / "config.yaml").write_text(f"apps: {{esde: {{raw: {{es_settings.xml: {{ScraperPasswordScreenScraper: *{MARK}}}}}}}}}\n", encoding="utf-8")
+    elif what == "a value in config.yaml":
+        workspace(folder / "x", {**KEYS, "ScraperPasswordScreenScraper": MARK})
+        (folder / "x" / "config.yaml").replace(folder / "config.yaml")
+    elif what == "secrets.yaml":
+        (folder / "secrets.yaml").write_text(f"name: {MARK}: x\n", encoding="utf-8")
+    elif what == "a line break":
+        secrets(folder, name=f"{MARK}\n{MARK}")
+    elif what == "git":
+        subprocess.run(["git", "init", "-q", str(folder)], check=True)
+
+
+@pytest.mark.parametrize("what", [
+    "cp", "rm", "push", "a file changed by something else", "a line reap can't follow", "config.yaml", "a value in config.yaml", "secrets.yaml",
+    "a line break", "git",
+])
+def test_a_secret_shows_nowhere_when_something_goes_wrong(tmp_path, monkeypatch, what):
+    folder, dev = workspace(tmp_path / "ws", KEYS, name=MARK), Handheld()
+    monkeypatch.setenv("REAP_TEST_PASSWORD", MARK)
+    reap(folder, dev, "apply", "--yes")
+    dev.remote_files[ES_SETTINGS] = ES.encode()
+    breaking(monkeypatch, dev, folder, what)
+    said = [reap(folder, dev, *args) for args in (["plan"], ["apply", "--yes"], ["by-hand"], ["config", "show"], ["doctor"])]
+    assert said[1][0] == 1  # the apply failed, so the case is the one it means to be
+    assert leaks(folder, dev, *(text for _code, text in said)) == []
diff --git a/tests/test_settings_step.py b/tests/test_settings_step.py
index ff9cb4d..78b55d8 100644
--- a/tests/test_settings_step.py
+++ b/tests/test_settings_step.py
@@ -1290,7 +1290,7 @@ def test_a_secret_key_prints_as_secret(tmp_path):
     b = fakeapp_bench(tmp_path, secret=True)
     plan = b.step.plan(b.run, b.earlier)
     [layout] = [l for l in set_lines(plan) if key_of(l) == "Input/Layout"]
-    assert layout.endswith(" (secret) -> (secret)") and "'1'" not in layout and "'0'" not in layout
+    assert layout.endswith(" (another) -> (secret)") and "'1'" not in layout and "'0'" not in layout
     assert any(key_of(l) == "Hotkeys/Menu" and l.endswith("'0' -> '99'") for l in set_lines(plan))  # not secret
 
 
diff --git a/tests/test_validate.py b/tests/test_validate.py
index b57f973..816aaa7 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -205,6 +205,11 @@ def test_a_yaml_error_gives_the_place_and_never_the_line(tmp_path, line, place):
     assert "config.yaml: not valid YAML: " in message and message.endswith(place) and "hunter2" not in message
 
 
+def test_a_secret_in_a_profile_is_refused_as_at_the_top():
+    message = problems({"profiles": [{"name": "a", "match": {"model": "X"}, "apps": {"esde": {"raw": {"es_settings.xml": {"UIMode_passkey": "hunter2"}}}}}]})
+    assert "es_settings.xml.UIMode_passkey: this key is a secret" in message and "hunter2" not in message
+
+
 def test_a_config_that_cannot_be_read_is_a_config_error(tmp_path):
     (tmp_path / "config.yaml").mkdir()
     with pytest.raises(ConfigError, match="can't read"):
@@ -377,12 +382,12 @@ def test_a_raw_string_with_a_line_break_is_refused_on_a_line_format():
     ("watermelonds", "controller_config.json", {"PAUSE": "15-,0-"},
      "PAUSE: reap can't write this file, and the app's screens show no such value; set"
      " apps.watermelonds.settings.controls.layout or apps.watermelonds.settings.hotkeys"),
-    ("ppsspp", "ppsspp.ini", {"SystemParam": {"NickName": " x"}},
-     "SystemParam.NickName: a value in an INI file can't start or end with a space"),
+    ("ppsspp", "ppsspp.ini", {"General": {"RemoteISOSubdir": " x"}},
+     "General.RemoteISOSubdir: a value in an INI file can't start or end with a space"),
     ("retroarch", "retroarch.cfg", {"netplay_nickname": 'a"b'},
      "netplay_nickname: a value in this file can't hold a double quote"),
     ("retroarch", "retroarch.cfg", {"input_player1_l2_axis": 6}, "input_player1_l2_axis: expected an axis and its way as text"),
-    ("retroarch", "retroarch.cfg", {"cheevos_password": 1234}, "cheevos_password: expected text; YAML changes"),
+    ("retroarch", "retroarch.cfg", {"cheevos_password": 1234}, "cheevos_password: this key is a secret, so its value can't be in this file"),
     ("retroarch", "retroarch.cfg", {"netplay_nickname": True}, "netplay_nickname: expected text; YAML changes"),
     ("flycast", "pad_map", {"btn_z": "109,109"}, "btn_z: expected an input, such as 109 or 18+, or different ones joined by commas"),
     ("flycast", "pad_map", {"btn_z": "start"}, "btn_z: expected an input, such as 109 or 18+, or different ones joined by commas"),
~~~~

## Afterwards

- A fresh review that tries to make a secret show in output, a log, a process list, a record or a file left behind.
- `reap plan`, `apply`, `config show` and `doctor` on the simulated handheld with each form.
- `tasks/backlog.md`: lines 196 (this piece), 280 (the mask) and 1012 (the YAML error) go, 78 loses `netplay_nickname`, 618 keeps only the
  refused `rm`; the leftovers come.

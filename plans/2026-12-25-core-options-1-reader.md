# Core Options, Piece 1, the Reader for 21 Cores: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. Each implementer commits its own task on this branch.

**Goal:** `reap-scan cores` reads the options of 21 RetroArch cores from their source into `options` in
`data/cores/<core>.scan.json`, reports how a newer source differs, and reproduces what is stored on a second run.

**Architecture:** One reader, `reap.scan.coreoptions`, reads the list a core sends RetroArch as the core's Android arm64
build compiles it. Each core's `Spec` gains `options`, an `Options`: the file, the headers it takes text from, what the
build defines, each held to lines of its build files, and how the core fills a list as it runs. `StoredCore.options`
holds a `CoreOption` per option.

**Tech Stack:** Python ≥ 3.11, pytest, `git` 2.45+ (maintainers only).

**Spec:** `plans/2026-12-25-core-options-design.md`, approved 2026-12-25, section 2 and piece 1 of "The pieces". Its review is
`tasks/2026-12-25-core-options-design-review.md`.

**Not in this plan:** the check against the built core (piece 2), anything a user can set or see (pieces 3 to 6), and FinalBurn
Neo, MAME 2003-Plus and NeoCD (piece 7): their `Spec`s get no `options`, their stored `options` stays `null`, and the scan
says they aren't read. `src/reap/settings/` isn't touched, nor `src/reap/config/` but for one docstring that would go stale.

**Status:** run 2026-12-25, all eight tasks; the record is `tasks/2026-12-25-core-options-reader.md`. The blocks below are what
Tasks 1 to 7 built. The independent review's fixes came after them and changed `coreoptions.py`, `corespecs.py`, `cores.py`,
their tests and a sentence of `scanning.md`, so for the code read the branch. `.venv/bin/python` was Python 3.14 in the
worktree this ran in; the counts below are from true 3.13 and 3.11.

**Before the run:** the code below was run in a scratch copy at `7712b03`: all 21 cores read, the suite passes on 3.13 and
3.11, and each core's list was compiled with clang under the same flags and printed. All 687 options' labels came out the same
as the reader's, and so did the choices and defaults of all but the 41 the core fills as it runs.

**Pre-flight, 2026-12-25,** by a fresh agent on a copy of its own: no wrong value and no wrong build judgement today; eight
Important findings and eleven Minor. The Important ones are fixed below: build lines that a plausible edit slipped past, one
of them the wrong line (the N64 core's C flags); a source file that sets a flag itself; a table row dropped with no stop; three
C shapes read wrong with no stop (a `//` comment that ends in a backslash, `#elifdef`, a C++ constant the build doesn't compile);
two doc lines; and the missing last task. 26 plausible upstream edits, those the pre-flight slipped past among them, were then
replayed on the real sources, and each stops the scan. Of the Minor ones, M9 stays as decided (the refusal's words) and M10 stays
(shapes C takes that stop the scan loudly); the rest are fixed.

## How it works

```
 Spec.options (corespecs.py)                       a core's source at its branch's head
   file, headers, flags, filled, passed                │
        │                                              ▼
        │     every C and C++ file ──► does another file send options,      no: go on; yes: stop, naming it
        │                              or set a name `flags` settles?
        ▼                                              ▼
   read_options ──► build files hold what `flags` says of them             a tie that broke: stop
        │           the newest list type the file sends, one list of it    none, or two: stop
        │           its compiled lines ─► C's tokens ─► names as their text ─► rows
        ▼
   OptionsReading {options, where, first_choice} ──► compare (cores.py) ──► the report
                                                └──► StoredCore.options ──► data/cores/<core>.scan.json
```

What `accept` writes for an option, one per line, sorted by key:

```json
"handy_rot": {"label": "Display Rotation", "default": "Auto", "values": [["Auto", "Auto"], ["None", "Disabled"], …]},
"vice_cartridge": {"label": "Media > Cartridge", "default": "none", "values": [["none", "disabled"]], "open": true}
```

## Decided here, each small

- **`always`, on an `Open`:** VICE's `vice_cartridge` declares no choice and no default, and the core always adds `none`
  before it looks for files. The `Options` names that choice, tied to the line that adds it, so the stored default is
  the one RetroArch starts at.
- **The list's type has to be the newest the file sends.** Else a core that moved its v2 list to another file and left its v1
  one behind would be read from the wrong list with no stop.
- **A list's own surroundings are asked too:** a list in a `#if` the build doesn't take isn't the one it sends.
- **The a5200 core's `Frame` is fixed.** Its source moved at `5ebcb90`: the line that hands the frame over now names `dst`,
  which is the core's buffer or the frontend's. The width, the height and the aspect are the same macros. Without this the
  core can't be accepted, so its options couldn't be stored.
- **The user-facing refusal of `cores.<core>.options` keeps its words,** which say the stored facts hold none. That is no
  longer so for 21 cores, but nothing a user sees changes in this piece; piece 3 replaces the message.

## Global Constraints

- Docs change before code. `docs/` holds current facts only: no history, no dates of change, no "superseded".
- No stored file's `format` number changes. No golden, snapshot or expected-output test.
- Nothing a user of `reap plan` sees changes.
- A reader never guesses: what it can't read is a `ScanError` naming the file and line.
- `src/reap/scan/apps/cpp.py` is shared with another thread: `find`, `method`, `enum`, `if_holds`, `without_comments`,
  `directive` and `compiled_lines` keep their signature and behaviour, but that `directive`, and so `compiled_lines`, stops on
  C23's `#elifdef` and `#elifndef`, which it passed as text (`tasks/backlog.md` left this to the reader's next change).
- Nothing personal in `tasks/` or `plans/`. No device.
- Git: `git add` the named files and `git commit -m "<subject>"` on this branch only. A subject line only: no body, no trailers.
  Never push, merge, rebase, reset or stash.
- Tests: the whole suite before each commit, on 3.13. Split it by test over shards so it takes about 10 s:
  `SHARD=0/6 PYTHONPATH=src:<folder with shard.py> .venv/bin/python -m pytest -q -p no:cacheprovider -p shard`, six at once.

## Review Focus

1. A `#define` the build reaches through a file no `Options` names: a stop, whether the name is settled by nothing
   (Task 4, `test_only_the_lists_own_conditions_are_asked`) or by the build files alone (`test_a_source_file_that_sets_a_name…`).
2. A choices macro that no longer resolves: a stop, never an empty list (Task 4, the row cases).
3. A core that moves its options to a new file and leaves the old one unsent: a stop (Task 4,
   `test_an_options_file_that_sends_nothing…`, `test_another_file_that_sends_options…`).
4. A build file that gains or loses a flag: a stop naming the line (Task 4, `test_a_flag_whose_build_line…`).
5. Options that can't be read while the name or a frame changed: both are reported, and `accept` stores nothing (Task 6).

---

### Task 1: The docs

**Files:** Modify `docs/spec.md`, `docs/topics/scanning.md`, `docs/topics/configuration.md`, `docs/topics/settings.md`,
`docs/architecture.md`

**Interfaces:** Produces the anchor `docs/topics/scanning.md#a-cores-options`, which Task 4's module names.

- [ ] **Step 1: Apply the changes**

**`docs/spec.md`**

````diff
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -30,5 +30,6 @@
     --move-files`.
 - **Not built yet:**
-  - core options: `cores.<core>.options` is refused until each core's options are read from its source;
+  - core options: reap knows the options of 21 of its 24 cores (feature 13) and writes none yet, so
+    `cores.<core>.options` is refused;
   - the import and automation routes;
   - writing a folder into a key that holds a list of them;
@@ -293,7 +294,9 @@
   - `reap-scan models` probes a model's controller: what each button sends, in each arrangement the
     model offers. It also reads the model's screens: each one's size as held, its panel and its refresh rates.
-  - `reap-scan cores` reads two facts of each RetroArch core from its source, at the head of the branch the libretro
-    buildbot builds it from: its `library_name`, which RetroArch names the core's own folder and files after, and the
-    size and shape it draws each system at. PPSSPP's, Dolphin's, Flycast's, hakuX's and ARMSX2's scanners read their
+  - `reap-scan cores` reads three facts of each RetroArch core from its source, at the head of the branch the libretro
+    buildbot builds it from: its `library_name`, which RetroArch names the core's own folder and files after, the
+    size and shape it draws each system at, and the core's own options, each with its choices and its default, as the
+    core's Android build has them. FinalBurn Neo, MAME 2003-Plus and NeoCD build their list of options as they run,
+    so theirs aren't read. PPSSPP's, Dolphin's, Flycast's, hakuX's and ARMSX2's scanners read their
     app's own size.
   - `reap-scan folders import` stores each system's folder under `folders.roms`, from a library layout
@@ -313,4 +316,6 @@
     one would put the core's file where RetroArch never looks, and no `plan` would show it;
   - the size a core draws at is often not the console's, so what scales it needs the core's own;
+  - a core's options file on a device holds one value for each option and says nothing of the other choices, so the
+    choices come from the source;
   - a preset or a parameter a RetroArch release renames is caught by a maintainer's scan, before a config that names
     it reaches a device.
````

**`docs/topics/scanning.md`**

````diff
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -10,6 +10,6 @@
   every key in the files the scanner parses ([Keeping up with releases](#keeping-up-with-releases)
   says what else a scanner promises).
-- **`reap-scan cores`:** reads each RetroArch core's `library_name`, and the frame it draws each system at, from its
-  source ([Cores](#cores)).
+- **`reap-scan cores`:** reads each RetroArch core's `library_name`, the frame it draws each system at and its own
+  options, from its source ([Cores](#cores)).
 - **`reap-scan models`:** probes a model's controller and reads its screens, on a device you hold.
 - **`reap-scan folders`:** imports each system's folder under the ROM folder from a library layout ([The folder
@@ -244,6 +244,6 @@
   ([writing.md](writing.md#retroarchs-shader-presets));
 - `keys_from`, which says where its keys are listed: `own` (they're listed with `file` set to this place),
-  `cores` (the options in the cores' stored facts, for RetroArch's core options files; they hold none yet,
-  [Cores](#cores)), `shaders` (the parameters of the shaders a preset loads, for RetroArch's shader presets, in the
+  `cores` (the options in the cores' stored facts, for RetroArch's core options files,
+  [A core's options](#a-cores-options)), `shaders` (the parameters of the shaders a preset loads, for RetroArch's shader presets, in the
   app's shader facts, [The shader pack](#the-shader-pack)), or the name of the file place whose keys it takes;
 - `takes`, where `keys_from` isn't `own`: which of those keys it takes, `all`, or, only for a `game` place,
@@ -529,5 +529,8 @@
     "nintendo_snes": {"size": [256, 224], "aspect": 1.333}
   },
-  "options": null
+  "options": {
+    "snes9x_aspect": {"label": "Preferred Aspect Ratio", "default": "4:3", "values": [["4:3", null], …]},
+    …
+  }
 }
 ```
@@ -540,5 +543,5 @@
 | `library_name` | the name the core sets in `retro_get_system_info`. RetroArch names the core's config, remap and options folders after it, so it's in the path of every per-core place of RetroArch's ([Places](#places)) |
 | `native` | for each of reap's systems the core may run, by default or by one of ES-DE's commands, the frame it draws ([Native sizes](#native-sizes)), or `null` where each game has its own size (the arcade systems, the Neo Geo, the Saturn). A system with no entry wasn't read |
-| `options` | `null`: the scanner doesn't read a core's options yet |
+| `options` | the core's own options, by key, one per line ([A core's options](#a-cores-options)); `null` for a core whose options aren't read |
 
 It's generated only, as a stored scan is: a file that isn't in the form `accept` writes is refused.
@@ -571,7 +574,10 @@
 **The report:** `reap-scan cores scan` reports each core against its stored facts' commit. A different
 `library_name` or frame is Changed, with the files and lines it was read at, a system only one side has is New or Gone,
-and none is ever Broken: reap goes by the stored facts until the new ones are accepted. A line a number rests on that
-matches nothing or two places is a scanner problem. Where a frame can't be read, the report still compares the name, and
-says nothing of the frames. With no stored facts, it gives the name `accept` would store, and with how many systems.
+and so is an option. An option whose label, default, choices or `open` differ is Changed, with its file and line. None is
+ever Broken: reap goes by the stored facts until the new ones are accepted. A line a number rests on that
+matches nothing or two places is a scanner problem. Where the frames or the options can't be read, the report still
+compares the rest, and says nothing of those. With no stored facts, it gives the name `accept` would store, and with how
+many systems and options. Two lines may follow that report no change: which options are declared with a default RetroArch
+can't use, and that a core's options aren't read.
 There's no `--reviewed`: a branch's head isn't a release. `accept` stores the facts at the branch's head, and replaces a
 stored file it can't read, saying so.
@@ -623,4 +629,58 @@
 for it to run, not only for those it runs by default. A test holds the `Spec`s to ES-DE's stored scan: one that lists a
 new pair needs a new `Frame`.
+
+### A core's options
+
+A core declares its own options in its source, as one C list, and hands the list to RetroArch when it loads. RetroArch's
+menu shows them, and RetroArch keeps their values in its options files ([Places](#places)). reap stores the ones the
+core's Android arm64 build has:
+
+| field | holds |
+|---|---|
+| `label` | the option's plain name in RetroArch's menu, not the shorter one shown under a category |
+| `default` | the choice RetroArch starts at: the declared default where it's one of the choices, else the first choice, as RetroArch does |
+| `values` | the choices in the core's order, each with the menu's word for it, or `null` where the core gives none |
+| `open` | `true` where the core makes its choices when it runs, so `values` isn't the whole of them and may be empty; left out otherwise |
+
+One reader, `reap.scan.coreoptions`, serves 21 cores, each by the `Options` in its `Spec`. FinalBurn Neo, MAME 2003-Plus
+and NeoCD build their list as they run, from one struct or one call per option, which this reader doesn't follow: their
+`options` is `null`, and the scan says so. For each of the 21 it reads:
+
+- **The list RetroArch takes, chosen by its C type, never its name:** the v2 one (`retro_core_option_v2_definition`)
+  where the file has one, else the v1 one, else the `retro_variable` one. The file has to send that type to RetroArch, and
+  hold one list of it that the build compiles.
+- **The lines the build compiles.** A `#if` may cut a row, one choice, a default or the middle of a text. Only the
+  conditions around and inside the list, and around the definitions it uses, are asked.
+- **Names as the text they stand for:** a `#define` of a text or of a whole list, in the file or in a header the `Options`
+  names; a C++ text constant; a value the build passes with `-D`.
+
+**What the build defines.** Each name a condition asks for is settled one of four ways, and one that none settles is a
+scanner problem:
+
+- a `#define` in the file, or in a header the `Options` names, in effect at that line (Genesis Plus GX's `HAVE_EQ`, Beetle
+  VB's `VB_VR_ENABLED`);
+- `Set`: this core's build defines it, with the lines of the build files that do;
+- `Unset`: it doesn't, with the build files that must not hold the name. Another platform's name (`PSP`, `__APPLE__`) goes
+  this way too. Where a makefile sets the name for another build, `Unset` also names the lines that show it;
+- `ANDROID` and `__ANDROID__`, which every Android build has. They are typed, and held to no line.
+
+A person judges what a build defines, and code holds each judgement to its lines: one that matches nothing or two places is a
+scanner problem, and so is a name in a file that must not hold it. Where a makefile's variable decides, the line named is the
+last that sets it, so a later one that sets it again shows.
+
+**Choices made when the core runs** are named in the `Options` too, each with the lines that make them. A `Table` is an array
+in the source the core copies them from (mGBA's palettes), and the reader reads them there. An `Open` list comes from what
+the source can't say: files on the device (VICE's cartridges), players on the network (Virtual Jaguar's), or a table the
+core filters in code (VICE's 39 `vice_mapper_…` options). Any other option with fewer than two choices is a scanner problem.
+
+**No other file may send options.** A core sends its list by one of five named calls (`RETRO_ENVIRONMENT_SET_VARIABLES`,
+`RETRO_ENVIRONMENT_SET_CORE_OPTIONS`, and that with `_INTL`, `_V2` and `_V2_INTL`). The scan looks for them in every C and
+C++ file of the core's tree, comments, quoted texts and `libretro.h`'s own definitions aside. A file that makes one, and is
+neither the file read nor listed in `passed` with why, is a scanner problem naming it. So is one that defines or undefines a
+name `Set` or `Unset` settles. This fetches each tree's C files once, about 50 MB for the 21 cores; a later scan fetches what
+changed.
+
+What isn't caught: a core that starts to change a list of choices as it runs, in a way none of the lines above shows. Nor
+does anything here look at a built core, so a wrong judgement about a build that its lines still agree with stands.
 
 ### Apps with no public source
@@ -1150,6 +1210,6 @@
 The report has these sections:
 
-- **Scanner problem:** fix the scanner. There's no comparison until it's fixed, but for a core's name: where only a frame
-  can't be read, the name is still compared.
+- **Scanner problem:** fix the scanner. There's no comparison until it's fixed, but for a core's: where only its frames or
+  its options can't be read, the rest is still compared.
 - **Broken:** a key a mapping uses has gone, or, with no stored scan yet, isn't in the scan; or one a by-hand route names
   has lost its label, its `menu_path` or its values. Give that
@@ -1159,5 +1219,5 @@
 
 An app with no stored scan yet isn't listed key by key: unless something is Broken, the report gives the
-number of keys, places and systems that `accept` would store.
+number of keys, places, systems and, for a core, options that `accept` would store.
 
 `reap-scan` exits 1 when anything is Broken, a scanner problem is open, a fetch fails, or a reviewed scan
````

**`docs/topics/configuration.md`**

````diff
--- a/docs/topics/configuration.md
+++ b/docs/topics/configuration.md
@@ -198,7 +198,7 @@
 - **An app's own keys:** `apps.<app>.raw` is checked against that app's stored scan
   ([scanning.md](scanning.md#the-two-files-for-each-app)), with the closest key suggested. An app with no
-  stored scan takes no raw keys. `cores.<core>.options` is refused: a core's stored facts hold no options
-  until the core options plan reads them from its source ([scanning.md](scanning.md#cores)), and the error
-  says `core options aren't read yet (the core's stored facts hold none), so cores take no options yet`.
+  stored scan takes no raw keys. `cores.<core>.options` is refused, whatever it holds: reap has most cores' options in
+  their stored facts ([scanning.md](scanning.md#a-cores-options)), but checks no config against them and writes none.
+  The error is `core options aren't read yet (the core's stored facts hold none), so cores take no options yet`.
   - A raw key names a file with its own keys and no per-core, per-folder, per-game or per-system scope, and
     nests the key path under it: `raw: {ppsspp.ini: {General: {FirstRun: false}}}`.
````

**`docs/topics/settings.md`**

````diff
--- a/docs/topics/settings.md
+++ b/docs/topics/settings.md
@@ -387,5 +387,5 @@
 
 - **Checked against the stored scan:** reap validates a raw key against every key that app has, and a
-  core's options against every option that core has, once its stored facts hold them. An unknown key is an
+  core's options against every option that core has, once core options are built. An unknown key is an
   error, with the closest known key suggested, as for every other key
   ([configuration.md](configuration.md#validation)). A value is checked against the key's type, and against
````

**`docs/architecture.md`**

````diff
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -72,5 +72,5 @@
 | `appdata/folders.py` | the folder table, `data/folders.json` (`Folders`; `dump_folders`, `save_folders`, and `load_folders`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#the-folder-table) |
 | `appdata/native.py` | a native size, a core's for one system or an app's: `Native`, `native_json`, `native_from` | [scanning.md](topics/scanning.md#native-sizes) |
-| `appdata/cores.py` | the cores' facts, `data/cores/` (`StoredCore`, `CoreSource`; `dump_core`, `save_core`, and `load_core`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#cores) |
+| `appdata/cores.py` | the cores' facts, `data/cores/` (`StoredCore`, `CoreSource`, and `CoreOption`, one of a core's own options; `dump_core`, `save_core`, and `load_core`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#cores) |
 | `appdata/shaders.py` | an app's shader facts, `data/shaders/<app>.json`: their closed schema (`ShaderFacts`, with `ShaderBuild`, `ShaderPreset`, `ShaderPass`, `ShaderTexture`, `ShaderValues`, `ShaderFile`, `ShaderParameter`; `declared`, a pass file's parameters through the files it reads), writing them deterministically (`dump_shaders`, `save_shaders`) and `load_shaders`, refusing a file edited by hand; `resolve_preset`, a preset as RetroArch loads it by itself (a `ResolvedPreset`: the root's passes and textures, each declared parameter and its value), or why reap can't use it (`UnusablePreset`; `OddPreset` for a chain RetroArch refuses in a way no preset of the pack shows); `shader_path`, a path written in one of the pack's files; `float32`, a number as RetroArch holds it, and `number`, a value's text as RetroArch reads one | [scanning.md](topics/scanning.md#the-shader-pack) |
 | `appdata/presets.py` | a shader preset file by what RetroArch would load from it: `parse_lines`, a preset's lines by the rules of RetroArch's parser, which `reap-scan shaders` reads the pack with too; `Loaded` (its passes, each line read, a missing one as RetroArch's default, its textures, and every declared parameter's value), from a look's presets with its numbers laid over (`loaded_look`; `loaded_pack` for one preset) or from a file's text on a device (`loaded_text`; `Unfollowed`, with why, for one reap can't follow); `look_text`, the file reap writes for a look: a `#reference` for one preset (`preset_text`), every pass listed for several; `chain_problems`, what RetroArch would refuse or drop of a look's presets loaded as one chain; `differences`, the numbers two differ in; `number_line` and `number_text`, a number as RetroArch writes it and as a message shows it | [writing.md](topics/writing.md#retroarchs-shader-presets) |
@@ -87,5 +87,5 @@
 | `data/settings.json` | the settings list: each setting's value type and allowed values | [settings.md](topics/settings.md#how-a-setting-is-defined) |
 | `data/apps/<app>.scan.json`, `data/apps/<app>.yaml` | each app's stored scan (generated by `reap-scan apps accept`) and its mapping | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
-| `data/cores/<core>.scan.json` | each core's stored facts: its `library_name` and the frame it draws each system at, with the branch and commit they were read at (generated by `reap-scan cores accept`) | [scanning.md](topics/scanning.md#cores) |
+| `data/cores/<core>.scan.json` | each core's stored facts: its `library_name`, the frame it draws each system at and its own options, with the branch and commit they were read at (generated by `reap-scan cores accept`) | [scanning.md](topics/scanning.md#cores) |
 | `data/folders.json` | the folder table: each system's folder under the ROM folder (generated by `reap-scan folders import`) | [scanning.md](topics/scanning.md#the-folder-table) |
 | `data/shaders/<app>.json` | an app's shader facts: every preset of the shader pack in its APK, the values files they reference and each pass file's parameters, with the build they were read from (generated by `reap-scan shaders accept`; RetroArch's only) | [scanning.md](topics/scanning.md#the-shader-pack) |
@@ -100,8 +100,9 @@
 | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, and a branch's head (`branch`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin`, `flycastoptions` and `retroarch` use, `if_holds`, whether a `#if` holds by C's rules, which `retroarch` uses, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, `armsx2`, `dolphin` and `flycast` the sweep alone, and `armsx2settings` its constants; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
+| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin`, `flycastoptions` and `retroarch` use, `compiled`, the same walk a line at a time, and `code_only`, a text without its comments and quoted texts, which the core options reader uses, `if_holds`, whether a `#if` holds by C's rules, which `retroarch` and that reader use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, `armsx2`, `dolphin` and `flycast` the sweep alone, and `armsx2settings` its constants; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
 | `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report (`Report`, which the cores' and the shader facts' reports extend) | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/corespecs.py` | `Spec` and `SPECS`: each of the 24 cores' repository, branch and file, where its name's value is, and the `Frame` of each system it may run | [scanning.md](topics/scanning.md#cores) |
-| `scan/cores.py` | the core scanner: `newest`, the head of the core's branch; `library_name`, the reader of a core's name; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
+| `scan/coreoptions.py` | the reader of a core's own options: `read_options`, from the list RetroArch takes, as the core's Android arm64 build compiles it; and what a `Spec` says for it (`Options`, `Set`, `Unset`, `Table`, `Open`) | [scanning.md](topics/scanning.md#a-cores-options) |
+| `scan/corespecs.py` | `Spec` and `SPECS`: each of the 24 cores' repository, branch and file, where its name's value is, the `Frame` of each system it may run, and the `Options` its own options are read by | [scanning.md](topics/scanning.md#cores) |
+| `scan/cores.py` | the core scanner: `newest`, the head of the core's branch; `library_name`, the reader of a core's name; `options`, its own options by its `Spec`; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
 | `scan/folders.py` | the folder table's import: `read_layout`, a layout file's one folder for each of reap's systems; `check_against_scan`, each folder a system of the frontend's stored scan; `layout_label`, the layout's own name for the report | [scanning.md](topics/scanning.md#the-folder-table) |
 | `scan/models.py` | the model probe's readers: the input nodes in `/proc/bus/input/devices`; the pad's descriptor, key layout file and classes in `dumpsys input`; key layout files; `getevent -p`'s ranges and numeric `getevent` events; the signal a press sent, through `KEYCODES` and `AXES`, Android's numbers; the `settings list` tables and the keys that changed between two reads. The session that drives them and reads the screens (`probe`, a `Session` of the facts, the raw texts and the warnings; `Refused` and `Aborted`, which carry the raw texts read before it stopped; `choose_device`), its folders under `var/probes/` (`write_session`, `write_refused`, `write_aborted`, `latest_session`, `session_facts`), what a probe of a part copies (`known_facts`, a `Known`), and `compare_model` | [scanning.md](topics/scanning.md#the-model-probe) |
@@ -208,4 +209,5 @@
 | app source | each scanner's `scan(tree)` | `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py`, `tests/test_scan_melonds.py`, `tests/test_scan_watermelonds.py`, `tests/test_scan_hakux.py`, `tests/test_scan_armsx2.py`, `tests/test_scan_dolphin.py`, `tests/test_scan_flycast.py` and `tests/test_scan_flycastoptions.py`: a `DictTree` over a made-up source tree; melonDS's tree lives in `tests/melonds_tree.py`, and WatermelonDS's tests overlay it with the fork's files; Flycast's lives in `tests/flycast_tree.py`; ARMSX2's settings files live in `tests/armsx2_tree.py`, which `tests/test_scan_armsx2settings.py` reads on their own |
 | native sizes | `reap.scan.apps.native.read_natives(tree, frames)` | `tests/test_scan_native.py`: a `DictTree` of a made-up file or a few, and a `Frame` for each way a number is given |
+| a core's options | `reap.scan.coreoptions.read_options(tree, options)` | `tests/test_scan_coreoptions.py`: a `DictTree` with a made-up options file, its headers and its build file |
 | core source | `reap.scan.cores.library_name(tree, spec)` | `tests/test_scan_cores.py`: a `DictTree` per shape of `retro_get_system_info` (a literal, a same-file `#define`, a macro in another file, a build define, a call) and a made-up `Spec` for each |
 
@@ -225,5 +227,5 @@
   app source at a release ── reap-scan apps ───► data/apps/<app>.scan.json  every key, place and system, generated
     (bare git cache)            + you map ─────► data/apps/<app>.yaml       a route per setting
-  core source at its branch ─ reap-scan cores ─► data/cores/<core>.scan.json name and frame sizes, generated
+  core source at its branch ─ reap-scan cores ─► data/cores/<core>.scan.json name, frame sizes and options, generated
   a library layout ─ reap-scan folders import ─► data/folders.json          each system's ROM folder, imported
   a device you hold ──────── reap-scan models ─► data/models/<profile>.json a profile's controller: and screen: facts, generated
````

- [ ] **Step 2: Read each changed section end to end** and check that no other line of `docs/` still says options aren't read:
  `grep -rn "options" docs | grep -i "read\|null\|yet"`. Expected: only lines that are true once the plan is done.
- [ ] **Step 3: Run the suite.** Expected: all pass (`tests/test_docs_terms.py` greps the docs).
- [ ] **Step 4: Commit** `docs: a core's own options, read from its source and stored`

### Task 2: What the readers share

**Files:** Modify `src/reap/scan/apps/cpp.py`, `src/reap/scan/apps/native.py`, `src/reap/scan/tree.py`, `src/reap/scan/gitcache.py`.
Test: `tests/test_scan_cpp.py`, `tests/test_scan_tree.py`, `tests/test_scan_git.py`

**Interfaces:** Produces:
- `cpp.compiled(lines, start, end, condition, file, *, follows_file=False) -> Iterator[tuple[int, str]]`; `compiled_lines` is
  the list of it.
- `cpp.code_only(text: str) -> str`
- `native.held(tree, what, pins, fix=…) -> str`, renamed from `_held`
- `Tree.lines_holding(texts: Iterable[str], endings: tuple[str, ...]) -> list[tuple[str, str]]`, each a path and a line;
  `GitCache.lines_holding(url, commit, texts, paths) -> list[tuple[str, str]]`

- [ ] **Step 1: Write the failing tests**

**`tests/test_scan_cpp.py`**

````diff
--- a/tests/test_scan_cpp.py
+++ b/tests/test_scan_cpp.py
@@ -2,5 +2,5 @@
 
 from reap.errors import ScanError
-from reap.scan.apps.cpp import compiled_lines, enum, if_holds
+from reap.scan.apps.cpp import code_only, compiled as walk, compiled_lines, enum, if_holds
 
 HEADER = """\
@@ -114,4 +114,24 @@
 
 
+def test_a_walk_that_follows_the_file_asks_what_a_name_is_at_that_line_and_nothing_past_the_last_line_taken():
+    asked = []
+
+    def condition(expression, number):
+        asked.append((expression, number))
+        return True
+
+    lines = "#define EQ\n#ifdef EQ\nint a;\n#endif\nint b;\n#if NEVER_ASKED\n#endif".splitlines()
+    found = walk(lines, 0, len(lines) - 1, condition, "a.h", follows_file=True)
+    assert [next(found) for _ in range(3)] == [(1, "#define EQ"), (3, "int a;"), (5, "int b;")]
+    assert asked == [("defined(EQ)", 2)]
+
+
+def test_code_only_blanks_comments_texts_and_characters_and_moves_nothing():
+    source = "a(\"b // c\"); // d\n/* e\n f */ g('\"'); h"
+    blanked = code_only(source)
+    assert blanked.split() == ["a(", ");", "g(", ");", "h"] and len(blanked) == len(source) and blanked.index("h") == source.index("h")
+    assert blanked.count("\n") == source.count("\n")
+
+
 def test_a_name_set_after_the_condition_that_asks_for_it_is_no_problem():
     assert compiled("#ifndef GUARD\n#define GUARD\n#endif\n#ifdef PSP\nint a;\n#endif\nint b;\n#define PSP")[-2] == "int b;"
@@ -132,4 +152,10 @@
 
 
+@pytest.mark.parametrize("word", ["elifdef PSP", "elifndef PSP"])
+def test_a_directive_of_c23_is_a_scanner_problem(word):  # else its branch would pass as part of the one before
+    with pytest.raises(ScanError, match=rf"^a\.h:3: #{word.split()[0]}, which this reader doesn't follow$"):
+        compiled(f"#ifdef GEKKO\nint a;\n#{word}\nint b;\n#endif")
+
+
 def test_a_comment_that_never_closes_is_a_scanner_problem():
     with pytest.raises(ScanError, match=r"^a\.h:2: a block comment that never closes$"):
````

**`tests/test_scan_tree.py`**

````diff
--- a/tests/test_scan_tree.py
+++ b/tests/test_scan_tree.py
@@ -29,4 +29,7 @@
         self.fetched.append((url, commit, list(paths)))
 
+    def lines_holding(self, url, commit, texts, paths):
+        return [(path, FILES[path]) for path in paths if any(text in FILES[path] for text in texts)]
+
     def paths(self, url, commit, prefix=""):
         return [path for path in sorted(FILES) if path.startswith(prefix)]
@@ -53,2 +56,10 @@
     with pytest.raises(ScanError, match=r"nope\.kt isn't in https://example\.invalid/app\.git at abc"):
         tree.read("nope.kt")
+
+
+def test_the_lines_that_hold_a_text_are_found_in_the_files_of_a_kind_each_fetched_first():
+    files = {**FILES, "D.KT": "val d\nclass D\nenum E"}
+    assert DictTree(files).lines_holding(("class", "enum"), (".kt",)) == [("D.KT", "class D"), ("D.KT", "enum E"), ("app/src/main/A.kt", "class A")]
+    cache = CountingCache()
+    assert GitTree(cache, URL, "abc").lines_holding(["class"], (".kt",)) == [("app/src/main/A.kt", "class A")]
+    assert cache.fetched == [(URL, "abc", ["app/src/main/A.kt", "common/src/main/C.kt"])] and cache.reads == []
````

**`tests/test_scan_git.py`**

````diff
--- a/tests/test_scan_git.py
+++ b/tests/test_scan_git.py
@@ -203,2 +203,20 @@
     with pytest.raises(ScanError, match=re.escape(f"{url}: no branch develop")):
         cache.branch(url, "develop")
+
+
+def test_lines_holding_gives_the_lines_that_hold_a_text_and_downloads_nothing(tmp_path, upstream):
+    (upstream / "c.TXT").write_bytes(b"one\r\nbee: \x00 and\rtwo\r\n")
+    (upstream / "d.md").write_text("bee\n")
+    _git(upstream, "add", ".")
+    _git(upstream, "commit", "--quiet", "-m", "three")
+    url, commit = upstream.as_uri(), _git(upstream, "rev-parse", "main")
+    cache = GitCache(tmp_path / "cache")
+    cache.fetch(url, "refs/heads/main", commit)
+    with pytest.raises(ScanError, match="grep"):  # nothing is fetched yet, and it fetches nothing itself
+        cache.lines_holding(url, commit, ["bee"], ["a.txt", "dir/b.txt"])
+    cache.fetch_files(url, commit, ["a.txt", "dir/b.txt", "c.TXT"])
+    _git(cache.repo_dir(url), "config", "color.ui", "always")  # as a maintainer's own git may have it
+    # not d.md, which holds one and wasn't asked for
+    assert cache.lines_holding(url, commit, ["bee", "tw"], ["a.txt", "dir/b.txt", "c.TXT"]) == [("a.txt", "two"), ("c.TXT", "bee: \0 and"), ("dir/b.txt", "bee")]
+    assert cache.lines_holding(url, commit, ["b.e"], ["a.txt", "dir/b.txt"]) == []  # a text, not a pattern
+    assert cache.lines_holding(url, commit, ["bee", "tw"], ["a.txt"]) == [("a.txt", "two")] and cache.lines_holding(url, commit, ["bee"], []) == []
````

- [ ] **Step 2: Run them.** `.venv/bin/python -m pytest -q tests/test_scan_cpp.py tests/test_scan_tree.py tests/test_scan_git.py`.
  Expected: an import error for `code_only`, which stops all three files' run; the tree's and the cache's tests, run alone, fail on
  `lines_holding`.
- [ ] **Step 3: Implement**

**`src/reap/scan/apps/cpp.py`**

````diff
--- a/src/reap/scan/apps/cpp.py
+++ b/src/reap/scan/apps/cpp.py
@@ -3,6 +3,8 @@
 - `compiled_lines`, the lines a build compiles under #if, #ifdef, #ifndef, #elif, #else and #endif, which esde,
   ppsspp, dolphin, flycastoptions and retroarch use. Each app's scanner decides which macros its build defines; the
-  walk is the same. `without_comments` and `directive` are how it, and retroarch's own walk, tell a directive;
-- `if_holds`, whether a #if's expression holds, by C's rules, which retroarch uses;
+  walk is the same. `compiled` is the walk itself, a line at a time, for a list whose end only the compiled lines show.
+  `without_comments` and `directive` are how it, and retroarch's own walk, tell a directive;
+- `code_only`, a text with its comments, quoted texts and characters blanked, which the core options reader sweeps;
+- `if_holds`, whether a #if's expression holds, by C's rules, which retroarch and the core options reader use;
 - `method`, a method's body, which esde and dolphin use;
 - `enum`, an enum's names and numbers, which dolphin uses."""
@@ -11,4 +13,5 @@
 
 import re
+from collections.abc import Iterator
 from typing import Callable
 
@@ -16,4 +19,5 @@
 
 _DIRECTIVE = re.compile(r"^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)$")
+_UNREAD = re.compile(r"^\s*#\s*(elifdef|elifndef)\b")
 _SET = re.compile(r"^\s*#\s*(define|undef)\s+(\w+)")
 _NAME = re.compile(r"(?<!\w)[A-Za-z_]\w*")
@@ -77,5 +81,7 @@
     """The #if, #ifdef, #ifndef, #elif, #else or #endif a line is, or None. `bare` is the line as `without_comments` gives
     it. A line that is one of these, or a #define or #undef, only with its /* comments or only without them, is a scanner
-    problem at `where`."""
+    problem at `where`, and so is C23's #elifdef or #elifndef, which would pass as text and leave its branch misread."""
+    if unread := _UNREAD.match(bare):
+        raise ScanError(f"{where}: #{unread[1]}, which this reader doesn't follow")
     for kind in (_DIRECTIVE, _SET):
         found, really = kind.match(line), kind.match(bare)
@@ -83,4 +89,9 @@
             raise ScanError(f"{where}: #{(found or really)[1]} in a block comment, or after one, which this reader doesn't follow")
     return _DIRECTIVE.match(line)
+
+
+def code_only(text: str) -> str:
+    """The text with its comments, quoted texts and characters blanked, each line left where it was."""
+    return _COMMENT.sub(lambda found: re.sub(r"[^\n]", " ", found[0]), text)
 
 
@@ -91,11 +102,18 @@
     a condition that asks for a name an earlier line of the file defines or undefines, in a branch the build takes or
     not, is a scanner problem."""
+    return list(compiled(lines, start, end, condition, file))
+
+
+def compiled(
+    lines: list[str], start: int, end: int, condition: Callable[[str, int], bool], file: str, *, follows_file: bool = False
+) -> Iterator[tuple[int, str]]:
+    """compiled_lines, a line at a time: no condition after the last line taken is asked. With `follows_file`, `condition`
+    knows what the file itself has defined by the line it is asked at, so a name the file sets is no problem."""
     bare = without_comments(lines, file)
     sets: dict[str, tuple[str, int]] = {}  # each name the file itself has set so far: how, and the line
     stack: list[list[bool]] = []  # per open #if: [the enclosing branches hold, a branch was taken, this branch holds]
-    out: list[tuple[int, str]] = []
     for index in range(end + 1):
         line, number = lines[index], index + 1
-        if own := _SET.match(bare[index]):
+        if (own := _SET.match(bare[index])) and not follows_file:
             sets[own[2]] = own[1], number
         if index < start:
@@ -104,5 +122,5 @@
         if found is None:
             if all(level[2] for level in stack):
-                out.append((number, line))
+                yield number, line
             continue
         word, rest = found.group(1), found.group(2)
@@ -130,5 +148,4 @@
     if stack:
         raise ScanError(f"{file}: a #if never ends")
-    return out
 
 
````

**`src/reap/scan/apps/native.py`**

````diff
--- a/src/reap/scan/apps/native.py
+++ b/src/reap/scan/apps/native.py
@@ -101,5 +101,5 @@
 def _reading(tree: Tree, name: str, frame: Frame | PerGame) -> Reading:
     if isinstance(frame, PerGame):
-        return Reading(None, _held(tree, name, frame.rests_on))
+        return Reading(None, held(tree, name, frame.rests_on))
     width, width_at = _value(tree, f"{name} width", frame.width)
     height, height_at = _value(tree, f"{name} height", frame.height)
@@ -114,5 +114,5 @@
 def _value(tree: Tree, what: str, number: Read | Stated) -> tuple[float, str]:
     if isinstance(number, Stated):
-        return number.value, _held(tree, what, number.rests_on)
+        return number.value, held(tree, what, number.rests_on)
     text = _plain(tree.read(number.file))
     found = list(re.finditer(number.pattern, text, re.MULTILINE))
@@ -126,5 +126,5 @@
         raise ScanError(f"{number.file}: {what} divides by 0")
     if number.rests_on:
-        _held(tree, what, number.rests_on)
+        held(tree, what, number.rests_on)
     return numerator / denominator, _at(number.file, text, found[0].start(1))
 
@@ -137,6 +137,7 @@
 
 
-def _held(tree: Tree, what: str, pins: tuple[Pin, ...]) -> str:
-    """The first pin's path:line, once every pin matches. One that matches twice could hold by the line that doesn't count."""
+def held(tree: Tree, what: str, pins: tuple[Pin, ...], fix: str = "read how the source works it out now, and fix its Frame or PerGame") -> str:
+    """The first pin's path:line, once every pin matches. One that matches twice could hold by the line that doesn't count.
+    `fix` is what a pin that matches nothing asks of the maintainer."""
     if not pins:
         raise ScanError(f"{what} names no line it rests on")
@@ -148,5 +149,5 @@
             raise ScanError(f"{file}: '{pattern}', which {what} rests on, matches {len(found)} places: start it at the function or the branch that runs")
         if not found:
-            raise ScanError(f"{file}: '{pattern}', which {what} rests on, matches nothing: read how the source works it out now, and fix its Frame or PerGame")
+            raise ScanError(f"{file}: '{pattern}', which {what} rests on, matches nothing: {fix}")
         first = first or _at(file, text, found[0].end() - len(found[0][0].lstrip()))  # a `^\s*` can start on a blank line above
     return first
````

**`src/reap/scan/tree.py`**

````diff
--- a/src/reap/scan/tree.py
+++ b/src/reap/scan/tree.py
@@ -28,4 +28,9 @@
         """Fetch these files in one go, before they're read. Nothing to do where they're already here."""
 
+    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...]) -> list[tuple[str, str]]:
+        """(path, line) for each line that holds one of `texts`, in the files whose name ends in one of
+        `endings`, in any case. Every such file is fetched, in one go."""
+        raise NotImplementedError
+
     def __call__(self, path: str) -> str:
         return self.read(path)
@@ -47,4 +52,12 @@
     def paths(self, prefix: str = "") -> list[str]:
         return sorted(path for path in self._files if path.startswith(prefix))
+
+    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...]) -> list[tuple[str, str]]:
+        texts = tuple(texts)
+        return [
+            (path, line)
+            for path, held in sorted(self._files.items()) if path.lower().endswith(endings)
+            for line in held.split("\n") if any(text in line for text in texts)
+        ]
 
 
@@ -71,2 +84,7 @@
     def fetch(self, paths: Iterable[str]) -> None:
         self._cache.fetch_files(self._url, self._commit, paths)
+
+    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...]) -> list[tuple[str, str]]:
+        paths = [path for path in self.paths() if path.lower().endswith(endings)]
+        self.fetch(paths)
+        return self._cache.lines_holding(self._url, self._commit, texts, paths)
````

**`src/reap/scan/gitcache.py`**

````diff
--- a/src/reap/scan/gitcache.py
+++ b/src/reap/scan/gitcache.py
@@ -23,5 +23,7 @@
         self._run = run
 
-    def _git(self, *args: str, cwd: Path | None = None, stdin: str | None = None) -> str:
+    def _git(self, *args: str, cwd: Path | None = None, stdin: str | None = None, nothing_found: int = 0) -> str:
+        """git's output. An exit code other than 0 is a ScanError, but for `nothing_found` with no error printed, as
+        `git grep` ends when no file matches."""
         try:
             proc = self._run(
@@ -30,5 +32,5 @@
         except FileNotFoundError as exc:
             raise ScanError("git isn't installed, and reap-scan needs it") from exc
-        if proc.returncode != 0:
+        if proc.returncode != 0 and (proc.returncode != nothing_found or proc.stderr.strip()):
             raise ScanError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.returncode}")
         return proc.stdout
@@ -133,4 +135,25 @@
             raise ScanError(f"{url}: the files of {commit[:7]} didn't arrive")
 
+    def lines_holding(self, url: str, commit: str, texts: Iterable[str], paths: Iterable[str]) -> list[tuple[str, str]]:
+        """(path, line) for each line that holds one of `texts`, in `paths`, files of `commit` already
+        fetched. One git call reads them all, where reading each would take two calls a file. A file that isn't in the
+        cache is a ScanError, not a download."""
+        wanted = set(paths)
+        if not wanted:
+            return []
+        patterns = [part for text in texts for part in ("-e", text)]
+        endings = [f"*{ending}" for ending in sorted({Path(path).suffix for path in wanted})]
+        found = self._git(
+            "--no-lazy-fetch", "grep", "--no-color", "--full-name", "--text", "--fixed-strings", "-z", *patterns, commit, "--", *endings,
+            cwd=self.repo_dir(url), nothing_found=1,
+        )
+        lines = []
+        for entry in found.split("\n")[:-1]:
+            path, named, line = entry.partition("\0")  # the rest of a line with a carriage return in it names no path
+            path = path.removeprefix(f"{commit}:")
+            if named and path in wanted:
+                lines.append((path, line))
+        return lines
+
     def _missing(self, repo: Path, commit: str) -> set[str]:
         """The ids of the objects of `commit` that aren't in the cache, as a blob-less fetch leaves its files."""
````

- [ ] **Step 4: Run them again, then the suite.** Expected: all pass.
- [ ] **Step 5: Commit** `reap-scan: a #if walk that follows the file, and the lines of a commit that hold a text`

### Task 3: The stored options

**Files:** Modify `src/reap/appdata/cores.py`, `src/reap/appdata/__init__.py`. Test: `tests/test_appdata.py`

**Interfaces:** Produces, from `reap.appdata`: `CoreOption(label: str, default: str, values: tuple[tuple[str, str | None], ...],
open: bool = False)`, `option_json(option) -> dict`, and `StoredCore.options: dict[str, CoreOption] | None`.

- [ ] **Step 1: Write the failing tests**

**`tests/test_appdata.py`**

````diff
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -16,4 +16,5 @@
     Chords,
     Command,
+    CoreOption,
     CoreSource,
     DeviceKey,
@@ -1324,6 +1325,7 @@
     with pytest.raises(ConfigError, match="edited by hand; accept the core again"):
         load_core(tmp_path, "snes9x")
-    with pytest.raises(ValueError, match="options"):
-        StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", options=[])
+    for options in ([], {}):  # null is what says they aren't read
+        with pytest.raises(ValueError, match="options is a map of the core's options, or null when they aren't read"):
+            StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", options=options)
     with pytest.raises(ValueError, match="library_name is non-empty text"):
         StoredCore("snes9x", CoreSource("u", "master", "c"), "")
@@ -1333,4 +1335,34 @@
         StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"": None})
     assert '  "native": {},\n' in dump_core(StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x"))
+
+
+def test_a_cores_options_round_trip_one_per_line(tmp_path):
+    options = {
+        "snes9x_region": CoreOption("Console Region", "auto", (("auto", "Auto"), ("ntsc", None))),
+        "snes9x_cart": CoreOption("Cartridge", "none", (), open=True),
+    }
+    core = StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {}, options)
+    save_core(tmp_path, core)
+    assert load_core(tmp_path, "snes9x") == core
+    assert dump_core(core).endswith(
+        '  "options": {\n'
+        '    "snes9x_cart": {"label": "Cartridge", "default": "none", "values": [], "open": true},\n'
+        '    "snes9x_region": {"label": "Console Region", "default": "auto", "values": [["auto", "Auto"], ["ntsc", null]]}\n'
+        "  }\n}\n"
+    )
+
+
+@pytest.mark.parametrize("option, message", [
+    (("", "a", (("a", None), ("b", None))), "label is non-empty text"),
+    (("A", None, (("a", None), ("b", None))), "default is non-empty text"),
+    (("A", "a", (("a", None),)), "two choices or more, its default among them"),
+    (("A", "c", (("a", None), ("b", None))), "two choices or more, its default among them"),
+    (("A", "a", (("a", None), ("a", "Again"))), "a choice is listed twice"),
+    (("A", "a", (("a", 1), ("b", None))), "a choice is its value and its label, or null"),
+    (("A", "a", (), "yes"), "open is true or left out"),
+])
+def test_an_option_reap_could_not_go_by_is_refused(option, message):
+    with pytest.raises(ValueError, match=message):
+        CoreOption(*option)
 
 
@@ -1355,5 +1387,5 @@
     ('{"format": 2, "core": "snes9x"}', "snes9x.scan.json: format 2 isn't 1; accept the core again"),
     ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master"}, "library_name": "Snes9x", "native": {}, "options": null}', "snes9x.scan.json: source: needs commit"),
-    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": {}, "options": {}}', "snes9x.scan.json: options is null"),
+    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": {}, "options": {"a": {"label": "A", "values": []}}}', "snes9x.scan.json: options.a: needs default"),
     ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "options": null}', "snes9x.scan.json: needs native"),
     ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": {"nintendo_snes": {"size": [256, 224]}}, "options": null}', "snes9x.scan.json: native.nintendo_snes: needs aspect"),
````

- [ ] **Step 2: Run them.** `.venv/bin/python -m pytest -q tests/test_appdata.py`. Expected: an import error for `CoreOption`.
- [ ] **Step 3: Implement**

**`src/reap/appdata/cores.py`**

````diff
--- a/src/reap/appdata/cores.py
+++ b/src/reap/appdata/cores.py
@@ -1,4 +1,4 @@
-"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name and the frame it draws each system at,
-written and refused the way the stored scan is."""
+"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name, the frame it draws each system at and its
+own options, written and refused the way the stored scan is."""
 
 from __future__ import annotations
@@ -7,6 +7,7 @@
 from dataclasses import dataclass, field
 from pathlib import Path
+from typing import Any
 
-from reap.appdata.common import _json, _lines, _record, _text_field, _write_atomic
+from reap.appdata.common import _built, _json, _lines, _record, _text_field, _write_atomic
 from reap.appdata.native import Native, native_from, native_json
 from reap.errors import ConfigError
@@ -31,9 +32,48 @@
 
 @dataclass(frozen=True)
+class CoreOption:
+    """One of a core's own options, as its Android arm64 build declares it. `label` is its plain name in RetroArch's menu,
+    not the shorter one shown under a category. `values` holds its choices in the core's order, each with the menu's word
+    for it, or None. `default` is the choice RetroArch starts at. `open` says the core makes its choices when it runs, so
+    `values` isn't the whole of them, and may hold none."""
+
+    label: str
+    default: str
+    values: tuple[tuple[str, str | None], ...]
+    open: bool = False
+
+    def __post_init__(self) -> None:
+        _text_field("label", self.label)
+        _text_field("default", self.default)
+        if not isinstance(self.open, bool):
+            raise ValueError(f"open is true or left out, not {self.open!r}")
+        for choice in self.values:
+            if not (isinstance(choice, tuple) and len(choice) == 2 and isinstance(choice[0], str) and (choice[1] is None or isinstance(choice[1], str))):
+                raise ValueError(f"a choice is its value and its label, or null, not {choice!r}")
+        names = [value for value, _label in self.values]
+        if len(set(names)) != len(names):
+            raise ValueError("a choice is listed twice")
+        if not self.open and (len(names) < 2 or self.default not in names):
+            raise ValueError("an option that isn't open has two choices or more, its default among them")
+
+
+def option_json(option: CoreOption) -> dict[str, Any]:
+    data: dict[str, Any] = {"label": option.label, "default": option.default, "values": [list(choice) for choice in option.values]}
+    return {**data, "open": True} if option.open else data
+
+
+def _option_from(data: Any, path: str) -> CoreOption:
+    _record(data, path, ("label", "default", "values"), ("open",))
+    if not isinstance(data["values"], list) or not all(isinstance(choice, list) for choice in data["values"]):
+        raise ValueError(f"{path}: values: expected a list of pairs, not {data['values']!r}")
+    return _built(path, CoreOption, data["label"], data["default"], tuple(tuple(choice) for choice in data["values"]), data.get("open", False))
+
+
+@dataclass(frozen=True)
 class StoredCore:
     """A core's stored facts: its library_name, which RetroArch names the core's config, remap and options folders
     after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at, None for a system
-    with no one size; a system with no entry wasn't read. `options` is reserved for the core's options, which aren't read
-    yet, so it is None. `reap-scan cores accept` writes it, and Apps.core gives it to the settings step."""
+    with no one size; a system with no entry wasn't read. `options` holds the core's own options by key, None for a core
+    whose options aren't read. `reap-scan cores accept` writes it, and Apps.core gives it to the settings step."""
 
     core: str
@@ -41,5 +81,5 @@
     library_name: str
     native: dict[str, Native | None] = field(default_factory=dict)
-    options: None = None
+    options: dict[str, CoreOption] | None = None
 
     def __post_init__(self) -> None:
@@ -51,14 +91,23 @@
             if native is not None and not isinstance(native, Native):
                 raise ValueError(f"native.{system} is a size and an aspect, or null, not {native!r}")
-        if self.options is not None:
-            raise ValueError(f"options is null until core options are read, not {self.options!r}")
+        if self.options is None:
+            return
+        if not isinstance(self.options, dict) or not self.options:
+            raise ValueError(f"options is a map of the core's options, or null when they aren't read, not {self.options!r}")
+        for key, option in self.options.items():
+            if not isinstance(key, str) or not key:
+                raise ValueError(f"options: a key is non-empty text, not {key!r}")
+            if not isinstance(option, CoreOption):
+                raise ValueError(f"options.{key} is an option, not {option!r}")
 
 
 def dump_core(s: StoredCore) -> str:
     """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, native (one system per line),
-    options."""
+    options (one per line)."""
     source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
     systems = [f"{_json(system)}: {_json(native_json(native))}" for system, native in sorted(s.native.items())]
     native = ['  "native": {', *_lines(systems), "  },"] if systems else ['  "native": {},']
+    listed = [f"{_json(key)}: {_json(option_json(option))}" for key, option in sorted(s.options.items())] if s.options else []
+    options = ['  "options": {', *_lines(listed), "  }"] if listed else ['  "options": null']
     lines = [
         "{",
@@ -68,5 +117,5 @@
         f'  "library_name": {_json(s.library_name)},',
         *native,
-        f'  "options": {_json(s.options)}',
+        *options,
         "}",
     ]
@@ -99,5 +148,8 @@
             raise ValueError(f"native: expected a map, not {data['native']!r}")
         native = {system: native_from(value, f"native.{system}") for system, value in data["native"].items()}
-        stored = StoredCore(data["core"], source, data["library_name"], native, data["options"])
+        options = data["options"]
+        if isinstance(options, dict):
+            options = {key: _option_from(value, f"options.{key}") for key, value in options.items()}
+        stored = StoredCore(data["core"], source, data["library_name"], native, options)
     except ValueError as exc:
         raise ConfigError(f"{path}: {exc}") from exc
````

**`src/reap/appdata/__init__.py`**

````diff
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -32,5 +32,5 @@
     controller_json,
 )
-from reap.appdata.cores import CORE_FORMAT, CoreSource, StoredCore, dump_core, load_core, save_core
+from reap.appdata.cores import CORE_FORMAT, CoreOption, CoreSource, StoredCore, dump_core, load_core, option_json, save_core
 from reap.appdata.folders import FOLDERS_FORMAT, Folders, dump_folders, load_folders, save_folders
 from reap.appdata.mapping import (
````

- [ ] **Step 4: Run them again, then the suite.** Expected: all pass; the 24 stored files still load, with `options: null`.
- [ ] **Step 5: Commit** `cores' stored facts: a core's own options, each with its choices and its default`

### Task 4: The reader

**Files:** Create `src/reap/scan/coreoptions.py`. Test: create `tests/test_scan_coreoptions.py`

**Interfaces:**
- Consumes: `cpp.compiled`, `cpp.code_only`, `cpp.if_holds`, `cpp.without_comments`, `native.held`, `native.Pin`,
  `Tree.lines_holding` (Task 2), `CoreOption` (Task 3).
- Produces: `Set(rests_on, value="1")`, `Unset(absent_from, rests_on=())`, `Table(file, name, rests_on)`,
  `Open(rests_on, always=())`, `Options(file, headers=(), flags={}, filled={}, passed={})`,
  `OptionsReading(options, where, first_choice=())`, `read_options(tree: Tree, options: Options) -> OptionsReading`.

- [ ] **Step 1: Write the failing tests**

**`tests/test_scan_coreoptions.py`** (new)

````python
import re

import pytest

from reap.appdata import CoreOption
from reap.errors import ScanError
from reap.scan.coreoptions import Open, Options, Set, Table, Unset, read_options
from reap.scan.tree import DictTree

V2, V1, V0 = "retro_core_option_v2_definition", "retro_core_option_definition", "retro_variable"
CALLS = {V2: "SET_CORE_OPTIONS_V2_INTL", V1: "SET_CORE_OPTIONS_INTL", V0: "SET_VARIABLES"}
END = {V2: "{ NULL, NULL, NULL, NULL, NULL, NULL, {{0}}, NULL },", V1: "{ NULL, NULL, NULL, {{0}}, NULL },", V0: "{ NULL, NULL },"}
ON_OFF = '{ { "off", NULL }, { "on", "On" }, { NULL, NULL } }'


def row(key="core_a", values=ON_OFF, default='"off"', label='"A"'):
    return f'{{ "{key}", {label}, NULL, "Help, {{ with }} marks; // and all", NULL, "video", {values}, {default} }},\n'


def file(rows, kind=V2, above="", name="option_defs_us", calls=None):
    """An options file as the cores have it: in its own guard, the list, then the function that sends it."""
    sends = "\n".join(f"   environ_cb(RETRO_ENVIRONMENT_{call}, &x);" for call in calls or (CALLS[kind],))
    return (
        f"#ifndef CORE_OPTIONS_H__\n#define CORE_OPTIONS_H__\n{above}\nstruct {kind} {name}[] = {{\n{rows}{END[kind]}\n}};\n"
        f"#ifndef HAVE_NO_LANGEXTRA\nstruct {kind} *option_defs_intl[2] = {{ option_defs_us }};\n#endif\nvoid set(void)\n{{\n{sends}\n}}\n#endif\n"
    )


def read(text, files=(), **options):
    return read_options(DictTree({"options.h": text, **dict(files)}), Options("options.h", **options))


def problem(message, text, files=(), **options):
    with pytest.raises(ScanError, match=message):
        read(text, files, **options)


# --- rows --------------------------------------------------------------------------------------------


def test_each_list_type_gives_its_key_label_choices_and_default():
    option = CoreOption("A", "off", (("off", None), ("on", "On")))
    found = read(file(row()))
    assert found.options == {"core_a": option} and found.where == {"core_a": "options.h:5"} and found.first_choice == ()
    assert read(file(f'{{ "core_a", "A", "Help", {ON_OFF}, "off", }},\n', V1)).options == {"core_a": option}
    # the oldest type's first choice is its default, and it gives no labels
    found = read(file('{ KeyA, "A: b; off|4:3|on" },\n', V0, above='static constexpr const char* KeyA = "core-a";'))
    assert found.options == {"core-a": CoreOption("A: b", "off", (("off", None), ("4:3", None), ("on", None)))}
    # split as RetroArch splits it: at the first "; ", with no empty choice
    assert read(file('{ "core_a", "A;b; off||on|" },\n', V0)).options == {"core_a": CoreOption("A;b", "off", (("off", None), ("on", None)))}
    problem("options.h:5: core_a has no choice", file('{ "core_a", "A;off|on" },\n', V0))


def test_the_list_is_chosen_by_its_type_not_its_name():
    older = f'struct {V1} option_defs_us[] = {{\n{{ "core_old", "Old", NULL, {ON_OFF}, "off" }},\n{END[V1]}\n}};'
    assert list(read(file(row(), above=older, name="option_defs_us_v2", calls=(CALLS[V2], CALLS[V1]))).options) == ["core_a"]
    problem("options.h: sends options by a call for retro_core_option_v2_definition, and has no such list", file(
        f'{{ "core_a", "A", NULL, {ON_OFF}, "off" }},\n', V1, calls=(CALLS[V2], CALLS[V1])))  # the newer list has moved elsewhere
    problem("options.h: 2 lists of the type RetroArch takes, on lines 3 and 7", file(row(), above=f"struct {V2} other[] = {{\n{row()}{END[V2]}\n}};"))


def test_a_default_left_out_or_that_is_no_choice_is_the_first_choice_and_is_noted():
    rows = row("core_b", default='"100%"') + row("core_c", default="NULL") + f'{{ "core_d", "D", NULL, NULL, NULL, NULL, {ON_OFF} }},\n' + row(default='"on"')
    found = read(file(rows))
    assert {key: option.default for key, option in found.options.items()} == {"core_a": "on", "core_b": "off", "core_c": "off", "core_d": "off"}
    assert found.first_choice == ("core_b", "core_c", "core_d")


def test_texts_are_joined_and_unescaped_as_c_does_and_a_list_may_leave_out_its_null_pair():
    found = read(file(row(values=r'{ { "a\"b" /* x */ "\\", "50\xC2\xB0" }, { "c", "" }, }', default='"c"', label='"Up"\n   " to"')))
    assert found.options["core_a"] == CoreOption("Up to", "c", (('a"b\\', "50°"), ("c", "")))


@pytest.mark.parametrize("rows, message", [
    ('{ "core_a", "A", NULL, "off" },\n', "options.h:5: a row of 4 fields, not 8"),
    (f'{{ "core_a", "A", NULL, NULL, NULL, {ON_OFF}, "off" }},\n', "options.h:5: a list where the row has a text"),  # one NULL short
    (row() + row(), "options.h:6: core_a is declared twice, first at options.h:5"),
    (END[V2] + "\n" + row(), "options.h:6: a row after the one that ends the list, on line 5"),
    (row(values='{ { "off", NULL }, { NULL, NULL } }'), "options.h:5: core_a has one choice"),
    (row(values="{ { NULL, NULL } }"), "options.h:5: core_a has no choice"),
    (row(values='{ { "off", NULL }, { "off", NULL } }'), "options.h:5: core_a: a choice is listed twice"),
    (row(values='{ { "off", NULL }, { NULL, NULL }, { "on", NULL } }'), "options.h:5: core_a has a choice after the one that ends its list"),
    (row(label="NULL"), "options.h:5: core_a has no label"),
    (row(values="CHOICES"), "options.h:5: CHOICES has no text this reader finds"),  # never an empty list
    (row(default="DEFAULT(1)"), "options.h:5: DEFAULT is a macro that takes arguments"),
    (row(default='x ? "off" : "on"'), "options.h:5: x has no text"),
    (row(default='"off" ? "a" : "b"'), r"options.h:5: can't read '\?' here"),
    (row(default="SELF"), "options.h:5: SELF stands for itself"),
    (row(label='"a\\0b"'), "options.h:5: can't read"),  # C ends the text at the 0
    (row(label='"\\ud800"'), "options.h:5: can't read"),
    (row(label='"\ufffd"'), "options.h:5: '\ufffd' isn't UTF-8"),  # what the git cache makes of a byte it can't decode
    ("// c:\\dir\\\n" + row(), "options.h:5: a // comment that ends in a backslash"),  # which hides the row from C
    ("#ifdef A\n#elifdef B\n#endif\n" + row(), "options.h:6: #elifdef, which this reader doesn't follow"),
    ("#endif\n" + row(), "options.h:5: #endif without #if"),
], ids=lambda value: None if len(value) > 60 else value)
def test_a_row_the_reader_cant_read_is_a_scanner_problem(rows, message):
    # two defines in place of the guard, so that the first row stays on line 5
    guard, defines = "#ifndef CORE_OPTIONS_H__\n#define CORE_OPTIONS_H__\n", "#define DEFAULT(x) #x\n#define SELF SELF\n"
    problem(message, file(rows).replace(guard, defines).removesuffix("#endif\n"))


# --- what the build compiles --------------------------------------------------------------------------

JNI = {"Android.mk": "FLAGS := -DHAVE_NET -DSHIFT=20\n"}
NET = {"HAVE_NET": Set((("Android.mk", "-DHAVE_NET"),)), "PSP": Unset(("Android.mk",))}


def test_conditions_decide_rows_choices_defaults_and_parts_of_a_text():
    text = file(
        '{ "core_a",\n#ifdef HAVE_NET\n"With"\n#endif\n" net", NULL, NULL, NULL, NULL,\n{ { "off", NULL },\n#if defined(PSP)\n{ "low", NULL },\n#elif defined(ANDROID)\n'
        '{ "on", NULL },\n#endif\n},\n#ifndef PSP\n"on"\n#else\n"off"\n#endif\n},\n#ifdef PSP\n' + row("core_psp") + "#endif\n"
    )
    assert read(text, JNI, flags=NET).options == {"core_a": CoreOption("With net", "on", (("off", None), ("on", None)))}


def test_a_name_the_file_or_a_header_works_out_is_followed():
    gated = "#ifdef HAVE_CLOCK\n" + row("core_clock") + "#endif\n#if VR_ON\n" + row("core_vr") + "#endif\n" + row()
    clock = "#if defined(SHIFT) || defined(PSP)\n#define HAVE_CLOCK\n#endif"
    header = "#ifndef VR_H\n#define VR_H\n#if defined(HAVE_NET) && SHIFT > 10\n#define VR_ON 1\n#else\n#define VR_ON 0\n#endif\n#endif\n"
    flags = {**NET, "SHIFT": Set((("Android.mk", "-DSHIFT=20"),), "20")}
    assert list(read(file(gated, above=clock), {**JNI, "vr.h": header}, headers=("vr.h",), flags=flags).options) == ["core_clock", "core_vr", "core_a"]
    # the name is what it is where it's asked: a later line of the file doesn't count
    problem(r"options.h:5: asks for HAVE_CLOCK, which nothing settles", file(gated).replace("\n#endif\nvoid", f"\n#endif\n{clock}\nvoid"), {**JNI, "vr.h": header}, headers=("vr.h",), flags=flags)


def test_the_last_define_or_undef_above_a_line_is_the_one_that_counts():
    gated = "#ifdef HAVE_NET\n" + row("core_net") + "#endif\n" + row("core_a", default="FIRST")
    twice = '#undef HAVE_NET\n#define FIRST "off"\n#undef FIRST\n#define FIRST "on"'
    found = read(file(gated, above=twice), JNI, flags=NET).options
    assert list(found) == ["core_a"] and found["core_a"].default == "on"
    flags = {**NET, "FIRST": Set((("Android.mk", "-DHAVE_NET"),), '"on"')}
    problem("options.h:5: FIRST has no text this reader finds", file(row(default="FIRST"), above="#undef FIRST"), JNI, flags=flags)


def test_only_the_lists_own_conditions_are_asked():
    problem("options.h:4: #endif without #if", file(row(), above="#endif\n#endif"))  # the first closes the guard
    assert list(read(file(row())).options) == ["core_a"]  # HAVE_NO_LANGEXTRA, below the list, is settled by nothing
    problem("options.h:5: asks for HAVE_NET, which nothing settles", file("#ifdef HAVE_NET\n#endif\n" + row()))
    # a list the build doesn't compile isn't the one it sends
    other = f"#ifdef PSP\nstruct {V2} option_defs_us[] = {{\n{row('core_psp')}{END[V2]}\n}};\n#endif"
    assert list(read(file(row(), above=other), JNI, flags=NET).options) == ["core_a"]


def test_a_name_stands_for_the_text_the_file_a_header_or_the_build_gives_it():
    header = "#ifndef PREFIX_H\n#define PREFIX_H\n#ifndef CORE_NAME\n#define CORE_NAME \"core\"\n#endif\n#define CHOICES \\\n   { \\\n      { \"1\", NULL }, { \"2\", NULL }, \\\n      { NULL, NULL }, \\\n   }\n#endif\n"
    text = file(row().replace('"core_a"', 'CORE_NAME "-a"').replace(ON_OFF, "CHOICES").replace('"off"', "FIRST"), above='#define FIRST "2"  // the "usual" one')
    made = {"flags": {"CORE_NAME": Unset(("Android.mk",))}, "headers": ("prefix.h",)}
    assert read(text, {**JNI, "prefix.h": header}, **made).options == {"core-a": CoreOption("A", "2", (("1", None), ("2", None)))}
    made["flags"] = {"CORE_NAME": Set((("Android.mk", "-DHAVE_NET"),), '"built"')}
    assert list(read(text, {**JNI, "prefix.h": header}, **made).options) == ["built-a"]


def test_a_constant_counts_where_the_build_compiles_it_and_two_are_a_scanner_problem():
    rows = "{ Key, \"A; off|on\" },\n"
    pointer, array = 'static const char* const Key = "core_x";\n', 'const char Key[] = "core_a";\n'
    assert list(read(file(rows, V0, above=f"#ifdef PSP\n{pointer}#endif\n{array}"), JNI, flags=NET).options) == ["core_a"]
    problem("Key has 2 texts this reader finds", file(rows, V0, above=pointer + array))


def test_a_source_file_that_sets_a_name_the_build_files_settle_is_a_scanner_problem():
    text, files = file(row()), {**JNI, "core.cpp": "int a;\r\n#  define PSP\r\n#include \"options.h\"\r\n", "other.h": "#undef HAVE_NET\n"}
    problem(r"^core.cpp:2 \(PSP\), other.h:1 \(HAVE_NET\): sets a name the core's Options settles", text, files, flags=NET)
    assert read(text, files, flags=NET, passed={"core.cpp": "a tool", "other.h": "a tool's"}).options
    quiet = {**JNI, "core.cpp": "// #define PSP\n/*\n#define PSP\n*/\n#define PSP2 1\n#ifdef PSP\n#endif\n"}
    assert read(text, quiet, flags=NET).options
    assert read(text, {**JNI, "net.h": "#define HAVE_NET\n"}, headers=("net.h",), flags=NET).options  # a header it names is followed


def test_a_flag_whose_build_line_has_gone_or_come_is_a_scanner_problem():
    problem("Android.mk: '-DHAVE_NET', which HAVE_NET being set rests on, matches nothing: read what the build does now", file(row()), {"Android.mk": "FLAGS :=\n"}, flags=NET)
    problem("Android.mk:2: holds PSP, which the core's Options says the build doesn't define", file(row()), {"Android.mk": "-DHAVE_NET\nFLAGS += -DPSP\n"}, flags=NET)
    assert read(file(row()), {"Android.mk": "-DHAVE_NET -DPSP2 -DNO_PSP\n"}, flags=NET).options  # other names
    problem("settles PSP by no line of a build file", file(row()), flags={"PSP": Unset(())})


# --- choices the core makes when it runs --------------------------------------------------------------

FILL = (("core.c", r"^\s*values\[i\] = names\[i\];"),)


def test_choices_come_from_the_table_that_fills_them():
    alone = row(values='{ { "Grey", NULL }, { NULL, NULL } }', default='"Grey"')
    table = 'static const struct Preset _presets[] = {\n   { "Grey", PAL(0x7FFF, { 1 }), },\n#ifdef PSP\n   { "Low", 0 },\n#endif\n   { "Green \\"2\\"", {{1, 2}, 3} },\n};\nint x[] = { 1 };\n'
    files = {**JNI, "core.c": "   values[i] = names[i];\n", "presets.c": table}
    filled = {"core_a": Table("presets.c", "_presets", FILL)}
    assert read(file(alone), files, flags=NET, filled=filled).options == {"core_a": CoreOption("A", "Grey", (("Grey", None), ('Green "2"', None)))}
    problem("core.c: .*, which core_a's choices rests on, matches nothing", file(alone), {**files, "core.c": ""}, flags=NET, filled=filled)
    for rows, message in {  # a row left out unseen would leave a choice out
        '{ "Grey", 1 }, ROW("Mine"), { "Red", 2 }': "presets.c:1: can't read 'ROW' between the rows of _presets",
        '{ "Grey", 1 },\n#include "more.inc"\n{ "Red", 2 }': "presets.c:2: can't read '#' between the rows of _presets",
        '{ "Grey" MORE, 1 }': "presets.c:1: a row of _presets that doesn't start with a text alone",
        "{ 1 }": "presets.c:1: a row of _presets that doesn't start with a text alone",
    }.items():
        problem(message, file(alone), {**files, "presets.c": f"struct P _presets[] = {{ {rows} }};\n"}, flags=NET, filled=filled)
    joined = {**files, "presets.c": 'struct P _presets[] = { { "Gr" "ey", 1 }, { "Red" } };\n'}
    assert [value for value, _label in read(file(alone), joined, flags=NET, filled=filled).options["core_a"].values] == ["Grey", "Red"]
    problem("presets.c:2: the build doesn't compile the table _presets", file(alone), {**files, "presets.c": f"#ifdef PSP\n{joined['presets.c']}#endif\n"}, flags=NET, filled=filled)
    problem("presets.c: declares 0 tables _presets, not one", file(alone), {**files, "presets.c": ""}, flags=NET, filled=filled)


def test_an_open_option_keeps_what_the_source_declares_and_what_the_core_always_adds():
    rows = row("core_map_x", "{{ NULL, NULL }}", '"---"') + row("core_cart", "{ { NULL, NULL } }", "NULL") + row("core_host")
    files = {"core.c": "values[i] = names[i];\n"}
    filled = {"core_map_*": Open(FILL), "core_cart": Open(FILL, always=(("none", "disabled"),)), "core_host": Open(FILL)}
    found = read(file(rows), files, filled=filled)
    assert found.options == {
        "core_map_x": CoreOption("A", "---", (), open=True),
        "core_cart": CoreOption("A", "none", (("none", "disabled"),), open=True),
        "core_host": CoreOption("A", "off", (("off", None), ("on", "On")), open=True),
    }
    problem("declares no core_cart, which the core's Options says how the core fills", file(row("core_map_x") + row("core_host")), files, filled=filled)


# --- the other files that send options ----------------------------------------------------------------


def test_another_file_that_sends_options_is_a_scanner_problem_unless_it_is_passed_over():
    sends = {"src/other.CPP": "// one\nvoid f() { env(RETRO_ENVIRONMENT_SET_VARIABLES, v); }\n", "test/run.c": "case RETRO_ENVIRONMENT_SET_CORE_OPTIONS:\n"}
    problem(r"^src/other.CPP:2, test/run.c:1: sends options to RetroArch", file(row()), sends)
    problem(r"^src/other.CPP:2: sends", file(row()), sends, passed={"test/": "tests"})
    assert read(file(row()), sends, passed={"test/": "tests", "src/other.CPP": "a frontend"}).options
    quiet = {
        "libretro.h": "#define RETRO_ENVIRONMENT_SET_VARIABLES 16\n/* pass RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2 */\n",
        "core.c": 'env(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_DISPLAY, &d);\nlog("RETRO_ENVIRONMENT_SET_VARIABLES");  // RETRO_ENVIRONMENT_SET_VARIABLES\n',
        "README.md": "RETRO_ENVIRONMENT_SET_VARIABLES",
    }
    assert read(file(row()), quiet).options
    problem("^core.c:1: sends", file(row()), {"core.c": "#define SEND(v) env(RETRO_ENVIRONMENT_SET_VARIABLES, v)\n"})


def test_an_options_file_that_sends_nothing_is_a_scanner_problem():
    problem("options.h: sends no options to RetroArch now", re.sub(r"environ_cb\(.*\);", "", file(row())))
````

- [ ] **Step 2: Run them.** `.venv/bin/python -m pytest -q tests/test_scan_coreoptions.py`. Expected: no module `coreoptions`.
- [ ] **Step 3: Implement**

**`src/reap/scan/coreoptions.py`** (new)

````python
"""A RetroArch core's own options, read from its source as its Android arm64 build declares them
(docs/topics/scanning.md#a-cores-options). One reader serves every core whose options are one list in the source, driven
by the Options of its Spec (reap.scan.corespecs): the file the list is in, the headers it takes text from, and what the
build defines.

The list is the one RetroArch takes, chosen by its C type. It's read as a compiler would: the lines the build compiles,
C's texts, names replaced by their text. What this can't read, or what nothing settles, is a ScanError naming the file
and line; nothing is guessed."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field

from reap.appdata import CoreOption
from reap.errors import ScanError
from reap.scan.apps.cpp import code_only, compiled, if_holds, without_comments
from reap.scan.apps.native import Pin, held
from reap.scan.tree import Tree

# --- What a Spec says ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Set:
    """A name this core's build defines, to `value` as C text, with the build lines that define it."""

    rests_on: tuple[Pin, ...]
    value: str = "1"


@dataclass(frozen=True)
class Unset:
    """A name this core's build doesn't define: the build files that don't hold it, and, where one it includes sets it for
    another build, the lines that show this build passes it by."""

    absent_from: tuple[str, ...]
    rests_on: tuple[Pin, ...] = ()


@dataclass(frozen=True)
class Table:
    """The core fills the option's choices when it starts, from the rows of a table in its source: the first text of each
    row of the array `name` in `file`. `rests_on` names the lines that fill it."""

    file: str
    name: str
    rests_on: tuple[Pin, ...]


@dataclass(frozen=True)
class Open:
    """The core makes the option's choices when it runs, from what its source can't say. `always` holds those the lines
    of `rests_on` add whatever it finds, each with its label."""

    rests_on: tuple[Pin, ...]
    always: tuple[tuple[str, str | None], ...] = ()


@dataclass(frozen=True)
class Options:
    """Where a core's options are read. `file` declares the list. `headers` are the files it takes text or a condition's
    names from, in the order the compiler meets them, all before the list. `flags` settles each name a condition asks for
    that no define does. `filled` says how the core fills an option's choices when it runs, by the option's key; a key
    ending in * stands for every option it starts. `passed` names each other file the sweep would stop on, or its
    folder (ending in /), with why it doesn't count."""

    file: str
    headers: tuple[str, ...] = ()
    flags: dict[str, Set | Unset] = field(default_factory=dict)
    filled: dict[str, Table | Open] = field(default_factory=dict)
    passed: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class OptionsReading:
    """What was read: the options by key, the path:line of each, and the keys whose declared default is none of the
    option's choices, or is left out, so that RetroArch starts them at the first."""

    options: dict[str, CoreOption]
    where: dict[str, str]
    first_choice: tuple[str, ...] = ()


_ANDROID = ("ANDROID", "__ANDROID__")  # what the toolchain defines for every Android build: the one list here held to no line
_FIX = "read what the build does now, and fix the core's Options"

# --- The other files that send options ----------------------------------------------------------------

_SENDS = "RETRO_ENVIRONMENT_SET_"
_CALL = re.compile(rf"\b{_SENDS}(?:CORE_OPTIONS(?:_V2)?(?:_INTL)?|VARIABLES)\b")  # not the calls that hide an option
_OWN_DEFINE = re.compile(rf"^[ \t]*#[ \t]*define[ \t]+{_SENDS}\w+", re.MULTILINE)  # each core's libretro.h has them
_C_FILES = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inc", ".inl", ".m", ".mm")


def _sweep(tree: Tree, options: Options) -> set[str]:
    """The calls the options file sends its options by, once no other C or C++ file of the tree, but for those the Spec
    passes over, does one of two things. It sends options: a core does by five named calls, so a list anywhere else shows
    here. Or it defines or undefines a name of `flags`, which the build files then don't settle alone."""
    calls: set[str] = set()
    sends, defines = [], []
    own_define = re.compile(rf"^[ \t]*#[ \t]*(?:define|undef)[ \t]+({'|'.join(map(re.escape, options.flags)) or '(?!)'})(?!\w)", re.MULTILINE)
    read = (options.file, *options.headers)
    marked = {path for path, line in tree.lines_holding((_SENDS, *options.flags), _C_FILES) if _SENDS in line or (path not in read and own_define.match(line))}
    for path in sorted(marked):
        if any(path.startswith(passed) if passed.endswith("/") else path == passed for passed in options.passed):
            continue
        code = _OWN_DEFINE.sub(lambda found: " " * len(found[0]), code_only(tree.read(path)))
        found = list(_CALL.finditer(code))
        if path == options.file:
            calls = {call[0].removeprefix(_SENDS) for call in found}
        elif found:
            sends.append(f"{path}:{code.count(chr(10), 0, found[0].start()) + 1}")
        if path not in read:
            defines += [f"{path}:{code.count(chr(10), 0, define.start()) + 1} ({define[1]})" for define in own_define.finditer(code)]
    if sends:
        raise ScanError(
            f"{', '.join(sends)}: sends options to RetroArch, and the core's Options neither reads it "
            "nor passes it over: read what it sends, and make it the file read or list it in `passed` with why"
        )
    if defines:
        raise ScanError(f"{', '.join(defines)}: sets a name the core's Options settles by the build files alone: find whether the options file sees it, and name it in `headers`, or in `passed` with why")
    if not calls:
        raise ScanError(f"{options.file}: sends no options to RetroArch now: find the file that does, and fix the core's Options")
    return calls


# --- C, as this core's build compiles it --------------------------------------------------------------

_DIRECTIVE = re.compile(r"^\s*#\s*(\w+)\b(.*)$")
_DEFINE = re.compile(r"\s+(\w+)(\()?(.*)", re.DOTALL)
_TOKEN = re.compile(r'\s*(?://.*|"((?:\\.|[^"\\])*)"|([A-Za-z_]\w*)|(\d\w*)|(\S))')
_ESCAPE = re.compile(r"\\(?:x([0-9a-fA-F]+)|([0-7]{1,3})|u([0-9a-fA-F]{4})|(.))")
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v", '"': '"', "'": "'", "\\": "\\", "?": "?"}
_NULL = ("NULL", "nullptr", "0")


@dataclass(frozen=True)
class _Token:
    kind: str  # text, name, null or the mark itself
    text: str
    line: int  # in the options file: a name's text counts at the line that uses it


@dataclass(frozen=True)
class _Define:
    line: int
    body: str | None  # None for an #undef
    takes_arguments: bool = False


class _Source:
    """A file's lines, /* comments blanked, with its directives and what it defines."""

    def __init__(self, file: str, text: str) -> None:
        self.file = file
        self.lines = without_comments(text.replace("\r\n", "\n").split("\n"), file)
        self.text = "\n".join(self.lines)
        for number, (line, code) in enumerate(zip(self.lines, code_only(self.text).split("\n")), 1):
            if line.endswith("\\") and not code.endswith("\\"):  # C takes the next line into the comment too
                raise ScanError(f"{file}:{number}: a // comment that ends in a backslash, which this reader doesn't follow")
        self.defines: dict[str, list[_Define]] = {}
        self._conditions: list[tuple[int, str, str]] = []  # (line, word, the rest) of each #if, #elif, #else and #endif
        directives = []
        for number, line in enumerate(self.lines, 1):
            found = _DIRECTIVE.match(line)
            if found is None:
                continue
            word, rest = found.groups()
            directives.append((word, rest.split("//")[0].split()))
            if word in ("elifdef", "elifndef"):
                raise ScanError(f"{file}:{number}: #{word}, which this reader doesn't follow")
            if word in ("if", "ifdef", "ifndef", "elif", "else", "endif"):
                self._conditions.append((number, word, rest))
            elif word in ("define", "undef"):
                following = number
                while rest.endswith("\\") and following < len(self.lines):
                    rest, following = rest[:-1] + "\n" + self.lines[following], following + 1
                if (named := _DEFINE.match(rest)) is None:
                    continue  # C compiles none without a name, so this is one the build passes by
                name, arguments, body = named.groups()
                self.defines.setdefault(name, []).append(_Define(number, body.strip() if word == "define" else None, bool(arguments)))
        # A header's own guard: its first directive, whose name the second defines, closed by the last.
        guarded = len(directives) > 2 and directives[0][0] == "ifndef" and directives[1] == ("define", directives[0][1]) and directives[-1][0] == "endif"
        self._guard = self._conditions[0][0] if guarded else None

    def around(self, number: int) -> list[list[tuple[int, str]]]:
        """The conditions a line is under: for each open #if, its branches down to the line's, each its line and expression,
        with an #else as `1`. The header's own guard is left out."""
        open_: list[list[tuple[int, str]]] = []
        for line, word, rest in self._conditions:
            if line >= number:
                break
            if word in ("endif", "elif", "else") and not open_:
                raise ScanError(f"{self.file}:{line}: #{word} without #if")
            if word == "endif":
                open_.pop()
            elif word in ("elif", "else"):
                open_[-1].append((line, rest if word == "elif" else "1"))
            else:
                open_.append([(line, rest if word == "if" else f"{'!' if word == 'ifndef' else ''}defined({rest.split('//')[0].strip()})")])
        return [branches for branches in open_ if branches[0][0] != self._guard]


class _Build:
    """The headers and the options file, as this core's build compiles them."""

    def __init__(self, tree: Tree, options: Options) -> None:
        self._options = options
        self.sources = [_Source(file, tree.read(file)) for file in (*options.headers, options.file)]
        for name, flag in options.flags.items():
            if isinstance(flag, Unset):
                for file in flag.absent_from:
                    _absent(tree, file, name)
            if flag.rests_on:
                held(tree, f"{name} {'being set' if isinstance(flag, Set) else 'not being set'}", flag.rests_on, _FIX)
            elif isinstance(flag, Set) or not flag.absent_from:
                raise ScanError(f"the core's Options settles {name} by no line of a build file")

    def holds(self, source: int, expression: str, number: int) -> bool:
        """Whether a condition at a line of a source holds."""

        def value(name: str) -> str | None:
            found = self._defined(source, name, number)
            if found is not None:
                return found.body
            flag = self._options.flags.get(name)
            if flag is None and name not in _ANDROID:
                raise ScanError(f"{where}: asks for {name}, which nothing settles: find whether the core's Android arm64 build defines it, and add it to the core's Options")
            return "1" if flag is None else flag.value if isinstance(flag, Set) else None

        where = f"{self.sources[source].file}:{number}"
        return if_holds(expression, value, where)

    def compiles(self, source: int, number: int) -> bool:
        """Whether the build compiles a line, by the conditions around it alone."""
        return all(
            not any(self.holds(source, expression, line) for line, expression in branches[:-1]) and self.holds(source, branches[-1][1], branches[-1][0])
            for branches in self.sources[source].around(number)
        )

    def _defined(self, source: int, name: str, before: int) -> _Define | None:
        """What the #define or #undef in effect at a line says of a name: the last one compiled above it in its own file,
        else in the headers before that. None where there is none."""
        for index in range(source, -1, -1):
            for define in reversed(self.sources[index].defines.get(name, ())):
                if (index < source or define.line < before) and self.compiles(index, define.line):
                    return define
        return None

    def tokens(self, lines: Iterable[tuple[int, str]]) -> Iterator[_Token]:
        """The tokens of some lines of the options file."""
        file = self.sources[-1].file
        for number, line in lines:
            yield from _tokens(line, number, f"{file}:{number}")

    def spelled_out(self, tokens: Iterable[_Token], within: tuple[str, ...] = ()) -> Iterator[_Token]:
        """The tokens with each name replaced by the text it stands for."""
        for token in tokens:
            if token.kind != "name":
                yield token
                continue
            where = f"{self.sources[-1].file}:{token.line}"
            if token.text in within:
                raise ScanError(f"{where}: {token.text} stands for itself")
            yield from self.spelled_out(_tokens(self._text(token.text, token.line, where), token.line, where), (*within, token.text))

    def _text(self, name: str, number: int, where: str) -> str:
        define = self._defined(len(self.sources) - 1, name, number)
        if define is None:
            flag = self._options.flags.get(name)
            if isinstance(flag, Set):
                return flag.value
        elif define.takes_arguments:
            raise ScanError(f"{where}: {name} is a macro that takes arguments, which this reader doesn't follow")
        elif define.body is not None:
            return define.body
        constant = re.compile(
            rf'^[ \t]*(?:(?:static|constexpr|inline|const)\s+)*char\s*(?:const\s*)?(?:\*\s*(?:(?:const|constexpr)\s+)?{name}|{name}\s*\[\s*\])\s*=\s*("(?:\\.|[^"\\\n])*")\s*;',
            re.MULTILINE,
        )
        found = [
            match[1] for index, source in enumerate(self.sources) for match in constant.finditer(source.text)
            if self.compiles(index, source.text.count("\n", 0, match.start()) + 1)
        ]
        if len(found) != 1:
            raise ScanError(f"{where}: {name} has {'no text' if not found else f'{len(found)} texts'} this reader finds: name the header that defines it in the core's Options, or teach the reader")
        return found[0]


def _absent(tree: Tree, file: str, name: str) -> None:
    """A build file that doesn't hold a name, on its own or as -DNAME."""
    for number, line in enumerate(tree.read(file).splitlines(), 1):
        if re.search(rf"(?:(?<!\w)|-D){re.escape(name)}(?!\w)", line):
            raise ScanError(f"{file}:{number}: holds {name}, which the core's Options says the build doesn't define: {_FIX}")


def _tokens(text: str, line: int, where: str) -> Iterator[_Token]:
    at = 0
    text = text.rstrip()
    while at < len(text):
        found = _TOKEN.match(text, at)
        at = found.end()  # a mark is any character, so there is always a match
        quoted, name, number, mark = found.groups()
        if quoted is not None:
            yield _Token("text", _unescaped(quoted, where), line)
        elif name in _NULL or number in _NULL:
            yield _Token("null", name or number, line)
        elif name:
            yield _Token("name", name, line)
        elif number or mark:
            yield _Token(number or mark, number or mark, line)


def _unescaped(quoted: str, where: str) -> str:
    """A C text's characters. Its \\x and octal escapes are bytes of UTF-8."""

    if "\ufffd" in quoted:  # what the git cache leaves where the file's bytes aren't UTF-8
        raise ScanError(f"{where}: {quoted!r} isn't UTF-8")

    def character(found: re.Match[str]) -> bytes:
        hexadecimal, octal, point, plain = found.groups()
        if hexadecimal or octal:
            value = int(hexadecimal, 16) if hexadecimal else int(octal, 8)
            if not 0 < value < 256:  # a 0 would end the text there
                raise ScanError(f"{where}: can't read {found[0]}")
            return bytes([value])
        if point and not 0xD800 <= int(point, 16) < 0xE000 and int(point, 16):
            return chr(int(point, 16)).encode()
        if plain not in _ESCAPES:
            raise ScanError(f"{where}: can't read {found[0]}")
        return _ESCAPES[plain].encode()

    out, at = b"", 0
    for found in _ESCAPE.finditer(quoted):
        out += quoted[at:found.start()].encode() + character(found)
        at = found.end()
    try:
        return (out + quoted[at:].encode()).decode()
    except UnicodeDecodeError as exc:
        raise ScanError(f"{where}: {quoted!r} isn't UTF-8") from exc


# --- The list -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Layout:
    """A list type: the last call of its generation, the fields a row has, and where the ones read are."""

    call: str
    fields: int
    values: int | None = None  # None: the label's text holds the choices too


_LAYOUTS = {  # newest first: the first the file has is the one RetroArch takes
    "retro_core_option_v2_definition": _Layout("CORE_OPTIONS_V2", 8, 6),  # key, label, label in a category, help, help in one, category, values, default
    "retro_core_option_definition": _Layout("CORE_OPTIONS", 5, 3),  # key, label, help, values, default
    "retro_variable": _Layout("VARIABLES", 2),  # key, "Label; first|second"
}


@dataclass(frozen=True)
class _Field:
    value: str | None | list[_Field]
    line: int


def read_options(tree: Tree, options: Options) -> OptionsReading:
    """The core's options, from the one list RetroArch takes."""
    calls = _sweep(tree, options)
    build = _Build(tree, options)
    kind, start, column = _list(build, calls)
    source = len(build.sources) - 1
    lines = build.sources[-1].lines
    walk = compiled(lines, start - 1, len(lines) - 1, lambda expression, number: build.holds(source, expression, number), options.file, follows_file=True)
    tokens = build.spelled_out(build.tokens((number, line[column:] if number == start else line) for number, line in walk))
    read: dict[str, CoreOption] = {}
    where: dict[str, str] = {}
    first_choice, filled, ended = [], set(), 0
    for row in _braced(tokens, options.file, start):
        at = f"{options.file}:{row.line}"
        if ended:
            raise ScanError(f"{at}: a row after the one that ends the list, on line {ended}")
        if not isinstance(row.value, list):
            raise ScanError(f"{at}: a row that isn't in braces")
        if not row.value or row.value[0].value is None:
            ended = row.line
            continue
        key, label, declared, values = _row(row.value, _LAYOUTS[kind], at)
        if key in read:
            raise ScanError(f"{at}: {key} is declared twice, first at {where[key]}")
        names = [name for name in options.filled if (key.startswith(name[:-1]) if name.endswith("*") else key == name)]
        filled.update(names)
        fill = options.filled[names[0]] if names else None
        if fill is not None:
            held(tree, f"{key}'s choices", fill.rests_on, _FIX)
        if isinstance(fill, Table):
            values = _table(tree, options, fill)
        elif isinstance(fill, Open):
            values = [*fill.always, *(choice for choice in values if choice not in fill.always)]
        elif len(values) < 2:
            raise ScanError(f"{at}: {key} has {'one choice' if values else 'no choice'}: find how the core fills its list, and add it to `filled` in the core's Options")
        chosen = [value for value, _label in values]
        default = declared
        if declared not in chosen and not (isinstance(fill, Open) and declared):  # an open list may gain the default as the core runs
            if not chosen:
                raise ScanError(f"{at}: {key} has no default and no choice to start at")
            default = chosen[0]
            first_choice.append(key)
        try:
            read[key] = CoreOption(label, default, tuple(values), isinstance(fill, Open))
        except ValueError as exc:
            raise ScanError(f"{at}: {key}: {exc}") from exc
        where[key] = at
    if not read:
        raise ScanError(f"{options.file}:{start}: the list holds no option")
    if unused := options.filled.keys() - filled:
        raise ScanError(f"{options.file}: declares no {', '.join(sorted(unused))}, which the core's Options says how the core fills")
    return OptionsReading(read, where, tuple(sorted(first_choice)))


def _list(build: _Build, calls: set[str]) -> tuple[str, int, int]:
    """The list RetroArch takes: its type, and the line and column after its opening brace. It is chosen by the newest type
    a list compiled in the options file has, which has to be the newest the file sends: else the list it sends is
    somewhere this doesn't look."""
    source = build.sources[-1]
    for kind, layout in _LAYOUTS.items():
        head = re.compile(rf"^[ \t]*(?:(?:static|const|constexpr)\s+)*(?:struct\s+)?{kind}\s+\w+\s*\[[^\]\n]*\]\s*=\s*\{{", re.MULTILINE)
        found = []
        for match in head.finditer(source.text):
            if build.compiles(len(build.sources) - 1, source.text.count("\n", 0, match.start()) + 1):
                found.append(match)
        sent = layout.call in calls or f"{layout.call}_INTL" in calls
        if len(found) > 1:
            lines = " and ".join(str(source.text.count("\n", 0, match.start()) + 1) for match in found)
            raise ScanError(f"{source.file}: {len(found)} lists of the type RetroArch takes, on lines {lines}: which one is sent has to be read")
        if bool(found) != sent:
            raise ScanError(f"{source.file}: {'has a list of' if found else 'sends options by a call for'} {kind}, and {'sends none by its call' if found else 'has no such list'}")
        if found:
            end = found[0].end()
            return kind, source.text.count("\n", 0, end) + 1, end - (source.text.rfind("\n", 0, end) + 1)
    raise ScanError(f"{source.file}: has no list of options")  # _sweep found a call, so one type above answered


def _braced(tokens: Iterator[_Token], file: str, start: int) -> list[_Field]:
    """The items of a braced list whose opening brace is taken, each a text, None for NULL, or a list of its own."""
    items: list[_Field] = []
    line, after = start, None  # `after` is the token an item was followed by, once read

    def following() -> _Token:
        token = next(tokens, None)
        if token is None:
            raise ScanError(f"{file}:{start}: the list that opens here never ends")
        return token

    while True:
        token = following()
        line = token.line
        if token.kind == "}":
            return items
        if token.kind == "{":
            items.append(_Field(_braced(tokens, file, line), line))
            after = following()
        elif token.kind == "null":
            items.append(_Field(None, line))
            after = following()
        elif token.kind == "text":
            text = token.text
            while (after := following()).kind == "text":  # C joins neighbours
                text += after.text
            items.append(_Field(text, line))
        else:
            raise ScanError(f"{file}:{line}: can't read {token.text!r} here")
        if after.kind == "}":
            return items
        if after.kind != ",":
            raise ScanError(f"{file}:{after.line}: can't read {after.text!r} here")


def _row(fields: list[_Field], layout: _Layout, at: str) -> tuple[str, str, str | None, list[tuple[str, str | None]]]:
    """A row's key, label, declared default and choices. A default left out is NULL, to C."""
    if len(fields) != layout.fields and not (layout.values is not None and len(fields) == layout.fields - 1):
        raise ScanError(f"{at}: a row of {len(fields)} fields, not {layout.fields}")
    texts = [item.value for index, item in enumerate(fields) if index != layout.values]
    if any(isinstance(text, list) for text in texts):
        raise ScanError(f"{at}: a list where the row has a text")
    key, label = texts[0], texts[1]
    if not label:
        raise ScanError(f"{at}: {key} has no label")
    if layout.values is None:
        label, _, choices = label.partition("; ")
        values = [(value, None) for value in choices.split("|") if value]
        return key, label, values[0][0] if values else None, values
    listed = fields[layout.values].value
    if not isinstance(listed, list):
        raise ScanError(f"{at}: {key}'s choices aren't a list")
    return key, label, texts[-1] if len(fields) == layout.fields else None, _choices(listed, key, at)


def _choices(listed: list[_Field], key: str, at: str) -> list[tuple[str, str | None]]:
    """The choices of a braced list: down to its NULL pair, or to its end where it has none."""
    values: list[tuple[str, str | None]] = []
    file = at.rpartition(":")[0]
    for index, choice in enumerate(listed):
        pair = choice.value
        if not isinstance(pair, list) or not 1 <= len(pair) <= 2 or any(isinstance(part.value, list) for part in pair):
            raise ScanError(f"{file}:{choice.line}: a choice of {key} that isn't a value and its label")
        if pair[0].value is None:
            if index != len(listed) - 1:
                raise ScanError(f"{file}:{choice.line}: {key} has a choice after the one that ends its list")
            break
        values.append((pair[0].value, pair[1].value if len(pair) == 2 else None))
    return values


def _table(tree: Tree, options: Options, table: Table) -> list[tuple[str, str | None]]:
    """The first text of each row of a table, as the choices the core makes of it."""
    build = _Build(tree, Options(table.file, flags=options.flags))
    source = build.sources[0]
    heads = list(re.finditer(rf"^[^\n;/#]*\b{re.escape(table.name)}\s*\[[^\]\n]*\]\s*=\s*\{{", source.text, re.MULTILINE))
    if len(heads) != 1:
        raise ScanError(f"{table.file}: declares {len(heads)} tables {table.name}, not one")
    end = heads[0].end()
    start, column = source.text.count("\n", 0, end) + 1, end - (source.text.rfind("\n", 0, end) + 1)
    walk = compiled(source.lines, start - 1, len(source.lines) - 1, lambda expression, number: build.holds(0, expression, number), table.file, follows_file=True)
    if not build.compiles(0, source.text.count("\n", 0, heads[0].start()) + 1):
        raise ScanError(f"{table.file}:{start}: the build doesn't compile the table {table.name}")
    values: list[tuple[str, str | None]] = []
    depth, row = 0, None  # `row`: the first text of the row that is open, None once it is whole
    for token in build.tokens((number, line[column:] if number == start else line) for number, line in walk):
        where = f"{table.file}:{token.line}"
        if row is not None and token.kind == "text":
            row += token.text
        elif row is not None:
            if not row or token.kind not in (",", "}"):
                raise ScanError(f"{where}: a row of {table.name} that doesn't start with a text alone")
            values.append((row, None))
            row = None
        elif depth == 0 and token.kind not in ("{", "}", ","):
            raise ScanError(f"{where}: can't read {token.text!r} between the rows of {table.name}")
        if depth == 0 and token.kind == "{":
            row = ""
        depth += {"{": 1, "}": -1}.get(token.kind, 0)
        if depth < 0:
            return values
    raise ScanError(f"{table.file}:{start}: the table {table.name} never ends")
````

- [ ] **Step 4: Run them again, then the suite.** Expected: all pass, `tests/test_architecture.py` included.
- [ ] **Step 5: Commit** `reap-scan: a reader for a core's own options, as its Android build declares them`

### Task 5: Where each core's options are

**Files:** Modify `src/reap/scan/corespecs.py`. Test: `tests/test_scan_cores.py`

**Interfaces:** Consumes Task 4's `Options`, `Set`, `Unset`, `Table`, `Open`. Produces `Spec.options: Options | None = None`, given for
21 cores.

- [ ] **Step 1: Write the failing test**

**`tests/test_scan_cores.py`**

````diff
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -7,4 +7,5 @@
 from reap.errors import ScanError
 from reap.scan.apps.native import Frame, PerGame, Read, Reading
+from reap.scan.coreoptions import Set, Unset
 from reap.scan.cores import SPECS, Spec, compare, library_name, newest
 from reap.scan.corespecs import _default, _within
@@ -140,4 +141,16 @@
 
 
+def test_every_spec_says_where_its_options_are_but_those_with_a_reader_to_come():
+    assert {core for core, spec in SPECS.items() if spec.options is None} == {"fbneo", "mame2003_plus", "neocd"}
+    for core, spec in SPECS.items():
+        for name, flag in (spec.options.flags if spec.options else {}).items():
+            assert flag.rests_on or (isinstance(flag, Unset) and flag.absent_from), (core, name)  # held to a build file
+            for file, pattern in flag.rests_on:
+                assert file and re.compile(pattern), (core, name)
+            assert not isinstance(flag, Set) or flag.value, (core, name)
+        for name, why in (spec.options.passed if spec.options else {}).items():
+            assert name and why, (core, name)
+
+
 def test_every_spec_names_a_github_or_gitlab_repository_and_a_branch():
     cores = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8"))["cores"]
````

- [ ] **Step 2: Run it.** `.venv/bin/python -m pytest -q tests/test_scan_cores.py`. Expected: `Spec` has no `options`.
- [ ] **Step 3: Implement**

**`src/reap/scan/corespecs.py`**

````diff
--- a/src/reap/scan/corespecs.py
+++ b/src/reap/scan/corespecs.py
@@ -1,4 +1,5 @@
 """Where the core scanner reads each of reap's 24 cores: Spec, and SPECS, one for each (docs/topics/scanning.md#cores).
-reap.scan.cores holds the reader, and reap.scan.apps.native the reader of the frames."""
+reap.scan.cores holds the reader, reap.scan.apps.native the reader of the frames, and reap.scan.coreoptions the reader of the
+options."""
 
 from __future__ import annotations
@@ -8,4 +9,5 @@
 
 from reap.scan.apps.native import Frame, PerGame, Pin, Read, Stated
+from reap.scan.coreoptions import Open, Options, Set, Table, Unset
 
 
@@ -17,5 +19,6 @@
     `defines` holds a value the build passes with -D (VICE's CORE_NAME), and beats a same-file #define, such as an
     #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is. `native` holds, for
-    each of reap's systems the core may run, how the frame it draws while a game runs is read."""
+    each of reap's systems the core may run, how the frame it draws while a game runs is read. `options` says where the core's
+    own options are read, None for a core whose options no reader reads yet."""
 
     repository: str
@@ -25,4 +28,5 @@
     defines: dict[str, str] = field(default_factory=dict)
     native: dict[str, Frame | PerGame] = field(default_factory=dict)
+    options: Options | None = None
 
 
@@ -49,5 +53,5 @@
 
 _A5200 = "libretro/libretro.c"
-_A5200_OUT = ((_A5200, r"^\s*video_cb\(video_buffer, A5200_VIDEO_WIDTH, A5200_VIDEO_HEIGHT,"),)
+_A5200_OUT = ((_A5200, r"^\s*video_cb\(dst, A5200_VIDEO_WIDTH, A5200_VIDEO_HEIGHT, pitch\);"),)
 
 _BLUEMSX_OPTIONS = ("libretro_core_options.h", "option_defs_us_v2")  # of its two lists, the one RetroArch takes
@@ -354,4 +358,181 @@
 _JAGUAR_SCALE = _default(_JAGUAR_OPTIONS, "virtualjaguar_internal_resolution", "1x")
 
+# What each core's Android arm64 build defines of the names its options file asks about. A build is its jni/Android.mk (mGBA's
+# is its CMakeLists.txt), the makefiles that includes, and the variables its .gitlab-ci.yml passes.
+# Where a makefile's variable decides, the line is the last that sets it (`_last`), so that a later one shows.
+_SAMPLES = "libretro-common's example cores, which no core's build compiles"
+
+
+def _last(variable: str) -> str:
+    """The end of a pattern for a line that sets a makefile's variable, that no line further down sets again."""
+    return rf"(?![\s\S]*^\s*{variable}\s*[:?+]?=)"
+
+
+def _unset(files: tuple[str, ...], *names: str) -> dict[str, Set | Unset]:
+    """The names a build doesn't define, each held to the same build files."""
+    return {name: Unset(files) for name in names}
+
+
+_GAMBATTE_JNI = "libgambatte/libretro/jni/Android.mk"
+_GAMBATTE_SET = Options(
+    "libgambatte/libretro/libretro_core_options.h",
+    flags={
+        "HAVE_NETWORK": Set(((_GAMBATTE_JNI, r"^HAVE_NETWORK := 1$" + _last("HAVE_NETWORK")), (_GAMBATTE_JNI, r"^ifeq \(\$\(HAVE_NETWORK\),1\)\n\s*COREFLAGS \+= -DHAVE_NETWORK$"))),
+        **_unset((_GAMBATTE_JNI, "libgambatte/libretro/jni/Application.mk", "Makefile.common"), "PS2", "PSP", "VITA", "_3DS", "DINGUX"),
+    },
+)
+
+
+def _gx_flag(define: str) -> Set:
+    return Set((("libretro/jni/Android.mk", rf"^COREFLAGS := .* -D{define}(?= )(?![\s\S]*-U{define.partition('=')[0]}\b)"),))
+
+
+_GX_SET = Options(  # the file defines HAVE_OVERCLOCK and HAVE_EQ itself, from the first two
+    _GX_OPTIONS,
+    flags={
+        "M68K_OVERCLOCK_SHIFT": Set(_gx_flag("M68K_OVERCLOCK_SHIFT=20").rests_on, "20"), "Z80_OVERCLOCK_SHIFT": Set(_gx_flag("Z80_OVERCLOCK_SHIFT=20").rests_on, "20"),
+        **{name: _gx_flag(name) for name in ("HAVE_YM3438_CORE", "HAVE_OPLL_CORE", "USE_PER_SOUND_CHANNELS_CONFIG")},
+    },
+)
+
+_VB_JNI = "jni/Android.mk"
+_VB_CI = (".gitlab-ci.yml", r"^android-arm64-v8a:\n  extends:\n    - \.libretro-android-jni-arm64-v8a\n    - \.core-defs\n(?!  )")  # and sets neither, as other jobs do
+_VB_SET = Options(
+    "libretro_core_options.h",
+    headers=("libretro_vr.h",),  # which works out VB_VR_ENABLED. The options file doesn't include it; libretro.cpp includes it first
+    flags={
+        "HAVE_VR": Set(((_VB_JNI, r"^HAVE_VR\s+\?= 1$" + _last("HAVE_VR")), _VB_CI, (_VB_JNI, r"^ifeq \(\$\(HAVE_VR\),1\)\n\s*COREFLAGS \+= -DHAVE_VR$"))),
+        "HAVE_OPENGLES2": Set(((_VB_JNI, r"^HAVE_GLES\s+\?= 1$" + _last("HAVE_GLES")), _VB_CI, (_VB_JNI, r"^ifeq \(\$\(HAVE_GLES\),1\)\n\s*COREFLAGS \+= -DHAVE_OPENGLES2$"))),
+        "WANT_32BPP": Set(((_VB_JNI, r"^NEED_BPP\s+:= 32$" + _last("NEED_BPP")), ("Makefile.common", r"^ifeq \(\$\(NEED_BPP\), 32\)\nFLAGS \+= -DWANT_32BPP$"))),
+        "HAVE_OPENGL": Unset((_VB_JNI, "jni/Application.mk"), (
+            _VB_CI, ("libretro.cpp", r'\A(?:(?!#include "libretro_core_options\.h")[\s\S])*?^#include "libretro_vr\.h"$'),  # the header before the options
+        )),
+    },
+)
+
+_MGBA_CMAKE = "CMakeLists.txt"
+_MGBA_COLORS = ((  # set, changed for the PS2 alone, and passed on
+    _MGBA_CMAKE, r'^\s*set\(LIBRETRO_COLOR_DEFINES "COLOR_16_BIT;COLOR_5_6_5"\)\n\s*if\(PS2\)\n(?:(?!\s*endif).*\n)*\s*endif\(\)\n'
+                 r"(?:(?!.*LIBRETRO_COLOR_DEFINES).*\n)*.*COMPILE_DEFINITIONS .*\$\{LIBRETRO_COLOR_DEFINES\}",
+),)
+_MGBA_SET = Options(
+    _MGBA_OPTIONS,
+    flags={name: Set(_MGBA_COLORS) for name in ("COLOR_16_BIT", "COLOR_5_6_5")},
+    filled={"mgba_gb_colors": Table("src/gb/overrides.c", "_colorPresets", (
+        (_MGBA, r'if \(strcmp\(option_defs_us\[colorOpt\]\.key, "mgba_gb_colors"\) == 0\) \{\s*break;'),
+        (_MGBA, r"^\s*option_defs_us\[colorOpt\]\.values\[i\]\.value = presets\[i\]\.name;"),
+        ("src/gb/overrides.c", r"^\s*\*presets = _colorPresets;"),
+    ))},
+)
+
+# Mupen64Plus-Next has two Android builds, and reap installs the first in defaults.yaml: OpenGL ES 3's.
+_N64_JNI = "libretro/jni/Android.mk"
+_N64_MAKE = "Makefile.common"
+_N64_GLES3 = (
+    (".gitlab-ci.yml", r"^\.core-defs-gles3:\n\s*extends: \.core-defs\n\s*variables:\n\s*CORENAME: mupen64plus_next_gles3\n\s*GLES3: 1$"),
+    (".gitlab-ci.yml", r"^android-arm64-v8a-gles3:\n\s*extends:\n\s*- \.libretro-android-jni-arm64-v8a\n\s*- \.core-defs-gles3$"),
+    (_N64_JNI, r"^ifeq \(\$\(GLES3\),1\)\n\s*GLLIB := -lGLESv3\nelse\n\s*GLES  := 1$"),
+)
+_N64_ARM64 = r"^else ifeq \(\$\(TARGET_ARCH_ABI\),arm64-v8a\)\n(?:(?!else|endif).*\n)*?"  # on through the arm64 build's own lines
+
+
+def _n64_part(variable: str, passed_on: str) -> Set:
+    """A part of the core that jni/Android.mk turns on for arm64, and the line of Makefile.common that defines its name for C,
+    since libretro.c includes the options file."""
+    return Set(((_N64_JNI, rf"{_N64_ARM64}\s*{variable} = 1$" + _last(variable)), (_N64_MAKE, passed_on)))
+
+
+_N64_SET = Options(
+    _N64_OPTIONS,
+    headers=("custom/mupen64plus-next_common.h",),  # CORE_NAME, the start of every key
+    flags={
+        "HAVE_OPENGLES": Set((*_N64_GLES3, (_N64_MAKE, r"^\s*GLFLAGS \+= -DEGL -DHAVE_OPENGLES -DHAVE_OPENGLES3 -DGLES3$"))),
+        "HAVE_OPENGLES2": Unset((_N64_JNI, ".gitlab-ci.yml"), (*_N64_GLES3, (_N64_MAKE, r"^else ifeq \(\$\(GLES\),1\)\n\s*GLFLAGS \+= -DEGL -DHAVE_OPENGLES -DHAVE_OPENGLES2 -DGLES2$"))),
+        "HAVE_THR_AL": _n64_part("HAVE_THR_AL", r"^ifeq \(\$\(HAVE_THR_AL\), 1\)\nCFLAGS\s*\+= -DHAVE_THR_AL$"),
+        "HAVE_PARALLEL_RDP": _n64_part("HAVE_PARALLEL_RDP", r"^ifeq \(\$\(HAVE_PARALLEL_RDP\),1\)\n(?:(?!endif).*\n)*?\s*CFLAGS\s*\+= .*-DHAVE_PARALLEL_RDP$"),
+        "HAVE_PARALLEL_RSP": _n64_part("HAVE_PARALLEL_RSP", r"^\s*CFLAGS \+= -DHAVE_PARALLEL_RSP "),
+        "HAVE_LLE": Set(((_N64_JNI, rf"{_N64_ARM64}\s*LLE = 1$" + _last("LLE")), (_N64_JNI, r"^ifeq \(\$\(LLE\), 1\)\n\s*COREFLAGS \+= -DHAVE_LLE$"))),
+        "DYNAREC": Set((
+            (_N64_JNI, rf"{_N64_ARM64}\s*WITH_DYNAREC := aarch64$(?!(?:.*\n)*?endif\n[\s\S]*^\s*WITH_DYNAREC\s*[:?]?=)"),  # nor set again below the block
+            (_N64_MAKE, r"^ifeq \(\$\(WITH_DYNAREC\), aarch64\)\n\s*DYNAREC_USED = 1$"),
+            (_N64_MAKE, r"^ifeq \(\$\(DYNAREC_USED\),0\)\nelse\n\s*DYNAFLAGS \+= -DDYNAREC "),
+        )),
+        **_unset((_N64_JNI, "libretro/jni/Application.mk", _N64_MAKE, ".gitlab-ci.yml"), "VC", "HAVE_LIBNX", "CORE_NAME"),
+    },
+    passed={"libretro-common/samples/": _SAMPLES},
+)
+
+_PICO_JNI = "jni/Android.mk"
+_PICO_SET = Options(_PICO_OPTIONS, flags={"DRC_SH2": Unset((_PICO_JNI, "jni/Application.mk"), (
+    (_PICO_JNI, r"^use_sh2drc\s*:= 0$"),
+    (_PICO_JNI, r"^\s*use_sh2drc\s*:= 1$"),  # once, and that is
+    (_PICO_JNI, r"^ifeq \(\$\(TARGET_ARCH\),arm\)\n(?:(?!endif).*\n)*?\s*use_sh2drc\s*:= 1$"),  # the 32-bit build's
+    ("platform/common/common.mak", r'^ifeq "\$\(use_sh2drc\)" "1"\nDEFINES \+= DRC_SH2$'),
+))})
+
+_VICE_BUILD = ("jni/Android.mk", "jni/Application.mk", "Makefile.common", "Makefile.x64sc")
+_VICE_SET = Options(
+    _VICE,
+    headers=("retrodep/archdep.h", "libretro/libretro-core.h"),
+    flags={
+        "__X64SC__": Set((
+            ("jni/Android.mk", r"^EMUTYPE\s+\?= x64$" + _last("EMUTYPE")),
+            (".gitlab-ci.yml", r"^\s*- CORENAME: vice_x64sc\n\s*EMUTYPE: x64sc$"),
+            ("Makefile.common", r"^else ifeq \(\$\(EMUTYPE\), x64sc\)\n\s*include \$\(CORE_DIR\)/Makefile\.x64sc$"),
+            ("Makefile.x64sc", r"^COMMONFLAGS \+= -D__X64SC__$"),
+        )),
+        **_unset(
+            _VICE_BUILD, "__X64__", "__X128__", "__X64DTV__", "__XSCPU64__", "__XPLUS4__", "__XVIC__", "__XPET__", "__XCBM2__", "__XCBM5x0__",
+            "__WIN32__", "PSP", "VITA", "__SWITCH__", "DINGUX",
+        ),
+        "HAVE_RESID33": Unset(  # Makefile.x64sc passes it on, from a variable nothing in the repository sets
+            ("jni/Android.mk", "jni/Application.mk", "Makefile.common", ".gitlab-ci.yml"), ((
+                "Makefile.x64sc", r"\A(?![\s\S]*^\s*HAVE_RESID33\s*[:?]?=)[\s\S]*?^ifeq \(\$\(HAVE_RESID33\), 1\)\nCOMMONFLAGS \+= -DHAVE_RESID33$",
+            ),),
+        ),
+    },
+    filled={
+        "vice_cartridge": Open((
+            (_VICE, r'^\s*else if \(!strcmp\(option_defs_us\[i\]\.key, "vice_cartridge"\)\)\s*\{\s*j = 0;\s*option_defs_us\[i\]\.values\[j\]\.value = "none";\s*'
+                    r'option_defs_us\[i\]\.values\[j\]\.label = "disabled";'),
+            (_VICE, r"^\s*vice_carts\[j\]\.value = strdup\(cart_value\);"),  # then each cartridge file on the device
+        ), always=(("none", "disabled"),)),
+        "vice_mapper_*": Open((  # from retro_keys, less some of its rows for some of the options
+            (_VICE, r'^\s*if \(strstr\(option_defs_us\[i\]\.key, "vice_mapper_"\)\)$'),
+            (_VICE, r"^\s*option_defs_us\[i\]\.values\[j\]\.value = retro_keys\[j \+ hotkeys_skipped \+ 1\]\.value;"),
+        )),
+    },
+    passed={"libretro-common/samples/": _SAMPLES},
+)
+
+_JAGUAR_SET = Options(
+    _JAGUAR_OPTIONS,
+    filled={"virtualjaguar_netlink_host": Open((  # the players it finds on the network join the ones listed
+        (_JAGUAR, r"^\s*option_defs_us\[idx\]\.values\[n\]\.value = netlink_peer_value\[i\];"),
+        # the two calls that send the list again, this one's and the one with help amended, and no third
+        (_JAGUAR, r"^\s*return environ_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &options_us\);(?:(?!RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2,)[\s\S])*"
+                  r"^\s*return environ_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &explain_opts\);(?![\s\S]*RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2,)"),
+    ))},
+    passed={
+        _JAGUAR: "it sends the options file's own list again, with a network player's address added or a help text amended",
+        "app/": "a desktop frontend that runs the core, which the core's build doesn't compile",
+        "test/": "the core's tests, which its build doesn't compile",
+    },
+)
+
+_SATURN_JNI = "yabause/src/libretro/jni/Android.mk"
+_SATURN_MAKE = "yabause/src/libretro/Makefile.common"
+_SATURN_SET = Options(
+    "yabause/src/libretro/libretro.c",
+    flags={
+        "DYNAREC_DEVMIYAX": Set((
+            (_SATURN_JNI, r"^else ifeq \(\$\(TARGET_ARCH_ABI\),arm64-v8a\)\n\s*DYNAREC_DEVMIYAX = 1$" + _last("DYNAREC_DEVMIYAX")),
+            (_SATURN_MAKE, r"^ifeq \(\$\(DYNAREC_DEVMIYAX\), 1\)\n\s*FLAGS \+= -DDYNAREC_DEVMIYAX=1$"),
+        )),
+        **_unset((_SATURN_JNI, "yabause/src/libretro/jni/Application.mk", _SATURN_MAKE), "__APPLE__"),
+    },
+    passed={"yabause/src/libretro/libretro-common/samples/": _SAMPLES},
+)
+
 # reap's 24 cores (defaults.yaml's). The branch is the one libretro-super's Android recipe builds; a5200 and picodrive
 # aren't in that recipe, so theirs is the default branch, which their own CI builds for Android.
@@ -364,4 +545,5 @@
             Read(_A5200, r"^\s*info->geometry\.aspect_ratio = ([\d.]+)f / ([\d.]+)f;"),
         )},
+        options=Options("libretro/libretro_core_options.h"),
     ),
     "bluemsx": Spec(
@@ -376,4 +558,5 @@
             )),
         )),
+        options=Options(_BLUEMSX_OPTIONS[0]),
     ),
     "fbneo": Spec(
@@ -389,4 +572,5 @@
         "https://github.com/libretro/gambatte-libretro.git", "master", _GAMBATTE,
         native={"nintendo_game_boy": _GAMBATTE_GAME_BOY, "nintendo_game_boy_color": _GAMBATTE_GAME_BOY},
+        options=_GAMBATTE_SET,
     ),
     "genesis_plus_gx": Spec(
@@ -396,4 +580,5 @@
             "sega_master_system": _GX_8_BIT, "sega_sg_1000": _GX_8_BIT,
         },
+        options=_GX_SET,
     ),
     "handy": Spec(
@@ -408,4 +593,10 @@
             )),
         )},
+        options=Options(
+            "libretro/libretro_core_options.h",
+            flags={"FRONTEND_SUPPORTS_XRGB8888": Unset(  # Makefile, the desktop build, sets it, and Makefile.common puts it in FLAGS
+                ("jni/Android.mk", "jni/Application.mk"), (("jni/Android.mk", r"^COREFLAGS := -DANDROID (?!.*\$\(FLAGS\)).* \$\(INCFLAGS\)$(?![\s\S]*\$\(FLAGS\))"),),
+            )},
+        ),
     ),
     "mame2003_plus": Spec(
@@ -416,8 +607,10 @@
         "https://github.com/libretro/beetle-ngp-libretro.git", "master", "libretro.c",
         native={"snk_neo_geo_pocket": _NEO_GEO_POCKET, "snk_neo_geo_pocket_color": _NEO_GEO_POCKET},
+        options=Options("libretro_core_options.h"),
     ),
     "mednafen_pce_fast": Spec(
         "https://github.com/libretro/beetle-pce-fast-libretro.git", "master", "libretro.c",
         native={"nec_turbografx_16": _PC_ENGINE, "nec_turbografx_cd": _PC_ENGINE},
+        options=Options(_PCE_OPTIONS),
     ),
     "mednafen_supergrafx": Spec(
@@ -431,4 +624,5 @@
             "nec_turbografx_16": _SUPERGRAFX_PC_ENGINE, "nec_turbografx_cd": _SUPERGRAFX_PC_ENGINE,
         },
+        options=Options(_PCE_OPTIONS),
     ),
     "mednafen_vb": Spec(
@@ -439,8 +633,10 @@
             Stated(384 / 224, (("libretro.cpp", r"^\s*info\.geometry\.aspect_ratio = \(float\) width / \(float\) height;"), *_VIRTUAL_BOY_OUT)),
         )},
+        options=_VB_SET,
     ),
     "mesen": Spec(
         "https://github.com/libretro/Mesen.git", "master", "Libretro/libretro.cpp",
         native={"nintendo_famicom_disk_system": _MESEN, "nintendo_nes": _MESEN},
+        options=Options(_MESEN_OPTIONS),
     ),
     "mesen-s": Spec(
@@ -450,4 +646,5 @@
             "nintendo_super_game_boy": _MESEN_S_SUPER_GAME_BOY,
         },
+        options=Options(_MESEN_S),
     ),
     "mgba": Spec(
@@ -471,4 +668,5 @@
             ),
         },
+        options=_MGBA_SET,
     ),
     "mupen64plus_next": Spec(
@@ -483,4 +681,5 @@
             )),
         )},
+        options=_N64_SET,
     ),
     "neocd": Spec(
@@ -513,4 +712,5 @@
             ),
         },
+        options=_PICO_SET,
     ),
     "pokemini": Spec(
@@ -521,4 +721,5 @@
             Stated(96 / 64, ((_POKEMINI, r"^\s*info->geometry\.aspect_ratio = \(float\)video_width / \(float\)video_height;"), _POKEMINI_WIDTH, _POKEMINI_HEIGHT)),
         )},
+        options=Options("libretro/libretro_core_options.h", flags=_unset(("jni/Android.mk", "jni/Application.mk", "build/Makefile.common"), "_3DS")),
     ),
     "prosystem": Spec(
@@ -529,4 +730,5 @@
             Read(_PROSYSTEM, r"^\s*info->geometry\.aspect_ratio = ([\d.]+) / ([\d.]+);"),
         )},
+        options=Options("core/libretro_core_options.h"),
     ),
     "snes9x": Spec(
@@ -545,4 +747,5 @@
             )),
         )},
+        options=Options(_SNES9X_OPTIONS),
     ),
     "stella": Spec(
@@ -566,4 +769,5 @@
             )),
         )},
+        options=Options(_STELLA),
     ),
     "vice_x64sc": Spec(
@@ -592,4 +796,5 @@
             )),
         )},
+        options=_VICE_SET,
     ),
     "virtualjaguar": Spec(
@@ -604,4 +809,5 @@
             )),
         )},
+        options=_JAGUAR_SET,
     ),
     "yabasanshiro": Spec(
@@ -611,4 +817,5 @@
             ("yabause/src/libretro/libretro.c", r'"Resolution Mode \(restart\); original\|'),
         ))},
+        options=_SATURN_SET,
     ),
 }
````

- [ ] **Step 4: Run it again, then the suite.** Expected: all pass.
- [ ] **Step 5: Commit** `core specs: where 21 cores declare their options, and what their builds define`

### Task 6: The report and the commands

**Files:** Modify `src/reap/scan/cores.py`, `src/reap/scan/cli.py`, `src/reap/config/validate.py` (a docstring). Test:
`tests/test_scan_cores.py`, `tests/test_scan_cli.py`

**Interfaces:** Consumes `read_options`, `OptionsReading`, `Spec.options`, `option_json`. Produces
`cores.options(tree, spec) -> OptionsReading | None`, `cores.compare(…, natives, read=None)`, `CoreReport.options`,
`CoreReport.notes`, `cli.NOT_READ`.

- [ ] **Step 1: Write the failing tests**

**`tests/test_scan_cores.py`**

````diff
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -4,8 +4,8 @@
 import yaml
 
-from reap.appdata import Apps, CoreSource, Native, StoredCore, data_dir
+from reap.appdata import Apps, CoreOption, CoreSource, Native, StoredCore, data_dir
 from reap.errors import ScanError
 from reap.scan.apps.native import Frame, PerGame, Read, Reading
-from reap.scan.coreoptions import Set, Unset
+from reap.scan.coreoptions import OptionsReading, Set, Unset
 from reap.scan.cores import SPECS, Spec, compare, library_name, newest
 from reap.scan.corespecs import _default, _within
@@ -141,4 +141,28 @@
 
 
+def test_compare_reports_the_options_that_differ_and_never_as_broken():
+    release = Release("master", "refs/heads/master", "1234567890")
+    source = CoreSource("u", "master", "abcdef0123")
+    crop = CoreOption("Crop", "off", (("off", None), ("on", None)))
+    read = OptionsReading(
+        {"a_crop": crop, "a_new": crop, "a_size": CoreOption("Size", "2x", (("1x", None), ("2x", None)), open=True)},
+        {"a_crop": "o.h:4", "a_new": "o.h:9", "a_size": "o.h:14"}, ("a_new",),
+    )
+    first = compare("app", release, None, "App", "l.c:4", {"arcade": Reading(None, "video.c:66")}, read).render()
+    assert '  No stored facts yet: library_name "App", with 1 system and 3 options. Accept to store them.\n' in first
+    note = "  1 option declared with a default that is none of the choices, or none, so RetroArch starts at the first: a_new"
+    assert first.endswith(note)
+    # a core stored before its options were read
+    assert compare("app", release, StoredCore("app", source, "App"), "App", "l.c:4", {}, read).changed == ["options: none stored -> 3 options (o.h:4)"]
+    stored = StoredCore("app", source, "App", {}, {"a_crop": crop, "a_old": crop, "a_size": CoreOption("Scale", "1x", (("1x", None), ("2x", None)))})
+    report = compare("app", release, stored, "App", "l.c:4", {}, read)
+    assert report.new == ['option a_new: {"label": "Crop", "default": "off", "values": [["off", null], ["on", null]]} (o.h:9)']
+    assert report.gone == ['option a_old (was "Crop")']
+    assert report.changed == ['option a_size: label "Scale" -> "Size", default "1x" -> "2x", open null -> true (o.h:14)']
+    assert not report.failed
+    assert compare("app", release, StoredCore("app", source, "App", {}, read.options), "App", "l.c:4", {}, read).render().endswith(f"  No change.\n{note}")
+    assert compare("app", release, stored, "App", "l.c:4", {}, None).render().endswith("  No change.")  # not read: nothing is said of them
+
+
 def test_every_spec_says_where_its_options_are_but_those_with_a_reader_to_come():
     assert {core for core, spec in SPECS.items() if spec.options is None} == {"fbneo", "mame2003_plus", "neocd"}
````

**`tests/test_scan_cli.py`**

````diff
--- a/tests/test_scan_cli.py
+++ b/tests/test_scan_cli.py
@@ -19,5 +19,6 @@
 from reap.scan import models
 from reap.scan.apps.native import Frame, PerGame, Read, Stated
-from reap.scan.cli import main
+from reap.scan.cli import NOT_READ, main
+from reap.scan.coreoptions import Options
 from reap.scan.cores import Spec
 from reap.scan.release import highest_tag
@@ -593,9 +594,16 @@
         """Nothing to bring: read has every file."""
 
+    def lines_holding(self, url, commit, texts, paths):
+        return [(path, line) for path in paths for line in self.read(url, commit, path).split("\n") if any(text in line for text in texts)]
+
+    def paths(self, url, commit, prefix=""):
+        return sorted(self.heads[commit.removesuffix("-head")])
+
     def read(self, url, commit, path):
         return self.heads[commit.removesuffix("-head")].get(path)
 
 
-CORE = Spec("https://example.invalid/app-libretro.git", "master", "libretro.c")
+CORE = Spec("https://example.invalid/app-libretro.git", "master", "libretro.c")  # its options are read by no reader
+UNREAD = f"  {NOT_READ}\n"
 
 
@@ -614,8 +622,8 @@
     code, out, _err = run_cores(tmp_path, cache, "scan", "app")
     assert code == 0
-    assert out == 'app master (master-) against no stored facts\n  No stored facts yet: library_name "App". Accept to store it.\n'
+    assert out == 'app master (master-) against no stored facts\n  No stored facts yet: library_name "App". Accept to store it.\n' + UNREAD
     code, out, _err = run_cores(tmp_path, cache, "accept", "app")
     assert code == 0 and out.startswith("app: accepted master (")
-    assert out == 'app: accepted master (master-): library_name "App"\n'
+    assert out == 'app: accepted master (master-): library_name "App"\n' + UNREAD
     stored = load_core(tmp_path / "data" / "cores", "app")
     assert (stored.library_name, stored.source.repository, stored.source.branch, stored.source.commit) == (
@@ -623,5 +631,5 @@
     )
     code, out, _err = run_cores(tmp_path, cache, "scan")
-    assert code == 0 and out.endswith("against the stored facts (master-)\n  No change.\n")
+    assert code == 0 and out.endswith("against the stored facts (master-)\n  No change.\n" + UNREAD)
 
 
@@ -660,10 +668,10 @@
 def test_cores_scan_and_accept_carry_the_frames(tmp_path):
     code, out, _err = run_cores(tmp_path, drawing(160), "scan", spec=DRAWS)
-    assert code == 0 and out.endswith('  No stored facts yet: library_name "App", with 2 systems. Accept to store them.\n')
+    assert code == 0 and out.endswith('  No stored facts yet: library_name "App", with 2 systems. Accept to store them.\n' + UNREAD)
     code, out, _err = run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
-    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 2 systems\n'
+    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 2 systems\n' + UNREAD
     assert load_core(tmp_path / "data" / "cores", "app").native == {"arcade": None, "gb": Native((160, 144), 1.111)}
     code, out, _err = run_cores(tmp_path, drawing(160), "scan", spec=DRAWS)
-    assert code == 0 and out.endswith("  No change.\n")
+    assert code == 0 and out.endswith("  No change.\n" + UNREAD)
 
 
@@ -687,5 +695,5 @@
     )
     code, out, _err = run_cores(tmp_path, now, "scan", spec=DRAWS)
-    assert code == 1 and out == "app master (master-) against no stored facts\n" + problem
+    assert code == 1 and out == "app master (master-) against no stored facts\n" + problem + UNREAD
     run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
     code, out, _err = run_cores(tmp_path, now, "scan", spec=DRAWS)
@@ -693,7 +701,38 @@
         "app master (master-) against the stored facts (master-)\n" + problem + "  Changed (1):\n"
         '    library_name: "App" -> "App2" (libretro.c:3)\n'  # and nothing of the width, which changed too
+        + UNREAD
     )
     code, _out, err = run_cores(tmp_path, now, "accept", "app", spec=DRAWS)
     assert code == 1 and "which gb aspect rests on" in err and load_core(tmp_path / "data" / "cores", "app").library_name == "App"
+
+
+def with_options(*keys, name="App", default="off"):
+    """core_source's core, with an options file that declares `keys`."""
+    rows = "".join(f'{{ "{key}", "Label", NULL, NULL, NULL, NULL, {{ {{ "off", NULL }}, {{ "on", NULL }} }}, "{default}" }},\n' for key in keys)
+    return BranchCache({"master": {**core_source(name), "options.h": (
+        f"struct retro_core_option_v2_definition defs[] = {{\n{rows}{{ NULL }},\n}};\nenviron_cb(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &defs);\n"
+    )}})
+
+
+def test_cores_scan_and_accept_carry_the_options(tmp_path):
+    spec = replace(CORE, options=Options("options.h"))
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec)
+    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 2 options\n'
+    assert sorted(load_core(tmp_path / "data" / "cores", "app").options) == ["app_a", "app_b"]
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec)
+    assert code == 0 and out.endswith("(master-)\n  No change.\n")
+    code, out, _err = run_cores(tmp_path, with_options("app_a", default="on"), "scan", spec=spec)
+    assert code == 0  # a change isn't Broken
+    assert out.endswith('  Gone (1):\n    option app_b (was "Label")\n  Changed (1):\n    option app_a: default "off" -> "on" (options.h:2)\n')
+
+
+def test_options_that_cant_be_read_stop_accept_and_leave_the_rest_of_the_report(tmp_path):
+    spec = replace(CORE, options=Options("options.h"))
+    run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec)
+    now = with_options("app_a", "app_a", name="App2")
+    code, out, _err = run_cores(tmp_path, now, "scan", spec=spec)
+    assert code == 1 and "  Scanner problem (1):\n    options.h:3: app_a is declared twice" in out and 'library_name: "App" -> "App2"' in out
+    code, _out, err = run_cores(tmp_path, now, "accept", "app", spec=spec)
+    assert code == 1 and "app_a is declared twice" in err and load_core(tmp_path / "data" / "cores", "app").library_name == "App"
 
 
````

- [ ] **Step 2: Run them.** `.venv/bin/python -m pytest -q tests/test_scan_cores.py tests/test_scan_cli.py`. Expected: an import error
  for `NOT_READ`.
- [ ] **Step 3: Implement**

**`src/reap/scan/cores.py`**

````diff
--- a/src/reap/scan/cores.py
+++ b/src/reap/scan/cores.py
@@ -1,9 +1,10 @@
-"""A libretro core's facts: its library_name and the frame it draws each system at, read from the core's source at the
-head of the branch the libretro buildbot builds it from (docs/topics/scanning.md#cores).
+"""A libretro core's facts: its library_name, the frame it draws each system at and its own options, read from the core's
+source at the head of the branch the libretro buildbot builds it from (docs/topics/scanning.md#cores).
 
 RetroArch names a core's config, remap and options folders after the library_name the core sets in
 retro_get_system_info, and only the core's source says what it is. One reader serves every core, driven by the core's
 Spec: the file that holds retro_get_system_info, and where the name's value lives when the assignment doesn't spell it
-out: a macro read from another file, or a value the build passes with -D. reap.scan.apps.native reads the frames. The
+out: a macro read from another file, or a value the build passes with -D. reap.scan.apps.native reads the frames, and
+reap.scan.coreoptions the options. The
 Specs are in reap.scan.corespecs: the names' were seeded from the earlier project's facts and checked against each
 repository. A missing file, a macro that matches nothing, or a line that matches nothing or two places is a ScanError
@@ -16,11 +17,12 @@
 import re
 from collections.abc import Mapping
-from dataclasses import dataclass
+from dataclasses import dataclass, field
 
-from reap.appdata import StoredCore
+from reap.appdata import CoreOption, StoredCore, option_json
 from reap.errors import ScanError
 from reap.scan.apps.cpp import find, strip_comment
 from reap.scan.apps.native import Reading
 from reap.scan.compare import Report, _count, native_diff, native_text
+from reap.scan.coreoptions import OptionsReading, read_options
 from reap.scan.corespecs import SPECS, Spec
 from reap.scan.gitcache import GitCache
@@ -118,9 +120,17 @@
 
 
+def options(tree: Tree, spec: Spec) -> OptionsReading | None:
+    """The core's own options, or None for a core whose Spec says no reader reads them yet."""
+    return None if spec.options is None else read_options(tree, spec.options)
+
+
 @dataclass
 class CoreReport(Report):
-    """A core's report: against the stored facts' commit, since a branch's name stays while its head moves."""
+    """A core's report: against the stored facts' commit, since a branch's name stays while its head moves. `notes` are
+    lines that report no change: options that aren't read, and declared defaults RetroArch can't use."""
 
     name: str = ""
+    options: int = 0
+    notes: list[str] = field(default_factory=list)
 
     def _against(self) -> str:
@@ -128,20 +138,39 @@
 
     def _nothing_stored(self) -> str:
-        if not self.systems:
+        counts = [_count(number, word) for number, word in ((self.systems, "system"), (self.options, "option")) if number]
+        if not counts:
             return f"No stored facts yet: library_name {_json(self.name)}. Accept to store it."
-        return f"No stored facts yet: library_name {_json(self.name)}, with {_count(self.systems, 'system')}. Accept to store them."
+        return f"No stored facts yet: library_name {_json(self.name)}, with {' and '.join(counts)}. Accept to store them."
+
+    def render(self) -> str:
+        return "\n".join([super().render(), *(f"  {note}" for note in self.notes)])
 
 
-def compare(core: str, release: Release, stored: StoredCore | None, name: str, where: str, natives: Mapping[str, Reading] | None) -> CoreReport:
-    """The name and the frames read at the branch's head against the stored ones. A difference is New, Gone or Changed,
-    never Broken: reap goes by the stored facts until the new ones are accepted. With `natives` None, for frames that
-    can't be read, the name alone is compared."""
-    report = CoreReport(core, release.name, release.commit, stored.source.commit if stored else None, systems=len(natives or {}), name=name)
+def compare(
+    core: str, release: Release, stored: StoredCore | None, name: str, where: str, natives: Mapping[str, Reading] | None,
+    read: OptionsReading | None = None,
+) -> CoreReport:
+    """The name, the frames and the options read at the branch's head against the stored ones. A difference is New, Gone or
+    Changed, never Broken: reap goes by the stored facts until the new ones are accepted. `natives` or `read` is None where
+    they can't be read, or no reader reads them: nothing is said of those."""
+    report = CoreReport(
+        core, release.name, release.commit, stored.source.commit if stored else None, systems=len(natives or {}), name=name, options=len(read.options) if read else 0,
+    )
+    if read is not None and read.first_choice:
+        report.notes.append(
+            f"{_count(len(read.first_choice), 'option')} declared with a default that is none of the choices, or none, so RetroArch starts at the first: {', '.join(read.first_choice)}"
+        )
     if stored is None:
         return report
     if stored.library_name != name:
         report.changed.append(f"library_name: {_json(stored.library_name)} -> {_json(name)} ({where})")
-    if natives is None:
-        return report
+    if natives is not None:
+        _compare_natives(report, stored, natives)
+    if read is not None:
+        _compare_options(report, stored.options, read)
+    return report
+
+
+def _compare_natives(report: CoreReport, stored: StoredCore, natives: Mapping[str, Reading]) -> None:
     for system in sorted(natives.keys() - stored.native.keys()):
         report.new.append(f"native {system}: {native_text(natives[system].native)} ({natives[system].where})")
@@ -152,3 +181,17 @@
         if before != now.native:
             report.changed.append(f"native {system}: {native_diff(before, now.native)} ({now.where})")
-    return report
+
+
+def _compare_options(report: CoreReport, stored: Mapping[str, CoreOption] | None, read: OptionsReading) -> None:
+    if stored is None:
+        report.changed.append(f"options: none stored -> {_count(len(read.options), 'option')} ({next(iter(read.where.values()))})")
+        return
+    for key in sorted(read.options.keys() - stored.keys()):
+        report.new.append(f"option {key}: {_json(option_json(read.options[key]))} ({read.where[key]})")
+    for key in sorted(stored.keys() - read.options.keys()):
+        report.gone.append(f"option {key} (was {_json(stored[key].label)})")
+    for key in sorted(read.options.keys() & stored.keys()):
+        before, now = option_json(stored[key]), option_json(read.options[key])
+        fields = [f"{name} {_json(before.get(name))} -> {_json(now.get(name))}" for name in ("label", "default", "values", "open") if before.get(name) != now.get(name)]
+        if fields:
+            report.changed.append(f"option {key}: {', '.join(fields)} ({read.where[key]})")
````

**`src/reap/scan/cli.py`**

````diff
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -25,4 +25,5 @@
 from reap.workspace import Workspace
 
+NOT_READ = "Its options aren't read: it builds its list as it runs, which needs a reader of its own."
 _SHOWN = 40  # diff lines shown when a reviewed scan doesn't reproduce its stored scan
 
@@ -48,5 +49,5 @@
     accept = actions.add_parser("accept", help="store the newest scan and record it as reviewed")
     accept.add_argument("app", metavar="APP")
-    core_part = parts.add_parser("cores", help="read RetroArch cores' names and frame sizes from their source")
+    core_part = parts.add_parser("cores", help="read RetroArch cores' names, frame sizes and options from their source")
     core_actions = core_part.add_subparsers(dest="action", metavar="ACTION")
     scan_cores = core_actions.add_parser("scan", help="read the head of each core's branch and report against its stored facts")
@@ -247,6 +248,6 @@
 def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, cores_dir: Path, out: TextIO) -> int:
     """Each core's facts at the head of its branch, reported against its stored facts, as _scan reports an
-    app's: a scanner problem or a failed fetch fails the run; a changed fact doesn't. A name that was read is still
-    compared when a frame can't be read."""
+    app's: a scanner problem or a failed fetch fails the run; a changed fact doesn't. What was read is still compared when
+    something else can't be: a frame, or the options."""
     failed = False
     for core in names:
@@ -264,8 +265,20 @@
         try:
             name, where = cores.library_name(tree, spec)
-            report = cores.compare(core, release, stored, name, where, None)  # stands when a frame can't be read
-            report = cores.compare(core, release, stored, name, where, read_natives(tree, spec.native))
         except ScanError as exc:
             report.problems.append(str(exc))
+        else:
+            problems, natives, read = [], None, None
+            try:
+                natives = read_natives(tree, spec.native)
+            except ScanError as exc:
+                problems.append(str(exc))
+            try:
+                read = cores.options(tree, spec)
+            except ScanError as exc:
+                problems.append(str(exc))
+            report = cores.compare(core, release, stored, name, where, natives, read)
+            report.problems += problems
+        if spec.options is None:
+            report.notes.append(NOT_READ)
         print(report.render(), file=out)
         failed |= report.failed
@@ -287,7 +300,11 @@
     name, _where = cores.library_name(tree, spec)
     native = {system: reading.native for system, reading in read_natives(tree, spec.native).items()}
-    appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name, native))
-    systems = f", with {_count(len(native), 'system')}" if native else ""
-    print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}{systems}", file=out)
+    read = cores.options(tree, spec)
+    options = read.options if read else None
+    appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name, native, options))
+    counts = " and ".join(_count(len(facts), word) for facts, word in ((native, "system"), (options, "option")) if facts)
+    print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}{f', with {counts}' if counts else ''}", file=out)
+    if spec.options is None:
+        print(f"  {NOT_READ}", file=out)
     return 0
 
````

**`src/reap/config/validate.py`**

````diff
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -363,6 +363,5 @@
 
 def _check_options(value, here, problems) -> None:
-    """`cores.<core>.options`: a map, refused for now. A core's options would be checked against its stored facts, which
-    hold none until core options are read from its source (`options` is null on every stored core)."""
+    """`cores.<core>.options`: a map, refused for now: nothing checks one against the core's stored options, or writes it."""
     if not isinstance(value, dict):
         problems.add(f"{here}.options: expected a map")
````

- [ ] **Step 4: Run them again, then the suite.** Expected: all pass.
- [ ] **Step 5: Commit** `reap-scan cores: options read, compared and accepted, and three cores' said to be unread`

### Task 7: The 21 cores' options, stored

**Files:** Modify `src/reap/data/cores/<core>.scan.json` for the 21 cores, by `accept` only.

- [ ] **Step 1: Accept each core.** `.venv/bin/reap-scan --workspace <scratch workspace> cores accept <core>`, for every core but
  fbneo, mame2003_plus and neocd. Run the cores in six groups at once: each has its own repository. Expected, for each:
  `accepted …, with N systems and M options`. A scanner problem means the core's source moved since this was written: read what
  moved, fix the `Spec`, and note it in the task file.
- [ ] **Step 2: Scan all 24.** Expected: `No change.` for each of the 24 but where a branch has moved since Step 1; the three cores'
  `Its options aren't read` line; exit 0. fbneo, mame2003_plus and neocd are compared with their older stored commit.
- [ ] **Step 3: Check what changed in the data.** For each file, only `options` differs, and `source.commit` where the branch moved;
  `library_name` and `native` are as they were.
- [ ] **Step 4: Check a changed source shows.** In a scratch copy of the data, change one option's default, remove another, and scan
  that core: the report says Changed and New, and exits 0.
- [ ] **Step 5: Run the suite on 3.13 and 3.11.** Expected: the same count, all pass.
- [ ] **Step 6: Commit** `cores: the options of 21 cores, read at their branches' heads`

### Task 8: Closing the run

**Files:** Modify `tasks/2026-12-25-core-options-reader.md`, `tasks/backlog.md`

The orchestrating session does this one, after the independent review.

- [ ] **Step 1: The backlog.** Drop the lines this settles: the seven pieces' line loses piece 1; piece 1's own line; the
  options-reader half of the copy-library line; `#elifdef`; the research's "7 of the 24 cores". Reword the ones it makes stale:
  `_check_options` (its message is piece 3's to replace, and now says what isn't so), `--reviewed` for a branch. Update the
  `library_name` reader's line, still open. Add what the review leaves.
- [ ] **Step 2: The task file.** Status, stamps from `date`, progress, what is open.
- [ ] **Step 3: Commit** `core options piece 1 record: the run, and the backlog lines it settles and leaves`

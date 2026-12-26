# Core Options, Piece 2, the Check Against the Built Core: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. Each implementer commits its own task on this branch.

**Goal:** `reap-scan cores` looks for each stored option's name in the built core reap installs, stops where one isn't there, and
reports one it was told the build doesn't have.

**Architecture:** `reap.scan.builtcore` takes a core from the libretro buildbot, by the code the cores step uses, moved to a unit
below both (`reap.buildbot`), and compares it with what `reap.scan.coreoptions` read. The reader gains the other half of
its reading: the options the list has and the build leaves out.

**Tech Stack:** Python ≥ 3.11, pytest, `git` 2.45+ (maintainers only).

**Spec:** `plans/2026-12-25-core-options-design.md`, "The check against the built core (decision 2)", and piece 2 of "The pieces".

**Not in this plan:** pieces 3 to 7; anything a user of `reap plan` sees; a check of an option's label, choices or default.

**Status:** run 2026-12-25, all five tasks; the record is `tasks/2026-12-25-core-options-built-check.md`. The blocks below are what Tasks 1
to 4 built. The review's fixes came after them and changed `builtcore.py`, `coreoptions.py`, `corespecs.py`, `cli.py`, their tests and two docs, so for the code
read the branch. Two things here no longer hold: a left-out row whose key can't be read is a note, not a stop, and Stella and Virtual Jaguar do name a commit.

**Before the run:** the code below was run in a scratch copy at `4b712d2`. The scan of all 24 cores ends clean, and the suite passes on
3.13 and 3.11. Each name the `Spec`s settle was then settled the other way, one at a time, against the real built cores: every one
that decides a key was caught, by a problem, a note or a stop of the reader. 42 deliberate breakages of the code are each
caught by a test.

**Pre-flight, 2026-12-25,** by a fresh agent on a copy of its own: no Critical finding, five Important and seven Minor, all
fixed below. The Important ones: Task 2's diff didn't apply after its own `git mv`; `git show` prints more than the date under one
git setting; a commit's date was taken as when it was pushed; a prefix renamed today was called a misread one with no word of
the core's age; and a row for another platform could stop the scan by a label nobody needs. The fix for a key that spans an `#if` was
wrong at first, for VICE, which picks a key in branches with no `#else`; the scan of the real cores showed it, and a test holds it.

## What the built cores showed first

The design left open whether a key is plain text in a built core. It is: all 687 stored keys are in the 21 cores built on
2026-12-25. `handy_gfx_colors` isn't in Handy's, so Handy has six options. Two more facts shape the code:

- A key needn't follow a zero byte: Mesen-S's `mesen-s_gbmodel` follows a table of numbers. So the byte before it may be anything but a
  character of a key.
- 18 of the 24 cores hold the first seven characters of the commit they were built from, and the buildbot's index gives each
  its day. The design says nothing tells which commit a core came from; these do, well enough to tell a wrong judgement from
  a core older than its source.

## How it works

```
 the Spec's Options ─► read_options ─► OptionsReading
                                        options, where   what the build declares
                                        left_out         rows under a condition that doesn't hold, less `by_name`
                                              │
 the buildbot ─► BuiltCores.get(build) ─► BuiltCore ─► check ─► problem: a declared key isn't there       scan fails, accept refuses
   index: CRC, day     var/sources/cores/   holds(key)         note:    a left-out key is there           a line for a person
                                              ▲
 the commit read, and when it was made ───────┘ is the core older than the source?
```

## Decided here, each small

- **The buildbot's two modules move to a unit of their own, `reap.buildbot`, layer 2.** `reap.scan` is layer 3 and may not
  import `reap.cores`, layer 5. Raising `reap.scan` would put a maintainer's tool above the steps for the sake of two files that
  know nothing of steps.
- **A note, not a problem, for a left-out key that is in the core,** as the design has it: the scan exits 0 and `accept` stores.
  `accept` prints it too.
- **A core that can't be had is a problem.** Options nobody checked aren't accepted.
- **fbneo, mame2003_plus and neocd aren't downloaded:** nothing is read to check. They are once piece 7 gives them an `Options`.
- **The build is in the `Spec`,** since its flags are judged for that build; a test holds it to the first in `defaults.yaml`.
- **Seven characters of a commit, and not after another hex digit,** settle a core's age. The day it was built is weaker evidence, and
  the finding words it so.
- **Every key the reader kept must turn up again when the rows are read in every branch,** or the scan stops: the two readings share
  no walk, and a row lost by the second would be lost without a word.
- **"A day either way":** the index gives a day and no hour, so a commit made the day before a build may have missed it.

## Global Constraints

- Docs change before code. `docs/` holds current facts only: no history, no dates of change, no "superseded".
- No stored file changes, and no `format` number. No golden, snapshot or expected-output test. No test needs the network.
- Nothing a user of `reap plan` sees changes. The cores step's behaviour doesn't change.
- `src/reap/scan/apps/` and `src/reap/settings/` aren't touched: another thread is working there.
- A reader never guesses: what it can't read is a `ScanError` naming the file and line.
- Downloads go under `var/`, never committed. Nothing personal in `tasks/` or `plans/`. No device.
- Git: `git add` the named files and `git commit -m "<subject>"` on this branch only. A subject line only: no body, no trailers.
  Never push, merge, rebase, reset or stash.
- Tests: the whole suite before each commit. Split it by test over parallel parts.

## Review Focus

1. A longer key that starts or ends as the one looked for: not found (Task 4, `test_a_key_is_found_only_as_a_text_of_its_own`).
2. An option added to the source today: the report says to scan again (Task 4, `test_a_finding_says_whether_the_core_may_be_older…`).
3. The buildbot down, or a build dropped from its index: a problem, never a pass (Task 4, `test_a_core_that_cant_be_had…`,
   `test_an_option_the_built_core_lacks_stops…`).
4. A key chosen by an `#if` inside its row, or a row in a branch within a branch not taken (Task 3, `test_the_options_the_build_leaves_out…`).
5. A `by_name` line that stays after the core stops asking, or once the build declares the option: a stop (Task 3, `test_a_name_the_core_only_asks_for…`).

---

### Task 1: The docs

**Files:** Modify `docs/spec.md`, `docs/topics/scanning.md`, `docs/topics/retroarch.md`, `docs/architecture.md`

**Interfaces:** Produces the anchor `docs/topics/scanning.md#the-check-against-the-built-core`, which Task 4's module names, and
`reap.buildbot` in the layer table, which Task 2 needs.

- [ ] **Step 1: Apply the changes**

````diff
diff --git a/docs/architecture.md b/docs/architecture.md
index d3f76e7..28bc2a7 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -35,5 +35,5 @@ pack release ──────fetch──────────────
 | 0 | `reap`, `reap.errors`, `reap.workspace`, `reap.state` | version and constants; error types; workspace paths; the per-device state file |
 | 1 | `reap.context`, `reap.net`, `reap.device`, `reap.appdata` | what every command gets; the only HTTP client; the only adb code, and device facts; reap's stored facts about apps and models |
-| 2 | `reap.config`, `reap.pack`, `reap.apk` | the config waterfall; the pack and its resolver; reading APK files |
+| 2 | `reap.config`, `reap.pack`, `reap.apk`, `reap.buildbot` | the config waterfall; the pack and its resolver; reading APK files; the libretro buildbot's cores |
 | 3 | `reap.run`, `reap.scan`, `reap.access` | the step contract; `reap-scan`, the maintainer command; what an app can reach on a device by path and through its picker |
 | 4 | `reap.install` | the apps and grants steps |
@@ -96,12 +96,14 @@ pack release ──────fetch──────────────
 | `pack/choose.py`, `pack/resolve.py` | choosing one APK; the resolver, memoised per run | [pack.md](topics/pack.md#choosing-one-apk) |
 | `apk/axml.py`, `apk/signing.py`, `apk/inspect.py` | manifest (package, versions, min and target SDK, each `uses-permission` with its `maxSdkVersion`, the legacy-storage flag), signers, `ApkInfo` | [install.md](topics/install.md#download-and-inspect), [install.md](topics/install.md#storage-access) |
+| `buildbot/index.py`, `buildbot/fetch.py` | the libretro buildbot's cores, for the cores step and `reap-scan`: its index (each build's CRC and day) and the choice of a build, and CRC-checked downloads | [retroarch.md](topics/retroarch.md#index-and-crc) |
 | `run.py` | `DeviceRun`, `StepPlan`, `Asked`, `Outcome`, `Step` | [Steps](#steps) |
 | `access.py` | `Access` (an app's storage model, whether it's granted, and what it can read and write by path on each volume); `storage_model`, Android's rules; `predict`, from an APK and the planned grants; `read`, from the device (`dumpsys package`, `appops get`); `op_allowed`, an app op's state, which the grants step also reads | [install.md](topics/install.md#storage-access), [install.md](topics/install.md#by-volume) |
-| `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, and a branch's head (`branch`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
+| `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, a branch's head (`branch`) and when a commit was made (`committed`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`, and `armsx2settings` ARMSX2's settings for `armsx2`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin`, `flycastoptions` and `retroarch` use, `compiled`, the same walk a line at a time, and `code_only`, a text without its comments and quoted texts, which the core options reader uses, `if_holds`, whether a `#if` holds by C's rules, which `retroarch` and that reader use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`, and `read_native` for an app's one), for `ppsspp`, `dolphin`, `flycast`, `hakux`, `armsx2` and the core scan, and checks that a size read at an app's own defaults still is (`at_defaults`); `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers, its reader of the app's texts and the sweep, `armsx2`, `dolphin` and `flycast` the sweep alone, and `armsx2settings` its constants; `kotlin` holds the Kotlin readers for a Compose settings screen (a call's arguments, a list's items, and `Row`, a setting as its screen shows it), which `hakux` uses for its one screen and `armsx2settings` for ARMSX2's Renderer tab and the settings it keeps as one JSON text; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
 | `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report (`Report`, which the cores' and the shader facts' reports extend) | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/coreoptions.py` | the reader of a core's own options: `read_options`, from the list RetroArch takes, as the core's Android arm64 build compiles it; and what a `Spec` says for it (`Options`, `Set`, `Unset`, `Table`, `Open`) | [scanning.md](topics/scanning.md#a-cores-options) |
-| `scan/corespecs.py` | `Spec` and `SPECS`: each of the 24 cores' repository, branch and file, where its name's value is, the `Frame` of each system it may run, and the `Options` its own options are read by | [scanning.md](topics/scanning.md#cores) |
+| `scan/coreoptions.py` | the reader of a core's own options: `read_options`, from the list RetroArch takes, as the core's Android arm64 build compiles it; the options its list has and the build leaves out; and what a `Spec` says for it (`Options`, `Set`, `Unset`, `Table`, `Open`) | [scanning.md](topics/scanning.md#a-cores-options) |
+| `scan/builtcore.py` | `check`, the options read against the built core: a `BuiltCore`, whose `holds` finds a key as a whole text, and `BuiltCores`, the buildbot's, kept under `var/sources/cores/` | [scanning.md](topics/scanning.md#the-check-against-the-built-core) |
+| `scan/corespecs.py` | `Spec` and `SPECS`: each of the 24 cores' repository, branch and file, where its name's value is, the `Frame` of each system it may run, the `Options` its own options are read by, and the build they're checked against | [scanning.md](topics/scanning.md#cores) |
 | `scan/cores.py` | the core scanner: `newest`, the head of the core's branch; `library_name`, the reader of a core's name; `options`, its own options by its `Spec`; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
 | `scan/folders.py` | the folder table's import: `read_layout`, a layout file's one folder for each of reap's systems; `check_against_scan`, each folder a system of the frontend's stored scan; `layout_label`, the layout's own name for the report | [scanning.md](topics/scanning.md#the-folder-table) |
@@ -112,5 +114,5 @@ pack release ──────fetch──────────────
 | `install/wanted.py`, `cache.py`, `plan.py`, `grants.py`, `apply.py` | the wanted apps, the APK cache, per-app outcomes and the signer check, grants (each APK's storage grants, from its storage model on this device, and Obtainium's by key), installing | [install.md](topics/install.md) |
 | `install/step.py` | `AppsStep`, `AppsPlan`, `GrantsStep` | [Steps](#steps) |
-| `cores/index.py`, `fetch.py`, `plan.py`, `sideload.py` | the buildbot index, CRC-checked downloads, the core plan, sideloading | [retroarch.md](topics/retroarch.md) |
+| `cores/plan.py`, `sideload.py` | the core plan, sideloading | [retroarch.md](topics/retroarch.md) |
 | `cores/step.py` | `CoresStep` | [Steps](#steps) |
 | `obtainium/link.py` | the pack as deep links, as few as Android's argument limit allows, and sending one from a staged script | [obtainium.md](topics/obtainium.md#import) |
@@ -210,4 +212,5 @@ Rules:
 | native sizes | `reap.scan.apps.native.read_natives(tree, frames)` | `tests/test_scan_native.py`: a `DictTree` of a made-up file or a few, and a `Frame` for each way a number is given |
 | a core's options | `reap.scan.coreoptions.read_options(tree, options)` | `tests/test_scan_coreoptions.py`: a `DictTree` with a made-up options file, its headers and its build file |
+| a built core | `reap.scan.builtcore.check(read, core, commit, committed)`; `BuiltCores(http, folder)` | `tests/test_scan_builtcore.py`: a `BuiltCore` of a few made-up bytes, and a `FakeWeb` buildbot that serves one, which `tests/test_scan_cli.py` uses too |
 | core source | `reap.scan.cores.library_name(tree, spec)` | `tests/test_scan_cores.py`: a `DictTree` per shape of `retro_get_system_info` (a literal, a same-file `#define`, a macro in another file, a build define, a call) and a made-up `Spec` for each |
 
@@ -268,5 +271,5 @@ FEATURE 3 · WRITING                `reap plan` / `reap apply` (reap.settings)
 | `reap.appdata` | 1 | loading the settings list, the stored scans, the mappings, the cores' facts, the folder table, the models' facts and the shader facts; a shader preset as RetroArch loads it, from the pack or from a file on a device | `data/settings.json`, `data/apps/`, `data/cores/` (`load_core`), `data/folders.json` (`load_folders`), `data/models/` (`load_model`), `data/shaders/` (`load_shaders`) | for `reap-scan apps accept`, the stored scan (`save_stored`) and the mapping's one `reviewed` line (`save_reviewed`); for `reap-scan cores accept`, the core's facts (`save_core`); for `reap-scan folders import`, the folder table (`save_folders`); for `reap-scan models accept`, the models file (`save_model`); for `reap-scan shaders accept`, the shader facts (`save_shaders`) |
 | `reap.config` (already exists) | 2 | the settings, their overrides and raw keys, merged and validated | built-in data, `config.yaml`, `reap.appdata` | nothing |
-| `reap.scan` | 3 | the maintainer command `reap-scan`: release rules, git caches, scanners, the core scanner, the folder import, the model probe, the shader pack's reader, compare and accept | app and core source through `git`, a library layout file, a device, the pack resolver, RetroArch's APK through `reap.apk` | `data/apps/`, `data/cores/`, `data/folders.json`, `data/models/<profile>.json` (attached to its profile as `controller:` and `screen:` at load), `data/shaders/retroarch.json`; the caches under `var/sources/`, the downloaded APKs among them, and the probe sessions under `var/probes/` |
+| `reap.scan` | 3 | the maintainer command `reap-scan`: release rules, git caches, scanners, the core scanner, the folder import, the check against the built cores, the model probe, the shader pack's reader, compare and accept | app and core source through `git`, a library layout file, a device, the pack resolver, RetroArch's APK through `reap.apk`, the built cores through `reap.buildbot` | `data/apps/`, `data/cores/`, `data/folders.json`, `data/models/<profile>.json` (attached to its profile as `controller:` and `screen:` at load), `data/shaders/retroarch.json`; the caches under `var/sources/`, the downloaded APKs and cores among them, and the probe sessions under `var/probes/` |
 | `reap.access` | 3 | what an app can read and write by path on each volume of a device, and through its picker ([install.md](topics/install.md#by-volume)): predicted from its APK and the planned grants, or read from the device | `reap.apk`'s facts, `reap.device` (`dumpsys package`, `appops get`) | nothing |
 | `reap.settings` | 5 | `SettingsStep`: format handlers, encoders, wanted values, places, the controller mode, the files, the looks | the resolved config, `reap.appdata`, `reap.access`, the device, `state.json`, the apps and grants steps' plans | files and the controller switch on the device (a core's, a folder's or a system's file created where it isn't there, a shader preset whole), copies of your system files in the apps' folders, `state.json` (`settings`, `places`, `presets`), originals under `var/devices/<serial>/` |
diff --git a/docs/spec.md b/docs/spec.md
index 84deb77..e691a51 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -297,5 +297,6 @@ checked, and on which device.
     buildbot builds it from: its `library_name`, which RetroArch names the core's own folder and files after, the
     size and shape it draws each system at, and the core's own options, each with its choices and its default, as the
-    core's Android build has them. FinalBurn Neo, MAME 2003-Plus and NeoCD build their list of options as they run,
+    core's Android build has them. It then looks for each option's name in the built core reap installs, and stops where
+    one isn't there. FinalBurn Neo, MAME 2003-Plus and NeoCD build their list of options as they run,
     so theirs aren't read. PPSSPP's, Dolphin's, Flycast's, hakuX's and ARMSX2's scanners read their
     app's own size.
@@ -318,4 +319,5 @@ checked, and on which device.
   - a core's options file on a device holds one value for each option and says nothing of the other choices, so the
     choices come from the source;
+  - which options a core's Android build has is judged from its build files, and the built core shows whether that is right;
   - a preset or a parameter a RetroArch release renames is caught by a maintainer's scan, before a config that names
     it reaches a device.
diff --git a/docs/topics/retroarch.md b/docs/topics/retroarch.md
index 4e83e97..aaad43d 100644
--- a/docs/topics/retroarch.md
+++ b/docs/topics/retroarch.md
@@ -43,5 +43,6 @@ reap installs the core of every enabled system whose emulator is `retroarch`
 
 - **The index:** `.index-extended`, in the same folder, has one line per core: `<date> <crc32> <file>`,
-  for example `2026-10-12 052910a4 mednafen_psx_hw_libretro_android.so.zip`.
+  for example `2026-10-12 052910a4 mednafen_psx_hw_libretro_android.so.zip`. The date is the day the core was built, which
+  only `reap-scan` uses ([scanning.md](scanning.md#the-check-against-the-built-core)).
 - **What the CRC covers:** the CRC32 is of the **extracted `.so`**, not the zip. That matches how
   RetroArch's own updater checks a core (`tasks/task_core_updater.c`, the CRC32 of a core file). If
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 1871fef..18d7c78 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -580,4 +580,5 @@ compares the rest, and says nothing of those. With no stored facts, it gives the
 many systems and options. Two lines may follow that report no change: which options are declared with a default RetroArch
 can't use, and that a core's options aren't read.
+What [the check against the built core](#the-check-against-the-built-core) finds is a scanner problem or a line of its own.
 There's no `--reviewed`: a branch's head isn't a release. `accept` stores the facts at the branch's head, and replaces a
 stored file it can't read, saying so.
@@ -666,5 +667,5 @@ scanner problem:
 
 A person judges what a build defines, and code holds each judgement to its lines: one that matches nothing or two places is a
-scanner problem, and so is a name in a file that must not hold it. Where a makefile's variable decides, the line named is the
+scanner problem, and so is a name in a file that must not hold it. The built core then tests it (below). Where a makefile's variable decides, the line named is the
 last of its file that sets it, so a later one there that sets it again shows.
 
@@ -681,6 +682,33 @@ name `Set` or `Unset` settles. This fetches each tree's C files once, about 50 M
 changed.
 
-What isn't caught: a core that starts to change a list of choices as it runs, in a way none of the lines above shows. Nor
-does anything here look at a built core, so a wrong judgement about a build that its lines still agree with stands.
+What isn't caught: a core that starts to change a list of choices as it runs, in a way none of the lines above shows.
+
+### The check against the built core
+
+Which options a core has rests on what its `Options` says the build defines. An option's key is a text in the built core, so
+`reap-scan cores` downloads the arm64 core reap installs ([retroarch.md](retroarch.md#source)) and looks for each key in
+it, for `scan` and for `accept`. The build is the first the core has in `defaults.yaml`: the core's own name, or the `Spec`'s
+`build` (Mupen64Plus-Next's, for OpenGL ES 3). A key counts only as a whole text: `handy_frameskip` is also the start of
+`handy_frameskip_threshold`. A core whose options aren't read isn't downloaded.
+
+| what it finds | what follows |
+|---|---|
+| an option the build was judged to declare, whose key isn't in the core | a scanner problem: `accept` stores nothing |
+| none of a core's keys in it, where it has two or more | a scanner problem worded apart: the start the keys share is read wrong |
+| an option the build was judged not to declare (its row is in the list, under a condition that doesn't hold), whose key is in the core | a line for a person to act on, which neither fails the scan nor stops `accept`. A core may ask RetroArch for an option it doesn't declare; then `by_name` in its `Options` lists the key with the line that asks, which has to go on matching one place, and the scan says no more of it |
+| the core can't be had: the buildbot doesn't answer, or no longer lists the build | a scanner problem |
+
+**A wrong judgement, or a core older than its source?** The buildbot builds nightly, so an option added today isn't in today's
+core. Each finding says which it is, as far as it can be told:
+
+- the core holds the first seven characters of the commit read, as most do in their version: it isn't older, so a judgement
+  is wrong;
+- it doesn't, and the commit was made more than a day before the day the index gives the core: it isn't older, unless the
+  commit was pushed later than it was made. Mesen, Mesen-S, PokeMini, Stella and Virtual Jaguar hold no commit;
+- otherwise it may be older: scan again once the buildbot has built it.
+
+**It's evidence, and no proof.** A core may ask by name for an option its build doesn't declare, so a key that is there doesn't
+show the option is declared. And it says nothing of a condition around a choice, a label or a default, nor of a name whose
+settling changes no key.
 
 ### Apps with no public source
@@ -1205,5 +1233,5 @@ mapping wins, and the row is corrected from it. "Private" means adb can't write
 names, and refuses to run outside one. It writes reap's data there, never into an installed copy of
 reap. Its git caches go under `var/sources/` in the workspace, the APKs `shaders` downloads under
-`var/sources/apks/`, and probe sessions under `var/probes/`; `--workspace` sets the workspace as it does for `reap`
+`var/sources/apks/`, the built cores `cores` downloads under `var/sources/cores/`, the newest of each, and probe sessions under `var/probes/`; `--workspace` sets the workspace as it does for `reap`
 ([cli.md](cli.md#workspace)).
 
@@ -1211,5 +1239,5 @@ The report has these sections:
 
 - **Scanner problem:** fix the scanner. There's no comparison until it's fixed, but for a core's: where only its frames or
-  its options can't be read, the rest is still compared.
+  its options can't be read, the rest is still compared, and options the built core disagrees with are compared too.
 - **Broken:** a key a mapping uses has gone, or, with no stored scan yet, isn't in the scan; or one a by-hand route names
   has lost its label, its `menu_path` or its values. Give that
````

- [ ] **Step 2: Run** `pytest -q tests/test_docs_terms.py tests/test_architecture.py`. Expected: PASS.
- [ ] **Step 3: Commit** `docs: reap-scan cores checks each option against the built core`

### Task 2: The buildbot below the scanners, a build's day, a commit's time

**Files:** Create `src/reap/buildbot/__init__.py`. Move `src/reap/cores/index.py` and `fetch.py` into `src/reap/buildbot/` with
`git mv`. Modify `src/reap/cores/plan.py`, `sideload.py`, `step.py`, `src/reap/scan/gitcache.py`. Test
`tests/test_core_index.py`, `tests/test_scan_git.py`, and the imports of three more.

**Interfaces:** Produces `reap.buildbot.index`: all that `reap.cores.index` had, unchanged, and
`IndexCache.build(abi: str, build_id: str) -> tuple[str, str] | None` (CRC, day); `reap.buildbot.fetch.fetch_core`, unchanged;
`GitCache.committed(url: str, commit: str) -> datetime.datetime`, in UTC.

- [ ] **Step 1: Move the two files:** `mkdir -p src/reap/buildbot && git mv src/reap/cores/index.py src/reap/cores/fetch.py src/reap/buildbot/`.
  Then apply the test changes:

````diff
diff --git a/tests/test_core_fetch.py b/tests/test_core_fetch.py
index 41c6331..c462d6a 100644
--- a/tests/test_core_fetch.py
+++ b/tests/test_core_fetch.py
@@ -6,6 +6,6 @@ import zlib
 import pytest
 
-from reap.cores.fetch import fetch_core
-from reap.cores.index import core_url
+from reap.buildbot.fetch import fetch_core
+from reap.buildbot.index import core_url
 from reap.errors import CoreError, ReapError
 from reap.net import Http
diff --git a/tests/test_core_index.py b/tests/test_core_index.py
index d273c7b..84d213b 100644
--- a/tests/test_core_index.py
+++ b/tests/test_core_index.py
@@ -1,5 +1,5 @@
 import pytest
 
-from reap.cores.index import BUILDBOT, IndexCache, choose_build, parse_index
+from reap.buildbot.index import BUILDBOT, IndexCache, choose_build, parse_index
 from reap.errors import CoreError
 from reap.net import Http
@@ -35,4 +35,10 @@ def test_a_build_missing_from_the_index_is_skipped():
 
 
+def test_a_build_gives_its_crc_and_its_day():
+    cache = IndexCache(Http(transport=FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": INDEX})))
+    assert cache.build("arm64-v8a", "mupen64plus_next_gles3") == ("052910a4", "2026-10-12")
+    assert cache.build("arm64-v8a", "mupen64plus_next") is None
+
+
 def test_index_is_fetched_once_per_abi_per_run():
     web = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": INDEX})
diff --git a/tests/test_cores_commands.py b/tests/test_cores_commands.py
index f9f07ea..f09ae22 100644
--- a/tests/test_cores_commands.py
+++ b/tests/test_cores_commands.py
@@ -10,5 +10,5 @@ import reap.cores.step
 from reap import cli
 from reap.cores import sideload as sideload_module
-from reap.cores.index import BUILDBOT
+from reap.buildbot.index import BUILDBOT
 from reap.errors import DeviceError
 from reap.state import DeviceState
diff --git a/tests/test_plan_apply_commands.py b/tests/test_plan_apply_commands.py
index 3ad8529..8612159 100644
--- a/tests/test_plan_apply_commands.py
+++ b/tests/test_plan_apply_commands.py
@@ -8,5 +8,5 @@ import pytest
 from reap import cli
 from reap.config.builtin import load_builtin
-from reap.cores.index import BUILDBOT
+from reap.buildbot.index import BUILDBOT
 from reap.errors import DeviceError
 from reap.obtainium.link import SCRIPT
diff --git a/tests/test_scan_git.py b/tests/test_scan_git.py
index 3bb3b7a..fc357f6 100644
--- a/tests/test_scan_git.py
+++ b/tests/test_scan_git.py
@@ -1,2 +1,3 @@
+import datetime
 import re
 import shutil
@@ -205,4 +206,14 @@ def test_branch_gives_the_heads_commit_and_refuses_an_unknown_branch(tmp_path, u
 
 
+def test_committed_gives_when_a_commit_was_made_not_written(tmp_path, upstream):
+    _git(upstream, "commit", "--quiet", "--allow-empty", "--date=2001-02-03T04:05:06Z", "-m", "three")
+    url = upstream.as_uri()
+    cache = GitCache(tmp_path / "sources")
+    head = cache.branch(url, "main")
+    cache.fetch(url, "refs/heads/main", head)
+    assert cache.committed(url, head).timestamp() == int(_git(upstream, "show", "--no-patch", "--format=%ct", head))
+    assert cache.committed(url, head).utcoffset() == datetime.timedelta(0)
+
+
 def test_lines_holding_gives_the_lines_that_hold_a_text_and_downloads_nothing(tmp_path, upstream):
     (upstream / "c.TXT").write_bytes(b"one\r\nbee: \x00 and\rtwo\r\n")
````

- [ ] **Step 2: Run** `pytest -q tests/test_core_index.py tests/test_scan_git.py`. Expected: FAIL, with no `build` and no `committed`.
- [ ] **Step 3: Apply the code.** The first two diffs are against the files in their new place:

````diff
--- a/src/reap/buildbot/index.py
+++ b/src/reap/buildbot/index.py
@@ -13,13 +13,18 @@
 
 
-def parse_index(text: str) -> dict[str, str]:
-    crcs = {}
+def _entries(text: str) -> dict[str, tuple[str, str]]:
+    """Each file's CRC and the day it was built."""
+    entries = {}
     for line in text.splitlines():
         parts = line.split()
         # The CRC must be 8 hex digits: an error page served as a 200 can have 3-word lines too (nginx's 502 page has two).
         if len(parts) == 3 and _CRC32.fullmatch(parts[1]):
-            _date, crc, name = parts
-            crcs[name] = crc.lower()
-    return crcs
+            date, crc, name = parts
+            entries[name] = crc.lower(), date
+    return entries
+
+
+def parse_index(text: str) -> dict[str, str]:
+    return {name: crc for name, (crc, _date) in _entries(text).items()}
 
 
@@ -33,16 +38,23 @@
     def __init__(self, http: Http):
         self._http = http
-        self._by_abi: dict[str, dict[str, str]] = {}
+        self._by_abi: dict[str, dict[str, tuple[str, str]]] = {}
+
+    def _read(self, abi: str) -> dict[str, tuple[str, str]]:
+        if abi not in self._by_abi:
+            try:
+                entries = _entries(self._http.get(f"{BUILDBOT}/{abi}/.index-extended").text())
+            except NetError as exc:
+                raise CoreError(f"could not read the core index for {abi}: {exc}") from exc
+            if not entries:  # an error page served as a 200, say: no core is missing, the index is unreadable
+                raise CoreError(f"could not read the core index for {abi}: it lists no cores")
+            self._by_abi[abi] = entries
+        return self._by_abi[abi]
 
     def crcs(self, abi: str) -> dict[str, str]:
-        if abi not in self._by_abi:
-            try:
-                crcs = parse_index(self._http.get(f"{BUILDBOT}/{abi}/.index-extended").text())
-            except NetError as exc:
-                raise CoreError(f"could not read the core index for {abi}: {exc}") from exc
-            if not crcs:  # an error page served as a 200, say: no core is missing, the index is unreadable
-                raise CoreError(f"could not read the core index for {abi}: it lists no cores")
-            self._by_abi[abi] = crcs
-        return self._by_abi[abi]
+        return {name: crc for name, (crc, _date) in self._read(abi).items()}
+
+    def build(self, abi: str, build_id: str) -> tuple[str, str] | None:
+        """A build's CRC and the day it was built, as the index writes it; None for one it doesn't list."""
+        return self._read(abi).get(f"{build_id}{SUFFIX}.zip")
 
 
````

````diff
--- a/src/reap/buildbot/fetch.py
+++ b/src/reap/buildbot/fetch.py
@@ -10,5 +10,5 @@
 from pathlib import Path
 
-from reap.cores.index import core_url
+from reap.buildbot.index import core_url
 from reap.errors import CoreError, NetError
 from reap.net import Http
````

**Create `src/reap/buildbot/__init__.py`**

````python
"""The libretro buildbot's Android cores: the index, the choice of a build, and a checked download
(docs/topics/retroarch.md#source). The cores step installs them, and reap-scan checks what it read from source against them."""
````

````diff
diff --git a/src/reap/cores/plan.py b/src/reap/cores/plan.py
index 39c811e..2dbc5e6 100644
--- a/src/reap/cores/plan.py
+++ b/src/reap/cores/plan.py
@@ -6,5 +6,5 @@ from dataclasses import dataclass
 from typing import Collection
 
-from reap.cores.index import choose_build
+from reap.buildbot.index import choose_build
 
 CORE_CHANGES = ("install", "update")
diff --git a/src/reap/cores/sideload.py b/src/reap/cores/sideload.py
index 6c934e3..747a5d5 100644
--- a/src/reap/cores/sideload.py
+++ b/src/reap/cores/sideload.py
@@ -6,5 +6,5 @@ import time
 from pathlib import Path
 
-from reap.cores.index import SUFFIX
+from reap.buildbot.index import SUFFIX
 from reap.device.adb import DeviceLike
 from reap.errors import DeviceError
diff --git a/src/reap/cores/step.py b/src/reap/cores/step.py
index 6bfb8d2..c11cbf4 100644
--- a/src/reap/cores/step.py
+++ b/src/reap/cores/step.py
@@ -5,6 +5,6 @@ from __future__ import annotations
 from dataclasses import dataclass
 
-from reap.cores.fetch import fetch_core
-from reap.cores.index import IndexCache
+from reap.buildbot.fetch import fetch_core
+from reap.buildbot.index import IndexCache
 from reap.cores.plan import CORE_CHANGES, CorePlan, effective_record, plan_cores, wanted_cores
 from reap.cores.sideload import first_launch, sideload
diff --git a/src/reap/scan/gitcache.py b/src/reap/scan/gitcache.py
index 5357319..e6d4e8c 100644
--- a/src/reap/scan/gitcache.py
+++ b/src/reap/scan/gitcache.py
@@ -8,4 +8,5 @@ are fetched in one go.
 from __future__ import annotations
 
+import datetime
 import subprocess
 from pathlib import Path
@@ -64,4 +65,9 @@ class GitCache:
         raise ScanError(f"{url}: no branch {name}")
 
+    def committed(self, url: str, commit: str) -> datetime.datetime:
+        """When `commit`, already fetched, was made: its committer's date, which a push can follow by days."""
+        listed = self._git("--no-lazy-fetch", "rev-list", "--no-walk", "--timestamp", commit, cwd=self.repo_dir(url))  # "<seconds> <commit>", whatever git's config
+        return datetime.datetime.fromtimestamp(int(listed.split()[0]), datetime.timezone.utc)
+
     def fetch(self, url: str, ref: str, commit: str) -> str:
         """`commit`, which `ref` named when `tags` or `branch` listed it, fetched shallow and without file contents.
````

- [ ] **Step 4: Run** `pytest -q tests/test_core_*.py tests/test_cores_commands.py tests/test_plan_apply_commands.py tests/test_scan_git.py tests/test_architecture.py`.
  Expected: PASS. Then the whole suite.
- [ ] **Step 5: Commit** `buildbot: the core index and download, below the scanners, with a build's day`

### Task 3: The options a build leaves out

**Files:** Modify `src/reap/scan/coreoptions.py`, `src/reap/scan/corespecs.py`. Test `tests/test_scan_coreoptions.py`,
`tests/test_builtin_data.py`.

**Interfaces:** Produces `OptionsReading.left_out: dict[str, str]` (key to path:line), `Options.by_name: dict[str, tuple[Pin, ...]]`,
and `Spec.build: str | None`.

- [ ] **Step 1: Apply the tests**

````diff
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 9402f49..3a6522a 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -41,4 +41,9 @@ def test_only_mupen64plus_next_has_two_builds():
 
 
+def test_each_spec_names_the_build_a_target_model_gets():
+    cores = load_builtin().defaults["cores"]
+    assert {core: spec.build or core for core, spec in SPECS.items()} == {core: entry["builds"][0]["id"] for core, entry in cores.items()}
+
+
 def test_every_target_model_profile_has_controller_facts():
     profiles = {p["name"]: p for p in load_builtin().profiles}
diff --git a/tests/test_scan_coreoptions.py b/tests/test_scan_coreoptions.py
index 34b3c2c..52f78f9 100644
--- a/tests/test_scan_coreoptions.py
+++ b/tests/test_scan_coreoptions.py
@@ -115,4 +115,50 @@ def test_conditions_decide_rows_choices_defaults_and_parts_of_a_text():
 
 
+def test_the_options_the_build_leaves_out_are_named_with_their_lines():
+    rows = (
+        "#ifdef PSP\n" + row("core_psp") + "#else\n" + row("core_else") + "#endif\n"  # lines 5 to 9
+        '{\n#if defined(PSP)\n"core_low",\n#elif defined(HAVE_NET)\nPREFIX "net",\n#else\n"core_" "none",\n#endif\n'  # a key in each branch, lines 10 to 17
+        f'"A", NULL, NULL, NULL, NULL, {ON_OFF}, "off" }},\n'
+        "#ifndef HAVE_NET\n" + row("core_else") + "#if SHIFT\n" + row("core_deep") + "#endif\n#endif\n"  # one the build has elsewhere, and a condition in a branch not taken
+        + "#ifdef PSP\n{ NULL },\n#endif\n" + row()
+    )
+    found = read(file(rows, above='#define PREFIX "core_"'), JNI, flags={**NET, "SHIFT": Set((("Android.mk", "-DSHIFT=20"),), "20")})
+    assert list(found.options) == ["core_else", "core_net", "core_a"]
+    assert found.left_out == {"core_psp": "options.h:6", "core_low": "options.h:12", "core_none": "options.h:16", "core_deep": "options.h:22"}
+
+
+@pytest.mark.parametrize("left_out, found", [
+    ('#ifdef PSP\nROW\n#endif\n', ["core_whole"]),  # one name for a whole row
+    ('#ifdef PSP\n' + row().replace('"core_a"', 'PREFIX "x"') + '#endif\n', ["core_x"]),
+    ('#ifdef PSP\n' + row("core_x", label="NOT_FOR_THIS_BUILD") + row("core_y", label='"\\xC2 \ufffd"') + '#endif\n', ["core_x", "core_y"]),  # only the key has to be read
+    ('#ifdef HAVE_NET\n#ifdef PSP\n' + row("core_x") + '#endif\n#else\n' + row("core_y") + '#endif\n', ["core_x", "core_y"]),  # an #else after another #if has closed
+    (row("core_x").replace('"core_x"', '"core_x"\n#ifdef PSP\n"_psp"\n#endif\n'), ["core_x_psp"]),  # a key that goes on past a condition
+    (row("core_x").replace('"core_x"', '\n#ifdef PSP\n"core_p"\n#elif defined(HAVE_NET)\n"core_n"\n#else\n"core_o"\n#endif\n"_x"\n'), ["core_p_x", "core_o_x"]),
+    (row("core_x").replace('"core_x",', '\n#if defined(PSP)\n"core_p",\n#elif defined(HAVE_NET)\n"core_n",\n#endif\n'), ["core_p"]),  # with no #else, the text after it is no key
+    ('#ifdef PSP\n{ "core_p", "A",\n#else\n{ "core_o", "A",\n#endif\n' + row("core_x").split('"A", ')[1], ["core_p"]),  # a row each branch opens
+    ('#ifdef PSP\n{ NULL, "A" },\n{ "", "A" },\n#endif\n', []),
+], ids=["macro-row", "macro-key", "label", "nested", "tail", "branches", "no-else", "opened", "no-key"])
+def test_a_left_out_key_is_read_in_the_forms_a_row_takes(left_out, found):
+    above = f'#define PREFIX "core_" // {{\n#define ROW {row("core_whole").strip()}'
+    assert sorted(read(file(left_out + row(), above=above), JNI, flags=NET).left_out) == sorted(found)
+
+
+def test_a_left_out_key_that_cant_be_read_is_a_scanner_problem_that_says_so():
+    problem(r"options.h:6: PSP_KEY has no text this reader finds.* \(in a row the build leaves out", file("#ifdef PSP\n" + row().replace('"core_a"', "PSP_KEY") + "#endif\n" + row()), JNI, flags=NET)
+
+
+def test_a_row_lost_among_the_branches_is_a_scanner_problem():
+    problem("options.h:4: core_a not found again among the list's rows", file('#ifdef PSP\n{ "core_p",\n#endif\n' + row()), JNI, flags=NET)  # braces no build could close
+
+
+def test_a_name_the_core_only_asks_for_is_listed_with_its_line():
+    rows, files = "#ifdef PSP\n" + row("core_psp") + row("core_low") + "#endif\n" + row(), {**JNI, "core.c": '   var.key = "core_psp";\n'}
+    asks = (("core.c", r'^\s*var\.key = "core_psp";'),)
+    assert read(file(rows), files, flags=NET, by_name={"core_psp": asks}).left_out == {"core_low": "options.h:7"}
+    problem("core.c: .*, which core_psp being asked for by name rests on, matches nothing: find whether the core still asks", file(rows), {**files, "core.c": ""}, flags=NET, by_name={"core_psp": asks})
+    problem("options.h: core_a, which the core's Options says the build doesn't declare, is declared at options.h:9", file(rows), files, flags=NET, by_name={"core_a": asks})
+    problem("options.h: core_b, which the core's Options says the build doesn't declare, is in no row of the list", file(rows), files, flags=NET, by_name={"core_b": asks})
+
+
 def test_a_name_the_file_or_a_header_works_out_is_followed():
     gated = "#ifdef HAVE_CLOCK\n" + row("core_clock") + "#endif\n#if VR_ON\n" + row("core_vr") + "#endif\n" + row()
````

- [ ] **Step 2: Run** `pytest -q tests/test_scan_coreoptions.py tests/test_builtin_data.py`. Expected: FAIL, with no `left_out`, `by_name` or `build`.
- [ ] **Step 3: Apply the code**

````diff
diff --git a/src/reap/scan/coreoptions.py b/src/reap/scan/coreoptions.py
index 635d2ea..b5e1959 100644
--- a/src/reap/scan/coreoptions.py
+++ b/src/reap/scan/coreoptions.py
@@ -2,5 +2,5 @@
 (docs/topics/scanning.md#a-cores-options). One reader serves every core whose options are one list in the source, driven
 by the Options of its Spec (reap.scan.corespecs): the file the list is in, the headers it takes text from, and what the
-build defines.
+build defines. What it read is then looked for in the built core, by reap.scan.builtcore.
 
 The list is the one RetroArch takes, chosen by its C type. It's read as a compiler would: the lines the build compiles,
@@ -65,5 +65,6 @@ class Options:
     that no define does. `filled` says how the core fills an option's choices when it runs, by the option's key; a key
     ending in * stands for every option it starts. `passed` names each other file the sweep would stop on, or its
-    folder (ending in /), with why it doesn't count."""
+    folder (ending in /), with why it doesn't count. `by_name` holds each option the build doesn't declare whose name the
+    core still asks RetroArch for, so that the built core holds it, with the lines that ask."""
 
     file: str
@@ -72,4 +73,5 @@ class Options:
     filled: dict[str, Table | Open] = field(default_factory=dict)
     passed: dict[str, str] = field(default_factory=dict)
+    by_name: dict[str, tuple[Pin, ...]] = field(default_factory=dict)
 
 
@@ -77,9 +79,11 @@ class Options:
 class OptionsReading:
     """What was read: the options by key, the path:line of each, and the keys whose declared default is none of the
-    option's choices, or is left out, so that RetroArch starts them at the first."""
+    option's choices, or is left out, so that RetroArch starts them at the first. `left_out` gives the path:line of each
+    option the list has and the build doesn't declare, but for those of the Options' `by_name`."""
 
     options: dict[str, CoreOption]
     where: dict[str, str]
     first_choice: tuple[str, ...] = ()
+    left_out: dict[str, str] = field(default_factory=dict)
 
 
@@ -139,5 +143,5 @@ _NULL = ("NULL", "nullptr", "0")
 class _Token:
     kind: str  # text, name, null or the mark itself
-    text: str
+    text: str  # a text's with its escapes, for _unescaped
     line: int  # in the options file: a name's text counts at the line that uses it
 
@@ -251,7 +255,6 @@ class _Build:
     def tokens(self, lines: Iterable[tuple[int, str]]) -> Iterator[_Token]:
         """The tokens of some lines of the options file."""
-        file = self.sources[-1].file
         for number, line in lines:
-            yield from _tokens(line, number, f"{file}:{number}")
+            yield from _tokens(line, number)
 
     def spelled_out(self, tokens: Iterable[_Token], within: tuple[str, ...] = ()) -> Iterator[_Token]:
@@ -264,5 +267,5 @@ class _Build:
             if token.text in within:
                 raise ScanError(f"{where}: {token.text} stands for itself")
-            yield from self.spelled_out(_tokens(self._text(token.text, token.line, where), token.line, where), (*within, token.text))
+            yield from self.spelled_out(_tokens(self._text(token.text, token.line, where), token.line), (*within, token.text))
 
     def _text(self, name: str, number: int, where: str) -> str:
@@ -296,5 +299,5 @@ def _absent(tree: Tree, file: str, name: str) -> None:
 
 
-def _tokens(text: str, line: int, where: str) -> Iterator[_Token]:
+def _tokens(text: str, line: int) -> Iterator[_Token]:
     at = 0
     text = text.rstrip()
@@ -304,5 +307,5 @@ def _tokens(text: str, line: int, where: str) -> Iterator[_Token]:
         quoted, name, number, mark = found.groups()
         if quoted is not None:
-            yield _Token("text", _unescaped(quoted, where), line)
+            yield _Token("text", quoted, line)
         elif name in _NULL or number in _NULL:
             yield _Token("null", name or number, line)
@@ -359,5 +362,12 @@ def read_options(tree: Tree, options: Options) -> OptionsReading:
     lines = build.sources[-1].lines
     walk = compiled(lines, start - 1, len(lines) - 1, lambda expression, number: build.holds(source, expression, number), options.file, follows_file=True)
-    tokens = build.spelled_out(build.tokens((number, line[column:] if number == start else line) for number, line in walk))
+    end = start
+
+    def listed() -> Iterator[tuple[int, str]]:
+        nonlocal end  # the last line read is the list's
+        for end, line in walk:
+            yield end, line[column:] if end == start else line
+
+    tokens = build.spelled_out(build.tokens(listed()))
     read: dict[str, CoreOption] = {}
     where: dict[str, str] = {}
@@ -403,5 +413,54 @@ def read_options(tree: Tree, options: Options) -> OptionsReading:
     if unused := options.filled.keys() - filled:
         raise ScanError(f"{options.file}: declares no {', '.join(sorted(unused))}, which the core's Options says how the core fills")
-    return OptionsReading(read, where, tuple(sorted(first_choice)))
+    keys = dict(_keys(build, start, column, end))
+    if lost := read.keys() - keys.keys():
+        raise ScanError(f"{options.file}:{start}: {', '.join(sorted(lost))} not found again among the list's rows in every branch: teach _keys the row's form")
+    left_out = {key: f"{options.file}:{number}" for key, number in keys.items() if key not in read}
+    for key, pins in options.by_name.items():
+        held(tree, f"{key} being asked for by name", pins, "find whether the core still asks for it, and fix the core's Options")
+        if left_out.pop(key, None) is None:
+            raise ScanError(f"{options.file}: {key}, which the core's Options says the build doesn't declare, {f'is declared at {where[key]}' if key in read else 'is in no row of the list'}")
+    return OptionsReading(read, where, tuple(sorted(first_choice)), left_out)
+
+
+def _keys(build: _Build, start: int, column: int, end: int) -> Iterator[tuple[str, int]]:
+    """The key and line of each row of the list, in every branch of every condition. A branch begins as deep in braces as
+    the #if it belongs to, since the list has to be whole whichever the build takes."""
+    source = build.sources[-1]
+    depth, keys = 0, ()  # `keys`: what the key being read may be so far, by the branches it has passed; none outside a key
+    opened: list[tuple[int, tuple[str, ...], list[str], bool]] = []  # per open #if: the depth and `keys` it began with, the `keys` its branches gave, whether it has an #else
+    for number in range(start, end + 1):
+        line = source.lines[number - 1]
+        if found := _DIRECTIVE.match(line):
+            word = found[1]
+            if word in ("if", "ifdef", "ifndef"):
+                opened.append((depth, keys, [], False))
+            elif word in ("elif", "else"):
+                depth, began, given, _ = opened.pop()
+                opened.append((depth, began, [*given, *keys], word == "else"))
+                keys = began
+            elif word == "endif":
+                _, began, given, whole = opened.pop()
+                # with no #else the key may go on as it began, unless the branch ended it: a row whose key is in some branch needs one of them
+                keys = tuple(dict.fromkeys((*given, *keys, *(() if whole or not keys else began))))
+            continue
+        for raw in build.tokens([(number, line[column:] if number == start else line)]):
+            try:
+                tokens = list(build.spelled_out([raw])) if depth == 0 or keys else [raw]  # a name may stand for a key, or for a whole row
+                for token in tokens:
+                    if keys and token.kind == "text":
+                        keys = tuple(key + _unescaped(token.text, f"{source.file}:{number}") for key in keys)
+                        continue
+                    yield from ((key, number) for key in keys if key)
+                    keys = ()
+                    if token.kind == "{":
+                        depth += 1
+                        keys = ("",) if depth == 1 else ()
+                    elif token.kind == "}":
+                        depth -= 1
+                        if depth < 0:
+                            return
+            except ScanError as exc:
+                raise ScanError(f"{exc} (in a row the build leaves out, whose key is read to look for it in the built core)") from exc
 
 
@@ -452,7 +511,7 @@ def _braced(tokens: Iterator[_Token], file: str, start: int) -> list[_Field]:
             after = following()
         elif token.kind == "text":
-            text = token.text
+            text = _unescaped(token.text, f"{file}:{line}")
             while (after := following()).kind == "text":  # C joins neighbours
-                text += after.text
+                text += _unescaped(after.text, f"{file}:{after.line}")
             items.append(_Field(text, line))
         else:
@@ -517,5 +576,5 @@ def _table(tree: Tree, options: Options, table: Table) -> list[tuple[str, str |
         where = f"{table.file}:{token.line}"
         if row is not None and token.kind == "text":
-            row += token.text
+            row += _unescaped(token.text, where)
         elif row is not None:
             if not row or token.kind not in (",", "}"):
diff --git a/src/reap/scan/corespecs.py b/src/reap/scan/corespecs.py
index 18d056b..8743f12 100644
--- a/src/reap/scan/corespecs.py
+++ b/src/reap/scan/corespecs.py
@@ -20,5 +20,6 @@ class Spec:
     #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is. `native` holds, for
     each of reap's systems the core may run, how the frame it draws while a game runs is read. `options` says where the core's
-    own options are read, None for a core whose options no reader reads yet."""
+    own options are read, None for a core whose options no reader reads yet. `build` is the buildbot's name for the build
+    they're checked against, the first of the core's builds in defaults.yaml, where it isn't the core's own key."""
 
     repository: str
@@ -29,4 +30,5 @@ class Spec:
     native: dict[str, Frame | PerGame] = field(default_factory=dict)
     options: Options | None = None
+    build: str | None = None
 
 
@@ -464,4 +466,5 @@ _N64_SET = Options(
     },
     passed={"libretro-common/samples/": _SAMPLES},
+    by_name={f"mupen64plus-{name}": (("libretro/libretro.c", rf'^\s*var\.key = CORE_NAME "-{name}";'),) for name in ("EnableN64DepthCompare", "EnableShadersStorage")},
 )
 
@@ -684,4 +687,5 @@ SPECS: dict[str, Spec] = {
         )},
         options=_N64_SET,
+        build="mupen64plus_next_gles3",
     ),
     "neocd": Spec(
````

- [ ] **Step 4: Run** the same, and `tests/test_scan_cores.py tests/test_scan_cli.py`. Expected: PASS. Then the whole suite.
- [ ] **Step 5: Commit** `core options reader: the options a build leaves out, and those a core only asks for by name`

### Task 4: The check, in scan and accept

**Files:** Create `src/reap/scan/builtcore.py`, `tests/test_scan_builtcore.py`. Modify `src/reap/scan/cli.py`,
`tests/test_scan_cli.py`.

**Interfaces:** Consumes Task 2's `IndexCache.build`, `fetch_core` and `GitCache.committed`, and Task 3's `left_out` and
`Spec.build`. Produces `BuiltCore(build, day, data)` with `holds(key) -> bool`, `BuiltCores(http, folder).get(build) -> BuiltCore`,
and `check(read, core, commit, committed) -> Checked(problem, note)`.

- [ ] **Step 1: Write the tests**

**Create `tests/test_scan_builtcore.py`**

````python
"""A core's options against the built core. The cores here are a few bytes, never one of the buildbot's."""

import datetime
import zlib

import pytest

from reap.buildbot.index import BUILDBOT, core_url
from reap.errors import ScanError
from reap.net import Http
from reap.scan.builtcore import BuiltCore, BuiltCores, check
from reap.scan.coreoptions import OptionsReading
from tests.apkbuild import make_zip
from tests.fakenet import FakeWeb, Page

COMMIT = "abcdef0123456789"


def core(data, day=datetime.date(2026, 12, 25)):
    return BuiltCore("app", day, data)


def at(day, hour=12):
    return datetime.datetime(2026, 12, day, hour, tzinfo=datetime.timezone.utc)


def reading(*keys, left_out=()):
    return OptionsReading({}, {key: f"options.h:{number}" for number, key in enumerate(keys, 1)}, left_out={key: "options.h:90" for key in left_out})


def test_a_key_is_found_only_as_a_text_of_its_own():
    assert core(b"app_a\0").holds("app_a")
    assert core(b"\0Label\0app_a\0off\0").holds("app_a")
    assert core(b"\0\1app_a\0").holds("app_a")  # after a table of numbers, with no zero byte between
    assert not core(b"\0app_a_threshold\0").holds("app_a")
    assert not core(b"\0my_app_a\0my-app_a\0").holds("app_a")
    assert core(b"\0my_app_a\0app_a\0").holds("app_a")  # the first place it's in isn't the only one
    assert not core(b"\0app_a").holds("app_a")


def test_keys_that_are_all_there_and_left_out_ones_that_arent_say_nothing():
    found = check(reading("app_a", "app_b", left_out=["app_psp"]), core(b"\0app_a\0app_b\0"), COMMIT, at(20))
    assert (found.problem, found.note) == (None, None)


def test_a_key_the_core_lacks_is_a_problem_that_names_its_line():
    found = check(reading("app_a", "app_b", "app_c"), core(b"\0app_b\0"), COMMIT, at(20))
    assert found.note is None and found.problem.startswith("2 options not in the built core app (2026-12-25): app_a (options.h:1), app_c (options.h:3). ")


def test_a_key_that_only_ends_a_longer_text_is_said_to():
    problem = check(reading("app_a", "app_b", "app_c"), core(b"\0my_app_a\0app_c\0"), COMMIT, at(20)).problem
    assert "app_a (options.h:1, there only as the end of a longer text), app_b (options.h:2). " in problem


def test_every_key_missing_at_once_is_told_apart_as_a_wrong_start():
    found = check(reading("app_a", "app_b"), core(b"\0core_a\0core_b\0"), COMMIT, at(20))
    assert found.problem.startswith("none of the 2 options' names is in the built core app (2026-12-25), the first app_a (options.h:1). ") and "the start they share is read wrong" in found.problem
    renamed = check(reading("app_a", "app_b"), core(b"\0core_a\0core_b\0"), COMMIT, at(26)).problem  # today, in the source alone
    assert "scan again once the buildbot has built it, and if this stays, the start they share is read wrong" in renamed
    # a core's one option says nothing of a start
    assert check(reading("app_a"), core(b"\0"), COMMIT, at(20)).problem.startswith("1 option not in the built core")


def test_a_left_out_key_the_core_holds_is_for_a_person_and_no_problem():
    found = check(reading("app_a", left_out=["app_net", "app_psp"]), core(b"\0app_a\0app_net\0"), COMMIT, at(20))
    assert found.problem is None
    assert found.note.startswith("1 option the build was judged not to declare, and the built core app (2026-12-25) holds the name: app_net (options.h:90). ")
    assert "asks for it by name, and the Options lists it in `by_name`" in found.note


@pytest.mark.parametrize("data, committed, older", [
    (b"\0v1.2 abcdef0\0", at(26), False),  # the core names the commit, whatever the days say
    (b"\0v1.2 abcdef01\0", at(26), False),  # by a longer start of it
    (b"\0", at(23, 23), False),  # nightly after nightly has built this source
    (b"\0", at(24, 0), True),  # the index gives no hour, so the day before may be after the build began
    (b"\0", at(26), True),
    (b"\0v1.2 abcdef9\0", at(24), True),
    (b"\0c0abcdef0\0", at(26), True),  # the middle of another number isn't the commit
])
def test_a_finding_says_whether_the_core_may_be_older_than_the_source(data, committed, older):
    kept = check(reading("app_a"), core(data), COMMIT, committed).problem
    left_out = check(reading(left_out=["app_a"]), core(data + b"app_a\0"), COMMIT, committed).note
    for text in (kept, left_out):
        assert ("it may be older than the source: scan again once the buildbot has built it" in text) is older
        assert ("isn't older than the source: " in text) is not older


def test_a_commit_made_before_the_build_may_have_been_pushed_after_it():
    problem = check(reading("app_a"), core(b"\0"), COMMIT, at(20)).problem
    assert "The core doesn't hold abcdef0, the commit read, but that was made on 2026-12-20, before the core was built, so unless it was pushed later the core isn't older" in problem


def buildbot(data=b"\0app_a\0", day="2026-12-25", build="app"):
    crc = f"{zlib.crc32(data) & 0xFFFFFFFF:08x}"
    return FakeWeb({
        f"{BUILDBOT}/arm64-v8a/.index-extended": f"{day} {crc} {build}_libretro_android.so.zip\n",
        core_url("arm64-v8a", build): Page(make_zip({f"{build}_libretro_android.so": data})),
    })


def test_a_built_core_is_downloaded_once_and_kept(tmp_path):
    web = buildbot()
    assert BuiltCores(Http(transport=web), tmp_path).get("app") == core(b"\0app_a\0")
    assert BuiltCores(Http(transport=web), tmp_path).get("app") == core(b"\0app_a\0")
    assert [url.rpartition("/")[2] for url, _headers in web.requests] == [".index-extended", "app_libretro_android.so.zip", ".index-extended"]


def test_a_core_that_cant_be_had_is_a_scan_error(tmp_path):
    with pytest.raises(ScanError, match="the buildbot has no arm64-v8a build app2"):
        BuiltCores(Http(transport=buildbot()), tmp_path).get("app2")
    down = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": Page(status=503)})
    cores = BuiltCores(Http(transport=down), tmp_path)
    for build in ("app", "app2"):
        with pytest.raises(ScanError, match="could not read the core index for arm64-v8a: .*HTTP 503"):
            cores.get(build)
    assert len(down.requests) == 1  # one that hangs isn't waited for once per core
    gone = buildbot()
    gone.pages[core_url("arm64-v8a", "app")] = Page(status=404)
    with pytest.raises(ScanError, match="HTTP 404"):
        BuiltCores(Http(transport=gone), tmp_path / "gone").get("app")
    with pytest.raises(ScanError, match="the buildbot's index gives app the day 'yesterday', which isn't a date"):
        BuiltCores(Http(transport=buildbot(day="yesterday")), tmp_path).get("app")
    (tmp_path / "kept" / f"app-{zlib.crc32(b'x') & 0xFFFFFFFF:08x}.so").mkdir(parents=True)  # what the cache holds can't be read
    with pytest.raises(ScanError, match="app-.*so"):
        BuiltCores(Http(transport=buildbot(b"x")), tmp_path / "kept").get("app")
````

````diff
diff --git a/tests/test_scan_cli.py b/tests/test_scan_cli.py
index e051dc8..639b4b9 100644
--- a/tests/test_scan_cli.py
+++ b/tests/test_scan_cli.py
@@ -1,3 +1,4 @@
 from dataclasses import replace
+import datetime
 import io
 import json
@@ -20,9 +21,10 @@ from reap.scan import models
 from reap.scan.apps.native import Frame, PerGame, Read, Stated
 from reap.scan.cli import NOT_READ, main
-from reap.scan.coreoptions import Options
+from reap.scan.coreoptions import Options, Unset
 from reap.scan.cores import Spec
 from reap.scan.release import highest_tag
 from tests.fakenet import FakeWeb, Page
 from tests.fakes import FakeAdb, FakeDevice
+from tests.test_scan_builtcore import buildbot
 from tests.test_scan_shaderpack import CHAIN as SHADER_PACK, apk as shader_apk, web as shader_web
 from tests.test_scan_display import NOVA_DISPLAY
@@ -591,4 +593,8 @@ class BranchCache:
         return commit
 
+    def committed(self, url, commit):
+        assert commit in {f"{head}-head" for head in self.heads}
+        return datetime.datetime(2026, 12, 20, tzinfo=datetime.timezone.utc)
+
     def fetch_files(self, url, commit, paths):
         """Nothing to bring: read has every file."""
@@ -612,7 +618,8 @@ def core_source(name):
 
 
-def run_cores(tmp_path, cache, *argv, spec=CORE):
+def run_cores(tmp_path, cache, *argv, spec=CORE, web=None):
+    """`web` is the buildbot; without one, a request to it fails the test."""
     out, err = io.StringIO(), io.StringIO()
-    code = main(["--workspace", str(tmp_path), "cores", *argv], out=out, err=err, cache=cache, specs={"app": spec}, data=tmp_path / "data")
+    code = main(["--workspace", str(tmp_path), "cores", *argv], out=out, err=err, cache=cache, specs={"app": spec}, data=tmp_path / "data", http=Http(transport=web or FakeWeb({})))
     return code, out.getvalue(), err.getvalue()
 
@@ -715,12 +722,15 @@ def with_options(*keys, name="App", default="off"):
 
 
+BUILT = b"\0app_a\0app_b\0"
+
+
 def test_cores_scan_and_accept_carry_the_options(tmp_path):
     spec = replace(CORE, options=Options("options.h"))
-    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec)
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=buildbot(BUILT))
     assert code == 0 and out == 'app: accepted master (master-): library_name "App", with 2 options\n'
     assert sorted(load_core(tmp_path / "data" / "cores", "app").options) == ["app_a", "app_b"]
-    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec)
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b"), "scan", spec=spec, web=buildbot(BUILT))
     assert code == 0 and out.endswith("(master-)\n  No change.\n")
-    code, out, _err = run_cores(tmp_path, with_options("app_a", default="on"), "scan", spec=spec)
+    code, out, _err = run_cores(tmp_path, with_options("app_a", default="on"), "scan", spec=spec, web=buildbot(BUILT))
     assert code == 0  # a change isn't Broken
     assert out.endswith('  Gone (1):\n    option app_b (was "Label")\n  Changed (1):\n    option app_a: default "off" -> "on" (options.h:2)\n')
@@ -729,5 +739,5 @@ def test_cores_scan_and_accept_carry_the_options(tmp_path):
 def test_options_that_cant_be_read_stop_accept_and_leave_the_rest_of_the_report(tmp_path):
     spec = replace(CORE, options=Options("options.h"))
-    run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec)
+    run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec, web=buildbot(BUILT))
     now = with_options("app_a", "app_a", name="App2")
     code, out, _err = run_cores(tmp_path, now, "scan", spec=spec)
@@ -737,4 +747,32 @@ def test_options_that_cant_be_read_stop_accept_and_leave_the_rest_of_the_report(
 
 
+def test_an_option_the_built_core_lacks_stops_the_scan_and_accept(tmp_path):
+    spec = replace(CORE, options=Options("options.h"), build="app_gles3")
+    web = buildbot(b"\0app_a\0", build="app_gles3")
+    code, out, _err = run_cores(tmp_path, with_options("app_a", "app_b", name="App2"), "scan", spec=spec, web=web)
+    assert code == 1 and "  Scanner problem (1):\n    1 option not in the built core app_gles3 (2026-12-25): app_b (options.h:3). The core doesn't hold master-, the commit read, but that was made on 2026-12-20" in out
+    assert (tmp_path / "var" / "sources" / "cores").is_dir()
+    code, _out, err = run_cores(tmp_path, with_options("app_a", "app_b"), "accept", "app", spec=spec, web=web)
+    assert code == 1 and "reap-scan: error: 1 option not in the built core app_gles3" in err and not (tmp_path / "data" / "cores").exists()
+    # and so does a core that can't be had: the options are then checked by nothing
+    down = FakeWeb({url: Page(status=503) for url in web.pages})
+    code, out, _err = run_cores(tmp_path, with_options("app_a"), "scan", spec=spec, web=down)
+    assert code == 1 and "couldn't check the options against the built core: could not read the core index" in out
+    code, _out, err = run_cores(tmp_path, with_options("app_a"), "accept", "app", spec=spec, web=down)
+    assert code == 1 and "couldn't check the options against the built core" in err and not (tmp_path / "data" / "cores").exists()
+
+
+def test_a_left_out_option_the_built_core_holds_is_noted_by_scan_and_accept(tmp_path):
+    cache = with_options("app_a")
+    cache.heads["master"]["options.h"] = cache.heads["master"]["options.h"].replace("{ NULL },", '#ifdef PSP\n{ "app_b", "Label", NULL, NULL, NULL, NULL, { { "off", NULL }, { "on", NULL } }, "off" },\n#endif\n{ NULL },')
+    cache.heads["master"]["Android.mk"] = "\n"
+    spec = replace(CORE, options=Options("options.h", flags={"PSP": Unset(("Android.mk",))}))
+    code, out, _err = run_cores(tmp_path, cache, "accept", "app", spec=spec, web=buildbot(BUILT))
+    accepted, note = out.splitlines()
+    assert code == 0 and accepted.endswith("with 1 option") and "holds the name: app_b (options.h:4)" in note
+    code, out, _err = run_cores(tmp_path, cache, "scan", spec=spec, web=buildbot(BUILT))
+    assert code == 0 and out.endswith(f"  No change.\n{note}\n")
+
+
 def test_an_unknown_core_is_an_error(tmp_path):
     code, _out, err = run_cores(tmp_path, BranchCache({}), "scan", "nope")
````

- [ ] **Step 2: Run** `pytest -q tests/test_scan_builtcore.py tests/test_scan_cli.py`. Expected: FAIL, `No module named 'reap.scan.builtcore'`.
- [ ] **Step 3: Write the code**

**Create `src/reap/scan/builtcore.py`**

````python
"""The check of a core's options, as read from its source, against the built core reap installs
(docs/topics/scanning.md#the-check-against-the-built-core).

Which options a core's build declares rests on what a person judged of its build files. An option's key is a text in the
built core, so a key that is or isn't there tests that judgement. It's evidence and no proof: a core may ask RetroArch for
an option it doesn't declare, and the buildbot builds nightly, so its core may be older than the source. Each finding says
what its core shows of that."""

from __future__ import annotations

import datetime
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from reap.buildbot.fetch import fetch_core
from reap.buildbot.index import IndexCache
from reap.errors import ReapError, ScanError
from reap.net import Http
from reap.scan.compare import _count
from reap.scan.coreoptions import OptionsReading

ABI = "arm64-v8a"  # every target model's, and the one the Specs judge
_KEY_CHARACTER = re.compile(rb"[\w-]")


@dataclass(frozen=True)
class BuiltCore:
    """A core as the buildbot built it: the build's name, the day, and the file's bytes."""

    build: str
    day: datetime.date
    data: bytes

    def holds(self, key: str) -> bool:
        """Whether a key is a text of its own in the core. C ends a text with a zero byte, so a longer key that starts the
        same isn't it. Before it may be anything but a key's character: numbers can come first, not only another text."""
        text, at = key.encode() + b"\0", -1
        while (at := self.data.find(text, at + 1)) >= 0:
            if not _KEY_CHARACTER.match(self.data[at - 1:at]):
                return True
        return False

    def ends(self, key: str) -> bool:
        """Whether a key ends some text of the core, its own or a longer one's."""
        return key.encode() + b"\0" in self.data


class BuiltCores:
    """The buildbot's cores, each downloaded once and kept under `folder`, reap-scan's own, until the buildbot has a newer one."""

    def __init__(self, http: Http, folder: Path) -> None:
        self._http, self._folder = http, Path(folder)
        self._index = IndexCache(http)
        self._down = ""  # why the index can't be read: asked once, not again for each core of a scan

    def get(self, build: str) -> BuiltCore:
        if self._down:
            raise ScanError(self._down)
        try:
            listed = self._index.build(ABI, build)
        except ReapError as exc:
            self._down = str(exc)
            raise ScanError(self._down) from exc
        if listed is None:
            raise ScanError(f"the buildbot has no {ABI} build {build}")
        crc, written = listed
        try:
            day = datetime.date.fromisoformat(written)
        except ValueError as exc:
            raise ScanError(f"the buildbot's index gives {build} the day {written!r}, which isn't a date") from exc
        try:
            return BuiltCore(build, day, fetch_core(self._http, self._folder, ABI, build, crc).read_bytes())
        except (ReapError, OSError) as exc:
            raise ScanError(str(exc)) from exc


@dataclass(frozen=True)
class Checked:
    """What the check found: `problem` stops the scan, and `note` is for a person to look at."""

    problem: str | None = None
    note: str | None = None


def check(read: OptionsReading, core: BuiltCore, commit: str, committed: datetime.datetime) -> Checked:
    """Every option the build was judged to declare is looked for in the built core, and every one it was judged not to.
    `commit` is the source's, and `committed` when it was made."""
    problem = note = None
    missing = {
        key: f"{where}, there only as the end of a longer text" if core.ends(key) else where
        for key, where in read.where.items() if not core.holds(key)
    }
    if missing:
        what = f"{_count(len(missing), 'option')} not in the built core {core.build} ({core.day}): {_listed(missing.items())}"
        wrong = "a name the Options settles is settled wrong, or the list read isn't the one built"
        if len(missing) == len(read.where) > 1:
            what = f"none of the {len(missing)} options' names is in the built core {core.build} ({core.day}), the first {_listed([next(iter(missing.items()))])}"
            wrong = "the start they share is read wrong, or this isn't the core's build"
        problem = f"{what}. {_lag(core, commit, committed, wrong)}"
    unlisted = [(key, where) for key, where in read.left_out.items() if core.holds(key)]
    if unlisted:
        wrong = "the core asks for it by name, and the Options lists it in `by_name` with the line, or a name the Options settles is settled wrong"
        note = (
            f"{_count(len(unlisted), 'option')} the build was judged not to declare, and the built core {core.build} ({core.day}) holds the name: {_listed(unlisted)}. "
            f"{_lag(core, commit, committed, wrong)}"
        )
    return Checked(problem, note)


def _listed(keys: Iterable[tuple[str, str]]) -> str:
    return ", ".join(f"{key} ({where})" for key, where in keys)


def _lag(core: BuiltCore, commit: str, committed: datetime.datetime, wrong: str) -> str:
    """Whether the core may be older than the source, and what follows. Most cores hold the start of the commit they were built
    from, in their version, which settles it. For another, the day it was built is weaker evidence: the index gives no hour, so
    a day either way counts, and a commit can be pushed long after it was made."""
    short, day = commit[:7], committed.date()
    if re.search(rb"(?<![0-9a-f])" + short.encode(), core.data):
        return f"The core holds {short}, the commit read, so it isn't older than the source: {wrong}"
    if day < core.day - datetime.timedelta(days=1):
        return f"The core doesn't hold {short}, the commit read, but that was made on {day}, before the core was built, so unless it was pushed later the core isn't older than the source: {wrong}"
    return f"The core doesn't hold {short}, the commit read, which was made on {day}, so it may be older than the source: scan again once the buildbot has built it, and if this stays, {wrong}"
````

````diff
diff --git a/src/reap/scan/cli.py b/src/reap/scan/cli.py
index 9016105..0bafc43 100644
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -19,5 +19,7 @@ from reap.scan import cores, folders, models, shaderpack
 from reap.scan.apps import SCANNERS
 from reap.scan.apps.native import read_natives
+from reap.scan.builtcore import BuiltCores, Checked, check
 from reap.scan.compare import Report, _count, compare, reproduce
+from reap.scan.coreoptions import OptionsReading
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, tag_release
@@ -121,7 +123,8 @@ def main(
         if args.part == "cores":
             specs = cores.SPECS if specs is None else specs
+            built = BuiltCores(http or Http(), workspace.var / "sources" / "cores")
             if args.action == "accept":
-                return _accept_core(args.core, specs, cache, data_dir / "cores", out, err)
-            return _scan_cores(args.cores or sorted(specs), specs, cache, data_dir / "cores", out)
+                return _accept_core(args.core, specs, cache, built, data_dir / "cores", out, err)
+            return _scan_cores(args.cores or sorted(specs), specs, cache, built, data_dir / "cores", out)
         apps_dir = data_dir / "apps"
         if args.action == "accept":
@@ -246,5 +249,16 @@ def _spec(specs: dict[str, cores.Spec], core: str) -> cores.Spec:
 
 
-def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, cores_dir: Path, out: TextIO) -> int:
+def _against_built(core: str, spec: cores.Spec, read: OptionsReading | None, cache: Any, built: BuiltCores, commit: str) -> Checked:
+    """The options read, checked against the core the buildbot built. A core that can't be had is a problem too: options
+    nobody checked aren't accepted. A core whose options aren't read has nothing to check, and isn't downloaded."""
+    if read is None:
+        return Checked()
+    try:
+        return check(read, built.get(spec.build or core), commit, cache.committed(spec.repository, commit))
+    except ScanError as exc:
+        return Checked(f"couldn't check the options against the built core: {exc}")
+
+
+def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, cores_dir: Path, out: TextIO) -> int:
     """Each core's facts at the head of its branch, reported against its stored facts, as _scan reports an
     app's: a scanner problem or a failed fetch fails the run; a changed fact doesn't. What was read is still compared when
@@ -278,5 +292,7 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, core
                 problems.append(str(exc))
             report = cores.compare(core, release, stored, name, where, natives, read)
-            report.problems += problems
+            checked = _against_built(core, spec, read, cache, built, commit)
+            report.problems += problems + ([checked.problem] if checked.problem else [])
+            report.notes += [checked.note] if checked.note else []
         if spec.options is None:
             report.notes.append(NOT_READ)
@@ -286,5 +302,5 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, core
 
 
-def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, cores_dir: Path, out: TextIO, err: TextIO) -> int:
+def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, built: BuiltCores, cores_dir: Path, out: TextIO, err: TextIO) -> int:
     """The facts at the head of the core's branch into data/cores/<core>.scan.json. Nothing a mapping uses can
     break, so only a scanner problem or a failed fetch stops it; a stored file it can't read is replaced, and says so."""
@@ -301,10 +317,14 @@ def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, cores_dir:
     native = {system: reading.native for system, reading in read_natives(tree, spec.native).items()}
     read = cores.options(tree, spec)
+    checked = _against_built(core, spec, read, cache, built, commit)
+    if checked.problem:
+        raise ScanError(checked.problem)
     options = read.options if read else None
     appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name, native, options))
     counts = " and ".join(_count(len(facts), word) for facts, word in ((native, "system"), (options, "option")) if facts)
     print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}{f', with {counts}' if counts else ''}", file=out)
-    if spec.options is None:
-        print(f"  {NOT_READ}", file=out)
+    for note in (NOT_READ if spec.options is None else None, checked.note):
+        if note:
+            print(f"  {note}", file=out)
     return 0
 
````

- [ ] **Step 4: Run** the same and `tests/test_architecture.py`. Expected: PASS. Then the whole suite on both Pythons.
- [ ] **Step 5: Commit** `reap-scan cores: each core's options checked against the built core`

### Task 5: The scan, the review and the record

**Files:** Modify `tasks/2026-12-25-core-options-built-check.md`, `tasks/backlog.md`. The session that wrote this plan does it.

- [ ] **Step 1: Scan all 24 cores** over the network, in five groups at once. Expected: exit 0, no scanner problem and no finding but
  any a source that moved since explains.
- [ ] **Step 2: An independent review** of the branch by a fresh Opus agent, and its fixes.
- [ ] **Step 3: The suite** on 3.13 and 3.11.
- [ ] **Step 4: The backlog and the task file.** Settle piece 1's "until it's built" line and piece 2's part of the two lines that name
  it; add what is left. Say which of piece 1's judgements the built cores confirmed, and which no key can test.
- [ ] **Step 5: Commit** `core options piece 2 record: the run, and the backlog lines it settles and leaves`

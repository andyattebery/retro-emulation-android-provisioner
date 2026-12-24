# Shader Plan S1, RetroArch's Scanner: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking. The session that wrote the plan builds it on this branch; one fresh
> Opus subagent reviews the whole branch at the end. Any subagent runs on Opus.

**Goal:** `reap-scan apps` reads, for RetroArch, where its automatic shader presets are and when it loads one, where
the shaders its APK brings are unpacked, and the defaults its Android build compiles where the source sets them under
`#if`.

**Architecture:** Three additions to `reap.scan.apps.retroarch`, each read from the spot the source states it and
failing when that spot moves. The Android build's defines come from `Android.mk`, and a new shared reader in
`scan/apps/cpp.py` decides a `#if` by C's rules. Two words join the stored scan's closed vocabulary in `reap.appdata`.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest, `git` 2.45+ (maintainers only).

**Spec:** section 2 of `plans/2026-12-24-display-shaders-design.md` ("the design"), approved 2026-12-24, with its
section 1 for what RetroArch does. It is on branch `claude/display-shaders-design-8180d0` (`14b26f2`) until that
merges: `git show claude/display-shaders-design-8180d0:plans/2026-12-24-display-shaders-design.md`.

**Not in this plan:** anything in `reap.settings`, `reap.config` or the mappings; the shader facts file (S2);
`display.shader` (S3). No device is used.

**Status: approved 2026-12-24** ("Build it"), with A for the bundled shaders' path ("`shaders` (Recommended)"). The
run's record is `tasks/2026-12-24-shader-s1-retroarch-scanner.md`.

**Run 2026-12-24,** all six tasks. What the run and its review changed from the text below, which is otherwise left
as approved:
- `_build_defines` also takes `Application.mk`, and `build.gradle`'s `ndkBuild` blocks may hold only `Android.mk`'s
  path and `arguments` that set nothing; the makefile reader cuts comments, reads `export`, and refuses a second
  `else` and a `DEFINES` set again.
- The preset reader holds each function to what it does (`_pinned`), not to tokens: each try's `return`, the
  arguments' order, the early `return NULL`, Slang among the kinds tried.
- Of a key's two `SETTING_` lines the compiled one gives the default, so `video_fullscreen_x` and `_y` gained `0`:
  108 keys' defaults changed in all, not 106.
- `TOOLCHAIN` also holds `linux` and `unix`.
- A shipped-data test in `tests/test_settings_places.py` gained the three scoped presets. The two readers that aren't obvious (the `Android.mk` reader and the `#if`
reader) were tried in the session's scratchpad on the files at `v1.22.2`; the numbers below are from that.

## Decided by the user, 2026-12-24: A

**Where the bundled shaders are.** The design stores `shaders/shaders_slang` and says it is read from
`frontend/drivers/platform_unix.c:1636-1637`. That line says `shaders` only:

```c
fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SHADER], app_dir,
      "shaders", sizeof(g_defaults.dirs[DEFAULT_DIR_SHADER]));
```

`shaders_slang` is the folder inside the APK (`assets/shaders/shaders_slang`), which is plan S2's `root`. In RetroArch's
tree the word is in one place, the Online Updater (`menu/cbs/menu_cbs_ok.c:5296`), joined there to the folder
`video_shader_dir` holds, which is not where the bundled copy goes once you set that key.

| | stored | cost |
|---|---|---|
| **A, recommended** | `"path": "shaders"`, as the source has it. S3 adds what is below it from S2's `root`, less `assets/` | the stored path isn't the design's; S3 joins two facts and checks that the `root` starts with `assets/shaders/` |
| B | `"path": "shaders/shaders_slang"`, the second half read from the updater's line | one more file read (9,400 lines) for one word, and a line about the updater's folder stands in for the bundled one |
| C | `"path": "shaders/shaders_slang"`, the second half typed in the scanner | a fact about the APK typed by hand |

The plan below is written for A. B changes one reader and one test in Task 4.

## Decided here

1. **Which names a `#if` counts as defined.** Three sources, in this order:
   - a name `Android.mk` passes with `-D` in a branch the arm64 build takes (92 names at `v1.22.2`): defined;
   - five names the NDK's compiler defines for arm64, stated in the scanner (`__ANDROID__`, `__aarch64__`,
     `__linux__`, `__linux`, `__ARM_ARCH`): defined;
   - any other name: not defined. But one that starts with `_` (a compiler's or a system's own) must be one the
     scanner knows, as another target's (31 names, such as `_WIN32` and `__APPLE__`) or as one `Android.mk` passes for
     another ABI; else the scan fails. No build file can say what a compiler defines, so those are never guessed.
2. **A name `Android.mk` passes only under a condition the reader can't follow** (`GIT_VERSION`, set from a shell
   command) fails the scan if a `#if` ever asks for it. None does today.
3. **The `#if` reader is shared,** `if_holds` in `scan/apps/cpp.py`. PPSSPP's, ES-DE's, Dolphin's and Flycast's scanners
   keep their own; moving them is the backlog's (2026-12-22 flycast plan).
4. **Only `video_driver`'s default is read from its `#if` chain.** The other drivers (`audio_driver`, `input_driver`
   and twelve more) are set the same way and stay without a default until a setting needs one.
5. **`#if` is followed for defaults only.** 88 of the 796 `SETTING_` lines in `configuration.c` sit under a `#if` the
   Android build doesn't take, and stay keys as they are today. Dropping them is its own change: `network_cmd_enable` is among
   them by `HAVE_COMMAND`, which `Android.mk` doesn't pass and a header may define; this plan doesn't trace that.
6. **The Vulkan condition is read from both Android contexts:** the Vulkan one must set the Slang flag, and the EGL one
   must not. If the OpenGL ES context ever takes Slang presets, the scan fails instead of keeping a condition that has
   become too narrow.

## The pieces

```
 pkg/android/phoenix-common/jni/Android.mk ─ _build_defines ─► the names the arm64 build passes with -D
 pkg/android/phoenix/build.gradle (the flavor's ABIs) ──┘                 │
                                                                           ▼
                                                    cpp.if_holds: does this #if hold?  (new, shared)
                                                                           │
 config.def.h ── _defaults ── only the lines the build compiles ───────────┤──► keys' defaults
 configuration.c ─ _video_driver ─ the VIDEO_DEFAULT_DRIVER chain, its name┘
 gfx/video_shader_parse.c ─┐
 android_vk_ctx.c ─────────┼─ _presets ──► game_preset, content_folder_preset, core_preset, global_preset
 android_ctx.c ────────────┘
 frontend/drivers/platform_unix.c, UserPreferences.java ─ _bundled_shaders ──► bundled_shaders
```

| file | change |
|---|---|
| `src/reap/appdata/scan.py` | `FORMATS` gains `shader_preset`; `KEYS_FROM` gains `shaders` |
| `src/reap/scan/apps/cpp.py` | `if_holds` (new); the module docstring names who uses what |
| `src/reap/scan/apps/retroarch.py` | `_build_defines`, `_condition_in`, `_defaults` over compiled lines, `_video_driver`, `_presets`, `_bundled_shaders`; `BEYOND` |
| `src/reap/data/apps/retroarch.scan.json` | accepted again: 5 more places, 106 keys' defaults change |
| `tests/test_scan_cpp.py`, `tests/test_scan_retroarch.py`, `tests/test_appdata.py` | their tests |
| `docs/topics/scanning.md`, `docs/architecture.md` | the two words, RetroArch's presets among the cases, how its defaults are read, one triage row; the `cpp` row |

## What the stored scan gains

```json
"bundled_shaders": {"kind": "folder", "at": [{"base": "private", "path": "shaders", "when": "always"}], "moved_by": []},
"content_folder_preset": {"kind": "file", "format": "shader_preset", "keys_from": "shaders", "takes": "all", "scope": "content_folder", "layering": "first", "at": [{"base": "config", "path": "{library_name}/{content_folder}.slangp", "when": "key", "if": [{"file": "retroarch.cfg", "key": ["video_shader_enable"], "is": "true"}, {"file": "retroarch.cfg", "key": ["auto_shaders_enable"], "is": "true"}, {"file": "retroarch.cfg", "key": ["video_driver"], "is": "vulkan"}]}], "moved_by": []},
"core_preset":   the same, with {library_name}/{library_name}.slangp and scope core
"game_preset":   the same, with {library_name}/{game}.slangp and scope game
"global_preset": the same, with global.slangp, no scope and no layering
```

| new word | holds | same point of view as |
|---|---|---|
| `format: shader_preset` | RetroArch's preset syntax: `#reference` lines, then `name = "value"` lines | the other formats: a file's syntax |
| `keys_from: shaders` | its keys are the parameters of the shaders it loads, listed in other stored facts | `cores`: keys listed in other stored facts |

And three keys' defaults, each from the lines the Android build compiles:

| key | default | from, at `v1.22.2` |
|---|---|---|
| `video_shader_enable` | `false` | `config.def.h:497-502`: `DEFAULT_SHADER_ENABLE` is true under `RARCH_CONSOLE`, which `Android.mk` doesn't pass |
| `video_smooth` | `false` | `config.def.h:476-481`: true on a list of nine consoles |
| `video_driver` | `gl` | `configuration.c:417-497`: the chain reaches `HAVE_OPENGL \|\| HAVE_OPENGLES` (`:439-440`) before `HAVE_VULKAN` (`:445`); `:1080-1081` names `VIDEO_GL` `gl`; `:2816` and `:2922-2925` give it to `video_driver` |

**103 other keys change with them.** 59 gain a default they lacked because their macro is defined once per platform
(`menu_linear_filter` `false`, `video_threaded` `false`, `audio_out_rate` `48000`). 44 lose one: their macro is defined
once, under a `#if` the Android build doesn't take (`audio_wasapi_exclusive_mode`, `switch_oc`, `bottom_font_enable`),
and all 44 are keys whose own `SETTING_` line the Android build doesn't compile either. None of the 7 keys RetroArch's
mapping writes changes, nor any key a place's condition names, so no `plan` changes. Task 5 reviews all 103.

## What RetroArch does, re-read

Every line below was read again at `69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576` in the source cache on 2026-12-24.

- `gfx/video_shader_parse.c:2843-2927`, `video_shader_load_auto_shader_preset`: `dirs[0] = menu_config_directory`
  (`:2881`); in each folder four tries in this order, each returning at the first file found: `core_name, game_name`
  (`:2893-2898`), `core_name, content_dir_name` (`:2901-2906`), `core_name, core_name` (`:2910-2915`), `NULL, "global"`
  (`:2918-2923`).
- `:2773-2819`, `video_shader_load_shader_preset_internal`: tries only the types the context's flags hold (`:2794`),
  joining folder, core name, name and `video_shader_get_preset_extension(types[i])` (`:2799-2803`), or folder and name
  where there is no core name (`:2810-2811`).
- `:2397-2413`, `video_shader_get_preset_extension`: `RARCH_SHADER_SLANG` is `".slangp"`, `RARCH_SHADER_GLSL` `".glslp"`.
- `:3077-3134`, `video_shader_get_current_shader_preset`: `if (!video_shader_enable) return NULL;` (`:3089-3090`),
  `if (auto_shaders_enable)` (`:3119`) around the call (`:3121-3126`), which passes
  `settings->paths.directory_menu_config`.
- `gfx/drivers_context/android_vk_ctx.c:239-248`: sets `GFX_CTX_FLAGS_SHADERS_SLANG` under `HAVE_SLANG` and
  `HAVE_SPIRV_CROSS`. `android_ctx.c:264-273`: sets `GFX_CTX_FLAGS_SHADERS_GLSL` under `HAVE_GLSL`, and nothing else.
- `frontend/drivers/platform_unix.c:1590-1600`: `app_dir` is the launcher's `DATADIR` extra. `:1636-1637`: the shaders
  folder is `app_dir` joined with `"shaders"`.
- `UserPreferences.java:124-148`: the launcher writes `bundle_assets_dst_path` as `ctx.getApplicationInfo().dataDir`.
- `pkg/android/phoenix-common/jni/Android.mk`: `-D` names under `ifeq` on `TARGET_ARCH`, `TARGET_ARCH_ABI`, `GLES`,
  `HAVE_VULKAN` (`:= 1`, `:9`) and others; `GIT_VERSION := $(shell …)` (`:21`). Neither `Application.mk` nor
  `build.gradle` (`arguments "-j…"`, `:38`) sets `GLES`. The `aarch64` flavor's `abiFilters` are `'arm64-v8a',
  'x86_64'` (`build.gradle:60`).

## Enforced by code, or convention

| | |
|---|---|
| the preset places, their order and their three conditions | code: the scanner reads them and fails when its tokens move |
| the bundled shaders' folder | code, the same |
| a default under `#if` is the Android build's | code, for what `Android.mk` passes and for names starting with `_` |
| a macro RetroArch's own headers define for themselves | nothing: it reads as not defined. Task 5 reads through the names that decide a changed default (65 for the 59 gained), once |
| a variable the libretro buildbot passes to `ndk-build` on its command line | nothing: no file in the tree shows it. `GLES` is the one that would matter (`menu_shader_pipeline`) |
| the three wanted defaults are `false`, `false` and `gl` | Task 5's check at `accept`, once; after that a change shows in the scan's report |

## Global Constraints

- Python ≥ 3.11; no dependency beyond PyYAML; every file read or written as `encoding="utf-8"`.
- **Every fact comes from the scanner.** Nothing edits `retroarch.scan.json` by hand: `reap-scan apps accept` writes it.
- **No format number moves:** `FORMAT` stays `5`.
- Nothing under `src/reap/settings/` or `src/reap/config/` changes, and no mapping.
- `docs/` holds current facts only. In `scanning.md`, edit only the stored scan's vocabulary, RetroArch's own lines and
  the triage table: display plan 4 edits the same file.
- A new schema value shares the point of view of its field's existing values.
- Run both before each commit: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- A commit message is a subject line only. Never merge, push or rebase.
- `reap-scan` runs with `--workspace /Users/andy/Projects/retro-emulation-android-provisioner`, so it uses the main
  checkout's source cache and writes into this checkout.

## Review Focus

- **A `#if` over two lines** (a trailing `\`) is a scanner problem, never half an expression: Task 2.
- **`defined(X) && X == Y` with `X` not defined** is false, though C makes `X == Y` true there: Task 2.
- **`Android.mk` grows a conditional the reader doesn't follow** (`ifdef`, `else ifeq`): a scanner problem naming the
  line, not a define silently kept or dropped: Task 3.
- **A `DEFAULT_` macro the build compiles twice** has no default, as today: Task 3.
- **The four tries in another order, or a fifth:** a scanner problem, since `layering: first` rests on the order: Task 4.

## Before Task 1

- [ ] **Check nothing moved:** `uv run reap-scan --workspace /Users/andy/Projects/retro-emulation-android-provisioner
  apps scan retroarch` says `retroarch v1.22.2 (69a4f0e) against the stored scan (v1.22.2)` and `No change.` If a newer
  tag is out, stop: `accept` would bring that release's changes with the scanner's, and the user decides how.
- [ ] **Backlog lines that touch these files:**
  - 2026-12-22 flycast plan, the three private `#if` readers and two enum readers: stays; Task 6 adds that `if_holds`
    is the shared one to move them to.
  - 2026-12-23 docs pass, `scan/apps/cpp.py`'s stale docstring: Task 2 fixes it and Task 6 drops the line.
  - 2026-12-22 dolphin plan, `strip_comment` and a C++ `'"'`: untouched, stays.
  - 2026-12-22 display research, "RetroArch's stored scan has no place for a shader preset … no default for
    `video_shader_enable`, `video_smooth` or `video_driver`": this plan does all but `aspect_ratio_index`'s values. The
    design's branch has already replaced the line with its own for S1; Task 6 says what is left of both.

---

### Task 1: The two words

**Files:**
- Modify: `src/reap/appdata/scan.py` (`FORMATS`, `KEYS_FROM`)
- Modify: `docs/topics/scanning.md` (Places: the formats sentence, the `keys_from` bullet, the sentence on which
  scoped places the settings step writes)
- Test: `tests/test_appdata.py`

**Interfaces:**
- Produces: `Place("file", format="shader_preset", keys_from="shaders", takes="all", …)` builds, and `Facts` accepts it.

- [ ] **Step 1: Write the failing test** in `tests/test_appdata.py`

```python
def test_a_shader_preset_takes_the_shaders_parameters():
    preset = Place(
        "file", format="shader_preset", keys_from="shaders", takes="all", scope="core", layering="first",
        at=(Alternative("data", "{library_name}/{library_name}.slangp"),),
    )
    data = Place("folder", purpose="data", at=(Alternative("shared", "App"),))
    facts = Facts(Build("a.b", None, None), "1", {"data": data, "core_preset": preset}, None, ())
    assert place_json(facts.places["core_preset"])["keys_from"] == "shaders"
    with pytest.raises(ValueError, match="keys_from shader isn't another file place"):
        Facts(Build("a.b", None, None), "1", {"data": data, "core_preset": replace(preset, keys_from="shader")}, None, ())
    with pytest.raises(ValueError, match="the stored scan takes core_preset's keys from shaders"):
        Facts(Build("a.b", None, None), "1", {"data": data, "core_preset": preset}, None, (Key("core_preset", ("sat",), "float"),))
```

- [ ] **Step 2: Run it:** `uv run pytest tests/test_appdata.py -q -k shader_preset`. Expected: FAIL, `format must be
  one of …`.
- [ ] **Step 3: Add the words.** `FORMATS` ends `…, "flycast_mapping", "shader_preset")`; `KEYS_FROM = ("own", "cores",
  "shaders")`. Nothing else in `reap.appdata` changes: `_LINE_FORMATS` is the formats reap has a handler for, and it
  has none for this one.
- [ ] **Step 4: The docs.** In `scanning.md`'s Places: `shader_preset` joins the formats (RetroArch's shader preset:
  `#reference` lines naming other presets, then `name = "value"` lines; reap has no handler for it); `shaders` joins
  `keys_from` (the parameters of the shaders the preset loads; reap holds no facts of them yet); RetroArch's shader
  presets join the list of scoped places the settings step doesn't write.
- [ ] **Step 5: Run the suite on both Pythons.** `tests/test_settings_formats.py`'s "a format with no handler" case
  picks the new format up by itself.
- [ ] **Step 6: Commit:** `stored scans take a shader preset's format and the shaders' parameters as a key source`

### Task 2: `if_holds`

**Files:**
- Modify: `src/reap/scan/apps/cpp.py`
- Test: `tests/test_scan_cpp.py`

**Interfaces:**
- Produces: `if_holds(expression: str, value: Callable[[str], str | None], where: str) -> bool`. `value(name)` is a
  macro's value as text, or `None` when the build doesn't define it; it may raise `ScanError` for a name it refuses.
  `where` is `file:line`, for the error.

The grammar, C's for a `#if`, less what no file read today uses:

```
or      := and ("||" and)*
and     := equal ("&&" equal)*
equal   := compare (("==" | "!=") compare)*
compare := unary (("<" | "<=" | ">" | ">=") unary)*
unary   := "!" unary | primary
primary := "defined" NAME | "defined" "(" NAME ")" | NAME | NUMBER | "(" or ")"
```

A `/* … */` and a trailing `// …` are dropped first. A bare `NAME` is its value as a whole number, `0` when it isn't
defined. A number is decimal or `0x…`, with any `u`, `U`, `l`, `L` after it. Anything else is `ScanError(f"{where}:
can't read #if {expression.strip()}")`: another operator, a call, a bare name whose value isn't a number, a missing
operand or parenthesis, a trailing `\`.

- [ ] **Step 1: Write the failing tests**

```python
BUILD = {"ANDROID": "1", "HAVE_VULKAN": "1", "__ARM_ARCH": "8", "INLINE": "inline"}


def holds(expression):
    return if_holds(expression, BUILD.get, "config.def.h:7")


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("defined(ANDROID)", True),
        ("defined ANDROID", True),
        ("!defined(ANDROID)", False),
        ("defined(_3DS) || defined(GEKKO)", False),
        ("defined(GEKKO) || defined(ANDROID) && defined(HAVE_VULKAN)", True),
        ("(defined(GEKKO) || defined(ANDROID)) && defined(PSP)", False),
        ("defined(WINAPI_FAMILY) && WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP", False),
        ("WINAPI_FAMILY == WINAPI_FAMILY_PHONE_APP", True),  # C's rule: neither is defined, and 0 == 0
        ("_MSC_VER >= 1910", False),
        ("0", False),
        ("TARGET_OS_TV", False),
        ("ANDROID", True),
        ("__ARM_ARCH == 7", False),
        ("__ARM_ARCH != 7 && __ARM_ARCH <= 0x8", True),
        ("defined(HAVE_OPENGLES2) || (defined(__MACH__)  && (MAC_OS_X_VERSION_MAX_ALLOWED < 101200))", False),
        ("defined(ANDROID) /* phones */", True),
        ("defined(ANDROID) // phones", True),
        ("1UL", True),
    ],
)
def test_a_condition_holds_by_cs_rules(expression, expected):
    assert holds(expression) is expected


@pytest.mark.parametrize(
    "expression",
    ["ANDROID + 1", "__has_include(<x.h>)", "defined(ANDROID) &&", "(defined(ANDROID)", "defined", "defined(ANDROID) || \\", "INLINE", ""],
)
def test_a_condition_the_reader_cant_follow_is_a_scanner_problem(expression):
    with pytest.raises(ScanError, match=r"^config\.def\.h:7: can't read #if "):
        holds(expression)


def test_a_name_the_caller_refuses_stops_the_read():
    def value(name):
        raise ScanError(f"no {name}")

    with pytest.raises(ScanError, match="^no __NEW__$"):
        if_holds("defined(__NEW__)", value, "a.h:1")
```

- [ ] **Step 2: Run them:** `uv run pytest tests/test_scan_cpp.py -q`. Expected: FAIL, `cannot import name 'if_holds'`.
- [ ] **Step 3: Implement `if_holds`** as a tokenizer and a recursive-descent reader of the grammar above. No `eval`.
- [ ] **Step 4: The module docstring** says what each reader is and who uses it today: `compiled_lines` by `esde`,
  `ppsspp`, `dolphin`, `flycastoptions` and `retroarch`; `if_holds` by `retroarch`.
- [ ] **Step 5: Run the suite on both Pythons; commit:** `a shared reader for #if conditions, by C's rules`

### Task 3: Defaults under `#if`

**Files:**
- Modify: `src/reap/scan/apps/retroarch.py`
- Test: `tests/test_scan_retroarch.py`

**Interfaces:**
- Consumes: `cpp.compiled_lines`, `cpp.if_holds`.
- Produces, all in `retroarch.py`:
  - `ANDROID_MK = "pkg/android/phoenix-common/jni/Android.mk"`; `ABI = "arm64-v8a"`; `MAKE_GIVEN = {"TARGET_ARCH_ABI":
    ABI, "TARGET_ARCH": "arm64"}` (what `ndk-build` sets for that ABI); `TOOLCHAIN`, the five names of decision 1 with
    their values (`__ARM_ARCH` is `8`, the rest `1`); `ELSEWHERE`, a frozenset of the other targets' names.
  - `class Defines(NamedTuple)`: `passed: dict[str, str]` (a name to its value, `"1"` where `-D` gives none), `maybe:
    frozenset[str]`, `named: frozenset[str]` (every `-D` name in the file, taken or not).
  - `_build_defines(mk: list[str], gradle: list[str]) -> Defines`
  - `_condition_in(file: str, defines: Defines) -> Callable[[str, int], bool]`, for `compiled_lines`.
  - `_defaults(lines: list[str], condition: Callable[[str, int], bool]) -> dict[str, str]`: as today, over the lines
    `compiled_lines` keeps.
  - `_video_driver(config: list[str], condition: Callable[[str, int], bool], found: Found) -> None`: sets
    `found["video_driver"]` to `("string", <name>, f"{CONFIG}:{line of the chain's compiled line}")`.

**`ELSEWHERE`,** read off the two files' `#if` lines at `v1.22.2`: `_3DS`, `_MSC_VER`, `_M_ARM`, `_M_ARM64`,
`_M_IA64`, `_M_IX86`, `_M_X64`, `_WIN32`, `_XBOX`, `_XBOX1`, `_XBOX360`, `__APPLE__`, `__ARM_PCS_VFP`, `__HAIKU__`,
`__MACH__`, `__POWERPC__`, `__PPC64__`, `__PS3__`, `__PSL1GHT__`, `__QNX__`, `__WINRT__`, `__arm__`, `__i386__`,
`__i486__`, `__i686__`, `__powerpc64__`, `__powerpc__`, `__ppc64__`, `__ppc__`, `__x86_64__`, and `__CONFIG_DEF_H`,
`config.def.h`'s own include guard.

**The `Android.mk` reader's rules:**
- A line ending in `\` joins the next.
- `NAME := value` or `NAME = value` sets a variable: the value as written, or unknown where it holds `$(`.
- `ifeq ($(NAME),value)`, `ifneq ($(NAME),value)`, `else` and `endif` are followed. `NAME`'s value is `MAKE_GIVEN`'s,
  else the file's, else empty, as `make` has it for a variable nothing sets. Where it is unknown, every `-D` name in
  either branch goes to `maybe`.
- A `-DNAME` or `-DNAME=value` on a line of a taken branch is passed; on any line, named.
- Scanner problems: a conditional of any other shape (`ifdef`, `ifndef`, `else ifeq`, an `ifeq` on something that
  isn't one variable); an `endif` or `else` with nothing open, or a conditional never closed; no `-DANDROID` among the
  passed; the `aarch64` flavor's `abiFilters` in `build.gradle` without `'arm64-v8a'`, or no `abiFilters` there; an
  `arguments` line in `build.gradle` that holds `=`, since it would set a variable from outside the file.

**`_condition_in`'s `value(name)`,** in this order: in `maybe`, `ScanError(f"{file}:{number}: #if names {name}, which
{ANDROID_MK} passes only under a condition this scanner can't follow")`; in `passed`, its value; in `TOOLCHAIN`, its
value; starting with `_` and neither in `named` nor in `ELSEWHERE`, `ScanError(f"{file}:{number}: #if names {name}, a
compiler's or a system's macro this scanner doesn't know")`; else `None`.

**`_video_driver`'s reading:**
- The region is the outermost `#if` that encloses the first `VIDEO_DEFAULT_DRIVER = VIDEO_…;` line, to its `#endif`,
  found by counting directives from the top of the file. Of its compiled lines exactly one assigns; none or two is a
  scanner problem.
- The name is the string `config_get_default_video` returns under `case <that enum>:`.
- The link is two tokens: `def_video` assigned from `config_get_default_video();`, and `settings->arrays.video_driver,`
  followed by `def_video)`. Either gone is a scanner problem.
- `video_driver` must already be a key (`_require`).

- [ ] **Step 1: Grow the made-up tree** in `tests/test_scan_retroarch.py`:
  - `ANDROID_MK`, a new text and a key of `tree()`:

    ```make
    HAVE_VULKAN := 1
    GIT_VERSION := $(shell git rev-parse --short HEAD 2>/dev/null)
    ifneq ($(GIT_VERSION),)
       DEFINES += -DHAVE_GIT_VERSION -DGIT_VERSION=$(GIT_VERSION)
    endif
    ifeq ($(TARGET_ARCH_ABI),armeabi-v7a)
       DEFINES += -D__ARM_NEON__ -DANDROID_ARM_V7
    endif
    ifeq ($(TARGET_ARCH_ABI),arm64-v8a)
       DEFINES += -DANDROID_AARCH64
    endif
    ifeq ($(GLES),3)
       DEFINES += -DHAVE_OPENGLES3
    else
       DEFINES += -DHAVE_OPENGLES2
    endif
    DEFINES += -DRARCH_MOBILE \
    	   -DANDROID \
    	   -DHAVE_OPENGLES \
    	   -DHAVE_GLSL \
    	   -DINLINE=inline
    ifeq ($(HAVE_VULKAN),1)
    DEFINES += -DHAVE_VULKAN \
    	   -DHAVE_SLANG \
    	   -DHAVE_SPIRV_CROSS
    endif
    ```
  - `GRADLE`'s `aarch64` flavor gains `ndk {` / `abiFilters 'arm64-v8a', 'x86_64'` / `}`, and `defaultConfig` an
    `externalNativeBuild { ndkBuild { arguments "-j4" } }`.
  - `DEFAULTS` becomes: an include guard on `__CONFIG_DEF_H`; `DEFAULT_VIDEO_SMOOTH` `true` under `#if defined(_3DS)
    || defined(GEKKO)`, else `false`; `DEFAULT_SHADER_ENABLE` `true` under `#ifdef RARCH_CONSOLE`, else `false`;
    `DEFAULT_AUTO_SHADERS_ENABLE true`; `DEFAULT_WASAPI_EXCLUSIVE_MODE false` under `#ifdef HAVE_WASAPI`; the two
    plain ones it has.
  - `CONFIG` gains, before the binds: the chain (`#if defined(HAVE_METAL)` → `VIDEO_METAL`; `#elif
    defined(HAVE_OPENGL) || defined(HAVE_OPENGLES)` → `VIDEO_GL`; `#elif defined(HAVE_VULKAN)` → `VIDEO_VULKAN`;
    `#else` → `VIDEO_NULL`) and `config_get_default_video` with a `case` and a `return` for `VIDEO_GL` (`"gl"`) and
    `VIDEO_VULKAN` (`"vulkan"`); the keys `video_shader_enable` (`DEFAULT_SHADER_ENABLE`), `auto_shaders_enable`
    (`DEFAULT_AUTO_SHADERS_ENABLE`), `audio_wasapi_exclusive_mode` (`DEFAULT_WASAPI_EXCLUSIVE_MODE`) and
    `SETTING_ARRAY("video_driver", settings->arrays.video_driver, false, NULL, true);`; and a `config_set_defaults`
    holding `const char *def_video = config_get_default_video();` and the three lines that give it to `video_driver`.
  - `test_every_key_is_counted_once` counts 22 `retroarch.cfg` keys where it had 18.

- [ ] **Step 2: Write the failing tests**

```python
def test_a_default_set_per_platform_is_the_android_builds():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("video_smooth",))].default == "false"
    assert s[(CFG, ("video_shader_enable",))].default == "false"
    assert s[(CFG, ("auto_shaders_enable",))].default == "true"
    assert s[(CFG, ("audio_wasapi_exclusive_mode",))].default is None  # its macro is another platform's
    assert s[(CFG, ("input_autodetect_enable",))].default is None  # not a macro


def test_the_video_drivers_default_is_the_one_the_build_compiles():
    scan = retroarch.scan(tree())
    assert by_key(scan)[(CFG, ("video_driver",))] == Key(CFG, ("video_driver",), "string", "gl")
    assert scan.where[key_item(CFG, ("video_driver",))] == where("VIDEO_DEFAULT_DRIVER = VIDEO_GL;")


def test_a_build_without_opengl_defaults_to_vulkan():
    mk = ANDROID_MK.replace("	   -DHAVE_OPENGLES \\\n", "")
    assert by_key(retroarch.scan(tree(ANDROID_MK=mk)))[(CFG, ("video_driver",))].default == "vulkan"


def test_a_macro_the_build_compiles_twice_has_no_default():
    defaults = DEFAULTS.replace("#define DEFAULT_CONFIG_SAVE_ON_EXIT true", "#define DEFAULT_CONFIG_SAVE_ON_EXIT true\n#define DEFAULT_CONFIG_SAVE_ON_EXIT false")
    assert by_key(retroarch.scan(tree(DEFAULTS=defaults)))[(CFG, ("config_save_on_exit",))].default is None


@pytest.mark.parametrize(
    "name, old, new, message",
    [
        ("DEFAULTS", "defined(_3DS)", "defined(__NEW_OS__)", r"config\.def\.h:3: #if names __NEW_OS__, a compiler's or a system's macro this scanner doesn't know"),
        ("DEFAULTS", "#ifdef RARCH_CONSOLE", "#ifdef HAVE_GIT_VERSION", r"config\.def\.h:\d+: #if names HAVE_GIT_VERSION, which pkg/android/phoenix-common/jni/Android\.mk passes only under a condition"),
        ("DEFAULTS", "defined(_3DS) || defined(GEKKO)", "defined(_3DS) + 1", r"config\.def\.h:3: can't read #if"),
        ("ANDROID_MK", "ifeq ($(GLES),3)", "ifdef GLES", r"Android\.mk:\d+: can't follow ifdef GLES"),
        ("ANDROID_MK", "	   -DANDROID \\\n", "", r"Android\.mk: no -DANDROID"),
        ("ANDROID_MK", "ifeq ($(HAVE_VULKAN),1)", "ifeq ($(HAVE_VULKAN),1)\nifeq ($(X),1)", r"Android\.mk: a conditional never ends"),
        ("GRADLE", "abiFilters 'arm64-v8a', 'x86_64'", "abiFilters 'x86_64'", r"build\.gradle: the aarch64 flavor no longer builds arm64-v8a"),
        ("GRADLE", 'arguments "-j4"', 'arguments "-j4", "GLES=3"', r"build\.gradle:\d+: ndk-build is given a variable"),
        ("CONFIG", "VIDEO_DEFAULT_DRIVER = VIDEO_GL;", "VIDEO_DEFAULT_DRIVER = VIDEO_GL;\nstatic const enum video_driver_enum VIDEO_DEFAULT_DRIVER = VIDEO_NULL;", r"configuration\.c: the build compiles 2 VIDEO_DEFAULT_DRIVER lines, not one"),
        ("CONFIG", 'return "gl";', 'return video_gl_name();', r"configuration\.c: config_get_default_video no longer names VIDEO_GL"),
        ("CONFIG", "def_video            = config_get_default_video();", "def_video            = NULL;", r"configuration\.c: video_driver no longer takes config_get_default_video"),
    ],
)
def test_a_build_the_scanner_cant_follow_is_a_scanner_problem(name, old, new, message):
    text = globals()[name].replace(old, new)
    assert text != globals()[name]
    with pytest.raises(ScanError, match=message):
        retroarch.scan(tree(**{name: text}))
```

  `test_a_default_defined_per_platform_or_not_a_macro_is_left_out` goes: the first test above replaces it.

- [ ] **Step 3: Run them:** `uv run pytest tests/test_scan_retroarch.py -q`. Expected: the new ones FAIL (`KeyError`
  on `ANDROID_MK`, then on the defaults).
- [ ] **Step 4: Implement** the constants and the four functions, and call them from `scan()`: the defines first,
  `_defaults(read(DEFAULTS).splitlines(), _condition_in(DEFAULTS, defines))`, and `_video_driver` after `_other_keys`.
  The module docstring's `config.def.h` line becomes "defaults, where the Android build compiles exactly one plain
  definition of a `DEFAULT_*` macro", and gains `Android.mk`.
- [ ] **Step 5: Run the suite on both Pythons; commit:** `retroarch's scanner reads defaults through #if with the Android build's defines`

### Task 4: The preset places and the bundled shaders

**Files:**
- Modify: `src/reap/scan/apps/retroarch.py`
- Test: `tests/test_scan_retroarch.py`

**Interfaces:**
- Consumes: `Defines` and `_condition_in` from Task 3; the vocabulary from Task 1.
- Produces:
  - `SHADERS = "gfx/video_shader_parse.c"`, `VULKAN_CONTEXT = "gfx/drivers_context/android_vk_ctx.c"`, `EGL_CONTEXT =
    "gfx/drivers_context/android_ctx.c"`, `PRESET = "shader_preset"`.
  - `_presets(read: Tree, config: list[str], cfg: Found, defines: Defines, places: dict[str, Place], where: dict[str,
    str]) -> None`
  - `_bundled_shaders(platform: list[str], preferences: list[str], places: dict[str, Place], where: dict[str, str]) ->
    None`

**`_presets` reads, each a scanner problem when it isn't so:**
- in `video_shader_load_auto_shader_preset`: `dirs[0]` is `menu_config_directory`; the calls to
  `video_shader_load_shader_preset_internal` are exactly, in order, `(core_name, game_name)`, `(core_name,
  content_dir_name)`, `(core_name, core_name)`, `(NULL, "global")`;
- in `video_shader_load_shader_preset_internal`: `fill_pathname_join_special_ext`, `video_shader_type_to_flag` and
  `video_shader_get_preset_extension`;
- in `video_shader_get_preset_extension`: the string returned under `case RARCH_SHADER_SLANG:`, which is the places'
  extension;
- in `video_shader_get_current_shader_preset`: `settings->bools.video_shader_enable`, `if (!video_shader_enable)`,
  `settings->bools.auto_shaders_enable`, `if (auto_shaders_enable)`, the call to
  `video_shader_load_auto_shader_preset(` and `settings->paths.directory_menu_config`;
- in `android_gfx_ctx_vk_get_flags` (`VULKAN_CONTEXT`), of the lines the build compiles: `GFX_CTX_FLAGS_SHADERS_SLANG`;
  in `android_gfx_ctx_get_flags` (`EGL_CONTEXT`), of the lines the build compiles: no `GFX_CTX_FLAGS_SHADERS_SLANG`;
- in `config_get_default_video`: the string returned under `case VIDEO_VULKAN:`, which is the driver condition's value.

The three conditions are `_on(cfg, "video_shader_enable", "true")`, `_on(cfg, "auto_shaders_enable", "true")` and
`_on(cfg, "video_driver", <the Vulkan driver's name>)`. Every place's `where` is the line of
`video_shader_load_auto_shader_preset`.

**`_bundled_shaders` reads:** `fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SHADER], app_dir, "<path>"` in
`PLATFORM`, whose line is the place's `where`; `"DATADIR"` there, the extra `app_dir` comes from; and in `PREFERENCES`
`"bundle_assets_dst_path"` and `getApplicationInfo().dataDir`, the launcher pointing the unpacking at the app's own
folder. The place is `Place("folder", at=(Alternative("private", <path>),))`.

**`BEYOND`:** its second entry loses "shader presets", and three join it:
- `"the parameters inside a shader preset: the shaders' own, which this scanner doesn't read"`
- `"the two other folders RetroArch looks for a preset in, after its config folder: the one retroarch.cfg is in, and presets under the folder video_shader_dir holds"`
- `"GLSL presets (.glslp), which only its OpenGL driver loads"`

- [ ] **Step 1: Grow the made-up tree:** `SHADERS` (the four functions, in the shape of the real ones and a tenth of
  the length), `VULKAN_CONTEXT` and `EGL_CONTEXT` (the two `get_flags` functions with their `#if`s), as new texts and
  keys of `tree()`; `PLATFORM` gains the `"DATADIR"` extra and the `DEFAULT_DIR_SHADER` join; `PREFERENCES` gains
  `final String dataDir = ctx.getApplicationInfo().dataDir;` and `config.setString("bundle_assets_dst_path",
  dstPath);`.

- [ ] **Step 2: Write the failing tests**

```python
def test_one_preset_is_loaded_the_most_specific_while_three_keys_allow():
    scan = retroarch.scan(tree())
    on = (
        Condition(CFG, ("video_shader_enable",), "true"),
        Condition(CFG, ("auto_shaders_enable",), "true"),
        Condition(CFG, ("video_driver",), "vulkan"),
    )
    places = scan.facts.places
    assert places["core_preset"] == Place(
        "file", format="shader_preset", keys_from="shaders", takes="all", scope="core", layering="first",
        at=(Alternative("config", "{library_name}/{library_name}.slangp", "key", if_=on),),
    )
    assert places["content_folder_preset"] == replace(
        places["core_preset"], scope="content_folder", at=(Alternative("config", "{library_name}/{content_folder}.slangp", "key", if_=on),)
    )
    assert places["game_preset"] == replace(
        places["core_preset"], scope="game", at=(Alternative("config", "{library_name}/{game}.slangp", "key", if_=on),)
    )
    assert places["global_preset"] == Place(
        "file", format="shader_preset", keys_from="shaders", takes="all", at=(Alternative("config", "global.slangp", "key", if_=on),)
    )
    assert scan.where[place_item("game_preset")] == where("size_t video_shader_load_auto_shader_preset(", SHADERS, retroarch.SHADERS)


def test_the_bundled_shaders_are_in_the_apps_own_folder_and_nothing_moves_them():
    scan = retroarch.scan(tree())
    assert scan.facts.places["bundled_shaders"] == Place("folder", at=(Alternative("private", "shaders"),))
    assert scan.where[place_item("bundled_shaders")] == where("g_defaults.dirs[DEFAULT_DIR_SHADER], app_dir", PLATFORM, retroarch.PLATFORM)


@pytest.mark.parametrize(
    "name, old, new, message",
    [
        ("SHADERS", "dirs[0]                            = menu_config_directory;", "dirs[0]                            = config_file_directory;", "no longer looks in the menu config folder first"),
        ("SHADERS", "dirs[i], core_name,\n                  game_name))", "dirs[i], core_name,\n                  rom_name))", "no longer tries the game's, the content folder's, the core's, then global"),
        ("SHADERS", 'return ".slangp";', "return slang_extension();", "video_shader_get_preset_extension no longer names RARCH_SHADER_SLANG's"),
        ("SHADERS", "if (!video_shader_enable)", "if (!shaders_on)", "video_shader_get_current_shader_preset no longer has 'if (!video_shader_enable)'"),
        ("SHADERS", "if (auto_shaders_enable)", "if (true)", "video_shader_get_current_shader_preset no longer has 'if (auto_shaders_enable)'"),
        ("VULKAN_CONTEXT", "defined(HAVE_SLANG) && defined(HAVE_SPIRV_CROSS)", "defined(HAVE_SLANG) && defined(HAVE_HLSL)", "the Vulkan context no longer takes Slang presets"),
        ("EGL_CONTEXT", "BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_GLSL);", "BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_GLSL);\n   BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_SLANG);", "the OpenGL ES context takes Slang presets now"),
        ("CONFIG", 'SETTING_BOOL("auto_shaders_enable"', 'SETTING_BOOL("auto_shader_presets"', "auto_shaders_enable isn't a key"),
        ("PLATFORM", "g_defaults.dirs[DEFAULT_DIR_SHADER], app_dir", "g_defaults.dirs[DEFAULT_DIR_SHADER], parent_path", "can't find the bundled shaders' folder"),
        ("PREFERENCES", '"bundle_assets_dst_path"', '"assets_dst_path"', "the launcher no longer sets bundle_assets_dst_path"),
    ],
)
def test_a_preset_reader_that_moved_is_a_scanner_problem(name, old, new, message):
    text = globals()[name].replace(old, new)
    assert text != globals()[name]
    with pytest.raises(ScanError, match=re.escape(message)):
        retroarch.scan(tree(**{name: text}))
```

  `test_scan_apps.py` already holds every scanner's `BEYOND` to a tuple of text.

- [ ] **Step 3: Run them.** Expected: FAIL, `KeyError: 'core_preset'`.
- [ ] **Step 4: Implement** `_presets` and `_bundled_shaders`, call them from `scan()` after `_core_options`, and
  change `BEYOND`. `_scoped` takes the format as an argument; the module docstring gains the three files.
- [ ] **Step 5: Run the suite on both Pythons; commit:** `retroarch's scanner reads the shader preset places and where the bundled shaders are`

### Task 5: Accept the scan, review the defaults, write the docs

**Files:**
- Modify: `src/reap/data/apps/retroarch.scan.json` (by `accept`), `src/reap/data/apps/retroarch.yaml` (its `reviewed`
  line, rewritten the same)
- Modify: `docs/topics/scanning.md`, `docs/architecture.md`
- Modify: `tasks/2026-12-24-shader-s1-retroarch-scanner.md` (the review's table)

- [ ] **Step 1: Scan.** `uv run reap-scan --workspace /Users/andy/Projects/retro-emulation-android-provisioner apps
  scan retroarch`. Expected: no scanner problem, nothing Broken, nothing Gone; New: the five places; Changed: keys'
  defaults only. If a `#if` names a macro the scanner doesn't know, read the line and add the name where it belongs;
  say so in the task file.
- [ ] **Step 2: Check the three.** The report has `video_shader_enable … default null -> "false"`, `video_smooth …
  default null -> "false"` and `video_driver … default null -> "gl"`. Any other value stops the task.
- [ ] **Step 3: Review every other changed default.** A throwaway script (scratchpad, not the repo) calls the scanner's
  own `_build_defines` and prints, for each changed key: its macro, each `#if` around each definition of it, and for
  every name in those conditions whether `Android.mk` passes it, the toolchain defines it, or neither. Then, by reading
  that list:
  - each key that lost a default is one whose `SETTING_` line the build doesn't compile (the script says so for each);
  - each name that is "neither" is another platform's, another build option's, or another compiler's. One that could
    be defined for Android some other way stops the task, and goes to the user.
  The table goes in the task file: the condition, its names with their verdicts, the keys it decides. Counts in the
  plan (103, 59, 44, 65 names) are corrected there if the run differs.
- [ ] **Step 4: Accept.** `… apps accept retroarch`, then `… apps scan retroarch --reviewed`: `reproduces the stored
  scan`. `git diff --stat` shows the stored scan and nothing else under `src/reap/data/`, unless the `reviewed` line
  was rewritten the same.
- [ ] **Step 5: The docs.**
  - `scanning.md`, `default` under `keys`: RetroArch's scanner follows `#if` with the defines its Android build passes
    (`Android.mk`), so a default the source sets per platform is the Android build's; a macro RetroArch's own headers
    define isn't followed.
  - `scanning.md`, "The cases behind it": one bullet for the presets (one file, the first found of the game's, the
    content folder's, the core's and `global.slangp`; in the config folder; only while `video_shader_enable` and
    `auto_shaders_enable` are on and `video_driver` is `vulkan`; with the lines at `v1.22.2`) and that the shaders its
    APK brings are unpacked under `shaders` in its private folder, wherever `video_shader_dir` points.
  - `scanning.md`, the triage table: "Scanner problem saying a `#if` names a macro the scanner doesn't know, or one
    `Android.mk` passes only under a condition it can't follow (RetroArch)": reads what defines it, and adds it to the
    scanner's toolchain names or its other targets'.
  - `architecture.md`, the `scan/apps/` row: `if_holds`, and `retroarch` among `compiled_lines`' users.
- [ ] **Step 6: Run the suite on both Pythons; commit** the stored scan, the mapping if it changed, the docs and the
  task file in one: `retroarch's stored scan: the preset places, the bundled shaders, the Android build's defaults`

### Task 6: Close the run

- [ ] **Step 1: Read the changed files end to end** (`retroarch.py`, `cpp.py`, the two test files, the doc hunks), and
  write the summary the task-file rule asks for: naming, structure, leftovers, goal.
- [ ] **Step 2: An independent review.** One fresh Opus subagent, given the branch's diff against `799f455`, this plan
  and the design, and not this session's conclusions. Each finding is checked against the code or the source line it
  cites before it is taken; what is taken is fixed and committed, what isn't is recorded with why.
- [ ] **Step 3: The backlog.** In `tasks/backlog.md`, a section for this plan:
  - S1 → S3: the bundled shaders' place is `shaders`; the folder below it is S2's `root` less `assets/` (decision A);
  - S1 → whoever next works on RetroArch's keys: 88 `SETTING_` lines the Android build doesn't compile are still keys;
    following `#if` there needs `HAVE_COMMAND`, which `Android.mk` doesn't pass;
  - S1 → when a setting needs one: the other drivers' defaults are set as `video_driver`'s is and aren't read;
  - S1 → RetroArch's next accept: a macro its headers define reads as not defined; `GLES` on the buildbot's command
    line isn't seen;
  - still open from the display research: no values for `aspect_ratio_index`;
  - the docs-pass line on `cpp.py`'s docstring is dropped; the flycast-plan line gains `if_holds`.
- [ ] **Step 4: The task file** matches reality: Status, `Updated:`, Progress, Open. A note for S3 in the shared notes
  folder: the five places as stored, and decision A.
- [ ] **Step 5: Both Pythons once more; commit:** `shader plan S1: its record and its leftovers`. Then stop: the
  orchestration session merges.

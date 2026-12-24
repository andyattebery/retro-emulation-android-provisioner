# Shader Plan S2, the Shader Pack's Facts: Implementation Plan

> **For agentic workers:** this plan is built inline, in the session that wrote it, task by task; its pieces share one
> schema, so they aren't handed to separate agents. Steps use checkbox (`- [ ]`) syntax for tracking. A fresh Opus agent
> reviews the whole branch at the end. Commits are on this branch, a subject line each.

**Goal:** `reap-scan shaders scan` and `accept` read the shader pack inside the RetroArch APK reap installs into
`src/reap/data/shaders/retroarch.json`: every preset, every values file a preset references, and every parameter each
pass file declares. `reap.appdata` loads the file and resolves a preset to its passes, textures and values, in
RetroArch's order.

**Architecture:** The schema, the loader and the resolver are one module of `reap.appdata` (layer 1), so the config
(S3) and the settings step can use them. The reader is one module of `reap.scan` (layer 3): it opens the APK as a zip,
reads a preset's lines by the rules of RetroArch's own parser, and compares with the stored file. It gets the APK from
`--apk`, or resolves it by the pack's rules through `reap.pack` and downloads it through `reap.net` into
`var/sources/apks/`. It doesn't import `reap.install`.

**Tech Stack:** Python ≥ 3.11, the standard library's `zipfile` and `json`, pytest. No new dependency.

**Spec:** section 3 of `plans/2026-12-24-display-shaders-design.md`, and its section 1 for how RetroArch reads a
preset, approved 2026-12-24. It is on branch `claude/display-shaders-design-8180d0` (`14b26f2`) until that merges:
`git show claude/display-shaders-design-8180d0:plans/2026-12-24-display-shaders-design.md`.

**Not in this plan:** `display.shader`, the table of names and its validation (S3); a name of several presets and
RetroArch's limits on one (S4); anything in `reap.settings` or `reap.config`; RetroArch's scanner (S1); a device.

**Status: approved 2026-12-24 01:10 CST** ("Each line once (Recommended)", on the card whose question said either answer
approves the plan), **and built the same night.** The counts below were measured with throwaway scripts over reap's
cached copy of the APK before anything was written, and the real file's counts are the same. The record is
`tasks/2026-12-24-shader-plan-s2.md`.

**As built, where it differs from the tasks below:**

- Tasks 2, 3 and 4 are one commit: the reader, the report and the command are one module and were written together.
- `read_pack` opens the APK and hands its files to `read_files(app, build, files, names)`, which builds the facts.
- The three chains RetroArch refuses and no preset of the pack shows raise `OddPreset`, a kind of `UnusablePreset`, so
  the reader can tell them from the four stored reasons.
- A file a reference names literally with a wildcard in its path (`$CORE$.params`, which the pack does hold) isn't
  stored as a values file: with them the count was 25, not the case set's 22.
- The loader takes 76 ms, not the estimated 50 ("What the file costs").
- `//key = "1"` is a line with the key `//key` to RetroArch, which knows no `//` comment. It is stored in `values` and
  nothing ever asks for it.
- "6,428 `#pragma parameter` lines" below is 6,428 declarations in the 639 files the pass files read; the pack holds
  7,086 such lines in all, some in files no pass reads.

**The independent review** (a fresh Opus agent, with its own port of RetroArch's parser over libc's `sscanf` and
`strtod`) found no wrong stored fact and no wrong value: all 1,822 presets, 22 values files and 1,089 pass files match
the pack, and all 1,343 usable presets resolve as its port does. What it found, each checked before it was taken:

| finding | what became of it |
|---|---|
| the pattern for a `#pragma parameter` line let a number be split: `"t" 0.5 10` read as 0.5, 1 and 0, where `sscanf` refuses the line | confirmed by running it. Each number is atomic now; tested. No line of the pack did it, and the stored file is the same byte for byte |
| a text's 63 is bytes, not characters | taken: 22 `★` is refused |
| a texture path a later file replaces had to exist too | taken: only the path the chain leaves counts, as RetroArch opens textures after the chain is laid over |
| a `#reference` line naming nothing, an empty include, a second or unknown `#pragma format`, a value in hex | taken: the first is passed over, the next two are scanner problems, the last is read as `strtod` reads it |
| a missing file deep in a chain is `unusable` here, and RetroArch only warns | kept, as the design says "anywhere in its chain"; the docs and the docstring now say it is reap's rule. 104 presets, each also unusable for a wildcard |
| `ResolvedPreset` has no `feedback_pass` | not taken: the design leaves that line out of what S4 writes, and the facts hold it for whoever wants it |
| the order of a pass file's parameters isn't RetroArch's where a file declares one after an `#include` (34 pass files) | the cost named on the card. scanning.md says so now |
| three doc faults: "6,428 lines", "each shader", "followed by `=`" | corrected |
| three tests restated the code | two removed; the one that pins the stored reason being raised is kept, since S3 relies on it |

## Decided by the user, 2026-12-24

**The file's shape: each line once.** In the shape the design shows, the file is 9.3 MB, not the 5.3 MB the design
gave: the estimate predates the review's finding that each declaration's text and step must be stored. A pass file
repeats what its includes declare, so 49,247 declarations would be stored for 6,428 `#pragma parameter` lines.

| | as the design shows it | each line once (chosen) |
|---|---|---|
| the file | 9.3 MB | 4.1 MB |
| what a pass file's entry holds | every parameter it and its includes declare, whole | the files it reads its parameters from; each file's declarations are stored once, under that file |
| a RetroArch release that changes one number in a shared include | rewrites every pass file's line that includes it: up to 50 lines of 90 KB each | changes one line |
| what loading costs each `reap` command, once S3 checks names as the config loads (a command takes 0.25 s today) | about 0.15 s, estimated | 0.08 s, measured; the card said about 0.05 s |
| cost | twice the size and three times the load | the stored shape isn't the one approved; the order of parameters across a file and its includes isn't kept where a file declares some before an `#include` and some after, which nothing in reap uses |

Both hold the same facts: read back, every one of the 1,089 pass files gets the same parameters either way (checked).

## Decided here

Small, and each follows from the pack or from RetroArch's source:

1. **A values file's entry has `reference` too.** 3 of the 22 referenced `.params` files hold `#reference` lines of
   their own; the design's example shows a bare map of values.
2. **`unusable` has the four reasons the pack shows:** a pass file, a referenced file or a texture the pack doesn't
   hold, and a wildcard. A wildcard counts in a values file's own references too. That makes 479 presets unusable, not
   the review's 146: 333 more of Mega Bezel's reach `auto-settings.params`, which picks its values files by the running
   core and driver (`$CORE$.params`). Of Mega Bezel's 660 presets, 468 can't be named in S3.
3. **A shape the pack doesn't have today stops the scan as a scanner problem,** naming the file: a preset with both
   references and passes or with neither, a shader RetroArch would refuse (no `#version`, a missing include, a
   `#pragma parameter` line it can't read, one id declared two ways in one pass file), a path that leaves the pack, a
   file that isn't UTF-8 where the reader needs its text. None is `unusable`: each would be a rule with no case behind
   it.
4. **A pass's lines are the 13 RetroArch reads for a pass,** `feedback_pass` is a field of its own, the old
   `parameters = "…"` list, which RetroArch no longer reads, is dropped, and every other line of the file is a value.
5. **A number is stored as RetroArch holds it,** a 32-bit float, written as the shortest decimal that reads back to it.
   A declaration with no step gets a tenth of its range, as RetroArch works it out.
6. **`accept` takes `--apk` too,** so a scan of a file can be accepted without a download.
7. **The download keeps a file by its URL and never asks again:** RetroArch's URL holds its version
   (`/stable/1.22.2/android/RetroArch_aarch64.apk`). Delete the file to fetch it anew.
8. **Nothing in `reap` loads the file yet.** S2 ships the loader and the resolver; S3 decides where the config calls
   them.
9. **One pack preset isn't checked against RetroArch's Vulkan limits** (an id two passes declare differently, a name
   used twice, 1,024 parameters). No pack preset breaks one (0, 0, and the largest has 994). S4 builds that check for a
   name of several presets.

## The pieces

```
 the pack's rules ── reap.pack ──┐
 buildbot.libretro.com ─ reap.net ├─► var/sources/apks/<sha256>.apk ─┐          (or --apk <file>)
                                                                      ▼
                                   reap.scan.shaderpack.read_pack(apk)
                                     identity   package, versionCode, versionName, sha256      (reap.apk)
                                     presets    every **/*.slangp under assets/shaders/shaders_slang
                                     values     every file a #reference names that isn't a .slangp, and theirs
                                     shaders    every file a pass names, with its includes: #pragma name, #pragma parameter
                                     resolve    each preset through its references; why it can't be, if it can't
                                                      │
                          compare_shaders(stored, new, uses) ─► New · Gone · Changed · Broken (uses: empty until S3)
                                                      │ accept
                                                      ▼
                              src/reap/data/shaders/retroarch.json            generated only
                                                      │
              reap.appdata.load_shaders(dir, app) ─► ShaderFacts ─► resolve_preset(facts, preset) ─► ResolvedPreset
                                                                     passes · textures · parameters · values
```

## The file (`src/reap/data/shaders/retroarch.json`, generated)

Abridged. One preset, one values file, one pass file and one declaring file to a line, each block sorted by path.

```json
{
  "format": 1,
  "app": "retroarch",
  "build": {"package": "com.retroarch.aarch64", "version_code": 1763607214, "version_name": "1.22.2_GIT", "sha256": "7bd5d208…20ad213"},
  "root": "assets/shaders/shaders_slang",
  "presets": {
    "crt/crt-effects/glow_trails": {"passes": ["…"], "unusable": "a pass names a file the pack doesn't hold: crt/stock.slang"},
    "crt/crt-gdv-mini-ultra-trinitron": {"passes": [{"shader": "crt/shaders/crt-gdv-mini-ultra.slang", "wrap_mode": "clamp_to_border", "mipmap_input": "false", "alias": "", "float_framebuffer": "false", "srgb_framebuffer": "false", "scale_type_x": "viewport", "scale_x": "1.000000", "scale_type_y": "viewport", "scale_y": "1.000000"}]},
    "handheld/simpletex_lcd": {"passes": [{"shader": "handheld/shaders/simpletex_lcd/simpletex_lcd.slang", "filter_linear": "true", "wrap_mode": "clamp_to_border", "mipmap_input": "false", "alias": "", "float_framebuffer": "false", "srgb_framebuffer": "false", "scale_type": "viewport"}], "textures": {"BACKGROUND": {"path": "handheld/shaders/simpletex_lcd/png/2k/textured_paper.png", "linear": "false"}}, "values": {"BACKGROUND_INTENSITY": "1.0", "DARKEN_COLOUR": "0.05", "DARKEN_GRID": "0.0", "GRID_BIAS": "0.6", "GRID_INTENSITY": "0.65", "GRID_WIDTH": "0.65"}},
    "hdr/crt-sony-megatron-sony-pvm-2730-sdr": {"reference": ["hdr/shaders/crt-sony-megatron-sdr.slangp"], "values": {"hcrt_brightness": "0.150000", "…": "…"}}
  },
  "values": {
    "bezel/Mega_Bezel/resource/param_values/base/auto-settings.params": {"reference": ["bezel/Mega_Bezel/resource/param_values/tube-rotation/$CORE-REQ-ROT$.params", "…"]},
    "bezel/Mega_Bezel/resource/param_values/scale/max-int-scale.params": {"values": {"HSM_ASPECT_RATIO_MODE": "0", "HSM_BG_OPACITY": "0", "…": "…"}}
  },
  "shaders": {
    "crt/shaders/crt-gdv-mini-ultra.slang": {"reads": ["crt/shaders/crt-gdv-mini-ultra.slang"]},
    "stock.slang": {"reads": []}
  },
  "parameters": {
    "crt/shaders/crt-gdv-mini-ultra.slang": {"sat": {"text": "  Saturation adjustment", "default": 1.2, "min": 0.0, "max": 2.0, "step": 0.05}, "warpY": {"text": "CurvatureY (default 0.04)", "default": 0.05, "min": 0.0, "max": 0.25, "step": 0.01}, "…": {}}
  }
}
```

| field | holds |
|---|---|
| `format` | `1` |
| `app` | the app the pack is in; it must be the file's own name |
| `build` | the APK the facts were read from: its package, versionCode, versionName and SHA-256 |
| `root` | the pack's folder in the APK. Every path below is under it |
| `presets.<path>` | a preset, by its path without `.slangp` |
| `passes` | for a preset that lists them: each pass's `shader`, and each line the preset gives that pass, as written, by its name without the pass's number |
| `textures` | the textures it names, in the order its `textures` line gives: each one's `path`, and its `linear`, `mipmap` and `wrap_mode` lines as written |
| `feedback_pass` | that line, as written, where the file has it |
| `reference` | for a preset of `#reference` lines: the files it names, in the order written, each with its extension. A wildcard stays in the path as written |
| `values` | every other line of the file, by its key, sorted: the parameter values it sets, a texture's path it replaces, and any line RetroArch never reads |
| `unusable` | why reap can't use the preset, worked out on the preset as resolved |
| `values.<path>` | a file a `#reference` names that isn't a preset: its own `reference` and `values` |
| `shaders.<file>` | a file a pass names and the pack holds: its `name`, where it or an include has `#pragma name`, and `reads`, the files that hold its `#pragma parameter` lines, itself and its includes, in the order first read |
| `parameters.<file>` | each `#pragma parameter` line that file itself holds, in order, by its id: `text`, `default`, `min`, `max`, `step` |

A pass file's parameters are those of the files it `reads`, in that order; the first declaration of an id stands. The
reader refuses a pass file whose files declare one id two ways, as RetroArch does, so "first" never chooses between two.

## The case set

Measured on `RetroArch_aarch64.apk`, 183,956,821 bytes, sha256 `7bd5d208…20ad213`, versionCode 1763607214.

| | |
|---|---|
| files under the root | 3,939; 1,822 `.slangp`, 1,355 `.slang`, 83 `.params` |
| presets by form | 1,155 list passes, 667 are references; none is both, none neither |
| references | 296 presets name two or more files; the first is always a `.slangp` and every other a `.params`. Chains run 7 deep |
| values files referenced | 22 of the 83, 3 of which hold `#reference` lines of their own (`auto-settings`, `vector-bw-high-res-mode-gdv`, `reflect-only`) |
| unusable, directly | 42: 9 name a pass file the pack doesn't hold, 2 a texture, 16 a reference, 15 hold a wildcard |
| unusable, in all | 479: those and every preset whose chain reaches one. 468 are Mega Bezel's, 333 of them only because `auto-settings.params` holds wildcards |
| pass files | 1,101 named, 1,089 held. RetroArch would refuse none. 30 have a `#pragma name` (31 files hold the line) |
| parameters | 6,428 `#pragma parameter` lines in 639 files; 49,247 as the pass files read them; 3,578 distinct ids, 546 declared in more than one way |
| inside one pack preset | no id declared two ways, no name twice, at most 994 parameters |
| values outside their range | 81 presets set one |
| lines the pack has that RetroArch doesn't read | `parameters = "…"` in 193 presets; a pass's line past the preset's count in 6; a misspelt line (`texture_wrap_mode0`, `framecount_mod0`) in a few |
| paths | 4 use a backslash, none is absolute, none leaves the pack |
| encoding | every preset, values file and `#pragma` line is UTF-8; 10 shader files aren't, in their comments |

## How RetroArch reads them

Read at `69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576` (`v1.22.2`). The reader follows these and nothing else.

**A preset's or a values file's lines** (`libretro-common/file/config_file.c`):

- The file is split at `\n` (`:654`). A line whose first character is `#` is a comment, unless it starts `#reference `,
  which names a file, or `#include `, which the pack never uses (`:507-567`).
- A `#` later in the line ends it, unless it sits inside the line's first `"…"` (`:159-206`).
- The key is the first run of printable characters. An `=` must follow, or the line is ignored (`:569-640`).
- The value is what is between `"` and the next `"`, or the end of the line where there is no next; without a `"`, the
  first run of printable characters. It may be empty (`:208-266`).
- Of two lines with one key, the first stands (`:702`).

**A preset** (`gfx/video_shader_parse.c`):

- A path is taken from the folder of the file it is written in, with `\` read as `/` (`:109-119`;
  `libretro-common/file/file_path.c:1206`). A path with a `$…$` wildcard is filled in as RetroArch runs (`:203`).
- A file with a `#reference` is followed, by its first, until one has none: the root (`:1265-1316`). The root must
  hold `shaders` (`:2248`).
- The root gives `shaders`, the count; for each pass `shader<n>` and the lines `filter_linear`, `wrap_mode`,
  `frame_count_mod`, `srgb_framebuffer`, `float_framebuffer`, `mipmap_input`, `alias`, `scale_type`, `scale_type_x`,
  `scale_type_y`, `scale`, `scale_x`, `scale_y`, each with the pass's number (`:549-761`); `feedback_pass` (`:1912`);
  and `textures`, ids split at `;`, each with its path under its id and `<id>_linear`, `<id>_mipmap`,
  `<id>_wrap_mode` (`:774-853`).
- The parameters are those each pass's shader declares, in pass order (`:892-913`). Each starts at its default and
  takes the root's value where the root has a line for its id (`:1008-1036`). A value is read as a number by
  `strtod`, so text that isn't one is 0 (`config_file.c:1008`). A line whose id no pass declares is never read.
- Loaded through a reference, every file of the chain is then laid over, in this order: for a file, each file it
  references, in the order written, each with its own references first, and then the file itself (`:449-480`,
  `:2324-2340`). A file's line for a declared id replaces the value; its line for one of the root's texture ids
  replaces that texture's path, taken from that file's folder (`:2008-2090`).
- Every reference after the first must lead to a file that lists no passes (`:2278-2311`).

**A shader file's parameters** (`gfx/drivers_shader/glslang_util.c`, `glslang_util_cxx.cpp`):

- The file's first line must start `#version ` (`glslang_util.c:186`). `\r` is dropped.
- A line that starts `#include ` or `#pragma include_optional ` is replaced by the lines of the file it names between
  `"`, taken from this file's folder. A missing include fails the file, a missing optional one doesn't (`:225-246`).
  Nothing follows `#if`: a declaration under one counts.
- A line that starts `#pragma name ` names the pass; a second fails the file (`glslang_util_cxx.cpp:105-121`).
- A line that starts `#pragma parameter ` is read as an id of up to 63 characters, a text of 1 to 63 between `"`, then
  three or four numbers: default, lowest, highest, step. Fewer, or a text over 63, fails the file. Without a step it
  is 0.1 times the range, in 32-bit arithmetic. An id declared again must match in all five (`:123-182`).

## What the file costs

The first column is a prototype of the file; the second is the stored file and `load_shaders`, the best of nine on
this computer.

| | as the design shows it (prototype) | each line once (built) |
|---|---|---|
| bytes | 9,305,929 | 4,146,452 |
| `json.loads` | 57 ms | 18 ms |
| the generated-only check (written again and compared) | 45 ms | 35 ms |
| building and checking the facts | 36 ms for the declarations alone | 23 ms |
| `load_shaders` in all | not built | 76 ms |

A `reap` command takes 0.25 s today, and loading the nine stored scans with their mappings takes 0.12 s of a `plan`.
No `reap` command pays the 76 ms until S3 checks names as the config loads; from then every command does. Resolving
all 1,343 usable presets takes another 0.10 s, which only a test does.

## Global Constraints

- `reap.scan` imports nothing from `reap.install`; `reap.appdata` imports nothing from `reap.scan`, `reap.apk` or
  `reap.pack`. `tests/test_architecture.py` enforces both.
- No `format` number is bumped: the new file's is `1`.
- `docs/` holds current facts only.
- The real APK is never in the repository or the tests. Tests use a made-up APK from `tests/apkbuild.py`.
- What is unpacked from an APK is data: read through `zipfile`, never executed, never written under the repository.
- No device.
- `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` both pass before the plan is done.

## Review Focus

1. **The order values are laid over.** A preset that references `A.slangp` and `X.params`, where `A` references the
   root and `X` references `Y.params`, takes root, `A`, `Y`, `X`, itself. A wrong order gives a wrong "pack's own
   value", which S3 uses to decide which lines to write. Pinned in Task 1.
2. **A path with `..`, `\` or a folder of its own.** `../../shaders/x.slang` written in `a/b/c.slangp` is
   `shaders/x.slang`. Pinned in Task 1 (`shader_path`).
3. **A `#` inside quotes, an unclosed quote, a repeated key.** Each changes what a line means. Pinned in Task 2.
4. **`unusable` through a chain.** A preset three references from a missing file must carry the reason, and name the
   file. Pinned in Task 3.
5. **A stored file edited by hand, or left from another build of the reader.** It is refused with what to run. Pinned
   in Task 1.

---

### Task 1: The schema, the loader and the resolver

**Files:**
- Create: `src/reap/appdata/shaders.py`
- Modify: `src/reap/appdata/__init__.py` (the docstring's list and the imports)
- Test: `tests/test_appdata_shaders.py`

**Interfaces:**
- Produces, all importable from `reap.appdata`:

```python
SHADERS_FORMAT = 1
PASS_LINES = ("filter_linear", "wrap_mode", "frame_count_mod", "srgb_framebuffer", "float_framebuffer", "mipmap_input",
              "alias", "scale_type", "scale_type_x", "scale_type_y", "scale", "scale_x", "scale_y")
TEXTURE_LINES = ("linear", "mipmap", "wrap_mode")

@dataclass(frozen=True)
class ShaderBuild: package: str; version_code: int; version_name: str; sha256: str
@dataclass(frozen=True)
class ShaderParameter: text: str; default: float; min: float; max: float; step: float
@dataclass(frozen=True)
class ShaderFile: reads: tuple[str, ...] = (); name: str | None = None
@dataclass(frozen=True)
class ShaderPass: shader: str; lines: dict[str, str]           # keys are PASS_LINES
@dataclass(frozen=True)
class ShaderTexture: path: str; lines: dict[str, str]          # keys are TEXTURE_LINES
@dataclass(frozen=True)
class ShaderPreset:
    passes: tuple[ShaderPass, ...] = ()
    textures: dict[str, ShaderTexture] = field(default_factory=dict)
    feedback_pass: str | None = None
    reference: tuple[str, ...] = ()
    values: dict[str, str] = field(default_factory=dict)
    unusable: str | None = None
@dataclass(frozen=True)
class ShaderValues: reference: tuple[str, ...] = (); values: dict[str, str] = field(default_factory=dict)
@dataclass(frozen=True)
class ShaderFacts:
    app: str; build: ShaderBuild; root: str
    presets: dict[str, ShaderPreset]; values: dict[str, ShaderValues]
    shaders: dict[str, ShaderFile]; parameters: dict[str, dict[str, ShaderParameter]]
    def declared(self, shader: str) -> dict[str, ShaderParameter]   # the files it reads, merged; the first of an id stands

@dataclass(frozen=True)
class ResolvedPreset:
    passes: tuple[ShaderPass, ...]
    textures: dict[str, ShaderTexture]
    parameters: dict[str, ShaderParameter]   # every id the passes declare, in pass order
    values: dict[str, float]                 # each of those ids, as loading the preset alone leaves it
class UnusablePreset(ValueError): ...       # str(exc) is the reason

def shader_path(written_in: str, written: str) -> str | None
def float32(value: float) -> float
def dump_shaders(facts: ShaderFacts) -> str
def save_shaders(shaders_dir: Path, facts: ShaderFacts) -> None
def load_shaders(shaders_dir: Path, app: str) -> ShaderFacts | None
def resolve_preset(facts: ShaderFacts, preset: str, holds: Callable[[str], bool] | None = None) -> ResolvedPreset
```

- `shader_path(written_in, written)`: the path under the root that `written` names in the file `written_in`: `\` as
  `/`, `.` and empty parts dropped, `..` climbing. `None` when it is absolute (starts `/`, `:` or `~`) or climbs out of
  the root. A wildcard is left as written.
- `float32(value)`: the value as a C `float` holds it, as the shortest decimal that reads back to the same `float`
  (`"%.{n}g"` for n from 1 to 9).
- `ShaderPreset.__post_init__`: has passes or a reference, not both and not neither; `textures` and `feedback_pass`
  only with passes; a pass's `lines` keys are in `PASS_LINES`, a texture's in `TEXTURE_LINES`; every value is text.
  `ShaderFacts.__post_init__`: every file a `reads` names is in `parameters`; each `parameters` entry is non-empty.
- `dump_shaders`: the layout above. In a preset the fields come in the order `passes`, `textures`, `feedback_pass`,
  `reference`, `values`, `unusable`, each left out when empty or `None`; in a pass, `shader` and then its lines in
  `PASS_LINES` order; `values` sorted by key; a shader's `name` before `reads`.
- `load_shaders`: `<shaders_dir>/<app>.json`, or `None` when there is none. A file that isn't JSON, has another
  `format`, an unknown or missing field, holds another app's facts, or isn't exactly what `dump_shaders` writes for its
  facts raises `ConfigError` naming the file and `reap-scan shaders accept`.
- `resolve_preset`: `KeyError` for a preset the facts don't hold. With `holds` left out, a preset stored as `unusable`
  raises `UnusablePreset` with the stored reason. With `holds`, the stored reason is ignored and each texture's path
  is asked of it: this is how the reader works `unusable` out. The walk is "A preset" above. The reasons, the first
  met standing:

```python
"a pass names a file the pack doesn't hold: {path}"        # the pass's shader isn't in facts.shaders
"it references a file the pack doesn't hold: {path}"        # neither a preset nor a values file of the facts
"a texture names a file the pack doesn't hold: {path}"      # holds(path) is false
"a path holds a wildcard RetroArch fills in as it runs: {path}"   # "$" in a pass's, a texture's or a reference's path
```

  A chain deeper than 16, a root with no passes, and a later reference that lists passes also raise `UnusablePreset`;
  the reader turns those three into scanner problems (Task 3), so no stored file holds them.

- [ ] **Step 1: Write the failing tests** in `tests/test_appdata_shaders.py`, over one made-up `ShaderFacts` built in
  the test module (`FACTS`): a root `crt/base` with two passes and a texture `LUT`; `crt/a` referencing it; `crt/p`
  referencing `crt/a.slangp` and `values/x.params`, which references `values/y.params`; each file setting `sat`.

```python
def test_a_preset_takes_its_chains_values_in_retroarchs_order():
    # root sat 1.1, a 1.2, y 1.3, x 1.4, p none: the last laid over is x
    assert resolve_preset(FACTS, "crt/p").values["sat"] == 1.4
    assert resolve_preset(FACTS, "crt/a").values["sat"] == 1.2
    assert resolve_preset(FACTS, "crt/base").values == {"sat": 1.1, "warpY": 0.05}   # warpY at its default

def test_a_line_no_pass_declares_is_not_a_value():
def test_a_value_that_is_not_a_number_is_zero():          # "abc" -> 0.0, "0.5f" -> 0.5
def test_a_referencing_file_replaces_a_textures_path_from_its_own_folder():
def test_a_stored_reason_is_raised():                     # pytest.raises(UnusablePreset, match="stock.slang")
def test_a_missing_pass_reference_texture_and_a_wildcard_each_give_their_reason():   # with holds
def test_shader_path():
    assert shader_path("a/b/c.slangp", "../../shaders/x.slang") == "shaders/x.slang"
    assert shader_path("a/c.slangp", "shaders\\x.slang") == "a/shaders/x.slang"
    assert shader_path("c.slangp", "../x.slang") is None and shader_path("a/c.slangp", "/x.slang") is None
def test_float32_is_the_shortest_decimal():               # float32(0.05) == 0.05; float32(0.1 * 2.0) == 0.2
def test_declared_merges_the_files_a_shader_reads():
def test_the_facts_round_trip(tmp_path):                  # save_shaders then load_shaders == FACTS
def test_a_hand_edited_file_is_refused(tmp_path):         # one space added: ConfigError, match="reap-scan shaders accept"
def test_another_format_and_another_app_are_refused(tmp_path):
def test_no_file_is_none(tmp_path):
```

- [ ] **Step 2: Run them, expecting ImportError.** `uv run pytest tests/test_appdata_shaders.py -q`
- [ ] **Step 3: Write `src/reap/appdata/shaders.py`** to the interfaces above, with `_json`, `_lines`, `_record`,
  `_text_field` and `_write_atomic` from `reap.appdata.common`. Add its names to `reap/appdata/__init__.py`.
- [ ] **Step 4: Run them, expecting a pass,** then the whole suite.
- [ ] **Step 5: Commit** `shader facts: the schema, the loader and resolve_preset`.

### Task 2: A preset's lines and a shader's declarations

**Files:**
- Create: `src/reap/scan/shaderpack.py`
- Test: `tests/test_scan_shaderpack.py`

**Interfaces:**
- Produces:

```python
ROOT = "assets/shaders/shaders_slang"

def parse_lines(text: str) -> tuple[list[str], dict[str, str]]
    # the #reference values in order, and each key's value; ScanError("#include") for an #include line

class Files:                                  # the pack's files, by path under the root
    def __init__(self, names: Iterable[str], read: Callable[[str], bytes]): ...
    def holds(self, path: str) -> bool
    def text(self, path: str) -> str          # UTF-8, or ScanError naming the file
    def lines(self, path: str) -> list[bytes] # \r dropped, split at \n

def declarations(files: Files, shader: str) -> tuple[str | None, list[str], dict[str, dict[str, ShaderParameter]]]
    # the pass file's name, the files it reads that declare something, and each such file's own declarations
```

- `parse_lines` follows "A preset's or a values file's lines" above, rule for rule.
- `declarations` follows "A shader file's parameters". Each of these raises `ScanError` starting with the file's path:
  a first line that isn't `#version `; an include the pack doesn't hold, or that leaves it; an include with no `"…"`;
  includes nested more than 32 deep; a second `#pragma name`; a `#pragma parameter` line RetroArch would refuse; an id
  two of the files declare differently; a `#pragma` or `#include` line that isn't UTF-8. A file is read once however
  many pass files include it.

- [ ] **Step 1: Write the failing tests.**

```python
def test_parse_lines_reads_a_preset_as_retroarch_does():
    refs, entries = parse_lines('#reference "../base.slangp"\n# a comment\nshaders = "2"  # two\n'
                                'alias0 = "a#b"\nsat = 1.10 trailing\nsat = "9"\nopen = "to the end\nno equals\n')
    assert refs == ["../base.slangp"]
    assert entries == {"shaders": "2", "alias0": "a#b", "sat": "1.10", "open": "to the end"}

def test_an_empty_value_is_kept():                        # alias0 = "" -> ""
def test_an_include_line_is_a_scanner_problem():

def test_declarations_follow_includes_and_work_out_a_missing_step():
    files = pack({"a.slang": '#version 450\n#pragma name Blur\n#pragma parameter sat "Saturation" 1.2 0.0 2.0 0.05\n'
                             '#include "inc/b.inc"\n#pragma include_optional "gone.inc"\n',
                  "inc/b.inc": '#pragma parameter warp "Warp" 0.05 0.0 0.25\n  #pragma parameter indented "no" 1 0 1 1\n'})
    name, reads, declared = declarations(files, "a.slang")
    assert name == "Blur" and reads == ["a.slang", "inc/b.inc"]
    assert declared["inc/b.inc"] == {"warp": ShaderParameter("Warp", 0.05, 0.0, 0.25, 0.025)}

def test_a_shader_retroarch_would_refuse_is_a_scanner_problem():   # parametrized: no #version, a missing include,
                                                                   # a text of 64 characters, two numbers, an id two ways
```

- [ ] **Step 2: Run them, expecting ImportError.**
- [ ] **Step 3: Write `parse_lines`, `Files` and `declarations`.**
- [ ] **Step 4: Run them, expecting a pass.**
- [ ] **Step 5: Commit** `reap-scan shaders: a preset's lines and a shader's declarations`.

### Task 3: Reading the pack from an APK

**Files:**
- Modify: `src/reap/scan/shaderpack.py`, `tests/apkbuild.py` (`make_apk(..., files=None)`: more zip members)
- Test: `tests/test_scan_shaderpack.py`

**Interfaces:**
- Consumes: Task 1's schema and `resolve_preset`; Task 2's `parse_lines`, `Files`, `declarations`; `reap.apk.inspect.inspect_apk`.
- Produces:

```python
def read_pack(apk: Path, app: str = "retroarch") -> ShaderFacts     # ScanError for a scanner problem
```

- `read_pack`: the build from `inspect_apk`; every `.slangp` under `ROOT/`; each file a `#reference` names that the
  pack holds and that isn't a `.slangp`, and theirs, into `values`; each file a pass names that the pack holds, through
  `declarations`; then `resolve_preset(facts, preset, holds=files.holds)` for each preset, its reason stored as
  `unusable`.
- Scanner problems, each `ScanError` starting with the file's path: a preset with references and `shaders`, or with
  neither; `shaders` that isn't a whole number from 1 to 64; a pass with no `shader<n>`; more than 64 textures, an id
  twice, or one with no path; a path that is absolute or leaves the pack; a values file that holds `shaders`; a chain
  over 16 deep, a root with no passes, a later reference that lists passes; no file under `ROOT/` at all. An APK that
  isn't a zip is `inspect_apk`'s `ApkError`.

- [ ] **Step 1: Write the failing tests,** over `pack_apk(tmp_path, files)`, a helper in the test module that writes
  `make_apk("com.retroarch.aarch64", 1763607214, "1.22.2_GIT", files={ROOT + "/" + path: text})`.

```python
def test_read_pack_reads_a_preset_its_texture_and_its_values(tmp_path):
    # shaders = 1, shader0, filter_linear0, scale_type0, textures = "LUT", LUT, LUT_linear, sat, parameters = "sat"
    facts = read_pack(pack_apk(tmp_path, SMALL))
    preset = facts.presets["crt/one"]
    assert preset.passes == (ShaderPass("crt/shaders/one.slang", {"filter_linear": "true", "scale_type": "viewport"}),)
    assert preset.textures == {"LUT": ShaderTexture("crt/shaders/lut.png", {"linear": "false"})}
    assert preset.values == {"sat": "1.0"} and preset.unusable is None       # the parameters line is dropped
    assert facts.build == ShaderBuild("com.retroarch.aarch64", 1763607214, "1.22.2_GIT", facts.build.sha256)

def test_a_referenced_values_file_and_its_own_reference_are_stored(tmp_path):
def test_each_reason_reaches_a_preset_through_its_chain(tmp_path):
    # top -> mid -> base, base's pass file missing: all three carry the reason, naming the file
def test_a_wildcard_in_a_values_files_reference_makes_its_presets_unusable(tmp_path):
def test_a_shape_the_reader_doesnt_know_is_a_scanner_problem(tmp_path):     # parametrized: both, neither, shaders = 0
def test_an_apk_with_no_shaders_is_a_scanner_problem(tmp_path):
def test_what_read_pack_gives_is_what_load_shaders_reads_back(tmp_path):
```

- [ ] **Step 2: Run them, expecting a failure.** - [ ] **Step 3: Write `read_pack`.**
- [ ] **Step 4: Run them and the whole suite.**
- [ ] **Step 5: Commit** `reap-scan shaders: read the pack out of an APK`.

### Task 4: The APK, the report and the command

**Files:**
- Modify: `src/reap/scan/shaderpack.py` (`pack_apk`, `compare_shaders`, `ShaderReport`, `Use`),
  `src/reap/scan/compare.py` (`Report._header`, so a report can word its first line), `src/reap/scan/cli.py`
- Test: `tests/test_scan_shaderpack.py`, `tests/test_scan_cli.py`

**Interfaces:**
- Produces:

```python
ABIS = ("arm64-v8a",)      # what the pack's rules are asked for: reap's RetroArch is com.retroarch.aarch64

def pack_apk(http: Http, apks_dir: Path, pack_dir: Path, pack_id: str) -> Path
    # the APK the pack's rules give for the entry, at <apks_dir>/<sha256>.apk; <apks_dir>/index.json maps its URL to
    # the sha256, and a URL it holds, whose file is there, isn't asked for again. ScanError for a pack, an entry or a
    # download that fails, or a body shorter than its Content-Length.

@dataclass(frozen=True)
class Use: label: str; preset: str; parameters: tuple[str, ...] = ()      # what a built-in name uses; S3 makes them

def compare_shaders(stored: ShaderFacts | None, new: ShaderFacts, uses: Iterable[Use] = ()) -> ShaderReport
```

- `ShaderReport(Report)`: first line `retroarch shaders 1.22.2_GIT (build 1763607214) against the stored facts (build
  1763607214)`, or `against no stored facts`. With nothing stored: `No stored facts yet: 1822 presets (479 unusable),
  22 values files, 1089 shader files, 6428 parameters. Accept to store them.`
- The items, one line each:
  - `build: 1.22.2_GIT (1763607214) -> 1.23.0 (1771000000)`, Changed; a new sha256 alone is Changed too;
  - `preset <path>` New or Gone, a New one with ` (unusable: <reason>)`; Changed names the fields that differ, and for
    `values` the keys;
  - `values <path>` the same;
  - `shader <file>` New or Gone; Changed for its `name` or `reads`;
  - `parameter <id> in <file>` New or Gone; Changed with each of the five that differs, `default 1.2 -> 1.0`.
- Broken, from `uses`, against the new facts: `<label>: preset <path> is gone`; `<label>: preset <path> is unusable:
  <reason>`; `<label>: <path> no longer declares <id>`.
- `reap-scan shaders scan [--apk FILE]`: the APK is `FILE`, or `pack_apk` with `apps.retroarch.pack_id` from
  `data/defaults.yaml`, `var/sources/apks` and `var/cache/packs`. An APK whose package isn't `apps.retroarch.package` is
  a scanner problem. It prints the report and exits 1 for a scanner problem, a fetch that failed, or anything Broken.
- `reap-scan shaders accept [--apk FILE]`: the same read; nothing is written while a scanner problem is open or
  anything is Broken. A stored file it can't read is replaced, and it says so. It prints `retroarch shaders: accepted
  1.22.2_GIT (build 1763607214): 1822 presets (479 unusable), 22 values files, 1089 shader files, 6428 parameters`.
- `main(..., http=None)`: the seam for tests. `_uses(data_dir) -> tuple[Use, ...]` returns `()`: S3 fills it from the
  built-in table of names.

- [ ] **Step 1: Write the failing tests.**

```python
# tests/test_scan_shaderpack.py
def test_pack_apk_downloads_once(tmp_path):               # FakeWeb: the pack's release, its file, three pages, the APK;
                                                          # a second call makes no request for the APK
def test_a_short_download_is_refused(tmp_path):
def test_compare_reports_new_gone_and_changed():
def test_a_name_that_uses_what_is_gone_is_broken():       # uses=[Use("shaders.crt", "crt/one", ("sat",))]

# tests/test_scan_cli.py
def test_shaders_scan_then_accept_then_no_change(tmp_path):
    # scan --apk: "No stored facts yet", exit 0; accept --apk: writes data/shaders/retroarch.json, which load_shaders
    # reads; scan --apk again: "No change."
def test_shaders_scan_reports_a_changed_pack(tmp_path):   # a second APK with one default changed: one Changed line
def test_shaders_accept_refuses_an_apk_of_another_package(tmp_path):
def test_a_scanner_problem_stops_accept(tmp_path):
```

- [ ] **Step 2: Run them, expecting failures.** - [ ] **Step 3: Write the code.**
- [ ] **Step 4: Run them and the whole suite, on both Pythons.**
- [ ] **Step 5: Commit** `reap-scan shaders: scan and accept`.

### Task 5: The stored file, from the real APK

**Files:**
- Create: `src/reap/data/shaders/retroarch.json`
- Modify: `tests/test_builtin_data.py`

- [ ] **Step 1: Accept.** In a scratch workspace outside the repository:
  `uv run reap-scan --repo <this checkout> shaders accept --apk <reap's cached RetroArch APK>`, the file with sha256
  `7bd5d208…20ad213`. Its counts must be the case set's: 1,822 presets, 479 unusable, 22 values files, 1,089 shader
  files, 6,428 parameters. A count that differs is looked into before anything is committed, and the case set or the
  reader corrected.
- [ ] **Step 2: Try the download once,** `uv run reap-scan --workspace <scratch> shaders scan`: it resolves through the
  pack, downloads into `var/sources/apks/`, and says No change if the buildbot still serves that build. If the network
  refuses it, say so in the task file; the path is covered by its test.
- [ ] **Step 3: One shipped-data test,** which fails when a change to the dumper or the loader leaves the shipped file
  unreadable:

```python
def test_the_shipped_shader_facts_load_and_every_usable_preset_resolves():
    facts = load_shaders(data_dir() / "shaders", "retroarch")
    for name, preset in facts.presets.items():
        if preset.unusable is None:
            resolve_preset(facts, name)
```

- [ ] **Step 4: Measure the load** on the real file: bytes, and the best of five of `load_shaders`. Correct "What the
  file costs" and the docs' sentence to the measured numbers.
- [ ] **Step 5: Commit** `shader facts: RetroArch 1.22.2's pack, accepted`.

### Task 6: Docs and backlog

**Files:**
- Modify: `docs/spec.md` (Status, feature 13), `docs/topics/scanning.md`, `docs/architecture.md`,
  `docs/topics/install.md` (the `var/` tree), `tasks/backlog.md`

- [ ] **Step 1: `docs/spec.md`.** Feature 13 gains a bullet: `reap-scan shaders` reads the shader pack inside the
  RetroArch APK reap installs: every preset, and every parameter each shader declares. Status names it among what is
  built for feature 13, and says nothing uses the facts yet.
- [ ] **Step 2: `docs/topics/scanning.md`.** The intro's list gains the part. A new section, "The shader pack": the
  file and its fields (the table above), where the APK comes from and its cache, what the reader reads and by which
  rules of RetroArch's, the four reasons, the scanner problems, the report, and what loading costs. "Running it" gains
  the two commands, their exit codes, and that only `shaders` without `--apk` reaches the network beside the pack's
  pick.
- [ ] **Step 3: `docs/architecture.md`.** Modules: `appdata/shaders.py`, `scan/shaderpack.py`, `data/shaders/<app>.json`,
  the CLI row, the `reap.data` line. Testing seams: the made-up APK with a pack in it, and `http=` on the maintainer
  CLI. "Where revision 2 plugs in": the diagram's line and the two units' rows.
- [ ] **Step 4: `docs/topics/install.md`:** `sources/apks/` in the `var/` tree.
- [ ] **Step 5: `tasks/backlog.md`:** a line for S3 (fill `_uses`; where the config loads the facts; Mega Bezel's 333),
  one for S4 (RetroArch's limits on one pack preset aren't checked), one for whoever next scans (the nightly run doesn't
  call `reap-scan shaders`).
- [ ] **Step 6: Run `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`.**
- [ ] **Step 7: Commit** `docs: the shader pack's facts`.

### Task 7: Review

- [ ] **Step 1:** a fresh Opus agent reads the branch's diff against `main`, the design's sections 1 and 3 and
  RetroArch's six files, with no summary of this plan's reasoning, and reports findings with line numbers.
- [ ] **Step 2:** each finding is checked against the code and the source it cites before it is taken; what is taken is
  fixed and tested, what isn't is recorded with why in the task file.
- [ ] **Step 3:** both suites again; the task file's status, stamps and progress brought up to date; commit.

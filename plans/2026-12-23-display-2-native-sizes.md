# Display Plan 2, Native Sizes: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> Every subagent runs on Opus. Each implementer commits its own task on this branch.

**Goal:** `reap-scan cores` reads the frame each core hands RetroArch while a game runs, and the aspect it reports with
it, into `native` in `data/cores/<core>.scan.json`; PPSSPP's, Dolphin's and Flycast's scanners read their app's 1x size
into `native` in its stored scan.

**Architecture:** One reader, `reap.scan.apps.native`, serves the cores and the apps. A `Frame` says where each of three
numbers is: `Read` (a file and a pattern) or `Stated` (the value, with the lines it rests on). The 24 cores' `Frame`s are
in their `Spec`s, which move to a module of their own, `reap.scan.corespecs`. The type that both stored files hold,
`Native`, is in `reap.appdata`.

**Tech Stack:** Python ≥ 3.11, PyYAML, pytest, `git` 2.45+ (maintainers only).

**Spec:** section 2 of `plans/2026-12-22-display-first-pieces-design.md`, approved 2026-12-23. It is on branch
`claude/display-research-6a517d` (`c0e3bf2`) until that merges: `git show
claude/display-research-6a517d:plans/2026-12-22-display-first-pieces-design.md`.

**Not in this plan:** anything that uses a native size (plan 4); ARMSX2's and hakuX's 1x sizes (plan 3); the screen
(plan 1); `src/reap/settings/`, which another thread is changing.

**Status: approved 2026-12-23** ("Approve as recommended"), with the 14 other pairs written in as Task 5 before the run.
The code below was run in a scratch copy of the repository at `0148e72`: each task's commit passes the whole suite, and
the last passes it on 3.14 and 3.11. During the run, two agents worked out every number again from the cores' source,
before reading the plan's. They disagree with two, the Jaguar's width and Dolphin's aspect (below); both stay as approved.
Many of the lines the numbers rest on changed, and the `Frame`s below hold the corrected ones.

**Run 2026-12-23,** all seven tasks; the record is `tasks/2026-12-23-display-2-native-sizes-run.md`. The blocks below are what
each task built, Tasks 1 and 2 as their reviews left them. After Task 6 a round of fixes on the cores' frames and a last one
on the whole branch changed some of them, so for the code read the branch. This part, down to "Global Constraints", is kept
true to it.

## Decided by the user, 2026-12-23

1. **A per-game system names the line that says so.** The design has `null` for the arcade systems, the Neo Geo and the
   Saturn and says nothing about what backs it. A bare `null` would be a note nothing checks, so each names the line
   that takes its size from the game, and a scan says when that line goes.
2. **Every pair of system and core a config can use is read,** not only the 33 defaults: a config may put a system on
   another of reap's cores, and ES-DE lists 14 such pairs, such as the Game Boy on mGBA and the Genesis on PicoDrive. The
   design says a size holds "whichever core a config runs the system on". They are Task 5.
3. **The Jaguar stays at 320x240.** Every Jaguar game sets its own width and height (`src/tom/tom.c:1876-1944`), and the
   core reports 320x240 until it does; 240 lines is also what the core falls back to. In a game with another height,
   RetroArch may pick another multiple than the one plan 4's rule names.
4. **Five sizes stay as stored for now,** though the source points elsewhere ("Keep them", after the run): the Jaguar's
   and the SuperGrafx's width, PicoDrive's Master System, the Commodore 64's PAL frame, and Dolphin's one aspect for the
   GameCube and the Wii. What a running game shows may change one; the backlog says where each is looked at.

## The pieces

```
 a core's source ── reap-scan cores ─┐                                  ┌─► data/cores/<core>.scan.json   native: one entry a system
   Spec.native, in scan/corespecs.py │     scan/apps/native.py          │
                                     ├──►  read_natives(tree, frames) ──┤
   FRAME, in each of three scanners  │     Read · Stated · PerGame      │
 an app's source ── reap-scan apps ──┘                                  └─► data/apps/<app>.scan.json     native: the 1x size
                                                    │
                                 a pattern or a line that no longer matches: a scanner problem
                                 a number that reads differently: Changed, with its files and lines
```

| file | what it does |
|---|---|
| `src/reap/appdata/native.py` (new) | `Native`: a size and an aspect, checked, the aspect kept to three places; to and from JSON |
| `src/reap/appdata/cores.py`, `scan.py` | `native` in both stored shapes |
| `src/reap/scan/apps/native.py` (new) | the reader, and `Read`, `Stated` and `PerGame`, the ways to say where a size is |
| `src/reap/scan/corespecs.py` (new) | `Spec` and `SPECS`, moved from `cores.py`, with the 24 cores' frames |
| `src/reap/scan/cores.py`, `compare.py`, `cli.py` | the report and `accept` |
| `src/reap/scan/apps/ppsspp.py`, `dolphin.py`, `flycast.py` | a `FRAME` each |

The reader sits in `scan/apps/` beside `cpp.py`, which it uses: in `scan/`, importing it first would load the scanners,
which import it back.

## The two schemas

A core's (`data/cores/genesis_plus_gx.scan.json`, as the scratch run wrote it):

```json
{
  "format": 1,
  "core": "genesis_plus_gx",
  "source": {"repository": "https://github.com/libretro/Genesis-Plus-GX.git", "branch": "master", "commit": "51348f65738b0c75f4b8b4488fbc67645e3769af"},
  "library_name": "Genesis Plus GX",
  "native": {
    "sega_cd": {"size": [320, 224], "aspect": 1.306},
    "sega_game_gear": {"size": [160, 144], "aspect": 1.333},
    "sega_genesis": {"size": [320, 224], "aspect": 1.306},
    "sega_master_system": {"size": [256, 192], "aspect": 1.524},
    "sega_sg_1000": {"size": [256, 192], "aspect": 1.524}
  },
  "options": null
}
```

An app's stored scan gains one line after `input` (PPSSPP's shown). The other six apps get `"native": null`:

```json
  "native": {"size": [480, 272], "aspect": 1.765},
```

| field | holds | checked |
|---|---|---|
| `size` | the frame's width and height | two whole numbers above 0 |
| `aspect` | width over height, as the picture is shown | a number above 0, stored to three places |
| `null` in a core's | each game has its own size | |
| `null` in an app's | the app has no one size, or its scanner reads none: ARMSX2 and hakuX until plan 3 | |

`format` stays `1` and `5`. The 24 cores' files and the 9 stored scans change shape in Task 1.

## How each core's numbers are found

Read at each core's stored commit, then again at its branch's head on 2026-12-23. 16 of the 24 heads had moved, and all
47 pairs of core and system read the same at both. (With the one-place rule the reader has since, VICE's older commit is
refused: it holds one of the lines three times.) **R** is read by a pattern, **S** stated; either way with the lines it
rests on. The letters are width, height, aspect. Every option that changes an ordinary game's frame is pinned at its
default.

The 33 systems on their default cores (Task 4):

| core | system | size, aspect | | where the numbers are |
|---|---|---|---|---|
| a5200 | Atari 5200 | 320x224, 1.333 | RRR | the two `#define`s the frame is handed over with; `4.0f / 3.0f` |
| bluemsx | Colecovision | 272x240, 1.133 | SSS | the buffer's 272 and the VDP's 240 lines, uncut while the overscan option is off. The core reports an aspect of 0, for which RetroArch takes 272/240 |
| fbneo | arcade, Neo Geo | `null` | | `BurnDrvGetFullSize(&nGameWidth, &nGameHeight)` |
| gambatte | Game Boy, Color | 160x144, 1.111 | RRS | two `#define`s, with the callback that takes them; the aspect is one over the other |
| genesis_plus_gx | Genesis, Sega CD | 320x224, 1.306 | SSS | the VDP's mode in `core/system.c`, with its border, filter and interlace options off; the aspect from the TV's sample rate over the dot clock |
| | Master System, SG-1000 | 256x192, 1.524 | SSS | the mode the VDP starts in, in `core/vdp_ctrl.c`; the same formula |
| | Game Gear | 160x144, 1.333 | SSS | the same less 48 a side and 24 above and below; the aspect's own line, 6/5 of the frame's |
| handy | Lynx | 160x102, 1.569 | RRS | two `#define`s; the aspect is one over the other |
| mame2003_plus | arcade | `null` | | `vis_width = visible_area.max_x - visible_area.min_x + 1`, an area each game sets |
| mednafen_ngp | Neo Geo Pocket, Color | 160x152, 1.053 | RRR | the frame's own `160` and `152`; the aspect's `#define` |
| mednafen_pce_fast | TurboGrafx-16, CD | 256x240, 1.215 | SSS | `defined_width[3]`; lines 3 to 242, two options' defaults; 6/5 times 243/240 |
| mednafen_supergrafx | SuperGrafx | 352x240, 1.257 | SSS | the same lines; the width and the pixel shape of its 352-wide mode |
| mednafen_vb | Virtual Boy | 384x224, 1.714 | SSS | `vip.c`'s default case, right while the 3D option is `anaglyph` and no headset or stereo display shows both eyes |
| mesen | NES, Famicom Disk System | 256x240, 1.219 | SSS | 256 and 240 less four overscan options, all `None`, with its filter off; 128/105 |
| mesen-s | Super Game Boy | 256x239, 1.224 | SSS | `Ppu::SendFrame`, two overscan options; 8/7 pixels; and the model option's default, by which a game without colour is a Super Game Boy one |
| mgba | Game Boy Advance | 240x160, 1.5 | RRS | two enum values in `gba/interface.h` |
| mupen64plus_next | N64 | 640x480, 1.333 | RRS | the default of the core's own resolution option; the aspect option's default |
| neocd | Neo Geo CD | 304x224, 1.357 | SRS | 320 less an overscan option's 8 a side; 1:1 pixels, another option's default |
| picodrive | 32X | 320x224, 1.429 | RRS | one declaration in `pico/draw.c`; square pixels, an option's default |
| pokemini | Pokémon Mini | 384x256, 1.5 | SSS | 96x64 times the scale option's default, 4 |
| prosystem | Atari 7800 | 320x223, 1.333 | SSR | the NTSC visible area in `core/Region.c`: lines 26 to 248 |
| snes9x | SNES | 256x224, 1.333 | SSS | `SNES_WIDTH`, `SNES_HEIGHT` while overscan is cropped and its filter and HD Mode 7 are off; the aspect option's default |
| stella | Atari 2600 | 160x228, 1.203 | SSS | the TIA's 160 pixels, the frame manager's 228 NTSC lines, the core's pixel-aspect formula |
| vice_x64sc | Commodore 64 | 384x272, 1.322 | SSS | the VIC-II's normal PAL borders: 320 + 2 × 32, lines 16 to 287; a PAL machine is the model option's default |
| virtualjaguar | Jaguar | 320x240, 1.333 | SSS | `game_width = 320 * shadowHiresN`, what the core starts at, with the resolution option at `1x`; the widescreen option is off |
| yabasanshiro | Saturn | `null` | | `VIDCore->GetNativeResolution(&game_width, …)`, while the resolution option is `original` |

The 14 other pairs (Task 5):

| core | system | size, aspect | | where the numbers are |
|---|---|---|---|---|
| bluemsx | SG-1000 | 272x240, 1.133 | SSS | the Colecovision's frame: the core draws every machine the same |
| fbneo | MAME's arcade sets | `null` | | as its own arcade games |
| mednafen_supergrafx | TurboGrafx-16, CD | 256x240, 1.219 | SSS | the SuperGrafx's lines, in the 256-wide mode |
| mesen-s | SNES | 256x239, 1.224 | SSS | the Super Game Boy's frame |
| mesen-s | Game Boy, Color | 160x144, 1.270 | SSS | `Core/EmuSettings.cpp:220-225`, which cuts a Game Boy's picture out of a 256x239 one; it keeps the SNES's 8/7 pixels |
| mgba | Game Boy, Color | 160x144, 1.111 | RRS | two enum values in `internal/gb/video.h` |
| mgba | Super Game Boy | 256x224, 1.143 | RRS | two more, with the border option on |
| picodrive | Genesis, Sega CD | 320x224, 1.429 | RRS | the 32X's declaration |
| picodrive | Master System | 256x192, 1.333 | RRS | one declaration in `pico/mode4.c` |
| picodrive | Game Gear | 160x144, 1.111 | RRS | the LCD case in the same function |

The apps, each at its reviewed release:

| app | 1x | where |
|---|---|---|
| PPSSPP `v2.0.2` | 480x272, 1.765 | `GPU/Common/PresentationCommon.cpp:1356-1357`, `480 * zoom` and `272 * zoom`; `:809`, the picture's place on the screen |
| Dolphin `2609b` | 640x528, 1.333 | `Source/Core/VideoCommon/VideoCommon.h:15-16`, `EFB_WIDTH`, `EFB_HEIGHT`; `Source/Core/Core/HW/VideoInterface.cpp:575`, a full TV picture's 4:3 |
| Flycast `v2.7` | 640x480, 1.333 | `core/ui/settings_video.cpp:162`, `:166`; `core/rend/transform_matrix.cpp:324` |

**What the source says that the design doesn't:**

- **The Atari 2600's frame is 160x228, not 320x228.** Stella hands RetroArch a 160-wide frame
  (`src/os/libretro/libretro.cxx:1870-1873`) and reports 320 beside it. By the design's definition the frame is what
  counts. None of the design's answers changes: the rule works the width out from the height and the aspect.
- **No Jaguar game draws 320 wide.** At the head the core hands over 1409 over the game's pixel width: 352, 281, 469 or
  704, and 352x240 is the mode the chip starts in (`src/tom/tom.c:1965-2017`). 320x240 is only what the core reports
  before the first frame. The width stays as decided (3 above); the height and the aspect are the starting mode's
  too. Six retail games start at 640x480 and draw at twice their size, since the core turns its 2x option on for them by
  default: Alien vs Predator, Doom, Hover Strike, I-War, Missile Command 3D and Skyhammer (`src/core/titledb.c`).
- **A Commodore 64 game may run on an NTSC machine.** The model option's default is `C64 PAL auto`: a game whose path says
  `(USA)`, `(Japan)`, `(Japan, USA)` or `NTSC` gets an NTSC C64, 384x247 at 1.166 (`libretro/libretro-core.c:2020-2033`). What is
  stored is the PAL machine's, 384x272 at 1.322.
- **Dolphin has no one shape.** It works out each game's from how its video mode fills a TV line: 1.215 for a 640x480
  mode, 1.302 for 640x448, and a third wider, 1.621 and 1.736, for a game it finds was drawn for a wide TV
  (`VideoInterface.cpp:490-578`, `VideoCommon/Present.cpp:503-508`). 1.333 is a full TV picture's. A GameCube game is
  near it on either side (1.367 at 720x480). A Wii game is a third wider by default, since the emulated console's own
  setting asks for it; Dolphin's own files hold 425 Wii disc games to 4:3. reap runs both consoles on Dolphin, and its
  stored scan has one shape for the app.
- **Between VICE's stored commit and its head, the line that sets the size moved to another file.** The number is the
  same. The `Spec` names a line both have. It's the kind of change the pinned lines are for, seen before the first run.
- **One system has another shape on another core.** The Game Gear is 1.333 on Genesis Plus GX and 1.111 on PicoDrive, and
  the Game Boy 1.111, 1.143 with a border, or 1.270. So plan 4 has to look a frame up by core and system together.
- **Mesen-S looks for `SGB2.sfc`, not `SGB1.sfc`,** while its "Use SGB2" option is at its default, on
  (`Libretro/libretro.cpp:120`, `Core/FirmwareHelper.h:116-120`). reap's mapping asks for `SGB1.sfc`, so with only that
  file a Super Game Boy game is drawn as a plain Game Boy's, 160x144. That is the system-files work's to fix, not this
  plan's: Task 7 puts it in the backlog.

**A person's judgement, in the `Spec`s, for a reviewer to check:**

- **A mode where a system has several:** the Genesis and the Sega CD at 320 wide, not 256; the PC Engine at 256, not 352
  or 512; the SuperGrafx at 352, not 256 or 512; the SNES at 256, not 512; the Master System at 256, not the 248 that PicoDrive
  draws while a game leaves its left column blank, as the console starts.
  For the Genesis in Genesis Plus GX and the PC Engine in Beetle PCE Fast another width changes neither the height nor
  the aspect. In Beetle SuperGrafx it changes the aspect (1.219 for 1.257), and in PicoDrive (1.143 for the Genesis's
  1.429, 1.292 for the Master System's 1.333).
- **Modes of another height:** a SNES game in a hi-res mode is 512 wide, and 448 high in Snes9x where it interlaces or 478
  in Mesen-S, at the same aspect. A Master System game in the 224-line mode is 256x224: 1.306 in Genesis Plus GX, 1.143 in
  PicoDrive. A Game Gear cartridge in the Master System's mode is 256x192: 1.6 and 1.333.
- **The SuperGrafx's mode isn't settled from source:** 352 is the width of the clock that Daimakaimura's 320 columns take
  (FBNeo draws it 320 wide), and 1941's 224 fit the 256-wide one; no source says what the others use. RetroArch logs the
  size a running game sets, so running one settles it: Task 7 puts it in the backlog.
- **An ordinary game of its system:** a Lynx game that asks to be turned is 102x160. A Game Boy game with Super Game Boy
  features and no colour is 256x224 on mGBA, and any without colour is 256x239 on Mesen-S where the Super Game Boy's BIOS is.
  Neither is what is stored for the Game Boy.

## Enforced by code, or convention

| | |
|---|---|
| both files' shape, and no edit by hand | code: `Native`, `dump_core`, `dump_stored`; the loaders refuse anything `accept` wouldn't write |
| every core has a frame for each system it runs by default or ES-DE has a command for, and the stored facts match the `Spec`s | code: two tests |
| a stated value, and a per-game system, rests on at least one line | code: the reader refuses one with none |
| a core's size names the line that hands it over, and its aspect the one that reports it | code: a test |
| the stored numbers are the `Spec`s' | code: a test for the stated ones; for the read ones, `reap-scan cores scan` |
| a line a number rests on matches one place in its file | code: the reader refuses a second match. A pattern that spans a function can still hide one, and one in the wrong function isn't seen: a person, in review |
| a line that gives or backs a number is still there | code: every `reap-scan cores scan` and `apps scan` |
| an option's default is the one the frame assumes | code: for a core, `_default` matches that option's own default; for an app, its stored scan holds each setting's default and reports a changed one |
| a stated value is right, and its lines are all of what it rests on | a person, in review. A core that adds a new condition beside the pinned lines isn't seen |
| a frame is what the core does on a device | nothing here: the design's device check D |

## Global Constraints

- Python ≥ 3.11; no dependency beyond PyYAML; every file read or written as `encoding="utf-8"`.
- **Every fact comes from the scanner.** Nothing writes a `native` by hand but Task 1's empty values and Task 6's three,
  which `scan --reviewed` then has to reproduce.
- **No format number moves:** `CORE_FORMAT` stays `1` and `FORMAT` stays `5` (the user, D1).
- Nothing under `src/reap/settings/` or `src/reap/config/` changes. No device is used.
- **`diff` blocks apply with `git apply`** from the repository root. Where `main` has moved the lines, make the same
  edit by hand, and say so in the task's report.
- Run the whole suite on both Pythons before each commit: `uv run pytest -q` and `uv run --isolated --python 3.11
  pytest -q`. They can run at the same time. The tests to watch are named in each task.
- A commit message is a subject line only. Never merge, push or rebase.
- Follow the task-file rule: one task file for the run, `tasks/<date +%F>-display-2-native-sizes-run.md`, kept current,
  and every leftover in `tasks/backlog.md` before the run is called done.

## Review Focus

- **A stored file from before this change** (another branch's, or a merge that drops the line) is refused, naming the
  file, never read as "no size": Task 1.
- **A line that ends in a space or a carriage return** still matches (Beetle NeoPop's `#define` has one): Task 2.
- **A pattern that finds two numbers** is a scanner problem, not the first one found: Task 2.
- **An option whose default changes** is a scanner problem even when a later option has the old default: Task 4.
- **A line commented out with `//`** doesn't count; one inside `/* */` still does. That limit is the core reader's
  already (`tasks/backlog.md`, 2026-11-09 impl-09 final review): Task 2.

## Before Task 1

- [ ] **Read** `CLAUDE.md`, `docs/architecture.md`, `docs/topics/scanning.md` ("Cores", "The app scan", "Building or
  fixing a scanner", "Keeping up with releases") and the spec's section 2.
- [ ] **Check what moved:** `git diff --stat 0148e72..HEAD -- src/reap/appdata src/reap/scan tests docs`. If plan 3 has
  landed, two more stored scans have changed; Task 1's script handles that, and Task 6's test then names five apps.
- [ ] **Backlog lines that touch these files:** `scan/cores.py` (block comments; the `where` of a name read from a
  macro) and `reap-scan cores` having no `--reviewed`: both wait on the core options plan and stay. `appdata/cores.py`'s
  stale docstring about `CORE_FORMAT`: Task 1 fixes it, and Task 7 trims its line.
- [ ] **Start the run's task file.**

---

### Task 1: The docs, and `native` in both stored shapes

The docs come first (`CLAUDE.md`: a feature's change goes in `docs/spec.md`, then its topic doc). They describe the
branch once Task 6 is done.

**Files:**
- Modify: `docs/spec.md`, `docs/topics/scanning.md`, `docs/architecture.md`
- Create: `src/reap/appdata/native.py`
- Modify: `src/reap/appdata/__init__.py`, `src/reap/appdata/cores.py`, `src/reap/appdata/scan.py`
- Modify: `src/reap/data/cores/*.scan.json` (24), `src/reap/data/apps/*.scan.json` (9)
- Test: `tests/test_appdata.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `Native(size: tuple[int, int], aspect: float)`; `native_json(n: Native | None) -> dict | None`;
  `native_from(data, path: str) -> Native | None`; `StoredCore(core, source, library_name, native={}, options=None)`;
  `Facts(..., systems=None, native=None)`. All from `reap.appdata`.

- [ ] **Step 1: Edit the docs**

`docs/spec.md`:

```diff
diff --git a/docs/spec.md b/docs/spec.md
index 2924c58..82f8721 100644
--- a/docs/spec.md
+++ b/docs/spec.md
@@ -266,8 +266,9 @@ checked, and on which device.
     the app's own settings import, scripted taps over adb, or by hand; the middle two aren't built yet.
   - `reap-scan models` probes a model's controller: what each button sends, in each arrangement the
     model offers.
-  - `reap-scan cores` reads each RetroArch core's `library_name` from its source, at the head of the
-    branch the libretro buildbot builds it from. RetroArch names a core's own folder and files after it.
+  - `reap-scan cores` reads two facts of each RetroArch core from its source, at the head of the branch the libretro
+    buildbot builds it from: its `library_name`, which RetroArch names the core's own folder and files after, and the
+    size and shape it draws each system at. PPSSPP's, Dolphin's and Flycast's scanners read their app's own size.
   - `reap-scan folders import` stores each system's folder under `folders.roms`, from a library layout
     (copy-library's ES-DE layout), checked against ES-DE's systems.
   - A new release is scanned and compared with the stored scan. It's accepted only when nothing a
@@ -278,7 +279,8 @@ checked, and on which device.
   - code that re-reads named files on every release keeps those facts current, so reap can say what
     it can set and what it can't;
   - a core's `library_name` is a folder RetroArch looks in, so it's read from source like a key: a wrong
-    one would put the core's file where RetroArch never looks, and no `plan` would show it.
+    one would put the core's file where RetroArch never looks, and no `plan` would show it;
+  - the size a core draws at is often not the console's, so what scales it needs the core's own.
 - **Details:** [scanning.md](topics/scanning.md)
 
 ### 14. Writing app settings
```

`docs/topics/scanning.md`:

````diff
diff --git a/docs/topics/scanning.md b/docs/topics/scanning.md
index 4290c0a..69195db 100644
--- a/docs/topics/scanning.md
+++ b/docs/topics/scanning.md
@@ -9,7 +9,8 @@ current with `reap-scan`, usually an agent. Users never run `reap-scan`. What th
 - **`reap-scan apps`:** reads each app's source at a release, with one scanner per app, and records
   every key in the files the scanner parses ([Keeping up with releases](#keeping-up-with-releases)
   says what else a scanner promises).
-- **`reap-scan cores`:** reads each RetroArch core's `library_name` from its source ([Cores](#cores)).
+- **`reap-scan cores`:** reads each RetroArch core's `library_name`, and the frame it draws each system at, from its
+  source ([Cores](#cores)).
 - **`reap-scan models`:** probes a model's controller on a device you hold.
 - **`reap-scan folders`:** imports each system's folder under the ROM folder from a library layout ([The folder
   table](#the-folder-table)).
@@ -52,6 +53,7 @@ maintainer decides about the app goes in the mapping.
 | `version` | the version name the source declares |
 | `places` | every folder and file of the app that reap finds or changes, one per line ([Places](#places)) |
 | `input` | how the app handles input: whether it detects a pad (`autodetect`: `by_name`, `by_keycode`, `by_guid` or `none`), and its hotkey-modifier key if it has one; or `null` |
+| `native` | the app's 1x size: the `size` its resolution setting multiplies and the `aspect` it's shown at ([Native sizes](#native-sizes)); `null` for an app with no one size, and for one whose scanner reads none |
 | `systems` | for a frontend, the systems it lists: for each system name, its `folder` under the ROM folder and its `commands` in the frontend's order (each a `label`; the `emulator` rule it names, if it names one, and that rule's `packages`; and the `core` file where the emulator is RetroArch), one system per line ([Systems](#systems)); `null` for other apps |
 | `keys` | every key (below) |
 
@@ -122,6 +124,7 @@ RetroArch's, abridged:
     "states": {"kind": "folder", "purpose": "states", "at": [{"base": "data", "path": "states", "when": "always"}], "moved_by": [{"by": "key", "file": "retroarch.cfg", "key": ["savestate_directory"]}]}
   },
   "input": {"autodetect": "by_name", "modifier": "input_enable_hotkey"},
+  "native": null,
   "systems": null,
   "keys": [
     {"file": "retroarch.cfg", "key": ["cheevos_password"], "type": "string", "secret": true},
@@ -466,7 +469,7 @@ the app, and at most `system_files` beside it ([Apps with no public source](#app
 ### Cores
 
 Each of reap's 24 cores has one file, `src/reap/data/cores/<core>.scan.json`, its stored facts, generated by
-`reap-scan cores accept`. There's no mapping per core: nothing about a core is a maintainer's decision.
+`reap-scan cores accept`. There's no mapping per core: what a maintainer judges in reading one is in its `Spec`.
 
 ```json
 {
@@ -474,6 +477,9 @@ Each of reap's 24 cores has one file, `src/reap/data/cores/<core>.scan.json`, it
   "core": "snes9x",
   "source": {"repository": "https://github.com/libretro/snes9x.git", "branch": "master", "commit": "fae2fea08f74180759ef540ee94259213f503480"},
   "library_name": "Snes9x",
+  "native": {
+    "nintendo_snes": {"size": [256, 224], "aspect": 1.333}
+  },
   "options": null
 }
 ```
@@ -482,15 +488,17 @@ Each of reap's 24 cores has one file, `src/reap/data/cores/<core>.scan.json`, it
 |---|---|
 | `format` | the schema version, `1`. Another is refused, with a message to accept the core again |
 | `core` | reap's key for the core; it must be the file's own name |
-| `source` | the `repository`, the `branch` the libretro buildbot builds the core from, and the `commit` at the branch's head when the name was read |
+| `source` | the `repository`, the `branch` the libretro buildbot builds the core from, and the `commit` at the branch's head when the facts were read |
 | `library_name` | the name the core sets in `retro_get_system_info`. RetroArch names the core's config, remap and options folders after it, so it's in the path of every per-core place of RetroArch's ([Places](#places)) |
+| `native` | for each of reap's systems the core may run, by default or by one of ES-DE's commands, the frame it draws ([Native sizes](#native-sizes)), or `null` where each game has its own size (the arcade systems, the Neo Geo, the Saturn) |
 | `options` | `null`: the scanner doesn't read a core's options yet |
 
 It's generated only, as a stored scan is: a file that isn't in the form `accept` writes is refused.
 
-**The scanner** is one reader for every core, driven by the core's `Spec` in `reap.scan.cores`: the repository,
-the branch, the file that holds `retro_get_system_info`, and where the name's value is when that file doesn't
-spell it out. In the file, the first `library_name = …;` from the line holding `retro_get_system_info` on, comments
+**The scanner** is the same for every core, driven by the core's `Spec` in `reap.scan.corespecs`: the repository,
+the branch, the file that holds `retro_get_system_info`, where the name's value is when that file doesn't
+spell it out, and how each system's frame is read ([Native sizes](#native-sizes)). For the name, the first
+`library_name = …;` in the file from the line holding `retro_get_system_info` on, comments
 aside, is the assignment, and its right-hand side is read as:
 
 - literals and identifiers, joined as C joins adjacent literals (`"VICE " CORE_NAME` is `VICE x64sc`). An
@@ -513,10 +521,48 @@ have no releases ([Release rules](#release-rules)): the newest source is the bra
 ls-remote`, and a branch that isn't there fails the fetch.
 
 **The report:** `reap-scan cores scan` reports each core against its stored facts' commit. A different
-`library_name` is Changed, with the file and line it was read at, and never Broken: reap writes the stored name
-until the new one is accepted. With no stored facts, it gives the name `accept` would store. There's no
-`--reviewed`: a branch's head isn't a release. `accept` stores the name at the branch's head, and replaces a
-stored file it can't read, saying so.
+`library_name` or frame is Changed, with the files and lines it was read at, a system only one side has is New or Gone,
+and none is ever Broken: reap goes by the stored facts until the new ones are accepted. A line a stated number rests on
+that no longer matches is a scanner problem. With no stored facts, it gives the name `accept` would store, and how many
+systems' frames. There's no `--reviewed`: a branch's head isn't a release. `accept` stores the facts at the branch's
+head, and replaces a stored file it can't read, saying so.
+
+### Native sizes
+
+A native size is the size a picture is drawn at before anything scales it. For a core it's the frame the core hands
+RetroArch while a game runs, with every option at its default, and the aspect it reports with it. It's the core's, not
+the console's: PokeMini draws 384x256, the console's 96x64 four times, and Mupen64Plus-Next 640x480. For an app it's what
+its resolution setting multiplies: PPSSPP's 480x272, Dolphin's 640x528, Flycast's 640x480. No setting uses one yet.
+
+| field | holds |
+|---|---|
+| `size` | the width and height |
+| `aspect` | the width over the height the picture is shown at, to three places. For a core that reports 0 (blueMSX), it's `size`'s own, which RetroArch then uses. Dolphin shows each game at its own, so it has a full TV picture's 4:3 |
+
+One reader, `reap.scan.apps.native`, serves the cores and the app scanners. A `Frame` gives each of the three numbers one
+of two ways:
+
+- **`Read`:** a file and a pattern, for a number the source spells out (`#define VIDEO_HEIGHT 144`). A pattern that
+  matches nothing, or that gives two different numbers, is a scanner problem.
+- **`Stated`:** the value, written as the arithmetic that gives it, with the lines it rests on: each a file and a pattern
+  that must still match, holding the numbers and the option defaults it depends on. It's for a number the source works
+  out, or one that's right only at an option's default. The Genesis's aspect is worked out from the TV's sample rate, the
+  VDP's dot clock and the frame's size, so its `Spec` states 1.306 and names the lines of the formula and the clock.
+
+A system whose games each have their own size is a `PerGame`: it has `null`, and names the line that takes the size from
+the game. The Jaguar is the exception: its games set their own size too, but it's stored at the 320x240 its core starts
+at.
+
+**What a person judges is code under review:** a core's is in its `Spec`, an app's is `FRAME` in its scanner. It's which of
+a core's sizes is the one a game runs at, and the stated values. An NTSC game is meant throughout, but for the Commodore
+64, whose default model is PAL. Where a system's games use more than one mode, the `Frame` takes one, and a comment says
+so. The PC Engine's modes in Beetle PCE Fast share their height and aspect, as the Genesis's do in Genesis Plus GX, so
+RetroArch shows them alike. In Beetle SuperGrafx and PicoDrive the aspect goes with the width. A SNES game in a hi-res
+mode keeps its aspect, but may be twice as high.
+
+**A config may run a system on another of reap's cores,** so each core has a frame for every system ES-DE has a command
+for it to run, not only for those it runs by default. A test holds the `Spec`s to ES-DE's stored scan: one that lists a
+new pair needs a new `Frame`.
 
 ### Apps with no public source
 
@@ -567,7 +613,7 @@ For each app:
      - a place's kind, format, purpose, `keeps_foreign`, `at`, `moved_by`, marker, `holds`, scope,
        `keys_from`, `takes` or layering Changed;
      - a system is New or Gone, or its folder or commands Changed;
-     - the build, version or input Changed.
+     - the build, version, input or native size Changed.
 
      Each New or Changed item in the report gives its path and line in the new scan, and each Gone
      item the release of the stored scan. A key that a mapping uses and that is Gone is **Broken**.
@@ -820,8 +866,8 @@ mapping wins, and the row is corrected from it. "Private" means adb can't write
 | `reap-scan apps scan [APP ...]` | scans the newest release of each app named, or of every app, and reports against its stored scan |
 | `reap-scan apps scan APP --reviewed` | scans the reviewed commit, which must reproduce the stored scan exactly |
 | `reap-scan apps accept APP` | stores the newest scan and records it as `reviewed` |
-| `reap-scan cores scan [CORE ...]` | reads the `library_name` at the head of each core's branch, of each core named or of every core with a `Spec`, and reports against its stored facts ([Cores](#cores)) |
-| `reap-scan cores accept CORE` | stores the `library_name` at the head of the core's branch in `data/cores/<CORE>.scan.json` |
+| `reap-scan cores scan [CORE ...]` | reads the facts at the head of each core's branch, of each core named or of every core with a `Spec`, and reports against its stored facts ([Cores](#cores)) |
+| `reap-scan cores accept CORE` | stores the facts at the head of the core's branch in `data/cores/<CORE>.scan.json` |
 | `reap-scan folders import PATH [--frontend APP]` | stores each system's folder from the layout file at `PATH` in `data/folders.json`, checked against `APP`'s stored scan (`esde` by default) ([The folder table](#the-folder-table)) |
 | `reap-scan models probe [-d DEVICE] [--slots SLOT,…]` | probes a device's controller, one press at a time, writes the session under `var/probes/`, and compares it with the stored facts ([The model probe](#the-model-probe)); `--slots` presses only those and fills the rest from the stored facts |
 | `reap-scan models accept PROFILE` | stores the latest probe session's facts in `data/models/<PROFILE>.json`; `PROFILE` is a built-in model profile's name (`rp-nova`) |
@@ -845,8 +891,8 @@ number of keys, places and systems that `accept` would store.
 `reap-scan` exits 1 when anything is Broken, a scanner problem is open, a fetch fails, or a reviewed scan
 doesn't reproduce its stored scan. `reap-scan models probe` exits 1 when it can't finish (no device to probe,
 a refusal, adb failing, or you stopping it) or the stored facts can't be read; differences from them don't. `reap-scan models accept` exits
-1 when it refuses, and so does `reap-scan folders import`. A core's changed `library_name` isn't Broken, so it
-doesn't make `reap-scan cores scan` exit 1. Otherwise `reap-scan` exits 0.
+1 when it refuses, and so does `reap-scan folders import`. A core's changed facts aren't Broken, so they
+don't make `reap-scan cores scan` exit 1. Otherwise `reap-scan` exits 0.
 
 An accepted scan's stored scan and mapping, and any change to its scanner, belong in one commit; so do an
 accepted core's stored facts and any change to its `Spec`.
@@ -882,6 +928,7 @@ not duplicated. `reap-scan models` isn't part of the run: it needs a device.
 | Scanner problem saying a settings file is opened in a file the scanner doesn't know (Dolphin) | reads the file it names, lists it, and names in the scanner's `beyond` the keys it keeps there |
 | Scanner problem saying a key is gone and what replaced it may be a secret (Dolphin) | finds the key's new name in the source and marks that one secret, or drops the entry |
 | Scanner problem saying the Android app names hotkeys, or a pad has default binds (Dolphin) | reads where they are kept, and changes the mapping with the scanner |
+| Scanner problem saying a line that gives a size, or that one rests on, matches nothing (PPSSPP, Dolphin, Flycast) | reads how the source works the size out now, and fixes the `Frame`: its pattern, or its stated value and lines |
 | Broken | gives that setting another route in the mapping, or asks the user |
 | New or Changed | decides whether the key is a route candidate; accepts the release either way. A changed label may be named in a by-hand line's `where`, which has to follow it |
 | Gone, not Broken | accepts the release; the stored scan drops the key, so a raw setting that names it (`apps.<app>.raw`) fails validation at the next `reap plan` instead of being written to an app that no longer reads it |
````

`docs/architecture.md`:

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
index ab06dfe..b0c4eae 100644
--- a/docs/architecture.md
+++ b/docs/architecture.md
@@ -68,6 +68,7 @@ pack release ──────fetch──────────────
 | `appdata/mapping.py` | the mappings, `data/apps/<app>.yaml`: their schema (`Mapping`, `Route`, `Binds`, `DeviceKey`, `FirstRun`, `Chords`, `Refusal`, `SystemFiles`, `SystemFeed`, `NeededFile`, `ByHand`, `Emulator`), reading them (`load_mapping`), their one `reviewed` line (`save_reviewed`), and `check_mapping`, what a mapping names against the stored scan and the settings list | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
 | `appdata/controller.py` | the models' controller facts, `data/models/`: their closed schema (`Controller`, `Probed`, `Switch`, `Arrangement`, `Pad`, `Signal`; `controller_from`), a profile's `controller` block (`controller_json`), writing them deterministically (`dump_controller`, `save_controller`), and reading them back, refusing a file edited by hand (`load_controller`) | [scanning.md](topics/scanning.md#the-facts) |
 | `appdata/folders.py` | the folder table, `data/folders.json` (`Folders`; `dump_folders`, `save_folders`, and `load_folders`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#the-folder-table) |
+| `appdata/native.py` | a native size, a core's for one system or an app's: `Native`, `native_json`, `native_from` | [scanning.md](topics/scanning.md#native-sizes) |
 | `appdata/cores.py` | the cores' facts, `data/cores/` (`StoredCore`, `CoreSource`; `dump_core`, `save_core`, and `load_core`, refusing a file edited by hand) | [scanning.md](topics/scanning.md#cores) |
 | `appdata/apps.py` | `Apps`, the memoised lookup of all of these but the controller facts (`stored`, `mapping`, `settings`, `core`, `folders`) | |
 | `appdata/common.py` | what they share: `BUTTONS` and `SLOTS`, the checks of one value, `text`, the JSON forms, the atomic write, `data_dir` | |
@@ -81,7 +82,7 @@ pack release ──────fetch──────────────
 | `data/defaults.yaml`, `data/profiles.yaml` | the built-in data | [defaults.md](topics/defaults.md) |
 | `data/settings.json` | the settings list: each setting's value type and allowed values | [settings.md](topics/settings.md#how-a-setting-is-defined) |
 | `data/apps/<app>.scan.json`, `data/apps/<app>.yaml` | each app's stored scan (generated by `reap-scan apps accept`) and its mapping | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
-| `data/cores/<core>.scan.json` | each core's stored facts: its `library_name`, with the branch and commit it was read at (generated by `reap-scan cores accept`) | [scanning.md](topics/scanning.md#cores) |
+| `data/cores/<core>.scan.json` | each core's stored facts: its `library_name` and the frame it draws each system at, with the branch and commit they were read at (generated by `reap-scan cores accept`) | [scanning.md](topics/scanning.md#cores) |
 | `data/folders.json` | the folder table: each system's folder under the ROM folder (generated by `reap-scan folders import`) | [scanning.md](topics/scanning.md#the-folder-table) |
 | `data/models/<profile>.json` | each model profile's controller facts (generated by `reap-scan models accept`; the four target models' imported from the earlier probe) | [scanning.md](topics/scanning.md#the-facts), [devices.md](topics/devices.md#controllers) |
 | `pack/model.py`, `pack/settings.py` | pack entries and the refusal rules | [pack.md](topics/pack.md#settings-reap-refuses) |
@@ -93,9 +94,10 @@ pack release ──────fetch──────────────
 | `access.py` | `Access` (an app's storage model, whether it's granted, and what it can read and write by path on each volume); `storage_model`, Android's rules; `predict`, from an APK and the planned grants; `read`, from the device (`dumpsys package`, `appops get`); `op_allowed`, an app op's state, which the grants step also reads | [install.md](topics/install.md#storage-access), [install.md](topics/install.md#by-volume) |
 | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`, and a branch's head (`branch`); release rules: the highest tag of a pattern (by its numbers, then a letter after them), a named tag, and the pack's GitHub pick through `reap.pack` | [scanning.md](topics/scanning.md#the-app-scan) |
 | `scan/tree.py` | what a scanner reads from: `Tree` (`read`, `paths`, `fetch`, the paths read, and the release's name), `DictTree` for tests, `GitTree` over the cache, whose `fetch` brings the files a scanner names in one go | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin` and `flycastoptions` use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers and the sweep, and `armsx2`, `dolphin` and `flycast` the sweep alone; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
+| `scan/apps/` | one scanner per app (`retroarch`, `esde`, `ppsspp`, `melonds`, `watermelonds`, `hakux`, `armsx2`, `dolphin`, `flycast`), registered in `SCANNERS`; `flycastoptions` reads Flycast's C++ options for `flycast`; `cpp` holds source-reading helpers: `find`, a token's line, and `strip_comment`, which most of them use, and the C++ readers: `compiled_lines`, which `esde`, `ppsspp`, `dolphin` and `flycastoptions` use, `method`, which `esde` and `dolphin` use, and `enum`, an enum's names and numbers, which `dolphin` uses; `native` reads a native size, a core's or an app's, by the `Frame` it's given (`Read`, `Stated`, `PerGame`; `read_natives`), for `ppsspp`, `dolphin`, `flycast` and the core scan; `android` holds the Kotlin and Android-XML readers any Android app's scanner can use (preference screens, custom classes, code keys and key helpers, the preferences files), and sweeps every built source file for one that touches SharedPreferences and isn't parsed or listed, and fails on a build it can't follow, driven by the app's `Layout` (where its source keeps classes, screens, values files and the Gradle settings) and its `Spec`: `hakux`, which has no preference screens, uses its code-key readers and the sweep, and `armsx2`, `dolphin` and `flycast` the sweep alone; `melondsfamily` holds what melonDS-android and its forks share over those readers (their tree's paths and `LAYOUT`, the readers bound to it, their key helpers, the picked places, the BIOS verifier, the build), driven by each app's `Spec`, which extends `android.Spec` (`melonds`, `watermelonds`) | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
 | `scan/compare.py` | comparing a scan with the stored scan (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report | [scanning.md](topics/scanning.md#the-app-scan) |
-| `scan/cores.py` | the core scanner: `Spec` and `SPECS`, each of the 24 cores' repository, branch, file and where its name's value is; `newest`, the head of the core's branch; `library_name`, the one reader; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
+| `scan/corespecs.py` | `Spec` and `SPECS`: each of the 24 cores' repository, branch and file, where its name's value is, and the `Frame` of each system it may run | [scanning.md](topics/scanning.md#cores) |
+| `scan/cores.py` | the core scanner: `newest`, the head of the core's branch; `library_name`, the reader of a core's name; `compare` and `CoreReport`, a core's report against its stored facts | [scanning.md](topics/scanning.md#cores) |
 | `scan/folders.py` | the folder table's import: `read_layout`, a layout file's one folder for each of reap's systems; `check_against_scan`, each folder a system of the frontend's stored scan; `layout_label`, the layout's own name for the report | [scanning.md](topics/scanning.md#the-folder-table) |
 | `scan/models.py` | the model probe's readers: the input nodes in `/proc/bus/input/devices`; the pad's descriptor, key layout file and classes in `dumpsys input`; key layout files; `getevent -p`'s ranges and numeric `getevent` events; the signal a press sent, through `KEYCODES` and `AXES`, Android's numbers; the `settings list` tables and the keys that changed between two reads. The session that drives them (`probe`, a `Session` of the facts, the raw texts and the warnings; `Refused` and `Aborted`, which carry the raw texts read before it stopped; `choose_device`), its folders under `var/probes/` (`write_session`, `write_refused`, `write_aborted`, `latest_session`), and `compare_controller` | [scanning.md](topics/scanning.md#the-model-probe) |
 | `scan/cli.py`, `scan/__main__.py` | `reap-scan apps scan` and `accept`, `reap-scan cores scan` and `accept`, `reap-scan folders import`, `reap-scan models probe` and `accept`, and `python -m reap.scan` | [scanning.md](topics/scanning.md#running-it) |
@@ -191,6 +193,7 @@ Rules:
 | the model probe | `probe(dev, ask, …)`; `reap.scan.models.sleep` between reads while the pad comes back | `tests/test_scan_models.py`: a `FakeDevice` scripted as a Nova whose pad re-enumerates after each change, and answers scripted by prompt; `sleep` replaced with `monkeypatch` |
 | git | `GitCache(root, run=…)` | `tests/test_scan_git.py`: a made-up local repository, fetched by `file://` URL, its branch heads listed, and runners that count fetches, move a tag mid-fetch, swallow the one-go fetch so its files never arrive, or fail as a missing `git` does |
 | app source | each scanner's `scan(tree)` | `tests/test_scan_retroarch.py`, `tests/test_scan_esde.py`, `tests/test_scan_ppsspp.py`, `tests/test_scan_melonds.py`, `tests/test_scan_watermelonds.py`, `tests/test_scan_hakux.py`, `tests/test_scan_armsx2.py`, `tests/test_scan_dolphin.py`, `tests/test_scan_flycast.py` and `tests/test_scan_flycastoptions.py`: a `DictTree` over a made-up source tree; melonDS's tree lives in `tests/melonds_tree.py`, and WatermelonDS's tests overlay it with the fork's files; Flycast's lives in `tests/flycast_tree.py` |
+| native sizes | `reap.scan.apps.native.read_natives(tree, frames)` | `tests/test_scan_native.py`: a `DictTree` of one made-up file, and a `Frame` for each way a number is given |
 | core source | `reap.scan.cores.library_name(tree, spec)` | `tests/test_scan_cores.py`: a `DictTree` per shape of `retro_get_system_info` (a literal, a same-file `#define`, a macro in another file, a build define, a call) and a made-up `Spec` for each |
 
 ## Where revision 2 plugs in
@@ -208,7 +211,7 @@ Every unit below exists and is in the [layer table](#layers). What the settings
 FEATURE 2 · KNOWING                maintainer: `reap-scan` (reap.scan)
   app source at a release ── reap-scan apps ───► data/apps/<app>.scan.json  every key, place and system, generated
     (bare git cache)            + you map ─────► data/apps/<app>.yaml       a route per setting
-  core source at its branch ─ reap-scan cores ─► data/cores/<core>.scan.json library_name, generated
+  core source at its branch ─ reap-scan cores ─► data/cores/<core>.scan.json name and frame sizes, generated
   a library layout ─ reap-scan folders import ─► data/folders.json          each system's ROM folder, imported
   a device you hold ──────── reap-scan models ─► data/models/<profile>.json a profile's controller: facts, generated
                                                        │
```

- [ ] **Step 2: Write the failing tests**

`tests/test_appdata.py`:

```diff
diff --git a/tests/test_appdata.py b/tests/test_appdata.py
index 2c04ab1..ab7c074 100644
--- a/tests/test_appdata.py
+++ b/tests/test_appdata.py
@@ -27,6 +27,7 @@ from reap.appdata import (
     Facts,
     ListRule,
     Mapping,
+    Native,
     NeededFile,
     Place,
     Refusal,
@@ -56,6 +57,8 @@ from reap.appdata import (
     load_mapping,
     load_settings,
     load_stored,
+    native_from,
+    native_json,
     place_item,
     place_json,
     save_controller,
@@ -243,7 +246,7 @@ def test_the_stored_scan_is_laid_out_for_diffs():
     keys = [json.loads(line.rstrip(",")) for line in lines if line.startswith("    {")]
     assert [(k["file"], k["key"]) for k in keys] == sorted((k["file"], k["key"]) for k in keys)
     data = json.loads(text)
-    assert list(data) == ["format", "app", "build", "source", "version", "places", "input", "systems", "keys"]
+    assert list(data) == ["format", "app", "build", "source", "version", "places", "input", "native", "systems", "keys"]
     assert data["source"]["commit"] == COMMIT
     assert "where" not in text
     assert dump_stored(STORED) == text
@@ -273,6 +276,12 @@ def test_another_format_version_is_refused(tmp_path):
         load_stored(tmp_path, "retroarch")
 
 
+def test_a_stored_scan_from_before_native_sizes_is_refused(tmp_path):  # never read as an app with no size
+    (tmp_path / "retroarch.scan.json").write_text(dump_stored(STORED).replace('  "native": null,\n', ""), encoding="utf-8")
+    with pytest.raises(ConfigError, match=r"retroarch\.scan\.json: not a readable stored scan \('native'\)"):
+        load_stored(tmp_path, "retroarch")
+
+
 def test_a_stored_scan_for_another_app_is_refused(tmp_path):
     save_stored(tmp_path, STORED)
     (tmp_path / "retroarch.scan.json").rename(tmp_path / "dolphin.scan.json")
@@ -396,6 +405,14 @@ def test_a_first_run_mover_may_name_where_it_leads():
     assert place_json(place)["moved_by"] == [{"by": "first_run", "to": "app_external"}]
 
 
+def test_a_stored_scan_holds_the_apps_1x_size(tmp_path):
+    stored = StoredScan("retroarch", SOURCE, replace(FACTS, native=Native((480, 272), 480 / 272)))
+    assert '  "native": {"size": [480, 272], "aspect": 1.765},\n' in dump_stored(stored)
+    assert '  "native": null,\n' in dump_stored(STORED)
+    save_stored(tmp_path, stored)
+    assert load_stored(tmp_path, "retroarch") == stored
+
+
 def test_a_list_count_may_be_null():
     key = Key(CFG, ("Path{n}",), "string", list_=ListRule(0, None))
     assert key_json(key)["list"] == {"first": 0, "count": None}
@@ -1278,7 +1295,7 @@ def test_apps_folders_reads_the_table_beside_apps_once(tmp_path):
     assert apps.folders() == {"nintendo_snes": "snes"}
 
 
-SNES9X = StoredCore("snes9x", CoreSource("https://github.com/libretro/snes9x.git", "master", "0123456789abcdef"), "Snes9x")
+SNES9X = StoredCore("snes9x", CoreSource("https://github.com/libretro/snes9x.git", "master", "0123456789abcdef"), "Snes9x", {"nintendo_snes": Native((256, 224), 4 / 3), "arcade": None})
 
 
 def test_stored_core_round_trips_and_refuses_a_hand_edit(tmp_path):
@@ -1291,6 +1308,10 @@ def test_stored_core_round_trips_and_refuses_a_hand_edit(tmp_path):
         '  "core": "snes9x",\n'
         '  "source": {"repository": "https://github.com/libretro/snes9x.git", "branch": "master", "commit": "0123456789abcdef"},\n'
         '  "library_name": "Snes9x",\n'
+        '  "native": {\n'
+        '    "arcade": null,\n'
+        '    "nintendo_snes": {"size": [256, 224], "aspect": 1.333}\n'
+        "  },\n"
         '  "options": null\n'
         "}\n"
     )
@@ -1303,6 +1324,27 @@ def test_stored_core_round_trips_and_refuses_a_hand_edit(tmp_path):
         StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", options=[])
     with pytest.raises(ValueError, match="library_name is non-empty text"):
         StoredCore("snes9x", CoreSource("u", "master", "c"), "")
+    with pytest.raises(ValueError, match="native.nintendo_snes is a size and an aspect, or null, not 224"):
+        StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"nintendo_snes": 224})
+    with pytest.raises(ValueError, match="native: a system id is non-empty text, not ''"):
+        StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"": None})
+    assert '  "native": {},\n' in dump_core(StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x"))
+
+
+def test_a_native_size_is_two_whole_numbers_and_an_aspect_kept_to_three_places():
+    assert Native([320, 224], 1.3061224) == Native((320, 224), 1.306)
+    assert native_json(Native((240, 160), 1.5)) == {"size": [240, 160], "aspect": 1.5} and native_json(None) is None
+    assert native_from({"size": [240, 160], "aspect": 1.5}, "native") == Native((240, 160), 1.5) and native_from(None, "native") is None
+    for size in ((320,), (320, 0), (320.0, 224), (True, 224), "320x224", None):
+        with pytest.raises(ValueError, match="size is a width and a height, two whole numbers above 0"):
+            Native(size, 1.5)
+    for aspect in (0, 0.0004, -1, "4:3", True, float("nan"), float("inf"), None):
+        with pytest.raises(ValueError, match="aspect is a number above 0"):
+            Native((320, 224), aspect)
+    with pytest.raises(ValueError, match="native.x: needs aspect"):
+        native_from({"size": [240, 160]}, "native.x")
+    with pytest.raises(ValueError, match="native.x: size is a width and a height"):
+        native_from({"size": 240, "aspect": 1.5}, "native.x")
 
 
 def test_load_core_is_none_without_the_file(tmp_path):
@@ -1312,10 +1354,13 @@ def test_load_core_is_none_without_the_file(tmp_path):
 @pytest.mark.parametrize("body, message", [
     ('{"format": 1,', "snes9x.scan.json: not readable JSON"),
     ('{"format": 2, "core": "snes9x"}', "snes9x.scan.json: format 2 isn't 1; accept the core again"),
-    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master"}, "library_name": "Snes9x", "options": null}', "snes9x.scan.json: source: needs commit"),
-    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "options": {}}', "snes9x.scan.json: options is null"),
-    ('{"format": 1, "core": "mgba", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "mGBA", "options": null}', "snes9x.scan.json: it holds mgba's facts, not snes9x's"),
-], ids=["not-json", "another-format", "no-commit", "options", "another-core"])
+    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master"}, "library_name": "Snes9x", "native": {}, "options": null}', "snes9x.scan.json: source: needs commit"),
+    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": {}, "options": {}}', "snes9x.scan.json: options is null"),
+    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "options": null}', "snes9x.scan.json: needs native"),
+    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": {"nintendo_snes": {"size": [256, 224]}}, "options": null}', "snes9x.scan.json: native.nintendo_snes: needs aspect"),
+    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": [], "options": null}', "snes9x.scan.json: native: expected a map, not []"),
+    ('{"format": 1, "core": "mgba", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "mGBA", "native": {}, "options": null}', "snes9x.scan.json: it holds mgba's facts, not snes9x's"),
+], ids=["not-json", "another-format", "no-commit", "options", "no-native", "half-a-native", "native-a-list", "another-core"])
 def test_an_unreadable_core_file_is_a_config_error_naming_it(tmp_path, body, message):
     (tmp_path / "snes9x.scan.json").write_text(body, encoding="utf-8")
     with pytest.raises(ConfigError, match=re.escape(message)):
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/test_appdata.py`
Expected: a collection error, `cannot import name 'Native' from 'reap.appdata'`.

- [ ] **Step 4: Create `src/reap/appdata/native.py`**

```python
"""A native size: the frame a core draws at with every option at its default, or an app's 1x size, which its resolution
setting multiplies (docs/topics/scanning.md#native-sizes)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from reap.appdata.common import _record


@dataclass(frozen=True)
class Native:
    """`size` is the width and height, for a core while a game runs; `aspect` is the shape it is shown at, width over
    height, kept to three places."""

    size: tuple[int, int]
    aspect: float

    def __post_init__(self) -> None:
        size = tuple(self.size) if isinstance(self.size, (list, tuple)) else ()
        if len(size) != 2 or any(not isinstance(n, int) or isinstance(n, bool) or n <= 0 for n in size):
            raise ValueError(f"size is a width and a height, two whole numbers above 0, not {self.size!r}")
        if not isinstance(self.aspect, (int, float)) or isinstance(self.aspect, bool) or not 0 < round(float(self.aspect), 3) < math.inf:
            raise ValueError(f"aspect is a number above 0, not {self.aspect!r}")
        object.__setattr__(self, "size", size)
        object.__setattr__(self, "aspect", round(float(self.aspect), 3))


def native_json(n: Native | None) -> dict[str, Any] | None:
    return None if n is None else {"size": list(n.size), "aspect": n.aspect}


def native_from(data: Any, path: str) -> Native | None:
    """The other way round; a ValueError names `path`."""
    if data is None:
        return None
    _record(data, path, ("size", "aspect"))
    try:
        return Native(data["size"], data["aspect"])
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc
```

- [ ] **Step 5: Put `native` in the two shapes**

`src/reap/appdata/__init__.py`:

```diff
diff --git a/src/reap/appdata/__init__.py b/src/reap/appdata/__init__.py
index 2bebc9e..6fe2906 100644
--- a/src/reap/appdata/__init__.py
+++ b/src/reap/appdata/__init__.py
@@ -5,6 +5,7 @@
 - `mapping`: an app's mapping, data/apps/<app>.yaml, and its check against the stored scan and the settings list;
 - `controller`: a model's controller facts, data/models/<profile>.json;
 - `folders`: the folder table, data/folders.json;
+- `native`: a native size, a core's for one system or an app's;
 - `cores`: a core's stored facts, data/cores/<core>.scan.json;
 - `apps`: Apps, which loads each of an app's files once;
 - `common`: what those share.
@@ -56,6 +57,7 @@ from reap.appdata.mapping import (
     load_mapping,
     save_reviewed,
 )
+from reap.appdata.native import Native, native_from, native_json
 from reap.appdata.scan import (
     AUTODETECT,
     BASES,
```

`src/reap/appdata/cores.py`:

```diff
diff --git a/src/reap/appdata/cores.py b/src/reap/appdata/cores.py
index 79da208..320a234 100644
--- a/src/reap/appdata/cores.py
+++ b/src/reap/appdata/cores.py
@@ -1,16 +1,17 @@
-"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name, written and refused the way the stored
-scan is."""
+"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name and the frame it draws each system at,
+written and refused the way the stored scan is."""
 
 from __future__ import annotations
 
 import json
-from dataclasses import dataclass
+from dataclasses import dataclass, field
 from pathlib import Path
 
-from reap.appdata.common import _json, _record, _text_field, _write_atomic
+from reap.appdata.common import _json, _lines, _record, _text_field, _write_atomic
+from reap.appdata.native import Native, native_from, native_json
 from reap.errors import ConfigError
 
-# A core's stored facts, in data/cores/<core>.scan.json: its library_name, read from its source by reap-scan cores.
+# A core's stored facts, in data/cores/<core>.scan.json, read from its source by reap-scan cores.
 CORE_FORMAT = 1
 
 
@@ -31,31 +32,41 @@ class CoreSource:
 @dataclass(frozen=True)
 class StoredCore:
     """A core's stored facts: its library_name, which RetroArch names the core's config, remap and options folders
-    after, read from retro_get_system_info. `options` is reserved for the core's options, which aren't read yet, so it
-    is None: the plan that reads them bumps CORE_FORMAT and fills it. `reap-scan cores accept` writes it, and
-    Apps.core gives it to the settings step."""
+    after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at, None for a system
+    whose games each have their own size. `options` is reserved for the core's options, which aren't read yet, so it
+    is None. `reap-scan cores accept` writes it, and Apps.core gives it to the settings step."""
 
     core: str
     source: CoreSource
     library_name: str
+    native: dict[str, Native | None] = field(default_factory=dict)
     options: None = None
 
     def __post_init__(self) -> None:
         _text_field("core", self.core)
         _text_field("library_name", self.library_name)
+        for system, native in self.native.items():
+            if not isinstance(system, str) or not system:
+                raise ValueError(f"native: a system id is non-empty text, not {system!r}")
+            if native is not None and not isinstance(native, Native):
+                raise ValueError(f"native.{system} is a size and an aspect, or null, not {native!r}")
         if self.options is not None:
             raise ValueError(f"options is null until core options are read, not {self.options!r}")
 
 
 def dump_core(s: StoredCore) -> str:
-    """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, options."""
+    """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, native (one system per line),
+    options."""
     source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
+    systems = [f"{_json(system)}: {_json(native_json(native))}" for system, native in sorted(s.native.items())]
+    native = ['  "native": {', *_lines(systems), "  },"] if systems else ['  "native": {},']
     lines = [
         "{",
         f'  "format": {CORE_FORMAT},',
         f'  "core": {_json(s.core)},',
         f'  "source": {_json(source)},',
         f'  "library_name": {_json(s.library_name)},',
+        *native,
         f'  "options": {_json(s.options)}',
         "}",
     ]
@@ -82,9 +93,12 @@ def load_core(cores_dir: Path, core: str) -> StoredCore | None:
             raise ValueError(f"expected a map, not {data!r}")
         if data.get("format") != CORE_FORMAT:
             raise ValueError(f"format {data.get('format')!r} isn't {CORE_FORMAT}; accept the core again")
-        _record(data, "", ("format", "core", "source", "library_name", "options"))
+        _record(data, "", ("format", "core", "source", "library_name", "native", "options"))
         source = CoreSource(**_record(data["source"], "source", ("repository", "branch", "commit")))
-        stored = StoredCore(data["core"], source, data["library_name"], data["options"])
+        if not isinstance(data["native"], dict):
+            raise ValueError(f"native: expected a map, not {data['native']!r}")
+        native = {system: native_from(value, f"native.{system}") for system, value in data["native"].items()}
+        stored = StoredCore(data["core"], source, data["library_name"], native, data["options"])
     except ValueError as exc:
         raise ConfigError(f"{path}: {exc}") from exc
     if stored.core != core:
```

`src/reap/appdata/scan.py`:

```diff
diff --git a/src/reap/appdata/scan.py b/src/reap/appdata/scan.py
index dcb25c5..b870b56 100644
--- a/src/reap/appdata/scan.py
+++ b/src/reap/appdata/scan.py
@@ -16,6 +16,7 @@ from pathlib import Path
 from typing import Any
 
 from reap.appdata.common import _QUOTE_IT, _check, _drop_none, _json, _lines, _path, _write_atomic, text
+from reap.appdata.native import Native, native_from, native_json
 from reap.errors import ConfigError
 
 FORMAT = 5
@@ -311,6 +312,7 @@ class Facts:
     input: Input | None
     keys: tuple[Key, ...]
     systems: dict[str, System] | None = None
+    native: Native | None = None
 
     def __post_init__(self) -> None:
         object.__setattr__(self, "keys", tuple(sorted(self.keys, key=lambda k: (k.file, k.key))))
@@ -489,6 +491,7 @@ def dump_stored(stored: StoredScan) -> str:
         *_lines(places),
         "  },",
         f'  "input": {_json(input)},',
+        f'  "native": {_json(native_json(facts.native))},',
         *systems,
         '  "keys": [',
         *_lines(keys),
@@ -573,6 +576,7 @@ def load_stored(apps_dir: Path, app: str) -> StoredScan | None:
             Input(**data["input"]) if data["input"] is not None else None,
             tuple(_key_from(k) for k in data["keys"]),
             {name: _system_from(system) for name, system in data["systems"].items()} if data["systems"] is not None else None,
+            native_from(data["native"], "native"),
         )
         stored = StoredScan(data["app"], Source(**data["source"]), facts)
     except ConfigError:
```

- [ ] **Step 6: Reshape the 33 stored files,** once, from the repository root. Don't commit the script:

```bash
uv run python - <<'PY'
import re
from pathlib import Path

data = Path("src/reap/data")
for path in sorted((data / "cores").glob("*.scan.json")):
    text = path.read_text(encoding="utf-8")
    if '\n  "native": ' not in text:
        assert text.count('\n  "options": null\n') == 1, path
        path.write_text(text.replace('\n  "options": null\n', '\n  "native": {},\n  "options": null\n'), encoding="utf-8")
for path in sorted((data / "apps").glob("*.scan.json")):
    text = path.read_text(encoding="utf-8")
    if '\n  "native": ' not in text:
        text, changed = re.subn(r'(?m)^(  "input": .*\n)', r'\1  "native": null,\n', text, count=1)
        assert changed == 1, path
        path.write_text(text, encoding="utf-8")
PY
git diff --stat -- src/reap/data
```

Expected: `33 files changed, 33 insertions(+)`.

- [ ] **Step 7: Run the suite on both Pythons.** Expected: all pass. The tests that load the shipped data prove every
  reshaped file is what `accept` would write.

- [ ] **Step 8: Commit:** `git commit -m "Native sizes: the docs, and a native in the cores' facts and the stored scans"`

### Task 2: The reader

**Files:**
- Create: `src/reap/scan/apps/native.py`
- Test: `tests/test_scan_native.py`

**Interfaces:**
- Consumes: `Native` (Task 1); `strip_comment` from `reap.scan.apps.cpp`; `Tree.read` and `Tree.fetch`.
- Produces: `Pin = tuple[str, str]`; `Read(file, pattern)`; `Stated(value, rests_on: tuple[Pin, ...])`;
  `Frame(width, height, aspect)`; `PerGame(rests_on)`; `Reading(native: Native | None, where: str)`;
  `read_natives(tree, frames: Mapping[str, Frame | PerGame]) -> dict[str, Reading]`.

- [ ] **Step 1: Write the failing tests:** create `tests/test_scan_native.py`

```python
import re

import pytest

from reap.appdata import Native
from reap.errors import ScanError
from reap.scan.apps.native import Frame, PerGame, Read, Reading, Stated, read_natives
from reap.scan.tree import DictTree

SOURCE = """// #define WIDTH 999
#define WIDTH 160 // pixels
#define HEIGHT 102
#define ASPECT (20.0 / 19.0)
   info->geometry.aspect_ratio = (float)WIDTH / (float)HEIGHT;
"""
WIDTH, HEIGHT = Read("l.c", r"^#define WIDTH (\d+)$"), Read("l.c", r"^#define HEIGHT (\d+)$")
SHAPE = Stated(160 / 102, (("l.c", r"aspect_ratio = \(float\)WIDTH / \(float\)HEIGHT;"), ("l.c", r"^#define WIDTH 160$")))


def read(frame, source=SOURCE):
    return read_natives(DictTree({"l.c": source}), {"lynx": frame})["lynx"]


def test_numbers_are_read_from_their_lines_and_a_stated_one_from_the_spec():
    assert read(Frame(WIDTH, HEIGHT, SHAPE)) == Reading(Native((160, 102), 1.569), "l.c:2, l.c:3, l.c:5")


def test_an_aspect_may_be_a_ratio():
    ratio = Read("l.c", r"^#define ASPECT \(([\d.]+) / ([\d.]+)\)$")
    assert read(Frame(WIDTH, HEIGHT, ratio)).native.aspect == 1.053
    with pytest.raises(ScanError, match=r"l\.c: lynx aspect divides by 0"):
        read(Frame(WIDTH, HEIGHT, ratio), SOURCE.replace("19.0", "0.0"))


def test_a_number_that_moved_reads_differently():
    assert read(Frame(WIDTH, HEIGHT, Stated(1.5, (("l.c", "ASPECT"),))), SOURCE.replace("160", "320")).native.size == (320, 102)


def test_a_pattern_that_matches_nothing_is_a_scanner_problem_naming_the_file_and_the_number():
    with pytest.raises(ScanError, match=re.escape("l.c: '^#define WIDTH (\\\\d+)$', which gives lynx width, matches nothing")):
        read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE.replace("#define WIDTH", "#define W"))
    with pytest.raises(ScanError, match=r"l\.c isn't in the source"):
        read_natives(DictTree({}), {"lynx": Frame(WIDTH, HEIGHT, SHAPE)})


def test_a_pattern_that_gives_two_numbers_is_a_scanner_problem():  # which one the build takes isn't the reader's to guess
    with pytest.raises(ScanError, match="which gives lynx width, matches 2 different numbers"):
        read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE + "#define WIDTH 320\n")
    assert read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE + "#define WIDTH 160\n").native.size == (160, 102)


@pytest.mark.parametrize("gone", ["(float)WIDTH / (float)HEIGHT", "#define WIDTH 160"])
def test_a_stated_value_needs_every_line_it_rests_on(gone):
    fixed = Frame(Stated(160, (("l.c", "HEIGHT"),)), HEIGHT, SHAPE)
    with pytest.raises(ScanError, match=r"l\.c: .*, which lynx aspect rests on, matches nothing: read how the source works it out now, and fix its Frame"):
        read(fixed, SOURCE.replace(gone, "gone"))


def test_a_line_in_a_comment_doesnt_count():
    with pytest.raises(ScanError, match="which lynx aspect rests on, matches nothing"):
        read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE.replace("   info->", "// info->"))


def test_a_per_game_system_has_none_while_its_line_holds():
    per_game = PerGame((("l.c", r"^#define WIDTH 160$"),))
    assert read(per_game) == Reading(None, "l.c:2")
    with pytest.raises(ScanError, match="which lynx rests on, matches nothing"):
        read(per_game, SOURCE.replace("160", "320"))


def test_a_stated_value_or_a_per_game_system_with_no_line_is_a_scanner_problem():  # nothing would check it
    with pytest.raises(ScanError, match="lynx width names no line it rests on"):
        read(Frame(Stated(160, ()), HEIGHT, SHAPE))
    with pytest.raises(ScanError, match="lynx names no line it rests on"):
        read(PerGame(()))


def test_a_size_that_isnt_whole_is_a_scanner_problem():
    with pytest.raises(ScanError, match="lynx: size is a width and a height, two whole numbers above 0"):
        read(Frame(Stated(160.5, (("l.c", "WIDTH"),)), HEIGHT, SHAPE))


def test_the_files_are_fetched_in_one_go_and_nothing_for_no_frames():
    asked = []
    tree = DictTree({"l.c": SOURCE, "m.c": "ASPECT\n"})
    tree.fetch = asked.append
    read_natives(tree, {"a": Frame(WIDTH, HEIGHT, Stated(1.5, (("m.c", "ASPECT"),))), "b": PerGame((("l.c", "WIDTH"),))})
    assert asked == [["l.c", "m.c"]]
    assert read_natives(tree, {}) == {} and len(asked) == 1


def test_a_space_or_a_carriage_return_at_a_lines_end_doesnt_hide_it():  # Beetle NeoPop's #define has one
    assert read(Frame(WIDTH, HEIGHT, SHAPE), SOURCE.replace("102\n", "102 \n").replace("\n", "\r\n")).native == Native((160, 102), 1.569)


def test_the_line_named_is_the_texts_own_not_a_blank_one_above():  # where a pattern's ^\s* can start
    pinned = PerGame((("l.c", r"^\s*info->geometry"),))
    assert read(pinned, SOURCE.replace("   info->", "\n// why\n   info->")).where == "l.c:7"


def test_a_number_below_its_patterns_first_line_is_named_at_its_own():  # an option's default is far under the option's key
    below = Read("l.c", r"^#define HEIGHT 102\s*#define ASPECT \(([\d.]+) / ([\d.]+)\)$")
    assert read(Frame(WIDTH, HEIGHT, below)).where == "l.c:2, l.c:3, l.c:4"
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_native.py`
Expected: a collection error, `No module named 'reap.scan.apps.native'`.

- [ ] **Step 3: Create `src/reap/scan/apps/native.py`**

```python
"""Reading a native size from source (docs/topics/scanning.md#native-sizes): one reader for the cores and the app
scanners, driven by a Frame, which says where each number is.

A number is given one of two ways. Read: the source spells it out, and a pattern finds it. Stated: the source works it
out as it runs, so the Frame states the value with the lines it rests on, each a pattern that must still match. A
system whose games each have their own size has none, and PerGame names the lines that say so."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache

from reap.appdata import Native
from reap.errors import ScanError
from reap.scan.apps.cpp import strip_comment
from reap.scan.tree import Tree

Pin = tuple[str, str]  # a file, and a regex searched in it with re.MULTILINE, // comments aside


@dataclass(frozen=True)
class Read:
    """A number the source spells out. `pattern` has one group, the number, or two for an aspect the source writes as a
    ratio (`20.0 / 19.0`)."""

    file: str
    pattern: str


@dataclass(frozen=True)
class Stated:
    """A number the source works out: the value, written as the arithmetic that gives it, and the lines it rests on."""

    value: float
    rests_on: tuple[Pin, ...]


@dataclass(frozen=True)
class Frame:
    width: Read | Stated
    height: Read | Stated
    aspect: Read | Stated


@dataclass(frozen=True)
class PerGame:
    """No one size: each game has its own. `rests_on` names the lines that take it from the game."""

    rests_on: tuple[Pin, ...]


@dataclass(frozen=True)
class Reading:
    """What was read, None for a PerGame, with the path:line of each number for the report. A stated one's, and a
    PerGame's, is the first of the lines it rests on."""

    native: Native | None
    where: str


def read_natives(tree: Tree, frames: Mapping[str, Frame | PerGame]) -> dict[str, Reading]:
    """Each named frame's reading. The files are fetched in one go. A pattern that matches nothing, or one that gives
    two different numbers, is a ScanError naming the file, the frame and the pattern."""
    if frames:
        tree.fetch(sorted({file for frame in frames.values() for file in _files(frame)}))
    return {name: _reading(tree, name, frame) for name, frame in frames.items()}


def _files(frame: Frame | PerGame) -> set[str]:
    if isinstance(frame, PerGame):
        return {file for file, _pattern in frame.rests_on}
    files: set[str] = set()
    for number in (frame.width, frame.height, frame.aspect):
        files |= {number.file} if isinstance(number, Read) else {file for file, _pattern in number.rests_on}
    return files


def _reading(tree: Tree, name: str, frame: Frame | PerGame) -> Reading:
    if isinstance(frame, PerGame):
        return Reading(None, _held(tree, name, frame.rests_on))
    width, width_at = _value(tree, f"{name} width", frame.width)
    height, height_at = _value(tree, f"{name} height", frame.height)
    aspect, aspect_at = _value(tree, f"{name} aspect", frame.aspect)
    try:
        native = Native((_whole(width), _whole(height)), aspect)
    except ValueError as exc:
        raise ScanError(f"{name}: {exc}") from exc
    return Reading(native, ", ".join(dict.fromkeys((width_at, height_at, aspect_at))))


def _value(tree: Tree, what: str, number: Read | Stated) -> tuple[float, str]:
    if isinstance(number, Stated):
        return number.value, _held(tree, what, number.rests_on)
    text = _plain(tree.read(number.file))
    found = list(re.finditer(number.pattern, text, re.MULTILINE))
    if not found:
        raise ScanError(f"{number.file}: {number.pattern!r}, which gives {what}, matches nothing")
    values = {tuple(float(group) for group in match.groups()) for match in found}
    if len(values) > 1:
        raise ScanError(f"{number.file}: {number.pattern!r}, which gives {what}, matches {len(values)} different numbers")
    numerator, denominator = (*values.pop(), 1.0)[:2]  # one group is the number itself, two are a ratio
    if not denominator:
        raise ScanError(f"{number.file}: {what} divides by 0")
    return numerator / denominator, _at(number.file, text, found[0].start(1))


def _held(tree: Tree, what: str, pins: tuple[Pin, ...]) -> str:
    """The first pin's path:line, once every pin still matches."""
    if not pins:
        raise ScanError(f"{what} names no line it rests on")
    first = ""
    for file, pattern in pins:
        text = _plain(tree.read(file))
        match = re.search(pattern, text, re.MULTILINE)
        if match is None:
            raise ScanError(f"{file}: {pattern!r}, which {what} rests on, matches nothing: read how the source works it out now, and fix its Frame or PerGame")
        first = first or _at(file, text, match.end() - len(match[0].lstrip()))  # a `^\s*` can start on a blank line above
    return first


def _whole(value: float) -> float:
    return int(value) if float(value).is_integer() else value  # Native refuses what isn't whole


def _at(file: str, text: str, start: int) -> str:
    return f"{file}:{text.count(chr(10), 0, start) + 1}"


@lru_cache(maxsize=16)  # a Frame's numbers often share a file
def _plain(text: str) -> str:
    """The text without its // comments or the spaces at the ends of its lines, each line still at its number."""
    return "\n".join(strip_comment(line).rstrip() for line in text.splitlines())
```

- [ ] **Step 4: Run them again.** Expected: 15 passed. Then the suite on both Pythons.

- [ ] **Step 5: Commit:** `git commit -m "Native sizes: one reader for a core's and an app's, by a pattern or a stated value's lines"`

### Task 3: The core scan and the report carry the frames

`Spec` and `SPECS` move to `corespecs.py` as they are, with an empty `native` for now, so this task changes no stored
fact.

**Files:**
- Create: `src/reap/scan/corespecs.py`
- Modify: `src/reap/scan/cores.py`, `src/reap/scan/compare.py`, `src/reap/scan/cli.py`
- Test: `tests/test_scan_cores.py`, `tests/test_scan_cli.py`, `tests/test_scan_compare.py`

**Interfaces:**
- Consumes: Task 1's `Native` and shapes; Task 2's `Frame`, `PerGame`, `Reading`, `read_natives`.
- Produces: `Spec.native: dict[str, Frame | PerGame]`; `cores.compare(core, release, stored, name, where, natives:
  Mapping[str, Reading]) -> CoreReport`; `compare.native_text(native) -> str`; `compare.native_diff(before, after) ->
  str`. `reap.scan.cores` still exports `Spec` and `SPECS`.

- [ ] **Step 1: Write the failing tests**

`tests/test_scan_cores.py`:

```diff
diff --git a/tests/test_scan_cores.py b/tests/test_scan_cores.py
index 4ddc4fd..528643e 100644
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -3,8 +3,9 @@ import re
 import pytest
 import yaml
 
-from reap.appdata import CoreSource, StoredCore, data_dir
+from reap.appdata import CoreSource, Native, StoredCore, data_dir
 from reap.errors import ScanError
+from reap.scan.apps.native import Reading
 from reap.scan.cores import SPECS, Spec, compare, library_name, newest
 from reap.scan.release import Release
 from reap.scan.tree import DictTree
@@ -120,15 +121,38 @@ def test_newest_is_the_head_of_the_specs_branch():
 
 def test_compare_reports_no_stored_facts_a_change_and_no_change():
     release = Release("master", "refs/heads/master", "1234567890")
-    first = compare("snes9x", release, None, "Snes9x", "libretro/libretro.cpp:4").render()
+    first = compare("snes9x", release, None, "Snes9x", "libretro/libretro.cpp:4", {}).render()
     assert first == 'snes9x master (1234567) against no stored facts\n  No stored facts yet: library_name "Snes9x". Accept to store it.'
     stored = StoredCore("snes9x", CoreSource("u", "master", "abcdef0123"), "Snes9x")
-    assert compare("snes9x", release, stored, "Snes9x", "libretro/libretro.cpp:4").render() == "snes9x master (1234567) against the stored facts (abcdef0)\n  No change."
-    changed = compare("snes9x", release, stored, "Snes9x Next", "libretro/libretro.cpp:5")
+    assert compare("snes9x", release, stored, "Snes9x", "libretro/libretro.cpp:4", {}).render() == "snes9x master (1234567) against the stored facts (abcdef0)\n  No change."
+    changed = compare("snes9x", release, stored, "Snes9x Next", "libretro/libretro.cpp:5", {})
     assert not changed.failed
     assert changed.render().endswith('  Changed (1):\n    library_name: "Snes9x" -> "Snes9x Next" (libretro/libretro.cpp:5)')
 
 
+def test_compare_reports_a_frame_that_reads_differently_and_never_as_broken():
+    release = Release("master", "refs/heads/master", "1234567890")
+    now = {
+        "arcade": Reading(None, "video.c:66"),
+        "sega_genesis": Reading(Native((320, 240), 1.219), "system.c:1090, libretro.c:1269"),
+        "sega_saturn": Reading(Native((320, 240), 1.333), "libretro.c:46"),
+    }
+    assert compare("gx", release, None, "GX", "l.c:4", now).render().endswith(
+        '  No stored facts yet: library_name "GX", with the frames of 3 systems. Accept to store them.'
+    )
+    stored = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {"sega_cd": None, "sega_genesis": Native((320, 224), 1.306), "sega_saturn": None})
+    report = compare("gx", release, stored, "GX", "l.c:4", now)
+    assert report.new == ["native arcade: no one size (video.c:66)"]
+    assert report.gone == ["native sega_cd (was no one size)"]
+    assert report.changed == [
+        "native sega_genesis: size [320, 224] -> [320, 240], aspect 1.306 -> 1.219 (system.c:1090, libretro.c:1269)",
+        "native sega_saturn: no one size -> size [320, 240], aspect 1.333 (libretro.c:46)",
+    ]
+    assert not report.failed
+    same = StoredCore("gx", CoreSource("u", "master", "abcdef0123"), "GX", {system: reading.native for system, reading in now.items()})
+    assert compare("gx", release, same, "GX", "l.c:4", now).render().endswith("  No change.")
+
+
 def test_every_spec_names_a_github_or_gitlab_repository_and_a_branch():
     cores = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8"))["cores"]
     assert len(SPECS) == 24 and set(SPECS) == set(cores)
```

`tests/test_scan_cli.py`:

```diff
diff --git a/tests/test_scan_cli.py b/tests/test_scan_cli.py
index 00061b8..9a1c62d 100644
--- a/tests/test_scan_cli.py
+++ b/tests/test_scan_cli.py
@@ -1,3 +1,4 @@
+from dataclasses import replace
 import io
 import json
 import re
@@ -7,11 +8,12 @@ import types
 import pytest
 
 from reap.appdata import (
-    Alternative, Build, Facts, Place, Reviewed, Scan, Key, Source, StoredScan, System, data_dir, load_controller, load_core, load_folders,
+    Alternative, Build, Facts, Place, Native, Reviewed, Scan, Key, Source, StoredScan, System, data_dir, load_controller, load_core, load_folders,
     load_mapping, load_stored, place_item, key_item, save_stored,
 )
 from reap.errors import ScanError
 from reap.scan import models
+from reap.scan.apps.native import Frame, PerGame, Read, Stated
 from reap.scan.cli import main
 from reap.scan.cores import Spec
 from reap.scan.release import highest_tag
@@ -558,6 +560,9 @@ class BranchCache:
             raise ScanError(f"{ref} isn't a branch head this cache holds at {commit}")
         return commit
 
+    def fetch_files(self, url, commit, paths):
+        """Nothing to bring: read has every file."""
+
     def read(self, url, commit, path):
         return self.heads[commit.removesuffix("-head")].get(path)
 
@@ -569,9 +574,9 @@ def core_source(name):
     return {"libretro.c": f'void retro_get_system_info(struct retro_system_info *info)\n{{\n   info->library_name = "{name}";\n}}\n'}
 
 
-def run_cores(tmp_path, cache, *argv):
+def run_cores(tmp_path, cache, *argv, spec=CORE):
     out, err = io.StringIO(), io.StringIO()
-    code = main(["--workspace", str(tmp_path), "cores", *argv], out=out, err=err, cache=cache, specs={"app": CORE}, data=tmp_path / "data")
+    code = main(["--workspace", str(tmp_path), "cores", *argv], out=out, err=err, cache=cache, specs={"app": spec}, data=tmp_path / "data")
     return code, out.getvalue(), err.getvalue()
 
 
@@ -620,6 +625,40 @@ def test_cores_accept_replaces_a_hand_edited_file_and_scan_refuses_it(tmp_path):
     assert err == ""  # a readable file is replaced without a word
 
 
+DRAWS = replace(CORE, native={
+    "arcade": PerGame((("video.c", "vis_w;"),)),
+    "gb": Frame(Read("video.c", r"^#define W (\d+)$"), Read("video.c", r"^#define H (\d+)$"), Stated(160 / 144, (("video.c", "aspect = W / H;"),))),
+})
+
+
+def drawing(width):
+    return BranchCache({"master": {**core_source("App"), "video.c": f"#define W {width}\n#define H 144\naspect = W / H;\nbase = vis_w;\n"}})
+
+
+def test_cores_scan_and_accept_carry_the_frames(tmp_path):
+    code, out, _err = run_cores(tmp_path, drawing(160), "scan", spec=DRAWS)
+    assert code == 0 and out.endswith('  No stored facts yet: library_name "App", with the frames of 2 systems. Accept to store them.\n')
+    code, out, _err = run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
+    assert code == 0 and out == 'app: accepted master (master-): library_name "App", with the frames of 2 systems\n'
+    assert load_core(tmp_path / "data" / "cores", "app").native == {"arcade": None, "gb": Native((160, 144), 1.111)}
+    code, out, _err = run_cores(tmp_path, drawing(160), "scan", spec=DRAWS)
+    assert code == 0 and out.endswith("  No change.\n")
+
+
+def test_cores_scan_reports_a_changed_size_and_a_line_that_moved(tmp_path):
+    run_cores(tmp_path, drawing(160), "accept", "app", spec=DRAWS)
+    code, out, _err = run_cores(tmp_path, drawing(240), "scan", spec=DRAWS)
+    assert code == 0  # a change isn't Broken
+    assert "  Changed (1):\n    native gb: size [160, 144] -> [240, 144] (video.c:1, video.c:2, video.c:3)" in out
+    moved = drawing(160)
+    moved.heads["master"]["video.c"] = moved.heads["master"]["video.c"].replace("aspect = W / H;", "aspect = 4.0 / 3.0;")
+    code, out, _err = run_cores(tmp_path, moved, "scan", spec=DRAWS)
+    assert code == 1 and "  Scanner problem (1):\n    video.c: 'aspect = W / H;', which gb aspect rests on, matches nothing" in out
+    code, _out, err = run_cores(tmp_path, moved, "accept", "app", spec=DRAWS)
+    assert code == 1 and "which gb aspect rests on" in err
+    assert load_core(tmp_path / "data" / "cores", "app").native["gb"] == Native((160, 144), 1.111)  # the stored facts stand
+
+
 def test_an_unknown_core_is_an_error(tmp_path):
     code, _out, err = run_cores(tmp_path, BranchCache({}), "scan", "nope")
     assert code == 1
```

`tests/test_scan_compare.py`:

```diff
diff --git a/tests/test_scan_compare.py b/tests/test_scan_compare.py
index 5740e65..62f7dc5 100644
--- a/tests/test_scan_compare.py
+++ b/tests/test_scan_compare.py
@@ -1,6 +1,6 @@
 from dataclasses import replace
 
-from reap.appdata import Alternative, BiosFile, Build, Command, Facts, Input, Place, Scan, Key, Source, StoredScan, System, place_item, key_item, system_item
+from reap.appdata import Alternative, BiosFile, Build, Command, Facts, Input, Native, Place, Scan, Key, Source, StoredScan, System, place_item, key_item, system_item
 from reap.scan.compare import compare, reproduce
 
 FILE = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.cfg"),))
@@ -192,3 +192,12 @@ def test_a_changed_holds_is_reported():
     assert compare("app", "v2", "c2c2c2c2", stored, after, set()).changed == [
         'place bios_ds: holds [{"name": "bios7.bin", "sizes": [16384]}] -> [{"name": "bios7.bin", "sizes": [16384]}, {"name": "bios9.bin", "sizes": [4096]}] (Verifier.kt:9)',
     ]
+
+
+def test_a_changed_1x_size_is_changed():
+    before = replace(OLD.facts, native=Native((480, 272), 1.765))
+    after = replace(OLD, facts=replace(OLD.facts, native=Native((480, 272), 1.778)), where={**OLD.where, "native": "Screen.cpp:416"})
+    stored = replace(STORED, facts=before)
+    assert compare("app", "v2", "c2c2c2c2", stored, after, set()).changed == ["native: aspect 1.765 -> 1.778 (Screen.cpp:416)"]
+    assert compare("app", "v2", "c2c2c2c2", STORED, after, set()).changed == ["native: no one size -> size [480, 272], aspect 1.778 (Screen.cpp:416)"]
+    assert reproduce(stored, after) != [] and reproduce(stored, replace(OLD, facts=before)) == []
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_cores.py tests/test_scan_cli.py tests/test_scan_compare.py`
Expected: a collection error in `tests/test_scan_cli.py`, `Spec.__init__() got an unexpected keyword argument 'native'`.

- [ ] **Step 3: Create `src/reap/scan/corespecs.py`**

```python
"""Where the core scanner reads each of reap's 24 cores: Spec, and SPECS, one for each (docs/topics/scanning.md#cores).
reap.scan.cores holds the reader, and reap.scan.apps.native the reader of the frames."""

from __future__ import annotations

from dataclasses import dataclass, field

from reap.scan.apps.native import Frame, PerGame


@dataclass(frozen=True)
class Spec:
    """Where a core's facts are read. `file` holds retro_get_system_info. `macro` is (file, regex), the regex
    with one group and searched with re.MULTILINE: it gives the name's value when the assignment's right-hand side is
    one identifier or a call, and beats a same-file #define, which a subset build may redefine (FBNeo's APP_TITLE).
    `defines` holds a value the build passes with -D (VICE's CORE_NAME), and beats a same-file #define, such as an
    #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is. `native` holds, for
    each of reap's systems the core may run, how the frame it draws while a game runs is read."""

    repository: str
    branch: str
    file: str
    macro: tuple[str, str] | None = None
    defines: dict[str, str] = field(default_factory=dict)
    native: dict[str, Frame | PerGame] = field(default_factory=dict)


# reap's 24 cores (defaults.yaml's). The branch is the one libretro-super's Android recipe builds; a5200 and picodrive
# aren't in that recipe, so theirs is the default branch, which their own CI builds for Android.
SPECS: dict[str, Spec] = {
    "a5200": Spec("https://github.com/libretro/a5200.git", "master", "libretro/libretro.c"),
    "bluemsx": Spec("https://github.com/libretro/blueMSX-libretro.git", "master", "libretro.c"),
    "fbneo": Spec(
        "https://github.com/libretro/FBNeo.git", "master", "src/burner/libretro/libretro.cpp",
        # libretro.cpp redefines APP_TITLE for a subset build; title.h's #ifdef FBNEO_DEBUG branch is the [DEBUG] one
        macro=("src/burner/title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"'),
    ),
    "gambatte": Spec("https://github.com/libretro/gambatte-libretro.git", "master", "libgambatte/libretro/libretro.cpp"),
    "genesis_plus_gx": Spec("https://github.com/libretro/Genesis-Plus-GX.git", "master", "libretro/libretro.c"),
    "handy": Spec("https://github.com/libretro/libretro-handy.git", "master", "libretro/libretro.cpp"),
    "mame2003_plus": Spec("https://github.com/libretro/mame2003-plus-libretro.git", "master", "src/mame2003/mame2003.c"),
    "mednafen_ngp": Spec("https://github.com/libretro/beetle-ngp-libretro.git", "master", "libretro.c"),
    "mednafen_pce_fast": Spec("https://github.com/libretro/beetle-pce-fast-libretro.git", "master", "libretro.c"),
    "mednafen_supergrafx": Spec("https://github.com/libretro/beetle-supergrafx-libretro.git", "master", "libretro.cpp"),
    "mednafen_vb": Spec("https://github.com/libretro/beetle-vb-libretro.git", "master", "libretro.cpp"),
    "mesen": Spec("https://github.com/libretro/Mesen.git", "master", "Libretro/libretro.cpp"),
    "mesen-s": Spec("https://github.com/libretro/Mesen-S.git", "master", "Libretro/libretro.cpp"),
    "mgba": Spec(
        "https://github.com/libretro/mgba.git", "master", "src/platform/libretro/libretro.c",
        macro=("CMakeLists.txt", r"^project\((\w+)"),  # projectName is CMake's PROJECT_NAME
    ),
    "mupen64plus_next": Spec("https://github.com/libretro/mupen64plus-libretro-nx.git", "develop", "libretro/libretro.c"),
    "neocd": Spec("https://github.com/libretro/neocd_libretro.git", "master", "src/libretro.cpp"),
    "picodrive": Spec("https://github.com/libretro/picodrive.git", "master", "platform/libretro/libretro.c"),
    "pokemini": Spec("https://github.com/libretro/PokeMini.git", "master", "libretro/libretro.c"),
    "prosystem": Spec("https://github.com/libretro/prosystem-libretro.git", "master", "core/libretro.c"),
    "snes9x": Spec("https://github.com/libretro/snes9x.git", "master", "libretro/libretro.cpp"),
    "stella": Spec(
        "https://github.com/stella-emu/stella.git", "master", "src/os/libretro/libretro.cxx",
        macro=("src/os/libretro/StellaLIBRETRO.hxx", r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"'),  # stella.getCoreName()
    ),
    "vice_x64sc": Spec(
        "https://github.com/libretro/vice-libretro.git", "master", "libretro/libretro-core.c",
        # "VICE " CORE_NAME: the Makefile passes -DCORE_NAME=\"$(EMUTYPE)\", and the Android recipe EMUTYPE=x64sc
        defines={"CORE_NAME": "x64sc"},
    ),
    "virtualjaguar": Spec("https://github.com/libretro/virtualjaguar-libretro.git", "master", "libretro.c"),
    "yabasanshiro": Spec("https://github.com/libretro/yabause.git", "yabasanshiro", "yabause/src/libretro/libretro.c"),
}
```

- [ ] **Step 4: Edit the scanner, the report and the command**

`src/reap/scan/cores.py`:

```diff
diff --git a/src/reap/scan/cores.py b/src/reap/scan/cores.py
index 943c0a2..864d8ce 100644
--- a/src/reap/scan/cores.py
+++ b/src/reap/scan/cores.py
@@ -1,24 +1,28 @@
-"""A libretro core's facts: its library_name, read from the core's source at the head of the branch the libretro
-buildbot builds it from (docs/topics/scanning.md#cores).
+"""A libretro core's facts: its library_name and the frame it draws each system at, read from the core's source at the
+head of the branch the libretro buildbot builds it from (docs/topics/scanning.md#cores).
 
 RetroArch names a core's config, remap and options folders after the library_name the core sets in
 retro_get_system_info, and only the core's source says what it is. One reader serves every core, driven by the core's
 Spec: the file that holds retro_get_system_info, and where the name's value lives when the assignment doesn't spell it
-out: a macro read from another file, or a value the build passes with -D. The Specs were seeded from the earlier
-project's facts and checked against each repository. A file or a macro that has moved is a ScanError naming it, fixed
-in the Spec (docs/topics/scanning.md#building-or-fixing-a-scanner).
+out: a macro read from another file, or a value the build passes with -D. reap.scan.apps.native reads the frames. The
+Specs are in reap.scan.corespecs: the names' were seeded from the earlier project's facts and checked against each
+repository. A file, a macro or a line that has moved is a ScanError naming it, fixed in the Spec
+(docs/topics/scanning.md#building-or-fixing-a-scanner).
 """
 
 from __future__ import annotations
 
 import json
 import re
-from dataclasses import dataclass, field
+from collections.abc import Mapping
+from dataclasses import dataclass
 
 from reap.appdata import StoredCore
 from reap.errors import ScanError
 from reap.scan.apps.cpp import find, strip_comment
-from reap.scan.compare import Report
+from reap.scan.apps.native import Reading
+from reap.scan.compare import Report, _count, native_diff, native_text
+from reap.scan.corespecs import SPECS, Spec
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release
 from reap.scan.tree import Tree
@@ -28,65 +32,6 @@ _ASSIGNMENT = re.compile(r"library_name\s*=\s*(.+?)\s*;")
 _TOKEN = re.compile(r'\s*(?:"([^"\\]*)"|([A-Za-z_]\w*))')  # a literal with no escape in it, or an identifier
 
 
-@dataclass(frozen=True)
-class Spec:
-    """Where a core's library_name is read. `file` holds retro_get_system_info. `macro` is (file, regex), the regex
-    with one group and searched with re.MULTILINE: it gives the name's value when the assignment's right-hand side is
-    one identifier or a call, and beats a same-file #define, which a subset build may redefine (FBNeo's APP_TITLE).
-    `defines` holds a value the build passes with -D (VICE's CORE_NAME), and beats a same-file #define, such as an
-    #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is."""
-
-    repository: str
-    branch: str
-    file: str
-    macro: tuple[str, str] | None = None
-    defines: dict[str, str] = field(default_factory=dict)
-
-
-# reap's 24 cores (defaults.yaml's). The branch is the one libretro-super's Android recipe builds; a5200 and picodrive
-# aren't in that recipe, so theirs is the default branch, which their own CI builds for Android.
-SPECS: dict[str, Spec] = {
-    "a5200": Spec("https://github.com/libretro/a5200.git", "master", "libretro/libretro.c"),
-    "bluemsx": Spec("https://github.com/libretro/blueMSX-libretro.git", "master", "libretro.c"),
-    "fbneo": Spec(
-        "https://github.com/libretro/FBNeo.git", "master", "src/burner/libretro/libretro.cpp",
-        # libretro.cpp redefines APP_TITLE for a subset build; title.h's #ifdef FBNEO_DEBUG branch is the [DEBUG] one
-        macro=("src/burner/title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"'),
-    ),
-    "gambatte": Spec("https://github.com/libretro/gambatte-libretro.git", "master", "libgambatte/libretro/libretro.cpp"),
-    "genesis_plus_gx": Spec("https://github.com/libretro/Genesis-Plus-GX.git", "master", "libretro/libretro.c"),
-    "handy": Spec("https://github.com/libretro/libretro-handy.git", "master", "libretro/libretro.cpp"),
-    "mame2003_plus": Spec("https://github.com/libretro/mame2003-plus-libretro.git", "master", "src/mame2003/mame2003.c"),
-    "mednafen_ngp": Spec("https://github.com/libretro/beetle-ngp-libretro.git", "master", "libretro.c"),
-    "mednafen_pce_fast": Spec("https://github.com/libretro/beetle-pce-fast-libretro.git", "master", "libretro.c"),
-    "mednafen_supergrafx": Spec("https://github.com/libretro/beetle-supergrafx-libretro.git", "master", "libretro.cpp"),
-    "mednafen_vb": Spec("https://github.com/libretro/beetle-vb-libretro.git", "master", "libretro.cpp"),
-    "mesen": Spec("https://github.com/libretro/Mesen.git", "master", "Libretro/libretro.cpp"),
-    "mesen-s": Spec("https://github.com/libretro/Mesen-S.git", "master", "Libretro/libretro.cpp"),
-    "mgba": Spec(
-        "https://github.com/libretro/mgba.git", "master", "src/platform/libretro/libretro.c",
-        macro=("CMakeLists.txt", r"^project\((\w+)"),  # projectName is CMake's PROJECT_NAME
-    ),
-    "mupen64plus_next": Spec("https://github.com/libretro/mupen64plus-libretro-nx.git", "develop", "libretro/libretro.c"),
-    "neocd": Spec("https://github.com/libretro/neocd_libretro.git", "master", "src/libretro.cpp"),
-    "picodrive": Spec("https://github.com/libretro/picodrive.git", "master", "platform/libretro/libretro.c"),
-    "pokemini": Spec("https://github.com/libretro/PokeMini.git", "master", "libretro/libretro.c"),
-    "prosystem": Spec("https://github.com/libretro/prosystem-libretro.git", "master", "core/libretro.c"),
-    "snes9x": Spec("https://github.com/libretro/snes9x.git", "master", "libretro/libretro.cpp"),
-    "stella": Spec(
-        "https://github.com/stella-emu/stella.git", "master", "src/os/libretro/libretro.cxx",
-        macro=("src/os/libretro/StellaLIBRETRO.hxx", r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"'),  # stella.getCoreName()
-    ),
-    "vice_x64sc": Spec(
-        "https://github.com/libretro/vice-libretro.git", "master", "libretro/libretro-core.c",
-        # "VICE " CORE_NAME: the Makefile passes -DCORE_NAME=\"$(EMUTYPE)\", and the Android recipe EMUTYPE=x64sc
-        defines={"CORE_NAME": "x64sc"},
-    ),
-    "virtualjaguar": Spec("https://github.com/libretro/virtualjaguar-libretro.git", "master", "libretro.c"),
-    "yabasanshiro": Spec("https://github.com/libretro/yabause.git", "yabasanshiro", "yabause/src/libretro/libretro.c"),
-}
-
-
 def newest(cache: GitCache, spec: Spec) -> Release:
     """The head of the branch the buildbot builds the core from: cores come from its nightlies and have no releases."""
     return Release(spec.branch, f"refs/heads/{spec.branch}", cache.branch(spec.repository, spec.branch))
@@ -182,13 +127,25 @@ class CoreReport(Report):
         return f"the stored facts ({self.against[:7]})" if self.against else "no stored facts"
 
     def _nothing_stored(self) -> str:
-        return f"No stored facts yet: library_name {_json(self.name)}. Accept to store it."
+        if not self.systems:
+            return f"No stored facts yet: library_name {_json(self.name)}. Accept to store it."
+        return f"No stored facts yet: library_name {_json(self.name)}, with the frames of {_count(self.systems, 'system')}. Accept to store them."
 
 
-def compare(core: str, release: Release, stored: StoredCore | None, name: str, where: str) -> CoreReport:
-    """The name read at the branch's head against the stored one. A different name is Changed, never Broken: reap
-    writes the stored name until the new one is accepted."""
-    report = CoreReport(core, release.name, release.commit, stored.source.commit if stored else None, name=name)
-    if stored is not None and stored.library_name != name:
+def compare(core: str, release: Release, stored: StoredCore | None, name: str, where: str, natives: Mapping[str, Reading]) -> CoreReport:
+    """The name and the frames read at the branch's head against the stored ones. A difference is New, Gone or Changed,
+    never Broken: reap goes by the stored facts until the new ones are accepted."""
+    report = CoreReport(core, release.name, release.commit, stored.source.commit if stored else None, systems=len(natives), name=name)
+    if stored is None:
+        return report
+    if stored.library_name != name:
         report.changed.append(f"library_name: {_json(stored.library_name)} -> {_json(name)} ({where})")
+    for system in sorted(natives.keys() - stored.native.keys()):
+        report.new.append(f"native {system}: {native_text(natives[system].native)} ({natives[system].where})")
+    for system in sorted(stored.native.keys() - natives.keys()):
+        report.gone.append(f"native {system} (was {native_text(stored.native[system])})")
+    for system in sorted(natives.keys() & stored.native.keys()):
+        before, now = stored.native[system], natives[system]
+        if before != now.native:
+            report.changed.append(f"native {system}: {native_diff(before, now.native)} ({now.where})")
     return report
```

`src/reap/scan/compare.py`:

```diff
diff --git a/src/reap/scan/compare.py b/src/reap/scan/compare.py
index 284adff..80d67d7 100644
--- a/src/reap/scan/compare.py
+++ b/src/reap/scan/compare.py
@@ -7,7 +7,7 @@ import json
 from dataclasses import dataclass, field
 from typing import Any
 
-from reap.appdata import Input, Place, Scan, Key, StoredScan, dump_stored, input_json, place_item, place_json, key_item, key_json, system_item, system_json
+from reap.appdata import Input, Native, Place, Scan, Key, StoredScan, dump_stored, input_json, place_item, place_json, key_item, key_json, system_item, system_json
 
 
 @dataclass
@@ -86,6 +86,20 @@ def _place_diff(before: Place, after: Place) -> str:
     return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))
 
 
+def native_text(native: Native | None) -> str:
+    return "no one size" if native is None else f"size {list(native.size)}, aspect {native.aspect}"
+
+
+def native_diff(before: Native | None, after: Native | None) -> str:
+    if before is None or after is None:
+        return f"{native_text(before)} -> {native_text(after)}"
+    return ", ".join(
+        f"{name} {_json(old)} -> {_json(new)}"
+        for name, old, new in (("size", list(before.size), list(after.size)), ("aspect", before.aspect, after.aspect))
+        if old != new
+    )
+
+
 def compare(app: str, release: str, commit: str, stored: StoredScan | None, scan: Scan, uses: set[tuple[str, tuple[str, ...]]]) -> Report:
     """What changed between the stored scan and a new scan. A gone key that a mapping uses is Broken, and with
     no stored scan, so is a used key the new scan lacks."""
@@ -139,6 +153,8 @@ def compare(app: str, release: str, commit: str, stored: StoredScan | None, scan
         report.changed.append(f"version: {_json(stored.facts.version)} -> {_json(scan.facts.version)}{_at(scan, 'version')}")
     if stored.facts.input != scan.facts.input:
         report.changed.append(f"input: {_json(_input(stored.facts.input))} -> {_json(_input(scan.facts.input))}{_at(scan, 'input')}")
+    if stored.facts.native != scan.facts.native:
+        report.changed.append(f"native: {native_diff(stored.facts.native, scan.facts.native)}{_at(scan, 'native')}")
     return report
 
 
```

`src/reap/scan/cli.py`:

```diff
diff --git a/src/reap/scan/cli.py b/src/reap/scan/cli.py
index f1cda82..9f9c88f 100644
--- a/src/reap/scan/cli.py
+++ b/src/reap/scan/cli.py
@@ -16,7 +16,8 @@ from reap.device.adb import Adb
 from reap.errors import ConfigError, ReapError, ScanError
 from reap.scan import cores, folders, models
 from reap.scan.apps import SCANNERS
-from reap.scan.compare import Report, compare, reproduce
+from reap.scan.apps.native import Reading, read_natives
+from reap.scan.compare import Report, _count, compare, reproduce
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, tag_release
 from reap.scan.tree import GitTree
@@ -45,7 +46,7 @@ def build_parser() -> argparse.ArgumentParser:
     scan.add_argument("--reviewed", action="store_true", help="scan the reviewed commit, which must reproduce the stored scan")
     accept = actions.add_parser("accept", help="store the newest scan and record it as reviewed")
     accept.add_argument("app", metavar="APP")
-    core_part = parts.add_parser("cores", help="read RetroArch cores' library_name from their source")
+    core_part = parts.add_parser("cores", help="read RetroArch cores' names and frame sizes from their source")
     core_actions = core_part.add_subparsers(dest="action", metavar="ACTION")
     scan_cores = core_actions.add_parser("scan", help="read the head of each core's branch and report against its stored facts")
     scan_cores.add_argument("cores", nargs="*", metavar="CORE", help="cores to scan (default: every core with a Spec)")
@@ -226,13 +227,15 @@ def _spec(specs: dict[str, cores.Spec], core: str) -> cores.Spec:
     return specs[core]
 
 
-def _read_core(spec: cores.Spec, cache: Any, commit: str) -> tuple[str, str]:
-    return cores.library_name(GitTree(cache, spec.repository, commit), spec)
+def _read_core(spec: cores.Spec, cache: Any, commit: str) -> tuple[str, str, dict[str, Reading]]:
+    """The core's library_name, where it was read, and the frame it draws each system of its Spec at."""
+    tree = GitTree(cache, spec.repository, commit)
+    return *cores.library_name(tree, spec), read_natives(tree, spec.native)
 
 
 def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, cores_dir: Path, out: TextIO) -> int:
-    """Each core's library_name at the head of its branch, reported against its stored facts, as _scan reports an
-    app's: a scanner problem or a failed fetch fails the run; a changed name doesn't."""
+    """Each core's facts at the head of its branch, reported against its stored facts, as _scan reports an
+    app's: a scanner problem or a failed fetch fails the run; a changed fact doesn't."""
     failed = False
     for core in names:
         spec = _spec(specs, core)
@@ -245,19 +248,19 @@ def _scan_cores(names: list[str], specs: dict[str, cores.Spec], cache: Any, core
             failed = True
             continue
         try:
-            name, where = _read_core(spec, cache, commit)
+            name, where, natives = _read_core(spec, cache, commit)
         except ScanError as exc:
             report = cores.CoreReport(core, release.name, commit, stored.source.commit if stored else None)
             report.problems.append(str(exc))
         else:
-            report = cores.compare(core, release, stored, name, where)
+            report = cores.compare(core, release, stored, name, where, natives)
         print(report.render(), file=out)
         failed |= report.failed
     return 1 if failed else 0
 
 
 def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, cores_dir: Path, out: TextIO, err: TextIO) -> int:
-    """The library_name at the head of the core's branch into data/cores/<core>.scan.json. Nothing a mapping uses can
+    """The facts at the head of the core's branch into data/cores/<core>.scan.json. Nothing a mapping uses can
     break, so only a scanner problem or a failed fetch stops it; a stored file it can't read is replaced, and says so."""
     spec = _spec(specs, core)
     try:
@@ -267,9 +270,11 @@ def _accept_core(core: str, specs: dict[str, cores.Spec], cache: Any, cores_dir:
         print(f"{core}: the stored facts can't be read, so they're replaced as if there were none: {exc}", file=err)
     release = cores.newest(cache, spec)
     commit = cache.fetch(spec.repository, release.ref, release.commit)
-    name, _where = _read_core(spec, cache, commit)
-    appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name))
-    print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}", file=out)
+    name, _where, natives = _read_core(spec, cache, commit)
+    native = {system: reading.native for system, reading in natives.items()}
+    appdata.save_core(cores_dir, appdata.StoredCore(core, appdata.CoreSource(spec.repository, spec.branch, commit), name, native))
+    frames = f", with the frames of {_count(len(native), 'system')}" if native else ""
+    print(f"{core}: accepted {release.name} ({commit[:7]}): library_name {json.dumps(name, ensure_ascii=False)}{frames}", file=out)
     return 0
 
 
```

- [ ] **Step 5: Run the three files again, then the suite on both Pythons.** Expected: all pass.

- [ ] **Step 6: Commit:** `git commit -m "reap-scan cores: read each system's frame with the name, and report one that differs"`

### Task 4: The 24 cores' frames

**Files:**
- Modify: `src/reap/scan/corespecs.py` (the whole file is below)
- Modify: `src/reap/data/cores/*.scan.json` (24, by `accept`)
- Modify: `docs/topics/scanning.md` (the commit in its example)
- Test: `tests/test_scan_cores.py`, `tests/test_builtin_data.py`

**Interfaces:**
- Consumes: Task 3's `Spec.native`; Task 2's `Frame`, `PerGame`, `Pin`, `Read`, `Stated`.
- Produces: `native` for 33 systems in the stored facts, which plan 4 reads through `Apps.core(core).native`; `_default(file,
  key, value, table="") -> Pin` and the shared lines above `SPECS`, which Task 5 uses.

- [ ] **Step 1: Write the failing tests**

`tests/test_scan_cores.py`:

```diff
diff --git a/tests/test_scan_cores.py b/tests/test_scan_cores.py
index 528643e..6fdb5e5 100644
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -5,8 +5,9 @@ import yaml
 
 from reap.appdata import CoreSource, Native, StoredCore, data_dir
 from reap.errors import ScanError
-from reap.scan.apps.native import Reading
+from reap.scan.apps.native import Frame, PerGame, Read, Reading
 from reap.scan.cores import SPECS, Spec, compare, library_name, newest
+from reap.scan.corespecs import _default
 from reap.scan.release import Release
 from reap.scan.tree import DictTree
 
@@ -161,3 +162,52 @@ def test_every_spec_names_a_github_or_gitlab_repository_and_a_branch():
         assert spec.branch and spec.file, core
         if spec.macro is not None:
             assert spec.macro[0] and re.compile(spec.macro[1]).groups == 1, core
+
+
+def test_every_core_has_a_frame_for_each_system_it_runs_and_its_patterns_have_the_groups_a_number_needs():
+    systems = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8"))["systems"]
+    runs = {core: {system for system, entry in systems.items() if entry.get("core") == core} for core in SPECS}
+    assert sum(map(len, runs.values())) == 33
+    for core, spec in SPECS.items():
+        assert runs[core] <= set(spec.native) <= set(systems), core
+        for system, frame in spec.native.items():
+            pins = list(frame.rests_on) if isinstance(frame, PerGame) else []
+            for name in ("width", "height", "aspect") if isinstance(frame, Frame) else ():
+                number = getattr(frame, name)
+                if isinstance(number, Read):
+                    assert re.compile(number.pattern).groups in ((1, 2) if name == "aspect" else (1,)), (core, system, name)
+                else:
+                    pins += number.rests_on
+                    assert number.rests_on, (core, system, name)  # a stated value rests on something
+            for file, pattern in pins:
+                assert file and re.compile(pattern).groups == 0, (core, system, pattern)
+    assert {system for spec in SPECS.values() for system, frame in spec.native.items() if isinstance(frame, PerGame)} == {
+        "arcade_finalburnneo", "arcade_mame2003plus", "sega_saturn", "snk_neo_geo",
+    }
+
+
+@pytest.mark.parametrize("last_row", ["         { NULL, NULL },\n", ""], ids=["closed", "open"])  # Genesis Plus GX leaves one open
+def test_an_options_default_is_its_own_not_a_later_options(last_row):
+    source = "".join(
+        f'   {{\n      "{key}",\n      "Label",\n      {{\n         {{ "disabled", NULL }},\n         {{ "enabled", NULL }},\n{last_row}      }},\n      "{default}"\n   }},\n'
+        for key, default in (("core_filter", "disabled"), ("core_crop", "enabled"))
+    )
+
+    def reads(key, value):
+        file, pattern = _default("o.h", key, value)
+        return file == "o.h" and re.search(pattern, source, re.MULTILINE) is not None
+
+    assert reads("core_filter", "disabled") and reads("core_crop", "enabled")
+    assert not reads("core_filter", "enabled")  # the crop's, further on
+    assert not reads("core_crop", "disabled")
+
+
+def test_an_options_default_is_the_one_in_the_table_named():  # blueMSX lists its options twice
+    option = '   {{\n      "core_crop",\n      {{\n         {{ "disabled", NULL }},\n      }},\n      "{}"\n   }},\n'
+    source = "".join(f"struct option {table}[] = {{\n{option.format(default)}}};\n" for table, default in (("defs_v2", "enabled"), ("defs_v1", "disabled")))
+
+    def reads(value, table):
+        return re.search(_default("o.h", "core_crop", value, table=table)[1], source, re.MULTILINE) is not None
+
+    assert reads("enabled", "defs_v2") and reads("disabled", "defs_v1")
+    assert not reads("disabled", "defs_v2") and not reads("enabled", "defs_v1")  # the other table's
```

`tests/test_builtin_data.py`:

```diff
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 0ea62b8..7ffa0b3 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -6,6 +6,8 @@ import yaml
 
 from reap.appdata import controller_from, data_dir, dump_controller, save_controller
 from reap.config.builtin import load_builtin, system_ids
+from reap.scan.apps.native import PerGame
+from reap.scan.cores import SPECS
 from reap.errors import ConfigError
 from tests.test_appdata import NOVA, NOVA_WITHOUT_FORMAT_AND_PROFILE
 
@@ -149,6 +151,15 @@ def test_every_core_has_stored_facts_with_a_library_name():
     assert len(cores) == 24 and len({stored.library_name for stored in facts.values()}) == 24
 
 
+def test_every_core_s_facts_hold_the_frames_its_spec_reads():
+    apps = load_builtin().apps
+    natives = {core: apps.core(core).native for core in SPECS}
+    assert {core: set(native) for core, native in natives.items()} == {core: set(spec.native) for core, spec in SPECS.items()}
+    assert {system for native in natives.values() for system, frame in native.items() if frame is None} == {
+        system for spec in SPECS.values() for system, frame in spec.native.items() if isinstance(frame, PerGame)
+    }
+
+
 def shipped_data(tmp_path):
     """A copy of the package's data, for a test to add a models file to."""
     data = tmp_path / "data"
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_cores.py tests/test_builtin_data.py`
Expected: a collection error, `cannot import name '_default'`.

- [ ] **Step 3: Replace `src/reap/scan/corespecs.py`**

```python
"""Where the core scanner reads each of reap's 24 cores: Spec, and SPECS, one for each (docs/topics/scanning.md#cores).
reap.scan.cores holds the reader, and reap.scan.apps.native the reader of the frames."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from reap.scan.apps.native import Frame, PerGame, Pin, Read, Stated


@dataclass(frozen=True)
class Spec:
    """Where a core's facts are read. `file` holds retro_get_system_info. `macro` is (file, regex), the regex
    with one group and searched with re.MULTILINE: it gives the name's value when the assignment's right-hand side is
    one identifier or a call, and beats a same-file #define, which a subset build may redefine (FBNeo's APP_TITLE).
    `defines` holds a value the build passes with -D (VICE's CORE_NAME), and beats a same-file #define, such as an
    #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is. `native` holds, for
    each of reap's systems the core may run, how the frame it draws while a game runs is read."""

    repository: str
    branch: str
    file: str
    macro: tuple[str, str] | None = None
    defines: dict[str, str] = field(default_factory=dict)
    native: dict[str, Frame | PerGame] = field(default_factory=dict)


def _default(file: str, key: str, value: str, table: str = "") -> Pin:
    """The pin of a core option's default: the text after the option's list of values, which ends at the first line that
    is a `},` alone. `value` is a regex. The search can't run on into another option's list. `table` names the array to
    look in, where a file lists its options twice."""
    start = rf"{table}\[\] = \{{(?:(?!^\}};)[\s\S])*" if table else ""
    return file, rf'{start}"{re.escape(key)}",(?:(?!^\s*\}},$)[\s\S])*^\s*\}},\s*"{value}"'


# What the stated numbers rest on: the lines a running game goes through, from what sets a size to the call that hands the
# frame to RetroArch, and the default of each option that changes it. A line that only gives what a core reports before
# its first frame isn't one of them.

_A5200 = "libretro/libretro.c"
_A5200_OUT = (_A5200, r"^\s*video_cb\(video_buffer, A5200_VIDEO_WIDTH, A5200_VIDEO_HEIGHT,")

_BLUEMSX_OPTIONS = ("libretro_core_options.h", "option_defs_us_v2")  # of its two lists, the one RetroArch takes
_BLUEMSX_OUT = (
    ("libretro.c", r"^\s*video_cb\(image_buffer, image_buffer_current_width, image_buffer_height,"),
    ("libretro.c", r'^\s*bool newval = \(!strcmp\(var\.value, "disabled"\)\);'),
    _default(_BLUEMSX_OPTIONS[0], "bluemsx_overscan", "disabled", table=_BLUEMSX_OPTIONS[1]),
    _default(_BLUEMSX_OPTIONS[0], "bluemsx_msxtype", "Auto", table=_BLUEMSX_OPTIONS[1]),
)

_GAMBATTE = "libgambatte/libretro/libretro.cpp"
_GAMBATTE_OUT = (_GAMBATTE, r"^\s*video_cb\(video_buf, VIDEO_WIDTH, VIDEO_HEIGHT,")
_GAMBATTE_GAME_BOY = Frame(
    Stated(160, ((_GAMBATTE, r"^#define GB_SCREEN_WIDTH 160$"), (_GAMBATTE, r"^#define VIDEO_WIDTH \(GB_SCREEN_WIDTH \* NUM_GAMEBOYS\)$"), _GAMBATTE_OUT)),
    Stated(144, ((_GAMBATTE, r"^#define VIDEO_HEIGHT 144$"), _GAMBATTE_OUT)),
    Stated(160 / 144, (
        (_GAMBATTE, r"^\s*info->geometry\.aspect_ratio = \(float\)GB_SCREEN_WIDTH / \(float\)VIDEO_HEIGHT;"),
        (_GAMBATTE, r"^#define GB_SCREEN_WIDTH 160$"),
        (_GAMBATTE, r"^#define VIDEO_HEIGHT 144$"),
    )),
)

# Genesis Plus GX: an analogue console's pixels are as wide as the TV's sample rate over the VDP's dot clock makes them.
_GX = "libretro/libretro.c"
_GX_OPTIONS = "libretro/libretro_core_options.h"
_GX_OVERSCAN = _default(_GX_OPTIONS, "genesis_plus_gx_overscan", "disabled")
_GX_OUT = (
    (_GX, r"^\s*vwidth  = bitmap\.viewport\.w \+ \(bitmap\.viewport\.x \* 2\);"),
    (_GX, r"^\s*vheight = bitmap\.viewport\.h \+ \(bitmap\.viewport\.y \* 2\);"),
    (_GX, r"^\s*video_cb\(bitmap\.data \+ bmdoffset, vwidth - vwoffset, vheight, 720 \* 2\);"),
    _GX_OVERSCAN,
    _default(_GX_OPTIONS, "genesis_plus_gx_blargg_ntsc_filter", "disabled"),
)
_GX_AUTO_ASPECT = (  # what the aspect option's `auto` does: the Game Gear's own rule, and else the formula under it
    (_GX, r"^\s*if \(config\.aspect_ratio == 0\)\s*\{\s*if \(\(system_hw == SYSTEM_GG \|\| system_hw == SYSTEM_GGMS\) && config\.overscan == 0 && config\.gg_extra == 0\)\s*"
          r"return \(6\.0 / 5\.0\) \* \(\(double\)vwidth / \(double\)vheight\);\s*\}\s*is_h40  = bitmap\.viewport\.w == 320;"),
    _default(_GX_OPTIONS, "genesis_plus_gx_aspect_ratio", "auto"),
)
_GX_ASPECT = (
    *_GX_AUTO_ASPECT,
    (_GX, r"^\s*dotrate = system_clock / \(is_h40 \? 8\.0 : 10\.0\);"),
    (_GX, r"^\s*videosamplerate = vdp_pal \? 14750000\.0 : 135000000\.0 / 11\.0;"),
    (_GX, r"^\s*return \(videosamplerate / dotrate\) \* \(\(double\)\(vwidth - vwoffset\) / \(\(double\)vheight \* 2\.0\)\);"),
    ("core/system.h", r"^#define MCLOCK_NTSC 53693175$"),
    _default(_GX_OPTIONS, "genesis_plus_gx_region_detect", "auto"),
    _default(_GX_OPTIONS, "genesis_plus_gx_vdp_mode", "auto"),
)
_GX_16_BIT = Frame(  # the 320-wide mode; the 256-wide one has the same height and aspect
    Stated(320, (("core/system.c", r"^\s*bitmap\.viewport\.w = 256 \+ \(\(reg\[12\] & 0x01\) << 6\);"), *_GX_OUT)),
    Stated(224, (("core/system.c", r"^\s*bitmap\.viewport\.h = 224;"), *_GX_OUT, _default(_GX_OPTIONS, "genesis_plus_gx_render", "single field"))),
    Stated((135000000 / 11) / (53693175 / 8) * 320 / (224 * 2), _GX_ASPECT),
)
_GX_AT_RESET = ("core/vdp_ctrl.c", r"^\s*bitmap\.viewport\.w\s+= 256;\s*bitmap\.viewport\.h\s+= 192;")
_GX_8_BIT = Frame(  # a Master System game in its 224-line mode is 256x224, so 1.306
    Stated(256, (_GX_AT_RESET, *_GX_OUT, _default(_GX_OPTIONS, "genesis_plus_gx_left_border", "disabled"))),
    Stated(192, (_GX_AT_RESET, *_GX_OUT)),
    Stated((135000000 / 11) / (53693175 / 10) * 256 / (192 * 2), _GX_ASPECT),
)
_GX_GG_EXTRA = _default(_GX_OPTIONS, "genesis_plus_gx_gg_extra", "disabled")
_GX_GAME_GEAR = Frame(  # a cartridge in the console's Master System mode is 256x192, so 1.6
    Stated(256 - 2 * 48, (_GX_AT_RESET, (_GX, r"^\s*bitmap\.viewport\.x = \(config\.overscan & 2\) \? 14 : -48;"), *_GX_OUT, _GX_GG_EXTRA)),
    Stated(192 - 2 * 24, (_GX_AT_RESET, ("core/vdp_ctrl.c", r"^\s*bitmap\.viewport\.y = \(config\.overscan & 1\) \? \(24 \* \(vdp_pal \+ 1\)\) : -24;"), *_GX_OUT, _GX_GG_EXTRA)),
    Stated((6 / 5) * (160 / 144), (*_GX_AUTO_ASPECT, _GX_OVERSCAN, _GX_GG_EXTRA)),
)

_NEO_GEO_POCKET = Frame(
    Read("libretro.c", r"^\s*spec\.DisplayRect\.w\s+= (\d+);"),
    Read("libretro.c", r"^\s*spec\.DisplayRect\.h\s+= (\d+);"),
    Read("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \(([\d.]+) / ([\d.]+)\)$"),
)

# The two PC Engine cores draw lines 3 to 242 at their options' defaults, and a width by the clock the game sets.
_PCE_OPTIONS = "libretro_core_options.h"
_PCE_WIDTHS = r"^static int defined_width\[3\] = \{256, 352, 512\};"
_PCE_WIDTH = r"DisplayRect->w = defined_width\[vce\.dot_clock\];"
_PCE_HEIGHT = r'DisplayRect->h = MDFN_GetSettingUI\("pce_fast\.slend"\) - DisplayRect->y \+ 1;'
_PCE_FAST = "mednafen/pce_fast/vdc.c"
_PCE_FAST_OUT = ("libretro.c", r"^\s*video_cb\(surf->pixels \+ surf->pitch \* spec\.DisplayRect\.y,\s*video_width, video_height,")
_PC_ENGINE = Frame(  # the 256-wide mode; the 352- and 512-wide ones have the same height and aspect
    Stated(256, ((_PCE_FAST, _PCE_WIDTHS), (_PCE_FAST, _PCE_WIDTH), _PCE_FAST_OUT)),
    Stated(242 - 3 + 1, ((_PCE_FAST, _PCE_HEIGHT), _default(_PCE_OPTIONS, "pce_fast_initial_scanline", "3"), _default(_PCE_OPTIONS, "pce_fast_last_scanline", "242"), _PCE_FAST_OUT)),
    Stated((6 / 5) * (243 / 240), (
        ("libretro.c", r"^\s*system_av_info\.geometry\.aspect_ratio = MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \* \(\(float\) MEDNAFEN_CORE_GEOMETRY_BASE_H / height\);"),
        ("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \(6\.0 / 5\.0\)$"),
        ("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_BASE_H 243$"),
    )),
)
_SUPERGRAFX = "mednafen/pce_fast/vdc.cpp"
_SUPERGRAFX_OUT = ("libretro.cpp", r"^\s*video_cb\(surf->pixels16 \+ surf->pitchinpix \* spec\.DisplayRect\.y, width, height,")
_SUPERGRAFX_HEIGHT = Stated(242 - 3 + 1, (
    (_SUPERGRAFX, _PCE_HEIGHT), _default(_PCE_OPTIONS, "sgx_initial_scanline", "3"), _default(_PCE_OPTIONS, "sgx_last_scanline", "242"), _SUPERGRAFX_OUT,
))
_SUPERGRAFX_ASPECT = (
    ("libretro.cpp", r"exact_par_per_freq\[\] = \{ 8\.0f / 7\.0f, 6\.0f / 7\.0f, 4\.0f / 7\.0f \};"),
    ("libretro.cpp", r"^\s*par = exact_par_per_freq\[vce\.dot_clock\];"),
    ("libretro.cpp", r"^\s*return \(float\)width \* par / \(float\)height;"),
    _default(_PCE_OPTIONS, "sgx_aspect_ratio", "auto"),
)

_VIRTUAL_BOY_OUT = (  # vb_vr is on by default, and draws both eyes side by side only where RetroArch shows them on a headset
    ("mednafen/vb/vip.c", r"default:\s*espec->DisplayRect\.w = 384;\s*espec->DisplayRect\.h = 224;"),
    ("libretro.cpp", r"^\s*video_cb\(pix, width, height,"),
    ("libretro.cpp", r'^\s*VB3DMode\s+= stereo_screen \? VB3DMODE_SIDEBYSIDE : MDFN_GetSettingUI\("vb\.3dmode"\);'),
    ("libretro_vr.cpp", r"^\s*set_stereo_map\(vr_option != VB_VR_OFF && \(status & both\) == both\);"),
    _default("libretro_core_options.h", "vb_3dmode", "anaglyph"),
)

_MESEN_OPTIONS = "Libretro/libretro_core_options.h"
_MESEN_OUT = (  # with the filter on, the frame is another size, and a turned screen swaps the two
    ("Core/VideoRenderer.cpp", r"^\s*_sendFrame\(frameBuffer, width, height,"),
    _default(_MESEN_OPTIONS, "mesen_ntsc_filter", "Disabled"),
    _default(_MESEN_OPTIONS, "mesen_screenrotation", "None"),
)
_MESEN_ACROSS = tuple(_default(_MESEN_OPTIONS, f"mesen_overscan_{side}", "None") for side in ("left", "right"))
_MESEN_DOWN = tuple(_default(_MESEN_OPTIONS, f"mesen_overscan_{side}", "None") for side in ("up", "down"))
_MESEN = Frame(
    Stated(256, (("Core/EmulationSettings.h", r"^\s*return 256 - Left - Right;"), *_MESEN_ACROSS, *_MESEN_OUT)),
    Stated(240, (("Core/EmulationSettings.h", r"^\s*return 240 - Top - Bottom;"), *_MESEN_DOWN, *_MESEN_OUT)),
    Stated(128 / 105, (
        ("Core/EmulationSettings.cpp", r"\(model == NesModel::PAL \|\| model == NesModel::Dendy\) \? \(9440000\.0 / 6384411\.0\) : \(128\.0 / 105\.0\);"),
        ("Core/VideoRenderer.h", r"^\s*ratio \*= \(float\)_console->GetSettings\(\)->GetOverscanDimensions\(\)\.GetScreenWidth\(\) / _console->GetSettings\(\)->GetOverscanDimensions\(\)\.GetScreenHeight\(\) / 256 \* 240;"),
        _default(_MESEN_OPTIONS, "mesen_aspect_ratio", "Auto"),
        _default(_MESEN_OPTIONS, "mesen_region", "Auto"),
        _default(_MESEN_OPTIONS, "mesen_screenrotation", "None"),
        *_MESEN_ACROSS, *_MESEN_DOWN,
    )),
)

# Mesen-S lists each option's values in one string, the default first.
_MESEN_S = "Libretro/libretro.cpp"
_MESEN_S_RENDERER = "Libretro/LibretroRenderer.h"
_MESEN_S_OUT = ((_MESEN_S_RENDERER, r"^\s*_sendFrame\(frameBuffer, width, height,"), (_MESEN_S, r'\{ MesenNtscFilter, "NTSC filter; Disabled\|'))
_MESEN_S_OVERSCAN = ((_MESEN_S, r'\{ MesenOverscanVertical, "Vertical Overscan; None\|'), (_MESEN_S, r'\{ MesenOverscanHorizontal, "Horizontal Overscan; None\|'))
_MESEN_S_ASPECT = (
    (_MESEN_S_RENDERER, r"^\s*int width = \(256 - overscan\.Left - overscan\.Right\);\s*int height = \(239 - overscan\.Top - overscan\.Bottom\);"),
    (_MESEN_S_RENDERER, r"^\s*info\.geometry\.aspect_ratio = \(float\)\(width \* aspectRatio / height\);"),
    ("Core/EmuSettings.cpp", r"case VideoAspectRatio::Auto: return region == ConsoleRegion::Pal \? \(11\.0 / 8\.0\) : \(8\.0 / 7\.0\);"),
    (_MESEN_S, r'\{ MesenAspectRatio, "Aspect Ratio; Auto\|'),
    (_MESEN_S, r'\{ MesenRegion, "Region; Auto\|'),
)
_MESEN_S_SNES = Frame(  # a game in a hi-res mode draws twice both, at the same aspect
    Stated(256, (("Core/Ppu.cpp", r"^\s*uint16_t width = _useHighResOutput \? 512 : 256;"), *_MESEN_S_OUT, *_MESEN_S_OVERSCAN)),
    Stated(239, (("Core/Ppu.cpp", r"^\s*uint16_t height = _useHighResOutput \? 478 : 239;"), *_MESEN_S_OUT, *_MESEN_S_OVERSCAN)),
    Stated(256 * (8 / 7) / 239, (*_MESEN_S_ASPECT, *_MESEN_S_OVERSCAN)),
)
_MESEN_S_AS_SUPER_GAME_BOY = (  # what makes a game without colour a Super Game Boy one
    (_MESEN_S, r'\{ MesenGbModel, "Game Boy Model; Auto\|'),
    ("Core/Gameboy.cpp", r"model = GameboyModel::GameboyColor;\s*\} else \{\s*model = GameboyModel::SuperGameboy;"),
)
_MESEN_S_SUPER_GAME_BOY = Frame(  # with the Super Game Boy's BIOS in place; without it, a Game Boy's 160x144
    Stated(256, (*_MESEN_S_SNES.width.rests_on, *_MESEN_S_AS_SUPER_GAME_BOY)),
    Stated(239, (*_MESEN_S_SNES.height.rests_on, *_MESEN_S_AS_SUPER_GAME_BOY)),
    Stated(256 * (8 / 7) / 239, (*_MESEN_S_SNES.aspect.rests_on, *_MESEN_S_AS_SUPER_GAME_BOY)),
)

_MGBA = "src/platform/libretro/libretro.c"
_MGBA_ASPECT = (_MGBA, r"^\s*info->geometry\.aspect_ratio = width / \(double\) height;")
_GBA_VIDEO = "include/mgba/gba/interface.h"

_N64_OPTIONS = "libretro/libretro_core_options.h"

_NEOCD_OPTIONS = "src/libretro_variables.cpp"
_NEOCD_WIDTH = (("src/video.h", r"FRAMEBUFFER_WIDTH = 320;"), (_NEOCD_OPTIONS, r'CATEGORY_VIDEO, "8", VALUES_OVERSCAN_H\);'))

_PICO = "platform/libretro/libretro.c"
_PICO_OPTIONS = "platform/libretro/libretro_core_options.h"
_PICO_ASPECT = (  # square pixels, the aspect option's default
    (_PICO, r"^\s*common_width = vout_width;\s*if \(vout_aspect != 0\)\s*common_width = vout_aspect \* tv_height;"),
    (_PICO, r"^\s*info->geometry\.aspect_ratio = common_width / vout_height;"),
    (_PICO, r"^static const float VOUT_PAR = 0\.0;"),
    _default(_PICO_OPTIONS, "picodrive_aspect", "PAR"),
)
_PICO_16_BIT = Frame(
    Read("pico/draw.c", r"^\s*int loffs = \d+, lines = \d+, coffs = \d+, columns = (\d+);"),
    Read("pico/draw.c", r"^\s*int loffs = \d+, lines = (\d+), coffs = \d+, columns = \d+;"),
    Stated(320 / 224, (*_PICO_ASPECT, ("pico/draw.c", r"^\s*int loffs = 8, lines = 224, coffs = 0, columns = 320;"))),
)

_POKEMINI = "libretro/libretro.c"
_POKEMINI_OUT = (
    (_POKEMINI, r"^\s*video_cb\(video_buffer, video_width, video_height,"),
    (_POKEMINI, r"^\s*video_scale = 4;"),
    ("libretro/libretro_core_options.h", r'"pokemini_video_scale",[\s\S]*?#else\s*"4x"\s*#endif'),
)
_POKEMINI_WIDTH, _POKEMINI_HEIGHT = (_POKEMINI, r"^#define PM_SCEEN_WIDTH\s+96$"), (_POKEMINI, r"^#define PM_SCEEN_HEIGHT\s+64$")

_PROSYSTEM = "core/libretro.c"
_PROSYSTEM_OUT = (("core/Region.c", r"^static const rect REGION_VISIBLE_AREA_NTSC = \{0, 26, 319, 248\};"), (_PROSYSTEM, r"^\s*video_cb\(videoBuffer, videoWidth, videoHeight,"))

_SNES9X = "libretro/libretro.cpp"
_SNES9X_OPTIONS = "libretro/libretro_core_options.h"
_SNES9X_OUT = (
    (_SNES9X, r"^\s*video_cb\(GFX\.Screen \+ \(\(int\)\(GFX\.Pitch >> 1\) \* overscan_offset\), width, height, GFX\.Pitch\);"),
    _default(_SNES9X_OPTIONS, "snes9x_mode7_hires", "disabled"),
)

_STELLA = "src/os/libretro/libretro.cxx"
_STELLA_HEADER = "src/os/libretro/StellaLIBRETRO.hxx"
_STELLA_ACROSS = _default(_STELLA, "stella_crop_hoverscan", "disabled")
_STELLA_LINES = (  # an NTSC game's lines, with nothing cropped
    ("src/emucore/tia/frame-manager/FrameManager.hxx", r"^\s*baseHeightNTSC = 228,"),
    ("src/os/libretro/StellaLIBRETRO.cxx", r'^\s*settings\.setValue\("tia\.vsizeadjust", 0\);'),
    _default(_STELLA, "stella_crop_voverscan", "0"),
    _default(_STELLA, "stella_console", "auto"),
)

_VICE = "libretro/libretro-core.c"
_VICE_CANVAS = "vice/src/video/video-canvas.c"
_VICE_TIMING = "vice/src/viciisc/vicii-timing.h"
_VICE_MODEL = _default(_VICE, "vice_c64_model", "C64 PAL auto")
_VICE_OUT = (
    (_VICE, r"^\s*video_cb\(retro_bmp \+ retro_bmp_offset, retrow_crop, retroh_crop,"),
    ("vice/src/viciisc/vicii-resources.c", r'\{ "VICIIBorderMode", VICII_NORMAL_BORDERS,'),
    _VICE_MODEL,
    _default(_VICE, "vice_crop", "disabled"),
)

_JAGUAR = "libretro.c"
_JAGUAR_OPTIONS = "libretro_core_options.h"
_JAGUAR_SCALE = _default(_JAGUAR_OPTIONS, "virtualjaguar_internal_resolution", "1x")

# reap's 24 cores (defaults.yaml's). The branch is the one libretro-super's Android recipe builds; a5200 and picodrive
# aren't in that recipe, so theirs is the default branch, which their own CI builds for Android.
SPECS: dict[str, Spec] = {
    "a5200": Spec(
        "https://github.com/libretro/a5200.git", "master", _A5200,
        native={"atari_5200": Frame(
            Stated(320, ((_A5200, r"^#define A5200_VIDEO_WIDTH 320$"), _A5200_OUT)),
            Stated(224, ((_A5200, r"^#define A5200_VIDEO_HEIGHT 224$"), _A5200_OUT)),
            Read(_A5200, r"^\s*info->geometry\.aspect_ratio = ([\d.]+)f / ([\d.]+)f;"),
        )},
    ),
    "bluemsx": Spec(
        "https://github.com/libretro/blueMSX-libretro.git", "master", "libretro.c",
        native={"cbs_colecovision": Frame(
            Stated(272, (("libretro.c", r"^\s*image_buffer_base_width\s+=\s+272;"), *_BLUEMSX_OUT)),
            Stated(240, (("Src/VideoChips/VDP.c", r"^\s*frameBufferSetLineCount\(frameBuffer, 240\);"), *_BLUEMSX_OUT)),
            Stated(272 / 240, (  # it reports 0, for which RetroArch takes the width it reports over the height
                ("libretro.c", r"^\s*info->geometry\.aspect_ratio = 0;"),
                ("libretro.c", r"^\s*width  = use_overscan \? 272 : \(272 - 16\);\s*height = use_overscan \? 240 : "),
                *_BLUEMSX_OUT[1:],
            )),
        )},
    ),
    "fbneo": Spec(
        "https://github.com/libretro/FBNeo.git", "master", "src/burner/libretro/libretro.cpp",
        # libretro.cpp redefines APP_TITLE for a subset build; title.h's #ifdef FBNEO_DEBUG branch is the [DEBUG] one
        macro=("src/burner/title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"'),
        native=dict.fromkeys(
            ("arcade_finalburnneo", "snk_neo_geo"),
            PerGame((("src/burner/libretro/libretro.cpp", r"^\s*BurnDrvGetFullSize\(&nGameWidth, &nGameHeight\);"),)),
        ),
    ),
    "gambatte": Spec(
        "https://github.com/libretro/gambatte-libretro.git", "master", _GAMBATTE,
        native={"nintendo_game_boy": _GAMBATTE_GAME_BOY, "nintendo_game_boy_color": _GAMBATTE_GAME_BOY},
    ),
    "genesis_plus_gx": Spec(
        "https://github.com/libretro/Genesis-Plus-GX.git", "master", _GX,
        native={
            "sega_cd": _GX_16_BIT, "sega_game_gear": _GX_GAME_GEAR, "sega_genesis": _GX_16_BIT,
            "sega_master_system": _GX_8_BIT, "sega_sg_1000": _GX_8_BIT,
        },
    ),
    "handy": Spec(
        "https://github.com/libretro/libretro-handy.git", "master", "libretro/libretro.cpp",
        native={"atari_lynx": Frame(  # a cartridge that asks to be turned is drawn 102 wide and 160 high
            Read("libretro/libretro.cpp", r"^#define RETRO_LYNX_WIDTH\s+(\d+)$"),
            Read("libretro/libretro.cpp", r"^#define RETRO_LYNX_HEIGHT\s+(\d+)$"),
            Stated(160 / 102, (
                ("libretro/libretro.cpp", r"^\s*info->geometry\.aspect_ratio = \(float\)lynx_width / \(float\)lynx_height;"),
                ("libretro/libretro.cpp", r"^#define RETRO_LYNX_WIDTH\s+160$"),
                ("libretro/libretro.cpp", r"^#define RETRO_LYNX_HEIGHT\s+102$"),
                _default("libretro/libretro_core_options.h", "handy_rot", "Auto"),
            )),
        )},
    ),
    "mame2003_plus": Spec(
        "https://github.com/libretro/mame2003-plus-libretro.git", "master", "src/mame2003/mame2003.c",
        native={"arcade_mame2003plus": PerGame((("src/mame2003/video.c", r"^\s*vis_width = visible_area\.max_x - visible_area\.min_x \+ 1;"),))},
    ),
    "mednafen_ngp": Spec(
        "https://github.com/libretro/beetle-ngp-libretro.git", "master", "libretro.c",
        native={"snk_neo_geo_pocket": _NEO_GEO_POCKET, "snk_neo_geo_pocket_color": _NEO_GEO_POCKET},
    ),
    "mednafen_pce_fast": Spec(
        "https://github.com/libretro/beetle-pce-fast-libretro.git", "master", "libretro.c",
        native={"nec_turbografx_16": _PC_ENGINE, "nec_turbografx_cd": _PC_ENGINE},
    ),
    "mednafen_supergrafx": Spec(
        "https://github.com/libretro/beetle-supergrafx-libretro.git", "master", "libretro.cpp",
        native={"nec_supergrafx": Frame(  # the 352-wide mode, which Daimakaimura's 320 columns take; the others are 1.219
            Stated(352, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _default(_PCE_OPTIONS, "sgx_hoverscan", "352"), _SUPERGRAFX_OUT)),
            _SUPERGRAFX_HEIGHT,
            Stated(352 * (6 / 7) / 240, _SUPERGRAFX_ASPECT),
        )},
    ),
    "mednafen_vb": Spec(
        "https://github.com/libretro/beetle-vb-libretro.git", "master", "libretro.cpp",
        native={"nintendo_virtual_boy": Frame(  # both eyes in one picture, in two colours; the other 3D modes draw other sizes
            Stated(384, _VIRTUAL_BOY_OUT),
            Stated(224, _VIRTUAL_BOY_OUT),
            Stated(384 / 224, (("libretro.cpp", r"^\s*info\.geometry\.aspect_ratio = \(float\) width / \(float\) height;"), *_VIRTUAL_BOY_OUT)),
        )},
    ),
    "mesen": Spec(
        "https://github.com/libretro/Mesen.git", "master", "Libretro/libretro.cpp",
        native={"nintendo_famicom_disk_system": _MESEN, "nintendo_nes": _MESEN},
    ),
    "mesen-s": Spec(
        "https://github.com/libretro/Mesen-S.git", "master", _MESEN_S,
        native={"nintendo_super_game_boy": _MESEN_S_SUPER_GAME_BOY},
    ),
    "mgba": Spec(
        "https://github.com/libretro/mgba.git", "master", _MGBA,
        macro=("CMakeLists.txt", r"^project\((\w+)"),  # projectName is CMake's PROJECT_NAME
        native={"nintendo_game_boy_advance": Frame(
            Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = (\d+),"),
            Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = (\d+),"),
            Stated(240 / 160, (_MGBA_ASPECT, (_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = 240,"), (_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = 160,"))),
        )},
    ),
    "mupen64plus_next": Spec(
        "https://github.com/libretro/mupen64plus-libretro-nx.git", "develop", "libretro/libretro.c",
        native={"nintendo_64": Frame(  # the size the core renders at, an option, not the console's 240 lines
            Read(*_default(_N64_OPTIONS, "-43screensize", r"(\d+)x\d+")),
            Read(*_default(_N64_OPTIONS, "-43screensize", r"\d+x(\d+)")),
            Stated(4 / 3, (
                ("libretro/libretro.c", r'^\s*retro_screen_aspect = 4\.0 / 3\.0;\s*screen_size_key = CORE_NAME "-43screensize";'),
                ("libretro/libretro.c", r"^\s*video_cb\(RETRO_HW_FRAME_BUFFER_VALID, retro_screen_width, retro_screen_height, 0\);"),
                _default(_N64_OPTIONS, "-aspect", "4:3"),
                _default(_N64_OPTIONS, "-rdp-plugin", "gliden64"),  # ParaLLEl-RDP sizes its own frames
            )),
        )},
    ),
    "neocd": Spec(
        "https://github.com/libretro/neocd_libretro.git", "master", "src/libretro.cpp",
        native={"snk_neo_geo_cd": Frame(
            Stated(320 - 2 * 8, (*_NEOCD_WIDTH, ("src/libretro.cpp", r"^\s*Video::FRAMEBUFFER_WIDTH - \(globals\.overscanH \* 2\),"))),
            Read("src/video.h", r"FRAMEBUFFER_HEIGHT = (\d+);"),
            Stated((320 - 2 * 8) / 224, (  # square pixels, the aspect option's default
                ("src/libretro.cpp", r"^\s*const auto effectiveWidth = Video::FRAMEBUFFER_WIDTH - \(globals\.overscanH \* 2\);"),
                ("src/libretro.cpp", r"^\s*info->geometry\.aspect_ratio = effectiveWidth / static_cast<float>\(Video::FRAMEBUFFER_HEIGHT\);"),
                (_NEOCD_OPTIONS, r"CATEGORY_VIDEO, VALUE_1_1_PAR, VALUES_ASPECT_RATIO\);"),
                *_NEOCD_WIDTH, ("src/video.h", r"FRAMEBUFFER_HEIGHT = 224;"),
            )),
        )},
    ),
    "picodrive": Spec(
        "https://github.com/libretro/picodrive.git", "master", _PICO,
        native={"sega_32x": _PICO_16_BIT},
    ),
    "pokemini": Spec(
        "https://github.com/libretro/PokeMini.git", "master", _POKEMINI,
        native={"nintendo_pokemon_mini": Frame(  # four times the console's 96x64
            Stated(96 * 4, ((_POKEMINI, r"^\s*video_width = PM_SCEEN_WIDTH \* video_scale;"), _POKEMINI_WIDTH, *_POKEMINI_OUT)),
            Stated(64 * 4, ((_POKEMINI, r"^\s*video_height = PM_SCEEN_HEIGHT \* video_scale;"), _POKEMINI_HEIGHT, *_POKEMINI_OUT)),
            Stated(96 / 64, ((_POKEMINI, r"^\s*info->geometry\.aspect_ratio = \(float\)video_width / \(float\)video_height;"), _POKEMINI_WIDTH, _POKEMINI_HEIGHT)),
        )},
    ),
    "prosystem": Spec(
        "https://github.com/libretro/prosystem-libretro.git", "master", _PROSYSTEM,
        native={"atari_7800": Frame(  # an NTSC game; a PAL one is 272 high
            Stated(319 - 0 + 1, ((_PROSYSTEM, r"^\s*videoWidth  = Rect_GetLength\(&maria_visibleArea\);"), *_PROSYSTEM_OUT)),
            Stated(248 - 26 + 1, ((_PROSYSTEM, r"^\s*videoHeight = Rect_GetHeight\(&maria_visibleArea\);"), *_PROSYSTEM_OUT)),
            Read(_PROSYSTEM, r"^\s*info->geometry\.aspect_ratio = ([\d.]+) / ([\d.]+);"),
        )},
    ),
    "snes9x": Spec(
        "https://github.com/libretro/snes9x.git", "master", _SNES9X,
        native={"nintendo_snes": Frame(  # a game in a hi-res mode draws 512 wide, and 448 high where it interlaces, at the same aspect
            Stated(256, (("snes9x.h", r"^#define SNES_WIDTH\s+256$"), ("gfx.cpp", r"^\s*IPPU\.RenderedScreenWidth = SNES_WIDTH \* width_factor;"), *_SNES9X_OUT, _default(_SNES9X_OPTIONS, "snes9x_blargg", "disabled"))),
            Stated(224, (
                ("snes9x.h", r"^#define SNES_HEIGHT\s+224$"), ("ppu.cpp", r"^\s*PPU\.ScreenHeight = SNES_HEIGHT;"), ("gfx.cpp", r"^\s*IPPU\.RenderedScreenHeight = PPU\.ScreenHeight;"),
                *_SNES9X_OUT, _default(_SNES9X_OPTIONS, "snes9x_overscan", "enabled"),
            )),
            Stated(4 / 3, ((_SNES9X, r"^#define SNES_4_3 4\.0f / 3\.0f$"), _default(_SNES9X_OPTIONS, "snes9x_aspect", "4:3"))),
        )},
    ),
    "stella": Spec(
        "https://github.com/stella-emu/stella.git", "master", _STELLA,
        macro=(_STELLA_HEADER, r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"'),  # stella.getCoreName()
        native={"atari_2600": Frame(  # an NTSC game. The frame is 160 wide; the base width the core reports is 320
            Stated(160, (
                ("src/emucore/tia/TIAConstants.hxx", r"^\s*H_PIXEL = 160,"),
                ("src/emucore/tia/TIA.hxx", r"width\(\) const \{ return TIAConstants::H_PIXEL; \}"),
                (_STELLA_HEADER, r"return getVideoZoom\(\) == 1 \? myOSystem->console\(\)\.tia\(\)\.width\(\) : getVideoWidthMax\(\);"),
                (_STELLA, r"^\s*stella\.getVideoWidth\(\) - crop_left,"),
                _default(_STELLA, "stella_filter", "disabled"),  # with a TV effect on, the frame is another width
                _STELLA_ACROSS,
            )),
            Stated(228, ((_STELLA, r"^\s*stella\.getVideoHeight\(\) - crop_top \* 2,"), *_STELLA_LINES)),
            Stated((6.1363635 / 3.579545454) / 2 * (160 * 2) / 228, (
                (_STELLA, r"\(float\)\(160 - crop_width\) \* 2 / \(float\)\(stella\.getVideoHeight\(\) - \(crop_top \* 2\)\);"),
                ("src/os/libretro/StellaLIBRETRO.cxx", r"^\s*par = \(6\.1363635F / 3\.579545454F\) / 2\.0;"),
                _default(_STELLA, "stella_ntsc_aspect", "par"),
                _STELLA_ACROSS, *_STELLA_LINES,
            )),
        )},
    ),
    "vice_x64sc": Spec(
        "https://github.com/libretro/vice-libretro.git", "master", _VICE,
        # "VICE " CORE_NAME: the Makefile passes -DCORE_NAME=\"$(EMUTYPE)\", and the Android recipe EMUTYPE=x64sc
        defines={"CORE_NAME": "x64sc"},
        native={"commodore_64": Frame(  # a PAL C64, the default model, with its normal borders; an NTSC one is 247 high
            Stated(320 + 2 * 32, (
                (_VICE_CANVAS, r"MIN\(canvas->draw_buffer->canvas_width,\s*geometry->screen_size\.width - viewport->first_x\)"),
                (_VICE_TIMING, r"^#define VICII_SCREEN_PAL_NORMAL_LEFTBORDERWIDTH\s+0x20$"),
                (_VICE_TIMING, r"^#define VICII_SCREEN_PAL_NORMAL_RIGHTBORDERWIDTH\s+0x20$"),
                *_VICE_OUT,
            )),
            Stated(287 - 16 + 1, (
                (_VICE_CANVAS, r"MIN\(canvas->draw_buffer->canvas_height,\s*viewport->last_line - viewport->first_line \+ 1\)"),
                (_VICE_TIMING, r"^#define VICII_PAL_NORMAL_FIRST_DISPLAYED_LINE\s+0x10\b"),
                (_VICE_TIMING, r"^#define VICII_PAL_NORMAL_LAST_DISPLAYED_LINE\s+0x11f\b"),
                *_VICE_OUT,
            )),
            Stated(384 / 272 * 0.93650794, (
                (_VICE, r"^\s*ar = \(\(float\)width / \(float\)height\) \* par;\n#elif defined\(__XVIC__\)$"),  # x64sc's branch
                (_VICE, r"case RETRO_REGION_PAL:\s*par = 0\.93650794f;"),
                _default(_VICE, "vice_aspect_ratio", "auto"), _VICE_MODEL,
            )),
        )},
    ),
    "virtualjaguar": Spec(
        "https://github.com/libretro/virtualjaguar-libretro.git", "master", _JAGUAR,
        native={"atari_jaguar": Frame(  # the exception to PerGame: each game sets its own size, and this is what the core starts at
            Stated(320, ((_JAGUAR, r"^\s*game_width\s+= 320 \* shadowHiresN;"), _JAGUAR_SCALE)),
            Stated(240, ((_JAGUAR, r"^\s*game_height\s+= 240 \* shadowHiresN;"), _JAGUAR_SCALE)),
            Stated(4 / 3, (
                (_JAGUAR, r"info->geometry\.aspect_ratio = widescreen_enabled \? \(16\.0 / 9\.0\)\s*: \(4\.0 / 3\.0\);"),
                _default(_JAGUAR_OPTIONS, "virtualjaguar_widescreen", "disabled"),
            )),
        )},
    ),
    "yabasanshiro": Spec(
        "https://github.com/libretro/yabause.git", "yabasanshiro", "yabause/src/libretro/libretro.c",
        native={"sega_saturn": PerGame((  # but for its 720p, 1080p and 4k options, which are one size for every game
            ("yabause/src/libretro/libretro.c", r"^\s*VIDCore->GetNativeResolution\(&game_width, &game_height, &game_interlace\);"),
            ("yabause/src/libretro/libretro.c", r'"Resolution Mode \(restart\); original\|'),
        ))},
    ),
}
```

- [ ] **Step 4: Scan every core.** It needs the network, and fetches each core's branch head and the few files its
  `Frame`s name:

Run: `mkdir -p var && uv run reap-scan cores scan > var/native-scan.txt; echo $?`
Expected: `0`. Every core has only a `New` section, one line for each of its systems, with the sizes in "How each core's
numbers are found". Compare all 33 with that table, line by line.

If a branch has moved since 2026-12-23:
- **a scanner problem** names a file and a pattern: read those lines at the head, find how the core works the number out
  now, and fix the pattern or the stated value. Say in the task's report what changed and why;
- **another size or aspect** than the table's: find the change in the core's source before accepting it, and report it;
- **a changed `library_name`**: stop and tell the user, since it renames a folder on every device.

- [ ] **Step 5: Accept them:**

```bash
for core in $(uv run python -c "from reap.scan.cores import SPECS; print(*SPECS)"); do uv run reap-scan cores accept "$core" || break; done
```

Expected: 24 lines, `<core>: accepted <branch> (<commit>): library_name "…", with the frames of N system(s)`. Then `uv
run reap-scan cores scan` says `No change.` 24 times. `git diff -- src/reap/data/cores` shows only `commit` and `native`
lines.

- [ ] **Step 6: Put the commit now stored in the docs' example,** which shows `snes9x.scan.json` as it is:

```bash
uv run python - <<'PY'
import json
from pathlib import Path

doc, stored = Path("docs/topics/scanning.md"), Path("src/reap/data/cores/snes9x.scan.json")
text, was = doc.read_text(encoding="utf-8"), "fae2fea08f74180759ef540ee94259213f503480"
assert text.count(was) == 1
doc.write_text(text.replace(was, json.loads(stored.read_text(encoding="utf-8"))["source"]["commit"]), encoding="utf-8")
PY
```

- [ ] **Step 7: Run the suite on both Pythons.** Expected: all pass.

- [ ] **Step 8: Commit** the `Spec`s, the facts and the example together: `git commit -m "The 24 cores' frames: how each number is found, and the facts read"`

### Task 5: The 14 other pairs

A config may run a system on another of reap's cores, so each core gets a frame for every system ES-DE has a command for
it to run.

**Files:**
- Modify: `src/reap/scan/corespecs.py`
- Modify: `src/reap/data/cores/bluemsx.scan.json`, `fbneo.scan.json`, `mednafen_supergrafx.scan.json`,
  `mesen-s.scan.json`, `mgba.scan.json`, `picodrive.scan.json` (by `accept`)
- Test: `tests/test_scan_cores.py`

**Interfaces:**
- Consumes: Task 4's `Spec`s; ES-DE's stored scan and the folder table, through `Apps`.
- Produces: `native` for 14 more pairs in the stored facts. Nothing new to call.

- [ ] **Step 1: Write the failing test**

`tests/test_scan_cores.py`:

```diff
diff --git a/tests/test_scan_cores.py b/tests/test_scan_cores.py
index 6fdb5e5..892af7d 100644
--- a/tests/test_scan_cores.py
+++ b/tests/test_scan_cores.py
@@ -3,7 +3,7 @@ import re
 import pytest
 import yaml
 
-from reap.appdata import CoreSource, Native, StoredCore, data_dir
+from reap.appdata import Apps, CoreSource, Native, StoredCore, data_dir
 from reap.errors import ScanError
 from reap.scan.apps.native import Frame, PerGame, Read, Reading
 from reap.scan.cores import SPECS, Spec, compare, library_name, newest
@@ -164,12 +164,17 @@ def test_every_spec_names_a_github_or_gitlab_repository_and_a_branch():
             assert spec.macro[0] and re.compile(spec.macro[1]).groups == 1, core
 
 
-def test_every_core_has_a_frame_for_each_system_it_runs_and_its_patterns_have_the_groups_a_number_needs():
-    systems = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8"))["systems"]
-    runs = {core: {system for system, entry in systems.items() if entry.get("core") == core} for core in SPECS}
-    assert sum(map(len, runs.values())) == 33
+def test_every_core_has_a_frame_for_each_system_it_may_run_and_its_patterns_have_the_groups_a_number_needs():
+    defaults, apps = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8")), Apps()
+    builds = {build["id"]: core for core, entry in defaults["cores"].items() for build in entry["builds"]}
+    listed, folders = apps.stored("esde").facts.systems, apps.folders()
+    runs = {core: set() for core in SPECS}
+    for system, entry in defaults["systems"].items():
+        for core in {entry.get("core"), *(builds.get(command.core) for command in listed[folders[system]].commands)} - {None}:
+            runs[core].add(system)
+    assert "nintendo_game_boy" in runs["gambatte"] & runs["mgba"]  # by default, and by one of ES-DE's commands
     for core, spec in SPECS.items():
-        assert runs[core] <= set(spec.native) <= set(systems), core
+        assert runs[core] <= set(spec.native) <= set(defaults["systems"]), core
         for system, frame in spec.native.items():
             pins = list(frame.rests_on) if isinstance(frame, PerGame) else []
             for name in ("width", "height", "aspect") if isinstance(frame, Frame) else ():
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/test_scan_cores.py`
Expected: 1 failed, `test_every_core_has_a_frame_for_each_system_it_may_run_…`, naming `bluemsx`.

- [ ] **Step 3: Add the frames**

`src/reap/scan/corespecs.py`:

```diff
diff --git a/src/reap/scan/corespecs.py b/src/reap/scan/corespecs.py
index 2ef0396..ba456c8 100644
--- a/src/reap/scan/corespecs.py
+++ b/src/reap/scan/corespecs.py
@@ -137,6 +137,11 @@ _SUPERGRAFX_ASPECT = (
     ("libretro.cpp", r"^\s*return \(float\)width \* par / \(float\)height;"),
     _default(_PCE_OPTIONS, "sgx_aspect_ratio", "auto"),
 )
+_SUPERGRAFX_PC_ENGINE = Frame(  # the 256-wide mode, as in the PC Engine's own core; the 352-wide one is 1.257
+    Stated(256, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _SUPERGRAFX_OUT)),
+    _SUPERGRAFX_HEIGHT,
+    Stated(256 * (8 / 7) / 240, _SUPERGRAFX_ASPECT),
+)
 
 _VIRTUAL_BOY_OUT = (  # vb_vr is on by default, and draws both eyes side by side only where RetroArch shows them on a headset
     ("mednafen/vb/vip.c", r"default:\s*espec->DisplayRect\.w = 384;\s*espec->DisplayRect\.h = 224;"),
@@ -184,8 +189,9 @@ _MESEN_S_SNES = Frame(  # a game in a hi-res mode draws twice both, at the same
     Stated(239, (("Core/Ppu.cpp", r"^\s*uint16_t height = _useHighResOutput \? 478 : 239;"), *_MESEN_S_OUT, *_MESEN_S_OVERSCAN)),
     Stated(256 * (8 / 7) / 239, (*_MESEN_S_ASPECT, *_MESEN_S_OVERSCAN)),
 )
+_MESEN_S_MODEL = (_MESEN_S, r'\{ MesenGbModel, "Game Boy Model; Auto\|')
 _MESEN_S_AS_SUPER_GAME_BOY = (  # what makes a game without colour a Super Game Boy one
-    (_MESEN_S, r'\{ MesenGbModel, "Game Boy Model; Auto\|'),
+    _MESEN_S_MODEL,
     ("Core/Gameboy.cpp", r"model = GameboyModel::GameboyColor;\s*\} else \{\s*model = GameboyModel::SuperGameboy;"),
 )
 _MESEN_S_SUPER_GAME_BOY = Frame(  # with the Super Game Boy's BIOS in place; without it, a Game Boy's 160x144
@@ -193,10 +199,32 @@ _MESEN_S_SUPER_GAME_BOY = Frame(  # with the Super Game Boy's BIOS in place; wit
     Stated(239, (*_MESEN_S_SNES.height.rests_on, *_MESEN_S_AS_SUPER_GAME_BOY)),
     Stated(256 * (8 / 7) / 239, (*_MESEN_S_SNES.aspect.rests_on, *_MESEN_S_AS_SUPER_GAME_BOY)),
 )
+_MESEN_S_RIGHT, _MESEN_S_BOTTOM = ("Core/EmuSettings.cpp", r"^\s*overscan\.Right = 256 - 160;"), ("Core/EmuSettings.cpp", r"^\s*overscan\.Bottom = 239 - 144;")
+_MESEN_S_CUT = (  # a Game Boy's picture, drawn at the corner of a 256x239 one and cut out of it
+    ("Core/GbPpu.cpp", r"UpdateFrameSync\(_currentBuffer, 256, 239, _state\.FrameCount, false\);"),
+    ("Core/BaseVideoFilter.cpp", r"^\s*frameInfo\.Width -= overscan\.Left \* overscanMultiplier \+ overscan\.Right \* overscanMultiplier;\s*frameInfo\.Height -= overscan\.Top \* overscanMultiplier \+ overscan\.Bottom \* overscanMultiplier;"),
+    *_MESEN_S_OUT, _MESEN_S_MODEL,
+)
+_MESEN_S_GAME_BOY = Frame(  # where the Super Game Boy's BIOS is there, a game without colour gets that system's frame
+    Stated(256 - 96, (_MESEN_S_RIGHT, *_MESEN_S_CUT)),
+    Stated(239 - 95, (_MESEN_S_BOTTOM, *_MESEN_S_CUT)),
+    Stated(160 * (8 / 7) / 144, (*_MESEN_S_ASPECT, _MESEN_S_RIGHT, _MESEN_S_BOTTOM, _MESEN_S_MODEL)),
+)
 
 _MGBA = "src/platform/libretro/libretro.c"
+_MGBA_OPTIONS = "src/platform/libretro/libretro_core_options.h"
 _MGBA_ASPECT = (_MGBA, r"^\s*info->geometry\.aspect_ratio = width / \(double\) height;")
 _GBA_VIDEO = "include/mgba/gba/interface.h"
+_GB_VIDEO = "include/mgba/internal/gb/video.h"
+_MGBA_MODEL = _default(_MGBA_OPTIONS, "mgba_gb_model", "Autodetect")
+_MGBA_GAME_BOY = Frame(  # a game with Super Game Boy features gets a border, so that system's frame
+    Read(_GB_VIDEO, r"^\s*GB_VIDEO_HORIZONTAL_PIXELS = (\d+),"),
+    Read(_GB_VIDEO, r"^\s*GB_VIDEO_VERTICAL_PIXELS = (\d+),"),
+    Stated(160 / 144, (
+        _MGBA_ASPECT, (_GB_VIDEO, r"^\s*GB_VIDEO_HORIZONTAL_PIXELS = 160,"), (_GB_VIDEO, r"^\s*GB_VIDEO_VERTICAL_PIXELS = 144,"), _MGBA_MODEL,
+        ("src/gb/core.c", r"if \(gb && \(!\(gb->model & GB_MODEL_SGB\) \|\| !gb->video\.sgbBorders\)\) \{\s*\*width = GB_VIDEO_HORIZONTAL_PIXELS;"),
+    )),
+)
 
 _N64_OPTIONS = "libretro/libretro_core_options.h"
 
@@ -211,11 +239,12 @@ _PICO_ASPECT = (  # square pixels, the aspect option's default
     (_PICO, r"^static const float VOUT_PAR = 0\.0;"),
     _default(_PICO_OPTIONS, "picodrive_aspect", "PAR"),
 )
-_PICO_16_BIT = Frame(
+_PICO_16_BIT = Frame(  # a Genesis or Sega CD game in the 256-wide mode is 1.143; a 32X one is always 320 wide
     Read("pico/draw.c", r"^\s*int loffs = \d+, lines = \d+, coffs = \d+, columns = (\d+);"),
     Read("pico/draw.c", r"^\s*int loffs = \d+, lines = (\d+), coffs = \d+, columns = \d+;"),
     Stated(320 / 224, (*_PICO_ASPECT, ("pico/draw.c", r"^\s*int loffs = 8, lines = 224, coffs = 0, columns = 320;"))),
 )
+_PICO_8_BIT = _default(_PICO_OPTIONS, "picodrive_smstype", "Auto")  # with it set, one console's frame for both's games
 
 _POKEMINI = "libretro/libretro.c"
 _POKEMINI_OUT = (
@@ -273,7 +302,7 @@ SPECS: dict[str, Spec] = {
     ),
     "bluemsx": Spec(
         "https://github.com/libretro/blueMSX-libretro.git", "master", "libretro.c",
-        native={"cbs_colecovision": Frame(
+        native=dict.fromkeys(("cbs_colecovision", "sega_sg_1000"), Frame(
             Stated(272, (("libretro.c", r"^\s*image_buffer_base_width\s+=\s+272;"), *_BLUEMSX_OUT)),
             Stated(240, (("Src/VideoChips/VDP.c", r"^\s*frameBufferSetLineCount\(frameBuffer, 240\);"), *_BLUEMSX_OUT)),
             Stated(272 / 240, (  # it reports 0, for which RetroArch takes the width it reports over the height
@@ -281,14 +310,14 @@ SPECS: dict[str, Spec] = {
                 ("libretro.c", r"^\s*width  = use_overscan \? 272 : \(272 - 16\);\s*height = use_overscan \? 240 : "),
                 *_BLUEMSX_OUT[1:],
             )),
-        )},
+        )),
     ),
     "fbneo": Spec(
         "https://github.com/libretro/FBNeo.git", "master", "src/burner/libretro/libretro.cpp",
         # libretro.cpp redefines APP_TITLE for a subset build; title.h's #ifdef FBNEO_DEBUG branch is the [DEBUG] one
         macro=("src/burner/title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"'),
         native=dict.fromkeys(
-            ("arcade_finalburnneo", "snk_neo_geo"),
+            ("arcade_finalburnneo", "arcade_mame2003plus", "snk_neo_geo"),
             PerGame((("src/burner/libretro/libretro.cpp", r"^\s*BurnDrvGetFullSize\(&nGameWidth, &nGameHeight\);"),)),
         ),
     ),
@@ -330,11 +359,14 @@ SPECS: dict[str, Spec] = {
     ),
     "mednafen_supergrafx": Spec(
         "https://github.com/libretro/beetle-supergrafx-libretro.git", "master", "libretro.cpp",
-        native={"nec_supergrafx": Frame(  # the 352-wide mode, which Daimakaimura's 320 columns take; the others are 1.219
-            Stated(352, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _default(_PCE_OPTIONS, "sgx_hoverscan", "352"), _SUPERGRAFX_OUT)),
-            _SUPERGRAFX_HEIGHT,
-            Stated(352 * (6 / 7) / 240, _SUPERGRAFX_ASPECT),
-        )},
+        native={
+            "nec_supergrafx": Frame(  # the 352-wide mode, which Daimakaimura's 320 columns take; the others are 1.219
+                Stated(352, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _default(_PCE_OPTIONS, "sgx_hoverscan", "352"), _SUPERGRAFX_OUT)),
+                _SUPERGRAFX_HEIGHT,
+                Stated(352 * (6 / 7) / 240, _SUPERGRAFX_ASPECT),
+            ),
+            "nec_turbografx_16": _SUPERGRAFX_PC_ENGINE, "nec_turbografx_cd": _SUPERGRAFX_PC_ENGINE,
+        },
     ),
     "mednafen_vb": Spec(
         "https://github.com/libretro/beetle-vb-libretro.git", "master", "libretro.cpp",
@@ -350,16 +382,31 @@ SPECS: dict[str, Spec] = {
     ),
     "mesen-s": Spec(
         "https://github.com/libretro/Mesen-S.git", "master", _MESEN_S,
-        native={"nintendo_super_game_boy": _MESEN_S_SUPER_GAME_BOY},
+        native={
+            "nintendo_game_boy": _MESEN_S_GAME_BOY, "nintendo_game_boy_color": _MESEN_S_GAME_BOY, "nintendo_snes": _MESEN_S_SNES,
+            "nintendo_super_game_boy": _MESEN_S_SUPER_GAME_BOY,
+        },
     ),
     "mgba": Spec(
         "https://github.com/libretro/mgba.git", "master", _MGBA,
         macro=("CMakeLists.txt", r"^project\((\w+)"),  # projectName is CMake's PROJECT_NAME
-        native={"nintendo_game_boy_advance": Frame(
-            Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = (\d+),"),
-            Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = (\d+),"),
-            Stated(240 / 160, (_MGBA_ASPECT, (_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = 240,"), (_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = 160,"))),
-        )},
+        native={
+            "nintendo_game_boy": _MGBA_GAME_BOY, "nintendo_game_boy_color": _MGBA_GAME_BOY,
+            "nintendo_game_boy_advance": Frame(
+                Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = (\d+),"),
+                Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = (\d+),"),
+                Stated(240 / 160, (_MGBA_ASPECT, (_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = 240,"), (_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = 160,"))),
+            ),
+            "nintendo_super_game_boy": Frame(  # with its border, an option that's on by default
+                Read(_GB_VIDEO, r"^\s*SGB_VIDEO_HORIZONTAL_PIXELS = (\d+),"),
+                Read(_GB_VIDEO, r"^\s*SGB_VIDEO_VERTICAL_PIXELS = (\d+),"),
+                Stated(256 / 224, (
+                    _MGBA_ASPECT, (_GB_VIDEO, r"^\s*SGB_VIDEO_HORIZONTAL_PIXELS = 256,"), (_GB_VIDEO, r"^\s*SGB_VIDEO_VERTICAL_PIXELS = 224,"), _MGBA_MODEL,
+                    _default(_MGBA_OPTIONS, "mgba_sgb_borders", "ON"),
+                    ("src/gb/gb.c", r"cart->sgb == 0x03 && cart->oldLicensee == 0x33\) \{\s*gb->model = GB_MODEL_SGB;"),
+                )),
+            ),
+        },
     ),
     "mupen64plus_next": Spec(
         "https://github.com/libretro/mupen64plus-libretro-nx.git", "develop", "libretro/libretro.c",
@@ -389,7 +436,19 @@ SPECS: dict[str, Spec] = {
     ),
     "picodrive": Spec(
         "https://github.com/libretro/picodrive.git", "master", _PICO,
-        native={"sega_32x": _PICO_16_BIT},
+        native={
+            "sega_32x": _PICO_16_BIT, "sega_cd": _PICO_16_BIT, "sega_genesis": _PICO_16_BIT,
+            "sega_game_gear": Frame(  # a cartridge in the console's Master System mode is 256x192, so 1.333
+                Read("pico/mode4.c", r"^\s*loffs = 48;\s*lines = \d+;\s*columns = (\d+);"),
+                Read("pico/mode4.c", r"^\s*loffs = 48;\s*lines = (\d+);\s*columns = \d+;"),
+                Stated(160 / 144, (*_PICO_ASPECT, _PICO_8_BIT, ("pico/mode4.c", r"^\s*lines = 144;\s*columns = 160;"), (_PICO, r"\|POPT_EN_GG_LCD$"))),
+            ),
+            "sega_master_system": Frame(  # a game that blanks its left column is 248 wide, so 1.292; one in the 224-line mode is 256x224, so 1.143
+                Read("pico/mode4.c", r"^\s*int lines = \d+, columns = (\d+), loffs, coffs;"),
+                Read("pico/mode4.c", r"^\s*int lines = (\d+), columns = \d+, loffs, coffs;"),
+                Stated(256 / 192, (*_PICO_ASPECT, _PICO_8_BIT, ("pico/mode4.c", r"^\s*int lines = 192, columns = 256, loffs, coffs;"))),
+            ),
+        },
     ),
     "pokemini": Spec(
         "https://github.com/libretro/PokeMini.git", "master", _POKEMINI,
```

- [ ] **Step 4: Scan the six cores, then accept them:**

```bash
uv run reap-scan cores scan bluemsx fbneo mednafen_supergrafx mesen-s mgba picodrive
```

Expected: exit 0, and a `New` line for each of the 14, with the sizes in the table above. The rules in Task 4, Step 4 hold
for a branch that has moved. Then:

```bash
for core in bluemsx fbneo mednafen_supergrafx mesen-s mgba picodrive; do uv run reap-scan cores accept "$core" || break; done
```

- [ ] **Step 5: Run the suite on both Pythons.** Expected: all pass.

- [ ] **Step 6: Commit** the frames and the facts together: `git commit -m "The cores' frames for the 14 other systems ES-DE can run them on"`

### Task 6: PPSSPP's, Dolphin's and Flycast's 1x sizes

**Files:**
- Modify: `src/reap/scan/apps/ppsspp.py`, `src/reap/scan/apps/dolphin.py`, `src/reap/scan/apps/flycast.py`
- Modify: `src/reap/data/apps/ppsspp.scan.json`, `dolphin.scan.json`, `flycast.scan.json`
- Test: `tests/test_scan_ppsspp.py`, `tests/test_scan_dolphin.py`, `tests/test_scan_flycast.py`,
  `tests/flycast_tree.py`, `tests/test_builtin_data.py`

**Interfaces:**
- Consumes: Task 2's `Frame`, `Read`, `read_natives`; Task 1's `Facts.native`; Task 3's report.
- Produces: `native` in three stored scans, which plan 4 reads through `Apps.stored(app).facts.native`. The constant in
  each scanner is `FRAME` (Flycast's `NATIVE` is a folder).

- [ ] **Step 1: Write the failing tests**

`tests/test_scan_ppsspp.py`:

```diff
diff --git a/tests/test_scan_ppsspp.py b/tests/test_scan_ppsspp.py
index b3bcc1f..80e1e4d 100644
--- a/tests/test_scan_ppsspp.py
+++ b/tests/test_scan_ppsspp.py
@@ -2,7 +2,7 @@ import re
 
 import pytest
 
-from reap.appdata import Alternative, Build, Input, Key, ListRule, Mover, Place, key_item, place_item
+from reap.appdata import Alternative, Build, Input, Key, ListRule, Mover, Native, Place, key_item, place_item
 from reap.errors import ScanError
 from reap.scan.apps import SCANNERS, ppsspp
 from reap.scan.tree import DictTree
@@ -881,6 +881,20 @@ enum class AnalogGestureStick : int {
 """
 
 
+PRESENTATION_CPP = """	CalculateDisplayOutputRect(config, &rc_, 480.0f, 272.0f, frame, uvRotation, output.orientation);
+	if (IsVREnabled()) {
+		*width = 480 * zoom;
+		*height = 480 * zoom;
+	} else {
+		*width = 480 * zoom;
+		*height = 272 * zoom;
+	}
+
+	*scaleFactor = zoom;
+"""
+FILES |= {ppsspp.PRESENTATION: PRESENTATION_CPP}
+
+
 def edited(text, edits):
     for old, new in edits:
         assert old in text, old
@@ -1379,6 +1393,14 @@ def test_a_missing_version_heading_is_a_scanner_problem():
         ppsspp.scan(read)
 
 
+def test_the_1x_size_is_the_psp_s_screen():
+    scan = ppsspp.scan(tree())
+    assert scan.facts.native == Native((480, 272), 1.765)
+    assert scan.where["native"] == f"{ppsspp.PRESENTATION}:6, {ppsspp.PRESENTATION}:7, {ppsspp.PRESENTATION}:1"
+    with pytest.raises(ScanError, match=r"PresentationCommon\.cpp: .*, which gives native width, matches nothing"):
+        ppsspp.scan(edit(ppsspp.PRESENTATION, "480 * zoom;\n\t\t*height = 272 * zoom", "PSP_WIDTH * zoom;\n\t\t*height = 272 * zoom"))
+
+
 def test_a_missing_file_is_a_scanner_problem():
     with pytest.raises(ScanError, match="KeyMap.cpp isn't in the source"):
         ppsspp.scan(tree(**{ppsspp.KEYMAP: None}))
@@ -1396,7 +1418,7 @@ def test_no_keys_is_a_scanner_problem():
 
 def test_where_covers_every_fact():
     scan = ppsspp.scan(tree())
-    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
+    expected = {"build", "version", "input", "native"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
     assert set(scan.where) == expected
     assert len(scan.facts.keys) == 70
     assert scan.where[key_item(INI, ("General", "FirstRun"))] == f"{ppsspp.CONFIG}:31"
```

`tests/test_scan_dolphin.py`:

```diff
diff --git a/tests/test_scan_dolphin.py b/tests/test_scan_dolphin.py
index 6bd8da2..81aa2ec 100644
--- a/tests/test_scan_dolphin.py
+++ b/tests/test_scan_dolphin.py
@@ -1,6 +1,6 @@
 import pytest
 
-from reap.appdata import Alternative, BiosFile, Build, Input, Key, ListRule, Mover, Place, key_item, place_item
+from reap.appdata import Alternative, BiosFile, Build, Input, Key, ListRule, Mover, Native, Place, key_item, place_item
 from reap.errors import ScanError
 from reap.scan.apps import SCANNERS, dolphin
 from reap.scan.tree import DictTree
@@ -486,6 +486,8 @@ FILES = {
     dolphin.MEMMAP: "constexpr u32 MEM1_SIZE_RETAIL = 0x01800000U;\n",
     dolphin.MAIN_SETTINGS_H: "enum class ShowCursor\n{\n  Never\n};\nconst char* GetDirectoryForRegion(DiscIO::Region region,\n"
     "                                  RegionDirectoryStyle style = RegionDirectoryStyle::Legacy);\n",
+    dolphin.VIDEO_COMMON_H: "constexpr u32 EFB_WIDTH = 640u;\nconstexpr u32 EFB_HEIGHT = 528u;\nconstexpr u32 MAX_XFB_WIDTH = 720u;\n",
+    dolphin.VIDEO_INTERFACE: "      !running_fifo_log)\n    return ratio * (4.0f / 3.0f);  // Scale to 4:3\n  else\n    return (4.0f / 3.0f);\n",
     dolphin.BUTTONS: "Buttons::Buttons(const std::string& name_) : ControlGroup(name_, GroupType::Buttons)\n{\n}\n",
     f"{dolphin.CORE}VideoCommon/VideoConfig.h": VIDEO_CONFIG_H,
     f"{dolphin.CORE}Core/PowerPC/PowerPC.h": "enum class CPUCore\n{\n  Interpreter = 0,\n  JITARM64 = 4,\n};\n",
@@ -904,10 +906,17 @@ def test_a_version_that_isnt_a_letter_is_a_scanner_problem():
     problem(edit(dolphin.SCM, '"2")', '"27")'), r"ScmRevGen\.cmake: DOLPHIN_VERSION_MINOR is 27, which isn't a letter")
 
 
+def test_the_1x_size_is_the_framebuffer_shown_at_4_3():
+    scan = dolphin.scan(tree())
+    assert scan.facts.native == Native((640, 528), 1.333)
+    assert scan.where["native"] == f"{dolphin.VIDEO_COMMON_H}:1, {dolphin.VIDEO_COMMON_H}:2, {dolphin.VIDEO_INTERFACE}:2"
+    problem(edit(dolphin.VIDEO_COMMON_H, "EFB_HEIGHT = 528u", "EFB_HEIGHT = EFB_LINES"), r"VideoCommon\.h: .*, which gives native height, matches nothing")
+
+
 def test_every_item_says_where_it_was_found():
     scan = dolphin.scan(tree())
     items = {key_item(key.file, key.key) for key in scan.facts.keys} | {place_item(name) for name in scan.facts.places}
-    assert set(scan.where) == items | {"build", "version", "input"}
+    assert set(scan.where) == items | {"build", "version", "input", "native"}
     assert scan.where[key_item("Dolphin.ini", ("Core", "CPUCore"))] == f"{dolphin.MAIN_SETTINGS}:7"
     assert scan.where[key_item("Dolphin.ini", ("Android", "ShowInputOverlay"))] == f"{dolphin.MODEL}BooleanSetting.kt:10"
     assert scan.where[place_item("saves_gc")] == f"{dolphin.FILE_UTIL}:6"
```

`tests/flycast_tree.py`:

```diff
diff --git a/tests/flycast_tree.py b/tests/flycast_tree.py
index 3edfcd1..aeb469e 100644
--- a/tests/flycast_tree.py
+++ b/tests/flycast_tree.py
@@ -705,6 +705,13 @@ RECEIVER = """\
 import android.content.SharedPreferences;
 """
 
+VIDEO_UI = """        	vres[i] = scalings[i] * 480;
+        	if (!config::Widescreen)
+        		resLabels[i] = std::to_string((int)(scalings[i] * 640)) + "x" + std::to_string((int)(scalings[i] * 480));
+        	else
+        		resLabels[i] = std::to_string((int)(scalings[i] * 480 * 16 / 9)) + "x" + std::to_string((int)(scalings[i] * 480));
+"""
+
 FILES = {
     flycastoptions.OPTION_CPP: OPTION_CPP,
     flycastoptions.OPTION_H: OPTION_H,
@@ -722,6 +729,8 @@ FILES = {
     flycast.NAOMI_ROMS: NAOMI_ROMS,
     flycast.NAOMI_CART: NAOMI_CART,
     flycast.SETTINGS_UI: SETTINGS_UI,
+    flycast.VIDEO_UI: VIDEO_UI,
+    flycast.TRANSFORM: "\t\telse\n\t\t{\n\t\t\taspectRatio = 4.f / 3.f;\n\t\t}\n\t}\n\treturn aspectRatio * config::ScreenStretching / 100.f;\n",
     flycast.GUI: GUI,
     flycast.GUI_H: GUI_H,
     flycast.NULLDC: NULLDC,
```

`tests/test_scan_flycast.py`:

```diff
diff --git a/tests/test_scan_flycast.py b/tests/test_scan_flycast.py
index 7e254f5..9059e9f 100644
--- a/tests/test_scan_flycast.py
+++ b/tests/test_scan_flycast.py
@@ -3,7 +3,7 @@ import re
 
 import pytest
 
-from reap.appdata import Alternative, Apps, BiosFile, Build, Input, Mover, Place, data_folder_moves, key_item, place_item
+from reap.appdata import Alternative, Apps, BiosFile, Build, Input, Mover, Native, Place, data_folder_moves, key_item, place_item
 from reap.errors import ScanError
 from reap.net import Http
 from reap.pack.fetch import PACK_API
@@ -290,7 +290,7 @@ def test_a_missing_file_is_a_scanner_problem():
 
 def test_where_covers_every_fact():
     scan = flycast.scan(tree())
-    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
+    expected = {"build", "version", "input", "native"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
     assert set(scan.where) == expected
     assert len(scan.facts.places) == 9
     assert scan.where[key_item(PAD, ("btn_menu",))] == line_of(flycast.MAPPING_CPP, '"btn_menu"')
@@ -298,9 +298,18 @@ def test_where_covers_every_fact():
     assert scan.where["input"] == line_of(flycast.ANDROID_PAD, "DC_BTN_X")  # the Dreamcast's map, not the arcade one
     assert scan.where[place_item("data")] == line_of(flycast.ACTIVITY, "getExternalFilesDir")
     assert scan.where[place_item("bios")] == line_of(flycast.OSLIB, "std::string findNaomiBios(")
-    for item, at in scan.where.items():
-        path, _colon, line = at.rpartition(":")
-        assert path in FILES and 1 <= int(line) <= len(FILES[path].splitlines()), item
+    for item, places in scan.where.items():
+        for at in places.split(", "):  # the 1x size has a line for each of its numbers
+            path, _colon, line = at.rpartition(":")
+            assert path in FILES and 1 <= int(line) <= len(FILES[path].splitlines()), item
+
+
+def test_the_1x_size_is_the_dreamcast_s_picture():
+    scan = flycast.scan(tree())
+    assert scan.facts.native == Native((640, 480), 1.333)
+    assert scan.where["native"] == f"{flycast.VIDEO_UI}:3, {flycast.VIDEO_UI}:1, {flycast.TRANSFORM}:3"
+    with pytest.raises(ScanError, match=r"settings_video\.cpp: .*, which gives native height, matches nothing"):
+        flycast.scan(edit(flycast.VIDEO_UI, "vres[i] = scalings[i] * 480;", "vres[i] = heights[i];"))
 
 
 @pytest.mark.parametrize(
```

`tests/test_builtin_data.py`:

```diff
diff --git a/tests/test_builtin_data.py b/tests/test_builtin_data.py
index 7ffa0b3..ee51cf7 100644
--- a/tests/test_builtin_data.py
+++ b/tests/test_builtin_data.py
@@ -6,6 +6,7 @@ import yaml
 
 from reap.appdata import controller_from, data_dir, dump_controller, save_controller
 from reap.config.builtin import load_builtin, system_ids
+from reap.scan.apps import SCANNERS
 from reap.scan.apps.native import PerGame
 from reap.scan.cores import SPECS
 from reap.errors import ConfigError
@@ -160,6 +161,12 @@ def test_every_core_s_facts_hold_the_frames_its_spec_reads():
     }
 
 
+def test_the_apps_whose_scanner_reads_a_1x_size():
+    apps = load_builtin().apps
+    native = {app: apps.stored(app).facts.native for app in SCANNERS}
+    assert {app for app, size in native.items() if size is not None} == {"dolphin", "flycast", "ppsspp"}
+
+
 def shipped_data(tmp_path):
     """A copy of the package's data, for a test to add a models file to."""
     data = tmp_path / "data"
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/test_scan_ppsspp.py tests/test_scan_dolphin.py tests/test_scan_flycast.py tests/test_builtin_data.py`
Expected: collection errors, such as `module 'reap.scan.apps.ppsspp' has no attribute 'PRESENTATION'`.

- [ ] **Step 3: Edit the three scanners**

`src/reap/scan/apps/ppsspp.py`:

```diff
diff --git a/src/reap/scan/apps/ppsspp.py b/src/reap/scan/apps/ppsspp.py
index 2174629..65f2d1f 100644
--- a/src/reap/scan/apps/ppsspp.py
+++ b/src/reap/scan/apps/ppsspp.py
@@ -48,6 +48,7 @@ from typing import Callable, NamedTuple
 from reap.appdata import Alternative, Build, Facts, Input, Key, ListRule, Mover, Place, Scan, key_item, place_item
 from reap.errors import ScanError
 from reap.scan.apps.cpp import compiled_lines, find, strip_comment
+from reap.scan.apps.native import Frame, Read, read_natives
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, highest_tag
 from reap.scan.tree import Tree
@@ -83,6 +84,7 @@ GAME_BROWSER = "UI/GameBrowser.cpp"
 GRADLE = "android/build.gradle.kts"
 README = "README.md"
 ENGLISH = "assets/lang/en_US.ini"
+PRESENTATION = "GPU/Common/PresentationCommon.cpp"
 INI = "ppsspp.ini"
 CONTROLS = "controls.ini"
 GAME_CONFIG = "game_config"
@@ -185,6 +187,13 @@ class _Constants(NamedTuple):
     cut: set[str]  # the enums the reader stopped inside
 
 
+FRAME = Frame(  # the PSP's screen, which InternalResolution multiplies
+    Read(PRESENTATION, r"^\s*\*width = (\d+) \* zoom;\s*\*height = \d+ \* zoom;\s*\}\s*\*scaleFactor = zoom;"),
+    Read(PRESENTATION, r"^\s*\*height = (\d+) \* zoom;\s*\}\s*\*scaleFactor = zoom;"),
+    Read(PRESENTATION, r"^\s*CalculateDisplayOutputRect\(config, &rc_, ([\d.]+)f, ([\d.]+)f, frame, uvRotation, output\.orientation\);"),
+)
+
+
 def newest(cache: GitCache) -> Release:
     """The highest vN.N or vN.N.N tag on GitHub; git-describe shapes such as v1.5.4-1041-ga16a7f0 don't fit."""
     return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)(?:\.(\d+))?")
@@ -232,7 +241,9 @@ def scan(tree: Tree) -> Scan:
     build, where["build"] = _build(read(GRADLE).splitlines())
     version, where["version"] = _version(read(README).splitlines())
     input, where["input"] = _input(read(INPUT_DEVICE).splitlines(), keymap)
-    return Scan(Facts(build, version, places, input, tuple(keys)), where)
+    native = read_natives(tree, {"native": FRAME})["native"]
+    where["native"] = native.where
+    return Scan(Facts(build, version, places, input, tuple(keys), native=native.native), where)
 
 
 # --- the build's #ifs ---------------------------------------------------------------------------------
```

`src/reap/scan/apps/dolphin.py`:

```diff
diff --git a/src/reap/scan/apps/dolphin.py b/src/reap/scan/apps/dolphin.py
index 648eb03..2efe677 100644
--- a/src/reap/scan/apps/dolphin.py
+++ b/src/reap/scan/apps/dolphin.py
@@ -31,6 +31,7 @@ from reap.appdata import Alternative, BiosFile, Build, Facts, Input, Key, ListRu
 from reap.errors import ScanError
 from reap.scan.apps import android
 from reap.scan.apps.cpp import compiled_lines, enum, method, strip_comment
+from reap.scan.apps.native import Frame, Read, read_natives
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, highest_tag
 from reap.scan.tree import Tree
@@ -127,6 +128,9 @@ CMAKE = "CMakeLists.txt"
 SCM = "CMake/ScmRevGen.cmake"
 REGIONS = "const char* GetDirectoryForRegion(DiscIO::Region region, RegionDirectoryStyle style)"
 
+VIDEO_COMMON_H = f"{CORE}VideoCommon/VideoCommon.h"
+VIDEO_INTERFACE = f"{CORE}Core/HW/VideoInterface.cpp"
+
 DOLPHIN = "Dolphin.ini"
 NO_FILE = frozenset({"SYSCONF", "Session", "GameSettingsOnly"})  # settings the config system keeps in no INI file
 SECRETS = frozenset({
@@ -273,6 +277,14 @@ class _Source(NamedTuple):
         return self.line(offset)
 
 
+FRAME = Frame(  # the console's framebuffer, which InternalResolution multiplies, at the 4:3 of a full TV picture. Each game is
+    # shown a little narrower, by the borders its video mode leaves, and one drawn for a wide TV at 16:9
+    Read(VIDEO_COMMON_H, r"^constexpr u32 EFB_WIDTH = (\d+)u;"),
+    Read(VIDEO_COMMON_H, r"^constexpr u32 EFB_HEIGHT = (\d+)u;"),
+    Read(VIDEO_INTERFACE, r"^\s*return ratio \* \(([\d.]+)f / ([\d.]+)f\);"),
+)
+
+
 def newest(cache: GitCache) -> Release:
     """The highest YYMM tag on GitHub, with the letter of a hotfix after it (2609 < 2609a < 2609b); the 5.0 tags of
     the older releases don't fit."""
@@ -314,7 +326,9 @@ def scan(tree: Tree) -> Scan:
     input_, where["input"] = _input(read)
     build, where["build"] = _build(read(GRADLE).splitlines())
     version, where["version"] = _version(read(SCM).splitlines())
-    return Scan(Facts(build, version, places, input_, tuple(keys)), where)
+    native = read_natives(tree, {"native": FRAME})["native"]
+    where["native"] = native.where
+    return Scan(Facts(build, version, places, input_, tuple(keys), native=native.native), where)
 
 
 # --- reading the source ------------------------------------------------------------------------------
```

`src/reap/scan/apps/flycast.py`:

```diff
diff --git a/src/reap/scan/apps/flycast.py b/src/reap/scan/apps/flycast.py
index 8ec8d44..9dea023 100644
--- a/src/reap/scan/apps/flycast.py
+++ b/src/reap/scan/apps/flycast.py
@@ -22,6 +22,7 @@ from reap.scan.apps import android
 from reap.scan.apps.cpp import find, strip_comment
 from reap.scan.apps.flycastoptions import FILES as OPTION_FILES
 from reap.scan.apps.flycastoptions import DEFINED, KINDS, KNOWN, OPTION_CPP, OPTION_H, STRING, Option, compiled, read_options
+from reap.scan.apps.native import Frame, Read, read_natives
 from reap.scan.gitcache import GitCache
 from reap.scan.release import Release, pack_release
 from reap.scan.tree import Tree
@@ -42,6 +43,8 @@ EMULATOR_CPP = "core/emulator.cpp"
 NAOMI_ROMS = "core/hw/naomi/naomi_roms.cpp"
 NAOMI_CART = "core/hw/naomi/naomi_cart.cpp"
 SETTINGS_UI = "core/ui/settings_general.cpp"
+VIDEO_UI = "core/ui/settings_video.cpp"
+TRANSFORM = "core/rend/transform_matrix.cpp"
 GUI = "core/ui/gui.cpp"
 GUI_H = "core/ui/gui.h"
 NULLDC = "core/nullDC.cpp"
@@ -144,6 +147,13 @@ _DEFINES_AN_OPTION = re.compile(r"\bOption(?:String|<.+>)\s+\w+\s*[({]")
 _OPTION_CLASS = re.compile(r": public (?:config::)?Option<")  # option.h has two, which its reader takes
 
 
+FRAME = Frame(  # the Dreamcast's picture, which rend.Resolution is a multiple of
+    Read(VIDEO_UI, r'^\s*resLabels\[i\] = std::to_string\(\(int\)\(scalings\[i\] \* (\d+)\)\) \+ "x"'),
+    Read(VIDEO_UI, r"^\s*vres\[i\] = scalings\[i\] \* (\d+);"),
+    Read(TRANSFORM, r"^\s*aspectRatio = ([\d.]+)f / ([\d.]+)f;\s*\}\s*\}\s*return aspectRatio \* config::ScreenStretching / 100\.f;"),
+)
+
+
 def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
     """The release the pack installs for com.flycast.emulator, at its tag's commit. The pack is cached under
     var/cache/packs beside the source caches, where `reap pack` keeps it."""
@@ -179,7 +189,9 @@ def scan(tree: Tree) -> Scan:
     where["input"] = f"{ANDROID_PAD}:{pad}"
     _native(tree, native)
     android.sweep(tree, SPEC, {ACTIVITY, APPLICATION, CONFIG_JAVA}, set(), layout=LAYOUT)
-    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys)), where)
+    native = read_natives(tree, {"native": FRAME})["native"]
+    where["native"] = native.where
+    return Scan(Facts(build, version, places, Input("by_keycode", None), tuple(keys), native=native.native), where)
 
 
 def _keys(options: dict[str, Option], ui: list[str], where: dict[str, str]) -> list[Key]:
```

- [ ] **Step 4: Put the three values in the stored scans.** They aren't accepted anew, since `accept` would take a newer
  release's changes along:

```bash
uv run python - <<'PY'
from pathlib import Path

values = {
    "ppsspp": '{"size": [480, 272], "aspect": 1.765}',
    "dolphin": '{"size": [640, 528], "aspect": 1.333}',
    "flycast": '{"size": [640, 480], "aspect": 1.333}',
}
for app, value in values.items():
    path = Path(f"src/reap/data/apps/{app}.scan.json")
    text = path.read_text(encoding="utf-8")
    assert text.count('\n  "native": null,\n') == 1, path
    path.write_text(text.replace('\n  "native": null,\n', f'\n  "native": {value},\n'), encoding="utf-8")
PY
```

- [ ] **Step 5: Prove the scanners give them.** Each scans its reviewed release and must reproduce its stored scan. Run
  the three at the same time; Dolphin's, which reads some 1,900 files, took over a minute:

```bash
for app in ppsspp dolphin flycast; do uv run reap-scan apps scan "$app" --reviewed & done; wait
```

Expected: `<app> <release>: reproduces the stored scan`, three times.

- [ ] **Step 6: Run the suite on both Pythons.** Expected: all pass (2,179 and 1 skipped, at `0148e72`).

- [ ] **Step 7: Commit:** `git commit -m "PPSSPP, Dolphin and Flycast: the 1x size, read by each scanner"`

### Task 7: Close the run

- [ ] **Step 1: Read the affected files end to end,** and check the docs from Task 1 against what was built. Correct any
  line that isn't true, in the docs.
- [ ] **Step 2: The backlog.** Trim the 2026-12-23 docs-pass line on two stale docstrings to the one left
  (`scan/apps/cpp.py`). Add, each with this run and its file:
  - under "Waits on a named plan": ARMSX2's and hakuX's `native` is `null` because nothing reads it, which plan 3
    changes; plan 4 can't tell that from "no one size" and must come after it;
  - under "Anyone, when passing": Mesen-S's `needs` in `src/reap/data/apps/retroarch.yaml` names `SGB1.sfc`, but at its
    default options the core loads `SGB2.sfc`, 512 KiB;
  - under "The user": three sizes a running game can settle or change. The SuperGrafx's width (352, or 256 as in most PC
    Engine games); the Jaguar's (320 as decided, though the core draws 352, 281, 469 or 704); Dolphin's aspect (1.333, or
    the 1.215 of a 640x480 mode);
  - anything the run left over.
- [ ] **Step 3: The run's task file:** its status, its `Updated:` stamp and its progress match what happened.
- [ ] **Step 4: Commit:** `git commit -m "Native sizes run: the record and the backlog"`
- [ ] **Step 5: Report** to the user: the 47 as stored, any that differ from this plan's table and why, and what is
  left. The merge is the user's.

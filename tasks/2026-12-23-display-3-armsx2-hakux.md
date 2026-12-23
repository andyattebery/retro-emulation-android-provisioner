# Display plan 3: ARMSX2's and hakuX's display settings

## Status: Blocked
Started: 2026-12-23 07:58 CST · Updated: 2026-12-23 08:27 CST
The report below and the design view (`plans/2026-12-23-display-3-armsx2-hakux-design.md`) are done. The plan waits on the
user's three answers. Nothing is built.

Written for plan 3 of the approved display design, `plans/2026-12-22-display-first-pieces-design.md` on branch
`claude/display-research-6a517d` (commit `c0e3bf2`, not on `main`), its sections 3, 4 and 6.

## Goal

Find, for each display setting of the two apps (resolution, aspect, filtering, renderer), its key, its label and where it
is in the app, its values, and the app's 1x size; then design how each scanner reads them. Three steps: this report, the
design view, and the plan only if the design needs no answer from the user.

## The report

Read from ARMSX2 `3.0.5` (`c1bd6b2a6f3f5d1f204aa04a06629ce9177d1fe1`) and hakuX `v1.3.0`
(`a90f01ee4629977b36a76175cbd781d383056293`), the commits their mappings were reviewed at, from shallow, blob-less clones
in the session scratchpad. Nothing was built or run, and no device was used. Counts are from throwaway scripts.
"Inferred" marks what the source doesn't state; "Android's rule" marks platform behaviour, not read here.

Paths: `A/` is `platforms/android/app/src/main/java/com/armsx2/` in ARMSX2; `H/` is
`android/app/src/main/java/com/rfandango/haku_x/` in hakuX; others are from each repository's root.

### ARMSX2: the display settings

Each is a property of a settings class, a name in the JSON string `config.global`, and one row of a screen.

| setting | name in `config.global` | default | row: label | values, as stored, with the app's word |
|---|---|---|---|---|
| resolution | `upscaleFloat` (`A/config/Settings.kt:618`, `:2047`) | `1.0f` | "Upscale" (`A/ui/settings/RendererTab.kt:139-159`; text `A/i18n/I18n.kt:2051`) | 18 presets, `UPSCALE_OPTIONS` (`RendererTab.kt:69-91`): 0.25, 0.5, 0.75, 1 "Native", 1.25, 1.5, 1.75, 2 "2x", 2.25, 2.5, 2.75, 3, 3.5, 4, 5, 6, 7, 8 "8x"; and "Custom", a slider from 25% to 800% (`:164-176`) |
| aspect | `aspectRatio` (`Settings.kt:598`, `:2142`) | `1` | "Display Mode" (`RendererTab.kt:245-255`; `I18n.kt:1765`) | 0 Stretch, 1 Auto, 2 4:3, 3 16:9, 4 10:7, 5 21:9, 6 20:9, 7 19.5:9, 8 Custom: the row's index is the value |
| filtering of the picture | `displayBilinear` (`Settings.kt:750`, `:2198`) | `1` | "Display Filter" (`RendererTab.kt:451-458`; `I18n.kt:1763`) | 0 Nearest, 1 Smooth, 2 Sharp: the index is the value |
| renderer | `renderer` (`Settings.kt:614`, `:2046`) | `"vulkan"`; `auto` in a new install on a device without Vulkan 1.1 (`A/config/ConfigStore.kt:290-293`) | "Graphics API" (`A/ui/settings/RendererBackendSection.kt:33-43`; `I18n.kt:670`) | auto "Auto", opengl "OpenGL", vulkan "Vulkan", software "Software": a list of ids beside the list of labels (`:32`, `:35`) |
| whole steps | `integerScaling` (`Settings.kt:487`, `:2128`) | `false` | "Integer Scaling" (`A/ui/settings/FixesTab.kt:133-138`; `I18n.kt:735`) | a switch |

- **"Texture Filtering" (`textureFiltering`, `RendererTab.kt:418-425`) is another thing:** how the console's textures are
  sampled, not the finished picture. `display.filter` is the picture's.
- **Where each is:** the settings screen's title is "Settings" (`A/ui/settingshub/SettingsScreen.kt:213`, `I18n.kt:543`).
  The tab that shows `RendererTab` is `SettingsCategory.Graphics` (`:467`), titled "Renderer" (`:486`, `I18n.kt:353`), and
  `FixesTab` is under "Advanced" (`:474`, `:493`, `I18n.kt:354`). Inside a tab, rows sit in `CollapsibleSection`s: "Display &
  Resolution" (`RendererTab.kt:105`, `I18n.kt:1916`) holds Upscale, Display Mode and, through a call at `:108`, Graphics
  API; "Display Effects" (`:450`, `I18n.kt:1915`) holds Display Filter; "Display Fixes" (`I18n.kt:781`) Integer Scaling.
- **A row names its setting:** every one of the five has `field = "<name>"`, the same name as in `config.global`. In all of
  `ui/` 216 rows have one, and in `ui/settings/` all 202 distinct names are in `config.global`.
- **`config.global` in full:** `toJson()` (`Settings.kt:2007`) writes 264 names. (`tasks/2026-12-22-armsx2-research.md`
  says 268: it counted the 4 fields of each entry in one list.) 262 are written from a property, one to a line, and 242 of
  those have a literal default; 16 go through a nested class, 3 default to a constant and 1 to a sum. The other 2 hold
  more than one value: `dev9EthHosts`, a list, and `shaderChainParams`, a map (`:706`, `:828`). None is a password or a
  token, going by their names.
- **How regular the rows are:** 23 of the 216 have options or a selected index that isn't a literal list and the plain
  property. Of the five above, that is Upscale (its own list of options) and Graphics API (a list of ids).
- **The app's own search index isn't a source to trust.** `A/ui/settingshub/SettingsSearchIndex.kt:28-302` lists each row
  with its tab and sections, but it is kept by hand (`:11-12`): it has no "Graphics API", and still lists an ANGLE switch
  (`:114`) that the screens no longer have.
- **The shapes are the same** at 2.9.7, 3.0, 3.0.4 and 3.0.5, but for the number of lines above each.
- **A game can override each** (the overlay's scope, Global or Game). Not reap's.

### ARMSX2: the 1x size

- **The multiplier applies to the console's video output:** `fs = resolution * GetUpscaleMultiplier()`
  (`pcsx2/GS/Renderers/Common/GSRenderer.cpp:442-444`; the same at `:678-679`).
- **That output's size is the game's, up to its video mode's** (`GSPCRTCRegs::GetResolution`,
  `pcsx2/GS/GSState.cpp:9673-9711`).
  The modes' sizes are a table (`:9567-9574`), a field's lines each, doubled when interlaced (`:9678`, `:9703-9708`):

  | mode (`pcsx2/GS/GS.h:28-37`) | table | 1x, interlaced |
  |---|---|---|
  | NTSC | 640, 224 | 640x448 |
  | PAL | 640, 256 | 640x512 |
  | VESA | 640, 480 | |
  | 480p | 720, 480 | |
  | 720p | 1280, 720 | |
  | 1080i | 1920, 540 | 1920x1080 |

  Within a mode a game may show less: ARMSX2's own comment has 512x448 as its example (`RendererTab.kt:160-162`).
- **Its shape** under Auto is 4:3, 3:2 for a 480p game, or what a widescreen patch asks for (`GSRenderer.cpp:610-626`).
- **So a PS2 game has no one size;** its NTSC mode has one, 640x448 at 4:3.

### hakuX: the display settings

All in the private `x1box_prefs.xml`, already in the stored scan with their defaults.

| setting | key | default | row: label | values, as stored, with the app's word |
|---|---|---|---|---|
| resolution | `render_scale` (`H/NativeCoreActivity.kt:1146`) | `1` | "Resolution scale" (`res/values/strings.xml:180`) | 1 "1x (native)", 2 "2x", 3 "3x", 4 "4x" (`H/ui/settings/SettingsScreen.kt:491`, `:494`; `strings.xml:182`); the core clamps to 1 to 4 (`native/hle/host_native.c:154-156`) |
| aspect | `aspect_ratio` (`NativeCoreActivity.kt:1148`) | `auto` | "Aspect ratio" (`strings.xml:189`) | auto "Auto (the game's own; 16:9 when the console is widescreen)", 4:3 "4:3", 16:9 "16:9 (widescreen games)", stretch "Stretch to the screen" (`SettingsScreen.kt:496`, `:576-581`; `strings.xml:190-193`) |
| filtering of the picture | `upscale_filter` (`NativeCoreActivity.kt:1151`) | `bilinear` | "Upscaling filter" (`strings.xml:196`) | bilinear "Bilinear", sgsr "Snapdragon GSR (sharper edges)" (`SettingsScreen.kt:498`, `:571-574`; `strings.xml:198-199`). No nearest |
| renderer | none | | | Vulkan only: the presenter is a Vulkan swapchain (`native/app/present.c:1-9`), `README.md:7`, and no string names another |
| whole steps | none | | | |

- **Where each is:** the screen's title is "Settings" (`strings.xml:104`). It is one scrolling list with headings:
  Aspect ratio is under "Display" (`SettingsScreen.kt:181`, its row at `:194-200`), Resolution scale and Upscaling filter
  under "Graphics" (`:292`, `:293-302`, `:310-319`).
- **How the source ties a label to a key.** The earlier research said no reader could (`tasks/2026-12-22-hakux-research.md`,
  D.5: the screen binds titles to `AppPrefs` properties, not to keys). It can, in four steps, each a line of fixed shape:
  1. a `ChoiceDialog` gives a title, a list of options and `prefs.<property> = it` (`SettingsScreen.kt:430-456`);
  2. the option list is a `val` of literals, constants or a range (`:491-501`), and its labels a `when` of string names;
  3. the property's getter in `AppPrefs.kt` names the key's constant (`:89-91`, `:94-96`, `:104-107`), which `code_keys`
     already resolves;
  4. the row that opens the dialog (`<name>Dialog = true`) gives the heading above it.
- **How much of the screen reads that way:** 9 switches (`SwitchItem`) and 6 choices: 15 of the 35 stored keys, one of
  them (the language) with a label but no values, since its option labels are built as the app runs. Two more switches show
  only in a debug build (`:207`, `:243`). Two more choices, the clock and the theme, don't set a property that way. The
  network settings are on another screen.
- **The shapes are the same** at v1.0.0 to v1.3.0, but v1.0.0 has no `SCALES` list.

### hakuX: the 1x size

- **The scale multiplies the display the game asks for** (`hw/xbox/hle/vk/back.c:867`): its video mode's width, 640, 720,
  1280 or 1920 (`hw/xbox/hle/pb/pbdraw.c:472`), and 480 lines at 640 or 720, or 576 for some 50 Hz modes (`:456-465`,
  `:481`).
- **The two HD modes are off by default** (`H/data/AppPrefs.kt:121-127`), and a game is offered only those switched on
  (`:279-290`). So at hakuX's defaults every NTSC game has 480 lines.
- **Its shape** under `auto` is the frame's own, "4:3 for 640x480" (`present.c:124-155`).
- **So at its defaults a game's 1x is 640x480 at 4:3,** with two exceptions: a 720-wide mode, and a 50 Hz one.

### What plan 4's settings find in each

| `settings.json` | ARMSX2 | hakuX |
|---|---|---|
| `display.aspect` original, 4:3, 16:9, stretch | Auto, 4:3, 16:9, Stretch | auto, 4:3, 16:9, stretch |
| `display.filter` nearest, bilinear | Nearest, Smooth | bilinear only |
| `display.backend` opengl, vulkan | OpenGL, Vulkan | no setting |
| `display.resolution_scale` 1 to 8 | 1 to 8 | 1 to 4 |
| `display.integer_scale` (RetroArch only, R2) | has a switch | none |

### Tried in a scratch copy

Prototypes of both readers (`proto_armsx2.py`, `proto_hakux.py`, with the Kotlin shapes both use in `kotlin.py`; 162 lines
in all) ran over the real sources and wrote their keys into a scratch copy of reap's stored scans.

- **ARMSX2:** 262 keys from `config.global`, the 2 that hold more than one value left out; one has no default the source
  spells out (`customAspectRatio`, a sum). The Renderer tab and the graphics section it shows give 50 of them a label and 15
  their values. 8 rows there don't read as they stand: 7 choices whose selection is worked out in code, and the slider for
  a custom resolution, a second row for the same setting.
- **hakuX:** the 15 keys above.
- **Both stored scans load again as written,** and a raw key `ARMSX2.xml: {config.global: {upscaleFloat: 2}}` is checked
  against its values, with no change to the checks. With one extra field on a key (the design's `menu_path`), the whole
  test suite passes but one test, which lists the names ARMSX2's private file may hold: 2144 passed, 1 failed, 1
  skipped.
- **On earlier releases:** ARMSX2 2.9.7, 3.0 and 3.0.4 read the same way, all four display settings each time (256, 258 and
  260 keys). hakuX v1.1.0 and v1.2.0 read; v1.0.0 stops the prototype, having no `SCALES`.
- **The 1x sizes, with plan 2's reader** (`reap.scan.apps.native`, built from the text of its plan at `97f26d5`): ARMSX2
  640x448 at 1.333, hakuX 640x480 at 1.333. ARMSX2's width and shape are read and its height stated, a field's 224 lines
  twice; hakuX's width and height are read and its shape stated, one over the other. Each line they rest on (7 and 6) was
  taken away in turn, and each time the scan stopped.
- **What ARMSX2's releases changed in `config.global`:** names added or dropped, 2 from 2.9.7 to 3.0, 12 to 3.0.4
  and 4 to 3.0.5, over four weeks; and one default, `lsfgFp16`'s, to 3.0.5. Nothing recorded about the four display settings
  changed, nor about any of hakuX's 15 rows from v1.1.0 to v1.3.0.

## Decisions

- **Step 3, the plan, waits for the user.** The design view asks three questions whose answers change what the readers and
  the stored scan hold.
- **The rows, not ARMSX2's search index:** the index is the simpler file, but it is kept by hand and is already wrong about
  the one row (Graphics API) plan 4 needs from it.
- **`config.global`'s names go in as a key path,** `["config.global", "<name>"]`: nested names are already how a key in
  XML, YAML or TOML is written, and the checks take it as it is.
- **The new field is `menu_path`,** if the user takes it. First proposed as `screen`; the display design's thread pointed out
  that plan 1 uses `screen` for a handheld's display, in each models file, in a profile, and as `Screen` in `reap.appdata`,
  the package the stored scan is in. The docs already say "menu path" for this (devices.md, checks 19 and 50). `where` was
  the other candidate, a by-hand route's word: its text ends with the setting's name, which the scan keeps in `label`, and
  the scanners' code already calls a fact's file and line `where`.
- **`dev9EthHosts` and `shaderChainParams` are left out,** and named among what the scanner doesn't read. The stored scan has
  no type for a list or a map inside a value, and `string`, which the first prototype gave them, would be false.
- **A choice with a fixed list is an `enum`,** though the app stores a number, as melonDS's resolution already is.

## Progress

- 2026-12-23 07:58 CST: read the design, the two apps' research and scanners, the shared readers and the stored-scan schema.
- 2026-12-23 08:03 CST: both apps read at their reviewed commits; the shapes checked at three earlier releases of each; the
  report written.
- 2026-12-23 08:06 CST: prototypes of both readers run on the real sources and on earlier releases, and the suite run on a
  scratch copy holding their output.
- 2026-12-23 08:08 CST: design view written and read through against this report; four backlog lines added.
- 2026-12-23 08:24 CST: the field renamed after the display design's thread found the clash; both prototypes, the 1x sizes
  and the suite run again with the new name, with the same results.
- 2026-12-23 08:27 CST: every recorded fact compared across four ARMSX2 releases and three of hakuX's; the two
  settings that hold more than one value taken out of the prototype, and the counts and the suite run again.

## Open / blocked

- **The user's three answers,** in the design view: how many of ARMSX2's settings the scan records; whether a key gains
  `menu_path`; what 1x size the two apps get.
- **Then the plan,** `plans/2026-12-23-display-3-armsx2-hakux.md`, with its full code and tests. The prototypes are in the
  session group's notes folder, outside the repo, under `display-plan-3-prototypes/`; the shapes they read are in the report.
- **`native` and its reader are plan 2's** (branch `claude/keen-curran-2933d7`): the two 1x sizes go in after it is
  merged. Its test `test_the_apps_whose_scanner_reads_a_1x_size` then needs both apps added.
- For plan 4: four lines in `tasks/backlog.md`.

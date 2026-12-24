# Display plan 3: reading ARMSX2's and hakuX's display settings

The design view of plan 3 of `plans/2026-12-22-display-first-pieces-design.md` (branch
`claude/display-research-6a517d`), whose section 3 asks for it. The facts, each with its file and line, are in
`tasks/2026-12-23-display-3-armsx2-hakux.md`.

**Answered 2026-12-23: "Yes, all three",** the recommended answer to each question below. The plan is
`plans/2026-12-23-display-3-armsx2-hakux.md`, and it is built (`tasks/2026-12-23-display-3-armsx2-hakux-run.md`).

**The numbers below are the finished readers',** and one differs from what the user was asked: ARMSX2's scan records 261
settings, not 262. The one less, `dynamicPacing`, is a setting only a game can have, which ARMSX2 takes out before it saves
the global ones (`config/Settings.kt:2005`).

## In short

- **Both apps can be read.** Every display setting plan 4 needs has a name, a label, a place in the app and its values in
  the source, in shapes that haven't changed over the last few releases.
- **hakuX's labels can be tied to its keys after all.** Its scanner's design said no reader could, so you approved storing
  them without labels or values. Reading its settings screen shows how: four short steps, each a line of fixed shape.
- **ARMSX2's settings can be recorded where they are,** inside the one private value that holds them all.
- **Today's stored scan holds nearly all of it.** One new field is proposed, for where in the app a setting is (question 2).
- **Neither app's games have one size.** Each has a usual one, and which to record is question 3.

## What plan 4 gets

| reap's setting | ARMSX2: in the app, and its values | hakuX: in the app, and its values |
|---|---|---|
| `display.resolution_scale` | Settings > Renderer > Display & Resolution: **Upscale**. Native, 2x … 8x, 10 steps between or below, and Custom | Settings > Graphics: **Resolution scale**. 1x (native), 2x, 3x, 4x |
| `display.aspect` | the same section: **Display Mode**. Auto, 4:3, 16:9, Stretch, and five more | Settings > Display: **Aspect ratio**. Auto, 4:3, 16:9, Stretch to the screen |
| `display.filter` | Settings > Renderer > Display Effects: **Display Filter**. Nearest, Smooth, Sharp | Settings > Graphics: **Upscaling filter**. Bilinear, Snapdragon GSR. It has no nearest |
| `display.backend` | Settings > Renderer > Display & Resolution: **Graphics API**. Auto, OpenGL, Vulkan, Software | no such setting: it draws with Vulkan only |

Both apps keep these in private storage, so every line is by hand, as you chose.

## Pieces

| piece | change |
|---|---|
| `reap.scan.apps.kotlin` | new: finds a Kotlin call's arguments and a list's items. Both readers need it |
| `reap.scan.apps.armsx2settings` | new: reads ARMSX2's settings, the Renderer tab's rows and their English text, for `reap.scan.apps.armsx2`, which gains the 1x size |
| `reap.scan.apps.hakux` | reads the settings screen's switches and choices, their text, and the 1x size |
| `reap.scan.apps.native` | plan 2's reader of a 1x size, which gains a check of the app's own defaults the size depends on |
| `reap.appdata`'s stored scan | a key gains `menu_path` (question 2). `native` comes from plan 2 |
| `armsx2.scan.json`, `hakux.scan.json` | written again by the scanners |
| the two mappings | untouched: their lines are plan 4's |

Nothing in `src/reap/settings/` changes.

## What each scan reads

```
ARMSX2
  config/Settings.kt, ConfigStore.kt   the settings it saves  -> 261 of the 264, each with its type and default
  ui/settings/RendererTab.kt           the Renderer tab       -> each row's label, its values, the section it is in
  ui/settings/RendererBackendSection.kt                       -> the Graphics API row, shown inside that tab
  ui/settingshub/SettingsScreen.kt     which tab shows it, and the titles above it
  i18n/I18n.kt                         the English text of each label
  pcsx2/GS/GSState.cpp, GS.h, Renderers/Common/GSRenderer.cpp  -> 1x: the NTSC mode's size, and what the scale multiplies

hakuX
  ui/settings/SettingsScreen.kt    each switch and choice -> title, values, the heading it is under, the property it sets
  data/AppPrefs.kt                 that property          -> its key (already read)
  res/values/strings.xml           the English text of each label
  hw/xbox/hle/pb/pbdraw.c, hw/xbox/hle/vk/back.c, native/app/present.c  -> 1x: the size, what the scale multiplies, the shape
  data/AppPrefs.kt again           the defaults the size rests on: 720p and 1080i off, and the picture's shape
```

In ARMSX2 a row and its setting are tied by name: each row carries `field = "aspectRatio"`, the name the setting is saved
under. In hakuX they are tied by the property the choice sets.

## The stored scan

Real output, one key from each app. `menu_path` is the new field.

```json
{"file": "ARMSX2.xml", "key": ["config.global", "displayBilinear"], "type": "enum", "default": "1", "values": [{"value": "0", "label": "Nearest"}, {"value": "1", "label": "Smooth"}, {"value": "2", "label": "Sharp"}], "label": "Display Filter", "menu_path": ["Settings", "Renderer", "Display Effects"]}
{"file": "x1box_prefs.xml", "key": ["render_scale"], "type": "enum", "default": "1", "values": [{"value": "1", "label": "1x (native)"}, {"value": "2", "label": "2x"}, {"value": "3", "label": "3x"}, {"value": "4", "label": "4x"}], "label": "Resolution scale", "menu_path": ["Settings", "Graphics"]}
```

And one line for each app, real output too, with plan 2's reader.

```json
"native": {"size": [640, 448], "aspect": 1.333}      ARMSX2
"native": {"size": [640, 480], "aspect": 1.333}      hakuX
```

- **A name inside `config.global` is a key path,** as nested names already are elsewhere. The loader and the check on your
  own raw keys take it with no change.
- **hakuX:** 15 of its 35 keys gain a label and a place, and five of those their values. The five become `enum`, where
  they were text or a number.
- **ARMSX2:** 124 keys become 385. 50 of the new ones have a label, 15 their values.

## What the readers can't see

- **Three of ARMSX2's 264 settings.** Two hold more than one value, a list of network hosts and each shader preset's
  parameters, and a key in the scan is one value. The third only a game can have. A fourth, the custom aspect ratio, is
  there without its default, which the source works out as 16 / 9.
- **ARMSX2's Custom resolution,** a slider from 25% to 800%. The scan lists the 18 fixed steps.
- **Seven choices on ARMSX2's Renderer tab** whose values aren't spelled out beside their labels, such as Trilinear and
  Anisotropic. Each keeps its label. None is a display setting plan 4 needs.
- **That a row shows only while another setting is on.** 13 of ARMSX2's 50 do, and none of hakuX's. None of the 13 is one
  plan 4 needs.
- **hakuX's language, clock and theme:** the first keeps its label without values, the other two get nothing. Two switches
  that only a debug build shows are left out.
- **Where a row went.** One that leaves the screen takes its setting's label, values and place with it. The report says
  Changed; the scan doesn't stop.
- **Either app's settings for one game,** which override these and stay out, as today.
- **The text in any language but English.**

Each row or choice a reader leaves is listed in the scanner with its reason, as files are for the sweep. **A new row it
can't read stops the scan** and names the line. So does a part of the screen it doesn't know, a label with no English text,
a default that isn't among the values, a row for a setting the app doesn't save, and a tab or a title the reader can't find.

## Questions for you

All three answered as recommended. They are kept as they were asked, but for the numbers.

### 1. How many of ARMSX2's settings should the scan record?

- **All of them: 261, every one that is a single value (recommended).** reap's rule is every key in a file a scanner
  reads, so that a new reap setting finds its route without anyone going back to the source. ARMSX2's shaders, its
  anti-aliasing and its frame-rate settings are all in there, and reap's shader and 120 Hz work comes next. Labels and
  values come only for the Renderer tab's rows; the other tabs' settings get a name, a type and a default.
  **The cost:** between the four releases I compared, 2.9.7 to 3.0.5, over four weeks, ARMSX2 added, dropped or changed 2,
  11 and 5 of these. Each would be a line in a release's report for someone to pass over. And `apps.armsx2.raw` would
  accept 261 names reap can't write, though no raw key is written for any app today.
- **Only the four display settings.** Quiet: nothing recorded about the four changed between those releases. The
  next reap setting that touches ARMSX2 needs the scanner changed again, and a display setting ARMSX2 adds goes unnoticed.

### 2. Should the scan say where in the app a setting is?

- **Yes, a new field `menu_path` (recommended):** the titles above the setting, from the app's settings down. Today that
  path is typed by hand in each by-hand line, and nothing notices when a release moves the setting. You ruled that a
  mapping types no facts about what an app can't do or how it spells a value (R4), and a path is a fact of the same sort.
  With `menu_path`, plan 4's line can name the key, and reap can write "Settings > Graphics: Resolution scale = 2x" from
  the scan alone. A setting that moves shows in the next report, and plan 4 can have one that goes count as Broken.
  **The name:** reap's docs already call this a menu path (device checks 19 and 50). `where`, a by-hand line's word for it,
  would be a second clash: that text also ends with the setting's own name, and the scanners' code already uses `where` for
  the file and line a fact was read at.
  **The cost:** a field that only these two scanners fill at first. melonDS's and WatermelonDS's display lines keep a typed
  path until their readers give it too, and plan 4 gains a by-hand line that names a key.
- **No: the path stays typed.** No schema change, and plan 4 types seven paths, one for each setting in the table above.
  Nothing would say that a setting had moved to another section. (As asked, this also said that the scanner would stop if a
  row it reads went. It doesn't: the setting loses its label, and the report says Changed.)

### 3. What is a PS2 or Xbox game's 1x size?

Games differ. A PS2 game for American and Japanese consoles draws up to 640x448, a European one up to 640x512, and one
that uses a progressive mode 480 lines or more. An Xbox game draws 480 lines unless you switch on 720p or 1080i in hakuX,
or it runs at 50 Hz.

- **The usual size (recommended):** 640x448 for ARMSX2, the size of its NTSC mode, and 640x480 for hakuX, its size with
  its own defaults. `auto` then works for both, and ARMSX2's ceilings do something, which was part of your answer R7.
  **The cost:** it's a little off for some games. With the ceilings you approved it changes nothing for ARMSX2: at 448,
  480 or 512 lines every target model gets the same answer. For hakuX it matters only on the Thor, and only for a 50 Hz
  game: 4x where 3x would reach.
- **None (`null`).** Strictly true. `auto` then gives neither app anything, and ARMSX2's ceilings never apply.

What `auto` gives with the usual sizes and the approved numbers:

| | RP5 | Nova | Thor, top screen | Pocket DMG |
|---|---|---|---|---|
| ARMSX2 | 3 reaches it; its ceiling 1 | 4 reaches it; its ceiling 2 | 4; ceiling 2 | 4; ceiling 2 |
| hakuX | 3 reaches it; ceiling 2 | 3 | 4 | 3 |

## For plan 4, from what this found

- **hakuX has no ceiling of its own** in the approved chipset profiles, since it had no 1x then. So it gets 2x on the RP5
  and 3x or 4x on the rest, where ARMSX2 is held to 1 and 2. Nobody has measured either. It's a number for you, when plan 4
  is written.
- **hakuX stops at 4x,** and a setting may ask for 8. The scan's values say so, so plan 4 can refuse a 6 rather than list
  it.
- **Two values are already each app's own default:** the original shape, and 1x where a ceiling gives 1. The scan holds
  the default, so plan 4 can choose not to ask you to set what is already set. One default isn't what every new install
  has: ARMSX2's renderer, stored as Vulkan, starts at Auto on a device without Vulkan 1.1.
- **ARMSX2 has a whole-number scaling switch** (Settings > Advanced > Display Fixes: Integer Scaling). You kept that
  setting to RetroArch, so nothing here reads it beyond its name.

## Enforced by code, or convention

| | |
|---|---|
| **Enforced on every scan** | each setting's name, default, label, values and place come from the source; a row that can't be read, or a line the 1x size rests on that changed, stops the scan |
| **Not seen** | whether a label is what the screen shows: no device was used. Whether a game's 1x is the usual one |
| **A person's judgement, in the scanner's code** | which size is "usual"; the list of rows left unread, with reasons |

## Order, and what it waits on

- **`native` and its reader are plan 2's,** so the two 1x sizes go in once plan 2 is merged. Everything else can be built
  before. Both plans change `src/reap/appdata/scan.py` and `src/reap/scan/compare.py`, a few lines each and in different
  places.
- **No format number changes.** Each stored scan is written again by its scanner, at the release its mapping was reviewed
  at.

| task | size |
|---|---|
| 1. docs, and `menu_path` in the stored scan and the comparison | small |
| 2. `kotlin.py`, the readers both apps need | small |
| 3. hakuX's settings screen, and its scan stored again | medium |
| 4. ARMSX2's settings and its Renderer tab, and its scan stored again | medium |
| 5. the two 1x sizes, once plan 2 is on the branch | small |
| 6. the run's record and the backlog | small |

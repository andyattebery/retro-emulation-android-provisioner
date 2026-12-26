# Review of the core options design

## Status: Done
2026-12-25 18:35 CST

Reviewed: `plans/2026-12-25-core-options-design.md` at `015e986` (500 lines), read end to end. "D:n" is a line of it.
"read:n" is `tasks/2026-12-22-core-options-read.md`, "research:n" is
`tasks/2026-12-22-display-shaders-core-options-research.md`, "RA" is RetroArch at `v1.22.2`.

## The case set

| what | count | from |
|---|---|---|
| cores, systems on RetroArch | 24, 33 | `src/reap/data/defaults.yaml:50-99`, counted by script |
| cores with more than one system | 6: genesis_plus_gx 5 (Sega CD, Game Gear, Genesis, Master System, SG-1000); fbneo, gambatte, mednafen_ngp, mednafen_pce_fast, mesen 2 each. 18 have one | the same |
| forms | v2 20 (12 from the standard header alone, 3 with a v1 array beside it, 2 in a main source file, 3 built at run time), v1 2, `retro_variable` 2 | read:88-97 |
| options | 778, summed by script from the 24 rows | read:57-82 |
| cores with an `#if` that matters | 12 | read:104 |
| options outside `libretro_core_options.h` | 7: fbneo, mame2003_plus, mesen-s, neocd, stella, vice_x64sc, yabasanshiro | read:57-82 |
| choices made at run time | `mgba_gb_colors`; `vice_cartridge` and 39 `vice_mapper_*`; `virtualjaguar_netlink_host`; `neocd_bios`; six kinds of fbneo option | read:72-81, read:121 |
| fbneo's options, mame2003_plus's | 37 (14 always, 23 conditional); 51 (43 literal keys and 8 clock-scale slots; 21 always, 30 per game) | read:61, read:65, read:281 |
| fbneo's run-time key families | 5: DIP switches, cheats, IPS patches, RomData, PGM2 cards | read:120 |
| cores whose stored commit isn't the read's | **16**; the other 8 are a5200, handy, mednafen_ngp, mednafen_supergrafx, mesen-s, neocd, pokemini, prosystem | each `### <core>` "Commit" line against `source.commit` in `src/reap/data/cores/*.scan.json`, by script |
| cores with an options-file tie in the `Spec`'s frames | 18; none for a5200, fbneo, gambatte, mame2003_plus, mednafen_ngp, prosystem | `src/reap/scan/corespecs.py`, every `rests_on` listed by script, the doubtful ones read |
| RetroArch's options places | 4. Game and folder: while `game_specific_options` is true. Core: while `global_core_options` is false. Global: while it's true, with a private fallback, moved by `core_options_path`. The first three are `layering: first`; the global one has none | `src/reap/data/apps/retroarch.scan.json:11,15,20,24` |
| a core's stored facts | `format`, `core`, `source` (`repository`, `branch`, `commit`), `library_name`, `native`, `options` (null in all 24) | `src/reap/appdata/cores.py:31-61` |
| a stored scan's key | `file`, `key`, `type`, `default`, `values`, `values_from`, `written_as`, `label`, `menu_path`, `secret`, `saved`, `per_game`, `list` | `src/reap/appdata/scan.py:206-221` |
| models with stored screen facts | 1 of 4, the RP5 | `src/reap/data/models/*.json` |

## Findings

### The case set (D:20-42)

1. **D:27, "Three cores' stored commits have moved since".** Sixteen have: bluemsx, fbneo, gambatte, genesis_plus_gx,
   mame2003_plus, mednafen_pce_fast, mednafen_vb, mesen, mgba, mupen64plus_next, picodrive, snes9x, stella, vice_x64sc,
   virtualjaguar, yabasanshiro. Example: gambatte was read at `77f2567d` (read:190) and is stored at `c0d68b55`. *Why it
   matters:* every per-core count and line in the design is of the older commit for two thirds of the cores, "32 options"
   at D:421 among them. *Fix:* the right count and list; the same sentence is in `tasks/2026-12-25-core-options-design.md`.
2. **D:34 and D:182, "fbneo's DIP switches, cheats and patches".** There are five families: RomData
   (`fbneo-romdata-<driver>-<n>`) and PGM2 cards (`fbneo-pgm2-ic-p<n>`) too (read:120). The PGM2 key holds no game's
   name, so "a key with a game's name in it" doesn't cover it. *Why:* both fall through to "unknown option" with a
   closest-name hint, where the design promises a reason. *Fix:* name all five, and refuse by family, not by "a game's name".
3. **D:31, "no built core was looked at".** Still true, but the design leaves out evidence it has: the Nova holds an
   `mGBA.opt` RetroArch wrote with 17 options, the read's count (`tasks/2026-12-25-nova-display-reads.md:86-88`). That
   supports mgba's flags, and it is a second way to check a build (see decision 2 below).
4. **D:42, "wrote an options file for each core and ROM folder, and RetroArch's log named the file".** What the survey
   records as logged is one options file in `config/Mupen64Plus-Next/`
   (`tasks/2026-12-22-old-project-survey.md:283`). It doesn't say whether that was the core's file or the folder's.

### Pieces (D:44-62)

5. **D:60, "Nothing a person types into a data file states a fact about a core."** The mapping (D:328-343) is a data file,
   and "`1x` is scale 1" or "`original` is scale 1" is a fact about the core that a person judges. D:459 says so. Code
   checks that the option and the choice exist, not what the choice means. *Fix:* say that here, as D:459 does.

### 1. What you type (D:64-98)

6. **D:79-80, `systems.<system>.options` is refused for a system not on RetroArch, and checked against the core it runs on.**
   There is no "unset" in the waterfall, and for exactly that reason `core` is *ignored* when the emulator isn't RetroArch:
   "treating it as an error would make every switch away from RetroArch fail" (`docs/topics/configuration.md:151-154`).
   Two cases break: a built-in profile sets an option for a system (D:379 invites that) and you switch its core or
   emulator, so the config fails on a line you didn't write and can't remove; or your own top level sets one and a
   profile of yours changes the core for one device. *Fix:* on the merged config, an option the system's present core
   doesn't have, but another core of reap's does, is unused, marked in `config show`, with a note if it's yours. Only a
   name no core has is an error.
7. **D:82-83 against D:442, which options take `true`/`false`.** D:82 says any option with a pair; D:442 says one "whose two
   choices are a pair". `bluemsx_overscan` (`disabled`, `enabled`, `MSX2`, read:160), `vb_vr` (read:344) and
   `stella_phosphor` (`auto`, `on`, `off`, read:563) have a pair and a third choice. The three pairs D:83 lists also
   omit spellings in the case set: `Disabled`/`Enabled` (read:435), `Off`/`On` (read:467), `off`/`on` (read:486).
   `picodrive_ggghost` (`off`, `weak`, `normal`, read:483) has `off` and no `on`, so a bare `off` has no pair. *Fix:* one
   rule: `false` matches the one choice that is a word for no, whatever else the option offers, and the same for `true`.
8. **D:83, "Anything YAML has changed past matching … is refused".** reap sees only the result (`4:3` loads as 243, checked
   with `yaml.safe_load`), so it can refuse a number that isn't a choice, and can't know that YAML changed it. The outcome
   is right; the message has to be worded for a guess.

### 2. How reap knows the options (D:100-252)

9. **D:110-112 and D:135, the shared reader can't do genesis_plus_gx.** The design uses `compiled_lines`, and reads what the
   file works out itself "as the compiler would". `compiled_lines` refuses that: "a condition that asks for a name an
   earlier line of the file defines … is a scanner problem" (`src/reap/scan/apps/cpp.py:90-92`, `:109-112`), and
   genesis_plus_gx's header defines `HAVE_OVERCLOCK` and `HAVE_EQ` and then asks for them (read:233). *Fix:* say the
   reader is extended, and count it in piece 1.
10. **D:128-135, a gate worked out in another header falls through.** `VB_VR_ENABLED` is computed in `libretro_vr.h:27-31`
    from three build names, and mednafen_vb's options file doesn't include that header (read:336, read:347). It isn't
    Android's own, isn't set on a build file's line, isn't unset, and isn't worked out "in the file itself". By D:137 the
    scan stops on that core for good. The list also says "one of three ways" and gives four. *Fix:* a fifth way, or
    widen the fourth: worked out in a header the `Spec` names, evaluated with the same settled names.
11. **D:31 and D:481, only 12 cores' names need settling.** The reader stops on *any* unsettled name (D:137), and the
    headers ask for more than the 12 cores' gates: `HAVE_NO_LANGEXTRA` decides which call is sent in cores the read lists
    as "Build gates: none", such as a5200 (read:140-141) and snes9x (read:529-530). *Fix:* follow only the directives inside the
    list being read, or settle these too and size piece 1 for it.
12. **D:131, the list of names "never set there" is typed, and nothing re-checks it.** The other ways are tied to build
    files; this one isn't, against rule 1. A core whose Android build did define one would be misread silently. *Fix:* the
    same tie as "not set by this core's build": the build files must not hold the name.
13. **D:151-152, "four named calls (`RETRO_ENVIRONMENT_SET_CORE_OPTIONS`, its two later forms, and `SET_VARIABLES`)".** There
    are five: `SET_CORE_OPTIONS`, `_INTL`, `_V2`, `_V2_INTL` and `SET_VARIABLES` (RA
    `libretro-common/include/libretro.h:1016, :1922, :1945, :2339, :2356`). The missing one matters: mednafen_vb and pokemini
    send by `_INTL` (read:335, read:497). Matching by prefix instead would catch `SET_CORE_OPTIONS_DISPLAY` (`:1974`), which
    eight cores use to hide options (read:124), and `_UPDATE_DISPLAY_CALLBACK` (`:2377`). Each core's own copy of
    `libretro.h` defines all of these names, so the sweep must also pass over definitions.
14. **D:175-176 and D:208, `some_games` says what isn't so for several options.**
    - fbneo's `fbneo-frameskip-type` and `fbneo-frameskip-manual-threshold` are sent when `bLibretroSupportsAudioBuffStatus`
      (read:183-184), a fact about the frontend, not the game. So "23 of the 37" isn't a count of options only some games have.
    - `neocd_bios` depends on BIOS files, not on a game (D:177). The table at D:204-209 has no field for that.
    - mame2003_plus's 30 include seven clock-scale slots: 51 is 43 literal keys and 8 slots, and only CPU 1's is among the 21
      always sent (read:281). D:182-183 refuses the clock scales, so 23 options are marked and 20 aren't, not 30 and 21.
    - D:499 defers fbneo's exact conditions, which is what would show the first point.

    *Why:* the field's only consumer is a mark in `reap config options` (D:181), and D:444 writes these without a note, so
    a wrong mark is all it can do. *Fix:* call the field what the scanner can prove (sent only under a condition), or drop it
    until something acts on it.
15. **D:175, fbneo's reader takes each struct "in the v2 layout".** Some values *and defaults* are overwritten from a language
    table just before the option is sent (read:186, read:111). The struct alone gives wrong stored text and possibly a wrong
    default. `open` excuses the list of values, not the default. The read names six *kinds*, and "interpolation" fits two
    options (read:176-177), so "six fbneo options" (D:35) may be seven. *Fix:* the reader follows the overwrite with the
    English row, as the prototype did, and lists the options by key.
16. **D:205, `label` is "what RetroArch's menu calls the option".** A v2 option has two names, and the menu shows the one
    under a category when it groups options (RA `core_option_manager.c:1555-1566`). D:119 reads both and D:205 doesn't say
    which is stored. *Fix:* say which.
17. **D:228, a kept key missing from the built core stops the scan: "That is certain".** D:234 says the same stop "can stop for
    nothing" when the source moved after the nightly build, and D:435 calls the check "certain only one way round". It is
    certain in neither direction. The search must also match a whole text, since `handy_frameskip` is the start of
    `handy_frameskip_threshold` (D:193-194). *Fix:* report "the source is newer than the build" apart from "the key is
    wrong", which every key missing does show.
18. **D:217-219, a note for a device that gets the N64 core's other build.** No target model does: the GLES 3 build needs GLES 3
    and is first in `builds` (`defaults.yaml:152-155`), and both chipsets are Adreno 650 or 740. This is a code path for a case that
    doesn't occur. *Fix:* one sentence of limitation, no note.
19. **D:250-252, a choice the installed core has dropped: "nothing at a run can see it".** A run does see it, and
    misreads it. RetroArch leaves the option at its default (RA `core_option_manager.c:1036-1053`) and on closing writes that
    default over your value (`:1890-1903`). The file then holds another value than reap wrote, and the table at D:301 says
    it "was changed on the device" on every run. The same happens to a mistyped value for an open option. See 21.

### 3. How an option is written (D:254-305)

20. **D:269-270 with D:299, reap overwrites a folder's options file you made.** "Save content directory options" writes every
    option at its current value (D:39), and is how a person tunes one system. reap has no record for that file, so D:299
    writes the config's value over yours, the *core's* options included. The rule this is said to follow (D:258, D:434)
    does the opposite: a preset "there before reap wrote one" is left, with a note (`docs/topics/writing.md:792`). It also goes
    against rule 10. *Fix:* this is the owner's decision; list it. My recommendation: with no record, leave a value that isn't
    the option's default, with the note, unless the config names that option for that very system.
21. **D:291-305, the record's rule has holes.**
    - *"Whichever side changed last stands" (D:303) isn't what the table does.* Where both changed, D:300 writes the
      config's value even if the device's change came later. reap has no time for the device's change.
    - *A value reap finds already right isn't recorded* (D:298 "nothing"). Change it on the device afterwards and D:299
      applies, "never written", and it is overwritten. Presets record this case (`writing.md:789`).
    - *A changed built-in answer counts as your change.* The N64 size is worked out from the screen, the target and the
      ceiling. When a reap update corrects a ceiling, D:300 overwrites a size you tuned, and you changed nothing.
    - *A reinstall isn't covered.* Preset records are dropped under another `firstInstallTime`
      (`src/reap/state.py:106-113`).
    - *An option gone from the file* has no row. RetroArch's menu can delete the core's file (RA `runloop.c:5229-5266`).
    - The record must be per file and option, since a system's file carries the core's options too; D:294 says "for each option".

    *Fix:* write the table with those rows, and separate a value you named from one a rule worked out.
22. **D:293-305 against answer 10.** Answer 10 is that reap writes the folder's file as the core's options with the system's
    over them, "each run" (research:719-720). Decision 1 stops doing that for an option changed on the device. The later ruling
    on tuned settings may well justify it, but D:9 says answer 10 isn't reopened. *Fix:* say in decision 1 that it changes
    answer 10's "each run", and why.
23. **D:262 against D:275, a new core's file.** The table compares a missing key with the core's default and creates the file only
    when a wanted value isn't the default. But with no core file, RetroArch starts from the one file for every core (RA
    `runloop.c:1211-1231`, `core_option_manager.c:1031-1034`). Where that file holds another value and you want the default,
    reap writes nothing and the game doesn't run at what you asked for. *Fix:* before the core's file exists, a missing key compares as the global file's
    value, else the default.
24. **D:275-276, "starts the same way"**, that is, line for line. That would copy every core's options into one core's file.
    RetroArch doesn't: it opens an empty file for the core and writes only the options that core declares (RA
    `core_option_manager.c:1114-1124`, `:1895-1901`). *Fix:* "that core's options, by the stored list".
25. **D:281, a game in a subfolder.** For one system this is the normal case: Famicom Disk System games sit "in category folders
    one or two deep" (`tasks/2026-12-22-copy-library-facts.md:101`), and it shares mesen with the NES. So
    `systems.nintendo_famicom_disk_system.options` is accepted, written, read back and never used. *Fix:* name the case, and
    have `plan` say it when that system has options of its own.
26. **D:286-287, with `global_core_options` true "every core's options are in one file".** Not a system's: the folder's file is
    chosen first, whatever that key says (RA `runloop.c:1172-1185`; research:345-347; `retroarch.scan.json:11` has only the
    `game_specific_options` condition). An existing folder file still wins there, and reap could write one. *Fix:* limit the
    statement to the core's file and say what happens to a system's.

### 4. Beside the settings (D:307-374)

27. **D:373-374 with D:386, the default N64 size turns off whole-number scaling, unmentioned.** The frame's size is read at
    `640x480`. By D:373 any other value leaves "no size to go by": whole steps off, with a note. On the 8 Gen 2 the *built-in*
    rule picks `1280x960`, so that happens to someone who set nothing, on every run. On the Nova it reverses today's answer:
    I ran `_integer_fit` with 640x480 on 1280x960 and got true, "2x is 100.0% of the screen". (The Thor and the DMG
    give false either way, so there only the note is new.) *Fix:* the mapping already says that scale n is n times the 1x
    height, so the frame at a mapped value follows from it. Use that for the mapped option, and drop
    "working out a frame size" (D:470) as a blanket exclusion; or name this cost in decision 4.
28. **D:366-374 goes by "an option in effect", not by what the device holds.** Decision 1 leaves a size you changed on the device,
    and D:266 leaves every option nobody named. Turn on Genesis Plus GX's overscan in the menu and whole-number scaling still goes
    by the default frame. *Fix:* judge by the file where one is there, as the shader conditions are
    (`writing.md:710-714`), or state the limit.
29. **D:345-349, the Saturn's line breaks the convention it copies.** On a file route, a whole-number setting's `values` must hold
    every number from `min` to `max`, unless the key has no choice left over (`src/reap/appdata/mapping.py:680-703`;
    `docs/topics/scanning.md:441-448`). The Jaguar's `{1, 2}` uses up both choices, and passes. The Saturn's `{1, 2, 4}` leaves
    `720p`, `1080p` and `4k` (read:635), so "which the stored choices show" isn't so, and a forgotten scale would look the
    same. D:349's "as it does for an app's setting today" holds for the note only. *Fix:* state the core mapping's own rule,
    or have the line name the choices it leaves out.
30. **D:330, `reviewed` has no consumer.** An app's `reviewed` is a release, commit and version that `--reviewed` re-checks.
    Cores have no `--reviewed` (`scanning.md:576`), D:345 checks the mapping without it, and the sample's other two files leave it
    out. *Fix:* drop it (rule 7), or say what compares it.
31. **D:350-355, the rule's steps have no order.** The app rule computes a scale and then caps it (`rules.py:96-100`). D:353 needs the
    choices looked at under the ceiling. Say which comes first, and what happens when the option's default isn't in the
    line at all, since D:351 divides by its scale: a default of `1440x1080` (D:359) would be such a case.

### 5. Built-in values (D:376-392)

32. **D:381-392, as reap stands the mapping acts on no device.** A rule gives nothing where the screen hasn't been read
    (`rules.py:106-108`), and the Nova's, the Thor's and the DMG's models files hold `"screen": null` (`rp-nova.json:69`,
    `thor.json:69`, `pocket-dmg.json:40`; `tasks/backlog.md:216-218`). The RP5 gets the N64 core's default. So D:18 and
    D:486, "the N64 core's resolution follows the screen", describe nothing anyone would see until the three screens are
    probed. *Fix:* make that a prerequisite of piece 6, and say it beside the table.
33. **D:390-392 and D:437, the Jaguar's hold reopens a settled answer, the cheaper way.** Answer 11 names "the three cores that have one
    (N64, Saturn, Jaguar), so they follow decision 9's rule" (research:722-725). Answer 9 has ceilings "said to be
    unmeasured, and … corrected as each is tried" (research:713-717). "Nobody has tried it" was already weighed. D:390 cites
    answer 11 for the N64 core and passes over its Jaguar. The N64 size is just as unmeasured, so the two are treated differently
    with no evidence. *Fix:* recommend that both follow the rule and name the cost, or give a Jaguar-specific reason: its games
    set their own size and a few are doubled already (`scanning.md:609-611`), so what `2x` does is unclear.
34. **D:388, the Saturn gets nothing from `auto`, though answer 11 lists it.** The reason is sound (`null` in its stored
    facts), but it departs from the answer and isn't among the decisions. *Fix:* one line in decision 4.
35. **The first `apply` overwrites a size tuned on the device with a value nobody typed.** By D:299 a built-in `1280x960` replaces an N64
    size you chose in RetroArch's menu. A built-in *look* never does that: it "isn't written where a shader of yours covers the
    system" (`writing.md:817-823`). *Why:* rule 10, and it is the first thing this feature would do to an 8 Gen 2 device in use.
    *Fix:* a worked-out value is written only over the default or over what reap wrote.

### 6. The worked `plan` (D:394-422)

36. **D:421, "A second `plan` lists nothing".** The note at D:414 comes back on every run; only the `set` lines go. "All 32 of its
    options" is the count at the read's commit, not the stored one (finding 1).

The rest of the example agrees with sections 3 and 4 (see "Held up").

### Device checks (D:424-428)

37. **D:427, "RetroArch saving over a file adb made was seen on the RP5".** That was check 58, and the file was a shader preset
    (`docs/topics/devices.md:246`). The options file is still listed as open: "Whether RetroArch saves over a core options file adb
    created … A file has to be written and an option changed in the menu" (`tasks/2026-12-25-nova-display-reads.md:97-98`). Both
    kinds sit in the same config folder, so I expect it to pass, and "no check" may be right by rule 8. But the design has
    to say it is reasoning from a preset, since decision 1 depends on RetroArch's save landing.

### The decisions (D:430-445)

38. **Decisions buried in the text that are the owner's:**
    - whether reap takes over a folder's options file you made (finding 20);
    - whether a worked-out value may replace one tuned on the device (finding 35);
    - what a changed frame size does to whole-number scaling by default (finding 27);
    - that a system's file, once made, no longer follows the core's: after D:271, an option you change in the menu while playing a Genesis
      game doesn't reach the Game Gear. D:443 lists only how the file starts, as a small matter.
39. **Decision 1's cost, "options then behave like shader presets" (D:434), is wrong for the first write.** See 20.
40. **Decision 2 leaves out an alternative.** RetroArch writes every option the installed core declares into its `.opt` file, and one has
    been seen (finding 3). A file from a device in use checks keys for the build that is really installed, with no download and
    no search in a binary, though only for cores someone has played, and it may hold old lines too. It belongs in "the other way",
    even if the download stays recommended.

### Enforced, and the pieces (D:447-500)

41. **D:481, piece 1's size mixes in piece 7's cores.** Piece 1 is 21 cores. Of the 12 with an `#if`, two (fbneo, mame2003_plus) are
    piece 7's, so 10. Of the 7 declared elsewhere, three are piece 7's, so 4: mesen-s, stella, vice_x64sc, yabasanshiro.
42. **D:485, "the ties exist as patterns in 24 `Spec`s".** In 18: a5200, fbneo, gambatte, mame2003_plus, mednafen_ngp and prosystem have none on an
    option. Several aren't in the usual form either: PokeMini's (`corespecs.py:313`) and NeoCD's, which finds its option by position
    (`:285`).
43. **D:497, the sweep's folders are left to piece 1.** D:455 counts the sweep as enforcement "within the folders the `Spec` names".
    If the measurement leads to narrow folders, "no other file sends options" becomes a person's judgement for the three
    largest trees. *Fix:* say what the design does then.

## Held up

- 24 cores, 33 systems, 18 and 6, and each count per core (D:26): recounted from `defaults.yaml`.
- 778 options (D:27), 20/2/2 forms (D:28), 17 and 7 files (D:29), 5 double lists (D:30), 12 `#if` cores by name (D:31): all rows of
  read:57-104.
- A default that is missing or not a choice starts at the first (D:36): RA `core_option_manager.c:991-1029`.
- One options file is read, game then folder then core (D:37): RA `runloop.c:1156-1231`, and the stored places.
- A missing option takes the core's default, not a lower file's value (D:37), once the core's file exists:
  `core_option_manager.c:1031-1053`.
- On closing, every declared option is written and other lines are kept (D:39, D:179): `runloop.c:1033-1081`. "Save content directory
  options" (D:39) writes every option at its current value: `runloop.c:4979-5045`.
- The settings step skips these files because they don't stack (D:256-257): `src/reap/settings/scoped.py:35-44`.
- Pokémon Mini is the only system whose folder is its core's name but for case (D:282): all 33 pairs compared.
- The precedence at D:314-321 agrees with the rule for an app's own keys, a more specific value of yours standing over a raw key:
  `docs/topics/settings.md:397-398`.
- The arithmetic at D:384-387: `_resolution_fit` run with a 240-line 1x gives 2 on the RP5 (640x480, the default) and 4 on the Nova, Thor
  and DMG (1280x960). The last three assume the research's screen sizes.
- The Jaguar's choices `1x`, `2x` and the Saturn's `original`, `2x`, `4x` (D:338-342): read:605 and read:635.
- The example's file names and folders (D:409-413): `library_name`s in the stored facts, `gamegear` in `folders.json`. Its RP5 result
  without the N64 line holds, and so does the missing Jaguar line, given decision 4's ceiling of 1.
- No `format` bump (D:213), and no golden test or expected-output check anywhere in the design.

## Not verified, and why

- **Anything in a core's own source beyond the read and the `Spec`s.** Only RetroArch is in the git cache for libretro, and I was told
  to fetch nothing else. That covers Handy's JSON (D:191-200), the N64 list at `8623e490` (D:334, D:360), which of fbneo's 23 conditions
  concern a game, and whether options changed in the 16 cores whose commits moved.
- **Findings 11 and 15** rest on the read's description of the sources, not on the files.
- **Finding 14's split of mame2003_plus** (seven of the 30 are clock slots) follows from the read's sentence that CPU 1's is unconditional;
  I didn't see the `switch`.
- **Whether option keys can be found in a built core** (D:236-238): no core file was available.
- **What the old project's log showed** (D:42) beyond the survey's summary: its repository wasn't among the sources I was given.
- **"The largest two of the 24"** (D:436) and "the three largest trees" (D:497): no tree sizes are recorded in the sources.

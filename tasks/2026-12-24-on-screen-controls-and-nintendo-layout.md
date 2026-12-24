# On-screen controls, and Nintendo's layout for Nintendo's systems

## Status: Done
Started: 2026-12-24 11:07 CST · Updated: 2026-12-24 11:15 CST
Built on `claude/retroarch-controls-05384d`; D1 (`tasks/2026-12-23-rp5-run.md`) puts it on the RP5. Not seen on a device.

## Goal
The user: "turn off the on screen controls", and "nintendo systems should use the nintendo layout with A to east and B to south. the rest
should use the xbox layout to match what the face labels say". For RetroArch, on the RP5, on 2026-12-24.

## Decisions
- **The layout needed no code.** `controls.layout: nintendo` on a core goes into that core's override file; `retroarch.cfg` keeps Xbox's.
- **By core, not by system,** in the lines given: each of the eight cores runs only Nintendo systems, and a system's file misses a game in a
  subfolder.
- **Not a built-in default:** that would change what others get. The orchestrator settled it for now (2026-12-24): this user's config only, since what
  they described is one device's labels. Whether everyone gets it is in the backlog, for the user.
- **`controls.on_screen: shown | hidden`,** a state like `layout`'s values, and not on/off, which YAML reads as true and false.
- **It has no built-in value.** `shown` would turn touch controls on where an app had them off; `hidden` would leave Dolphin's Wii games with no
  controls, since reap binds no Wii Remote. The rule for a setting with no default is the one `main` has, in the same words, so the two merge.
- **No line for Flycast, ARMSX2 and hakuX:** Flycast's scan has only a transparency, and the other two's have no key for it.
- **RetroArch only in the lines for the RP5:** the user asked for "retroarch config". Setting it for every app is offered.
- **Which button a core takes as A was read in the cores' source,** at the commits in `data/cores/`, since libretro's docs page for Mesen shows what the
  core does only with "Shift A/B/X/Y clockwise" on (off by default: `Libretro/libretro.cpp:596-600`). A is RetroArch's A in Mesen, Mesen-S, mGBA,
  Gambatte, PokeMini, Beetle VB and Snes9x. In Mupen64Plus-Next it's B, with the N64's B on Y
  (`emulate_game_controller_via_libretro.c:366-367`). In Genesis Plus GX, A, B and C are Y, B and A (`libretro.c:2953-2956`).

## Progress
- 2026-12-24 11:10 CST: the layout's lines checked on a fake RP5 with D1's config and sent to D1, with RetroArch's own menu for the overlay.
- 2026-12-24 11:13 CST: the setting built, with lines for RetroArch, Dolphin, PPSSPP and ES-DE, and by hand for melonDS and WatermelonDS. On the fake RP5
  `plan` lists `input_overlay_enable` and the four binds for each Nintendo core, and nothing the second time. Dolphin's four binds swap.
  Both suites, in six parts each: 1941 passed, 1 skipped, on 3.13 and on 3.11.
- 2026-12-24 11:15 CST: D1 has the lines and the commit, and applies both after the shader session (S3) has put its test changes on the RP5 back.

## Open / blocked
- On the RP5: the overlay gone, A east in a Nintendo game and south in another (check 17 in `docs/topics/devices.md`).
- The user's: the N64 and the Genesis, and the two defaults. In `tasks/backlog.md`.

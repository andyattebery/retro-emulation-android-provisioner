# Cemu (DS) for dual-screen devices, the standard Cemu for the rest

## Status: Done
Started: 2026-10-15 22:33 CDT · Updated: 2026-10-15 22:33 CDT
Nothing to build: the pack's only Cemu is Cemu (DS), so dual-screen devices already get it; the standard Cemu on single-screen devices is the user's `extra-apks/` matter.

## Goal

Since the pack's `v8.0.0` its one Cemu entry (`info.cemu.cemu`) is Cemu (DS), the dual-screen fork; the standard
Cemu is listed only in the pack's source list. The user (2026-10-15): "Cemu (DS) should be installed for dual screen
devices"; "there should be a dual-screen profile with the cemu (ds) override that the thor matches. get the
download location from https://raw.githubusercontent.com/RJNY/Obtainium-Emulation-Pack/refs/heads/main/src/applications.json".
So: two catalog apps for one package (`cemu`, the standard build from the source list; `cemu_ds`, the pack's
entry), a built-in `dual-screen` profile the Thor matches that picks `cemu_ds` for Wii U, and a second source
reap reads: the pack's `src/applications.json`, which lists every app the pack author tracks, the README-only ones
marked `meta.excludeFromExport`.

Follows `tasks/2026-10-15-pack-single-file.md` (merged as `fb38fff`), which installed the fork for every device.

## Decisions

- **The user, 2026-10-15:** a `dual-screen` profile with the Cemu (DS) override, matched by the Thor; the standard Cemu's
  download location comes from the pack's `src/applications.json`.

## Progress

- 2026-10-15 22:33 CDT: task file created; `applications.json` fetched into the scratchpad (untrusted) and summarised by script.

- 2026-10-15 22:34 CDT: facts for the design. `src/applications.json` (main and the `v8.0.1` tag are byte-identical, 42,023 bytes):
  79 Obtainium-format entries, 10 marked `meta.excludeFromExport` (the README-only apps: Cemu, two Dolphin builds,
  Eden Nightly, GameHub Lite pre-release, NetherSX2 Classic, O2P Tweaks, PXPlay, RetroArch AArch64, ThorTune); four
  ids appear twice (`info.cemu.cemu`, Dolphin, GameHub Lite, AetherSX2), so an id alone can't name an entry there.
  The standard Cemu: `SSimco/Cemu`, GitHub, `releaseTitleAsVersion`. reap already has a built-in-only
  `apps.<app>.source` (an Obtainium-format entry reap resolves through `entry_from_source`, used for Obtainium
  itself), so a README app is an existing mechanism, not a new one. `matches` ANDs a profile's keys and takes one
  model string; `resolve.py:52–56` refuses two matching built-in model profiles (configuration.md:31), so a
  `dual-screen` profile matched by the Thor's model collides with the empty `thor` profile unless that rule changes.
  `Pack.by_id` returns the first entry with an id.

- 2026-10-15 23:16 CDT: the user, told that the merged fix already installs Cemu (DS) for every device because the release pack
  has no other Cemu: "oh so nothing needs to be done then", and on the standard Cemu reaching single-screen devices
  only through `extra-apks/`: "that's fine for the regular version of cemu". Closed without a change. The design
  above (a `dual-screen` profile, the source list at the tag, the Obtainium link exception) stays here in case reap
  is ever asked to install the standard Cemu itself.

## Open / blocked

- Nothing.

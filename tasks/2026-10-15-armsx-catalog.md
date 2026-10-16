# armsx-catalog: ARMSX1–3 join the app catalog; ARMSX2 the default PS2 emulator

## Status: Done
Started: 2026-10-15 23:40 CDT · Updated: 2026-10-15 23:43 CDT
Catalog has 20 apps, `sony_playstation_2` runs on `armsx2`; docs, data and tests agree; whole suite
612 passed, 1 skipped on 3.13 and 3.11; committed on `armsx-catalog` with this file.

## Goal

The user's decision, 2026-10-15: "i want to keep them all. armsx2 should be the default for ps2".
`docs/topics/defaults.md` already lists `armsx1`, `armsx2` and `armsx3` in its apps table, but
`src/reap/data/defaults.yaml` lacks them. Add the three to the catalog, make `armsx2` the
`sony_playstation_2` default (NetherSX2 stays as an option), update the docs and the built-in data tests.
Run as a subagent; one commit on `armsx-catalog`, no merge.

## Decisions

- Catalog order: the three go after `pico8` and before `obtainium` in `defaults.yaml`, the order the
  defaults.md apps table already had them in. Both lists now match entry for entry.
- defaults.md gets a **PS2** bullet after the **DS** one, quoting the user's words, because the DS
  bullet records its user-decided default the same way and a bare table change would leave the PS2
  default with no reason.
- Tests: the catalog-count test becomes `..._of_20`. One test added,
  `test_ps2_runs_on_armsx2_and_nethersx2_stays_in_the_catalog`, the PS2 twin of the existing DS-default
  test; nothing else.
- spec.md is unchanged: feature 4 says only "a built-in default emulator", with no catalog count and
  no app named. No other doc counts the catalog or names NetherSX2 as the PS2 default (grep of docs/
  for `nethersx2`, `NetherSX2`, `catalog`, `17 apps`, `catalog of`). scanning.md's "20 apps" and
  settings.md's "of the 20 apps" count the Starting facts rows, not the catalog; left.

## Progress

- 2026-10-15 23:40 CDT: worktree `.claude/worktrees/armsx-catalog`, branch `armsx-catalog` from
  `main` fb38fff.
- ~2026-10-15 23:41 CDT: defaults.md: systems row `sony_playstation_2` → `armsx2`; apps table `nethersx2`
  → "none by default; an option for sony_playstation_2", `armsx2` → `sony_playstation_2`; PS2 bullet.
- 2026-10-15 23:42 CDT: defaults.yaml: `armsx1` (`com.nanodata.armsx`), `armsx2` (`com.armsx2`),
  `armsx3` (`com.armsx3`) added; PS2 default `armsx2`. Tests updated. `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`: 612 passed, 1 skipped each (baseline 611 + the new test).
- ~2026-10-15 23:43 CDT: script cross-check of defaults.md against defaults.yaml: 20 app rows, same keys
  in the same order, every `pack_id` equal, every systems cell equal to the systems that use the app;
  all 49 systems rows equal.

## Open / blocked

- install.md's grants row says the catalog's legacy-storage apps are "RetroArch and Pico8". ARMSX1–3
  are now in the catalog; their target SDK isn't recorded in docs and wasn't checked (no network). Their
  write permission stops at SDK 28 and ARMSX2/3 use all-files access, which points away from legacy
  storage, and reap decides grants from the APK and device at run time anyway. Unverified.
- defaults.md's "Experimental systems" bullet says PS3's default is "the app ES-DE can already launch";
  ES-DE's stored scan now also launches ARMSX3 (`com.armsx3`). Pre-existing, PS3 default unchanged; left.
- defaults.md says every pack id "comes from" v7.19.0; whether the ARMSX ids were in v7.19.0 wasn't
  checked (they are in v8.0.1). Pre-existing claim, since the table already listed them; left.

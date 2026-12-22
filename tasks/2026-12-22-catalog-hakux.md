# catalog-hakux: hakuX joins the app catalog as the default Xbox emulator

## Status: Done
Started: 2026-12-22 12:59 CST · Updated: 2026-12-22 13:07 CST
Catalog has 22 apps, `microsoft_xbox` runs on `hakux`, xemu stays as an option; docs, data and tests agree; whole
suite 1209 passed, 1 skipped on 3.14 and 3.11; committed on `claude/catalog-hakux-7747eb` with this file.

## Goal

The user's decision, 2026-12-22: "xbox should move to https://github.com/rfandango/hakuX". Add `hakux` to the
catalog (pack id `com.rfandango.haku_x`, in Obtainium Emulation Pack v9.0.0), make it the `microsoft_xbox`
default, and keep `xemu` in the catalog as the other Xbox choice. A worker thread of the gc-ps2-rp5 goal
(`plans/2026-12-22-gc-ps2-rp5.md`); one commit on `claude/catalog-hakux-7747eb`, no merge. Follows
`tasks/2026-10-15-armsx-catalog.md`.

## Decisions

- Catalog order: `hakux` goes right after `xemu` in `defaults.yaml` and in defaults.md's apps table.
- defaults.md's pack-id line said every id was checked against `v8.0.1`; hakuX's was checked against `v9.0.0`
  (by the orchestrator, 2026-12-22), so the line now says so. Whether hakuX is also in `v8.0.1` wasn't checked.
- defaults.md: "Experimental systems" bullet loses Xbox and its `X1-BOX` line; a new **Xbox** bullet after **PS2**
  quotes the user and says ES-DE launches hakuX as its second `xbox` command, so reap writes its label.
- Tests: `..._of_21` → `..._of_22`; one new test, `test_xbox_runs_on_hakux_and_xemu_stays_in_the_catalog`.
  Two other tests depended on xemu being the Xbox default and failed after the data change:
  - `test_settings_step.py::test_an_app_with_no_mapping_is_one_note` installed `xemu` and expected the "reap has no
    facts about its settings" note. That note is only for a wanted emulator (writing.md:193), and xemu is no
    longer one, so the test now installs `xendroid`, the Xbox 360 default. Not `hakux`, though it is unmapped too:
    the plan's I3 gives hakuX a mapping, which would break the test again. Behaviour is as documented.
  - `test_settings_wanted.py::test_frontend_changes_resolve_every_default_emulator_but_ps3` counted 14 systems
    whose wanted ES-DE command isn't ES-DE's default; now 15. Added one assertion that Xbox's label is
    `hakuX (Standalone)`.
- writing.md:450 "ES-DE's default for 35 of the 49 systems" → 34. Computed with `frontend_changes` on the built-in
  data with all 49 systems: 35 with `microsoft_xbox: xemu` (reproducing the doc), 34 with `hakux`.
- Found and left alone (grep of docs/, tests/, src/ for `xemu`, `x1box`, `X1-BOX`, `20 apps`, `21`):
  - scanning.md's Starting facts table (`Xemu (x1box)` row, "There are 20 apps") and settings.md:174 ("8 of the 20
    apps"): the earlier project's facts table, not the catalog; hakuX was never in it.
  - scanning.md:157 and :277 name Xemu's BIOS-image picker as an example of a file place: a fact about Xemu, still
    true.
  - writing.md:370 lists Xemu among the earlier project's apps with no hotkey keys: a historical fact about Xemu.
  - test_validate.py:122 uses `com.izzy2lost.x1box` only as a valid package-name example.
  - `esde.scan.json` still lists `X1-BOX`: it's ES-DE's own data.

## Progress

- 2026-12-22 12:59 CST: worktree `.claude/worktrees/catalog-hakux-7747eb`, branch `claude/catalog-hakux-7747eb`
  at 9a34a4a.
- ~2026-12-22 13:00 CST: defaults.md and writing.md edited; defaults.yaml: `hakux` added, Xbox default `hakux`;
  tests updated as in Decisions. `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`: 1209 passed,
  1 skipped each (baseline 1208 + the new test).
- 2026-12-22 13:01 CST: script cross-check of defaults.md against defaults.yaml: 49 systems rows and 22 app rows,
  same keys in the same order, every system's emulator and core equal, every `pack_id` and `package` equal, every
  app's systems cell equal to the systems that use it ("none …" for the unused, "the 33 RetroArch systems").
- 2026-12-22 13:07 CST: the session was cut off before the commit; the edits were intact. Dropped a backlog line that
  repeated R4/I3, and moved the no-mapping test from `hakux` to `xendroid`; both suites run again, same counts.

## Open / blocked

- hakuX has no stored scan, mapping or Starting facts row, so an installed hakuX gets "hakux: reap has no facts
  about its settings" and no settings (xemu was in the same state). The plan's R4 and I3 cover it, so it has no
  backlog line.

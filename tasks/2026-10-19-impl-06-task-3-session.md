# impl-06 Task 3: the probe session, var/probes/, the comparison, `reap-scan models probe` and `accept`

## Status: Done
Started: 2026-10-19 11:53 CDT · Updated: 2026-10-19 12:09 CDT
The session, `var/probes/`, the comparison and `reap-scan models probe`/`accept` built, documented and committed;
871 passed, 1 skipped on 3.13 and 3.11. Awaiting review.

## Goal
Task 3 of impl-06 (brief: `.superpowers/sdd/impl-06-model-probe/task-3-brief.md`): the interactive probe
session in `reap.scan.models` (`Session`, `probe`, `write_session`, `latest_session`, `compare_controller`) on
Task 2's parsers; the session's folder under `var/probes/<profile>-<date>/`; `reap-scan models probe [-d DEVICE]`
and `reap-scan models accept MODEL` in `scan/cli.py`; scanning.md's probe section and Running it, and
architecture.md's rows.

## Decisions
Carried by the brief and the controller (not re-decided): the pad re-read after the hand flip and after each
`settings put`, polling up to 10 s for a js node; the capture `timeout 5 getevent /dev/input/<event> || true`
starts when the slot's prompt returns; the restore puts back the `after` value in a `finally` (R5); an abort
writes nothing and exits 1; no switch → one arrangement named `xbox`, "which arrangement" never asked; more
than one changed key → "which key is the switch? [1-N]"; a key on one side of the flip only is never the
switch, a warning instead; `InputNode` gains `js`; R3: the layout file's path prefixes `signal_from`'s
warnings; `accept` refuses a model with no built-in profile; an unreadable session file says "probe again".

Made here, where the brief is silent (each flagged in the report):
- **"Until a js node is back" means the node list changed and as many js nodes are listed again.** Right after a
  `settings put` the old node is still listed (the pad takes ~1.5 s to re-enumerate), so "a js node is present"
  would take the old pad. The first cut broke on "changed and any js node", which the several-nodes test showed
  wrong: with a second js device, the moment the pad is gone still lists one js node (the other device). A pad
  that never re-enumerates is taken as it is after the 10 s (the C4 ruling's "slower session").
- **With several js nodes, the question is asked at every pad read** (first read, after the hand flip, after the
  put): the pad's identity changes with the arrangement, so the first answer can't be matched to the new node.
- **Every refusal inside the probe carries what was read** (`Refused(message, folder, raw)`), and the CLI writes
  `raw/` only (`write_refused`), not just for the dumpsys one: the no-js-node text is as worth reading. getprop
  that can't make a `Probed` is a plain `ScanError` (no folder: no model to name it by).
- **`.kl` files keep their device file name** (`Vendor_2022_Product_3001.kl`), unnumbered, for every pad read:
  the name already says which pad, and the same path is the same file.
- **The session folder is built beside its place and swapped in** (`.<name>.tmp`, then `os.replace`), so a
  same-day re-probe replaces it whole and a crash mid-write leaves the old one.
- **A warning from `signal_from` is prefixed `<arrangement> <slot>: <layout path>: `** (R3 plus the slot, which a
  warning is useless without).
- **Polls use a module-level `sleep`**, as `reap.cores.sideload` does, so tests patch it.
- **The CLI reads `profiles.yaml` from the data folder with `yaml`, not `load_builtin`:** the brief's CLI tests copy
  only `profiles.yaml` in, and `accept` has to work while a models file `load_builtin` would refuse is present.
- **`probe` writes the session, then compares:** an unreadable stored file (load_controller's error) exits 1 after
  the four minutes of presses are safe on disk. Output order: `wrote <folder>`, `warning: …` lines, the comparison.
- **A model with no built-in profile isn't compared:** "accept would store them" would contradict the warning.
- **`accept` on a refused probe's folder** (raw only) says `<folder> has no facts.json, since its probe was refused;
  probe again`. `latest_session` stays by name, as the brief says, so it doesn't fall back to an older session.
- **`-d` takes the ADB connection id only** (the controller's scope for the small chooser in `reap.scan`), not
  `reap`'s serial-or-profile-name choice, which lives in layer 7.
- **The default `ask` is `input(prompt + " ")`**, so scripted prompts stay exactly the brief's text.

## Progress
- 2026-10-19 12:00 CDT: session tests written in `tests/test_scan_models.py` (the brief's seven plus: an empty
  capture answered n, both refusals, the unknown model's slug, the unmapped scancode's warning, `choose_device`);
  the `Nova` fake re-enumerates its pad after each change (old node listed twice more, then gone once). RED:
  `uv run pytest -q tests/test_scan_models.py` → `ImportError: cannot import name 'Refused'`, as expected.
- 2026-10-19 12:01 CDT: `InputNode.js`, `Session`, `Refused`, `probe`, `write_session`, `write_refused`,
  `latest_session`, `compare_controller`, `choose_device` in `src/reap/scan/models.py`. GREEN: 34 passed. Checked the
  main test pins the poll: with `POLLS = 1` it fails (the stale node's event6 has no dumpsys block).
- 2026-10-19 12:04 CDT: CLI tests in `tests/test_scan_cli.py` (the brief's six plus: a session file edited by
  hand, a refused probe's raw folder, `-d` among two devices). RED: `uv run pytest -q tests/test_scan_cli.py` →
  9 failed, `TypeError: main() got an unexpected keyword argument 'adb'`. `models` part implemented
  (`_models`, `_probe`, `_accept_model`); GREEN: 26 passed.
- 2026-10-19 12:08 CDT: docs: scanning.md's "The model probe" rewritten as built (steps, "The files", the
  comparison, `accept`'s refusals, "The facts" schema table), Running it's two rows, the workspace line and the
  exit codes; architecture.md's `scan/models.py` and `scan/cli.py` rows, the diagram and the `reap.scan` row
  (`data/models/<profile>.json`), the maintainer-CLI seam row and a model-probe seam row.
- 2026-10-19 12:09 CDT: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` → 871 passed, 1
  skipped each (849 + 22). Self-review read: renamed `compare_controller`'s helper off `field` (shadowed the
  dataclasses import); two doc claims narrowed (an unmapped code leaves that part `null`, not the slot; Ctrl-C
  stops anywhere). Committed with the brief's subject line.

## Open / blocked
- architecture.md's `reap.appdata` rows (module table, revision-2 table) don't name `data/models/` or
  `save_controller`; Task 1's gap, outside this brief's list. Left for Task 4's docs, which own `data/models/`.
- Not run on a device: the formats are Task 2's fixtures (Android's, not captures). The Nova probe is the check.

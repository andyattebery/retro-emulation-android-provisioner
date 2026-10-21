# The probe takes `--slots`, and a switch key that appears from nothing

## Status: Done
Started: 2026-10-20 18:19 CDT · Updated: 2026-10-20 20:41 CDT
`--slots`, the named-arrangement prompts, the no-hands path with stored facts, and the streamed capture that ends on
the press built; 894 passed, 1 skipped on both Pythons. The user ran `--slots l2,r2` on the Nova and accepted; committed on "commit".

## Goal
The user, 2026-10-20, after I ran trigger captures by hand on the Nova: "the solution here isn't you doing this ad-hoc.
its making the probe be able to only probe a few inputs". `reap-scan models probe --slots l2,r2` probes only the
named slots in each arrangement and fills the rest (and the labels) from the stored facts; refused when there are
none. With it, the backlog's pristine-device gap: a flip that writes the switch key from nothing (no value before)
gets one more flip asked for, so the key's other value is read. Then the user runs `--slots l2,r2` on the Nova and
`accept`s, which settles the trigger question in `rp-nova.json` rather than in my scratchpad.

## Decisions
- **`--slots` fills the other slots and the labels from the stored facts** (`stored_for(profile)` → `load_controller`),
  refused when there are none or when they lack an arrangement the device has; the switch is still read by a flip,
  since the probe needs it to reach both arrangements.
- **Prompts name the arrangement** (user): the current one is asked (or read off the pad from stored facts), then
  "set the controller style to <other>"; with a stored switch nothing is asked (user: "the mode can be changed over
  adb too").
- **The capture is a stream, closed on the complete press** (user: a fixed wait "is bad"); the completion rule and
  the notification mechanism are the earlier project's findings, cited as such, not its design (memory
  `reference-projects-not-patterns`). Not taken: its 80 % extreme threshold (reap keeps a third, with the axis
  back within an eighth), its 120 s give-up (15 s here, then "nothing?"), its per-kind prompts (reap's slot decides
  nothing about the kind: a trigger may send a key, an axis or both).
- **A change that writes the switch key from nothing** (every changed key absent before) asks for one more flip and
  reads the key's other value against the tables after the first flip; `now` is still asked. The alternative, taking
  the absent side as a value, has no value to put back.
- **The test fixture's double flip:** a second change before any read keeps the first change's stale `/proc` reads
  rather than overwriting them, since a pad that re-enumerates twice is listed in its last state once the stale
  reads are gone; the fixture's layout gains `key 312 BUTTON_L2`/`key 313 BUTTON_R2`, which the real `Generic.kl` has.

## Progress
- 2026-10-20 18:19 CDT — task file created; `probe()`, the CLI's `_probe`, the session tests' fixture and scanning.md's
  probe section read.

- 2026-10-20 18:23 CDT — built: `probe(..., slots, stored_for)` and `_Probe.arrangement(only, fill)`; the second-flip rule
  in `switch()`; `--slots` in `scan/cli.py` with `_slots` validation; four session tests and one CLI test; scanning.md
  (step 3's rule, the `--slots` paragraph, the command table); the backlog's pristine-device line removed (fixed).
  890 passed, 1 skipped on 3.13 and 3.11.

- 2026-10-20 19:25 CDT — the user: the prompt "should say what to change the controller mode to, not just flip it",
  and "the mode can be changed over adb too". Built: the probe asks which arrangement the style is in now first
  (or reads it off the pad when the stored facts' pads differ), then says "set the controller style to <other>";
  the from-nothing rule says "set the controller style back to <now>"; with stored facts that hold the switch
  nothing is asked and nothing is changed by hand: the probe puts the other arrangement itself and restores, so
  `--slots` is presses only. The one-arrangement case still answers `n` (named `xbox`). The unreachable
  "stored facts have no <name> arrangement" refusal and its test removed. scanning.md's steps 3, 4 and 6 and the
  `--slots` paragraph updated. 889 passed, 1 skipped on 3.13 and 3.11.

- 2026-10-20 20:09 CDT — the user: "a hard 5 second wait for each button when you can detect a button press is bad",
  then named `retro-emulation-scripts/src/handheld/pad_discovery.py` ("this actually does it better"); read it and
  its transport's `stream` for mechanisms only: open the reader before posting the prompt, read `getevent` line by
  line (a line arrives within 0.1 s over a plain pipe, measured 2026-09-20), a press is a key down and its own up,
  an axis is complete only once back at rest (else its release answers the next prompt), `pkill -x getevent` after
  closing the pipe, the instruction posted as a handset notification (`cmd notification post`). Built:
  `AdbDevice.stream(command, seconds)` (Popen under the device's `timeout`, terminated on close; `Adb(spawner=)` for
  tests; `DeviceLike.stream`; `FakeDevice.stream` recording how many lines a reader took); the capture as a stream
  closed by `_complete` (key up / axis back within an eighth of its range), no Enter, 15 s give-up, the handset
  notification with one warning when `cmd notification` fails, a repeated slot refused twice then kept with a
  warning; scanning.md's step 4 rewritten. Tests: stream in test_adb; early stop, trigger completion, the repeat
  refusal, no-notification in test_scan_models; the abort tests now stop with a KeyboardInterrupt raised from the
  stream. 894 passed, 1 skipped on 3.13 and 3.11.

- 2026-10-20 20:39 CDT — the user ran it ("done"): session `var/probes/rp-nova-2026-10-20`, no warnings, the four captures 19–23
  lines each (one pull, ended on the release), no prompt but the presses; `accept rp-nova` wrote `key: 104`/`105`
  beside the axes in both arrangements and reap's fingerprint and date. An earlier `-aborted` folder from a first
  attempt sits beside it. Backlog: the RetroArch triggers line becomes an RP5/Thor line; the Nova-probe line
  removed; devices.md's "Probed by reap" and trigger paragraphs and the spec's Status updated.

- 2026-10-20 20:41 CDT — committed on "commit".

## Open / blocked
- Nothing. The RP5/Thor triggers line is in tasks/backlog.md.

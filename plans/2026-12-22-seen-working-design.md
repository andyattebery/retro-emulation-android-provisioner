# Seen working: which settings someone saw take effect

**Status:** dropped by the user, 2026-12-23. Not to be built. The user: "its manual and idk what value its providing [...] what is
the app going to do differently if the settings don't take". Nothing: the record changed nothing reap does. A setting that doesn't
take is found by trying it once on a device, and then its mapping or encoder is fixed, which `docs/topics/devices.md`'s checks
already cover. What follows is the design as it was proposed.

## Why

reap reads each file back after writing it. That shows the value landed, not that the app uses it. In the earlier project,
shader files were written, read back and reported as applied for four days, and none ever loaded.

## What you'd see

You run one command per app, with the device connected and the app set up:

```
$ reap-scan apps seen flycast
Flycast v2.7 on rp5. For each: y = it works, n = it doesn't, Enter = skip.
  hotkeys.menu          Select + X opens the menu?               y
  hotkeys.fast_forward  Select + R2 speeds the game up?          n
  face buttons          A south, B east, X west, Y north?        y
Recorded 2 in flycast.yaml. Didn't work: hotkeys.fast_forward. That isn't recorded; it needs a fix.
```

It adds one line to the mapping:

```yaml
seen: [{"on": "v2.7", "model": "rp5", "date": "2026-12-23", "settings": ["binds", "hotkeys.menu"]}]
```

And the scan says where that leaves the app, on every later release:

```
$ reap-scan apps scan flycast
Seen working on v2.7 (rp5, 2026-12-23), older than this release: binds, hotkeys.menu
Never seen working: hotkeys.save_state, hotkeys.load_state, hotkeys.fast_forward, hotkeys.exit
```

## Who writes it

A command, from your answers. The version, model and date are read from the device, not typed. That is the user's rule of the same
day for what an app can't do: a scanner writes it, or it comes from someone using the app. A record an agent could type is what
filled the earlier project's store with claims nobody had checked.

## Schema

`seen` is a list in `data/apps/<app>.yaml`, one entry for each time you ran the command:

| field | holds | checked |
|---|---|---|
| `on` | the app's version name | read from the device |
| `model` | the built-in model profile | a profile reap has |
| `date` | the day | `YYYY-MM-DD` |
| `settings` | what worked: settings the mapping has a line for, by file or by hand, and `binds` for the buttons | each must be in the mapping, or it doesn't load. For an app set wholly by hand (DuckStation), any of reap's settings |

A setting in several entries counts from the newest. The command drops an entry once newer ones cover all of it.

## Approaches

- **A command that asks you, writing to the mapping** (the user's choice, 2026-12-22): costs a command, much like the controller probe.
- **Typed into the mapping by hand:** no command, and nothing to say it was ever looked at.
- **reap records it alone,** from a value still being there after the app ran: turned down on 2026-12-22. The shader files were still
  there too.

## What changes where

| file | change |
|---|---|
| `appdata/mapping.py` | the `seen` entries: read, checked and written as `reviewed` is |
| `scan/` | the command: which settings to ask about, in the words `plan` uses for them |
| `scan/compare.py` | the two lines in the report. They never make a scan fail |
| docs | `spec.md` feature 13; `scanning.md`, the mapping's fields, the commands and the report; `devices.md`, whose checks 19, 20, 27, 34 and 42 can point here for their results |

**Tests,** each for a fault it would catch: an entry naming a setting the mapping doesn't have loads anyway; a "no" gets recorded as
working; a newer release still reads as seen.

On the RP5 it would ask about 36 settings over eight apps. That run tries each app's hotkeys and controls anyway, so this takes the
place of writing the results up by hand. Nothing asks you to run it again: a newer release only shows as not seen yet.

## Enforced, or convention

| | |
|---|---|
| the version, model and date are true | **enforced**: read from the device |
| the settings named exist | **enforced**: the mapping doesn't load otherwise |
| you really looked before answering | **on trust** |
| a record is dropped when reap changes how it writes that setting | **on trust**: whoever changes the line removes the entry. reap can't tell |

## Not in this

Anything in `reap plan`, and any rule that a setting must be seen before a release is accepted.

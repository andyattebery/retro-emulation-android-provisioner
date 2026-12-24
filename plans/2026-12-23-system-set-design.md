# A named set of systems, picked by the chipset: design view

Approved by the user on 2026-12-23: option D, the same set on the 8 Gen 2 models, and the name `up-to-sixth-gen`.

**The request.** The user, 2026-12-23: "a profile or whatever is it called for the rp5 that doesn't install those other
emulators". Today a config writes `systems.<system>.enabled: true` 41 times to get the GameCube/PS2-era systems.

**The recommendation.** reap ships a named set of the 41 systems. A new key, `system_set`, says which set a device gets.
The built-in Snapdragon 865 profile picks that set, so an RP5 needs no config line. One line changes or removes it.

## 1. What exists

| fact | where |
|---|---|
| 49 systems, each `enabled: false`, with an emulator and, on RetroArch, a core | `src/reap/data/defaults.yaml:34-83` |
| 41 of them are the era. They run on 8 emulators and 24 cores; Obtainium, always installed, makes nine apps | counted from that file |
| the other 8 systems bring 7 more emulators: Azahar, Cemu, Eden, Vita3K, aPS3e, Xendroid, Pico8. The eighth, Wii, runs on Dolphin | the same |
| an app is installed when an enabled system runs on it, or by `install: true` | `src/reap/install/wanted.py:46-49` |
| the cores, ROM folders and ES-DE entries follow the same `enabled` | `src/reap/cores/plan.py:27-28`, `src/reap/settings/scoped.py:44` |
| seven tiers; any of yours beats any built-in one | `docs/topics/configuration.md:13-27`, `src/reap/config/resolve.py:48-68` |
| there is no "unset": a lower tier's value goes only by setting another | `docs/topics/configuration.md:86` |
| `systems` is a map because a list can only be replaced whole | `docs/topics/configuration.md:89` |
| two chipset families: the 865 (RP5) and the 8 Gen 2 (Nova, Thor, Pocket DMG) | `src/reap/data/defaults.yaml:26-32`, `docs/topics/defaults.md:225-226` |
| tier 2 works in code and holds nothing: there is no built-in chipset profile | `src/reap/config/resolve.py:15-21,57-60`, `docs/topics/defaults.md:249` |
| the four model profiles match a model and set nothing but its probed facts | `src/reap/data/profiles.yaml:4-12` |
| with no `config.yaml`, reap installs only Obtainium and your extra APKs | `docs/topics/cli.md:64` |

## 2. Where "these systems are on" could live

| | A. chipset profile lists them | B. RP5's model profile lists them | C. a named set, picked in your config | **D. a named set, picked by the chipset profile** |
|---|---|---|---|---|
| you type, RP5 | nothing | nothing | `system_set: up-to-sixth-gen` | nothing |
| `config show`, one system | `built-in chipset profile "snapdragon-865"` | `built-in model profile "rp5"` | `system set "up-to-sixth-gen"` | the same as C |
| who picked it | the same row | the same row | the `system_set` row: `config.yaml top level` | the `system_set` row: `built-in chipset profile "snapdragon-865"` |
| only SNES, on an RP5 | 40 lines of `enabled: false` | the same 40 lines | one `enabled: true` | `system_set: none` and one `enabled: true` |
| Nova, Thor, Pocket DMG | nothing, or a second copy of the list | nothing, or three more copies | the same one line | the same one line, or a pick of their own (decision 2) |
| another handheld with an 865 | gets the systems | gets nothing | the same one line | gets the systems |
| an unknown chipset | nothing | nothing | the same one line | the same one line |

**D is the better design.**
- What a chip can run belongs to the chip, as the display design's resolution ceilings do. So not B.
- Which systems make up the era is one fact, the same on every device. So it is written once and named, not copied into
  each profile that wants it. So not A.
- A name can be swapped or set to `none` in one line. Forty booleans can't, since nothing unsets.
- It holds C whole: any config, on any device, can pick the set itself.

**Its cost.** A new key, a new kind of built-in data, and a rule for where the set sits among the tiers. The larger one is
in behaviour: reap goes from installing no emulator until asked to installing eight on an RP5 with no config at all.
`plan` still lists them all before `apply`. An RP5 config written for a few systems would now get all 41, until it says
`system_set: none`.

**Considered and dropped**
- **A level on each system** (`level: 6`) and a config that says "up to 6". Hardware generation doesn't give the 41: DS and
  PSP are the Wii's generation, and Xbox is the GameCube's. The number would be an invented one, with the list hidden in it.
- **`enabled: true` for the 41 in the built-in defaults.** An unknown, weaker chip would get PS2 and Xbox emulators.
- **reading copy-library's preset.** Section 5.

## 3. How a set works

```yaml
# defaults.yaml
system_set: none

# system_sets.yaml, a new file: a set isn't a config key, so it isn't in a tier
up-to-sixth-gen:
  description: Everything up to the GameCube, PS2 and Xbox, with the DS and PSP
  systems: [arcade_finalburnneo, …]      # 41

# profiles.yaml
  - name: snapdragon-865
    match: {chipset: snapdragon_865}
    system_set: up-to-sixth-gen
```

1. **The pick** is one value, `system_set`, merged through the seven tiers like any other. `none` picks nothing and is the
   neutral default.
2. **The set** then turns its systems on, above the built-in tiers and below yours. It only turns systems on.
3. **Your own `systems.<system>.enabled`, at any of your tiers, beats the set,** whichever tier picked it:
   `system_set` for the bulk, a line for each exception.
4. A set changes `enabled` alone. Emulators, cores and settings merge as they do today.

One set ships. Sets are built-in only: your config picks one but can't define one, since `systems:` in a profile
already does that. An unknown name is an error that suggests the closest one.

`reap config show`, an RP5 with no config:

```
system_set                          up-to-sixth-gen  built-in chipset profile "snapdragon-865"
systems.nintendo_gamecube.emulator  dolphin             built-in defaults
systems.nintendo_gamecube.enabled   true                system set "up-to-sixth-gen"
systems.nintendo_switch.enabled     false               built-in defaults
```

`reap doctor` counts the systems `config.yaml` enables and says "nothing enabled" with no config
(`src/reap/commands/doctor.py:49-52`). That becomes untrue, so its line changes too.

## 4. Beside the display design

The display design adds two chipset profiles in plan 4, `snapdragon-865` and `snapdragon-8-gen-2`
(`plans/2026-12-22-display-first-pieces-design.md:286-303`). This is the same profile, by the same name: this work creates
it with one line, `system_set`, and plan 4 adds its `settings:` and `apps:` to it. One profile for each chipset family,
one key for each thing it says. Both profiles are created here, since decision 2 gives the 8 Gen 2 the same set.

They don't touch in code: a set changes `enabled`, and the display rules read settings.

## 5. Beside copy-library's preset

copy-library's `up-to-gamecube-ps2` is the same 41 systems and PICO-8, which it takes from the preset it extends
(`tasks/2026-12-22-copy-library-facts.md`, C2). It says which games to copy; reap's says which emulators to install.

- **Not the same name:** the user named this one `up-to-sixth-gen` (decision 3).
- **Not read from it:** copy-library has no remote and needs Python 3.12 (the same file, section 1 and R7), and reap runs on
  3.11. The list is reap's own data, as `folders.json` is.
- Nothing checks that the two lists agree. The one difference today is PICO-8, whose games would have no emulator.

## 6. Decisions

The user, 2026-12-23, on selection cards:

| # | question | recommended | the user's answer |
|---|---|---|---|
| 1 | Where the systems are turned on | D, the chipset profile picks a named set | D |
| 2 | What the 8 Gen 2 models (Nova, Thor, Pocket DMG) get with no config | the same set: that chip should run whatever the 865 does, and an empty config then means the same on all four target models | the same 41 systems |
| 3 | The set's name | `up-to-gamecube-ps2`, copy-library's name | `up-to-sixth-gen`, their own |

**Mine:** the key's name, `system_set`; `none` as its neutral default; sets built-in only; one set to start with. The DS and PSP are
a generation later than the name says, so the set's description names them.

## Not checked

That an 865 runs all 41 well. No one has measured it; the display design's ceilings for it (Dolphin and ARMSX2 at 1x) are
called unmeasured too. The RP5 run is what will show it.

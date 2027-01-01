# Secrets by name (piece 1 of the ES-DE settings design)

## Status: In progress
Started: 2026-12-31 21:45 CST · Updated: 2026-12-31 22:03 CST
Docs and the plan are written. The plan is in pre-flight on a scratch copy; nothing is in the code yet.

## Goal

Build row 1 of `plans/2026-12-31-esde-settings-design.md`, "The pieces, in build order": a secret key takes a name in the
config and never the value, for any app's secret key. The account block (piece 2) is not part of it. Plan:
`plans/2026-12-31-secrets-by-name.md`.

Case set (counted from the stored scans, 2026-12-31): 38 secret keys in 8 apps. Every one is of type `string` or `path`,
so a looked-up value is always text. 29 are in files adb can write: RetroArch 12 (`retroarch.cfg`), Dolphin 6
(`Dolphin.ini`, `RetroAchievements.ini`), PPSSPP 5 (`ppsspp.ini`), ES-DE 3 (`es_settings.xml`), Flycast 3 (`emu.cfg`). 9 are
in private storage: WatermelonDS 5, melonDS 3, ARMSX2 1; two of those have a name on screen (the DS nicknames), so they
are by hand, and the rest are a note. Three formats hold a writable one: `retroarch_cfg`, `ini`, `es_settings_xml`.

## Decisions

- **The code that looks a secret up is `reap.secrets`, layer 3.** It needs `reap.config` (layer 2) for the forms, for splitting a
  command line and for reading YAML without quoting it, and the settings and Obtainium steps (layer 5) and the commands
  (layer 7) need it. What a config may say (`reap.config.secrets`) stays in `reap.config`, which checks it.
- **`secrets.yaml` is read as it is typed:** `0123` and `yes` are text there, since every value is. So nobody has to quote a PIN.
  A list, a map, or a name with nothing after it is refused, by its line number.
- **A `command:` gets no input and what it says on standard error is dropped.** reap can't tell a prompt from a secret there. A
  password manager that asks does so on the terminal itself, as ssh does for the copy tool. The error gives the exit code and
  says to run it yourself.
- **What a stopped run left is listed by `plan` and removed by `apply`,** before anything else. `apply` runs no step when `plan`
  has no changes, so a leftover beside a file that is already right would otherwise stay for good. Same for an original that
  still holds a value: `plan` lists it, `apply` empties it.
- **`netplay_nickname` stays as it is, not a secret.** It is the name RetroArch shows to everyone in a netplay lobby. Marking it
  would force a name in `secrets.yaml` for something nobody hides. The older backlog question ends here.

## Progress

- 2026-12-31 21:45 CST: read the design, its task file, `docs/spec.md`, `docs/architecture.md`, and the settings, config, adb and
  command code. Suite on the untouched branch, Python 3.13: 3661 passed, 1 skipped.
- 2026-12-31 21:55 CST: told the theme thread (piece 3) which files this changes.
- 2026-12-31 22:03 CST: docs changed first (`bdc0970`). The code was worked out on a scratch copy and cut into three tasks, each of which passes the suite
  on both Pythons alone (3709, 3724, 3742 tests), and the plan carries them as patches (`9fa97f7`). A trial on the simulated
  handheld with each form behaves as the design says. A pre-flight by a fresh agent is running.

## Open / blocked

- Nothing.

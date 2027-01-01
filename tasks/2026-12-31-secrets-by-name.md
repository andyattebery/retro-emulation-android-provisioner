# Secrets by name (piece 1 of the ES-DE settings design)

## Status: Done
Started: 2026-12-31 21:45 CST · Updated: 2026-12-31 22:49 CST
Built, reviewed and fixed on `claude/wizardly-germain-ee6c8f`; the orchestration session merges it. No handheld has shown it.

## Goal

Build row 1 of `plans/2026-12-31-esde-settings-design.md`, "The pieces, in build order": a secret key takes a name in the
config and never the value, for any app's secret key. The account block (piece 2) is not part of it. Plan:
`plans/2026-12-31-secrets-by-name.md`.

Case set (counted from the stored scans, 2026-12-31): 38 secret keys in 8 apps. Every one is of type `string` or `path`,
so a looked-up value is always text. (The review made it 39: RetroArch's `video_stream_url`.) 29 are in files adb can write: RetroArch 12 (`retroarch.cfg`), Dolphin 6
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
- **An unknown name in `config.yaml` is shown only where it has a value and holds no `:` or `=`,** and a value without quotes may not run over
  two lines. Why: one missing space or one indent too many makes a password a name, or the end of the value above it, and both were printed.
  The cost: a name with nothing after it is told by its place and the closest known one, and a long unquoted value on two lines has to be quoted.
- **`secret:<the password itself>` still prints,** as a name does. The design has names printed; the backlog has the line.

## Progress

- 2026-12-31 21:45 CST: read the design, its task file, `docs/spec.md`, `docs/architecture.md`, and the settings, config, adb and
  command code. Suite on the untouched branch, Python 3.13: 3661 passed, 1 skipped.
- 2026-12-31 21:55 CST: told the theme thread (piece 3) which files this changes.
- 2026-12-31 22:03 CST: docs changed first (`bdc0970`). The code was worked out on a scratch copy and cut into three tasks, each of which passes the suite
  on both Pythons alone (3709, 3724, 3742 tests), and the plan carries them as patches (`9fa97f7`). A trial on the simulated
  handheld with each form behaves as the design says. A pre-flight by a fresh agent is running.

- ~2026-12-31 22:20 CST: **pre-flight** (an Opus agent on a scratch copy) came back with three defects, all fixed in the plan with tests: a
  `secrets.yaml` that is a link to a file git tracks was read; a copy left beside a core's own file wasn't found; `!x y` and `&x y` without quotes
  were cut to `y`.
- ~2026-12-31 22:35 CST: **built** by one Opus agent, three commits. It changed two things, with tests: `{cheevos_password:hunter2}` printed the
  password as an unknown key, and `none` still gave a note for a private key with no name.
- ~2026-12-31 23:00 CST: **reviewed** by a fresh Opus agent, which injected 264 faults into an `apply` (each device call failing, lost, interrupted or
  killed) and tried some 65 mistakes in `config.yaml` and 27 in `secrets.yaml`. Once a secret was looked up, none got out. What it found, and what became of it:
  1. RetroArch saves the stream key a second time, in `video_stream_url` (`record/record_driver.c:418`, `configuration.c:1655` at v1.22.2, read again
     here): the original kept it and `plan` printed it. The scanner's rule has it now, and RetroArch was accepted again at the same release;
  2. slips that make a password a YAML name were printed: not any more (see Decisions);
  3. a line indented too far became the end of the value above, was printed and was written: refused;
  4. four doc sentences said more than the code does: mended;
  5. two `apply`s at once on one device disturb each other: the docs say not to, and the backlog has the lock;
  6. a `#` in a PPSSPP value, from before this piece, and smaller ones: in the backlog.
- 2026-12-31 22:49 CST: both suites on this branch: 3762 passed, 1 skipped. `reap plan`, `apply`, `config show` and `doctor` on the simulated handheld with
  each form, made-up values:

  | the config says | `plan` | `apply` | afterwards |
  |---|---|---|---|
  | `secret:`, `env:` or `command:` | `(another) -> (secret)`, exit 2 | writes it, exit 0 | a second `plan` is quiet, `config show` prints the name, `doctor` says ok and runs no command |
  | `none` | no line for the key | leaves the app's own | the same |
  | a name that isn't there, a variable not set, a command that fails | a problem with the key and where reap looked, exit 1 | fails that key, writes the others, exit 1 | `doctor` says the first two; a failing command it can't know |
  | the value itself | refused, with how to move it, exit 1 | the same | the same |

  In none of them was either password in anything printed, in a command sent to the device, in `var/` or in a file left behind.
- 2026-12-31 22:49 CST: **joined with `main`** (`54e45ac`, with piece 3) in a scratch copy, since merging needs the user's word: four files conflict, each settled by
  keeping both sides. The joined tree: 3840 passed, 1 skipped on both Pythons (3762 and piece 3's 78), and a config with a theme and an account does
  both. The settled files are in the sessions' shared notes folder, `secrets-by-name-merge/`.

## Review of the whole (end of the run)

- **Names:** `secret:`/`env:`/`command:`/`none`, `secrets.yaml`, `(absent)`/`(empty)`/`(another)`/`(secret)`, "a copy that a stopped run left" are the same in
  the code, its messages and the docs.
- **Structure:** the forms are in `reap.config.secrets`, the look-up in `reap.secrets`, the copy on its way in `reap.device.staged`, what earlier runs left in
  `reap.settings.kept`; `docs/architecture.md` has each. No app is named in any of them.
- **Leftovers:** three older backlog lines are gone and two are trimmed; ten new ones, under "From secrets by name".
- **Goal:** row 1 of the design's build order is met. `handed_over` is called by nothing, as it asks. `accounts:` isn't built.

## Open / blocked

- Nothing here. Not seen: a real device, a real password manager, Windows.

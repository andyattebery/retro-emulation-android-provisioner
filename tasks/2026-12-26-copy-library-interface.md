# copy-library's interface for reap: the input to the library copy's piece 2

## Status: Done
Started: 2026-12-26 00:37 CST · Updated: 2026-12-26 11:09 CST
The interface is written down as copy-library's build thread reported it. The five changes are in copy-library's
`main` at `0de4295` (pushed); reap's piece 2 is being built on `claude/mystifying-torvalds-b3eff5`.

## Goal
Keep, in reap, the exact command, report, refusals and exit codes that copy-library's branch gives, so the thread that
builds the library copy's piece 2 (`plans/2026-12-25-library-copy-design.md`) starts from the facts and not from the
design's sketch. This is that thread's report, saved as it came; nothing here was run or read by the orchestration
session. The authority is the other repository: `docs/report.md` on its branch.

## Decisions
- Saved in `tasks/`, not `docs/`: it describes another repository's unmerged branch, not a current fact of reap.
- Where this differs from the design's sketch, this is what was built (see "Where it differs").

## Progress
- 2026-12-26 00:37 CST: written from the report of copy-library's build thread (`local_24c67c9a-…`).
- 2026-12-26 10:43 CST: its thread reported the branch merged into copy-library's `main` on the user's word; the lines above that
  said "not merged" are corrected.

## Open / blocked
- Nothing blocks piece 2: the five changes are in copy-library's `main` at `0de4295`, a fast-forward from `6dd7008`
  on the user's "Merge them", and pushed on their word. `copy-library` is not on the PATH of a plain shell; main's version runs
  from any folder as `uv run --project ~/Projects/retro-emulation-library-copy copy-library`, which is what
  `library.command` would hold on this machine.
- One decision is the user's, in that repository, and does not block piece 2: whether a copy, or a report, should be
  refused outright when every source folder is missing.
- Not verified by anyone: anything on a real handheld or the real library. So not the device's own tools and shell for
  the new scripts (`find -path`, `du` on several paths, `rm -rf`), not how adb ends when a cable is pulled mid-report,
  not Ctrl-C over a real `ssh -t`, and not the report's time.

## Where the commits are
819656a Ctrl-C · e21896b several systems · 5ee8d73 the two options · 4c65fc9 `clean --adb` · 0de4295 the report.
The fields are kept with the code: `~/Projects/retro-emulation-library-copy/docs/report.md`.

## The command

    copy-library copy android / <id>,<id>,... --adb --rsync-dry-run --json
        [--only bios|roms|media]... [--rom-variant <id>=<variant>]...
        [--esde-dir internal|sd] [--keep-free-gb internal=<GB>] [--keep-free-gb sd=<GB>]

The copy it describes is the same command without `--rsync-dry-run --json`. The report connects to the library's
machine and the device and writes to neither. Standard output holds one JSON document (ASCII, indented) and no other
text.

| new | on | values | default |
|---|---|---|---|
| `--json` | `copy` | a flag; without both `--adb` and `--rsync-dry-run` it is refused | off |
| `--esde-dir` | `copy`, `sizes` | `internal` or `sd`: the storage whose `ES-DE/downloaded_media` gets the artwork | `esde_dir` in `config/android.yaml` (as checked in: `internal`) |
| `--keep-free-gb STORAGE=GB` | `copy`, `sizes` | STORAGE is `internal` or `sd`; GB is a number, 0 or more, decimals allowed, 1 GB = 1,000,000,000 bytes. Repeat for the other storage; for the same one the last wins | `keep_free_gb` in `config/android.yaml` (as checked in: internal 10, sd 1) |
| selector `a,b,c` | `copy`, `sizes`, `leftovers` | exact system ids, commas between, spaces around them ignored. Copied in that order, each once. `all`, a preset, an unknown id or an empty item in a list is refused | |
| `clean <folder> --adb [--yes]` | `clean` | the folder on each storage, `/` for all of both. Lists; removes only with `--yes`. Never touches a storage's `Android` folder | |

`--esde-dir` and `--keep-free-gb` without `--adb` are refused. `--rom-variant` for a system not in the list is refused.

## The report (exit 0)

All sizes are integers, in bytes, and are the sum of file lengths (not `du`).

| field | type | meaning |
|---|---|---|
| `format` | integer | 1. Goes up with any change to these fields |
| `device.serial` | string | as adb names it |
| `device.model` | string or null | as adb names it (underscores for spaces); null when adb gives none |
| `storages` | object | key `internal` always, key `sd` only when there is a card |
| `storages.<name>.root` | string | e.g. `/storage/1234-ABCD` |
| `storages.<name>.free` | integer | free now |
| `storages.<name>.keep_free` | integer | what a copy leaves free: the option, else the config |
| `transfers` | array | every folder a copy would fill, in its order (all bios, then roms, then media). A folder with nothing left to send stays in the list |
| `not_copied` | array | see below |
| `macos_files` | integer | how many things `clean <destination> --adb` would remove, on both storages; a folder such as `.Spotlight-V100` counts once |

Each transfer:

| field | type | on | meaning |
|---|---|---|---|
| `kind` | string | all | `bios`, `roms` or `media` |
| `system` | string | all | system id |
| `storage` | string | all | key into `storages` |
| `to` | string | all | absolute folder on the device, no `/` at the end |
| `variant` | string | roms only | the set a copy sends |
| `variants` | object | roms only | every set the config offers, the chosen one included: name -> bytes, or null when its folder is not in the library |
| `files`, `bytes` | integer | all | what the library holds for this folder |
| `send` | object | all | `{"files": int, "bytes": int}`: what the device lacks or holds at another size |
| `names` | object | bios only | every file wanted, sent already or not: path under `to` (can contain `/`) -> bytes |

A field that is not on a kind is absent, not null. `not_copied` entries are `{"kind", "system", "reason"}`, reason one
of: `no BIOS source`, `no BIOS dir in this layout`, `no source ROMs`, `not in this layout`, `BIOS missing on the source`,
`ROMs missing on the source`, `media missing on the source`. Artwork that would not fit is listed in `transfers` like
the rest; nothing is refused for room.

Output of the final commit, from a dry run against a made-up library and a stand-in device (a fake `adb` over local
folders), whitespace tightened. Command: `copy android / sony_playstation,nintendo_snes,microsoft_xbox --adb
--rsync-dry-run --json --rom-variant sony_playstation=minimal --esde-dir internal --keep-free-gb sd=10
--keep-free-gb internal=10`

```json
{"format": 1,
 "device": {"serial": "FAKE0001", "model": "Made_Up_Handheld"},
 "storages": {
   "internal": {"root": "/storage/emulated/0", "free": 64307232768, "keep_free": 10000000000},
   "sd": {"root": "/storage/1234-ABCD", "free": 64307232768, "keep_free": 10000000000}},
 "transfers": [
   {"kind": "bios", "system": "sony_playstation", "storage": "sd", "to": "/storage/1234-ABCD/BIOS/sony_playstation", "files": 1, "bytes": 512000, "send": {"files": 1, "bytes": 512000}, "names": {"scph5501.bin": 512000}},
   {"kind": "bios", "system": "nintendo_snes", "storage": "sd", "to": "/storage/1234-ABCD/BIOS/nintendo_snes", "files": 1, "bytes": 8000, "send": {"files": 1, "bytes": 8000}, "names": {"sub/dsp1.rom": 8000}},
   {"kind": "roms", "system": "sony_playstation", "storage": "sd", "to": "/storage/1234-ABCD/ROMs/psx", "variant": "minimal", "variants": {"tiny": 120000000, "minimal": 40000000, "complete": null}, "files": 1, "bytes": 40000000, "send": {"files": 1, "bytes": 40000000}},
   {"kind": "roms", "system": "nintendo_snes", "storage": "sd", "to": "/storage/1234-ABCD/ROMs/snes", "variant": "curated", "variants": {"curated": 3000000}, "files": 2, "bytes": 3000000, "send": {"files": 1, "bytes": 2000000}},
   {"kind": "media", "system": "nintendo_snes", "storage": "internal", "to": "/storage/emulated/0/ES-DE/downloaded_media/snes", "files": 1, "bytes": 300000, "send": {"files": 1, "bytes": 300000}}],
 "not_copied": [
   {"kind": "bios", "system": "microsoft_xbox", "reason": "no BIOS source"},
   {"kind": "roms", "system": "microsoft_xbox", "reason": "no source ROMs"},
   {"kind": "media", "system": "microsoft_xbox", "reason": "no source ROMs"},
   {"kind": "media", "system": "sony_playstation", "reason": "media missing on the source"}],
 "macos_files": 1}
```

## A refusal, and an unreachable library (both exit 1)

`{"format": 1, "refused": {"why": "unreachable" | "refused", "message": "<text>"}}`. Tell them apart by `why`, not by
the exit code.

- `unreachable`: the library's machine or the device could not be reached, or was lost part-way. ssh could not connect
  or log in; adb sees no device, or not the one `ANDROID_SERIAL` names; the device is offline or unauthorized. The
  message says which machine. Example: `adb sees no Android device: connect one with USB debugging on, or ...`
- `refused`: everything else: a wrong set, id or option, a config mistake, two removable volumes, no card for
  `--esde-dir sd`, a missing program, a folder that can't be listed. Example: ``sony_playstation has no `best` ROM
  directory; source_config.yaml offers tiny, minimal, complete``

`message` is written for a person, can run to several lines, and can name the library's machine and folders.

## Exit codes

| exit | the report | the copy | `clean --adb` |
|---|---|---|---|
| 0 | the document, whatever is left and whether or not it fits | nothing failed. Artwork left out for room, and folders missing from the library, still end 0 | nothing there, or all removed |
| 1 | a refusal document | a refusal with nothing copied, or some transfers failed and the others were made | listed without `--yes`, or something could not be removed, or refused |
| 2 | nothing on stdout, usage on stderr | the same | the same |
| 130 | nothing on stdout, `Stopped.` on stderr | Ctrl-C: one line; finished files stay; the same command goes on from there | Ctrl-C |

130 also comes back through `uv run --project <checkout> copy-library`.

## Where it differs from the design's sketch

- `set` / `sets` are `variant` / `variants`, copy-library's word; a set can be `null`.
- `library.artwork: card` is `--esde-dir sd`; `keep_free: {card: 10}` is `--keep-free-gb sd=10`.
- The system-files kind is `bios`, games `roms`, artwork `media`.

## What piece 2 has to handle

1. **"Nothing left" is not just `send.files` = 0 everywhere.** When the library's disk isn't mounted, its machine still
   answers: exit 0, `transfers` empty, every folder `... missing on the source`. Require also that `not_copied` has no
   `BIOS missing...` or `ROMs missing...`. `media missing on the source` is ordinary for some systems.
2. **Set `ANDROID_SERIAL`** for every call, the copy included. Without it, a second device plugged in mid-copy makes the
   later adb calls fail.
3. **Time is not measured.** It prints nothing until done. Asked for ROMs it lists every set of every system, not only
   the chosen one: about 105,000 files by the counts in the config, against about 10,000 for the default sets.
   `--only bios` lists no ROMs, but still searches both storages for macOS files. No short timeout. If it is too slow,
   there are two cheap remedies on copy-library's side (in that repository's `tasks/backlog.md`).
4. **A host that doesn't answer** is `unreachable` only when ssh gives up, which can take over a minute. A mistyped
   `source_host` also reads as `unreachable`, every time.
5. **Don't set SIGINT to ignored** before starting the copy: the child inherits that and Ctrl-C can't stop it (tried).
   A handler of reap's own is fine. In the first moments, while Python is still loading, Ctrl-C ends it with a traceback
   and return code -2 instead of 130.
6. **The copy's own room check uses `du`, folder by folder,** so close to the limit it can refuse ROMs, or leave the
   artwork out with exit 0, where reap's sum says it fits. Take what happened from a new report.
7. **Exit 2 with empty stdout** is an argument mistake, or a copy-library from before this branch.
8. `macos_files` leaves out the `Android` folders, so it can be lower than the 9,522 counted by hand on the RP5.

## What its thread verified
512 tests there, each commit passing on its own. The whole path on the stand-in device: report, copy, a new report with
nothing left, `clean`, a lost device, Ctrl-C mid-file on a real terminal, and a resume to identical bytes. With a real
local rsync, Ctrl-C leaves no temporary file. An independent reviewer went over it twice; its findings are fixed.

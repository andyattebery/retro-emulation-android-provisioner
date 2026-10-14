# impl-05 task 6: store RetroArch's scan

## Status: Done
Started: 2026-10-14 16:25 CDT · Updated: 2026-10-14 16:33 CDT
RetroArch v1.22.2 (`69a4f0e`) accepted: 5541 keys (4718 `retroarch.cfg`, 823 `core_remap`) in 17 places,
after one scanner fix (the bind labels, 1,268 keys). `--reviewed` reproduces; a rescan says No change. Whole
suite 489 passed, 2 skipped on 3.13 and 3.11.

## Goal

Task 6 of impl-05, run as a subagent on branch `impl-05-app-scan`: the scanner's first real run. Scan
RetroArch's source from GitHub, compare the result by key family with the earlier project's
`discovered/apps/retroarch.json` (`retro-emulation-scripts`), `accept`, check that the scan is
deterministic, add the data files' row to `docs/architecture.md`, and commit
`src/reap/data/apps/retroarch.scan.json` and `retroarch.yaml`. Brief:
`.superpowers/sdd/2026-10-13-impl-05-app-scan/task-6-brief.md`, with the controller's correction to its
Step 3 (four purposed folders, not five).

## Decisions

- **The bind labels are `retroarch.cfg` keys, so the scanner is fixed before accepting.** The brief asked
  whether `configuration.c` reads or writes any `*_label` key for `retroarch.cfg`. It reads them:
  `config_load_file` (`configuration.c:3779`), which loads `retroarch.cfg`, calls
  `config_read_keybinds_conf(conf)` at `:4463`. That function (`input/input_driver.c:5053`, a file the
  scanner doesn't read) calls, for every bind of every player and for the hotkeys (prefix `input`, player 1
  only, as `input_config_get_prefix` gives), `input_config_parse_joy_button` and `input_config_parse_joy_axis`
  (`configuration.c:6830`, `:6741`). Those read `<prefix>_<base>_btn_label` (`:6876`) and `_axis_label`
  (`:6781`) with `config_get_entry`. Nothing writes them: `input_config_save_keybinds_user` (`:5209`) writes
  the keyboard form, `save_keybind_joykey`, `save_keybind_axis` and `save_keybind_mbutton` (`:5075`-`:5163`)
  write `_btn`, `_axis` and `_mbtn`, and none writes a label. So RetroArch honours a label set in
  `retroarch.cfg`, and the stored scan, which lists every key a raw key is validated against, must have
  them. All checked against v1.22.2 (`69a4f0e`).

## Progress

- 2026-10-14 16:25 CDT: read the brief, `docs/spec.md`, `docs/architecture.md`, `docs/topics/scanning.md`
  ("The stored scan", "Running it") and Task 5's task file.
- ~2026-10-14 16:26 CDT: Step 1, `uv run python -m reap.scan apps scan retroarch`: `retroarch v1.22.2 (69a4f0e)
  against no stored scan` / `No stored scan yet: 4273 keys in 17 places. Accept to store them.`, exit 0. No
  newer `vN.N.N` tag than v1.22.2.
- ~2026-10-14 16:26 CDT: the same scan accepted into a scratch data folder (not the repo), for the comparison:
  4273 keys in 17 places.
- 2026-10-14 16:30 CDT: Step 2's comparison, by key family (table below). The earlier data's 1,268 label keys
  are read from `retroarch.cfg` (Decisions), so the scanner misses real keys there.
- 2026-10-14 16:31 CDT: scanner fix, tests first. `tests/test_scan_retroarch.py`: the made-up tree gains
  `input_config_parse_joy_axis` and `input_config_parse_joy_button`, each building its label key; a test that
  the label forms are `string` keys for players and hotkeys, at the bind's line; the count test at 6 forms; a
  scanner-problem test for each reader losing its label or being renamed. RED: 5 failed (`KeyError` on
  `input_player1_a_btn_label`; 204 not 272; 3 x DID NOT RAISE). Then `retroarch.py`: `_LABEL_FORMS` and
  `_label_forms`, which checks each reader still builds its label and adds `_btn_label` and `_axis_label` as
  `string`; `_body`'s message no longer says only places use it ("which the scanner reads"), since
  `_remap_keys` and now `_label_forms` call it too. The empty-config test then failed (the label check ran
  before "no keys found"), so `_binds` returns early with no binds and leaves that to `scan()`. 41 passed.
- 2026-10-14 16:31 CDT: real scan again: `No stored scan yet: 5541 keys in 17 places.` (4718 `retroarch.cfg`,
  823 `core_remap`). Against the first scan's file, the only change is 1,268 added `_label` keys, each
  `"type": "string"` with no default; nothing removed or altered. The comparison again: nothing is only in the
  earlier data. Settled in one round.
- ~2026-10-14 16:31 CDT: Step 3, `uv run python -m reap.scan apps accept retroarch`: `retroarch: accepted
  v1.22.2 (69a4f0e): 5541 keys in 17 places`, exit 0. `retroarch.yaml` is the header comment, `reviewed:
  {"release": "v1.22.2", "commit": "69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576", "version": "1.22.2"}` on one
  line, and `settings: {}`.
- 2026-10-14 16:32 CDT: Step 3's checks by eye, against scanning.md's abridged example:
  - every one of the example's 19 lines that holds a field (`format`, `app`, `build`, `source`, `version`,
    `places`, its 8 place lines, `input`, `keys`, its 3 key lines) is in the stored scan verbatim;
  - `purpose` is on four folders, `data`, `bios`, `saves` and `states` (not five, as the brief said; `config`
    and `remaps` have none, and RetroArch has no `roms` place);
  - `core_remap` has `keys_from: own`, `content_folder_remap` and `game_remap` have `keys_from: core_remap`;
  - 12 keys carry `"secret": true`, `cheevos_password` to `youtube_stream_key`: `cheevos_password`,
    `cheevos_token`, `cheevos_username`, `content_show_settings_password`, `facebook_stream_key`,
    `kiosk_mode_password`, `netplay_password`, `netplay_spectate_password`, `twitch_stream_key`,
    `webdav_password`, `webdav_username`, `youtube_stream_key`. `netplay_show_passworded` has none (`bool`,
    default `true`).
- 2026-10-14 16:32 CDT: Step 4, `scan retroarch --reviewed`: `retroarch v1.22.2: reproduces the stored scan`,
  exit 0. `scan retroarch`: `retroarch v1.22.2 (69a4f0e) against the stored scan (v1.22.2)` / `No change.`,
  exit 0. The stored scan is byte-identical to the scratch accept made before it. `git status` shows nothing
  under `var/` (ignored).
- 2026-10-14 16:33 CDT: Step 5, the `data/apps/` row in architecture.md's Modules table, after
  `data/defaults.yaml`. Scanner docstring: the key-family checks now name the label readers.
- 2026-10-14 16:33 CDT: Step 6, `uv run pytest -q`: 489 passed, 2 skipped; `uv run --isolated --python 3.11
  pytest -q` (3.11.17): 489 passed, 2 skipped. The 4 new tests are the scanner's.

## Comparison with the earlier data (Step 2)

`retro-emulation-scripts`' `discovered/apps/retroarch.json`, scanned 2026-09-22 at the same commit (v1.22.2,
`69a4f0e`): 4,352 keys, 3,968 with `"file": "retroarch.cfg"` and 384 with no `file`. The scan after the fix:
5,541 keys, 4,718 in `retroarch.cfg` and 823 in `core_remap`; 23 names are in both files (the 16
`input_player<N>_analog_dpad_mode` and the 7 `input_turbo_*` keys), so 5,518 distinct names. Keys compared by
name; "only" columns count names. Script and data in the session's scratch folder, not the repo.

| group | earlier | scan | only earlier | only scan | why |
|---|---|---|---|---|---|
| player `<bind>` (keyboard) | 0 | cfg 576 | 0 | 576 | `input_config_save_keybinds_user` writes `<prefix>_<base>` (`configuration.c:5229`-`5233`); the earlier data lacked the keyboard form |
| player `<bind>_btn` | cfg 576 | cfg 576 | 0 | 0 | |
| player `<bind>_axis` | cfg 576 | cfg 576 | 0 | 0 | |
| player `<bind>_mbtn` | cfg 576 | cfg 576 | 0 | 0 | |
| player `<bind>_btn_label` | cfg 576 | cfg 576 | 0 | 0 | before the fix: 576 only earlier. Read from `retroarch.cfg`, never written (Decisions) |
| player `<bind>_axis_label` | cfg 576 | cfg 576 | 0 | 0 | as `_btn_label` |
| player `btn_*` | no file 256 | remap 256 | 0 | 0 | remap keys (`input_remapping_save_file`); the earlier data gives no `file`, and its `at` for all 384 is `configuration.c:6146`, in `input_remapping_load_file` |
| player `stk_*` | no file 128 | remap 128 | 0 | 0 | as `btn_*` |
| player `key_*` | 0 | remap 384 | 0 | 384 | the remap file's `_key` form, 16 digital + 8 analog per player; the earlier data lacked it |
| player `analog_dpad_mode` | 0 | cfg 16 + remap 16 | 0 | 16 | per-player loop in `config_load_file` (`:4014`) and `config_save_file` (`:5602`); remap files read it (`:6250`) and write it (`:6448`) |
| player `joypad_index` | 0 | cfg 16 | 0 | 16 | per-player loop, load and save (`:4011`, `:5599`) |
| player `mouse_index` | 0 | cfg 16 | 0 | 16 | per-player loop (`:4008`, `:5596`) |
| player `device_reservation_type` | 0 | cfg 16 | 0 | 16 | per-player loop (`:4017`, `:5605`) |
| player `reserved_device` | 0 | cfg 16 | 0 | 16 | `SETTING_ARRAY` built per player in `populate_settings_array` (`:1577`-`1578`) |
| hotkey `<bind>` (keyboard) | 0 | cfg 58 | 0 | 58 | as the player keyboard form, prefix `input` |
| hotkey `<bind>_btn` | cfg 58 | cfg 58 | 0 | 0 | |
| hotkey `<bind>_axis` | cfg 58 | cfg 58 | 0 | 0 | |
| hotkey `<bind>_mbtn` | cfg 58 | cfg 58 | 0 | 0 | |
| hotkey `<bind>_btn_label` | cfg 58 | cfg 58 | 0 | 0 | before the fix: 58 only earlier, as the player labels |
| hotkey `<bind>_axis_label` | cfg 58 | cfg 58 | 0 | 0 | before the fix: 58 only earlier |
| `input_device_p<N>` | 0 | cfg 16 | 0 | 16 | per-port loop in `config_save_file` (`:5589`) |
| `network_remote_enable_user_p<N>` | 0 | cfg 16 | 0 | 16 | per-port loop, load and save (`:3953`, `:5625`) |
| `netplay_request_device_p<N>` | cfg 16 | cfg 16 | 0 | 0 | |
| `split_joycon_p<N>` | cfg 8 | cfg 8 | 0 | 0 | |
| `input_libretro_device_p<N>` | 0 | remap 16 | 0 | 16 | written per port by `input_remapping_save_file` |
| `input_remap_port_p<N>` | 0 | remap 16 | 0 | 16 | as `input_libretro_device_p<N>` |
| everything else | cfg 774 | cfg 778, of them 7 also remap | 0 | 4 | the 4: `current_resolution_id`, `flicker_filter_index`, `gamma_correction`, `soft_filter_index`, written by name in `video_driver_save_settings` (`:5025`-`5042`). The 7 in both files are the `input_turbo_*` keys, which the remap save writes too |

Sums:
- the brief's arithmetic, before the fix: 4,352 − 1,268 (labels) − 384 (remap) + 750 (634 keyboard, 80
  per-player, 32 per-port, 4 by name) = 3,450 `retroarch.cfg` keys. The scan gave exactly that.
- after the fix: 4,352 − 384 + 750 = 4,718 `retroarch.cfg` keys; `core_remap` 823 = 384 + 384 `key_*` + 16
  `analog_dpad_mode` + 16 + 16 per-port + 7 turbo. 4,718 + 823 = 5,541.
- every earlier key is in the scan.

## Open / blocked

- The plan (`plans/2026-10-13-impl-05-app-scan.md`, Task 6) and the earlier task files give 4273 keys and
  3,450 `retroarch.cfg` keys; with the labels it's 5541 and 4,718. Not edited here: the plan is the
  controller's.
- Four secret keys are typed `path`: `content_show_settings_password`, `kiosk_mode_password`,
  `netplay_password` and `netplay_spectate_password` are `SETTING_PATH` lines in `configuration.c`
  (`:1682`-`1711`), and the scanner maps `SETTING_PATH` to `path`. True to the source, but impl-07's raw-key
  validation shouldn't check them as paths.
- `config_read_keybinds_conf` lives in `input/input_driver.c`, which the scanner doesn't read. The scanner
  checks the two label readers in `configuration.c`, not that the loader still calls them.

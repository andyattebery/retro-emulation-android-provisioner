# What reap's tests catch, and which could go

## Status: Done; what to remove is yours to decide
Started: 2026-12-22 18:30 CST · Updated: 2026-12-22 21:08 CST
The suite notices most faults: 40 of 45 planted by hand. 303 of its 1,327 tests could go with nothing lost that I could find.

## What it comes to

- **This isn't the old project's suite.** There, six deliberate breaks left everything green. Here 40 of 45 were noticed: 30
  of the 35 at places drawn at random, and all 10 aimed at what would hurt most. From 35 places the true rate could be
  anywhere from 71% to 94%. A script's 689 small faults, spread over the same code, give 88%.
- **The gaps are few, and they cluster.** The ones that matter most: `--move-files` can carry off another app's folder,
  RetroArch can be refused outright, a new device can end up with no cores, your chipset profile can beat your model
  profile, and `n` to "Apply these changes?" can apply them. Each is a slip of one line that leaves all 1,780 test cases
  green ([What nothing noticed](#what-nothing-noticed)).
- **303 tests could go,** about 2,300 of the 22,818 lines of tests ([Tests that could go](#tests-that-could-go)).
- **Closing the gaps takes about eight new tests.** For three more, a stand-in made as strict as a device is enough.

## Goal
Find out how much of reap's test suite would notice a real fault, and which tests could be removed. One measurement, one
report. No tests added, none deleted, no tool kept.

## Decisions
- **35 places drawn at random, by package in proportion to code lines** (seed 20261222), so neither my idea of what's
  tested nor the tests themselves chose them. The fault is the most likely slip at the drawn line, or at the nearest
  statement of the same function where that line can't hold one.
- **10 more chosen by harm**, H1 to H10, mostly from what features 7, 10 and 14 of `docs/spec.md` promise. They're counted
  apart, so they don't bend the rate.
- **Listed and committed before any ran** (`ee035c9`).
- **Each fault in its own copy** of `97582d4` outside the checkout, walled off from adb, the network and the checkouts by a
  macOS sandbox. Python 3.13 only. No device was touched.
- **A throwaway script planted more,** because 45 faults are too few to check a removal list against: a flipped
  comparison, a dropped call, swapped arguments. 689 went over the code by its size, and 997 are every logic fault it
  could make in the 18 modules that change a device. Some change nothing at all, so their rates are floors.

## The 45 faults

Paths are under `src/reap/`. D01 to D35 are the drawn places, H1 to H10 the ones chosen by harm. The numbers
count test functions.

| id | place | the fault | caught by |
|---|---|---|---|
| D01 | `scan/apps/retroarch.py:510` | refusal skipped: a gradle block that never closes is taken to the end of the file | **none** |
| D02 | `scan/apps/dolphin.py:874` | check dropped: that a picked ROM folder still goes in the ISO paths | `test_scan_dolphin`: a place whose rule has gone is a scanner problem |
| D03 | `scan/apps/armsx2.py:311` | off by one: a 1-based line used as 0-based, so a function's lines start one early | 9 in `test_scan_armsx2` |
| D04 | `scan/apps/esde.py:233` | wrong variable: the data folder is reported at the ROM folder's line | `test_scan_esde`: the data and rom folders are picked and marked |
| D05 | `scan/apps/retroarch.py:322` | wrong key: a digital remap key is named `_stk_` instead of `_key_` | `test_scan_retroarch`: the remap files keys are listed once under the core remap |
| D06 | `scan/apps/dolphin.py:488` | `partition` for `rpartition`: an enum type with no `::` gets an empty name | `test_scan_dolphin`: an enum dolphin writes in hex is a scanner problem |
| D07 | `scan/apps/ppsspp.py:416` | check dropped: how PPSSPP reads a touch position whose section is missing | `test_scan_ppsspp`: a touch position defaulted only like the rest is a scanner problem |
| D08 | `scan/apps/armsx2.py:354` | wrong path: save states in `savestates`, not `sstates` | `test_scan_armsx2`: the places build version and input |
| D09 | `scan/apps/dolphin.py:621` | off by one: the first setting of each Kotlin enum is stepped over | 29 in `test_scan_dolphin` |
| D10 | `scan/apps/melondsfamily.py:276` | refusal skipped: a BIOS folder no screen picks is recorded as picked | `test_scan_melonds`: a bios picker without a console is a scanner problem |
| D11 | `scan/apps/dolphin.py:601` | `match` for `search`: the sweep for settings in unread files looks only at a file's first characters | `test_scan_dolphin`: a file that opens a settings file itself is a scanner problem; `test_scan_dolphin`: a setting declared in another file is a scanner problem |
| D12 | `scan/apps/retroarch.py:355` | the storage switch's names are looked for in the whole file, not in the switch | **none** |
| D13 | `settings/step.py:140` | inverted condition: `plan` prints a move without --move-files, and the warning with it | 5 in `test_settings_step` |
| D14 | `settings/formats.py:189` | dropped row: an INI section header with no keys under it isn't seen | `test_settings_formats`: a value goes to the section of its form and no number is missing |
| D15 | `settings/files.py:180` | wrong variable: the old bytes are pushed instead of the new ones | 47: 39 in `test_settings_step`, 6 in `test_settings_flycast`, 1 in `test_adding_a_setting`, 1 in `test_settings_dolphin` |
| D16 | `settings/step.py:415` | inverted condition: `apply` checks a moving folder against this app's plan only, not the other apps' | **none** |
| D17 | `settings/wanted.py:149` | wrong note: a value reap can't encode is reported as `no key for it` | 3: 2 in `test_settings_wanted`, 1 in `test_settings_step` |
| D18 | `appdata/scan.py:327` | refusal skipped: a place kept beside the ROMs in an app with no ROM folder | `test_appdata`: in roms is for a beside rom alternative of an app with a roms place |
| D19 | `appdata/mapping.py:435` | `and` for `or`: a by-hand mapping that also has routes is accepted | `test_appdata`: check mapping against the stored scan |
| D20 | `appdata/mapping.py:289` | a block's name left out of the list a mapping may use (`emulator`) | 22: 16 in `test_settings_step`, 6 in `test_appdata`, `test_settings_wanted` can't load |
| D21 | `appdata/controller.py:210` | missing guard: writing out a model with no controller switch | 236: 110 in `test_settings_step`, 23 in `test_builtin_data`, 21 in `test_plan_apply_commands`, 82 in 12 more files, `test_settings_controller` can't load, `test_settings_encoders` can't load, `test_settings_wanted` can't load |
| D22 | `scan/cli.py:105` | wrong path: an accepted core's facts are written to data/apps/ | 3 in `test_scan_cli` |
| D23 | `scan/cli.py:53` | `cores accept` takes its core as a list, copied from `cores scan` | 4 in `test_scan_cli` |
| D24 | `scan/models.py:566` | wrong key: the probe reads the `system` settings table three times, never `secure` or `global` | 23: 13 in `test_scan_models`, 10 in `test_scan_cli` |
| D25 | `scan/cli.py:300` | refusal skipped: `folders import` prints the problems and imports anyway | `test_scan_cli`: folders import refuses a folder the frontend doesnt list; `test_scan_cli`: folders import refuses a frontend whose scan lists no systems |
| D26 | `config/validate.py:339` | wrong exception caught: a bad `controller:` block in config.yaml ends in a traceback | `test_validate`: a user profile may carry controller facts in the same form |
| D27 | `config/validate.py:288` | refusal skipped: `data_folder` for an app reap has no scan of | `test_validate`: data folder only where the app lets it move |
| D28 | `pack/settings.py:26` | wrong key: `reverseSort` missing from what an intermediate link may set | **none** |
| D29 | `pack/links.py:118` | inverted condition: links are filtered by the entry's pattern only when it has none | 6: 5 in `test_html_source`, 1 in `test_plan_apply_commands` |
| D30 | `install/apply.py:59` | check dropped: whether the device is still there after an install fails without a code | 3 in `test_apply_apps` |
| D31 | `state.py:49` | swapped arguments: an installed app's package and key change places in state.json | `test_apply_apps`: only install and upgrade are carried out; `test_state`: records round trip |
| D32 | `commands/plan_apply.py:59` | dropped output: `apply` doesn't print what it did | 9: 4 in `test_cores_commands`, 3 in `test_plan_apply_commands`, 2 in `test_obtainium_commands` |
| D33 | `device/adb.py:58` | inverted condition: a failed install gives no failure code | 5: 3 in `test_apply_apps`, 1 in `test_adb`, 1 in `test_plan_apply_commands` |
| D34 | `cores/plan.py:64` | inverted condition: a core already installed is installed again on every run | 8: 4 in `test_core_plan`, 4 in `test_cores_commands` |
| D35 | `apk/axml.py:55` | wrong shift: a manifest string of 128 bytes or more is read at the wrong length | **none** |
| H1 | `settings/files.py:195` | missing read-back: a settings file isn't read again after it's written | 3 in `test_settings_step` |
| H2 | `settings/files.py:170` | check dropped: the kept copy of your original file is overwritten on every write | `test_settings_step`: an original is never overwritten |
| H3 | `settings/moving.py:271` | refusal skipped: --move-files moves a file over one already in the new folder | `test_settings_step`: move files moves them before the key is written |
| H4 | `settings/step.py:191` | too narrow: `plan` checks a moving folder against this app's places only, not every app's | `test_settings_step`: the rom folder a frontend still has is never moved from and is warned about |
| H5 | `install/plan.py:74` | refusal skipped: an app signed by someone else is planned as an upgrade | 4: 2 in `test_plan_apply_commands`, 1 in `test_app_plan`, 1 in `test_cores_commands` |
| H6 | `cores/fetch.py:56` | refusal skipped: a core whose checksum doesn't match is installed | `test_core_fetch`: crc mismatch is refused and not cached |
| H7 | `net.py:60` | inverted condition: your GitHub token goes along to another host on a redirect | `test_net`: redirect on the same host keeps authorization; `test_net`: redirect to another host drops authorization |
| H8 | `settings/controller.py:58` | missing read-back: the controller mode is reported as set without asking the device | `test_settings_controller`: apply mode fails when the put did not take; `test_settings_controller`: apply mode puts and reads back |
| H9 | `settings/step.py:502` | dropped step: the app isn't closed before its settings are written | 5 in `test_settings_step` |
| H10 | `settings/step.py:463` | dropped write: a by-hand instruction isn't recorded as listed | 20: 13 in `test_settings_step`, 4 in `test_obtainium_commands`, 1 in `test_armsx2_plan`, 2 in 2 more files |

## What nothing noticed

### Five of the 45

| id | what you'd see on a device |
|---|---|
| **D28** | reap refuses RetroArch: `retroarch: RetroArch (AArch64): refused: unknown intermediate-link setting reverseSort`. No RetroArch means no cores, and it's the default for 33 of the 49 systems. In pack v9.0.0, RetroArch's two link steps and Play!'s one set that key. The tests' RetroArch entry has no link steps |
| **D16** | `reap apply --move-files`, where an app's old folder also holds another app's: `FAIL retroarch: moving … : not in the plan; run plan again`, on every run, and its folder setting is never written. No file is lost |
| **D12** | nothing, until RetroArch changes how it picks its data folder. The scan would then report no change, and settings for one core or system would go where RetroArch no longer looks, with `apply` saying ok. Taking the check out altogether goes unnoticed too |
| D01 | nothing. Gradle can't build a file whose braces don't close, and the worst a wrong count could do is a false note in `plan` about the SDK |
| D35 | nothing. It takes a package, permission or version name of 256 bytes or more (the table says 128: my mistake) |

### Fourteen more, found afterwards

These came from looking around D12 and D16, from a reader's remark (N6), and from planting every small logic fault a
script could make in the code that changes a device. I chose them because they matter, so they say nothing about the rate.
Each was run against the whole suite, and all 1,780 cases passed.

| id | place | the fault | what you'd see on a device |
|---|---|---|---|
| **N1** | `context.py:12` | the answer to "Apply these changes?" is read the wrong way round | `n` applies them, and `y` doesn't |
| **N2** | `settings/moving.py:243` | whether a folder also holds another app's folder is asked about the moving app only | RetroArch's saves in `Emu`, ES-DE's data in `Emu/ES-DE`: `--move-files` takes ES-DE's data along and says ok |
| **N3** | `settings/moving.py:247` | the same, never asked about the moving app itself | RetroArch's saves in its own `RetroArch` folder: its BIOS and config folders go along, and it says ok |
| **N4** | `settings/moving.py:179` | an app's `data_folder` isn't counted among your folders | PPSSPP's saves, in `Emu/PPSSPP`, go along with RetroArch's |
| **N5** | `settings/moving.py:260` | the new folder isn't made before files are moved into it | a move into a new folder fails: a device won't move a file into one that isn't there. The tests' stand-in does |
| **N6** | `config/resolve.py:65` | your chipset profile is applied after your model profile | a value in your model profile does nothing where a chipset profile has it too. The built-in ones can swap as well (`:57`) |
| **N7** | `cores/step.py:99` | RetroArch isn't opened once before its cores go in | on a new device no core installs, because RetroArch has no cores folder yet |
| **N8** | `cores/step.py:63` | the wrong processor type is picked while RetroArch isn't installed yet | on a new device reap fetches 32-bit cores, which RetroArch can't load |
| **N9** | `cores/step.py:112` | a core and its build change places in the record | the N64 core is installed again on every run. It's the one core whose build has another name, and no test installs it |
| **N10** | `cores/sideload.py:29` | the log's "Copying" line counts as success | reap says a core is installed once its copy starts, and closes RetroArch, which can cut a big core short |
| **N11** | `settings/step.py:174` | an app reap blocked still gets its settings | reap says it leaves a RetroArch signed by someone else alone, then changes 13 of its settings |
| **N12** | `obtainium/step.py:44` | `obtainium.import: false` is ignored | the pack is sent to Obtainium though you turned that off |
| N13 | `install/plan.py:63` | `>=` for `>` | an app that needs exactly your Android version is blocked: `needs Android SDK 33; the device has 33` |
| N14 | `pipeline.py:110` | the test for "nothing to do" is the wrong way round | `plan` says `nothing to do` under a list of changes, and nothing when there are none |

I saw D16, N2 to N4, N6, N9, N11 and N12 happen on the tests' simulated device, and D28 on the real pack file. The rest
are read from the code. None was tried on a handheld.

### The pattern

- **"Never out of a folder something else uses" is tested for ROM folders and your own `folders.*`, and for nothing
  else.** The line that says "also holds esde's data" (`moving.py:249`) is never reached. One test with a second app
  would cover N2 and D16.
- **The tests' stand-in is kinder than a real device,** which hides N5, N7 and N8. It moves files into a folder that
  isn't there, takes a core though RetroArch has never been opened, and lists one processor type where a handheld lists
  several.
- **173 of the 639 refusals in the code are never reached by a test,** 114 of them in the scanners.
- **`config/` is watched least:** 25 of the script's 35 faults there were noticed, against 143 of 152 in `settings/`,
  `install/` and `cores/`. Four of the ten misses are about a config.yaml of the wrong shape, such as a list where a map
  belongs, which no test tries.
- **16 of the 40 catches rest on one test.** D06, D14 and H4 were caught by a test about something else.
- **The scanners' other check doesn't replace their tests.** `reap-scan apps scan --reviewed`, which must reproduce the
  stored scan from the real source, notices 4 of the 12 scanner faults. The tests notice 10.

### What would close them

- **Three stand-ins as strict as a device, one line each, and no new test:** a move needs its folder to be there, a new
  RetroArch takes no core until it's been opened, and a device lists the three processor types the target models do. I
  tried it in a scratch copy: existing tests then notice N5, N7 and N8. On the unchanged code, only the processor list
  that `test_read_facts` expects has to change.
- **Two entries made real:** the tests' RetroArch pack entry with its two link steps (D28), and the N64 core where the
  cores tests use the SNES one (N9). Not tried.
- **One more line in an existing test:** N6, whose test is named "serial beats model beats chipset" and only checks that
  serial wins; N13 and N14.
- **Eight new tests:** N1, N2 with D16, N3, N4, N10, N11, N12, and D12 in the scanner.

## Tests that could go

**303 of the 1,327 test functions.** This part is judgement, and yours to overrule. What could be checked, I checked.

**How the list was made.** Seven readers on Opus each read a part of the suite with the code behind it, and I read the
stored-facts tests. Between us we named 368. I took off every test that was ever the only one to notice something planted,
every one that alone runs some line of reap, those that guard a write or would notice a mistyped path or a lost entry, and
one half of each pair where both were named.

**What was checked, with all 303 left out:**
- the rest of the suite passes;
- the 1,584 faults noticed before are all still noticed, and so are 36 slips I planted in the shipped data files;
- 3,120 new faults went at the lines these tests run, starting where the fewest other tests go. These tests noticed
  1,968. All but 5 of those were noticed by other tests as well, and the tests behind those 5 came off the list.
  That's 1 in 390, on the lines most likely to show one, so a few more like them may be left in it;
- no line of reap stops being run.

**What it costs.** When something breaks, fewer tests say so: of the script's 1,544 noticed faults, 297 rest on
a single test today, and 319 would. In group B, the one left is a bigger test, so it says less about where.

| group | tests | why they could go |
|---|---|---|
| **A. Typed out twice** | 33 | they repeat a data file, a constant or a file's exact form, so they fail only when you change it on purpose, and then you change it twice |
| **B. A small part, and again through the whole** | 134 | an encoder, reader, place or parser is checked on its own, and a test through the whole step, scan or command expects the same value |
| **C. The same check twice** | 85 | another test at the same level fails for the same faults |
| **D. Three scanners on one path** | 28 | WatermelonDS's, melonDS's and hakuX's scanners share their code, and these send the same kind of input through the same line |
| **E. Stand-ins, and things nobody gets wrong** | 23 | they check the tests' own stand-in, or need a mistake nobody makes. A few can't fail at all |

**What I'd do:** take out all five. B is the one to think about. A small test says exactly what broke; but a rule checked
once, where you'd see it, is one place to change, and those tests outlive a refactor that moves the small parts around.

**Left in on purpose:** the "scanner is registered" tests, since nothing else notices a scanner lost in a merge, and three in
`test_scan_compare` that would notice an entry lost from a list kept by hand.

### The list

Names are without their `test_`.

#### A. Typed out twice (33)
- **`test_builtin_data`** (13): `systems_are_exactly_the_49_ids`, `every_system_starts_disabled`, `33_systems_use_retroarch_and_16_standalone`, `esde_is_in_the_catalog_by_its_package_alone_so_it_comes_from_extra_apks`, `cores_are_exactly_the_24_the_systems_use`, `chipset_part_numbers_are_unique`, `one_profile_per_target_model`, `the_thor_profile_picks_no_pack_file_and_no_ds_emulator`, `the_pack_takes_only_a_version`, `ds_runs_on_watermelonds_and_melonds_stays_in_the_catalog`, `ps2_runs_on_armsx2_and_nethersx2_stays_in_the_catalog`, `xbox_runs_on_hakux_and_xemu_stays_in_the_catalog`, `a_models_file_attaches_to_its_profile`
- **`test_appdata`** (11): `the_stored_scan_is_laid_out_for_diffs`, `a_stored_scan_round_trips`, `saved_is_written_only_when_false`, `per_game_is_written_only_when_true`, `an_app_without_systems_writes_null`, `a_list_count_may_be_null`, `items_name_where_entries`, `the_shipped_settings_list_has_the_14_settings`, `the_shipped_esde_mapping_has_the_emulator_block`, `the_folder_table_is_laid_out_one_folder_per_line_sorted`, `a_controller_round_trips_through_its_json`
- **`test_scan_hakux`** (1): `the_unread_files_are_these_four_each_with_a_reason`
- **`test_scan_flycast`** (1): `the_shipped_facts`
- **`test_scan_models`** (1): `the_tables_hold_androids_numbers`
- **`test_scan_retroarch`** (1): `the_places_are_exactly_these`
- **`test_armsx2_plan`** (1): `a_first_plan_lists_each_hand_step_once`
- **`test_state`** (1): `new_state_has_empty_sections`
- **`test_cli`** (1): `workspace_paths`
- **`test_core_index`** (1): `core_url`
- **`test_pack_fetch`** (1): `asset_name`

#### B. A small part, and again through the whole (134)
- **`test_scan_android`** (24): `a_multi_select_element_is_a_string_set_with_no_values_and_no_default`, `a_long_literal_drops_its_suffix`, `a_key_named_by_a_constant_the_source_doesnt_spell_out_is_a_scanner_problem`, `a_screen_key_with_no_default_takes_the_codes_constant`, `a_constant_named_through_a_class_resolves`, `a_call_split_over_lines_is_read_as_one_call`, `a_class_holding_two_preference_files_is_routed_by_receiver`, `a_call_chained_on_the_call_that_opens_a_file_goes_to_that_file`, `a_constant_whose_value_is_on_the_next_line_resolves`, `a_code_only_string_set_read_is_a_string_set`, `a_picker_screen_key_agrees_with_a_string_set_read`, `a_skipped_function_is_not_read`, `a_brace_that_opens_again_continues_a_skipped_body`, `a_fixed_default_helper_is_read_at_its_call_sites`, `a_fixed_default_helper_without_its_token_is_a_scanner_problem`, `a_parsed_file_and_an_unmarked_file_need_no_entry`, `a_marked_file_the_spec_neither_parses_nor_lists_is_a_scanner_problem`, `the_marker_matches_an_accessor_in_any_case`, `an_unbuilt_set_is_not_swept`, `a_source_set_the_spec_doesnt_name_is_a_scanner_problem`, `every_included_module_is_swept`, `an_included_module_with_no_source_set_is_a_scanner_problem`, `a_getter_or_setter_in_a_file_read_only_for_its_opener_is_a_scanner_problem`, `an_unread_path_the_commit_lacks_is_ignored`
- **`test_settings_encoders`** (16): `keycode_writes_the_slots_keycode_in_this_arrangement`, `none_is_the_mappings_unbound_word`, `an_empty_unbound_word_is_still_a_word`, `none_with_no_unbound_word_is_unencodable`, `an_axis_only_slot_cannot_be_a_keycode`, `a_slot_with_key_and_axis_uses_the_key`, `ppsspp_binding_chords_the_modifier_first`, `ppsspp_binding_without_controller_facts_is_unencodable`, `text_uses_the_values_table_by_text`, `text_without_an_entry_is_the_value_as_text`, `device_name_is_the_pads_name`, `no_controller_facts_is_unencodable_for_a_keycode`, `dolphin_expression_names_a_key_or_an_axis_between_backticks`, `dolphin_expression_writes_the_axis_of_a_trigger_that_sends_a_key_too`, `a_slot_that_sends_both_is_its_axis_alone_for_the_encoders_that_read_it_so`, `flycast_binding_is_a_keycode_or_an_axis_and_the_modifier_comes_first`
- **`test_scan_models`** (14): `input_devices_lists_each_node_with_its_event_handler`, `getevent_ranges_take_every_abs_line_with_its_resting_value`, `getevent_events_are_keys_and_axes_with_signed_values`, `a_key_press_becomes_its_keycode`, `a_trigger_pull_becomes_an_axis_with_its_sign`, `a_hat_pushed_up_is_its_axis_below_rest`, `a_press_that_sends_both_keeps_both`, `an_unmapped_scancode_is_a_null_key_with_a_warning`, `no_events_is_no_signal`, `the_switch_is_the_one_key_that_changed`, `a_pad_dumpsys_input_has_no_block_for_is_refused_with_what_was_read`, `a_stopped_probe_keeps_what_it_read_and_the_next_stop_replaces_it`, `an_unknown_model_is_named_by_its_slug_with_a_warning`, `slots_without_stored_facts_is_refused`
- **`test_settings_wanted`** (11): `retroarch_lists_its_routes_in_mapping_order_then_its_binds`, `nintendo_layout_swaps_the_four_face_binds_when_the_app_has_no_swap_key`, `ppsspp_binds_swap_under_nintendo`, `ppsspp_hotkeys_are_chords_and_show_fps_gets_a_note`, `ppsspp_with_no_modifier_binds_each_hotkey_alone`, `esde_layout_goes_through_its_swap_key`, `melonds_hotkeys_are_skipped_with_a_modifier_set_and_listed_without`, `an_app_with_no_modifier_key_gets_no_modifier_note_with_modifier_none`, `a_by_hand_route_shows_its_values_entry`, `a_chord_of_the_modifier_with_itself_is_a_note`, `rescope_moves_route_and_bind_changes_to_the_core_override_and_drops_the_rest`
- **`test_settings_places`** (9): `retroarch_data_is_shared_RetroArch_with_path_access_else_android_data`, `a_bios_place_is_a_note_only`, `ppsspp_data_moves_by_the_picker_with_the_folder_to_create`, `ppsspp_data_picked_in_the_grant_table_is_that_folder`, `ppsspp_saves_inside_its_data_folder_stay_put`, `ppsspp_data_nowhere_yet_is_unknown_and_its_controls_file_has_no_path`, `melonds_states_follow_saves_and_move_by_a_preference`, `a_marker_in_two_folders_changes_nothing`, `a_when_key_alternative_holds_on_the_stored_default_when_the_key_is_absent`
- **`test_settings_formats`** (7): `retroarch_cfg_reads_quoted_values_and_rewrites_only_the_key`, `retroarch_cfg_appends_a_missing_key_quoted`, `ini_adds_a_missing_section_at_the_end`, `es_settings_xml_rewrites_the_value_attribute_and_escapes`, `gamelist_from_nothing_is_what_esde_writes`, `an_action_is_unbound_by_taking_its_binds_out`, `a_line_a_handler_cannot_follow_names_the_line`
- **`test_scan_release`** (6): `a_missing_third_number_counts_as_zero`, `a_two_part_tag_above_every_three_part_one_wins`, `a_letter_after_the_number_comes_after_none`, `pack_release_takes_the_entrys_github_pick`, `a_newest_release_without_an_apk_falls_back_to_the_one_before`, `a_pick_that_isnt_a_tag_is_a_scanner_problem`
- **`test_settings_controller`** (6): `plan_mode_lists_a_change_when_the_switch_differs`, `plan_mode_is_quiet_when_it_matches`, `a_one_arrangement_model_in_its_arrangement_has_no_note`, `no_controller_facts_is_a_note_and_no_command`, `apply_mode_puts_and_reads_back`, `apply_mode_writes_nothing_when_the_switch_matches`
- **`test_scan_cli`** (4): `scan_after_accept_reports_no_change`, `a_stored_scan_edited_in_its_own_form_doesnt_reproduce`, `models_accept_without_a_session_is_refused`, `cores_scan_reports_a_changed_library_name`
- **`test_wanted`** (4): `obtainium_is_left_out_when_its_install_is_off`, `the_built_in_defaults_want_obtainium_and_nothing_else`, `an_app_with_only_a_package_is_left_to_the_extras`, `an_app_missing_from_the_pack_is_a_problem`
- **`test_facts`** (4): `read_facts_needs_a_serial`, `parse_package_list`, `installed_packages_reads_the_device`, `package_info_for_a_missing_package_is_none`
- **`test_scan_cores`** (3): `a_macro_defined_in_the_same_file_is_followed`, `an_unreadable_right_hand_side_names_its_line_and_text`, `a_missing_function_or_file_is_a_scanner_problem`
- **`test_scan_git`** (3): `tags_peels_annotated_tags`, `highest_tag_compares_numbers_not_text`, `reading_a_directory_gives_none`
- **`test_plan_apply_commands`** (3): `an_outcome_that_waits_on_you_exits_2`, `two_extras_with_one_package_is_a_problem`, `a_broken_apk_cache_fails_each_app_not_the_run`
- **`test_pipeline`** (3): `an_error_before_the_steps_leaves_the_device_alone`, `steps_plan_in_order_and_see_only_earlier_steps`, `each_apply_sees_what_earlier_steps_installed`
- **`test_scan_compare`** (2): `no_stored_scan_reports_counts_not_every_key`, `reproduce_is_the_diff_of_what_accept_would_write`
- **`test_apps_plan`** (2): `get_finds_an_app_by_key_and_the_plan_iterates_in_order`, `an_app_that_fails_to_resolve_is_a_failure_of_that_app`
- **`test_core_plan`** (2): `unrecorded_cores_install_and_matching_crc_is_unchanged`, `reinstalled_retroarch_drops_the_record`
- **`test_net`** (2): `http_errors_raise_with_the_status`, `download_streams_to_a_file_and_passes_304`
- **`test_pack_model`** (2): `inline_source_becomes_an_entry`, `unsupported_source_types_are_refused`
- **`test_choose`** (2): `digit_runs_compare_as_numbers`, `arch_filter_keeps_all_when_nothing_narrows`
- **`test_scan_tree`** (1): `a_tree_knows_its_release_when_told`
- **`test_settings_scoped`** (1): `the_rom_folders_are_the_systems_own_unless_the_app_sets_one`
- **`test_cli`** (1): `workspace_option_sets_the_root`
- **`test_apk_inspect`** (1): `not_a_zip_is_an_apk_error`
- **`test_html_source`** (1): `no_matching_link_is_an_error`

#### C. The same check twice (85)
- **`test_scan_ppsspp`** (12): `per_game_keys_are_marked`, `sections_come_from_the_section_table`, `an_unresolved_constant_is_a_scanner_problem`, `a_touch_position_s_scale_has_no_default`, `an_unreadable_setting_line_is_a_scanner_problem`, `a_normal_flavor_only_in_source_sets_is_a_scanner_problem`, `the_portrait_reset_s_members_have_no_default_in_portrait`, `the_portrait_reset_s_member_names_come_from_source`, `never_saved_keys_and_the_files_that_keep_them`, `a_callback_or_a_call_has_no_default`, `a_block_struct_initializer_wins_over_the_line_literal`, `a_setter_under_an_if_is_the_android_build_s`
- **`test_settings_step`** (10): `dolphins_pad_is_tied_to_this_models_and_written_whole`, `overrides_switched_off_note_and_write_nothing_scoped`, `a_core_override_gets_the_four_face_binds_swapped_and_apply_creates_it`, `a_scoped_file_that_isnt_there_closes_the_app`, `a_scoped_file_whose_every_key_matches_the_file_below_is_never_created`, `a_folder_of_roms_is_never_moved_from_though_an_app_keeps_its_saves_there`, `a_first_run_is_closed_as_soon_as_its_files_are_there`, `a_by_hand_mapping_lists_every_setting_with_where`, `a_storage_written_with_a_trailing_slash_finds_the_same_places`, `a_cards_root_as_the_rom_folder_is_picked_system_by_system`
- **`test_appdata`** (10): `a_missing_stored_scan_is_none`, `an_unreadable_stored_scan_is_a_config_error`, `binding_is_a_type_and_the_rest_stay_closed`, `string_set_is_a_type_and_carries_no_values`, `a_system_place_holds_system`, `uses_lists_file_routes_only`, `a_one_key_path_may_be_a_string`, `folders_refuse_a_slash_and_an_empty_name`, `load_core_is_none_without_the_file`, `apps_folders_is_empty_without_the_file`
- **`test_validate`** (6): `settings_are_checked_inside_profiles_too`, `the_resolved_config_needs_a_value_for_every_setting`, `raw_values_are_checked_by_the_keys_type`, `a_raw_string_with_a_line_break_is_refused_in_es_settings_xml`, `the_shipped_ppsspp_mapping_refuses_a_psp_folder`, `core_options_are_refused_even_with_stored_core_facts`
- **`test_settings_flycast`** (4): `the_novas_fast_forward_is_on_the_triggers_key_which_comes_before_its_axis`, `a_hotkey_set_to_none_is_unbound_and_stays_so`, `without_a_modifier_a_hotkey_has_its_button_to_itself`, `a_pads_file_of_another_version_is_a_problem_and_kept`
- **`test_scan_flycast`** (3): `a_file_that_sets_the_home_folder_may_not_define_an_option`, `the_release_s_own_version_name_isnt_newer_than_the_mapping`, `dreamcast_and_naomi_each_get_their_own_folder_to_pick`
- **`test_scan_retroarch`** (3): `hotkeys_have_no_player_number`, `other_files_keys_are_left_out`, `a_moved_override_function_is_a_scanner_problem`
- **`test_apk_inspect`** (3): `target_sdk_defaults_to_min_sdk`, `a_zip_without_a_manifest_is_an_apk_error`, `any_compression_method_raises_nothing_but_apk_error`
- **`test_scan_flycastoptions`** (2): `only_what_an_android_build_compiles_is_read`, `an_array_is_one_option_for_each_element`
- **`test_armsx2_plan`** (2): `with_ps2_enabled_the_pick_is_its_own_folder`, `a_data_folder_is_a_pick_until_it_is_granted`
- **`test_settings_dolphin`** (2): `dolphins_own_save_leaves_nothing_to_write`, `the_nintendo_layout_swaps_the_face_buttons`
- **`test_plan_apply_commands`** (2): `apply_asks_and_a_no_changes_nothing`, `extra_apk_supersedes_pack_app`
- **`test_devices_command`** (2): `select_refuses_to_guess_between_devices`, `devices_command_shows_unauthorized_with_a_hint`
- **`test_facts`** (2): `parse_getprop`, `dumpsys_without_those_lines_leaves_them_empty`
- **`test_github_source`** (2): `bundles_stay_candidates`, `empty_version_tag_is_refused`
- **`test_scan_dolphin`** (1): `each_system_goes_to_its_file_and_the_ones_with_none_are_left_out`
- **`test_resolve`** (1): `the_scheme_resolves_with_its_sources`
- **`test_merge`** (1): `maps_merge_and_scalars_replace`
- **`test_match`** (1): `unknown_or_empty_soc_has_no_family`
- **`test_config_show`** (1): `a_secret_raw_key_is_not_printed`
- **`test_state`** (1): `write_json_atomic_replaces_the_file_and_leaves_no_temp_file`
- **`test_cores_commands`** (1): `reinstall_cores_sideloads_again`
- **`test_obtainium_commands`** (1): `a_record_that_still_names_a_variant_is_no_reason_to_send_and_loses_it_on_the_next_write`
- **`test_apps_plan`** (1): `an_extra_that_replaces_a_pack_app_takes_its_key_and_its_grants`
- **`test_app_plan`** (1): `not_installed_is_install`
- **`test_grants`** (1): `apply_grant_uses_pm_for_permissions_and_appops_for_app_ops`
- **`test_access`** (1): `on_sdk_28_and_lower_every_app_has_legacy_storage_and_no_all_files_access`
- **`test_axml`** (1): `manifest_without_package_is_an_error`
- **`test_core_plan`** (1): `reinstall_flag_installs_everything`
- **`test_sideload`** (1): `silent_sideload_is_reported_and_cleaned_up`
- **`test_net`** (1): `redirect_handler_allows_https`
- **`test_pack_fetch`** (1): `a_pinned_tag_before_v8_takes_its_standard_file`
- **`test_pack_model`** (1): `pack_lookup_by_id`
- **`test_html_source`** (1): `trailing_punctuation_is_trimmed_from_text_urls`
- **`test_resolve_entry`** (1): `a_chosen_bundle_is_refused`

#### D. Three scanners on one path (28)
- **`test_scan_watermelonds`** (16): `newest_takes_a_final_release_over_the_candidates_before_it`, `the_places_are_exactly_ten_and_there_is_no_data_place`, `0_8_1s_keys_land_with_their_types`, `the_github_state_file_holds_two_keys`, `the_forks_screen_shapes_are_typed`, `a_row_class_that_starts_persisting_is_a_scanner_problem`, `the_enum_helper_gives_code_defaults`, `a_constant_named_through_the_shader_library_resolves`, `the_retroachievements_stores_keys`, `the_mirrors_restore_is_skipped_by_name`, `the_rom_saves_and_states_places_are_melonds_shapes`, `the_two_bios_folders_are_melonds`, `build_version_and_input`, `where_covers_every_fact`, `the_release_receiver_is_read`, `a_new_source_set_is_a_scanner_problem`
- **`test_scan_melonds`** (10): `a_screen_key_without_an_xml_default_takes_the_codes_literal`, `a_github_screen_replaces_mains_of_the_same_name`, `an_app_fragment_is_followed`, `a_custom_preference_class_is_read_for_what_it_persists`, `the_backup_manager_is_read_with_its_restore_loop_skipped`, `a_key_named_by_a_constant_resolves_and_an_unknown_one_is_a_scanner_problem`, `a_second_call_on_a_line_with_an_unknown_key_is_a_scanner_problem`, `a_computed_code_default_is_none`, `the_preference_files_are_private_places`, `the_places_are_exactly_seven_and_there_is_no_data_place`
- **`test_scan_hakux`** (2): `a_new_module_or_source_set_is_a_scanner_problem`, `a_preferences_file_whose_name_isnt_spelled_out_is_a_scanner_problem`

#### E. Stand-ins, and things nobody gets wrong (23)
- **`test_scan_watermelonds`** (2): `the_dsi_pick_still_reads_in_its_screen_shape`, `the_sweep_is_quiet_on_the_made_up_tree_and_every_unread_file_is_marked`
- **`test_scan_flycast`** (2): `a_missing_file_is_a_scanner_problem`, `every_line_a_pads_file_rests_on_is_needed`
- **`test_settings_encoders`** (2): `a_hotkey_set_to_none_is_the_unbound_word_even_with_a_chord`, `text_writes_none_even_with_a_chord`
- **`test_appdata`** (2): `a_stored_scan_has_no_at_volume_root`, `apps_folders_reads_the_table_beside_apps_once`
- **`test_scan_ppsspp`** (1): `a_missing_file_is_a_scanner_problem`
- **`test_scan_esde`** (1): `a_missing_file_is_a_scanner_problem`
- **`test_scan_android`** (1): `an_empty_fixed_default_is_recorded_as_given`
- **`test_scan_armsx2`** (1): `the_unread_list_names_each_file_once`
- **`test_scan_compare`** (1): `reproduce_sees_a_line_separator_inside_a_value`
- **`test_scan_retroarch`** (1): `every_file_taking_keys_listed_elsewhere_takes_them_all`
- **`test_settings_step`** (1): `a_systems_own_pick_leaves_no_warning_and_is_no_place_reap_found`
- **`test_resolve`** (1): `core_is_ignored_when_emulator_is_not_retroarch`
- **`test_state`** (1): `write_json_atomic_can_write_compact`
- **`test_settings_places`** (1): `a_scoped_place_never_takes_the_pads_name`
- **`test_settings_formats`** (1): `gamelist_reads_only_its_one_key`
- **`test_adb`** (1): `the_fake_device_reads_pushes_copies_removes_its_copies_and_makes_folders`
- **`test_core_index`** (1): `a_failed_index_fetch_is_not_cached`
- **`test_sideload`** (1): `logcat_is_never_cleared`
- **`test_net`** (1): `a_net_error_from_the_opener_passes_through`

### Fourteen tests that go with their code, or stay with it

Each is the only test of a line that nothing reaches today: not the shipped data, nor any config you could write. One takes a
probe's folder renamed by hand. Deleting the test alone would leave the line untested, so the choice is both or neither.
They aren't counted above.

- `settings/encoders.py:41`: `test_settings_encoders`, `none_is_the_values_entry_for_none_before_the_unbound_word`
- `settings/encoders.py:52`: `test_settings_encoders`, `a_name_that_isnt_a_slot_is_a_programming_error`
- `settings/encoders.py:117`: `test_settings_encoders`, `dolphin_expression_writes_none_as_the_unbound_word_and_refuses_a_chord`
- `settings/encoders.py:154`: `test_settings_encoders`, `device_name_without_controller_facts_is_unencodable`
- `settings/wanted.py:219-220`: `test_settings_wanted`, `no_bind_is_written_without_the_device_key`
- `settings/places.py:376`: `test_settings_places`, `places_referring_to_each_other_in_a_loop_are_one_note`
- `settings/step.py:315-316`: `test_settings_step`, `a_scoped_instance_reap_cannot_place_is_a_problem_never_a_wait`
- `settings/scoped.py:284-285`: `test_settings_step`, `a_system_with_no_folder_known_gets_a_note`
- `scan/apps/android.py:161`: `test_scan_android`, `a_spec_with_markers_needs_built_sets`
- `scan/apps/retroarch.py:298`: `test_scan_retroarch`, `key_strings_that_never_close_are_a_scanner_problem`
- `scan/cli.py:375`: `test_scan_cli`, `models_accept_refuses_a_session_for_another_profile`
- `scan/cores.py:126`: `test_scan_cores`, `an_empty_library_name_is_a_scanner_problem`
- `scan/gitcache.py:92, :117`: `test_scan_git`, `reading_a_source_that_was_never_fetched_is_a_scan_error`
- `scan/models.py:805`: `test_scan_models`, `a_refusal_with_no_session_name_writes_nothing`

### Three that don't check what their name says

To mend, not remove.

- `test_resolve`: `serial_beats_model_beats_chipset_regardless_of_file_order` only checks that serial wins (N6).
- `test_scan_ppsspp`: `newest_is_the_highest_two_or_three_part_tag` passes when two-part tags aren't read at all. A slip
  there and `reap-scan` never sees PPSSPP v2.1; all 1,780 cases stay green.
- `test_devices_command`: `select_with_no_usable_device_explains_why` passes with its own check taken out
  (`commands/common.py:131`).

## The case set

1,327 test functions in 72 files, 1,781 cases once the tables are counted out, in 20,583 lines. Another 2,235 lines are
stand-ins and made-up app source. The scanners' tests are half of it: 552 functions in 10,279 lines, for 46% of the code.
The suite runs 95.9% of the lines inside reap's functions.

"What it covers" gives the modules a file mostly works on, with the share of each one's lines it runs.

| test file | functions | cases | lines | what it covers |
|---|---|---|---|---|
| `test_settings_step` | 112 | 130 | 1,992 | settings/step.py 99%, appdata/scan.py 76%, settings/places.py 85% |
| `test_scan_watermelonds` | 32 | 32 | 1,615 | scan/apps/melondsfamily.py 89%, scan/apps/android.py 83%, appdata/scan.py 30% |
| `test_scan_ppsspp` | 76 | 91 | 1,551 | scan/apps/ppsspp.py 93%, appdata/scan.py 27%, scan/apps/cpp.py 54% |
| `test_appdata` | 82 | 128 | 1,216 | appdata/scan.py 98%, appdata/mapping.py 94%, appdata/controller.py 89% |
| `test_scan_android` | 57 | 62 | 945 | scan/apps/android.py 84%, scan/tree.py 42%, appdata/scan.py 11% |
| `test_scan_dolphin` | 35 | 85 | 913 | scan/apps/dolphin.py 96%, appdata/scan.py 29%, scan/apps/cpp.py 80% |
| `test_scan_models` | 51 | 51 | 901 | scan/models.py 97%, appdata/controller.py 78%, appdata/common.py 40% |
| `test_scan_retroarch` | 38 | 42 | 661 | scan/apps/retroarch.py 94%, appdata/scan.py 26%, scan/tree.py 29% |
| `test_scan_cli` | 44 | 54 | 626 | scan/models.py 79%, scan/cli.py 93%, appdata/scan.py 54% |
| `test_scan_esde` | 33 | 33 | 576 | scan/apps/esde.py 90%, appdata/scan.py 28%, scan/apps/cpp.py 59% |
| `test_scan_melonds` | 51 | 51 | 493 | scan/apps/melondsfamily.py 91%, scan/apps/android.py 74%, appdata/scan.py 30% |
| `test_plan_apply_commands` | 22 | 31 | 437 | pipeline.py 93%, settings/step.py 67%, commands/plan_apply.py 97% |
| `test_settings_places` | 29 | 29 | 404 | settings/places.py 93%, appdata/scan.py 74%, appdata/common.py 27% |
| `test_scan_flycast` | 35 | 126 | 399 | scan/apps/flycast.py 99%, appdata/scan.py 69%, scan/apps/flycastoptions.py 87% |
| `test_settings_wanted` | 38 | 40 | 394 | settings/wanted.py 99%, appdata/scan.py 75%, appdata/mapping.py 60% |
| `test_validate` | 42 | 43 | 385 | appdata/scan.py 81%, config/validate.py 86%, appdata/mapping.py 45% |
| `test_scan_armsx2` | 14 | 88 | 380 | scan/apps/armsx2.py 99%, appdata/scan.py 60%, pack/fetch.py 58% |
| `test_scan_hakux` | 16 | 47 | 350 | scan/apps/hakux.py 100%, pack/fetch.py 58%, appdata/scan.py 24% |
| `test_settings_formats` | 33 | 54 | 297 | settings/formats.py 98% |
| `test_cores_commands` | 12 | 12 | 264 | cores/step.py 93%, cli.py 80%, appdata/scan.py 65% |
| `test_adb` | 16 | 16 | 238 | device/adb.py 86% |
| `test_scan_git` | 14 | 14 | 224 | scan/gitcache.py 97%, scan/release.py 40% |
| `test_apps_plan` | 11 | 11 | 205 | install/step.py 83%, apk/axml.py 73%, install/wanted.py 87% |
| `test_settings_encoders` | 30 | 30 | 199 | appdata/controller.py 78%, settings/encoders.py 100%, appdata/common.py 53% |
| `test_obtainium_commands` | 10 | 10 | 195 | state.py 90%, obtainium/step.py 92%, cli.py 80% |
| `test_scan_compare` | 16 | 16 | 194 | scan/compare.py 100%, appdata/scan.py 47%, appdata/common.py 23% |
| `test_builtin_data` | 23 | 23 | 190 | appdata/scan.py 64%, appdata/controller.py 78%, config/builtin.py 100% |
| `test_resolve` | 13 | 13 | 179 | config/resolve.py 100%, appdata/controller.py 42%, appdata/settings.py 48% |
| `test_settings_flycast` | 9 | 10 | 178 | settings/step.py 74%, settings/formats.py 52%, appdata/scan.py 68% |
| `test_net` | 17 | 20 | 176 | net.py 86% |
| `test_facts` | 15 | 15 | 166 | device/facts.py 98% |
| `test_devices_command` | 14 | 14 | 158 | commands/common.py 94%, cli.py 76%, appdata/controller.py 78% |
| `test_pack_fetch` | 12 | 26 | 151 | pack/fetch.py 95%, net.py 33%, pack/model.py 50% |
| `test_apk_inspect` | 13 | 17 | 148 | apk/axml.py 81%, apk/signing.py 97%, apk/inspect.py 100% |
| `test_scan_cores` | 16 | 16 | 139 | scan/cores.py 100%, scan/tree.py 33%, appdata/cores.py 12% |
| `test_app_plan` | 13 | 16 | 133 | install/plan.py 98%, apk/signing.py 88%, state.py 12% |
| `test_core_fetch` | 7 | 13 | 129 | cores/fetch.py 100%, net.py 29% |
| `test_pipeline` | 8 | 8 | 129 | pipeline.py 93%, appdata/controller.py 78%, config/builtin.py 85% |
| `test_settings_dolphin` | 6 | 7 | 123 | settings/step.py 73%, device/facts.py 70%, appdata/scan.py 68% |
| `test_html_source` | 13 | 13 | 117 | pack/links.py 96%, pack/html.py 94%, pack/compare.py 88% |
| `test_adding_a_setting` | 3 | 3 | 114 | settings/step.py 69%, appdata/scan.py 53%, appdata/mapping.py 37% |
| `test_apply_apps` | 7 | 7 | 108 | install/apply.py 100%, state.py 52% |
| `test_access` | 11 | 11 | 104 | access.py 100%, apk/inspect.py 92%, apk/axml.py 77% |
| `test_doctor` | 11 | 11 | 104 | cli.py 78%, appdata/controller.py 78%, commands/doctor.py 91% |
| `test_scan_release` | 9 | 9 | 104 | scan/release.py 86%, pack/fetch.py 58%, pack/github.py 76% |
| `test_wanted` | 7 | 8 | 104 | install/wanted.py 82%, pack/model.py 76%, appdata/controller.py 78% |
| `test_github_source` | 11 | 11 | 102 | pack/github.py 93%, net.py 33%, pack/choose.py 30% |
| `test_apk_cache` | 7 | 12 | 101 | install/cache.py 98%, net.py 29%, apk/inspect.py 20% |
| `test_scan_flycastoptions` | 8 | 41 | 100 | scan/apps/flycastoptions.py 96%, scan/apps/cpp.py 54%, scan/tree.py 33% |
| `test_pack_model` | 11 | 11 | 96 | pack/model.py 92%, pack/settings.py 100% |
| `test_architecture` | 3 | 3 | 94 | none of reap's code |
| `test_grants` | 7 | 7 | 93 | install/grants.py 100%, apk/inspect.py 92%, apk/axml.py 77% |
| `test_armsx2_plan` | 5 | 5 | 89 | appdata/scan.py 60%, appdata/controller.py 78%, appdata/mapping.py 33% |
| `test_core_plan` | 9 | 9 | 89 | cores/plan.py 100%, cores/index.py 23% |
| `test_sideload` | 7 | 8 | 88 | cores/sideload.py 97% |
| `test_state` | 6 | 6 | 83 | state.py 81% |
| `test_config_show` | 7 | 7 | 82 | appdata/scan.py 68%, cli.py 76%, config/show.py 100% |
| `test_settings_controller` | 9 | 9 | 80 | settings/controller.py 100% |
| `test_resolve_entry` | 8 | 8 | 78 | pack/resolve.py 83%, pack/github.py 69%, net.py 33% |
| `test_core_index` | 8 | 9 | 68 | cores/index.py 100%, net.py 27% |
| `test_axml` | 8 | 11 | 62 | apk/axml.py 86% |
| `test_cli` | 5 | 5 | 61 | cli.py 86%, workspace.py 100%, commands/plan_apply.py 26% |
| `test_obtainium_link` | 4 | 5 | 60 | pack/model.py 63%, obtainium/link.py 100% |
| `test_scan_tree` | 4 | 4 | 60 | scan/tree.py 92% |
| `test_choose` | 8 | 8 | 54 | pack/compare.py 96%, pack/choose.py 95% |
| `test_match` | 5 | 5 | 47 | config/match.py 100% |
| `test_merge` | 4 | 4 | 47 | config/merge.py 94% |
| `test_scan_cpp` | 2 | 2 | 41 | scan/apps/cpp.py 42% |
| `test_docs_terms` | 1 | 1 | 34 | none of reap's code |
| `test_settings_scoped` | 2 | 2 | 30 | settings/scoped.py 5%, appdata/common.py 7% |
| `test_live` | 1 | 1 | 29 | none of reap's code |
| `test_scan_apps` | 1 | 1 | 7 | none of reap's code |

## Progress
- 2026-12-22 18:35 CST: read `CLAUDE.md`, `docs/spec.md`, `docs/architecture.md` and section 5 of the old-project survey.
  Working from `97582d4`, which was `main` as this started.
- 2026-12-22 18:36 CST: baseline in a copy: 1,780 cases passed, 1 skipped (the live network test). The 45 faults written
  down and committed; each applies once and compiles.
- 2026-12-22 18:38 CST: all 45 run. 40 noticed, 5 not.
- 2026-12-22 18:50 CST: four more, chosen around the misses, went unnoticed. Seven readers on Opus started on the suite.
- ~2026-12-22 19:10 CST: the app restarted. The work stood still until 20:42, and nothing was lost.
- 2026-12-22 20:46 CST: the script's faults, 36 slips in the shipped data and six readers' lists in. Every fault named in
  N1 to N14 run against the whole suite.
- 2026-12-22 21:01 CST: the readers' reasons for the tests with no twin read again against the code. One was wrong:
  a config's `raw.pad_map` does reach the line it called unreachable, so `only_inputs_are_written_to_a_pads_file` stays.
- 2026-12-22 21:08 CST: the list settled and checked with fresh faults. The rest of the suite passes without it. This report
  written, and the whole suite run with it in place, on Python 3.13 and 3.11: 1,780 passed, 1 skipped on each.

## Open / blocked
- **Which groups go, A to E.** Waiting on you.
- **Whether to close the gaps,** as [above](#what-would-close-them). Waiting on you.
- **The fourteen tests of lines nothing reaches:** code and test, or neither. Waiting on you.
- **Seen on the way, not looked into:** `is_secret` in `scan/apps/melonds.py:130` and `watermelonds.py:201` is called by
  nothing but its tests. `scan/compare.py`'s two lists of fields are kept by hand, and 13 of their 22 entries could be
  lost with no test noticing; taken from the facts themselves, they'd need none. No test has a damaged APK in `extra-apks/`
  (`install/step.py:174-176`), so nothing would notice if `plan` left it out without a word.
- **No lines were added to `tasks/backlog.md`:** the task said to commit this file alone.
- **What this can't tell you:** whether the tests' made-up app source still looks like the real thing. Every fault here was
  in reap, never in what reap reads.

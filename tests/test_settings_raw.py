"""An app's own keys from the config, `apps.<app>.raw` (docs/topics/writing.md#an-apps-own-keys), through the settings
step with the shipped facts."""

import dataclasses
import json

import pytest

from reap.appdata import Apps, find_key, raw_text, same_value
from reap.run import Outcome
from reap.settings.formats import parse
from tests.test_settings_flycast import on, pad_file
from tests.test_settings_step import (
    CFG, CFG_PATH, CORE_CFG, ES_SETTINGS, OVERRIDES_ON, PS2, PSP, RA_CONFIG, READ, RETROARCH, SNES, STORAGE, TREE, WRITE, bench, copied, esde_bench, install,
    key_of, melonds_bench, nova_bench, nova_device, planned, ppsspp_bench, rom_bench, set_lines,
)


def raw(app, file, keys):
    return f"apps: {{{app}: {{raw: {{{file}: {json.dumps(keys)}}}}}}}\n"


def secrets(tmp_path, **named):
    """The workspace's secrets.yaml."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "secrets.yaml").write_text("".join(f"{name}: {json.dumps(value)}\n" for name, value in named.items()), encoding="utf-8")


def line_for(plan, key):
    (line,) = [line for line in set_lines(plan) if key_of(line) == key]
    return line


def test_a_raw_key_is_listed_written_read_back_and_quiet_once_the_app_saves_it_its_own_way(tmp_path):
    keys = {"quit_press_twice": False, "menu_scale_factor": 0.5, "cheevos_password": "secret:cheevos"}
    secrets(tmp_path, cheevos="hunter2")
    b = nova_bench(tmp_path, config=SNES + raw("retroarch", "retroarch.cfg", keys))
    b.dev.remote_files[CFG_PATH] += b'quit_press_twice = "true"\n'
    plan = b.step.plan(b.run, b.earlier)
    assert line_for(plan, "quit_press_twice").endswith("'true' -> 'false'   (apps.retroarch.raw)")
    assert line_for(plan, "cheevos_password").endswith("(absent) -> (secret)   (apps.retroarch.raw)")
    assert "hunter2" not in "\n".join([*plan.lines, *plan.notes])
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[-1] == Outcome(True, "retroarch: wrote 16 keys in retroarch.cfg")  # 13 of the settings' and these
    written = b.dev.remote_files[CFG_PATH]
    assert b'quit_press_twice = "false"\n' in written and b'cheevos_password = "hunter2"\n' in written
    b.dev.remote_files[CFG_PATH] = written.replace(b'"0.5"', b'"0.500000"')
    again = b.step.plan(b.run, b.earlier)
    assert set_lines(again) == [] and not again.changes


def test_a_choice_the_app_holds_as_a_number_is_added_in_a_numbers_element(tmp_path):  # ES-DE takes no number from <string>
    b = esde_bench(tmp_path, raw("esde", "es_settings.xml", {"ScreenRotate": 90, "StartupView": "gamelist"}))
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    written = b.dev.remote_files[ES_SETTINGS]
    assert b'<int name="ScreenRotate" value="90" />' in written and b'<string name="StartupView" value="gamelist" />' in written


def test_a_raw_key_beats_a_setting_and_plan_names_both(tmp_path):
    config = SNES + "settings: {display: {filter: nearest}}\n" + raw("retroarch", "retroarch.cfg", {"video_smooth": True})
    b = nova_bench(tmp_path, config=config)
    plan = b.step.plan(b.run, b.earlier)
    assert line_for(plan, "video_smooth").endswith("-> 'true'   (apps.retroarch.raw, over display.filter)")
    note = "retroarch display.filter: apps.retroarch.raw sets video_smooth instead"
    assert plan.notes.count(note) == 1
    b.step.apply(b.run, plan, b.earlier)
    again = b.step.plan(b.run, b.earlier)  # your setting still does nothing, so the note stays
    assert set_lines(again) == [] and note in again.notes


def test_a_raw_key_isnt_put_back_core_by_core_or_system_by_system_by_a_built_in_setting(tmp_path):
    config = "systems: {nintendo_game_boy: {enabled: true}}\n"  # whose whole-number scaling is worked out as true here

    def scaled(folder, extra):
        dev = nova_device()
        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
        dev.remote_files[CFG_PATH] = OVERRIDES_ON
        dev.remote_dirs.add(RA_CONFIG)
        b = bench(tmp_path / folder, dev, [planned(tmp_path / folder, "retroarch", RETROARCH)], config=config + extra, held=(1920, 1080))
        return [line for line in set_lines(b.step.plan(b.run, b.earlier)) if key_of(line) == "video_scale_integer"]

    assert [line[34:58].strip() for line in scaled("without", "")] == ["Gambatte/gb.cfg"]
    assert scaled("with", raw("retroarch", "retroarch.cfg", {"video_scale_integer": False})) == []


def test_a_setting_of_yours_for_one_core_stands_over_the_apps_raw_key(tmp_path):
    config = SNES + "cores: {snes9x: {settings: {display: {filter: nearest}}}}\n" + raw("retroarch", "retroarch.cfg", {"video_smooth": True})
    b = nova_bench(tmp_path, config=config)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert b'video_smooth = "true"\n' in b.dev.remote_files[CFG_PATH]
    assert b.dev.remote_files[CORE_CFG] == b'video_smooth = "false"\n'


def test_a_cores_own_value_for_a_raw_key_no_setting_writes_is_left_and_noted(tmp_path):
    b = nova_bench(tmp_path, config=SNES + raw("retroarch", "retroarch.cfg", {"quit_press_twice": False}))
    said = "retroarch: Snes9x/Snes9x.cfg sets quit_press_twice for the games it covers; reap leaves it"
    b.dev.remote_files[CORE_CFG] = b'quit_press_twice = "false"\n'
    assert said not in b.step.plan(b.run, b.earlier).notes  # it holds what you asked for
    b.dev.remote_files[CORE_CFG] = b'quit_press_twice = "true"\n'
    plan = b.step.plan(b.run, b.earlier)
    assert said in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[CORE_CFG] == b'quit_press_twice = "true"\n'


def test_a_private_key_is_yours_to_do_and_the_setting_it_beats_is_not_asked_for_too(tmp_path):
    config = "systems: {sony_playstation_2: {enabled: true}}\nsettings: {display: {filter: bilinear}}\n"
    keys = {"config.global": {"displayBilinear": 0, "aspectRatio": 1}}  # Nearest, and Auto, which ARMSX2 starts at
    b = rom_bench(tmp_path, "armsx2", config + raw("armsx2", "ARMSX2.xml", keys))
    plan = b.step.plan(b.run, b.earlier)
    asked = [line[34:] for line in plan.lines if "Display Filter" in line or "aspectRatio" in line]
    assert asked == ["raw ARMSX2.xml config.global/displayBilinear: All Settings > Renderer > Display Effects: Display Filter = Nearest"]
    b.step.apply(b.run, plan, b.earlier)
    assert not b.dev.pushed and b.run.state.listed("armsx2")["display.filter"] == asked[0]


def test_a_private_key_with_no_name_in_the_app_is_a_note_and_a_secret_one_is_never_recorded(tmp_path):
    file = "me.magnum.melonds_preferences.xml"
    keys = {"firmware_settings_nickname": "secret:mine", "ra_token": "secret:mine"}
    secrets(tmp_path, mine="hunter2")
    b = melonds_bench(tmp_path, "apps: {melonds: {install: true, raw: {%s: %s}}}\n" % (file, json.dumps(keys)))
    plan = b.step.plan(b.run, b.earlier)
    assert [line[34:] for line in plan.lines if "nickname" in line][0].endswith("= (secret), in melonds's settings")
    assert (f"melonds: reap can't write {file} ra_token, which is in the app's own storage, and doesn't know where the app"
            " shows it") in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    assert "hunter2" not in b.run.state.path.read_text() + "\n".join([*plan.lines, *plan.notes])


def test_a_setting_of_yours_for_one_system_stands_and_its_own_file_is_left(tmp_path):
    config = "systems: {nintendo_snes: {enabled: true, settings: {display: {filter: nearest}}}}\n"
    b = nova_bench(tmp_path, config=config + raw("retroarch", "retroarch.cfg", {"video_smooth": True, "quit_press_twice": False}))
    snes = f"{RA_CONFIG}/Snes9x/snes.cfg"
    b.dev.remote_files[snes] = b'quit_press_twice = "true"\n'
    plan = b.step.plan(b.run, b.earlier)
    assert "retroarch: Snes9x/snes.cfg sets quit_press_twice for the games it covers; reap leaves it" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[snes] == b'quit_press_twice = "true"\nvideo_smooth = "false"\n'


@pytest.mark.parametrize("app, key, value, written", [
    ("ppsspp", ("General", "GridView4"), True, "True"),  # no stored default: spelled as the file's other keys are
    ("retroarch", ("audio_respect_silent_mode",), False, "false"),
    ("flycast", ("config", "rend.WideScreen"), True, "yes"),
    ("ppsspp", ("Graphics", "GraphicsBackend"), 3, "3 (VULKAN)"),  # the app's own form of a choice
    ("dolphin", ("Core", "MEM1Size"), "1F", "0x1F"), ("dolphin", ("Core", "CustomRTCValue"), "1F", "0x1F"),
    ("retroarch", ("video_message_color",), "ffff00", "ffff00"),
])
def test_a_raw_value_is_spelled_as_the_app_writes_it(app, key, value, written):
    facts = Apps().stored(app).facts
    stored = next(each for each in facts.keys if each.key == key)
    assert raw_text(facts, stored, value) == written


def test_a_number_is_one_value_in_any_of_its_forms():
    facts = Apps().stored("retroarch").facts
    scale, smooth = find_key(facts, "retroarch.cfg", ("menu_scale_factor",)), find_key(facts, "retroarch.cfg", ("video_smooth",))
    assert same_value(scale, "0.750000", "0.75") and not same_value(scale, "0.750000", "0.751")
    assert same_value(scale, "60.098801", "60.0988") and not same_value(scale, "60.0988", "60.0989")  # a 32-bit float, saved
    memory = find_key(Apps().stored("dolphin").facts, "Dolphin.ini", ("Core", "MEM1Size"))
    assert same_value(memory, "0x0000001f", "0x1F") and not same_value(memory, "0x10", "0x1F")
    assert not same_value(scale, "default", "0.75") and not same_value(smooth, "1", "true")


def test_a_raw_bind_has_its_input_before_a_setting_that_wants_it(tmp_path):  # Flycast gives an input one action
    b = on(tmp_path, settings=raw("flycast", "pad_map", {"btn_z": "109,99"}))  # the menu hotkey's chord
    plan = b.step.plan(b.run, b.earlier)
    assert "flycast hotkeys.menu: raw pad_map btn_z has that button" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    pad = parse("flycast_mapping", b.dev.remote_files[pad_file()])
    assert pad.get(("btn_z",)) == "109,99" and pad.get(("btn_menu",)) is None
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


MELONDS_FILE = "me.magnum.melonds_preferences.xml"


def melonds_run(tmp_path, dev, extra="", **keys):
    """melonDS with `keys` raw, planned, applied and recorded: its device, the plan's lines for you that name a raw key,
    and all it asks of you."""
    entry = {"install": True, "raw": {MELONDS_FILE: keys}} if keys else {"install": True}
    b = melonds_bench(tmp_path, f"apps: {json.dumps({'melonds': entry})}\n{extra}", dev)
    plan = b.step.plan(b.run, b.earlier)
    b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    return b.dev, [line[34:] for line in plan.lines if line.startswith("  by hand")], [each.text for each in plan.asked]


def test_going_back_to_what_the_app_starts_with_is_a_step_once_another_value_was_asked_for(tmp_path):  # Review Focus 1
    step = f"raw {MELONDS_FILE} volume: Volume = %s, in melonds's settings"
    dev, listed, asked = melonds_run(tmp_path, None, volume=256)  # what melonDS starts with, and nothing else was asked for
    assert not any("volume" in text for text in listed + asked)
    assert step % 100 in melonds_run(tmp_path, dev, volume=100)[1]
    _dev, listed, asked = melonds_run(tmp_path, dev, volume=256)
    assert step % 256 in listed and step % 256 in asked
    _dev, listed, asked = melonds_run(tmp_path, dev, volume=256)
    assert step % 256 not in listed and step % 256 in asked


def test_a_raw_key_from_several_tiers_is_one_line_with_the_most_specific_value(tmp_path):  # Review Focus 2
    def profile(match, value):
        return {"name": match, "match": {match: {"chipset": "mine", "model": "Retroid Pocket Nova", "serial": "NOVA0001"}[match]},
                "apps": {"retroarch": {"raw": {"retroarch.cfg": {"menu_scale_factor": value}}}}}

    def lines(folder, *profiles):
        dev = nova_device()
        dev.props["ro.soc.model"] = "MINE1"
        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
        dev.remote_files[CFG_PATH] = CFG
        config = SNES + "chipsets: {mine: {soc_models: [MINE1]}}\n" + f"profiles: {json.dumps(profiles)}\n"
        b = bench(tmp_path / folder, dev, [planned(tmp_path / folder, "retroarch", RETROARCH)], config=config)
        plan = b.step.plan(b.run, b.earlier)
        assert not any("menu_scale_factor" in note for note in plan.notes)
        return [line.rpartition(" -> ")[2] for line in set_lines(plan) if key_of(line) == "menu_scale_factor"]

    chipset, model, serial = profile("chipset", 0.5), profile("model", 0.6), profile("serial", 0.9)
    assert lines("chipset", chipset) == ["'0.5'   (apps.retroarch.raw)"]
    assert lines("model", model, chipset) == ["'0.6'   (apps.retroarch.raw)"]
    assert lines("serial", serial, model, chipset) == ["'0.9'   (apps.retroarch.raw)"]


def test_a_raw_key_in_a_file_the_app_hasnt_made_waits_and_by_hand_says_to_open_the_app(tmp_path):  # Review Focus 3
    b = on(tmp_path, settings=raw("flycast", "pad_map", {"btn_z": "110"}), pads=())
    plan = b.step.plan(b.run, b.earlier)
    assert line_for(plan, "btn_z").endswith("(absent) -> '110'   (apps.flycast.raw)")
    first = "open flycast once, press any button on the pad and leave it"
    assert f"{first}, then run reap apply" in [each.text for each in plan.asked if not each.unseen]
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert Outcome(True, f"flycast: pad_map doesn't exist yet; {first}, then run again", pending=True) in outcomes
    assert pad_file() not in b.dev.remote_files


def test_raw_keys_of_an_app_this_device_doesnt_have_ask_for_nothing(tmp_path):  # Review Focus 4
    b = nova_bench(tmp_path, config=SNES + raw("ppsspp", "ppsspp.ini", {"General": {"FirstRun": False}}))
    plan = b.step.plan(b.run, b.earlier)
    said = [*plan.lines, *plan.notes, *plan.problems, *(each.text for each in plan.asked)]
    assert set_lines(plan) and not any("ppsspp" in text for text in said)
    assert all(outcome.ok for outcome in b.step.apply(b.run, plan, b.earlier))


def test_a_list_key_is_written_under_its_number(tmp_path):  # Review Focus 5
    ini = f"{STORAGE}/Emulators/PPSSPP/PSP/SYSTEM/ppsspp.ini"
    config = PSP.replace("PPSSPP}", "PPSSPP, raw: {ppsspp.ini: {Recent: {FileName2: x}}}}")
    b = ppsspp_bench(tmp_path, config=config)
    b.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{1a2b {TREE}primary%3AEmulators%2FPPSSPP [user 0]}}\n"
    b.dev.remote_files[ini] = b"[Recent]\nFileName0 = a\nFileName1 = b\nFileName2 = c\n"
    b.dev.remote_files[ini.replace("ppsspp.ini", "controls.ini")] = b"[ControlMapping]\n"
    plan = b.step.plan(b.run, b.earlier)
    assert line_for(plan, "Recent/FileName2").endswith("'c' -> 'x'   (apps.ppsspp.raw)")
    assert all(outcome.ok for outcome in b.step.apply(b.run, plan, b.earlier))
    assert b.dev.remote_files[ini].startswith(b"[Recent]\nFileName0 = a\nFileName1 = b\nFileName2 = x\n")
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


FILTER = "display.filter: Settings > Video: Filter = Linear"
RAW_FILTER = f"raw {MELONDS_FILE} video_filtering: Filter = %s, in melonds's settings"
LINEAR, NEAREST = ("settings: {display: {filter: %s}}\n" % value for value in ("bilinear", "nearest"))


def test_going_from_a_setting_to_a_raw_key_and_back_is_a_step_each_time(tmp_path):
    dev, listed, _asked = melonds_run(tmp_path, None, LINEAR)
    assert FILTER in listed
    for _time in range(2):
        _dev, listed, asked = melonds_run(tmp_path, dev, LINEAR, video_filtering="none")
        assert RAW_FILTER % "None" in listed and FILTER not in listed + asked
        assert FILTER in melonds_run(tmp_path, dev, LINEAR)[1]


def test_a_setting_that_goes_back_to_the_start_after_a_raw_key_is_a_step(tmp_path):
    dev, listed, _asked = melonds_run(tmp_path, None, video_filtering="hq2x")
    assert RAW_FILTER % "HQ2X" in listed
    _dev, listed, asked = melonds_run(tmp_path, dev, NEAREST)
    back = "display.filter: Settings > Video: Filter = None"
    assert back in listed and back in asked


def test_a_raw_key_at_the_start_value_isnt_asked_for_over_a_setting_never_told(tmp_path):
    _dev, listed, asked = melonds_run(tmp_path, None, LINEAR, video_filtering="none")
    assert not any("Filter" in text for text in listed + asked)


def test_a_raw_preference_isnt_contradicted_by_the_folder_it_stands_for(tmp_path):
    _dev, listed, _asked = melonds_run(tmp_path, None, save_state_location="internal_dir")
    assert [text for text in listed if "save_state_location" in text] == [
        f"raw {MELONDS_FILE} save_state_location: Save state location = Internal directory, in melonds's settings"]


def test_an_empty_value_is_said_in_words(tmp_path):
    _dev, listed, _asked = melonds_run(tmp_path, None, firmware_settings_message="")
    assert f"raw {MELONDS_FILE} firmware_settings_message: Message = (empty), in melonds's settings" in listed


def test_a_raw_bind_over_your_layout_is_noted_by_the_layout(tmp_path):
    config = SNES + "settings: {controls: {layout: nintendo}}\n" + raw("retroarch", "retroarch.cfg", {"input_player1_a_btn": "96"})
    b = nova_bench(tmp_path, config=config)
    plan = b.step.plan(b.run, b.earlier)
    assert "retroarch controls.layout: apps.retroarch.raw sets input_player1_a_btn instead" in plan.notes


def test_a_private_key_reap_has_no_name_for_is_no_note_at_what_the_app_starts_with(tmp_path):
    key = next(k for k in Apps().stored("armsx2").facts.keys if k.label is None and k.type == "bool" and k.default == "false")
    keys = {key.key[0]: {key.key[1]: False}} if len(key.key) == 2 else {key.key[0]: False}
    b = rom_bench(tmp_path, "armsx2", "systems: {sony_playstation_2: {enabled: true}}\n" + raw("armsx2", "ARMSX2.xml", keys))
    assert not [note for note in b.step.plan(b.run, b.earlier).notes if "doesn't know where the app shows it" in note]


@pytest.mark.parametrize("value, step", [
    ("internal_dir", f"raw {MELONDS_FILE} save_state_location: Save state location = Internal directory, in melonds's settings"),
    ("save_dir", None),  # what melonDS starts with
])
def test_a_raw_preference_that_is_a_choice_is_the_only_step_for_it_and_taken_out_asks_for_nothing(tmp_path, value, step):
    def about(got):
        return [each for each in got if "save_state_location" in each or "Save States" in each]

    dev, listed, asked = melonds_run(tmp_path, None)
    assert about(listed + asked) == []
    _dev, listed, asked = melonds_run(tmp_path, dev, save_state_location=value)
    assert about(listed) == about(asked) == ([step] if step else [])
    _dev, listed, asked = melonds_run(tmp_path, dev)
    assert about(listed + asked) == []


def test_a_raw_preference_goes_back_to_what_the_app_starts_with_once_another_was_asked_for(tmp_path):
    dev, _listed, _asked = melonds_run(tmp_path, None, save_state_location="internal_dir")
    back = f"raw {MELONDS_FILE} save_state_location: Save state location = Save file directory, in melonds's settings"
    assert back in melonds_run(tmp_path, dev, save_state_location="save_dir")[1]


SCAN = "raw ARMSX2.xml config.global/autoProgressiveScan: All Settings > Renderer > Display & Resolution: Auto Progressive Scan = on"
MODE = "raw ARMSX2.xml config.global/aspectRatio: All Settings > Renderer > Display & Resolution: Display Mode = 4:3"


def raw_lines(b):
    """The lines for a raw key in a plan, which is then applied."""
    plan = b.step.plan(b.run, b.earlier)
    b.step.apply(b.run, plan, b.earlier)
    return [line[34:] for line in plan.lines if line[34:].startswith("raw ")]


def test_a_private_raw_key_is_read_back_from_the_settings_copy(tmp_path):
    keys = {"config.global": {"aspectRatio": 2, "autoProgressiveScan": True}}
    b = rom_bench(tmp_path, "armsx2", PS2 + raw("armsx2", "ARMSX2.xml", keys))
    assert raw_lines(b) == [MODE, SCAN] and raw_lines(b) == []  # no copy: once
    copied(b, {"global": {"aspectRatio": 1, "autoProgressiveScan": False}})
    assert raw_lines(b) == raw_lines(b) == [f"{MODE} (it has Auto)", f"{SCAN} (it has off)"]
    copied(b, {"global": {"aspectRatio": 2, "autoProgressiveScan": True}})
    assert raw_lines(b) == [] and not [each for each in b.step.plan(b.run, b.earlier).asked if each.text.startswith("raw ")]


@pytest.mark.parametrize("default, others", [("0", "0"), (None, "0")])  # with no default, spelled as the file's others are
def test_true_and_false_in_a_settings_copy_are_compared_in_the_keys_own_words(tmp_path, monkeypatch, default, others):
    stored = Apps().stored("armsx2")
    keys = tuple(
        dataclasses.replace(key, default=default if key.key[-1] == "autoProgressiveScan" else others) if key.type == "bool" else key
        for key in stored.facts.keys
    )
    changed = dataclasses.replace(stored, facts=dataclasses.replace(stored.facts, keys=keys))
    monkeypatch.setattr(Apps, "stored", lambda self, app: changed)
    b = rom_bench(tmp_path, "armsx2", PS2 + raw("armsx2", "ARMSX2.xml", {"config.global": {"autoProgressiveScan": True}}))
    copied(b, {"global": {"autoProgressiveScan": False}})
    assert raw_lines(b) == [f"{SCAN} (it has off)"]
    copied(b, {"global": {"autoProgressiveScan": True}})
    assert raw_lines(b) == []


def test_a_raw_key_over_a_setting_is_read_back_as_yours_and_recorded_as_the_setting(tmp_path):
    config = PS2 + "settings: {display: {aspect: '16:9'}}\n" + raw("armsx2", "ARMSX2.xml", {"config.global": {"aspectRatio": 2}})
    b = rom_bench(tmp_path, "armsx2", config)
    copied(b, {"global": {"aspectRatio": 3}})  # what the setting asks for, which the raw key beats
    assert raw_lines(b) == raw_lines(b) == [f"{MODE} (it has 16:9)"]
    assert b.run.state.listed("armsx2")["display.aspect"] == MODE
    copied(b, {"global": {"aspectRatio": 2}})
    assert raw_lines(b) == []


def test_a_secret_in_the_settings_copy_is_never_shown(tmp_path, monkeypatch):
    stored = Apps().stored("armsx2")
    keys = tuple(dataclasses.replace(key, label="Room code") if key.secret else key for key in stored.facts.keys)
    changed = dataclasses.replace(stored, facts=dataclasses.replace(stored.facts, keys=keys))
    monkeypatch.setattr(Apps, "stored", lambda self, app: changed)
    secrets(tmp_path, room="hunter2")
    b = rom_bench(tmp_path, "armsx2", PS2 + raw("armsx2", "ARMSX2.xml", {"config.global": {"localLinkRoomCode": "secret:room"}}))
    copied(b, {"global": {"localLinkRoomCode": "swordfish"}})
    plan = b.step.plan(b.run, b.earlier)
    said = "\n".join([*plan.lines, *plan.notes, *(each.text for each in plan.asked)])
    assert "= (secret), in armsx2's settings (it has (another))" in said and "hunter2" not in said and "swordfish" not in said


def test_a_raw_key_with_no_name_keeps_its_note_whatever_the_settings_copy_shows(tmp_path):
    b = rom_bench(tmp_path, "armsx2", PS2 + raw("armsx2", "ARMSX2.xml", {"config.global": {"achievementsBonusSets": True}}))
    for copy in (None, {"global": {"achievementsBonusSets": True}}, {"global": {"achievementsBonusSets": False}}):
        copied(b, copy)
        assert [note for note in b.step.plan(b.run, b.earlier).notes if "config.global/achievementsBonusSets" in note]
        assert raw_lines(b) == []

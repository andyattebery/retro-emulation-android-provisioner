"""Flycast's shipped facts through the settings step, on made-up devices: the whole path from its stored scan and
mapping to the file its pad's hotkeys and face buttons are in. The step's rules have their own tests
(test_settings_step.py, test_settings_wanted.py, test_settings_formats.py); these hold Flycast's data to them."""

import pytest

from reap.scan.apps import flycast
from reap.settings.formats import parse
from tests.fakes import device_props
from tests.test_settings_step import NOVA, STORAGE, bench, install, nova_device, planned, set_lines

HOME = f"{STORAGE}/Android/data/{flycast.PACK_ID}/files"
XBOX, RETROID = "Xbox Wireless Controller", "Retroid Pocket Controller"
RP5 = device_props(**{
    "ro.serialno": "NOVA0001", "ro.product.manufacturer": "Retroid", "ro.product.model": "Retroid Pocket 5",
    "ro.product.device": "kona", "ro.build.version.sdk": "33",
})
OTHER = device_props(**{"ro.serialno": "NOVA0001", "ro.product.model": "Another handheld", "ro.product.device": "other", "ro.build.version.sdk": "33"})
CHORDS = {"btn_menu": "109,99", "btn_quick_save": "109,103", "btn_jump_state": "109,102", "btn_fforward": "109,18+", "btn_escape": "109,108"}
# What Flycast v2.7 saves for the RP5's pad at its first press: its keys sorted as text, so bind10 comes before bind2.
DEFAULT = b"""\
[analog]
bind0 = 0-:btn_analog_left
bind1 = 0+:btn_analog_right
bind2 = 1-:btn_analog_up
bind3 = 1+:btn_analog_down
bind4 = 11-:axis2_left
bind5 = 11+:axis2_right
bind6 = 14-:axis2_up
bind7 = 14+:axis2_down
bind8 = 17+:btn_trigger_left
bind9 = 18+:btn_trigger_right

[digital]
bind0 = 19:btn_dpad1_up
bind1 = 20:btn_dpad1_down
bind10 = 108:btn_start
bind11 = 109:btn_menu
bind2 = 21:btn_dpad1_left
bind3 = 22:btn_dpad1_right
bind4 = 96:btn_a
bind5 = 97:btn_b
bind6 = 99:btn_x
bind7 = 100:btn_y
bind8 = 102:btn_z
bind9 = 103:btn_c

[emulator]
dead_zone = 10
mapping_name = Default
rumble_power = 100
saturation = 100
triggers = 17,18
version = 4

"""


def pad_file(name=XBOX):
    return f"{HOME}/mappings/Android_{name}.cfg"


def on(tmp_path, props=RP5, settings="", pads=(XBOX,), data=DEFAULT):
    """The step with Flycast on the device, opened once, and a file for each pad in `pads` that it has heard from."""
    dev = nova_device()
    dev.props.update(props)
    install(dev, flycast.PACK_ID, 35, "v2.7-1-g44e4c7b50")
    dev.remote_files[f"{HOME}/emu.cfg"] = b""
    dev.remote_files.update({pad_file(name): data for name in pads})
    config = "systems: {sega_dreamcast: {enabled: true}}\n" + settings
    return bench(tmp_path, dev, [planned(tmp_path, "flycast", flycast.PACK_ID, target_sdk=35, permissions=())], config=config)


def wanted(plan):
    """What the plan would write: {action: its inputs}."""
    return {line.split("pad_map")[1].split()[0]: line.rpartition(" -> ")[2].strip("'") for line in set_lines(plan)}


def written(b, name=XBOX):
    doc = parse("flycast_mapping", b.dev.remote_files[pad_file(name)])
    return {key[0]: doc.get(key) for key in doc.keys()}


def apply(b):
    plan = b.step.plan(b.run, b.earlier)
    return [outcome for outcome in b.step.apply(b.run, plan, b.earlier) if "pad_map" in outcome.message]


def test_the_five_chords_are_written_once_and_the_rest_is_kept(tmp_path):
    b = on(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    assert wanted(plan) == CHORDS and plan.problems == []  # the default's face buttons are right on the RP5
    assert [o.message for o in apply(b)] == ["flycast: wrote 5 keys in pad_map"]
    before = parse("flycast_mapping", DEFAULT)
    assert written(b) == {**{key[0]: before.get(key) for key in before.keys()}, **CHORDS}
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_before_the_pads_first_press_reap_asks_for_one_and_launches_nothing(tmp_path):
    b = on(tmp_path, pads=())
    plan = b.step.plan(b.run, b.earlier)
    assert wanted(plan) == {**CHORDS, "btn_a": "96", "btn_b": "97", "btn_x": "99", "btn_y": "100"}
    outcome, = apply(b)
    assert outcome.pending and outcome.message == (
        "flycast: pad_map doesn't exist yet; open flycast once, press any button on the pad and leave it, then run again"
    )
    assert not any(command.startswith("monkey") for command in b.dev.commands) and pad_file() not in b.dev.remote_files
    b.dev.remote_files[pad_file()] = DEFAULT  # the press
    assert [o.message for o in apply(b)] == ["flycast: wrote 5 keys in pad_map"]


def test_the_retro_arrangement_has_a_file_of_its_own(tmp_path):
    b = on(tmp_path, settings="device: {controller_mode: retro}\n", pads=(XBOX, RETROID))
    assert [o.message for o in apply(b)] == ["flycast: wrote 9 keys in pad_map"]
    assert {key: written(b, RETROID)[key] for key in ("btn_a", "btn_b", "btn_x", "btn_y", "btn_menu")} == {
        "btn_a": "97", "btn_b": "96", "btn_x": "100", "btn_y": "99", "btn_menu": "109,100",
    }
    assert b.dev.remote_files[pad_file(XBOX)] == DEFAULT


def test_the_novas_fast_forward_takes_the_triggers_key_and_axis_in_any_order(tmp_path):
    b = on(tmp_path, props=NOVA)
    apply(b)
    assert b":btn_fforward:0\n" in b.dev.remote_files[pad_file()] and written(b)["btn_fforward"] == "109,105,22+"
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_without_a_modifier_a_hotkey_has_its_button_to_itself(tmp_path):
    b = on(tmp_path, settings="settings: {hotkeys: {modifier: none}}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert "flycast bind west: hotkeys.menu has that button" in plan.notes and wanted(plan)["btn_menu"] == "99"
    assert "flycast: under hotkeys.modifier: none, a hotkey's button does nothing else in flycast" in plan.notes
    apply(b)
    assert set_lines(b.step.plan(b.run, b.earlier)) == []
    saved = parse("flycast_mapping", b.dev.remote_files[pad_file()])
    for action in ("btn_x", "btn_start", "btn_trigger_right", "btn_c", "btn_z"):  # what Flycast drops as it next saves
        saved.set((action,), "")
    b.dev.remote_files[pad_file()] = saved.render()
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_a_hotkey_left_out_is_unbound_not_left_as_it_was(tmp_path):
    def after(name, data, hotkeys):
        b = on(tmp_path / name, settings=f"settings: {{hotkeys: {hotkeys}}}\n", data=data)
        apply(b)
        assert set_lines(b.step.plan(b.run, b.earlier)) == []
        return b.dev.remote_files[pad_file()], written(b)

    alone, binds = after("none", DEFAULT, "{modifier: none}")
    assert binds["btn_escape"] == "108"
    _file, binds = after("start", alone, "{modifier: start}")  # 108,108 is Start alone to Flycast, and it would quit
    assert "btn_escape" not in binds and binds["btn_start"] == "108" and binds["btn_x"] == "99"
    _file, binds = after("select", DEFAULT, "{menu: select}")  # Flycast's own default is Menu on Select alone
    assert "btn_menu" not in binds
    chords, _binds = after("chords", DEFAULT, "{}")
    _file, binds = after("two", chords, "{exit: west}")
    assert binds["btn_menu"] == "109,99" and "btn_escape" not in binds


def test_a_hotkey_set_to_none_is_unbound_and_stays_so(tmp_path):
    b = on(tmp_path, settings="settings: {hotkeys: {menu: none}}\n")
    assert wanted(b.step.plan(b.run, b.earlier))["btn_menu"] == ""
    apply(b)
    assert "btn_menu" not in written(b) and set_lines(b.step.plan(b.run, b.earlier)) == []


def test_a_pads_file_of_another_version_is_a_problem_and_kept(tmp_path):
    b = on(tmp_path, data=DEFAULT.replace(b"version = 4", b"version = 5"))
    plan = b.step.plan(b.run, b.earlier)
    assert any("version 5; reap follows version 4" in problem for problem in plan.problems) and set_lines(plan) == []
    apply(b)
    assert b.dev.remote_files[pad_file()].endswith(b"version = 5\n\n")


@pytest.mark.parametrize("settings", ["", "settings: {hotkeys: {menu: none}}\n"])
def test_a_model_without_controller_facts_gets_notes(tmp_path, settings):
    b = on(tmp_path, props=OTHER, settings=settings)
    plan = b.step.plan(b.run, b.earlier)
    assert set_lines(plan) == [] and plan.problems == []
    assert any("no controller facts for this model" in note for note in plan.notes)

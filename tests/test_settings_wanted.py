import dataclasses
import re

import pytest
import yaml

from reap.appdata import (
    Alternative, Apps, Binds, Build, ByHand, Chords, Facts, Key, Mapping, Native, PadName, Place, Route, Screen, Setting, Source,
    StoredScan, data_dir, load_model, load_settings,
)
from reap.config.builtin import load_builtin
from reap.config.resolve import Resolved
from reap.config.settings import InEffect, effective
from reap.settings.encoders import HANDLERS, Unencodable
from reap.settings.raw import raw_wanted
from reap.settings.rules import Fit
from reap.settings.wanted import (
    SWAP, Instruction, KeyChange, Note, Scoped, app_wanted, arrangement_for, frontend_changes,
)

NOVA = load_model(data_dir() / "models", "rp-nova").controller
THOR = load_model(data_dir() / "models", "thor").controller
RP5 = load_model(data_dir() / "models", "rp5").controller
DMG = load_model(data_dir() / "models", "pocket-dmg").controller
HOTKEYS = ["hotkeys.modifier", "hotkeys.menu", "hotkeys.save_state", "hotkeys.load_state", "hotkeys.fast_forward", "hotkeys.exit", "hotkeys.show_fps"]
apps = Apps()
settings = load_settings()
DEFAULTS = yaml.safe_load((data_dir() / "defaults.yaml").read_text(encoding="utf-8"))


def eff(**over):
    """effective()'s for the built-in defaults, with `over` set at the top level of config.yaml."""
    built_in = effective(Resolved({"settings": DEFAULTS["settings"]}, {}, None, ()), settings)
    return {**built_in, **{name: InEffect(value, "settings", True) for name, value in over.items()}}


def wanted(app, values=None, arrangement=None, **kwargs):
    return app_wanted(app, apps.mapping(app), apps.stored(app), settings, values if values is not None else eff(), arrangement, **kwargs)


def notes(got):
    return [n.text for n in got if isinstance(n, Note)]


def controls(got):
    """What the changes are for, but for the display settings."""
    return [c.label for c in got if isinstance(c, KeyChange) and not c.label.startswith("display.")]


def test_retroarch_gets_the_modifier_each_hotkey_and_four_face_binds():
    got = app_wanted("retroarch", apps.mapping("retroarch"), apps.stored("retroarch"), settings, eff(), NOVA.arrangements["xbox"])
    changes = {c.key: c.value for c in got if isinstance(c, KeyChange)}
    assert changes[("input_enable_hotkey_btn",)] == "109" and changes[("input_menu_toggle_btn",)] == "99"
    assert changes[("input_toggle_fast_forward_btn",)] == "105"
    assert changes[("input_player1_a_btn",)] == "96" and changes[("input_player1_b_btn",)] == "97"
    assert [n.text for n in got if isinstance(n, Note)] == []


def test_the_swap_trades_each_face_slot_with_its_partner():
    got = wanted("retroarch", eff(**{"controls.layout": "nintendo"}), NOVA.arrangements["xbox"])
    binds = {c.label: c.value for c in got if c.label.startswith("bind")}
    assert binds == {"bind south": "97", "bind east": "96", "bind west": "100", "bind north": "99"}
    assert all(SWAP[SWAP[slot]] == slot for slot in SWAP)


def test_an_axis_only_hotkey_is_a_note_naming_the_probe():
    got = wanted("retroarch", arrangement=THOR.arrangements["xbox"])
    assert notes(got) == ["retroarch hotkeys.fast_forward: r2 sends only an axis on this model; probe it with reap-scan models probe --slots r2"]
    assert "hotkeys.fast_forward" not in [c.label for c in got if isinstance(c, KeyChange)]


def test_a_modifier_that_cannot_be_written_skips_the_hotkeys_with_one_note():
    got = wanted("retroarch", eff(**{"hotkeys.modifier": "l2"}), THOR.arrangements["xbox"])  # the Thor's l2 is an axis
    assert notes(got) == [
        "retroarch: l2 sends only an axis on this model; probe it with reap-scan models probe --slots l2; its hotkeys"
        " aren't written without the modifier"
    ]
    assert controls(got) == ["bind south", "bind east", "bind west", "bind north"]


def test_under_modifier_none_an_unwritable_modifier_keeps_the_hotkeys():  # each on its button alone is what's asked
    mapping = dataclasses.replace(apps.mapping("retroarch"), unbound=None)  # no word for none
    got = app_wanted("retroarch", mapping, apps.stored("retroarch"), settings, eff(**{"hotkeys.modifier": "none"}), NOVA.arrangements["xbox"])
    assert notes(got) == ["retroarch hotkeys.modifier: no word for an unbound button in this mapping"]
    assert controls(got) == HOTKEYS[1:] + ["bind south", "bind east", "bind west", "bind north"]


def test_an_axis_only_bind_is_a_note_and_the_other_binds_are_written():
    shipped = apps.mapping("retroarch")
    mapping = dataclasses.replace(shipped, binds=Binds(shipped.binds.file, "keycode", {**shipped.binds.slots, "r2": ["input_player1_r2_btn"]}))
    got = app_wanted("retroarch", mapping, apps.stored("retroarch"), settings, eff(), THOR.arrangements["xbox"])
    assert [n for n in notes(got) if " bind " in n] == ["retroarch bind r2: r2 sends only an axis on this model; probe it with reap-scan models probe --slots r2"]
    assert [c.label for c in got if isinstance(c, KeyChange) and c.label.startswith("bind")] == ["bind south", "bind east", "bind west", "bind north"]


def test_only_a_value_you_set_is_noted_where_the_app_has_no_key_for_it():
    xbox = NOVA.arrangements["xbox"]
    assert notes(wanted("ppsspp", arrangement=xbox)) == []  # its show_fps is a built-in default
    yours = eff(**{"hotkeys.show_fps": "north", "hotkeys.modifier": "none", "controls.layout": "nintendo"})  # chords and binds carry two
    assert notes(wanted("ppsspp", yours, xbox)) == ["ppsspp hotkeys.show_fps: no key for it"]
    assert notes(wanted("esde", yours, xbox)).count("esde: no hotkey keys") == 1 and notes(wanted("esde", arrangement=xbox)) == []


def test_no_shader_is_never_noted_and_a_look_of_yours_is():  # an app with no shader block has none already
    def shader(value, yours=True):
        return {**eff(), "display.shader": InEffect(value, "settings", yours)}

    xbox = NOVA.arrangements["xbox"]
    assert notes(wanted("ppsspp", shader("none"), xbox)) == []
    assert notes(wanted("ppsspp", shader("crt"), xbox)) == ["ppsspp display.shader: no key for it"]
    assert notes(wanted("ppsspp", shader("crt", yours=False), xbox)) == []
    assert notes(wanted("retroarch", shader("crt"), xbox)) == []  # its mapping's shader block carries the setting
    by_hand = [app_wanted("duckstation", apps.mapping("duckstation"), None, settings, shader(value, yours), None)
               for value, yours in (("none", True), ("crt", True), ("crt", False))]
    assert [notes(got) for got in by_hand] == [[], ["duckstation display.shader: no key for it"], []]
    assert not any(item.label == "display.shader" for got in by_hand for item in got if not isinstance(item, Note))


def test_a_hotkey_set_to_none_is_the_unbound_word():
    values = eff(**{"hotkeys.menu": "none"})
    retroarch = {c.key: c.value for c in wanted("retroarch", values, NOVA.arrangements["xbox"]) if isinstance(c, KeyChange)}
    ppsspp = {c.key: c.value for c in wanted("ppsspp", values, NOVA.arrangements["xbox"]) if isinstance(c, KeyChange)}
    assert retroarch[("input_menu_toggle_btn",)] == "nul" and ppsspp[("ControlMapping", "Pause")] == ""


def test_melonds_gets_one_modifier_note_and_a_note_per_hotkey_of_yours_it_lacks():
    assert notes(wanted("melonds")) == [
        "melonds can't hold select as a hotkey modifier; set apps.melonds.settings.hotkeys.modifier: none to bind each hotkey to its button alone",
    ]
    assert notes(wanted("melonds", eff(**{"hotkeys.exit": "start", "hotkeys.show_fps": "north"})))[1:] == [
        "melonds hotkeys.exit: no key for it", "melonds hotkeys.show_fps: no key for it",
    ]


def test_watermelonds_by_hand_hotkeys_name_the_chord():
    got = wanted("watermelonds")
    assert [i.text for i in got if isinstance(i, Instruction)][0] == "hotkeys.menu: Settings > Input > Key mapping: Pause = select + west"


def test_a_by_hand_hotkey_set_to_none_names_no_chord():
    got = wanted("watermelonds", eff(**{"hotkeys.menu": "none"}))
    assert [i.text for i in got if isinstance(i, Instruction)][0] == "hotkeys.menu: Settings > Input > Key mapping: Pause = none"


def test_a_by_hand_hotkey_whose_key_the_scan_labels_names_the_chord_too():
    facts = Facts(Build("x.y.z", None, None), "v1", {"h.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "h.ini"),))}, None,
                  (Key("h.ini", ("H", "Menu"), "binding", "", label="Open the Menu"),))
    mapping = Mapping("fakeapp", None, {"hotkeys.menu": Route("by_hand", file="h.ini", key=("H", "Menu"), where="Hotkeys")}, chords=Chords(True, "v1"))

    def text(**over):
        got = app_wanted("fakeapp", mapping, StoredScan("fakeapp", Source("r", "v1", "c"), facts), settings, eff(**over), None)
        return [item.text for item in got if isinstance(item, Instruction)]

    assert text() == ["hotkeys.menu: Hotkeys: Open the Menu = select + west"]
    assert text(**{"hotkeys.modifier": "none"}) == ["hotkeys.menu: Hotkeys: Open the Menu = west"]
    assert text(**{"hotkeys.menu": "none"}) == ["hotkeys.menu: Hotkeys: Open the Menu = none"]


def test_a_by_hand_block_lists_every_setting_once():
    got = app_wanted("duckstation", apps.mapping("duckstation"), None, settings, eff(), None)
    listed = [name for name, each in eff().items() if settings[name].input is None and settings[name].rule_for(each.value) is None]
    assert [i.label for i in got] == listed and got[0].text == "hotkeys.modifier = select, in DuckStation's settings"
    assert got[8].text == "folders.roms = /storage/emulated/0/ROMs, in DuckStation's settings"


def test_a_by_hand_block_shows_folders_on_this_storage_and_an_absolute_one_as_given():
    got = app_wanted("nethersx2", apps.mapping("nethersx2"), None, settings, eff(**{"folders.saves": "/storage/1234-ABCD/Saves"}), None, storage="/storage/1234-ABCD")
    texts = {i.label: i.text for i in got}
    assert texts["folders.roms"] == "folders.roms = /storage/1234-ABCD/ROMs, in NetherSX2's settings"
    assert texts["folders.saves"] == "folders.saves = /storage/1234-ABCD/Saves, in NetherSX2's settings"
    assert all(i.folder is None for i in got)


def test_a_by_hand_block_names_each_rom_folder_the_app_is_asked_for():
    def roms(*folders):
        got = app_wanted("nethersx2", apps.mapping("nethersx2"), None, settings, eff(), None, roms=list(folders))
        (text,) = [i.text for i in got if i.label == "folders.roms"]
        return text

    assert roms("/r/ps2") == "folders.roms = /r/ps2, in NetherSX2's settings"
    assert roms("/r/a", "/r/b", "/r/c") == "folders.roms = /r/a, /r/b and /r/c, in NetherSX2's settings"
    assert roms() == "folders.roms = /storage/emulated/0/ROMs, in NetherSX2's settings"


def test_binds_without_controller_facts_are_one_note():
    got = wanted("retroarch")
    assert notes(got) == [  # the modifier can't be written, so neither are its hotkeys: one note for them
        "retroarch: no controller facts for this model; its hotkeys aren't written without the modifier",
        "retroarch: no controller facts for this model, so no binds",
    ]
    assert controls(got) == []


PAD = Binds(
    "GCPadNew.ini", "dolphin_expression",
    {"south": ["GCPad1", "Buttons/A"], "east": ["GCPad1", "Buttons/B"], "l2": [["GCPad1", "Triggers/L"], ["GCPad1", "Triggers/L-Analog"]]},
)
PAD_NAME = PadName({"GCPadNew.ini": ("GCPad1", "Device"), "Hotkeys.ini": ("Hotkeys", "Device")}, "Android/1/{name}")


def pad_binds(arrangement, values=None, pad=PAD_NAME):
    """The binds' changes and notes for a made-up app that binds a pad and nothing else."""
    return app_wanted("fakeapp", Mapping("fakeapp", None, {}, binds=PAD, pad=pad), None, settings, values or eff(), arrangement)


def test_the_pads_name_comes_first_and_a_slot_writes_each_of_its_keys():
    assert [(c.label, c.key[1], c.value) for c in pad_binds(RP5.arrangements["xbox"])] == [
        ("pad name", "Device", "Android/1/Xbox Wireless Controller"),
        ("bind south", "Buttons/A", "`Button A`"), ("bind east", "Buttons/B", "`Button B`"),
        ("bind l2", "Triggers/L", "`Axis 17+`"), ("bind l2", "Triggers/L-Analog", "`Axis 17+`"),
    ]
    retro = pad_binds(RP5.arrangements["retro"], eff(**{"controls.layout": "nintendo"}))  # another name, the faces swapped
    assert [c.value for c in retro][:3] == ["Android/1/Retroid Pocket Controller", "`Button A`", "`Button B`"]
    plain = pad_binds(RP5.arrangements["xbox"], pad=PadName({"GCPadNew.ini": ("GCPad1", "Device")}))
    assert plain[0].value == "Xbox Wireless Controller"  # no written_as: the name alone
    assert len(pad_binds(RP5.arrangements["xbox"], pad=None)) == 4  # an app that takes a pad by itself


def test_no_bind_is_written_without_controller_facts():
    assert pad_binds(None) == [Note("fakeapp: no controller facts for this model, so no binds")]


def pad_hotkeys(arrangement, **hotkeys):
    """The hotkeys' changes and notes for a made-up app that takes chords in a file that needs the pad's name."""
    routes = {f"hotkeys.{name}": Route("file", file="Hotkeys.ini", key=("Hotkeys", name), encoder="dolphin_expression") for name in ("menu", "save_state")}
    mapping = Mapping("fakeapp", None, routes, chords=Chords(True, "v1"), unbound="", pad=PAD_NAME)
    got = app_wanted("fakeapp", mapping, None, settings, eff(**{f"hotkeys.{name}": value for name, value in hotkeys.items()}), arrangement)
    return [(c.key[1], c.value) for c in got if isinstance(c, KeyChange)], notes(got)


def test_a_file_takes_the_pads_name_with_the_first_button_bound_in_it():
    xbox = RP5.arrangements["xbox"]
    name = ("Device", "Android/1/Xbox Wireless Controller")
    save = ("save_state", "@(`Select`+`Button R1`)")
    assert pad_hotkeys(xbox) == ([name, ("menu", "@(`Select`+`Button X`)"), save], [])
    assert pad_hotkeys(xbox, menu="none") == ([("menu", ""), name, save], [])
    assert pad_hotkeys(xbox, menu="none", save_state="none") == ([("menu", ""), ("save_state", "")], [])  # nothing for a pad to press
    assert pad_hotkeys(xbox, modifier="none")[0] == [name, ("menu", "`Button X`"), ("save_state", "`Button R1`")]


def test_no_hotkey_is_written_in_a_file_whose_pads_name_isnt_known():
    assert pad_hotkeys(None) == ([], ["fakeapp: no controller facts for this model, so no hotkeys"])
    assert pad_hotkeys(None, menu="none") == ([("menu", "")], ["fakeapp: no controller facts for this model, so no hotkeys"])


FACES = {"south": "Cross", "east": "Circle", "west": "Square", "north": "Triangle"}
HAND = Binds("pad.xml", "keycode", {slot: [name] for slot, name in FACES.items()}, route="by_hand", where="Settings > Pad")


def hand_binds(arrangement, layout=None, defaults=("96", "97", "99", "100"), binds=HAND):
    """The layout's step and its notes for a made-up app that keeps its binds to itself, each key starting as in
    `defaults`. `layout` is a value of yours."""
    place = Place("file", format="preferences", keys_from="own", at=(Alternative("private", "shared_prefs/pad.xml"),))
    keys = tuple(Key("pad.xml", (name,), "button", default=default, label=name) for name, default in zip(FACES.values(), defaults))
    stored = StoredScan("fakeapp", Source("r", "v1", "c"), Facts(Build("org.example", None, 34), "v1", {"pad.xml": place}, None, keys))
    got = app_wanted("fakeapp", Mapping("fakeapp", None, {}, binds=binds), stored, settings,
                     eff(**{"controls.layout": layout}) if layout else eff(), arrangement)
    assert not [item for item in got if isinstance(item, KeyChange)]
    return [item for item in got if isinstance(item, Instruction)], notes(got)


XBOX_FACES = "controls.layout: Settings > Pad = Cross on the south button, Circle east, Square west, Triangle north"
NINTENDO_FACES = "controls.layout: Settings > Pad = Cross on the east button, Circle south, Square north, Triangle west"


@pytest.mark.parametrize("controller, layout, text, is_default", [
    (RP5, "xbox", XBOX_FACES, True), (RP5, "nintendo", NINTENDO_FACES, False),  # its south sends 96
    (THOR, "xbox", XBOX_FACES, False), (THOR, "nintendo", NINTENDO_FACES, True),  # its south sends 97
])
def test_by_hand_binds_are_one_step_and_the_apps_default_where_its_keys_start_so(controller, layout, text, is_default):
    assert hand_binds(controller.arrangements["xbox"], layout) == ([Instruction("controls.layout", text, is_default=is_default)], [])


def test_a_by_hand_bind_with_no_stored_default_is_never_the_apps_default():
    ((step,), _notes) = hand_binds(RP5.arrangements["xbox"], defaults=("96", "97", "99", None))
    assert step.text == XBOX_FACES and not step.is_default


def test_by_hand_binds_without_controller_facts_are_still_listed():
    assert hand_binds(None) == ([Instruction("controls.layout", XBOX_FACES)], [])


def test_a_by_hand_slot_that_cant_be_worked_out_is_a_note_and_the_others_are_listed():
    binds = dataclasses.replace(HAND, slots={"r2": ["Cross"], "east": ["Circle"]})
    (step,), said = hand_binds(THOR.arrangements["xbox"], binds=binds)  # the Thor's r2 is an axis
    assert step.text == "controls.layout: Settings > Pad = Circle on the east button"
    assert said == ["fakeapp bind r2: r2 sends only an axis on this model; probe it with reap-scan models probe --slots r2"]


def test_a_by_hand_slot_with_several_keys_names_each():
    binds = dataclasses.replace(HAND, slots={"south": [["Cross"], ["Circle"]], "west": ["Square"]})
    (step,), _notes = hand_binds(RP5.arrangements["xbox"], binds=binds)
    assert step.text == "controls.layout: Settings > Pad = Cross and Circle on the south button, Square west"
    assert not step.is_default  # Circle starts on another button


def test_a_route_that_isnt_built_is_a_note():
    mapping = Mapping("fakeapp", None, {"controls.layout": Route("automation", actions=("input tap 1 1",))})
    got = app_wanted("fakeapp", mapping, None, settings, eff(), None)
    assert notes(got) == ["fakeapp controls.layout: the automation route isn't built"]


def one_setting(setting, key, value, values=None):
    """What a made-up app gets for one setting of yours, on a file route to its one key."""
    place = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.ini"),))
    stored = StoredScan("fakeapp", Source("r", "v1", "c"), Facts(Build("org.example", None, 34), "v1", {"a.ini": place}, None, (key,)))
    mapping = Mapping("fakeapp", None, {setting.name: Route("file", file="a.ini", key=key.key, encoder="text", values=values)})
    (got,) = app_wanted("fakeapp", mapping, stored, {setting.name: setting}, {setting.name: InEffect(value, "settings", True)}, None)
    return got.value if isinstance(got, KeyChange) else got.text


def test_a_value_is_written_as_the_apps_key_takes_it():
    assert one_setting(Setting("x.on", "bool"), Key("a.ini", ("On",), "bool", default="no"), True) == "yes"
    assert one_setting(Setting("x.n", "number", min=1, max=8, whole=True), Key("a.ini", ("N",), "int"), 3) == "3"
    backend = Key("a.ini", ("B",), "enum", values=(("0", "OPENGL"), ("3", "VULKAN")), written_as="{value} ({label})")
    assert one_setting(Setting("x.b", "enum", ("opengl", "vulkan")), backend, "vulkan", {"opengl": "0", "vulkan": "3"}) == "3 (VULKAN)"


SCALE = {
    "x.scale": Setting("x.scale", "number", min=1, max=8, whole=True, derived={"auto": "resolution_fit"}),
    "display.resolution_target": Setting("display.resolution_target", "number", min=0.5, max=2, input="resolution_fit"),
    "display.resolution_scale_max": Setting("display.resolution_scale_max", "number", min=1, max=8, input="resolution_fit"),
}
SCREEN = Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60,))


def scaled(value, fit, mapping=None):
    """What a made-up app gets for a scale of yours that a rule may work out."""
    effects = {name: InEffect(given, "settings", True) for name, given in zip(SCALE, (value, 1.0, 8))}
    mapping = mapping or Mapping("fakeapp", None, {"x.scale": Route("file", file="a.ini", key=("Scale",), encoder="text")})
    return app_wanted("fakeapp", mapping, None, SCALE, effects, None, fit=fit)


def test_a_derived_value_is_written_as_the_plain_one_its_rule_gives():
    sized = Fit(SCREEN, Native((640, 480), 4 / 3))
    assert [(c.value, c.why) for c in scaled("auto", sized)] == [("3", "3 reaches 1.0 of 1080 lines")]
    assert [(c.value, c.why) for c in scaled(5, sized)] == [("5", None)]  # yours, past what the rule would give


def test_a_rule_with_nothing_to_go_by_leaves_the_setting_alone():
    assert scaled("auto", Fit(SCREEN)) == []  # an app with no one size
    assert scaled("auto", Fit(None, Native((640, 480), 4 / 3))) == []  # the step says once that the screen isn't known
    assert scaled("auto", Fit(SCREEN, missing="its size isn't known")) == [Note("fakeapp x.scale: its size isn't known")]
    assert scaled("auto", Fit(None, missing="its size isn't known")) == []


def test_an_app_set_by_hand_whose_size_is_unknown_gets_one_note_for_what_rules_would_give():
    by_hand = Mapping("fakeapp", None, {}, by_hand=ByHand("in its settings"))
    unknown = Fit(SCREEN, missing="its size isn't known")
    assert scaled("auto", unknown, by_hand) == [Note("fakeapp: its size isn't known, so reap can't work out x.scale for it")]
    assert [i.text for i in scaled(2, unknown, by_hand)] == ["x.scale = 2, in its settings"]
    assert scaled("auto", Fit(None, missing="its size isn't known"), by_hand) == []


def test_a_value_the_app_has_none_for_is_a_note_and_nothing_written():
    stretch = Key("a.ini", ("Stretch",), "bool", default="False")
    shape = Setting("x.shape", "enum", ("original", "4:3", "stretch"))
    assert one_setting(shape, stretch, "4:3", {"original": "False", "stretch": "True"}) == "fakeapp x.shape: it has no 4:3"


def test_arrangement_for_the_dmg_in_retro_is_its_one_arrangement_with_a_note():
    arrangement, note = arrangement_for(DMG, "retro")
    assert arrangement is DMG.arrangements["xbox"] and "has one arrangement, xbox" in note
    assert note == "Pocket DMG has one arrangement, xbox; device.controller_mode: retro doesn't apply"


NONE_COSTS = "fakeapp: under hotkeys.modifier: none, a hotkey's button does nothing else in fakeapp"


def one_button(modifier, format="flycast_mapping", layout="xbox", south=("a",), **hotkeys):
    """A made-up app that takes chords, its Menu (west) and Exit (start) hotkeys and two face buttons in one file."""
    binds = Binds("pad", "flycast_binding", {"south": [[key] for key in south], "west": ["x"]})
    routes = {f"hotkeys.{name}": Route("file", file="pad", key=(name,), encoder="flycast_binding") for name in ("menu", "exit")}
    mapping = Mapping("fakeapp", None, routes, binds=binds, unbound="", chords=Chords(True, "v1"))
    place = Place("file", format=format, keys_from="own", at=(Alternative("app_external", "pad.cfg"),))
    stored = StoredScan("fakeapp", Source("r", "v1", "c"), Facts(Build("org.example", None, 34), "v1", {"pad": place}, None, ()))
    values = eff(**{"hotkeys.modifier": modifier, "controls.layout": layout, **{f"hotkeys.{name}": slot for name, slot in hotkeys.items()}})
    got = app_wanted("fakeapp", mapping, stored, settings, values, RP5.arrangements["xbox"])
    return [(c.key[0], c.value) for c in got if isinstance(c, KeyChange)], [note for note in notes(got) if "no key" not in note]


def test_an_input_that_can_have_one_action_goes_to_the_first_that_wants_it():
    chords = [("menu", "109,99"), ("exit", "109,108")]
    assert one_button("select") == ([*chords, ("a", "96"), ("x", "99")], [])
    alone = [("menu", "99"), ("exit", "108")]
    assert one_button("none") == ([*alone, ("a", "96"), ("x", "")], ["fakeapp bind west: hotkeys.menu has that button", NONE_COSTS])
    assert one_button("none", layout="nintendo") == ([*alone, ("a", "97"), ("x", "100")], [NONE_COSTS])  # west's button moved
    assert one_button("none", format="ini") == ([*alone, ("a", "96"), ("x", "99")], [])  # there, both may fire
    assert one_button("select", exit="west") == ([chords[0], ("exit", ""), ("a", "96"), ("x", "99")], ["fakeapp hotkeys.exit: hotkeys.menu has that button"])
    assert one_button("select", south=("a", "c")) == ([*chords, ("a", "96"), ("c", ""), ("x", "99")], ["fakeapp bind south: bind south has that button"])
    assert one_button("none", menu="none", exit="none") == ([("menu", ""), ("exit", ""), ("a", "96"), ("x", "99")], [])


@pytest.mark.parametrize(
    ("app", "written"),
    [
        ("ppsspp", [""]),  # it was given 10-108:10-108; unbound, so an earlier run's Exit doesn't stay
        # by hand: the instruction said start + start; now it says to clear it, so what an earlier one had you set doesn't stay
        ("watermelonds", ["hotkeys.exit: Settings > Input > Key mapping: Exit game = none"]),
        ("armsx2", ["hotkeys.exit: All Settings > Hotkeys: Close Game & Quit = none"]),
    ],
)
def test_an_app_that_takes_chords_leaves_out_a_hotkey_on_the_modifiers_own_button(app, written):
    def exits(modifier):
        got = wanted(app, eff(**{"hotkeys.modifier": modifier}), RP5.arrangements["xbox"])
        own = [item for item in got if not isinstance(item, Note) and item.label == "hotkeys.exit"]
        return [item.value if isinstance(item, KeyChange) else item.text for item in own], [n for n in notes(got) if "hotkeys.exit" in n]

    assert exits("start") == (written, [f"{app} hotkeys.exit: start is the hotkey modifier itself"])
    chord, noted = exits("select")
    assert len(chord) == 1 and chord != written and noted == []


def test_arrangement_for_takes_the_mode_where_the_model_has_it():
    assert arrangement_for(NOVA, "retro") == (NOVA.arrangements["retro"], None)
    assert arrangement_for(DMG, "xbox") == (DMG.arrangements["xbox"], None)


def test_arrangement_for_no_facts_is_a_note():
    assert arrangement_for(None, "xbox") == (None, "no controller facts for this model: the controller mode isn't set, and reap writes its apps no binds")


def test_scoped_fills_every_placeholder_or_refuses():
    s = Scoped(library_name="Genesis Plus GX", content_folder="gg")
    assert s.fill("{library_name}/{content_folder}.cfg") == "Genesis Plus GX/gg.cfg" and s.label() == "Genesis Plus GX/gg"
    with pytest.raises(ValueError, match=r"no value for \{game\}"):
        s.fill("{library_name}/{game}.cfg")
    for left in ("{game_id}", "{controller}", "{system}"):  # two it never fills, and one of its own left unset
        with pytest.raises(ValueError, match=re.escape(f"{{library_name}}/{left}.cfg: no value for {left}")):
            s.fill(f"{{library_name}}/{left}.cfg")
    assert Scoped(system="snes").fill("gamelists/{system}/gamelist.xml") == "gamelists/snes/gamelist.xml"
    assert Scoped(system="snes").label() == "snes"


ESDE = apps.mapping("esde")
PS3 = ["aPS3e Game Serial (Standalone)", "aPS3e Directory (Standalone)", "aPS3e ISO (Standalone)"]


def frontend(systems, packages, builds=None, mapping=ESDE):
    return frontend_changes("esde", mapping, apps.stored("esde"), systems, packages, builds or {})


def test_frontend_changes_resolve_every_default_emulator_but_ps3():
    builtin = load_builtin(); d = builtin.defaults; folders = builtin.apps.folders()
    systems = [(s, folders[s], spec["emulator"], spec.get("core")) for s, spec in d["systems"].items()]
    packages = {a: e.get("package") or e.get("pack_id") for a, e in d["apps"].items()}
    builds = {c: tuple(b["id"] for b in e.get("builds", [{"id": c}])) for c, e in d["cores"].items()}
    got = frontend_changes("esde", builtin.apps.mapping("esde"), builtin.apps.stored("esde"), systems, packages, builds)
    changes = [g for g in got if isinstance(g, KeyChange)]; notes = [g for g in got if isinstance(g, Note)]
    assert len(changes) == 49 and [n.text for n in notes] == ["esde: 3 commands of ps3 launch aps3e (aPS3e Game Serial (Standalone), aPS3e Directory (Standalone), aPS3e ISO (Standalone)); writing the first; set esde's emulator.prefer.aps3e to choose"]
    by = {c.label: c for c in changes}
    assert by["systems.nintendo_snes.emulator"].value == "Snes9x - Current" and by["systems.nintendo_snes.emulator"].below == "Snes9x - Current"
    assert by["systems.nintendo_ds.emulator"].value == "WatermelonDS (Standalone)"      # first-package rule
    assert by["systems.nintendo_64.emulator"].value == "Mupen64Plus-Next"               # a build id
    assert by["systems.sony_playstation.emulator"].value == "DuckStation (Standalone)" and by["systems.sony_playstation.emulator"].scoped == Scoped(system="psx")
    assert by["systems.microsoft_xbox.emulator"].value == "hakuX (Standalone)"            # ES-DE's second xbox command
    assert sum(c.value != c.below for c in changes) == 15
    assert {(c.file, c.key) for c in changes} == {("gamelist.xml", ("alternativeEmulator", "label"))}


def test_frontend_changes_note_an_emulator_no_command_launches():  # Review Focus 3
    assert frontend([("nintendo_snes", "snes", "ppsspp", None)], {"ppsspp": "org.ppsspp.ppsspp"}) == [
        Note("esde: no command of snes launches ppsspp")
    ]
    retroarch = {"retroarch": "com.retroarch.aarch64"}
    assert frontend([("nintendo_snes", "snes", "retroarch", "nope")], retroarch, {"nope": ("nope",)}) == [
        Note("esde: no command of snes launches retroarch")  # RetroArch's commands, none of them on this core
    ]
    assert frontend([("x", "ags", "ppsspp", None)], {"ppsspp": "org.ppsspp.ppsspp"}) == [  # a system with no commands
        Note("esde: no command of ags launches ppsspp")
    ]
    assert frontend([("x", "nowhere", "ppsspp", None)], {"ppsspp": "org.ppsspp.ppsspp"}) == [
        Note("esde: no system of its own has the folder nowhere (x)")
    ]


def test_frontend_changes_take_the_preferred_label_among_several():
    ps3 = [("sony_playstation_3", "ps3", "aps3e", None)]
    preferring = dataclasses.replace(ESDE, emulator=dataclasses.replace(ESDE.emulator, prefer={"aps3e": PS3[2]}))
    assert frontend(ps3, {"aps3e": "aenu.aps3e"}, mapping=preferring) == [
        KeyChange("gamelist.xml", ("alternativeEmulator", "label"), PS3[2], "systems.sony_playstation_3.emulator",
                  scoped=Scoped(system="ps3"), below=PS3[0])
    ]
    elsewhere = dataclasses.replace(ESDE, emulator=dataclasses.replace(ESDE.emulator, prefer={"aps3e": "Snes9x - Current"}))
    got = frontend(ps3, {"aps3e": "aenu.aps3e"}, mapping=elsewhere)  # a label of another system's: ignored
    assert [g.value for g in got if isinstance(g, KeyChange)] == [PS3[0]] and len(notes(got)) == 1


def test_an_instruction_that_names_a_key_says_the_value_there_and_whether_it_is_yours():
    values = {**eff(**{"display.aspect": "4:3"}), "display.filter": InEffect("nearest", "settings", False)}
    got = {item.label: item for item in wanted("armsx2", values) if isinstance(item, Instruction)}
    assert (got["display.aspect"].value, got["display.aspect"].yours) == ("2", True)  # as ARMSX2 holds it
    assert (got["display.filter"].value, got["display.filter"].yours) == ("0", False)
    assert got["hotkeys.menu"].ref is None and got["hotkeys.menu"].value is None


def test_a_raw_key_over_a_built_in_setting_is_yours_with_its_own_value():
    raw = raw_wanted("armsx2", {"ARMSX2.xml": {"config.global": {"displayBilinear": 2}}}, apps.stored("armsx2"))
    values = {**eff(), "display.filter": InEffect("nearest", "settings", False)}
    (item,) = [item for item in wanted("armsx2", values, raw=raw) if isinstance(item, Instruction) and item.label == "display.filter"]
    assert (item.value, item.yours) == ("2", True)


def test_a_change_says_whether_you_typed_its_value():
    def typed(app, name, values, **kwargs):
        return [change.yours for change in wanted(app, values, NOVA.arrangements["xbox"], **kwargs) if isinstance(change, KeyChange) and change.label == name]

    assert typed("esde", "controls.layout", eff()) == [False] and typed("esde", "controls.layout", eff(**{"controls.layout": "xbox"})) == [True]
    scale, fit = "display.resolution_scale", Fit(SCREEN, Native((480, 272), 16 / 9))
    assert typed("ppsspp", scale, eff(**{scale: "auto"}), fit=fit) == [False]  # a rule worked it out
    assert typed("ppsspp", scale, eff(**{scale: 3}), fit=fit) == [True]

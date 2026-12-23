import dataclasses
import re

import pytest
import yaml

from reap.appdata import (
    Alternative, Apps, Binds, Build, Chords, DeviceKey, Facts, Mapping, Place, Route, Source, StoredScan, data_dir, load_model, load_settings,
)
from reap.config.builtin import load_builtin
from reap.config.settings import effective
from reap.settings.encoders import HANDLERS, Unencodable
from reap.settings.wanted import (
    SWAP, Instruction, KeyChange, Note, Scoped, app_wanted, arrangement_for, frontend_changes, rescope,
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
    """effective()'s shape for the built-in defaults, with `over` set at the top level."""
    return {**effective({"settings": DEFAULTS["settings"]}, settings), **{name: (value, "settings") for name, value in over.items()}}


def wanted(app, values=None, arrangement=None, **kwargs):
    return app_wanted(app, apps.mapping(app), apps.stored(app), settings, values if values is not None else eff(), arrangement, **kwargs)


def notes(got):
    return [n.text for n in got if isinstance(n, Note)]


def test_retroarch_gets_the_modifier_each_hotkey_and_four_face_binds():
    got = app_wanted("retroarch", apps.mapping("retroarch"), apps.stored("retroarch"), settings, eff(), NOVA.arrangements["xbox"])
    changes = {c.key: c.value for c in got if isinstance(c, KeyChange)}
    assert changes[("input_enable_hotkey_btn",)] == "109" and changes[("input_menu_toggle_btn",)] == "99"
    assert changes[("input_toggle_fast_forward_btn",)] == "105"
    assert changes[("input_player1_a_btn",)] == "96" and changes[("input_player1_b_btn",)] == "97"
    assert [n.text for n in got if isinstance(n, Note)] == []


def test_retroarch_lists_its_routes_in_mapping_order_then_its_binds():
    got = wanted("retroarch", arrangement=NOVA.arrangements["xbox"])
    assert [c.label for c in got] == HOTKEYS + ["bind south", "bind east", "bind west", "bind north"]
    assert {c.file for c in got} == {"retroarch.cfg"}


def test_nintendo_layout_swaps_the_four_face_binds_when_the_app_has_no_swap_key():
    got = app_wanted("retroarch", apps.mapping("retroarch"), apps.stored("retroarch"), settings, eff(**{"controls.layout": "nintendo"}), NOVA.arrangements["xbox"])
    assert {c.key: c.value for c in got if c.label.startswith("bind")}[("input_player1_a_btn",)] == "97"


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
    got = wanted("retroarch", eff(**{"hotkeys.modifier": "l2"}), RP5.arrangements["xbox"])  # the RP5's l2 is an axis
    assert notes(got) == [
        "retroarch: l2 sends only an axis on this model; probe it with reap-scan models probe --slots l2; its hotkeys"
        " aren't written without the modifier"
    ]
    assert [c.label for c in got if isinstance(c, KeyChange)] == ["bind south", "bind east", "bind west", "bind north"]


def test_under_modifier_none_an_unwritable_modifier_keeps_the_hotkeys():  # each on its button alone is what's asked
    mapping = dataclasses.replace(apps.mapping("retroarch"), unbound=None)  # no word for none
    got = app_wanted("retroarch", mapping, apps.stored("retroarch"), settings, eff(**{"hotkeys.modifier": "none"}), NOVA.arrangements["xbox"])
    assert notes(got) == ["retroarch hotkeys.modifier: no word for an unbound button in this mapping"]
    assert [c.label for c in got if isinstance(c, KeyChange)] == HOTKEYS[1:] + ["bind south", "bind east", "bind west", "bind north"]


def test_an_axis_only_bind_is_a_note_and_the_other_binds_are_written():
    shipped = apps.mapping("retroarch")
    mapping = dataclasses.replace(shipped, binds=Binds(shipped.binds.file, "keycode", {**shipped.binds.slots, "r2": ["input_player1_r2_btn"]}))
    got = app_wanted("retroarch", mapping, apps.stored("retroarch"), settings, eff(), THOR.arrangements["xbox"])
    assert [n for n in notes(got) if " bind " in n] == ["retroarch bind r2: r2 sends only an axis on this model; probe it with reap-scan models probe --slots r2"]
    assert [c.label for c in got if isinstance(c, KeyChange) and c.label.startswith("bind")] == ["bind south", "bind east", "bind west", "bind north"]


def test_ppsspp_binds_swap_under_nintendo():
    got = wanted("ppsspp", eff(**{"controls.layout": "nintendo"}), NOVA.arrangements["xbox"])
    binds = {c.label: c.value for c in got if isinstance(c, KeyChange) and c.label.startswith("bind")}
    assert binds == {"bind south": "10-97", "bind east": "10-96", "bind west": "10-100", "bind north": "10-99"}


def test_ppsspp_hotkeys_are_chords_and_show_fps_gets_a_note():
    got = app_wanted("ppsspp", apps.mapping("ppsspp"), apps.stored("ppsspp"), settings, eff(), NOVA.arrangements["xbox"])
    assert {c.key: c.value for c in got if isinstance(c, KeyChange)}[("ControlMapping", "Pause")] == "10-109:10-99"
    assert "ppsspp hotkeys.show_fps: no key for it" in [n.text for n in got if isinstance(n, Note)]


def test_ppsspp_notes_no_modifier_and_no_layout_since_chords_and_binds_carry_them():
    assert notes(wanted("ppsspp", arrangement=NOVA.arrangements["xbox"])) == ["ppsspp hotkeys.show_fps: no key for it"]
    assert notes(wanted("ppsspp", eff(**{"hotkeys.modifier": "none"}), NOVA.arrangements["xbox"])) == ["ppsspp hotkeys.show_fps: no key for it"]


def test_ppsspp_with_no_modifier_binds_each_hotkey_alone():
    got = wanted("ppsspp", eff(**{"hotkeys.modifier": "none"}), NOVA.arrangements["xbox"])
    assert {c.key: c.value for c in got if isinstance(c, KeyChange)}[("ControlMapping", "Pause")] == "10-99"


def test_a_hotkey_set_to_none_is_the_unbound_word():
    values = eff(**{"hotkeys.menu": "none"})
    retroarch = {c.key: c.value for c in wanted("retroarch", values, NOVA.arrangements["xbox"]) if isinstance(c, KeyChange)}
    ppsspp = {c.key: c.value for c in wanted("ppsspp", values, NOVA.arrangements["xbox"]) if isinstance(c, KeyChange)}
    assert retroarch[("input_menu_toggle_btn",)] == "nul" and ppsspp[("ControlMapping", "Pause")] == ""


def test_esde_layout_goes_through_its_swap_key():
    got = wanted("esde", arrangement=NOVA.arrangements["xbox"])
    assert [(c.file, c.key, c.value, c.label) for c in got if isinstance(c, KeyChange)] == [("es_settings.xml", ("InputSwapButtons",), "false", "controls.layout")]
    nintendo = wanted("esde", eff(**{"controls.layout": "nintendo"}), NOVA.arrangements["xbox"])
    assert {c.key: c.value for c in nintendo if isinstance(c, KeyChange)} == {("InputSwapButtons",): "true"}
    assert notes(got) == ["esde: no hotkey keys"]  # writing.md#hotkeys: an app with no hotkey keys at all gets one note


def test_melonds_hotkeys_are_skipped_with_a_modifier_set_and_listed_without():
    got = app_wanted("melonds", apps.mapping("melonds"), apps.stored("melonds"), settings, eff(), None)
    assert [n.text for n in got if isinstance(n, Note)][0].startswith("melonds can't hold select as a hotkey modifier; set apps.melonds.settings.hotkeys.modifier: none")
    assert [i.label for i in got if isinstance(i, Instruction)] == ["controls.layout"]
    got = app_wanted("melonds", apps.mapping("melonds"), apps.stored("melonds"), settings, eff(**{"hotkeys.modifier": "none"}), None)
    assert [i.text for i in got if isinstance(i, Instruction)][0] == "hotkeys.menu: Settings > Input > Key mapping: Pause = west"


def test_melonds_gets_one_modifier_note_and_a_note_per_hotkey_it_lacks():
    assert notes(wanted("melonds")) == [
        "melonds can't hold select as a hotkey modifier; set apps.melonds.settings.hotkeys.modifier: none to bind each hotkey to its button alone",
        "melonds hotkeys.exit: no key for it",
        "melonds hotkeys.show_fps: no key for it",
    ]


def test_an_app_with_no_modifier_key_gets_no_modifier_note_with_modifier_none():
    assert notes(wanted("melonds", eff(**{"hotkeys.modifier": "none"}))) == [
        "melonds hotkeys.exit: no key for it",
        "melonds hotkeys.show_fps: no key for it",
    ]


def test_a_by_hand_route_shows_its_values_entry():
    got = wanted("melonds")
    assert [i.text for i in got if isinstance(i, Instruction)] == [
        "controls.layout: Settings > Input > Key mapping: A, B, X, Y = A on the south button, B east, X west, Y north"
    ]


def test_watermelonds_by_hand_hotkeys_name_the_chord():
    got = wanted("watermelonds")
    assert [i.text for i in got if isinstance(i, Instruction)][0] == "hotkeys.menu: Settings > Input > Key mapping: Pause = select + west"


def test_a_by_hand_hotkey_set_to_none_names_no_chord():
    got = wanted("watermelonds", eff(**{"hotkeys.menu": "none"}))
    assert [i.text for i in got if isinstance(i, Instruction)][0] == "hotkeys.menu: Settings > Input > Key mapping: Pause = none"


def test_a_by_hand_block_lists_every_setting_once():
    got = app_wanted("duckstation", apps.mapping("duckstation"), None, settings, eff(), None)
    assert len(got) == 12 and all(isinstance(i, Instruction) for i in got) and got[0].text == "hotkeys.modifier = select, in DuckStation's settings"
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
        assert len(got) == 12
        return next(i.text for i in got if i.label == "folders.roms")

    assert roms("/r/ps2") == "folders.roms = /r/ps2, in NetherSX2's settings"
    assert roms("/r/a", "/r/b", "/r/c") == "folders.roms = /r/a, /r/b and /r/c, in NetherSX2's settings"
    assert roms() == "folders.roms = /storage/emulated/0/ROMs, in NetherSX2's settings"


def test_binds_without_controller_facts_are_one_note():
    got = wanted("retroarch")
    assert notes(got) == [  # the modifier can't be written, so neither are its hotkeys: one note for them
        "retroarch: no controller facts for this model; its hotkeys aren't written without the modifier",
        "retroarch: no controller facts for this model, so no binds",
    ]
    assert not [c for c in got if isinstance(c, KeyChange)]


PAD = Binds(
    "GCPadNew.ini", "dolphin_expression",
    {"south": ["GCPad1", "Buttons/A"], "east": ["GCPad1", "Buttons/B"], "l2": [["GCPad1", "Triggers/L"], ["GCPad1", "Triggers/L-Analog"]]},
    device=DeviceKey(("GCPad1", "Device"), "device_name", "Android/1/{name}"),
)


def pad_binds(arrangement, values=None, binds=PAD):
    """The binds' changes and notes for a made-up app that binds a pad and nothing else."""
    got = app_wanted("fakeapp", Mapping("fakeapp", None, {}, binds=binds), None, settings, values or eff(), arrangement)
    return [item for item in got if item != Note("fakeapp: no hotkey keys")]


def test_the_device_key_comes_first_and_a_slot_writes_each_of_its_keys():
    assert [(c.label, c.key[1], c.value) for c in pad_binds(RP5.arrangements["xbox"])] == [
        ("bind device", "Device", "Android/1/Xbox Wireless Controller"),
        ("bind south", "Buttons/A", "`Button A`"), ("bind east", "Buttons/B", "`Button B`"),
        ("bind l2", "Triggers/L", "`Axis 17+`"), ("bind l2", "Triggers/L-Analog", "`Axis 17+`"),
    ]
    retro = pad_binds(RP5.arrangements["retro"], eff(**{"controls.layout": "nintendo"}))  # another name, the faces swapped
    assert [c.value for c in retro][:3] == ["Android/1/Retroid Pocket Controller", "`Button A`", "`Button B`"]
    plain = pad_binds(RP5.arrangements["xbox"], binds=dataclasses.replace(PAD, device=DeviceKey(("GCPad1", "Device"), "device_name")))
    assert plain[0].value == "Xbox Wireless Controller"  # no written_as: the name alone


def test_no_bind_is_written_without_the_device_key(monkeypatch):
    assert pad_binds(None) == [Note("fakeapp: no controller facts for this model, so no binds")]

    def refuses(value, **_):
        raise Unencodable("the pad has no name here")

    monkeypatch.setitem(HANDLERS, "device_name", refuses)
    assert pad_binds(RP5.arrangements["xbox"]) == [Note("fakeapp: the pad has no name here, so no binds")]
    assert len(pad_binds(RP5.arrangements["xbox"], binds=dataclasses.replace(PAD, device=None))) == 4  # an app with no device key


def test_a_route_that_isnt_built_is_a_note():
    mapping = Mapping("fakeapp", None, {"controls.layout": Route("automation", actions=("input tap 1 1",))})
    got = app_wanted("fakeapp", mapping, None, settings, eff(), None)
    assert notes(got) == ["fakeapp controls.layout: the automation route isn't built", "fakeapp: no hotkey keys"]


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


def test_a_chord_of_the_modifier_with_itself_is_a_note():  # the app would take it for the modifier alone
    assert one_button("start") == ([("menu", "108,99"), ("exit", ""), ("a", "96"), ("x", "99")], ["fakeapp hotkeys.exit: start is the hotkey modifier itself"])


@pytest.mark.parametrize(
    ("app", "written"),
    [
        ("ppsspp", [""]),  # it was given 10-108:10-108; unbound, so an earlier run's Exit doesn't stay
        # by hand: the instruction said start + start; now it says to clear it, so what an earlier one had you set doesn't stay
        ("watermelonds", ["hotkeys.exit: Settings > Input > Key mapping: Exit game = none"]),
        ("armsx2", ["hotkeys.exit: Settings > Hotkeys: Close Game & Quit = none"]),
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
    assert arrangement_for(None, "xbox") == (None, "no controller facts for this model: the controller mode isn't set and its apps get no binds")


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


def test_rescope_moves_route_and_bind_changes_to_the_core_override_and_drops_the_rest():
    facts = Apps().stored("retroarch").facts
    changes = [KeyChange("retroarch.cfg", ("input_player1_a_btn",), "97", "bind south"),
               KeyChange("retroarch.cfg", ("savefile_directory",), "/x", "folders.saves", folder="/x"), Note("n")]
    got = rescope(changes, facts, "core", Scoped(library_name="Snes9x"), {("retroarch.cfg", ("input_player1_a_btn",)): "96"})
    assert got == [KeyChange("core_override", ("input_player1_a_btn",), "97", "bind south", scoped=Scoped(library_name="Snes9x"), below="96")]
    gb = Scoped(library_name="Gambatte", content_folder="gb")
    assert rescope(changes, facts, "content_folder", gb, {}) == [  # nothing below: compared as an own file's key is
        KeyChange("content_folder_override", ("input_player1_a_btn",), "97", "bind south", scoped=gb)
    ]
    assert rescope([Instruction("x", "y")], facts, "core", Scoped(library_name="Snes9x"), {}) == []
    pause = [KeyChange("controls.ini", ("ControlMapping", "Pause"), "10-109", "hotkeys.menu")]
    assert rescope(pause, Apps().stored("ppsspp").facts, "core", Scoped(library_name="x"), {}) == []  # no such place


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

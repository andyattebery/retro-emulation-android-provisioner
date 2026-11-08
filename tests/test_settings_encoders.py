import dataclasses

import pytest

from reap.appdata import ENCODERS, data_dir, load_controller
from reap.settings.encoders import HANDLERS, Unencodable, encode

NOVA = load_controller(data_dir() / "models", "rp-nova")
THOR = load_controller(data_dir() / "models", "thor")
DMG = load_controller(data_dir() / "models", "pocket-dmg")


def test_every_encoder_name_has_a_handler():
    assert set(HANDLERS) == set(ENCODERS)


def test_keycode_writes_the_slots_keycode_in_this_arrangement():
    assert encode("keycode", "south", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "96"
    assert encode("keycode", "south", values=None, unbound="nul", arrangement=NOVA.arrangements["retro"]) == "97"


def test_none_is_the_mappings_unbound_word():
    assert encode("keycode", "none", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "nul"


def test_none_is_the_values_entry_for_none_before_the_unbound_word():
    values = (("none", "0"),)
    assert encode("keycode", "none", values=values, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "0"


def test_an_empty_unbound_word_is_still_a_word():
    assert encode("ppsspp_binding", "none", values=None, unbound="", arrangement=NOVA.arrangements["xbox"], chord="select") == ""


def test_none_with_no_unbound_word_is_unencodable():
    with pytest.raises(Unencodable, match="no word for an unbound button in this mapping"):
        encode("keycode", "none", values=None, unbound=None, arrangement=NOVA.arrangements["xbox"])


def test_an_axis_only_slot_cannot_be_a_keycode():
    with pytest.raises(Unencodable, match=r"r2 sends only an axis on this model; probe it with reap-scan models probe --slots r2"):
        encode("keycode", "r2", values=None, unbound="nul", arrangement=THOR.arrangements["xbox"])


def test_a_slot_with_key_and_axis_uses_the_key():
    assert encode("keycode", "r2", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "105"


def test_a_slot_that_sends_nothing_is_unencodable():
    arrangement = dataclasses.replace(NOVA.arrangements["xbox"], slots={**NOVA.arrangements["xbox"].slots, "l3": None})
    with pytest.raises(Unencodable, match="^l3 sends nothing on this model$"):
        encode("keycode", "l3", values=None, unbound="nul", arrangement=arrangement)
    with pytest.raises(Unencodable, match="^l3 sends nothing on this model$"):
        encode("ppsspp_binding", "west", values=None, unbound="", arrangement=arrangement, chord="l3")


def test_a_name_that_isnt_a_slot_is_a_programming_error():
    with pytest.raises(ValueError):
        encode("keycode", "a", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"])


def test_ppsspp_binding_prefers_the_key_and_falls_back_to_the_axis_form():
    assert encode("ppsspp_binding", "r2", values=None, unbound="", arrangement=NOVA.arrangements["xbox"]) == "10-105"
    assert encode("ppsspp_binding", "r2", values=None, unbound="", arrangement=THOR.arrangements["xbox"]) == "10-4036"  # axis 18, +
    assert encode("ppsspp_binding", "up", values=None, unbound="", arrangement=NOVA.arrangements["xbox"]) == "10-4033"  # axis 16, -


def test_ppsspp_binding_chords_the_modifier_first():
    assert encode("ppsspp_binding", "west", values=None, unbound="", arrangement=NOVA.arrangements["xbox"], chord="select") == "10-109:10-99"


def test_an_encoder_that_writes_one_button_refuses_a_chord():
    xbox = NOVA.arrangements["xbox"]
    with pytest.raises(Unencodable, match="^keycode can't write a two-button chord$"):
        encode("keycode", "west", values=None, unbound="nul", arrangement=xbox, chord="select")
    with pytest.raises(Unencodable, match="^text can't write a two-button chord$"):
        encode("text", "west", values=None, unbound=None, arrangement=None, chord="select")
    with pytest.raises(Unencodable, match="^device_name can't write a two-button chord$"):
        encode("device_name", None, values=None, unbound=None, arrangement=xbox, chord="select")


def test_a_hotkey_set_to_none_is_the_unbound_word_even_with_a_chord():  # a hotkey set to none names no chord
    assert encode("keycode", "none", values=None, unbound="nul", arrangement=NOVA.arrangements["xbox"], chord="select") == "nul"


def test_text_writes_none_even_with_a_chord():  # a hotkey set to none names no chord
    assert encode("text", "none", values=None, unbound=None, arrangement=None, chord="select") == "none"
    assert encode("text", "none", values=(("none", "0"),), unbound=None, arrangement=None, chord="select") == "0"


def test_ppsspp_binding_without_controller_facts_is_unencodable():
    with pytest.raises(Unencodable, match="no controller facts"):
        encode("ppsspp_binding", "west", values=None, unbound="", arrangement=None)


def test_text_uses_the_values_table_by_text():
    assert encode("text", "nintendo", values=(("xbox", "false"), ("nintendo", "true")), unbound=None, arrangement=None) == "true"


def test_text_without_an_entry_is_the_value_as_text():
    assert encode("text", True, values=None, unbound=None, arrangement=None) == "true"
    assert encode("text", "Save Files", values=(("xbox", "false"),), unbound=None, arrangement=None) == "Save Files"


def test_device_name_is_the_pads_name():
    assert encode("device_name", None, values=None, unbound=None, arrangement=NOVA.arrangements["xbox"]) == "Xbox Wireless Controller"
    assert encode("device_name", None, values=None, unbound=None, arrangement=DMG.arrangements["xbox"]) == "AYANEO Controller"


def test_device_name_without_controller_facts_is_unencodable():
    with pytest.raises(Unencodable, match="no controller facts"):
        encode("device_name", None, values=None, unbound=None, arrangement=None)


def test_no_controller_facts_is_unencodable_for_a_keycode():
    with pytest.raises(Unencodable, match="no controller facts"):
        encode("keycode", "south", values=None, unbound="nul", arrangement=None)

import dataclasses

import pytest

from reap.appdata import ENCODERS, Signal, data_dir, load_controller
from reap.settings.encoders import DOLPHIN_KEYS, HANDLERS, Unencodable, _axis_first, encode

NOVA = load_controller(data_dir() / "models", "rp-nova")
THOR = load_controller(data_dir() / "models", "thor")
RP5 = load_controller(data_dir() / "models", "rp5")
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


def dolphin(value, arrangement=RP5.arrangements["xbox"], **kwargs):
    return encode("dolphin_expression", value, **{"values": None, "unbound": None, "arrangement": arrangement, **kwargs})


def test_dolphin_expression_names_a_key_or_an_axis_between_backticks():
    assert dolphin("south") == "`Button A`" and dolphin("south", RP5.arrangements["retro"]) == "`Button B`"
    assert dolphin("west") == "`Button X`" and dolphin("north") == "`Button Y`" and dolphin("select") == "`Select`"
    assert dolphin("start") == "`Start`" and dolphin("l1") == "`Button L1`" and dolphin("r1") == "`Button R1`"
    assert dolphin("l2") == "`Axis 17+`" and dolphin("up") == "`Axis 16-`" and dolphin("right_stick_right") == "`Axis 11+`"


def test_dolphin_expression_writes_the_axis_of_a_trigger_that_sends_a_key_too():  # keycode writes the key: 104
    assert NOVA.arrangements["xbox"].slots["l2"].key == 104
    assert dolphin("l2", NOVA.arrangements["xbox"]) == "`Axis 23+`" and dolphin("r2", DMG.arrangements["xbox"]) == "`Axis 22+`"


def test_a_slot_that_sends_both_is_its_axis_alone_for_the_encoders_that_read_it_so():
    nova = NOVA.arrangements["xbox"]
    assert nova.slots["l2"] == Signal(key=104, axis=23, sign="+") and _axis_first(nova, "l2") == Signal(axis=23, sign="+")
    assert _axis_first(nova, "south") == Signal(key=96) and _axis_first(nova, "up") == Signal(axis=16, sign="-")
    with pytest.raises(Unencodable, match="no controller facts"):
        _axis_first(None, "l2")


def test_dolphin_expression_names_every_keycode_the_models_send():
    models = [load_controller(data_dir() / "models", path.stem) for path in sorted((data_dir() / "models").glob("*.json"))]
    sent = {signal.key for model in models for arrangement in model.arrangements.values() for signal in arrangement.slots.values() if signal}
    assert len(models) == 4 and sent - {None} == set(DOLPHIN_KEYS)
    assert dolphin("l3") == "`Button L3`" and dolphin("r3") == "`Button R3`"


def test_a_keycode_with_no_dolphin_name_is_unencodable():
    paddle = dataclasses.replace(RP5.arrangements["xbox"], slots={**RP5.arrangements["xbox"].slots, "l3": Signal(key=188)})
    with pytest.raises(Unencodable, match="^l3 sends keycode 188, which reap has no Dolphin name for$"):
        dolphin("l3", paddle)


def test_dolphin_expression_writes_none_as_the_unbound_word_and_refuses_a_chord():
    assert dolphin("none", unbound="", chord="select") == ""
    with pytest.raises(Unencodable, match="^dolphin_expression can't write a two-button chord$"):
        dolphin("west", chord="select")


def flycast(value, arrangement=RP5.arrangements["xbox"], **kwargs):
    return encode("flycast_binding", value, **{"values": None, "unbound": "", "arrangement": arrangement, **kwargs})


def test_flycast_binding_is_a_keycode_or_an_axis_and_the_modifier_comes_first():
    assert flycast("south") == "96" and flycast("south", RP5.arrangements["retro"]) == "97" and flycast("r2") == "18+"
    assert flycast("west", chord="select") == "109,99" and flycast("r2", chord="select") == "109,18+"
    assert flycast("none", chord="select") == ""
    with pytest.raises(Unencodable, match="no controller facts"):
        flycast("west", None)


def fires(chord, pressed):
    """Whether Flycast v2.7 takes the inputs as the chord once all are down: InputSet::ends_with in core/input/mapping.cpp,
    where a chord of two is ordered and a longer one isn't (the flycast_mapping handler's flag)."""
    chord = chord.split(",")
    return any(set(held[-len(chord):]) == set(chord) if len(chord) > 2 else held[-2:] == chord for held in (pressed[:n] for n in range(1, len(pressed) + 1)))


def test_a_chord_on_a_trigger_that_sends_a_key_and_an_axis_holds_both():  # they come in no fixed order
    nova = NOVA.arrangements["xbox"]  # r2 sends 105 and 22+, l2 104 and 23+
    assert flycast("r2", nova) == "22+"  # alone, either would do
    assert flycast("r2", nova, chord="select") == "109,105,22+" and flycast("west", nova, chord="l2") == "104,23+,99"
    assert flycast("r2", nova, chord="l2") == "104,23+,105,22+"
    for trigger in (["105", "22+"], ["22+", "105"]):
        assert fires(flycast("r2", nova, chord="select"), ["109", *trigger])
        assert not all(fires(f"109,{one}", ["109", *trigger]) for one in trigger)  # one of the two is dead in each order
    for trigger in (["104", "23+"], ["23+", "104"]):
        assert fires(flycast("west", nova, chord="l2"), [*trigger, "99"])


def test_flycast_binding_writes_a_hat_axis_as_the_dpad_key_flycast_turns_it_into():
    slots = RP5.arrangements["xbox"].slots
    assert [(slots[slot].axis, slots[slot].sign, flycast(slot)) for slot in ("up", "down", "left", "right")] == [
        (16, "-", "19"), (16, "+", "20"), (15, "-", "21"), (15, "+", "22"),
    ]
    assert flycast("right_stick_right") == "11+"  # any other axis stays one

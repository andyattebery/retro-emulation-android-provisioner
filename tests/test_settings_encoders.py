import dataclasses

import pytest

from reap.appdata import ENCODERS, Signal, data_dir, load_model
from reap.settings.encoders import DOLPHIN_KEYS, HANDLERS, Unencodable, encode

NOVA = load_model(data_dir() / "models", "rp-nova").controller
THOR = load_model(data_dir() / "models", "thor").controller
RP5 = load_model(data_dir() / "models", "rp5").controller


def test_every_encoder_name_has_a_handler():
    assert set(HANDLERS) == set(ENCODERS)


def test_none_is_the_values_entry_for_none_before_the_unbound_word():
    values = (("none", "0"),)
    assert encode("keycode", "none", values=values, unbound="nul", arrangement=NOVA.arrangements["xbox"]) == "0"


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


def test_an_encoder_that_writes_one_button_refuses_a_chord():
    xbox = NOVA.arrangements["xbox"]
    with pytest.raises(Unencodable, match="^keycode can't write a two-button chord$"):
        encode("keycode", "west", values=None, unbound="nul", arrangement=xbox, chord="select")
    with pytest.raises(Unencodable, match="^text can't write a two-button chord$"):
        encode("text", "west", values=None, unbound=None, arrangement=None, chord="select")
    with pytest.raises(Unencodable, match="^device_name can't write a two-button chord$"):
        encode("device_name", None, values=None, unbound=None, arrangement=xbox, chord="select")


def test_device_name_without_controller_facts_is_unencodable():
    with pytest.raises(Unencodable, match="no controller facts"):
        encode("device_name", None, values=None, unbound=None, arrangement=None)


def dolphin(value, arrangement=RP5.arrangements["xbox"], **kwargs):
    return encode("dolphin_expression", value, **{"values": None, "unbound": None, "arrangement": arrangement, **kwargs})


def test_dolphin_expression_names_every_keycode_the_models_send():
    models = [load_model(data_dir() / "models", path.stem).controller for path in sorted((data_dir() / "models").glob("*.json"))]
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


def fires(chord, *pressed):
    """Whether Flycast v2.7 takes what was pressed, in order, as the chord at any point: InputSet::ends_with in
    core/input/mapping.cpp, which wants the chord's inputs last, and counts an input bound to nothing too."""
    chord = chord.split(",")
    return any(list(pressed[:n])[-len(chord):] == chord for n in range(1, len(pressed) + 1))


def test_a_chord_on_a_trigger_that_sends_a_key_and_an_axis_follows_the_order_they_come_in():
    nova = NOVA.arrangements["xbox"]
    l2, r2 = ("104", "23+"), ("105", "22+")  # the key first, as in each recorded pull (devices.md, Trigger keycodes)
    assert flycast("r2", nova, chord="select") == "109,105" and fires("109,105", "109", *r2)
    assert flycast("west", nova, chord="l2") == "23+,99" and fires("23+,99", *l2, "99")
    assert flycast("r2", nova, chord="l2") == "23+,105" and fires("23+,105", *l2, *r2)
    assert not fires("109,22+", "109", *r2)  # the axis, which came last, with the key in between
    assert not fires("109,105", *r2, "109", "99")  # R2 held in a game, then Select and X: the menu alone
    assert flycast("r2", nova) == "22+"  # alone, the axis: the game's own bind, which the hotkey takes the place of


def test_flycast_binding_writes_a_hat_axis_as_the_dpad_key_flycast_turns_it_into():
    slots = RP5.arrangements["xbox"].slots
    assert [(slots[slot].axis, slots[slot].sign, flycast(slot)) for slot in ("up", "down", "left", "right")] == [
        (16, "-", "19"), (16, "+", "20"), (15, "-", "21"), (15, "+", "22"),
    ]
    assert flycast("right_stick_right") == "11+"  # any other axis stays one

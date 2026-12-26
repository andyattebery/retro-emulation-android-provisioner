"""What a config's value means for one of a core's own options, and how a choice is typed (docs/topics/settings.md#a-cores-options)."""

import pytest
import yaml

from reap.appdata import Apps, CoreOption
from reap.config.user import _Loader


def option(*choices, default=None, open=False, label="Label"):
    values = tuple(each if isinstance(each, tuple) else (each, None) for each in choices)
    return CoreOption(label, default if default is not None else values[0][0], values, open)


SNES9X = {
    "snes9x_aspect": option("4:3", "auto", "8:7"),
    "snes9x_blend": option(("disabled", "Disabled"), "merge", ("blur", "Smoothed")),
    "snes9x_speed": option("1.0", "2", "60"),
}
MGBA = {"mgba_gb": option("OFF", "ON", label="Game Boy"), "mgba_carts": option(default="none", open=True)}


@pytest.mark.parametrize("choices, value, choice", [
    (("disabled", "auto"), "auto", "auto"),
    (("disabled", "auto"), "Auto", None),  # text as it is
    (("50", "60"), 60, "60"),
    (("50", "60"), 60.0, "60"),
    (("1.0", "1.10"), 1, "1.0"),
    (("1.0", "1.10"), 1.1, "1.10"),
    (("+1", "-1"), 1, "+1"),
    (("50", "60"), 55, None),
    (("50", "60"), "60.0", None),
    (("1", "1.0"), 1, None),  # two read as it
    (("50%", "60%"), 50, None),
    (("disabled", "auto"), False, "disabled"),
    (("auto", "OFF", "On"), False, "OFF"),
    (("auto", "OFF", "On"), True, "On"),
    (("False", "True"), False, "False"),
    (("False", "True"), True, "True"),
    (("no", "yes"), False, "no"),
    (("no", "yes"), True, "yes"),
    (("off", "weak"), True, None),  # no word for yes
    (("off", "disabled"), False, None),  # two words for no
    (("0", "1"), False, None),
    (("0", "1"), True, None),
    (("a", "b"), None, None),
    (("inf", "nan"), float("inf"), None),
])
def test_a_value_means_the_choice_you_would_expect(choices, value, choice):
    assert option(*choices).choice(value) == choice


def test_an_open_option_takes_any_text_and_its_own_listed_words():
    cartridge = option("none", "60", "off", open=True)
    assert cartridge.choice("Game (USA).crt") == "Game (USA).crt"
    assert (cartridge.choice(60), cartridge.choice(False)) == ("60", "off")
    assert cartridge.choice(5) is None and "takes any text, not 5; YAML reads" in cartridge.check(5, "snes9x")
    for text in ('a "b"', "a\nb"):  # RetroArch's file has no way to hold them
        assert cartridge.choice(text) is None and "can't hold a line break or a double quote" in cartridge.check(text, "snes9x")


def test_a_wrong_value_gets_the_list_and_the_likely_choice():
    blend = SNES9X["snes9x_blend"]
    assert blend.check("blur", "snes9x") is None and blend.check(False, "snes9x") is None
    assert blend.check("blurr", "snes9x") == "expected one of disabled, merge, blur, not 'blurr' (did you mean `blur`?)"
    assert "(did you mean `blur`?)" in blend.check("smoothed", "snes9x")  # the menu's word for it
    assert "(did you mean `disabled`?)" in blend.check("Disabled", "snes9x")
    assert "did you mean" not in blend.check("xyz", "snes9x")
    assert "(did you mean `'4:3'`?)" in SNES9X["snes9x_aspect"].check("4;3", "snes9x")  # as you would type it


@pytest.mark.parametrize("choices, value, meant", [
    (("4:3", "auto"), 243, "'4:3'"),  # what YAML makes of an unquoted 4:3
    (("0xd420", "0xd500"), 0xd420, "'0xd420'"),
    (("100%", "150%"), 150, "150%"),
    (("8_pixels", "12_pixels"), 12.0, "12_pixels"),
    (("original", "2x", "2x_hv"), 2, "2x` or `2x_hv"),
    (("disabled", "+25%"), 25, "+25%"),
    (("4 frames", "8:7"), 4, "4 frames"),
])
def test_a_number_that_is_no_choice_gets_the_one_it_stands_for(choices, value, meant):
    assert option(*choices).check(value, "x").endswith(f"(did you mean `{meant}`?)")


@pytest.mark.parametrize("choices, value", [
    (("50", "60"), 55), (("50%", "60%"), 5), (("0xd420", "auto"), 0), (("1", "2"), float("nan")), (("8:7", "x"), 8), (("off", "x"), 0),
    (("2a", "2b", "2c", "2d"), 2),  # too many to be a hint
])
def test_a_number_that_stands_for_none_gets_the_word_about_quotes(choices, value):
    message = option(*choices).check(value, "x")
    assert "did you mean" not in message and message.endswith("so quote a text like those")


def test_true_or_false_with_no_word_for_it_is_told_so_and_not_to_quote_it():
    assert option("auto", "ntsc").check(False, "x") == "expected one of auto, ntsc; YAML reads an unquoted off or no as false, and no one choice here means no"
    assert option(("0", "Off"), "4").check(False, "x").endswith("as false (did you mean `0`?)")  # the menu's word for it
    assert option(("0", "Off"), ("1", "Disabled")).check(False, "x").endswith("no one choice here means no")
    assert option("off", "weak").check(True, "x").endswith("reads an unquoted on or yes as true, and no one choice here means yes")


def test_a_very_long_list_is_left_to_the_command_that_gives_it():
    many = option(*(f"palette number {n}" for n in range(200)))
    message = many.check("palette numbr 7", "gambatte")
    assert message.startswith("expected one of its 200 choices, which `reap config options gambatte` lists, not") and "did you mean `palette number 7`?" in message


@pytest.mark.parametrize("choice, typed", [
    ("60", "60"), ("off", "off"), ("auto", "auto"), ("+25%", "+25%"),
    ("4:3", "'4:3'"), ("0x1F", "'0x1F'"), ("null", "'null'"), ("ends in a space ", "'ends in a space '"),
    ("mame (ym2612)", "'mame (ym2612)'"),  # quoted for the reader: a bracket is where the listing puts the menu's word
    ("*x", "'*x'"), ("[x", "'[x'"), ("2001-99-99", "'2001-99-99'"),
])
def test_a_choice_has_quotes_only_where_it_needs_them(choice, typed):
    assert option(choice, "other").typed(choice) == typed


def test_a_core_is_found_by_its_exact_name_only():  # its file would open under another case where the file system ignores case
    assert Apps().core("gambatte") is not None
    assert Apps().core("Gambatte") is None and Apps().core("../apps/retroarch") is None and Apps().core("x" * 300) is None


def test_every_shipped_choice_typed_as_reap_shows_it_means_that_choice():
    apps = Apps()
    for core in apps.cores():
        for name, each in (apps.core(core).options or {}).items():
            for choice, _label in each.values:
                (value,) = yaml.load(f"[{each.typed(choice)}]", Loader=_Loader)
                assert each.choice(value) == choice, (name, choice, value)

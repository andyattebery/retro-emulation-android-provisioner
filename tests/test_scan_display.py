"""reap.scan.display on real `dumpsys display` output, in tests/data/dumpsys-display/: rp5.txt is a whole dump;
nova.txt and thor.txt are the earlier project's captures, their DisplayDeviceInfo lines only."""

import re
from pathlib import Path

import pytest

from reap.appdata import Screen
from reap.scan.display import Shown, parse_screens

RP5, NOVA, THOR = ((Path(__file__).parent / "data" / "dumpsys-display" / f"{name}.txt").read_text(encoding="utf-8") for name in ("rp5", "nova", "thor"))
_LOGICAL_LINE = next(line for line in RP5.splitlines() if "mOverrideDisplayInfo=" in line)


def logical(name, display_id, held, rotation):
    """The RP5's own mOverrideDisplayInfo line, made another display's: the captures of the Nova and the Thor hold none,
    so their sizes as held here are made up."""
    line = _LOGICAL_LINE.replace('"Built-in Screen", displayId 0"', f'"{name}", displayId {display_id}"')
    return line.replace("real 1920 x 1080", f"real {held[0]} x {held[1]}").replace("rotation 1,", f"rotation {rotation},")


NOVA_DISPLAY = "\n".join([NOVA, logical("Built-in Screen", 0, (1280, 960), 3)])
THOR_DISPLAY = "\n".join([THOR, logical("Screen-2", 4, (1240, 1080), 1), logical("Built-in Screen", 0, (1920, 1080), 1)])
_HDMI = THOR.splitlines()[1].replace('"Screen-2"', '"HDMI Screen"').replace("1080 x 1240", "3840 x 2160").replace("height=1240", "height=2160")
HDMI = _HDMI.replace("width=1080", "width=3840", 1).replace("type INTERNAL", "type EXTERNAL")  # its two modes differ in size


def test_the_rp5s_whole_dump():
    assert parse_screens(RP5) == ([Shown(Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60,)), 1)], [])


def test_the_novas_capture():
    assert parse_screens(NOVA_DISPLAY) == ([Shown(Screen("Built-in Screen", (1280, 960), (960, 1280), (60, 120)), 3)], [])


def test_the_thors_capture_has_two_screens_in_display_order():
    shown, warnings = parse_screens(THOR_DISPLAY)  # its logical displays are listed the other way round
    assert [each.screen for each in shown] == [
        Screen("Built-in Screen", (1920, 1080), (1080, 1920), (60, 120)),
        Screen("Screen-2", (1240, 1080), (1080, 1240), (60, 120), presentation=True),
    ]
    assert warnings == []


def test_displays_that_arent_built_in_are_left_out_with_a_warning():
    # Android gives every external display one name, and may show one without a size as held
    text = "\n".join([RP5, HDMI, HDMI, logical("HDMI Screen", 2, (3840, 2160), 0), "    mOverrideDisplayInfo=null"])
    shown, warnings = parse_screens(text)
    assert shown == parse_screens(RP5)[0]
    assert warnings == ["HDMI Screen isn't built in (its type is EXTERNAL), so it's left out"]


_LONG = THOR.splitlines()[1]
_NAMESAKE = HDMI.replace("HDMI Screen", "Built-in Screen")  # a display that isn't built in, named as one that is


@pytest.mark.parametrize("text, message", [
    ("", "it lists no built-in screen"),
    (HDMI, "it lists no built-in screen"),
    (NOVA, "no logical display gives the size of Built-in Screen as held"),
    ("\n".join([THOR, logical("Built-in Screen", 0, (1920, 1080), 1)]), "no logical display gives the size of Screen-2 as held"),
    (NOVA_DISPLAY + "\n" + logical("Screen-2", 1, (1240, 1080), 1), "no display device is named Screen-2, as a logical display is"),
    (NOVA + "\n" + NOVA_DISPLAY, "two displays are named Built-in Screen"),
    (NOVA_DISPLAY + "\n" + _NAMESAKE, "two displays are named Built-in Screen"),
    (_NAMESAKE + "\n" + NOVA_DISPLAY, "two displays are named Built-in Screen"),
    (NOVA_DISPLAY + "\n" + logical("Built-in Screen", 1, (1280, 960), 3), "two logical displays are named Built-in Screen"),
    (NOVA_DISPLAY.replace("{id=1, width=960, height=1280", "{id=1, width=720, height=960"), "Built-in Screen's modes differ in size: 720x960, 960x1280"),
    (NOVA_DISPLAY.replace("fps=60.000004", "fps=NaN", 1), "can't read the modes of Built-in Screen"),
    (NOVA_DISPLAY.replace("supportedModes [", "modes ["), "can't read the modes of Built-in Screen"),
    (NOVA_DISPLAY.replace("real 1280 x 960", "real 1024 x 768"),  # `wm size 768x1024` set on the device
     "Built-in Screen: held and panel are the same two numbers in either order, not (1024, 768) and (960, 1280)"),
    (NOVA + "\n    mOverrideDisplayInfo=null", "no logical display gives the size of Built-in Screen as held"),
    (_LONG.replace("type INTERNAL", "kind INTERNAL"), f"can't read this line: {_LONG.strip()[:80]}…"),
], ids=["empty", "no-built-in", "no-logical-displays", "one-logical-display-missing", "no-device", "device-twice", "namesake-after",
        "namesake-before", "logical-twice", "mode-sizes",
        "a-mode-unread", "no-modes", "size-overridden", "logical-null", "no-type"])
def test_what_cant_be_told_is_refused(text, message):
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        parse_screens(text)

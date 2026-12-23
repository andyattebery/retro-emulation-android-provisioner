import io
import re
from dataclasses import replace

import pytest

from reap.appdata import ARRANGEMENTS, SLOTS, Arrangement, Controller, Pad, Probed, Screen, ScreenFacts, Signal, StoredModel, Switch, load_model, model_from, save_model
from reap.errors import DeviceError
from reap.scan import models
from reap.scan.models import (
    AXES,
    KEYCODES,
    Aborted,
    AbsRange,
    DumpsysPad,
    Event,
    InputNode,
    KeyLayout,
    Known,
    Refused,
    Session,
    choose_device,
    compare_model,
    known_facts,
    latest_session,
    parse_abs_ranges,
    parse_dumpsys_input,
    parse_getevent,
    parse_input_devices,
    parse_key_layout,
    parse_settings_list,
    probe,
    settings_change,
    signal_from,
    write_aborted,
    write_refused,
    write_session,
)
from tests.fakes import FakeAdb, FakeDevice, device_props
from tests.test_appdata import NOVA, NOVA_SCREEN
from tests.test_scan_display import NOVA_DISPLAY, THOR_DISPLAY

NOVA_DEVICES = """\
I: Bus=0003 Vendor=2022 Product=3002 Version=0111
N: Name="Xbox Wireless Controller"
P: Phys=
S: Sysfs=/devices/virtual/misc/uhid/0003:2022:3002.0001/input/input5
U: Uniq=
H: Handlers=event5 js0
B: PROP=0
B: EV=20001b
B: KEY=7fdb000000000000 0 0 0 0
B: ABS=3063f
B: MSC=10
B: FF=107030000 0

I: Bus=0019 Vendor=0001 Product=0001 Version=0100
N: Name="gpio-keys"
P: Phys=gpio-keys/input0
S: Sysfs=/devices/platform/soc/soc:gpio_keys/input/input0
U: Uniq=
H: Handlers=event0
B: PROP=0
B: EV=3
B: KEY=8000 10000000000000 0

"""

NOVA_DUMPSYS = """\
INPUT MANAGER (dumpsys input)

Event Hub State:
  BuiltInKeyboardId: -2
  Devices:
    -1: Virtual
      Classes: KEYBOARD | ALPHAKEY
      Path: <virtual>
      Enabled: true
      Descriptor: a718a782d34bc767f4689c232d64d527998ea7fd
      Location:
      ControllerNumber: 0
      UniqueId: <virtual>
      Identifier: bus=0x0000, vendor=0x0000, product=0x0000, version=0x0000
      KeyLayoutFile: /system/usr/keylayout/Generic.kl
      KeyCharacterMapFile: /system/usr/keychars/Virtual.kcm
      ConfigurationFile:
    3: gpio-keys
      Classes: KEYBOARD
      Path: /dev/input/event0
      Enabled: true
      Descriptor: 485d69228e24f5e46da1598745890b214130dbc4
      Location: gpio-keys/input0
      ControllerNumber: 0
      UniqueId:
      Identifier: bus=0x0019, vendor=0x0001, product=0x0001, version=0x0100
      KeyLayoutFile:
      KeyCharacterMapFile: /system/usr/keychars/Generic.kcm
      ConfigurationFile:
    7: Xbox Wireless Controller
      Classes: KEYBOARD | GAMEPAD | JOYSTICK
      Path: /dev/input/event5
      Enabled: true
      Descriptor: ee6d26f8ce1cc60310155713f3660225d7d89557
      Location:
      ControllerNumber: 1
      UniqueId:
      Identifier: bus=0x0003, vendor=0x2022, product=0x3002, version=0x0111
      KeyLayoutFile: /vendor/usr/keylayout/Vendor_2022_Product_3002.kl
      KeyCharacterMapFile: /system/usr/keychars/Generic.kcm
      ConfigurationFile:

Input Reader State (Nums of device: 3):
  Device 7: Xbox Wireless Controller
    EventHub Devices: [ 7 ]
    Generation: 26
    IsExternal: true
    Sources: KEYBOARD | DPAD | GAMEPAD | JOYSTICK
    ControllerNum: 1
"""

KL = """\
# Vendor_2022_Product_3002.kl, an excerpt
key 304   BUTTON_A
key 0x131 BUTTON_B

key usage 0x0c006F BRIGHTNESS_UP
led 0x00 NUM_LOCK

axis 0x02 Z flat 4096
axis 0x09 GAS
axis 0x10 split 0x80 HAT_Y GAS
"""

GENERIC_KL = """\
# Generic.kl, an excerpt
key 313   BUTTON_R2
key 113   VOLUME_MUTE
axis 0x00  X
axis 0x09  GAS
axis 0x11  HAT_Y
"""

RANGES = """\
add device 1: /dev/input/event5
  bus:      0003
  vendor    2022
  product   3002
  version   0111
  name:     "Xbox Wireless Controller"
  location: ""
  id:       ""
  version:  1.0.1
  events:
    KEY (0001): 0130  0131  0133  0134  0136  0137  0139  013a
                013b  013c  013d  013e
    ABS (0003): 0000  : value 128, min 0, max 255, fuzz 0, flat 15, resolution 0
                0009  : value 0, min 0, max 255, fuzz 0, flat 0, resolution 0
                0011  : value 0, min -1, max 1, fuzz 0, flat 0, resolution 0
    MSC (0004): 0004
    FF  (0015): 0050  0051  0058  0059  005a  0060
  input props:
    <none>
"""

PRESS_304 = """\
0004 0004 00090001
0001 0130 00000001
0000 0000 00000000
0004 0004 00090001
0001 0130 00000000
0000 0000 00000000
"""

PRESS_999 = """\
0001 03e7 00000001
0000 0000 00000000
0001 03e7 00000000
0000 0000 00000000
"""

PRESS_113 = """\
0001 0071 00000001
0000 0000 00000000
"""

PULL_9 = """\
0003 0009 00000040
0000 0000 00000000
0003 0009 000000c0
0000 0000 00000000
0003 0009 000000ff
0000 0000 00000000
0003 0009 00000000
0000 0000 00000000
"""

PRESS_313_WITH_GAS = """\
0001 0139 00000001
0003 0009 000000ff
0000 0000 00000000
0001 0139 00000000
0003 0009 00000000
0000 0000 00000000
"""

HAT_UP = """\
0003 0011 00000000
0003 0011 ffffffff
0000 0000 00000000
0003 0011 00000000
0000 0000 00000000
"""


def test_the_tables_hold_androids_numbers():
    assert (KEYCODES["BUTTON_A"], KEYCODES["BUTTON_MODE"], KEYCODES["DPAD_CENTER"], KEYCODES["MENU"]) == (96, 110, 23, 82)
    assert (KEYCODES["BUTTON_1"], KEYCODES["BUTTON_16"], len(KEYCODES)) == (188, 203, 39)
    assert (AXES["X"], AXES["Z"], AXES["HAT_Y"], AXES["GAS"], AXES["BRAKE"], len(AXES)) == (0, 11, 16, 22, 23, 15)


def test_input_devices_lists_each_node_with_its_event_handler():
    assert parse_input_devices(NOVA_DEVICES)[0] == InputNode("Xbox Wireless Controller", "2022", "3002", "event5", js=True)
    assert parse_input_devices(NOVA_DEVICES)[1:] == [InputNode("gpio-keys", "0001", "0001", "event0", js=False)]


def test_dumpsys_input_gives_the_pads_descriptor_layout_file_and_classes():
    pad_classes = frozenset({"KEYBOARD", "GAMEPAD", "JOYSTICK"})
    assert parse_dumpsys_input(NOVA_DUMPSYS, "event5") == DumpsysPad("ee6d26f8ce1cc60310155713f3660225d7d89557", "/vendor/usr/keylayout/Vendor_2022_Product_3002.kl", pad_classes)
    assert parse_dumpsys_input(NOVA_DUMPSYS, "event0") == DumpsysPad("485d69228e24f5e46da1598745890b214130dbc4", None, frozenset({"KEYBOARD"}))
    assert parse_dumpsys_input(NOVA_DUMPSYS, "event9") is None
    # before Android 12 the classes are hex flags: one token, never a class name
    assert parse_dumpsys_input(NOVA_DUMPSYS.replace("KEYBOARD | GAMEPAD | JOYSTICK", "0x00000161"), "event5").classes == frozenset({"0x00000161"})


def test_a_key_layout_maps_scancodes_and_axes():
    assert parse_key_layout(KL) == KeyLayout({304: "BUTTON_A", 305: "BUTTON_B"}, {2: "Z", 9: "GAS", 16: "HAT_Y"}, splits={16: (128, "GAS")})
    assert parse_key_layout("key 158 BACK WAKE\naxis 0x05 invert RZ\n") == KeyLayout({158: "BACK"}, {5: "RZ"}, inverted=frozenset({5}))


def test_getevent_ranges_take_every_abs_line_with_its_resting_value():
    assert parse_abs_ranges(RANGES) == {0: AbsRange(0, 128, 0, 255), 9: AbsRange(9, 0, 0, 255), 17: AbsRange(17, 0, -1, 1)}


def test_getevent_events_are_keys_and_axes_with_signed_values():
    assert parse_getevent(PRESS_304) == [Event("key", 304, 1), Event("key", 304, 0)]
    prefixed = "add device 1: /dev/input/event5\n  name:     \"Xbox Wireless Controller\"\n/dev/input/event5: 0003 0011 ffffffff\n/dev/input/event5: 0000 0000 00000000\n"
    assert parse_getevent(prefixed) == [Event("abs", 17, -1)]


def test_a_key_press_becomes_its_keycode():
    assert signal_from(parse_getevent(PRESS_304), parse_key_layout(KL), {}) == (Signal(key=96), [])


def test_a_trigger_pull_becomes_an_axis_with_its_sign():
    assert signal_from(parse_getevent(PULL_9), parse_key_layout(KL), parse_abs_ranges(RANGES)) == (Signal(axis=22, sign="+"), [])


def test_a_stick_counts_once_it_is_a_third_of_its_range_from_rest():
    # 0xa0 is 32 above the stick's rest of 128, inside a third of 0..255, so the push to 0 decides the sign
    push_left = "0003 0000 000000a0\n0000 0000 00000000\n0003 0000 00000000\n0000 0000 00000000\n"
    assert signal_from(parse_getevent(push_left), parse_key_layout(GENERIC_KL), parse_abs_ranges(RANGES)) == (Signal(axis=0, sign="-"), [])


def test_an_inverted_axis_pushed_to_its_minimum_is_plus():
    layout = parse_key_layout("axis 0x01 invert Y\n")
    ranges = {1: AbsRange(1, 128, 0, 255)}
    assert signal_from([Event("abs", 1, 0)], layout, ranges) == (Signal(axis=1, sign="+"), [])
    assert signal_from([Event("abs", 1, 255)], layout, ranges) == (Signal(axis=1, sign="-"), [])


def test_a_split_axis_is_its_low_name_below_the_split_and_its_high_name_above_both_plus():
    ranges = {16: AbsRange(16, 128, 0, 255)}
    assert signal_from([Event("abs", 16, 0)], parse_key_layout(KL), ranges) == (Signal(axis=16, sign="+"), [])
    assert signal_from([Event("abs", 16, 255)], parse_key_layout(KL), ranges) == (Signal(axis=22, sign="+"), [])
    # at the split value both halves read 0, whatever the rest value
    assert signal_from([Event("abs", 16, 128)], parse_key_layout(KL), {16: AbsRange(16, 0, 0, 255)}) == (None, [])


def test_a_hat_pushed_up_is_its_axis_below_rest():
    assert signal_from(parse_getevent(HAT_UP), parse_key_layout(GENERIC_KL), parse_abs_ranges(RANGES)) == (Signal(axis=16, sign="-"), [])


def test_a_press_that_sends_both_keeps_both():
    assert signal_from(parse_getevent(PRESS_313_WITH_GAS), parse_key_layout(GENERIC_KL), parse_abs_ranges(RANGES)) == (Signal(key=105, axis=22, sign="+"), [])


def test_an_unmapped_scancode_is_a_null_key_with_a_warning():
    assert signal_from(parse_getevent(PRESS_999), parse_key_layout(KL), {}) == (None, ["scancode 999 has no line in the key layout"])


def test_a_layout_name_outside_the_tables_is_null_with_a_warning():
    layout = parse_key_layout(GENERIC_KL + "axis 0x28 GENERIC_1\n")
    assert signal_from(parse_getevent(PRESS_113), layout, {}) == (None, ["scancode 113 is VOLUME_MUTE in the key layout, which isn't in KEYCODES"])
    assert signal_from([Event("abs", 40, 1)], layout, {40: AbsRange(40, 0, 0, 1)}) == (None, ["abs code 40 is GENERIC_1 in the key layout, which isn't in AXES"])


def test_an_abs_code_with_no_axis_line_is_a_null_axis_with_a_warning():
    assert signal_from(parse_getevent(HAT_UP), parse_key_layout(KL), parse_abs_ranges(RANGES)) == (None, ["abs code 17 has no axis line in the key layout"])
    assert signal_from(parse_getevent(PRESS_304) + parse_getevent(HAT_UP), parse_key_layout(KL), parse_abs_ranges(RANGES)) == (Signal(key=96), ["abs code 17 has no axis line in the key layout"])


def test_an_abs_code_with_no_range_takes_its_sign_from_zero_with_a_warning():
    assert signal_from(parse_getevent(HAT_UP), parse_key_layout(GENERIC_KL), {}) == (Signal(axis=16, sign="-"), ["abs code 17 has no range from getevent -p"])
    assert signal_from(parse_getevent(PULL_9), parse_key_layout(KL), {}) == (Signal(axis=22, sign="+"), ["abs code 9 has no range from getevent -p"])


def test_no_events_is_no_signal():
    assert signal_from(parse_getevent("0000 0000 00000000\n"), parse_key_layout(KL), {}) == (None, [])


def test_settings_list_reads_each_name_and_value():
    assert parse_settings_list("flip_button_layout=1\nscreen_off_timeout=\nlocale=a=b\n") == {"flip_button_layout": "1", "screen_off_timeout": "", "locale": "a=b"}


def test_the_switch_is_the_one_key_that_changed():
    assert settings_change({"system": {"flip_button_layout": "1", "x": "1"}, "secure": {}, "global": {}}, {"system": {"flip_button_layout": "0", "x": "1"}, "secure": {}, "global": {}}) == [("system", "flip_button_layout", "1", "0")]


def test_changes_come_in_table_order_and_a_key_on_one_side_is_none_on_the_other():
    before = {"global": {"adb_enabled": "1"}, "secure": {"b": "1", "a": "1"}, "system": {}}
    after = {"global": {"adb_enabled": "0"}, "secure": {"a": "2"}, "system": {"flip_button_layout": "0"}}
    assert settings_change(before, after) == [
        ("system", "flip_button_layout", None, "0"),
        ("secure", "a", "1", "2"),
        ("secure", "b", "1", None),
        ("global", "adb_enabled", "1", "0"),
    ]


# --- the session -----------------------------------------------------------------------------------------

SET = "set the controller style to xbox, then press Enter; or n if this model has one arrangement"  # the fixtures start in retro
PROFILES = [{"name": "thor", "match": {"model": "AYN Thor"}}, {"name": "rp-nova", "match": {"model": "Retroid Pocket Nova"}}]
NOVA_PROPS = {"ro.product.model": "Retroid Pocket Nova", "ro.build.fingerprint": "Retroid/nova/nova:13/TKQ1/2026091:user/release-keys", "ro.build.version.release": "13"}

NOTHING_TO_COPY = "^--slots needs the other slots from today's session or the stored facts, and neither has them for Retroid Pocket Nova$"

RETRO_DEVICES = NOVA_DEVICES.replace("Xbox Wireless Controller", "Retroid Pocket Controller").replace("Product=3002", "Product=3001").replace("event5", "event6")
GPIO_ONLY = NOVA_DEVICES[NOVA_DEVICES.index("I: Bus=0019") :]
HELPER_NODE = """\
I: Bus=0003 Vendor=1d79 Product=0201 Version=0100
N: Name="Retroid Gamepad Helper"
H: Handlers=event7 js1
B: EV=1b

"""
UINPUT_NODE = """\
I: Bus=0000 Vendor=0000 Product=0000 Version=0000
N: Name="uinput-goodix"
H: Handlers=event3
B: EV=3

"""
RETRO_DUMPSYS = (
    NOVA_DUMPSYS.replace("Xbox Wireless Controller", "Retroid Pocket Controller")
    .replace("/dev/input/event5", "/dev/input/event6")
    .replace("ee6d26f8ce1cc60310155713f3660225d7d89557", "dc75afea6a3b2f2a3a5a8b4c0c2e1f3d4e5f6a7b")
    .replace("product=0x3002", "product=0x3001")
    .replace("Product_3002", "Product_3001")
)
NOVA_XBOX_KL = """\
key 304   BUTTON_A
key 305   BUTTON_B
key 307   BUTTON_X
key 308   BUTTON_Y
key 310   BUTTON_L1
key 311   BUTTON_R1
key 312   BUTTON_L2
key 313   BUTTON_R2
key 314   BUTTON_SELECT
key 315   BUTTON_START
key 317   BUTTON_THUMBL
key 318   BUTTON_THUMBR
axis 0x00 X
axis 0x01 Y
axis 0x02 Z
axis 0x05 RZ
axis 0x09 GAS
axis 0x0a BRAKE
axis 0x10 HAT_X
axis 0x11 HAT_Y
"""
_FACES = {"BUTTON_A": "BUTTON_B", "BUTTON_B": "BUTTON_A", "BUTTON_X": "BUTTON_Y", "BUTTON_Y": "BUTTON_X"}
NOVA_RETRO_KL = re.sub(r"BUTTON_[ABXY]\b", lambda m: _FACES[m.group()], NOVA_XBOX_KL)  # the retro pad swaps A/B and X/Y
LAYOUTS = {"Vendor_2022_Product_3002.kl": NOVA_XBOX_KL, "Vendor_2022_Product_3001.kl": NOVA_RETRO_KL}
NOVA_RANGES = """\
add device 1: /dev/input/event5
  name:     "Xbox Wireless Controller"
  events:
    KEY (0001): 0130  0131  0133  0134  0136  0137  013a  013b  013d  013e
    ABS (0003): 0000  : value 128, min 0, max 255, fuzz 0, flat 15, resolution 0
                0001  : value 128, min 0, max 255, fuzz 0, flat 15, resolution 0
                0002  : value 128, min 0, max 255, fuzz 0, flat 15, resolution 0
                0005  : value 128, min 0, max 255, fuzz 0, flat 15, resolution 0
                0009  : value 0, min 0, max 255, fuzz 0, flat 0, resolution 0
                000a  : value 0, min 0, max 255, fuzz 0, flat 0, resolution 0
                0010  : value 0, min -1, max 1, fuzz 0, flat 0, resolution 0
                0011  : value 0, min -1, max 1, fuzz 0, flat 0, resolution 0
"""


def press(scancode):
    """A key pressed and let go, as numeric getevent prints it."""
    return f"0001 {scancode:04x} 00000001\n0000 0000 00000000\n0001 {scancode:04x} 00000000\n0000 0000 00000000\n"


def push(code, value, rest=0):
    """An axis pushed to `value` and let go back to `rest`."""
    return f"0003 {code:04x} {value & 0xFFFFFFFF:08x}\n0000 0000 00000000\n0003 {code:04x} {rest:08x}\n0000 0000 00000000\n"


NOVA_PRESSES = {  # what each slot sends on the Nova, the same scancodes in either arrangement
    "north": press(308), "south": press(304), "east": press(305), "west": press(307),
    "l1": press(310), "r1": press(311), "l2": push(0x0A, 255), "r2": push(0x09, 255), "l3": press(317), "r3": press(318),
    "up": push(0x11, -1), "down": push(0x11, 1), "left": push(0x10, -1), "right": push(0x10, 1),
    "select": press(314), "start": press(315),
    "left_stick_up": push(0x01, 0, 128), "left_stick_down": push(0x01, 255, 128),
    "left_stick_left": push(0x00, 0, 128), "left_stick_right": push(0x00, 255, 128),
    "right_stick_up": push(0x05, 0, 128), "right_stick_down": push(0x05, 255, 128),
    "right_stick_left": push(0x02, 0, 128), "right_stick_right": push(0x02, 255, 128),
}
XBOX_CAPTURES = [NOVA_PRESSES[slot] for slot in SLOTS]
RETRO_CAPTURES = ["" if slot == "l3" else NOVA_PRESSES[slot] for slot in SLOTS]  # l3 sends nothing this time


class Nova:
    """A scripted Retroid Pocket Nova. Its switch is system flip_button_layout, 1 xbox and 0 retro. The pad follows
    the switch: after each change its old node is listed for two more reads of /proc/bus/input/devices and is gone
    for one, as a pad that re-enumerates is, and dumpsys input still prints the old pad for `dumpsys_lag` reads.
    `follows` names the changes the pad follows, the hand flip's and the probe's put. `also` holds the other keys
    the hand flip sets. `js=False` lists no `jsN` handler; `classes=False` prints dumpsys input's classes as hex
    flags, as Android did before 12. A capture that is an exception is raised, as adb dropping would."""

    def __init__(self, captures, *, start="0", also=None, extra_node="", dumpsys=None, model="Retroid Pocket Nova", js=True, classes=True, dumpsys_lag=0, follows=("flip", "put"), display=NOVA_DISPLAY):
        self.tables = {
            "system": {"flip_button_layout": start, "screen_brightness": "102"},
            "secure": {"android_id": "5f1c"},
            "global": {"adb_enabled": "1", "boot_count": "7"},
        }
        self.pad = start  # the switch value the pad is in
        self.also = also or {}
        self.captures = list(captures)
        self.extra = extra_node
        self.js, self.classes, self.fixed_dumpsys, self.dumpsys_lag, self.follows = js, classes, dumpsys, dumpsys_lag, follows
        self.stale: list[str] = []
        self.stale_dumpsys: list[str] = []
        self.dev = FakeDevice(props=device_props(**{**NOVA_PROPS, "ro.product.model": model}))
        self.dev.on("cat /proc/bus/input/devices", lambda c: self.stale.pop(0) if self.stale else self._listed())
        self.dev.on("dumpsys display", lambda c: display)
        self.dev.on("dumpsys input", lambda c: self.stale_dumpsys.pop(0) if self.stale_dumpsys else self._dumpsys())
        self.dev.on("cat /vendor/usr/keylayout/", lambda c: LAYOUTS[c.rsplit("/", 1)[1]])
        self.dev.on("settings list", lambda c: "".join(f"{k}={v}\n" for k, v in self.tables[c.split()[-1]].items()))
        self.dev.on("settings put", self._put)
        self.dev.on("getevent -p", lambda c: NOVA_RANGES)
        self.dev.on("getevent /dev/input/", self._capture)
        self.dev.on("pkill -x getevent", lambda c: "")
        self.dev.on("cmd notification", lambda c: "")

    def _xbox(self):
        return self.pad == "1"

    def _listed(self):
        text = self.extra + (NOVA_DEVICES if self._xbox() else RETRO_DEVICES)
        return text if self.js else re.sub(r" js\d+", "", text)

    def _dumpsys(self):
        text = self.fixed_dumpsys or (NOVA_DUMPSYS if self._xbox() else RETRO_DUMPSYS)
        return text if self.classes else re.sub(r"Classes: .*", "Classes: 0x00000161", text)

    def _capture(self, command):
        capture = self.captures.pop(0)
        if isinstance(capture, BaseException):
            raise capture
        return capture

    def _switch(self, value, change):
        old, old_dumpsys = self._listed(), self._dumpsys()
        self.tables["system"]["flip_button_layout"] = value
        if change in self.follows:
            self.pad = value
        if self._listed() != old and not self.stale:  # a second change before any read: the first's stale reads stand
            self.stale = [old, old, self.extra + GPIO_ONLY]
            self.stale_dumpsys = [old_dumpsys] * self.dumpsys_lag

    def _put(self, command):
        _settings, _put, table, key, value = command.split()
        assert (table, key) == ("system", "flip_button_layout"), "the probe puts only the switch"
        self._switch(value, "put")
        return ""

    def flip(self, prompt=""):
        """The user's hand flip, then Enter."""
        self._switch("0" if self.tables["system"].get("flip_button_layout", self.pad) == "1" else "1", "flip")
        for (table, key), value in self.also.items():
            self.tables[table][key] = value
        return ""


class Ask:
    """Answers each prompt by the longest prefix it starts with: an answer, or a function of the prompt."""

    def __init__(self, answers):
        self.answers = answers
        self.prompts: list[str] = []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        prefix = max((p for p in self.answers if prompt.startswith(p)), key=len, default=None)
        assert prefix is not None, f"unexpected prompt {prompt!r}"
        answer = self.answers[prefix]
        return answer(prompt) if callable(answer) else answer


def answers(nova, more=None):
    return Ask({"set the controller style": nova.flip, "which arrangement": "retro", "press": "", "nothing?": "y", "where is A": "east", **(more or {})})


def known(facts):
    """A probe of a part's `known_for`: the stored facts, whatever the model."""
    return lambda profile, model: Known(facts)


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(models, "sleep", lambda seconds: None)


def test_a_probe_session_records_both_arrangements_and_restores_the_switch():
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES)
    ask = answers(nova)
    out = io.StringIO()
    session = probe(nova.dev, ask, out, PROFILES, "2026-10-19")
    c = session.facts.controller
    assert c.profile == "rp-nova" and c.labels == "nintendo"
    assert c.probed == Probed("Retroid Pocket Nova", NOVA_PROPS["ro.build.fingerprint"], 13, "2026-10-19")
    assert c.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
    assert c.arrangements["xbox"].pad == Pad("Xbox Wireless Controller", "2022", "3002", "ee6d26f8ce1cc60310155713f3660225d7d89557")
    assert c.arrangements["retro"].pad == Pad("Retroid Pocket Controller", "2022", "3001", "dc75afea6a3b2f2a3a5a8b4c0c2e1f3d4e5f6a7b")
    assert c.arrangements["xbox"].slots["south"] == Signal(key=96) and c.arrangements["retro"].slots["south"] == Signal(key=97)
    assert c.arrangements["xbox"].slots["left_stick_up"] == Signal(axis=1, sign="-")
    assert (c.arrangements["xbox"].slots["r2"], c.arrangements["xbox"].slots["up"]) == (Signal(axis=22, sign="+"), Signal(axis=16, sign="-"))
    assert c.arrangements["retro"].slots["l3"] is None  # the empty capture, answered "nothing? y"
    assert [cmd for cmd in nova.dev.commands if cmd.startswith("settings put")] == ["settings put system flip_button_layout 0", "settings put system flip_button_layout 1"]
    assert nova.dev.commands[-2:] == ["settings put system flip_button_layout 1", "cmd notification cancel reap-probe"]
    # each capture is a stream on the node the pad came back as, closed once the press is complete
    streamed = [record[0] for record in nova.dev.streams]
    assert streamed.count("getevent /dev/input/event5 2>&1") == 24 and streamed.count("getevent /dev/input/event6 2>&1") == 24 and len(streamed) == 48
    assert all(record[2] - record[1] <= 1 for record in nova.dev.streams)  # each stream closes at the release, before its SYN line
    assert nova.dev.commands.count("pkill -x getevent") == 48 and nova.dev.commands.count("cmd notification cancel reap-probe") == 1
    assert session.facts.screen == ScreenFacts(c.probed, (Screen("Built-in Screen", (1280, 960), (960, 1280), (60, 120)),))
    assert session.raw["02-dumpsys-display.txt"] == NOVA_DISPLAY and nova.dev.commands[1] == "dumpsys display"  # before any press
    assert "03-input-devices.txt" in session.raw and "Vendor_2022_Product_3002.kl" in session.raw
    assert {"01-getprop.txt", "Vendor_2022_Product_3001.kl", "11-xbox-input-devices.txt", "14-xbox-north.txt"} <= set(session.raw)
    assert len([name for name in session.raw if re.fullmatch(r"\d\d-(xbox|retro)-(" + "|".join(SLOTS) + r")\.txt", name)]) == 48
    assert ask.prompts.count("nothing? [y/n]") == 1 and session.warnings == []
    # each prompt names the control, in the terminal and on the handset, and each capture's result is echoed as it's taken
    named = ("north (top face button)", "south (bottom)", "east (right)", "west (left)", "l1", "d-pad up", "d-pad right", "left stick up", "right stick right")
    assert {f"press {control}" for control in named} <= set(out.getvalue().splitlines())
    assert "cmd notification post -S bigtext -t 'reap probe' reap-probe 'press north (top face button)'" in nova.dev.commands
    assert not any(p.startswith("press") for p in ask.prompts)
    assert "xbox: Xbox Wireless Controller (2022:3002)\npress north (top face button)\n  north: {key: 100}\npress south (bottom)\n  south: {key: 96}\npress east (right)\n  east: {key: 97}\n" in out.getvalue()
    assert "  r2: {axis: 22, sign: +}\npress l3\n  l3: {key: 106}\n" in out.getvalue() and "  l3: null\n" in out.getvalue()


def test_a_flip_that_changed_nothing_is_asked_again():
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES)
    ask = answers(nova, {"set the controller style": "", "nothing changed; set": nova.flip})
    session = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19")
    assert [p for p in ask.prompts if "set the controller style" in p] == [SET, "nothing changed; " + SET]
    assert session.facts.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})


def test_a_model_with_one_arrangement_has_no_switch():
    nova = Nova(XBOX_CAPTURES, start="1")
    ask = answers(nova, {"set the controller style": "n"})
    c = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19").facts.controller
    assert c.switch is None and list(c.arrangements) == ["xbox"]
    assert c.arrangements["xbox"].pad.name == "Xbox Wireless Controller" and c.arrangements["xbox"].slots["south"] == Signal(key=96)
    assert [p for p in ask.prompts if p.startswith("which arrangement") or p.startswith("set the controller style")] == [
        "which arrangement is the controller style in now? [xbox/retro]", "set the controller style to xbox, then press Enter; or n if this model has one arrangement"]
    assert not any(cmd.startswith("settings put") for cmd in nova.dev.commands)


def test_a_flip_that_changed_two_keys_asks_which():
    also = {("global", "boot_count"): "8", ("secure", "flip_hint_shown"): "1"}  # the last is new: not a candidate
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, also=also)
    out = io.StringIO()
    ask = answers(nova, {"which key is the switch? [1-2]": "1"})
    session = probe(nova.dev, ask, out, PROFILES, "2026-10-19")
    assert "which key is the switch? [1-2]" in ask.prompts
    assert "  1. system flip_button_layout: 0 -> 1\n  2. global boot_count: 7 -> 8\n" in out.getvalue()
    assert session.facts.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
    assert session.warnings == ["secure flip_hint_shown is set only after the change, so it can't be the switch"]


def test_several_input_nodes_are_chosen_by_asking():
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, extra_node=HELPER_NODE)
    out = io.StringIO()
    ask = answers(nova, {"which input node is the pad? [1-2]": "2"})
    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").facts.controller
    assert ask.prompts.count("which input node is the pad? [1-2]") == 3  # the first read, and after each change
    assert "  1. Retroid Gamepad Helper (1d79:0201)\n  2. Retroid Pocket Controller (2022:3001)\n" in out.getvalue()
    assert (c.arrangements["xbox"].pad.name, c.arrangements["retro"].pad.name) == ("Xbox Wireless Controller", "Retroid Pocket Controller")


def test_an_empty_capture_says_so_and_answered_n_is_captured_again():
    header = 'add device 1: /dev/input/event5\n  name:     "Xbox Wireless Controller"\n'  # getevent's own, not worth showing
    nova = Nova([header, *XBOX_CAPTURES], start="1")
    out = io.StringIO()
    ask = answers(nova, {"set the controller style": "n", "nothing?": "n"})
    session = probe(nova.dev, ask, out, PROFILES, "2026-10-19")
    assert session.facts.controller.arrangements["xbox"].slots["north"] == Signal(key=100)
    assert out.getvalue().count("press north (top face button)\n") == 2 and ask.prompts.count("nothing? [y/n]") == 1
    assert [name for name in session.raw if name.endswith("-xbox-north.txt")] == ["09-xbox-north.txt", "10-xbox-north.txt"]
    assert "saw nothing\npress north (top face button)\n  north: {key: 100}\n" in out.getvalue() and "the capture printed" not in out.getvalue()


def test_a_capture_that_printed_something_else_shows_it():
    # `2>&1` brings the shell's and getevent's errors into the capture, since `|| true` hides their exit status
    failed = "/system/bin/sh: timeout: inaccessible or not found\n"
    denied = 'add device 1: /dev/input/event5\ncould not open /dev/input/event5, Permission denied\n'
    nova = Nova([failed, denied, *XBOX_CAPTURES], start="1")
    out = io.StringIO()
    probe(nova.dev, answers(nova, {"set the controller style": "n", "nothing?": "n"}), out, PROFILES, "2026-10-19")
    assert "saw nothing\nthe capture printed:\n  /system/bin/sh: timeout: inaccessible or not found\n" in out.getvalue()
    assert "saw nothing\nthe capture printed:\n  could not open /dev/input/event5, Permission denied\n" in out.getvalue()


def test_a_capture_with_events_but_no_signal_asks_and_says_what_it_saw():
    released = "0001 0134 00000000\n0000 0000 00000000\n"  # 308 let go: the press began before the capture
    jitter = "0003 0000 000000a0\n0000 0000 00000000\n"  # the left stick 32 from its rest of 128, under a third
    nova = Nova([released, NOVA_PRESSES["north"], jitter, NOVA_PRESSES["south"], *XBOX_CAPTURES[2:]], start="1")
    out = io.StringIO()
    ask = answers(nova, {"set the controller style": "n", "nothing?": "n"})
    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").facts.controller
    assert (c.arrangements["xbox"].slots["north"], c.arrangements["xbox"].slots["south"]) == (Signal(key=100), Signal(key=96))
    assert ask.prompts.count("nothing? [y/n]") == 2
    assert "saw scancode 308 without a press\n" in out.getvalue() and "saw small moves on abs code 0\n" in out.getvalue()


def test_with_no_js_handler_the_pad_is_the_node_dumpsys_input_calls_a_gamepad():
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, js=False, extra_node=HELPER_NODE)  # the helper has no dumpsys block
    ask = answers(nova)
    c = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-19").facts.controller
    assert not any(p.startswith("which input node") for p in ask.prompts)
    assert (c.arrangements["xbox"].pad.name, c.arrangements["retro"].pad.name) == ("Xbox Wireless Controller", "Retroid Pocket Controller")


def test_with_neither_rule_every_node_with_a_vendor_is_listed_and_the_answer_taken():
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, js=False, classes=False, extra_node=UINPUT_NODE)
    out = io.StringIO()
    ask = answers(nova, {"which input node is the pad? [1-2]": "1"})
    c = probe(nova.dev, ask, out, PROFILES, "2026-10-19").facts.controller
    assert ask.prompts.count("which input node is the pad? [1-2]") == 3
    heading = "no node has a jsN handler or a GAMEPAD or JOYSTICK class in dumpsys input; the nodes with a vendor:\n"
    assert heading + "  1. Xbox Wireless Controller (2022:3002)\n  2. gpio-keys (0001:0001)\n" in out.getvalue()
    assert heading + "  1. Retroid Pocket Controller (2022:3001)\n  2. gpio-keys (0001:0001)\n" in out.getvalue()
    assert "uinput-goodix" not in out.getvalue()
    assert (c.arrangements["xbox"].pad.name, c.arrangements["retro"].pad.name) == ("Xbox Wireless Controller", "Retroid Pocket Controller")


def test_no_node_with_a_vendor_is_refused():
    dev = FakeDevice(props=device_props(**NOVA_PROPS))
    dev.on("cat /proc/bus/input/devices", lambda c: UINPUT_NODE)
    dev.on("dumpsys display", lambda c: NOVA_DISPLAY)
    dev.on("dumpsys input", lambda c: NOVA_DUMPSYS)
    with pytest.raises(Refused, match=r"^no input node in /proc/bus/input/devices has a vendor$") as refused:
        probe(dev, Ask({}), io.StringIO(), PROFILES, "2026-10-19")
    assert set(refused.value.raw) == {"01-getprop.txt", "02-dumpsys-display.txt", "03-input-devices.txt", "04-dumpsys-input.txt"}


def test_after_a_change_the_pad_read_waits_for_dumpsys_input_to_catch_up():
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, dumpsys_lag=2)
    session = probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19")
    assert session.facts.controller.arrangements["retro"].pad.descriptor == "dc75afea6a3b2f2a3a5a8b4c0c2e1f3d4e5f6a7b"
    assert nova.dev.commands.count("dumpsys input") == 1 + 3 + 3  # the first read, then each change's two lagging reads and one more
    kept = [name for name in session.raw if name.endswith("dumpsys-input.txt")]  # of the reads it waited through, the last
    assert kept == ["04-dumpsys-input.txt", "12-xbox-dumpsys-input.txt", "39-retro-dumpsys-input.txt"]
    assert "Path: /dev/input/event5" in session.raw[kept[1]] and "Path: /dev/input/event6" in session.raw[kept[2]]


def test_a_dumpsys_block_still_missing_after_10_s_is_refused(monkeypatch):
    slept = []
    monkeypatch.setattr(models, "sleep", slept.append)
    nova = Nova([], start="1", dumpsys=NOVA_DUMPSYS)  # the flip moves the pad to event6, which this text never lists
    with pytest.raises(Refused, match=r"^dumpsys input has no block for /dev/input/event6$"):
        probe(nova.dev, answers(nova, {"which arrangement": "retro"}), io.StringIO(), PROFILES, "2026-10-19")
    assert len(slept) == models.POLLS - 1  # the node's return and the block's share the 10 s


def test_a_put_that_doesnt_move_the_pad_after_the_flip_did_is_warned():
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, follows=("flip",))
    out = io.StringIO()
    session = probe(nova.dev, answers(nova), out, PROFILES, "2026-10-19")
    warning = "settings put system flip_button_layout 0 didn't change the pad; retro may be a copy of xbox"
    assert session.warnings == [warning]
    assert f"warning: {warning}\nretro: Xbox Wireless Controller (2022:3002)\n" in out.getvalue()  # before its presses
    assert session.facts.controller.arrangements["retro"].pad == session.facts.controller.arrangements["xbox"].pad
    # a pad that moves with neither isn't a put that failed: there's nothing to tell apart
    nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, follows=())
    assert probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19").warnings == []


def test_a_restore_that_fails_says_so_and_keeps_the_first_error():
    dropped = DeviceError("FAKE1: `getevent /dev/input/event6 2>&1` failed: error: device offline")
    nova = Nova([*XBOX_CAPTURES, dropped])

    def offline(command):
        raise DeviceError(f"FAKE1: `{command}` failed: error: device offline")

    nova.dev.on("settings put system flip_button_layout 1", offline)  # the restore
    out = io.StringIO()
    with pytest.raises(DeviceError) as raised:
        probe(nova.dev, answers(nova), out, PROFILES, "2026-10-19")
    assert raised.value is dropped
    restore = "the switch wasn't put back to xbox: FAKE1: `settings put system flip_button_layout 1` failed: error: device offline"
    assert f"{restore}\n" in out.getvalue() and raised.value.__notes__ == [restore]


def test_a_pad_dumpsys_input_has_no_block_for_is_refused_with_what_was_read():
    nova = Nova([], dumpsys=NOVA_DUMPSYS)  # the device is in retro, on event6; this text lists event5 only
    with pytest.raises(Refused, match=r"^dumpsys input has no block for /dev/input/event6$") as refused:
        probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19")
    assert refused.value.folder == "rp-nova-2026-10-19"
    assert set(refused.value.raw) == {"01-getprop.txt", "02-dumpsys-display.txt", "03-input-devices.txt", "04-dumpsys-input.txt"}


def test_a_refusal_with_no_session_name_writes_nothing(tmp_path):
    (tmp_path / "rp-nova-2026-10-19").mkdir()
    with pytest.raises(ValueError, match="no session name"):
        write_refused(tmp_path, Refused("no input node in /proc/bus/input/devices has a vendor", "", {"02-input-devices.txt": ""}))
    with pytest.raises(ValueError, match="no session name"):
        write_aborted(tmp_path, Aborted("", {"02-input-devices.txt": ""}))
    assert [p.name for p in tmp_path.iterdir()] == ["rp-nova-2026-10-19"]


def test_a_stopped_probe_keeps_what_it_read_and_the_next_stop_replaces_it(tmp_path):
    # Ctrl-C while the 26th capture (retro north, the second arrangement's first) is being read
    nova = Nova(XBOX_CAPTURES + [KeyboardInterrupt()] + RETRO_CAPTURES[1:])
    with pytest.raises(Aborted) as stopped:
        probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19")
    assert stopped.value.folder == "rp-nova-2026-10-19" and isinstance(stopped.value.__cause__, KeyboardInterrupt)
    assert {"14-xbox-north.txt", "39-retro-dumpsys-input.txt"} <= set(stopped.value.raw) and not any(name.endswith("retro-north.txt") for name in stopped.value.raw)
    assert nova.dev.commands[-2:] == ["settings put system flip_button_layout 1", "cmd notification cancel reap-probe"]  # restored before it passed through
    folder = write_aborted(tmp_path, stopped.value)
    assert folder == tmp_path / "rp-nova-2026-10-19-aborted" and sorted(p.name for p in folder.iterdir()) == ["raw"]
    assert len(list((folder / "raw").iterdir())) == len(stopped.value.raw)
    nova = Nova([XBOX_CAPTURES[0], KeyboardInterrupt()])  # a second stop, at the second capture
    with pytest.raises(Aborted) as stopped:
        probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-19")
    write_aborted(tmp_path, stopped.value)
    assert sorted(p.name for p in (folder / "raw").iterdir()) == sorted(stopped.value.raw)  # replaced whole
    assert latest_session(tmp_path, "rp-nova") is None


def test_an_unknown_model_is_named_by_its_slug_with_a_warning():
    nova = Nova(XBOX_CAPTURES, start="1", model="Retroid Pocket 9")
    session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-19")
    assert session.facts.controller.profile == "retroid-pocket-9"
    assert session.warnings == ["no built-in profile matches Retroid Pocket 9; nothing to accept into"]


def test_an_unmapped_scancode_is_warned_with_the_layout_file():
    nova = Nova([press(999), *XBOX_CAPTURES[1:]], start="1")
    session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-19")
    assert session.facts.controller.arrangements["xbox"].slots["north"] is None
    assert session.warnings == ["xbox north: /vendor/usr/keylayout/Vendor_2022_Product_3002.kl: scancode 999 has no line in the key layout"]


def test_write_and_latest_session(tmp_path):
    nova = model_from(NOVA)
    on = {date: replace(nova, controller=replace(nova.controller, probed=replace(nova.controller.probed, date=date))) for date in ("2026-10-18", "2026-10-19")}
    write_session(tmp_path, Session("rp-nova-2026-10-18", on["2026-10-18"], {"01-getprop.txt": "a\n"}, []))
    write_session(tmp_path, Session("rp-nova-2026-10-19", on["2026-10-19"], {"01-getprop.txt": "b\n", "02-stale.txt": "x\n"}, ["stale"]))
    (tmp_path / "rp-nova-extra-2026-10-20").mkdir()  # another profile whose name starts with this one's
    warnings = ["xbox north: Generic.kl: scancode 999 has no line in the key layout", "secure a is set only after the flip, so it can't be the switch"]
    folder = write_session(tmp_path, Session("rp-nova-2026-10-19", on["2026-10-19"], {"01-getprop.txt": "c\n", "Vendor_2022_Product_3002.kl": "key 304 BUTTON_A\n"}, warnings))
    assert folder == tmp_path / "rp-nova-2026-10-19" == latest_session(tmp_path, "rp-nova")
    assert sorted(p.name for p in folder.iterdir()) == ["facts.json", "raw", "warnings.txt"]
    assert (folder / "warnings.txt").read_text(encoding="utf-8") == "".join(f"{w}\n" for w in warnings)
    assert (tmp_path / "rp-nova-2026-10-18" / "warnings.txt").read_text(encoding="utf-8") == ""  # there even when empty
    assert sorted(p.name for p in (folder / "raw").iterdir()) == ["01-getprop.txt", "Vendor_2022_Product_3002.kl"]  # the re-probe cleared the stale file
    assert (folder / "raw" / "01-getprop.txt").read_text(encoding="utf-8") == "c\n"
    assert load_model(folder, "facts") == on["2026-10-19"]
    assert (tmp_path / "rp-nova-2026-10-18" / "raw" / "01-getprop.txt").read_text(encoding="utf-8") == "a\n"
    assert latest_session(tmp_path, "thor") is None and latest_session(tmp_path / "nothing", "rp-nova") is None


def test_a_stop_while_a_part_is_written_leaves_that_days_session_as_it_was(tmp_path, monkeypatch):
    whole = model_from(NOVA)
    folder = write_session(tmp_path, Session("rp-nova-2026-12-24", whole, {"01-getprop.txt": "a\n"}, []))
    part = Session("rp-nova-2026-12-24", replace(whole, screen=None), {"02-getprop.txt": "b\n"}, [], continues=True)

    def stopped(*args):
        raise KeyboardInterrupt

    with monkeypatch.context() as patched:
        patched.setattr(models.os, "replace", stopped)
        with pytest.raises(KeyboardInterrupt):
            write_session(tmp_path, part)
    assert load_model(folder, "facts") == whole and (folder / "raw" / "01-getprop.txt").exists()
    assert write_session(tmp_path, part) == folder and load_model(folder, "facts") == part.facts
    assert sorted(path.name for path in folder.iterdir()) == ["facts.json", "raw", "warnings.txt"]


def test_compare_model_names_each_changed_slot():
    stored = model_from(NOVA)
    pads = stored.controller
    xbox, retro = pads.arrangements["xbox"], pads.arrangements["retro"]

    def compared(controller):
        return compare_model(replace(stored, controller=controller), stored)

    assert compared(replace(
        pads,
        probed=replace(pads.probed, date="2026-10-19", fingerprint="h"),  # neither is compared
        arrangements={
            "xbox": replace(xbox, slots={**xbox.slots, "south": None, "r2": Signal(key=105, axis=22, sign="+")}),
            "retro": replace(retro, pad=replace(retro.pad, product="3009"), slots={**retro.slots, "l3": Signal(key=106)}),
        },
    )) == [
        "Gone controller.arrangements.xbox.slots.south: {key: 96}",
        "Changed controller.arrangements.xbox.slots.r2: {axis: 22, sign: +} -> {key: 105, axis: 22, sign: +}",
        "Changed controller.arrangements.retro.pad.product: 3001 -> 3009",
        "New controller.arrangements.retro.slots.l3: {key: 106}",
    ]
    assert compared(replace(pads, switch=None, labels="xbox", arrangements={"xbox": xbox})) == [
        "Changed controller.labels: nintendo -> xbox",
        "Gone controller.switch: {table: system, key: flip_button_layout, values: {xbox: 1, retro: 0}}",
        "Gone controller.arrangements.retro",
    ]
    assert compared(pads) == []
    assert compared(None) == ["Gone controller: xbox, retro"]
    assert compare_model(stored, replace(stored, controller=None)) == ["New controller: xbox, retro"]
    assert compare_model(stored, None) == ["no stored facts for rp-nova; accept would store them"]


def test_compare_model_names_each_changed_screen():
    stored = model_from(NOVA)
    facts = stored.screen
    top, lower = facts.screens

    def compared(*screens, **probed):
        return compare_model(replace(stored, screen=ScreenFacts(replace(facts.probed, **probed), screens)), stored)

    assert compared(top, lower, date="2027-01-01", fingerprint="h") == []  # neither is compared
    assert compared(replace(top, held=(960, 1280), rates=(60,)), replace(lower, presentation=False), android=14) == [
        "Changed screen.probed.android: 13 -> 14",
        "Changed screen.screens.Built-in Screen.held: [1280, 960] -> [960, 1280]",
        "Changed screen.screens.Built-in Screen.rates: [60, 120] -> [60]",
        "Changed screen.screens.Screen-2.presentation: true -> false",
    ]
    assert compared(lower, top) == ["Changed screen.screens, in order: Built-in Screen, Screen-2 -> Screen-2, Built-in Screen"]
    top_text = "{held: [1280, 960], panel: [960, 1280], rates: [60, 120]}"
    lower_text = "{held: [1240, 1080], panel: [1080, 1240], rates: [59.94, 60], presentation: true}"
    assert compared(top) == [f"Gone screen.screens.Screen-2: {lower_text}"]
    assert compare_model(stored, replace(stored, screen=None)) == [
        f"New screen.screens.Built-in Screen: {top_text}", f"New screen.screens.Screen-2: {lower_text}"]
    assert compare_model(replace(stored, screen=None), replace(stored, screen=None)) == []


def test_choose_device_takes_the_one_connected_or_the_one_named():
    one, two = FakeDevice("A1"), FakeDevice("B2")
    assert choose_device(FakeAdb([one]), None) is one
    assert choose_device(FakeAdb([one, two]), "B2") is two
    with pytest.raises(DeviceError, match=r"^several devices are connected; pick one with -d: A1, B2$"):
        choose_device(FakeAdb([one, two]), None)
    with pytest.raises(DeviceError, match=r"^no connected device matches `C3`$"):
        choose_device(FakeAdb([one]), "C3")
    with pytest.raises(DeviceError, match=r"^no device connected$"):
        choose_device(FakeAdb([]), None)
    with pytest.raises(DeviceError, match=r"^A1 is unauthorized, so it can't be probed$"):
        choose_device(FakeAdb([one], states={"A1": "unauthorized"}), None)


def test_slots_press_only_the_named_slots_and_fill_the_rest_from_the_stored_facts():
    full = Nova(XBOX_CAPTURES + RETRO_CAPTURES)
    model = probe(full.dev, answers(full), io.StringIO(), PROFILES, "2026-10-19").facts
    stored = model.controller
    # the l2 and r2 presses, in the arrangement flipped to (xbox) and then the other; a trigger that sends a key too
    both = "0001 0139 00000001\n0003 0009 000000ff\n0000 0000 00000000\n0001 0139 00000000\n0003 0009 00000000\n0000 0000 00000000\n"
    nova = Nova([NOVA_PRESSES["l2"], both, NOVA_PRESSES["l2"], both])
    ask = answers(nova)
    out = io.StringIO()
    session = probe(nova.dev, ask, out, PROFILES, "2026-10-20", ("l2", "r2"), known(model))
    c = session.facts.controller
    assert [line for line in out.getvalue().splitlines() if line.startswith("press")] == ["press l2", "press r2"] * 2
    assert "where is A printed? [east/south]" not in ask.prompts and c.labels == stored.labels
    # the stored facts tell the arrangement from the pad and hold the switch: nothing but the presses is asked
    assert ask.prompts == [] and "the pad is the retro one, Retroid Pocket Controller (2022:3001)" in out.getvalue()
    assert [cmd for cmd in nova.dev.commands if cmd.startswith("settings put")] == ["settings put system flip_button_layout 1", "settings put system flip_button_layout 0"]
    assert c.arrangements["xbox"].slots["r2"] == Signal(key=105, axis=22, sign="+")
    assert c.arrangements["xbox"].slots["l2"] == stored.arrangements["xbox"].slots["l2"]
    for name in ARRANGEMENTS:
        for slot in SLOTS:
            if slot not in ("l2", "r2"):
                assert c.arrangements[name].slots[slot] == stored.arrangements[name].slots[slot], (name, slot)
    assert len(nova.dev.streams) == 4
    assert c.switch == stored.switch and c.probed.date == "2026-10-20"
    assert session.facts.screen == model.screen and "dumpsys display" not in nova.dev.commands  # copied, not read
    assert "  r2: {key: 105, axis: 22, sign: +}\n" in out.getvalue() and "  south:" not in out.getvalue()


def test_screen_reads_the_screens_alone_and_copies_the_controller():
    stored = model_from(NOVA)
    nova = Nova([])
    out = io.StringIO()
    session = probe(nova.dev, Ask({}), out, PROFILES, "2026-12-24", known_for=known(stored), screen=True)
    assert nova.dev.commands == ["getprop", "dumpsys display"] and nova.dev.streams == []  # nothing is asked, put or posted
    assert session.folder == "rp-nova-2026-12-24" and list(session.raw) == ["01-getprop.txt", "02-dumpsys-display.txt"]
    assert session.facts.controller == stored.controller  # with the date it was probed, not today's
    assert session.facts.screen.probed == Probed("Retroid Pocket Nova", NOVA_PROPS["ro.build.fingerprint"], 13, "2026-12-24")
    assert out.getvalue() == "what isn't probed comes from the stored facts\nBuilt-in Screen: 1280x960 as held (rotation 3), panel 960x1280, 60, 120 Hz\n"


def test_screen_prints_each_screen_and_warns_of_one_left_out():
    nova = Nova([], display=THOR_DISPLAY.replace("type INTERNAL", "type EXTERNAL", 1))  # the first device line, the upper screen
    session = probe(nova.dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", screen=True)
    assert session.warnings == ["Built-in Screen isn't built in (its type is EXTERNAL), so it's left out"]
    out = io.StringIO()
    probe(Nova([], display=THOR_DISPLAY).dev, Ask({}), out, PROFILES, "2026-12-24", screen=True)
    assert out.getvalue().splitlines()[-1] == "Screen-2: 1240x1080 as held (rotation 1), panel 1080x1240, 60, 120 Hz, for presentations"


def test_a_screen_read_upright_gets_a_warning():
    upright = NOVA_DISPLAY.replace("real 1280 x 960", "real 960 x 1280")
    session = probe(Nova([], display=upright).dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", screen=True)
    assert session.warnings == ["Built-in Screen is taller than it's wide; if the handheld isn't held that way, turn it and probe with --screen the same day"]


def test_screen_with_nothing_known_leaves_the_controller_null():
    out = io.StringIO()
    session = probe(Nova([]).dev, Ask({}), out, PROFILES, "2026-12-24", known_for=lambda profile, model: None, screen=True)
    assert session.facts.controller is None and session.facts.screen is not None
    assert out.getvalue().startswith("what isn't probed comes from nowhere: nothing is known of this model yet\n")
    with pytest.raises(Refused, match=NOTHING_TO_COPY):
        probe(Nova([]).dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", ("r2",), known(session.facts))


def test_whats_known_is_this_models_own_that_days_session_first(tmp_path):
    # "RP Nova" shortens to rp-nova, a built-in profile's name: neither model takes the other's facts
    stored = model_from(NOVA)
    of = lambda model: known_facts(tmp_path / "probes", tmp_path / "models", "rp-nova", model, "2026-12-24")
    assert of("Retroid Pocket Nova") is None
    save_model(tmp_path / "models", stored)
    assert of("Retroid Pocket Nova") == Known(stored) and of("RP Nova") is None
    theirs = model_from({**NOVA, "controller": None, "screen": {**NOVA_SCREEN, "probed": {**NOVA_SCREEN["probed"], "model": "RP Nova"}}})
    write_session(tmp_path / "probes", Session("rp-nova-2026-12-24", theirs, {"02-dumpsys-display.txt": "", "Generic.kl": ""}, []))
    assert of("RP Nova") == Known(theirs, 2) and of("Retroid Pocket Nova") == Known(stored)


def test_slots_and_screen_together_probe_both():
    stored = model_from(NOVA)
    nova = Nova([NOVA_PRESSES["r2"]] * 2)
    session = probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-12-24", ("r2",), known(stored), screen=True)
    assert len(nova.dev.streams) == 2 and session.facts.controller.probed == session.facts.screen.probed


def test_screens_that_cant_be_read_stop_a_screen_probe_but_not_a_full_one():
    nothing = "DISPLAY MANAGER (dumpsys display)\n"
    with pytest.raises(Refused, match="^dumpsys display: it lists no built-in screen$") as refused:
        probe(Nova([], display=nothing).dev, Ask({}), io.StringIO(), PROFILES, "2026-12-24", screen=True)
    assert refused.value.raw["02-dumpsys-display.txt"] == nothing
    for known_for, screen in ((known(model_from(NOVA)), model_from(NOVA).screen), (None, None)):
        nova = Nova(XBOX_CAPTURES + RETRO_CAPTURES, display=nothing)
        session = probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-12-24", known_for=known_for)
        assert session.warnings == ["the screens weren't read, so what's known of them stays: dumpsys display: it lists no built-in screen"]
        assert session.facts.screen == screen and session.facts.controller.probed.date == "2026-12-24"


def test_slots_without_stored_facts_is_refused():
    nova = Nova([])
    with pytest.raises(Refused, match=NOTHING_TO_COPY):
        probe(nova.dev, answers(nova), io.StringIO(), PROFILES, "2026-10-20", ("r2",), lambda profile, model: None)



def test_a_switch_key_written_from_nothing_asks_for_one_more_flip():
    # a fresh Nova has no flip_button_layout until the first hand flip writes it (seen on 2026-10-20)
    nova = Nova(RETRO_CAPTURES + XBOX_CAPTURES, start="0", also={("system", "temp_abxy_layout_mode"): "0"})
    del nova.tables["system"]["flip_button_layout"]
    ask = answers(nova, {"the change wrote": nova.flip})
    session = probe(nova.dev, ask, io.StringIO(), PROFILES, "2026-10-20")
    assert "the change wrote system flip_button_layout, system temp_abxy_layout_mode from nothing; set the controller style back to retro, then press Enter" in ask.prompts
    # two changes by hand, retro -> xbox -> retro: the device is back in retro, which is probed first
    assert session.facts.controller.switch == Switch("system", "flip_button_layout", {"xbox": "1", "retro": "0"})
    assert session.facts.controller.arrangements["retro"].slots["south"] == Signal(key=97)
    assert session.warnings == []


def test_a_capture_closes_the_stream_the_moment_the_press_is_complete():
    # the scripted stream goes on after the release (a stick twitch, the next press): none of it is read
    nova = Nova([NOVA_PRESSES["north"] + push(0x00, 0, 128) + NOVA_PRESSES["south"], *XBOX_CAPTURES[1:]], start="1")
    session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-20")
    assert session.facts.controller.arrangements["xbox"].slots["north"] == Signal(key=100)
    command, taken, total = nova.dev.streams[0]
    assert (taken, total) == (3, 12) and session.raw["09-xbox-north.txt"] == NOVA_PRESSES["north"][: -len("0000 0000 00000000\n")]


def test_a_trigger_is_complete_once_its_key_is_up_and_its_axis_is_back():
    pulled = "0001 0139 00000001\n0003 0009 000000ff\n0000 0000 00000000\n0001 0139 00000000\n0000 0000 00000000\n"
    back = "0003 0009 00000000\n0000 0000 00000000\n"
    nova = Nova([*XBOX_CAPTURES[:7], pulled + back + NOVA_PRESSES["l3"], *XBOX_CAPTURES[8:]], start="1")  # r2 is the 8th slot
    session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-20")
    assert session.facts.controller.arrangements["xbox"].slots["r2"] == Signal(key=105, axis=22, sign="+")
    assert nova.dev.streams[7][1] == 6  # the key up alone didn't end it: the axis had to come back


def test_a_press_that_repeats_an_answered_slot_is_asked_again_twice_then_kept_with_a_warning():
    nova = Nova([NOVA_PRESSES["north"], NOVA_PRESSES["north"], NOVA_PRESSES["south"], *XBOX_CAPTURES[2:]], start="1")  # north pressed for south once
    out = io.StringIO()
    session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), out, PROFILES, "2026-10-20")
    assert session.facts.controller.arrangements["xbox"].slots["south"] == Signal(key=96)
    assert "that was north again; press south (bottom)\n" in out.getvalue() and session.warnings == []
    nova = Nova([NOVA_PRESSES["north"]] * 4 + XBOX_CAPTURES[2:], start="1")  # north pressed for south three times
    session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), io.StringIO(), PROFILES, "2026-10-20")
    assert session.facts.controller.arrangements["xbox"].slots["south"] == Signal(key=100)
    assert session.warnings == ["xbox south: the same as north, {key: 100}, three times"]


def test_a_handset_without_notifications_gets_the_terminal_alone():
    nova = Nova(XBOX_CAPTURES, start="1")
    def no_service(command):
        raise DeviceError("FAKE1: `cmd notification` failed: no service")

    nova.dev.on("cmd notification post", no_service)
    out = io.StringIO()
    session = probe(nova.dev, answers(nova, {"set the controller style": "n"}), out, PROFILES, "2026-10-20")
    assert session.warnings == ["no notifications on the handset: FAKE1: `cmd notification` failed: no service"]
    assert out.getvalue().count("press ") == 24 and nova.dev.commands.count("cmd notification post -S bigtext -t 'reap probe' reap-probe 'press north (top face button)'") == 1

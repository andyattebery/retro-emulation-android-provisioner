from reap.appdata import Signal
from reap.scan.models import (
    AXES,
    KEYCODES,
    AbsRange,
    DumpsysPad,
    Event,
    InputNode,
    KeyLayout,
    parse_abs_ranges,
    parse_dumpsys_input,
    parse_getevent,
    parse_input_devices,
    parse_key_layout,
    parse_settings_list,
    settings_change,
    signal_from,
)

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
    assert parse_input_devices(NOVA_DEVICES)[0] == InputNode("Xbox Wireless Controller", "2022", "3002", "event5")
    assert parse_input_devices(NOVA_DEVICES)[1:] == [InputNode("gpio-keys", "0001", "0001", "event0")]


def test_dumpsys_input_gives_the_pads_descriptor_and_layout_file():
    assert parse_dumpsys_input(NOVA_DUMPSYS, "event5") == DumpsysPad("ee6d26f8ce1cc60310155713f3660225d7d89557", "/vendor/usr/keylayout/Vendor_2022_Product_3002.kl")
    assert parse_dumpsys_input(NOVA_DUMPSYS, "event0") == DumpsysPad("485d69228e24f5e46da1598745890b214130dbc4", None)
    assert parse_dumpsys_input(NOVA_DUMPSYS, "event9") is None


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

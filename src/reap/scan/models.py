"""The model probe's readers: what a device prints about its pad, its presses and its settings tables
(docs/topics/scanning.md#the-model-probe)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from reap.appdata import SETTINGS_TABLES, Signal

# Android's KeyEvent keycodes and MotionEvent axes, by the names key layout files use.
KEYCODES: dict[str, int] = {
    "BUTTON_A": 96,
    "BUTTON_B": 97,
    "BUTTON_C": 98,
    "BUTTON_X": 99,
    "BUTTON_Y": 100,
    "BUTTON_Z": 101,
    "BUTTON_L1": 102,
    "BUTTON_R1": 103,
    "BUTTON_L2": 104,
    "BUTTON_R2": 105,
    "BUTTON_THUMBL": 106,
    "BUTTON_THUMBR": 107,
    "BUTTON_START": 108,
    "BUTTON_SELECT": 109,
    "BUTTON_MODE": 110,
    "DPAD_UP": 19,
    "DPAD_DOWN": 20,
    "DPAD_LEFT": 21,
    "DPAD_RIGHT": 22,
    "DPAD_CENTER": 23,
    "BACK": 4,
    "HOME": 3,
    "MENU": 82,
    **{f"BUTTON_{n}": 187 + n for n in range(1, 17)},
}
AXES: dict[str, int] = {
    "X": 0,
    "Y": 1,
    "Z": 11,
    "RX": 12,
    "RY": 13,
    "RZ": 14,
    "HAT_X": 15,
    "HAT_Y": 16,
    "LTRIGGER": 17,
    "RTRIGGER": 18,
    "THROTTLE": 19,
    "RUDDER": 20,
    "WHEEL": 21,
    "GAS": 22,
    "BRAKE": 23,
}

_EVENT_TYPES = {1: "key", 3: "abs"}
_HUB_ENTRY = re.compile(r"(\s+)-?\d+: ")
_ABS_LINE = re.compile(r"\b([0-9a-fA-F]{4})\s*:\s*value (-?\d+), min (-?\d+), max (-?\d+)")
_EVENT_LINE = re.compile(r"(?:/dev/input/\S+:\s*)?([0-9a-fA-F]{4})\s+([0-9a-fA-F]{4})\s+([0-9a-fA-F]{8})")


@dataclass(frozen=True)
class InputNode:
    """One device in /proc/bus/input/devices: its name, vendor and product (4 hex digits) and event node."""

    name: str
    vendor: str
    product: str
    event: str


@dataclass(frozen=True)
class DumpsysPad:
    """What dumpsys input's Event Hub says about one node: its input descriptor and the key layout file it uses."""

    descriptor: str
    key_layout: str | None


@dataclass(frozen=True)
class KeyLayout:
    """A key layout file's scancode -> key name and abs code -> axis name lines. An `invert` axis's code is in
    `inverted`; a `split` axis's name is its low half's, and `splits` holds its split value and its high half's
    name."""

    keys: dict[int, str]
    axes: dict[int, str]
    inverted: frozenset[int] = frozenset()
    splits: dict[int, tuple[int, str]] = field(default_factory=dict)


@dataclass(frozen=True)
class AbsRange:
    """One abs code's range from getevent -p, with the value it rests at."""

    code: int
    value: int
    lo: int
    hi: int


@dataclass(frozen=True)
class Event:
    """One getevent line kept: a key (type 1) or an abs (type 3) event, its code and signed value."""

    kind: str
    code: int
    value: int


def parse_input_devices(text: str) -> list[InputNode]:
    """Each blank-line-separated block of /proc/bus/input/devices that has an `eventN` handler."""
    nodes = []
    for block in re.split(r"\n\s*\n", text):
        ids = re.search(r"^I:.*\bVendor=([0-9a-fA-F]+)\s+Product=([0-9a-fA-F]+)", block, re.M)
        name = re.search(r'^N: Name="(.*)"', block, re.M)
        event = re.search(r"^H: Handlers=.*?\b(event\d+)\b", block, re.M)
        if ids and name and event:
            nodes.append(InputNode(name.group(1), ids.group(1), ids.group(2), event.group(1)))
    return nodes


def parse_dumpsys_input(text: str, event: str) -> DumpsysPad | None:
    """The Event Hub block (`<n>: <name>`, its fields indented below it) whose `Path:` is /dev/input/<event>.
    The Input Reader's `Device <n>: <name>` block has no `Path:`, so it never matches."""
    lines = text.splitlines()
    for start, line in enumerate(lines):
        header = _HUB_ENTRY.match(line)
        if not header:
            continue
        fields: dict[str, str] = {}
        for field in lines[start + 1 :]:
            if len(field) - len(field.lstrip()) <= len(header.group(1)):
                break
            name, colon, value = field.strip().partition(":")
            if colon:
                fields.setdefault(name, value.strip())
        if fields.get("Path") == f"/dev/input/{event}":
            return DumpsysPad(fields.get("Descriptor", ""), fields.get("KeyLayoutFile") or None)
    return None


def _code(token: str) -> int:
    return int(token, 16) if token[:2].lower() == "0x" else int(token)


def parse_key_layout(text: str) -> KeyLayout:
    """`key <scancode> <NAME> [flags]` and `axis <code> [invert] <NAME> [flat <n>]` or
    `axis <code> split <value> <LOW> <HIGH> [flat <n>]` lines (Android's grammar). `key usage`, `led`, `sensor`,
    comments and anything else are skipped, as is a line whose code isn't a number, so its scancode reads as having
    no line."""
    keys: dict[int, str] = {}
    axes: dict[int, str] = {}
    inverted: set[int] = set()
    splits: dict[int, tuple[int, str]] = {}
    for line in text.splitlines():
        tokens = line.split()
        try:
            if len(tokens) >= 3 and tokens[0] == "key" and tokens[1] != "usage":
                keys[_code(tokens[1])] = tokens[2]
            elif len(tokens) >= 3 and tokens[0] == "axis":
                code, mode = _code(tokens[1]), tokens[2]
                if mode == "invert" and len(tokens) >= 4:
                    axes[code] = tokens[3]
                    inverted.add(code)
                elif mode == "split" and len(tokens) >= 6:
                    axes[code] = tokens[4]
                    splits[code] = (_code(tokens[3]), tokens[5])
                elif mode not in ("invert", "split"):
                    axes[code] = mode
        except ValueError:
            continue
    return KeyLayout(keys, axes, frozenset(inverted), splits)


def parse_abs_ranges(text: str) -> dict[int, AbsRange]:
    """Every `<code>  : value v, min lo, max hi, …` line of getevent -p's ABS block: the first, after the
    `ABS (0003):` prefix, and the indented continuation lines."""
    ranges = {}
    for match in _ABS_LINE.finditer(text):
        code = int(match.group(1), 16)
        ranges[code] = AbsRange(code, int(match.group(2)), int(match.group(3)), int(match.group(4)))
    return ranges


def parse_getevent(text: str) -> list[Event]:
    """Numeric getevent lines (`<type> <code> <value>` in hex, with or without a `/dev/input/eventN: ` prefix),
    key and abs events only. The value is signed 32-bit: `ffffffff` is -1, a hat's up or left."""
    events = []
    for line in text.splitlines():
        match = _EVENT_LINE.fullmatch(line.strip())
        if not match:
            continue
        kind = _EVENT_TYPES.get(int(match.group(1), 16))
        if kind:
            value = int(match.group(3), 16)
            events.append(Event(kind, int(match.group(2), 16), value - (1 << 32) if value >= 1 << 31 else value))
    return events


def _moved(event: Event, ranges: dict[int, AbsRange]) -> str | None:
    """`+` or `-` when an abs event is more than a third of its range from where the axis rests, else None. With
    no range for its code, the sign of its value, 0 being none."""
    found = ranges.get(event.code)
    if found is None:
        return "+" if event.value > 0 else "-" if event.value < 0 else None
    if 3 * abs(event.value - found.value) > found.hi - found.lo:
        return "+" if event.value > found.value else "-"
    return None


def signal_from(events: list[Event], layout: KeyLayout, ranges: dict[int, AbsRange]) -> tuple[Signal | None, list[str]]:
    """The signal one press sent: its first key press as a keycode, its first abs event far enough from rest as an
    axis and sign, or both. The sign is as Android reports the axis: flipped for an `invert` axis; for a `split`
    axis, the low half's axis below the split value and the high half's above it, `+` either way. Each of these
    comes with a warning: a scancode or abs code with no layout line, or a layout name `KEYCODES` or `AXES` lacks,
    leaves that part null; an abs code with no range takes its sign from 0."""
    warnings: list[str] = []
    key = axis = sign = None
    key_seen = axis_seen = False
    for event in events:
        if event.kind == "key" and event.value == 1 and not key_seen:
            key_seen = True
            name = layout.keys.get(event.code)
            if name is None:
                warnings.append(f"scancode {event.code} has no line in the key layout")
            elif name not in KEYCODES:
                warnings.append(f"scancode {event.code} is {name} in the key layout, which isn't in KEYCODES")
            else:
                key = KEYCODES[name]
        elif event.kind == "abs" and not axis_seen:
            moved = _moved(event, ranges)
            split = layout.splits.get(event.code)
            if moved is None or (split is not None and event.value == split[0]):
                continue
            axis_seen = True
            if event.code not in ranges:
                warnings.append(f"abs code {event.code} has no range from getevent -p")
            name = layout.axes.get(event.code)
            if split is not None:
                moved = "+"
                if event.value > split[0]:
                    name = split[1]
            elif event.code in layout.inverted:
                moved = "-" if moved == "+" else "+"
            if name is None:
                warnings.append(f"abs code {event.code} has no axis line in the key layout")
            elif name not in AXES:
                warnings.append(f"abs code {event.code} is {name} in the key layout, which isn't in AXES")
            else:
                axis, sign = AXES[name], moved
    if key is None and axis is None:
        return None, warnings
    return Signal(key=key, axis=axis, sign=sign), warnings


def parse_settings_list(text: str) -> dict[str, str]:
    """`settings list <table>`: one `name=value` line per key; a value may itself hold `=`."""
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def settings_change(before: dict[str, dict[str, str]], after: dict[str, dict[str, str]]) -> list[tuple[str, str, str | None, str | None]]:
    """`(table, key, old, new)` for every key whose value differs, tables in `SETTINGS_TABLES` order and keys
    sorted. A key on one side only is `None` on the other."""
    changes = []
    for table in SETTINGS_TABLES:
        old, new = before[table], after[table]
        for key in sorted(old.keys() | new.keys()):
            if old.get(key) != new.get(key):
                changes.append((table, key, old.get(key), new.get(key)))
    return changes

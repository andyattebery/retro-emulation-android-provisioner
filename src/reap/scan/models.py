"""The model probe: its readers, for what a device prints about its pad, its presses and its settings tables, and
the session that drives them, one press at a time, with its screens read by reap.scan.display
(docs/topics/scanning.md#the-model-probe)."""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Callable, NoReturn, TextIO

from reap.appdata import (
    ARRANGEMENTS,
    SETTINGS_TABLES,
    SLOTS,
    Arrangement,
    Controller,
    Pad,
    Probed,
    Screen,
    ScreenFacts,
    Signal,
    StoredModel,
    Switch,
    dump_model,
    load_model,
)
from reap.device.adb import DeviceLike
from reap.device.facts import parse_getprop
from reap.errors import ConfigError, DeviceError, ScanError
from reap.scan.display import Shown, parse_screens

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
    """One device in /proc/bus/input/devices: its name, vendor and product (4 hex digits), its event node, and
    whether it has a joystick (`jsN`) handler, as a game pad does when the kernel has joydev."""

    name: str
    vendor: str
    product: str
    event: str
    js: bool = False


@dataclass(frozen=True)
class DumpsysPad:
    """What dumpsys input's Event Hub says about one node: its input descriptor, the key layout file it uses, and
    its classes. Android 12 and later name them (`KEYBOARD | GAMEPAD | JOYSTICK`); earlier builds print hex flags,
    which are kept as the one token they are."""

    descriptor: str
    key_layout: str | None
    classes: frozenset[str] = frozenset()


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
        handlers = re.search(r"^H: Handlers=(.*)$", block, re.M)
        event = re.search(r"\b(event\d+)\b", handlers.group(1)) if handlers else None
        if ids and name and event:
            js = re.search(r"\bjs\d+\b", handlers.group(1)) is not None
            nodes.append(InputNode(name.group(1), ids.group(1), ids.group(2), event.group(1), js))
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
            classes = frozenset(name.strip() for name in fields.get("Classes", "").split("|") if name.strip())
            return DumpsysPad(fields.get("Descriptor", ""), fields.get("KeyLayoutFile") or None, classes)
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


def _complete(events: list[Event], ranges: dict[int, AbsRange]) -> bool:
    """Whether the events hold one complete press: a key down and its own key up, or an axis moved out (by a
    third of its range) and back within an eighth of its range of rest, or both; and nothing left pressed. The
    release is waited for so the next prompt opens on a pad at rest (the earlier probe's finding, 2026-09-20)."""
    down: int | None = None
    key_done = False
    out: int | None = None
    axis_done = False
    for event in events:
        if event.kind == "key":
            if event.value == 1:
                down = event.code
            elif event.value == 0 and event.code == down:
                key_done, down = True, None
        elif event.kind == "abs":
            if out is None:
                if _moved(event, ranges) is not None:
                    out = event.code
            elif event.code == out:
                found = ranges.get(event.code)
                rest, span = (found.value, found.hi - found.lo) if found is not None else (0, 2)
                if 8 * abs(event.value - rest) <= span:
                    axis_done, out = True, None
    return (key_done or axis_done) and down is None and out is None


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


# --- the session --------------------------------------------------------------------------------------

POLLS = 40  # every 0.25 s: the 10 s a pad gets to come back after the arrangement changes; one takes about 1.5 s
GIVE_UP = 15  # seconds a press prompt waits for a complete press before asking whether the slot sends nothing
_NOTIFY_TAG = "reap-probe"
sleep = time.sleep
SET = "set the controller style to {other}, then press Enter; or n if this model has one arrangement"
_DEVICES = "cat /proc/bus/input/devices"
_LABELS = {"east": "nintendo", "south": "xbox"}  # where A is printed
_PAD_CLASSES = frozenset({"GAMEPAD", "JOYSTICK"})
# A press prompt's name for a slot whose own name could be another control: the faces by place, the d-pad apart
# from the sticks. Every other slot is its name with spaces (`left stick up`).
_CONTROLS = {
    "north": "north (top face button)",
    "south": "south (bottom)",
    "east": "east (right)",
    "west": "west (left)",
    **{direction: f"d-pad {direction}" for direction in ("up", "down", "left", "right")},
}
_GETEVENT_HEADER = re.compile(r"add device \d+: .*|name:\s.*")  # what getevent prints as it opens the node


class Refused(ScanError):
    """A probe that can't go on. `folder` names the session's folder, and `raw` holds what was read so far, which
    write_refused keeps so the text can be read."""

    def __init__(self, message: str, folder: str, raw: dict[str, str]):
        super().__init__(message)
        self.folder = folder
        self.raw = raw


class Aborted(Exception):
    """A probe the user stopped (Ctrl-C, or Ctrl-D at a question). `folder` names the session's folder, and `raw`
    holds what was read so far, which write_aborted keeps."""

    def __init__(self, folder: str, raw: dict[str, str]):
        super().__init__(f"the probe of {folder} was stopped")
        self.folder = folder
        self.raw = raw


@dataclass(frozen=True)
class Session:
    """One probe: the name of its folder (<profile>-<date>), the facts, every command's output by its file name under
    raw/, and the warnings. `continues`: it probed a part, and goes on with that day's session, already in the folder."""

    folder: str
    facts: StoredModel
    raw: dict[str, str]
    warnings: list[str]
    continues: bool = False


@dataclass(frozen=True)
class Known:
    """What's known of a model before a probe of a part, which copies what it doesn't probe: that day's session, with the
    number of its last raw file, or the stored facts, with None."""

    facts: StoredModel
    last: int | None = None


@dataclass(frozen=True)
class _PadRead:
    """The pad as one read of the device found it: its node, identity and key layout, and every node then listed,
    which tells when the pad has come back after a change."""

    node: InputNode
    pad: Pad
    layout_path: str
    layout: KeyLayout
    nodes: list[InputNode]


def choose_device(adb: Any, device_arg: str | None) -> DeviceLike:
    """The device to probe: the one `-d` names by its connection id, else the one adb lists. Never a guess between
    several."""
    entries = adb.devices()
    if device_arg is not None:
        entries = [entry for entry in entries if entry.connection_id == device_arg]
        if not entries:
            raise DeviceError(f"no connected device matches `{device_arg}`")
    if not entries:
        raise DeviceError("no device connected")
    if len(entries) > 1:
        listed = ", ".join(e.connection_id if e.state == "device" else f"{e.connection_id} ({e.state})" for e in entries)
        raise DeviceError(f"several devices are connected; pick one with -d: {listed}")
    if entries[0].state != "device":
        raise DeviceError(f"{entries[0].connection_id} is {entries[0].state}, so it can't be probed")
    return adb.device(entries[0].connection_id)


def _slug(model: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", model.lower()).strip("-")


def _game_pads(nodes: list[InputNode], dumpsys: str) -> list[InputNode]:
    """The nodes that are game pads: a `jsN` handler, or a GAMEPAD or JOYSTICK class in the node's Event Hub block."""
    def pad_class(node: InputNode) -> bool:
        found = parse_dumpsys_input(dumpsys, node.event)
        return found is not None and bool(found.classes & _PAD_CLASSES)

    return [node for node in nodes if node.js or pad_class(node)]


def _pad_moved(before: _PadRead, after: _PadRead) -> bool:
    """Whether a change re-enumerated the pad: the node list or the pad's vendor:product differs."""
    return before.nodes != after.nodes or (before.pad.vendor, before.pad.product) != (after.pad.vendor, after.pad.product)


def _control(slot: str) -> str:
    return _CONTROLS.get(slot, slot.replace("_", " "))


def _seen(events: list[Event]) -> str:
    """What a capture that gave no signal held: nothing, keys with no press (it began before the capture), or axis
    moves too small to count."""
    def codes(kind: str, what: str) -> str:
        found = sorted({event.code for event in events if event.kind == kind})
        return f"{what}{'s' if len(found) > 1 else ''} {', '.join(map(str, found))}" if found else ""

    keys, axes = codes("key", "scancode"), codes("abs", "abs code")
    seen = ([f"{keys} without a press"] if keys else []) + ([f"small moves on {axes}"] if axes else [])
    return f"saw {' and '.join(seen)}" if seen else "saw nothing"


def _printed(capture: str) -> list[str]:
    """A capture's lines that are neither events nor getevent's header: an error from the shell, `timeout` or
    getevent, whose exit status `|| true` hides."""
    lines = (line.strip() for line in capture.splitlines())
    return [line for line in lines if line and not _EVENT_LINE.fullmatch(line) and not _GETEVENT_HEADER.fullmatch(line)]


class _Probe:
    """One session, named `folder` (<profile>-<date>): its device, prompts and record: each command's output kept
    under a numbered name, in the order read, and the warnings."""

    def __init__(self, dev: DeviceLike, ask: Callable[[str], str], out: TextIO, folder: str, kept: int = 0):
        self.dev, self.ask, self.out, self.folder = dev, ask, out, folder
        self.raw: dict[str, str] = {}
        self.kept = kept  # how many are numbered already: a probe that goes on with a session numbers on from its last
        self.warnings: list[str] = []
        self.notify, self.posted = True, False

    def keep(self, name: str, text: str) -> str:
        self.kept += 1
        self.raw[f"{self.kept:02d}-{name}"] = text
        return text

    def read(self, command: str, name: str) -> str:
        return self.keep(name, self.dev.shell(command))

    def refuse(self, message: str) -> NoReturn:
        raise Refused(message, self.folder, dict(self.raw))

    def warn(self, warning: str) -> None:
        """A warning shown now, while the user can still judge it on the device, and kept with the rest."""
        print(f"warning: {warning}", file=self.out)
        self.warnings.append(warning)

    def say(self, text: str) -> None:
        """An instruction, in the terminal and as a notification on the handset, where the person holding the pad
        is looking. A device whose `cmd notification` fails gets the terminal alone, with one warning."""
        print(text, file=self.out, flush=True)
        if self.notify:
            try:
                self.dev.shell(f"cmd notification post -S bigtext -t 'reap probe' {_NOTIFY_TAG} {shlex.quote(text)}")
                self.posted = True
            except DeviceError as exc:
                self.notify = False
                self.warn(f"no notifications on the handset: {exc}")

    def hush(self) -> None:
        """Clears the handset's notification, once one was posted."""
        if self.posted:
            try:
                self.dev.shell(f"cmd notification cancel {_NOTIFY_TAG}")
            except DeviceError:
                pass

    def screens(self, probed: Probed) -> ScreenFacts:
        """The built-in screens, each printed as it was read, for the user to judge its size as held by. A ValueError says
        what can't be told from the text."""
        shown, left_out = parse_screens(self.read("dumpsys display", "dumpsys-display.txt"))
        for each in shown:
            print(_shown_text(each), file=self.out)
            width, height = each.screen.held
            if height > width:
                self.warn(f"{each.screen.name} is taller than it's wide; if the handheld isn't held that way, turn it and probe with --screen the same day")
        for warning in left_out:
            self.warn(warning)
        return ScreenFacts(probed, tuple(each.screen for each in shown))

    def choose(self, prompt: str, choices: tuple[str, ...]) -> str:
        while True:
            answer = self.ask(prompt).strip().lower()
            if answer in choices:
                return answer

    def numbered(self, heading: str, lines: list[str], prompt: str) -> int:
        """The index of the line chosen by its number, after listing them."""
        print(heading, file=self.out)
        for number, line in enumerate(lines, 1):
            print(f"  {number}. {line}", file=self.out)
        return int(self.choose(f"{prompt} [1-{len(lines)}]", tuple(str(n) for n in range(1, len(lines) + 1)))) - 1

    def pad(self, prefix: str, since: list[InputNode] | None = None) -> _PadRead:
        """The pad's node, identity and key layout. After a change (`since`: the nodes listed before it), the node
        list is read until it has changed and as many nodes are listed again, then dumpsys input until it has a
        block for the pad's node, for up to POLLS reads in all: the pad has gone and come back, and Android has
        caught up with it. A pad that never re-enumerates is taken as it is then."""
        text = self.dev.shell(_DEVICES)
        waits = 0
        if since is not None:
            waits, changed = POLLS - 1, False
            while waits:
                listed = parse_input_devices(text)
                changed = changed or listed != since
                if changed and len(listed) >= len(since):
                    break
                sleep(0.25)
                waits -= 1
                text = self.dev.shell(_DEVICES)
        nodes = parse_input_devices(self.keep(f"{prefix}input-devices.txt", text))
        dumpsys = self.dev.shell("dumpsys input")
        node = self.which_pad(nodes, dumpsys)
        while node is not None and parse_dumpsys_input(dumpsys, node.event) is None and waits:
            sleep(0.25)
            waits -= 1
            dumpsys = self.dev.shell("dumpsys input")
        self.keep(f"{prefix}dumpsys-input.txt", dumpsys)
        if node is None:
            self.refuse("no input node in /proc/bus/input/devices has a vendor")
        found = parse_dumpsys_input(dumpsys, node.event)
        if found is None:
            self.refuse(f"dumpsys input has no block for /dev/input/{node.event}")
        if found.key_layout is None:
            self.refuse(f"dumpsys input names no key layout file for /dev/input/{node.event}")
        layout = self.dev.shell(f"cat {shlex.quote(found.key_layout)}")
        self.raw[PurePosixPath(found.key_layout).name] = layout
        try:
            pad = Pad(node.name, node.vendor, node.product, found.descriptor)
        except ValueError as exc:
            self.refuse(f"/dev/input/{node.event}: {exc}")
        return _PadRead(node, pad, found.key_layout, parse_key_layout(layout), nodes)

    def which_pad(self, nodes: list[InputNode], dumpsys: str) -> InputNode | None:
        """The game pad node, asked for among several. With none (no joydev in the kernel, and a build that prints
        classes as hex flags), asked for among every node with a vendor; None when no node has one."""
        pads = _game_pads(nodes, dumpsys)
        if len(pads) == 1:
            return pads[0]
        heading = "more than one game pad node:"
        if not pads:
            heading = "no node has a jsN handler or a GAMEPAD or JOYSTICK class in dumpsys input; the nodes with a vendor:"
            pads = [node for node in nodes if int(node.vendor, 16) != 0]
            if not pads:
                return None
        listed = [f"{n.name} ({n.vendor}:{n.product})" for n in pads]
        return pads[self.numbered(heading, listed, "which input node is the pad?")]

    def tables(self) -> dict[str, dict[str, str]]:
        return {table: parse_settings_list(self.read(f"settings list {table}", f"settings-{table}.txt")) for table in SETTINGS_TABLES}

    def current(self, first: _PadRead, fill: Controller | None) -> str:
        """The arrangement the controller style is in now: the one whose stored pad the pad read is, when the stored
        facts tell them apart, else asked."""
        if fill is not None:
            matches = [name for name, a in fill.arrangements.items() if (a.pad.vendor, a.pad.product) == (first.pad.vendor, first.pad.product)]
            if len(matches) == 1 and len(fill.arrangements) == 2:
                print(f"the pad is the {matches[0]} one, {first.pad.name} ({first.pad.vendor}:{first.pad.product})", file=self.out)
                return matches[0]
        return self.choose("which arrangement is the controller style in now? [xbox/retro]", ARRANGEMENTS)

    def switch(self, first: _PadRead, fill: Controller | None) -> tuple[Switch, str] | None:
        """The key the user's change of controller style changed, with its value in each arrangement, and the
        arrangement the device is in afterwards; None on a model with one arrangement."""
        if fill is not None and fill.switch is None and len(fill.arrangements) == 1:
            return None
        before = self.tables()
        now = self.current(first, fill)
        if fill is not None and fill.switch is not None:
            # the stored facts know the switch, so nothing is asked: the probe sets the other arrangement itself
            return fill.switch, now
        other = next(name for name in ARRANGEMENTS if name != now)
        prompt = SET.format(other=other)
        while True:
            if self.ask(prompt).strip().lower() == "n":
                return None
            after = self.tables()
            changes = settings_change(before, after)
            candidates = [change for change in changes if change[2] is not None and change[3] is not None]
            if candidates:
                landed = other
                break
            written = [f"{table} {key}" for table, key, old, _new in changes if old is None]
            if written:
                # a fresh device may have no switch key until the first change writes it: the key's other value
                # comes from setting the style back, read against the tables as they are now
                self.ask(f"the change wrote {', '.join(written)} from nothing; set the controller style back to {now}, then press Enter")
                before, after = after, self.tables()
                changes = settings_change(before, after)
                candidates = [change for change in changes if change[2] is not None and change[3] is not None]
                if candidates:
                    landed = now
                    break
            prompt = f"nothing changed; {SET.format(other=other)}"
        for table, key, old, new in changes:
            if old is None or new is None:
                when = "after" if old is None else "before"
                self.warnings.append(f"{table} {key} is set only {when} the change, so it can't be the switch")
        table, key, old, new = candidates[0]
        if len(candidates) > 1:
            listed = [f"{t} {k}: {o} -> {n}" for t, k, o, n in candidates]
            table, key, old, new = candidates[self.numbered("the change set more than one key:", listed, "which key is the switch?")]
        left = next(name for name in ARRANGEMENTS if name != landed)
        return Switch(table, key, {landed: new, left: old}), landed

    def put(self, switch: Switch, arrangement: str) -> str:
        """Sets the switch to `arrangement`'s value, and gives the command, for a warning to name."""
        command = f"settings put {switch.table} {shlex.quote(switch.key)} {shlex.quote(switch.values[arrangement])}"
        self.dev.shell(command)
        return command

    def restore(self, switch: Switch, arrangement: str, first: BaseException | None) -> None:
        """Puts the switch back to `arrangement`. When that fails too, it says so, and `first`, the error the session
        stopped on, stays the one raised, with the restore's noted on it; with no `first`, the restore's is raised."""
        try:
            self.put(switch, arrangement)
        except BaseException as exc:
            message = f"the switch wasn't put back to {arrangement}: {str(exc) or type(exc).__name__}"
            print(message, file=self.out)
            if first is None:
                raise
            first.add_note(message)

    def arrangement(self, name: str, read: _PadRead, only: frozenset[str] | None = None, fill: Controller | None = None) -> Arrangement:
        """Each slot's capture, echoed as it's taken, so a wrong press shows. With `only`, just those slots are
        pressed and the rest are copied from `fill`'s arrangement of the same name."""
        node = f"/dev/input/{read.node.event}"
        print(f"{name}: {read.pad.name} ({read.pad.vendor}:{read.pad.product})", file=self.out)
        # with `only`, `fill` has this arrangement: the stored switch decides which arrangements are probed
        kept = fill.arrangements[name].slots if only is not None and fill is not None else None
        ranges = parse_abs_ranges(self.read(f"getevent -p {node}", f"{name}-getevent-p.txt"))
        slots: dict[str, Signal | None] = {}
        answered: dict[Signal, str] = {}
        for slot in SLOTS:
            if kept is not None and slot not in only:
                slots[slot] = kept[slot]
                continue
            signal = slots[slot] = self.capture(name, slot, node, read, ranges, answered)
            if signal is not None:
                answered.setdefault(signal, slot)
            print(f"  {slot}: {'null' if signal is None else _signal_text(signal)}", file=self.out)
        return Arrangement(read.pad, slots)

    def capture(self, name: str, slot: str, node: str, read: _PadRead, ranges: dict[int, AbsRange], answered: dict[Signal, str]) -> Signal | None:
        """What one press of `slot` sent. getevent is read as a stream, opened before the prompt is posted so a
        press right after it is already being read, and closed the moment one complete press has arrived (a key
        down and up, an axis out and back); the device's own `timeout` ends it after GIVE_UP seconds with nothing.
        A capture with no signal and no warning (no events, a key let go with no press, an axis moved less than a
        third) says what it saw and isn't taken as `null` until the user says the slot sends nothing; an unmapped
        code is `null` with its warning. A press that repeats a slot already answered in this arrangement is asked
        for again, twice; the third time it's recorded with a warning."""
        refused = 0
        text = f"press {_control(slot)}"
        while True:
            lines = self.dev.stream(f"getevent {node} 2>&1", GIVE_UP)
            kept: list[str] = []
            events: list[Event] = []
            try:
                self.say(text)
                for line in lines:
                    kept.append(line)
                    events.extend(parse_getevent(line))
                    if _complete(events, ranges):
                        break
            finally:
                lines.close()
                self.dev.shell("pkill -x getevent || true")  # the reader outlives a closed pipe, or has timed out: none to stop
            capture = "".join(f"{line}\n" for line in kept)
            self.keep(f"{name}-{slot}.txt", capture)
            signal, warnings = signal_from(events, read.layout, ranges)
            if signal is not None or warnings:
                other = answered.get(signal) if signal is not None else None
                if other is not None and other != slot:
                    if refused < 2:
                        refused += 1
                        text = f"that was {other} again; press {_control(slot)}"
                        continue
                    self.warn(f"{name} {slot}: the same as {other}, {_signal_text(signal)}, three times")
                self.warnings += [f"{name} {slot}: {read.layout_path}: {warning}" for warning in warnings]
                return signal
            print(_seen(events), file=self.out)
            printed = _printed(capture)
            if printed:
                print("the capture printed:", file=self.out)
                for line in printed:
                    print(f"  {line}", file=self.out)
            if self.choose("nothing? [y/n]", ("y", "n")) == "y":
                return None
            text = f"press {_control(slot)}"


def probe(
    dev: DeviceLike,
    ask: Callable[[str], str],
    out: TextIO,
    profiles: list[dict],
    today: str,
    slots: tuple[str, ...] | None = None,
    known_for: Callable[[str, str], Known | None] | None = None,
    screen: bool = False,
) -> Session:
    """A probe session (docs/topics/scanning.md#the-model-probe): the screens, then the controller. With `slots`, only
    those slots are pressed, and with `screen` only the screens are read, or both; what isn't probed comes from what
    `known_for(profile, model)` gives. A full probe goes on to the controller when the screens can't be read, and what's
    known of them stays. An EOFError or KeyboardInterrupt once the session has its name is raised as Aborted, with what
    was read."""
    getprop = dev.shell("getprop")
    props = parse_getprop(getprop)
    model = props.get("ro.product.model", "").strip()
    release = re.match(r"\d+", props.get("ro.build.version.release", "").strip())
    try:
        probed = Probed(model, props.get("ro.build.fingerprint", "").strip(), int(release.group()) if release else 0, today)
    except ValueError as exc:
        raise ScanError(f"getprop: {exc}") from None
    matched = next((str(entry["name"]) for entry in profiles if (entry.get("match") or {}).get("model") == model), None)
    profile = matched or _slug(model)
    whole = slots is None and not screen
    known = known_for(profile, model) if not whole and known_for is not None else None
    controller, screens = (known.facts.controller, known.facts.screen) if known is not None else (None, None)
    continues = known is not None and known.last is not None
    p = _Probe(dev, ask, out, f"{profile}-{today}", known.last if continues else 0)
    p.keep("getprop.txt", getprop)
    if not whole:
        source = "today's session" if continues else "the stored facts" if known is not None else "nowhere: nothing is known of this model yet"
        print(f"what isn't probed comes from {source}", file=out)
    if matched is None:
        p.warnings.append(f"no built-in profile matches {model}; nothing to accept into")
    if slots is not None and controller is None:
        p.refuse(f"--slots needs the other slots from today's session or the stored facts, and neither has them for {model}")
    try:
        if whole or screen:
            try:
                screens = p.screens(probed)
            except ValueError as exc:
                if screen:
                    p.refuse(f"dumpsys display: {exc}")
                p.warn(f"the screens weren't read, so what's known of them stays: dumpsys display: {exc}")
                known = known_for(profile, model) if known_for is not None else None
                screens = known.facts.screen if known is not None else None
        if whole or slots is not None:
            controller = _controller(p, profile, probed, frozenset(slots) if slots is not None else None, controller)
    except (EOFError, KeyboardInterrupt) as exc:
        raise Aborted(p.folder, dict(p.raw)) from exc
    finally:
        p.hush()
    return Session(p.folder, StoredModel(profile, controller, screens), p.raw, p.warnings, continues)


def _controller(p: _Probe, profile: str, probed: Probed, only: frozenset[str] | None, fill: Controller | None) -> Controller:
    """The controller's part of a session. It only reads, apart from the arrangement switch, which it puts back to the
    arrangement the device was in, once it has put it. With `only`, just those slots are pressed; the other slots and
    the labels come from `fill`, the facts known before."""
    first = p.pad("")
    found = p.switch(first, fill)
    if found is None:
        switch, arrangements = None, {"xbox": p.arrangement("xbox", first, only, fill)}
    else:
        switch, now = found
        # after a change by hand the pad is read again; with the switch from the stored facts nothing changed yet
        current = first if fill is not None and fill.switch is not None else p.pad(f"{now}-", since=first.nodes)
        arrangements = {now: p.arrangement(now, current, only, fill)}
        other = next(name for name in ARRANGEMENTS if name != now)
        try:
            command = p.put(switch, other)
            second = p.pad(f"{other}-", since=current.nodes)
            if _pad_moved(first, current) and not _pad_moved(current, second):
                p.warn(f"{command} didn't change the pad; {other} may be a copy of {now}")
            arrangements[other] = p.arrangement(other, second, only, fill)
        except BaseException as exc:
            p.restore(switch, now, exc)
            raise
        p.restore(switch, now, None)
    labels = fill.labels if fill is not None else _LABELS[p.choose("where is A printed? [east/south]", tuple(_LABELS))]
    return Controller(profile, probed, labels, switch, arrangements)


def _write_folder(folder: Path, raw: dict[str, str], files: dict[str, str]) -> Path:
    """`folder` holding raw/<name> for every raw text, and each of `files` by its name. It's built beside its place
    and swapped in, so a same-day folder from an earlier probe is replaced whole and none of its raw files survive."""
    building = folder.with_name(f".{folder.name}.tmp")
    shutil.rmtree(building, ignore_errors=True)
    (building / "raw").mkdir(parents=True)
    for name, text in raw.items():
        (building / "raw" / name).write_text(text, encoding="utf-8", newline="\n")
    for name, text in files.items():
        (building / name).write_text(text, encoding="utf-8", newline="\n")
    if folder.exists():
        shutil.rmtree(folder)
    os.replace(building, folder)
    return folder


def write_session(probes_dir: Path, session: Session) -> Path:
    """<probes_dir>/<profile>-<date>/: facts.json, as data/models/ holds them; warnings.txt, one per line and empty
    when there are none; and raw/. A session that goes on with the folder's only adds to it, its facts.json last, so a
    stop part way leaves that day's facts as they were."""
    folder = Path(probes_dir) / session.folder
    facts, warnings = dump_model(session.facts), "".join(f"{warning}\n" for warning in session.warnings)
    if not session.continues:
        return _write_folder(folder, session.raw, {"facts.json": facts, "warnings.txt": warnings})
    (folder / "raw").mkdir(exist_ok=True)
    for name, text in session.raw.items():
        (folder / "raw" / name).write_text(text, encoding="utf-8", newline="\n")
    with (folder / "warnings.txt").open("a", encoding="utf-8", newline="\n") as file:
        file.write(warnings)
    building = folder / "facts.json.tmp"
    building.write_text(facts, encoding="utf-8", newline="\n")
    os.replace(building, folder / "facts.json")
    return folder


def session_facts(folder: Path) -> StoredModel | None:
    """The facts of the session in `folder`, or None when it has no facts.json. One that isn't what the probe writes is
    refused."""
    facts = Path(folder) / "facts.json"
    try:
        return load_model(folder, "facts")
    except ConfigError as exc:
        # load_model's advice is to accept again, which can't help with a session's file; its detail can.
        detail = str(exc).removeprefix(f"{facts}: ").removesuffix("; accept it again")
        raise ScanError(f"{facts} isn't what the probe wrote; delete it and probe again ({detail})") from None


def known_facts(probes_dir: Path, models_dir: Path, profile: str, model: str, today: str) -> Known | None:
    """What a probe of a part starts from: that day's session, which it goes on with, or else the stored facts. Those read
    from another model don't count: an unknown model's name can shorten to a built-in profile's."""
    folder = Path(probes_dir) / f"{profile}-{today}"
    session = session_facts(folder)
    if session is not None and set(session.probed_on()) == {model}:
        numbers = [int(found[1]) for path in (folder / "raw").glob("*") if (found := re.match(r"(\d+)-", path.name))]
        return Known(session, max(numbers, default=0))
    stored = load_model(models_dir, profile)
    return Known(stored) if stored is not None and set(stored.probed_on()) == {model} else None


def write_refused(probes_dir: Path, refused: Refused) -> Path:
    """A refused probe's folder, <profile>-<date>-refused: raw/ only, so the text it stopped on can be read. It sits
    beside that day's session, which it leaves as it was, and the next refusal replaces it."""
    return _write_raw_only(probes_dir, refused.folder, "refused", refused.raw)


def write_aborted(probes_dir: Path, aborted: Aborted) -> Path:
    """A stopped probe's folder, <profile>-<date>-aborted: raw/ only, as a refusal's, so captures that went wrong
    can still be read. That day's session stays as it was, and the next stop replaces the folder."""
    return _write_raw_only(probes_dir, aborted.folder, "aborted", aborted.raw)


def _write_raw_only(probes_dir: Path, session: str, why: str, raw: dict[str, str]) -> Path:
    if not session:
        raise ValueError(f"a probe with no session name has no -{why} folder to write")
    return _write_folder(Path(probes_dir) / f"{session}-{why}", raw, {})


def latest_session(probes_dir: Path, profile: str) -> Path | None:
    """The newest session folder named exactly <profile>-YYYY-MM-DD, by name."""
    name = re.compile(re.escape(profile) + r"-\d{4}-\d{2}-\d{2}")
    probes_dir = Path(probes_dir)
    folders = sorted(p for p in probes_dir.iterdir() if p.is_dir() and name.fullmatch(p.name)) if probes_dir.is_dir() else []
    return folders[-1] if folders else None


def _flow(value: dict[str, Any]) -> str:
    """A map as one line: `{axis: 22, sign: +}`."""
    return "{" + ", ".join(f"{k}: {_flow(v) if isinstance(v, dict) else v}" for k, v in value.items()) + "}"


def _signal_text(s: Signal) -> str:
    return _flow({name: value for name, value in (("key", s.key), ("axis", s.axis), ("sign", s.sign)) if value is not None})


def _switch_text(s: Switch) -> str:
    return _flow({"table": s.table, "key": s.key, "values": s.values})


def _shown_text(shown: Shown) -> str:
    """`Built-in Screen: 1920x1080 as held (rotation 1), panel 1080x1920, 60 Hz`"""
    s = shown.screen
    held, panel = ("x".join(map(str, size)) for size in (s.held, s.panel))
    text = f"{s.name}: {held} as held (rotation {shown.rotation}), panel {panel}, {', '.join(map(str, s.rates))} Hz"
    return f"{text}, for presentations" if s.presentation else text


_SCREEN_FIELDS = ("held", "panel", "rates", "presentation")


def _screen_text(s: Screen) -> str:
    return _flow({name: _field_text(s, name) for name in _SCREEN_FIELDS if name != "presentation" or s.presentation})


def _field_text(s: Screen, name: str) -> str:
    """A field as its file's JSON has it: `[1920, 1080]`, `true`."""
    value = getattr(s, name)
    return json.dumps(list(value) if isinstance(value, tuple) else value)


def compare_model(new: StoredModel, stored: StoredModel | None) -> list[str]:
    """New, Gone and Changed lines for both blocks, each by its path in the models file. A block's date and fingerprint
    change with every probe or firmware, so they aren't compared."""
    if stored is None:
        return [f"no stored facts for {new.profile}; accept would store them"]
    return _compare_controller(new.controller, stored.controller) + _compare_screen(new.screen, stored.screen)


def _differs(lines: list[str], path: str, old: Any, now: Any) -> None:
    if old != now:
        lines.append(f"Changed {path}: {old} -> {now}")


def _compare_screen(new: ScreenFacts | None, stored: ScreenFacts | None) -> list[str]:
    """One line for each screen on one side only, each field that differs, and the order, whose first screen is the one
    apps open on. The model string and the Android version are compared only when both sides were read."""
    lines: list[str] = []
    if new is not None and stored is not None:
        _differs(lines, "screen.probed.model", stored.probed.model, new.probed.model)
        _differs(lines, "screen.probed.android", stored.probed.android, new.probed.android)
    was = {s.name: s for s in stored.screens} if stored is not None else {}
    now = {s.name: s for s in new.screens} if new is not None else {}
    for name in [*was, *(name for name in now if name not in was)]:
        at = f"screen.screens.{name}"
        if name not in was:
            lines.append(f"New {at}: {_screen_text(now[name])}")
        elif name not in now:
            lines.append(f"Gone {at}: {_screen_text(was[name])}")
        else:
            for each in _SCREEN_FIELDS:
                _differs(lines, f"{at}.{each}", _field_text(was[name], each), _field_text(now[name], each))
    if set(was) == set(now):
        _differs(lines, "screen.screens, in order", ", ".join(was), ", ".join(now))
    return lines


def _compare_controller(new: Controller | None, stored: Controller | None) -> list[str]:
    """One line for each slot, pad field and switch field that differs, `labels`, `probed.model` and `probed.android`."""
    if new is None or stored is None:
        if new is stored:
            return []
        block = new if new is not None else stored
        return [f"{'New' if stored is None else 'Gone'} controller: {', '.join(block.arrangements)}"]
    lines: list[str] = []

    def differs(path: str, old: Any, now: Any) -> None:
        _differs(lines, f"controller.{path}", old, now)

    differs("probed.model", stored.probed.model, new.probed.model)
    differs("probed.android", stored.probed.android, new.probed.android)
    differs("labels", stored.labels, new.labels)
    if stored.switch is not None and new.switch is not None:
        differs("switch.table", stored.switch.table, new.switch.table)
        differs("switch.key", stored.switch.key, new.switch.key)
        for name in ARRANGEMENTS:
            differs(f"switch.values.{name}", stored.switch.values[name], new.switch.values[name])
    elif new.switch is not None:
        lines.append(f"New controller.switch: {_switch_text(new.switch)}")
    elif stored.switch is not None:
        lines.append(f"Gone controller.switch: {_switch_text(stored.switch)}")
    for name in ARRANGEMENTS:
        old, now = stored.arrangements.get(name), new.arrangements.get(name)
        if old is None or now is None:
            if old is not None or now is not None:
                lines.append(f"{'New' if old is None else 'Gone'} controller.arrangements.{name}")
            continue
        for pad_field in ("name", "vendor", "product", "descriptor"):
            differs(f"arrangements.{name}.pad.{pad_field}", getattr(old.pad, pad_field), getattr(now.pad, pad_field))
        for slot in SLOTS:
            was, is_ = old.slots[slot], now.slots[slot]
            at = f"controller.arrangements.{name}.slots.{slot}"
            if was == is_:
                continue
            if was is None:
                lines.append(f"New {at}: {_signal_text(is_)}")
            elif is_ is None:
                lines.append(f"Gone {at}: {_signal_text(was)}")
            else:
                lines.append(f"Changed {at}: {_signal_text(was)} -> {_signal_text(is_)}")
    return lines

"""Reading a native size from source (docs/topics/scanning.md#native-sizes): one reader for the cores and the app
scanners, driven by a Frame, which says where each number is.

A number is given one of two ways. Read: the source spells it out, and a pattern finds it. Stated: the source works it
out as it runs, so the Frame states the value. Either names the lines it rests on, each a pattern that must match once:
a Stated one has to, a Read one where its own line doesn't show that the frame is that size. A system with no one size
has none, and PerGame names the lines that say so. A core's frame that goes by the core's own options names each in `at`,
with the value it was read at."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from functools import lru_cache

from reap.appdata import Key, Native, key_item
from reap.errors import ScanError
from reap.scan.apps.cpp import strip_comment
from reap.scan.tree import Tree

Pin = tuple[str, str]  # a file, and a regex searched in it with re.MULTILINE, // comments aside


@dataclass(frozen=True)
class Read:
    """A number the source spells out. `pattern` has one group, the number, or two for an aspect the source writes as a
    ratio (`20.0 / 19.0`). `rests_on` names the lines that show the frame has that size or shape, where its own doesn't."""

    file: str
    pattern: str
    rests_on: tuple[Pin, ...] = ()


@dataclass(frozen=True)
class Stated:
    """A number the source works out: the value, written as the arithmetic that gives it, and the lines it rests on."""

    value: float
    rests_on: tuple[Pin, ...]


@dataclass(frozen=True)
class Frame:
    width: Read | Stated
    height: Read | Stated
    aspect: Read | Stated
    at: dict[str, str] = field(default_factory=dict)  # a core's options it goes by, each with its default


@dataclass(frozen=True)
class PerGame:
    """No one size: each game has its own. `rests_on` names the lines that take it from the game, and `at` is a Frame's."""

    rests_on: tuple[Pin, ...]
    at: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Reading:
    """What was read, None for a PerGame, with the path:line of each number for the report. A stated one's, and a
    PerGame's, is the first of the lines it rests on. `at` is the Frame's or the PerGame's."""

    native: Native | None
    where: str
    at: dict[str, str] = field(default_factory=dict)


def read_natives(tree: Tree, frames: Mapping[str, Frame | PerGame]) -> dict[str, Reading]:
    """Each named frame's reading. The files are fetched in one go. A pattern that matches nothing is a ScanError naming
    the file, the frame and the pattern. So is a number's that gives two different numbers, or what isn't one, and a line's
    that matches two places."""
    if frames:
        tree.fetch(sorted({file for frame in frames.values() for file in _files(frame)}))
    return {name: _reading(tree, name, frame) for name, frame in frames.items()}


def read_native(tree: Tree, frame: Frame) -> tuple[Native | None, str]:
    """An app's 1x size, from the one Frame its scanner has, and where it was read."""
    reading = read_natives(tree, {"native": frame})["native"]
    return reading.native, reading.where


def at_defaults(keys: Iterable[Key], defaults: Mapping[tuple[str, ...], str], where: Mapping[str, str]) -> None:
    """An app's 1x size is the one at its own defaults. A setting the size depends on that no longer has the default it was
    read at, or is gone, is a ScanError: a report would say that the setting changed, and nothing of the size."""
    found = {key.key: key for key in keys}
    for name, default in defaults.items():
        key = found.get(name)
        if key is None or key.default != default:
            at = f"{where[key_item(key.file, key.key)]}: " if key else ""
            now = "it is gone" if key is None else "its default can't be read" if key.default is None else f"its default is {key.default}"
            raise ScanError(f"{at}the 1x size is the one with {'/'.join(name)} at {default}, and {now} now: read the size again, fix FRAME_AT, and the Frame if the size has moved")


def _files(frame: Frame | PerGame) -> set[str]:
    if isinstance(frame, PerGame):
        return {file for file, _pattern in frame.rests_on}
    files: set[str] = set()
    for number in (frame.width, frame.height, frame.aspect):
        files |= {file for file, _pattern in number.rests_on} | ({number.file} if isinstance(number, Read) else set())
    return files


def _reading(tree: Tree, name: str, frame: Frame | PerGame) -> Reading:
    if isinstance(frame, PerGame):
        return Reading(None, held(tree, name, frame.rests_on), frame.at)
    width, width_at = _value(tree, f"{name} width", frame.width)
    height, height_at = _value(tree, f"{name} height", frame.height)
    aspect, aspect_at = _value(tree, f"{name} aspect", frame.aspect)
    try:
        native = Native((_whole(width), _whole(height)), aspect)
    except ValueError as exc:
        raise ScanError(f"{name}: {exc}") from exc
    return Reading(native, ", ".join(dict.fromkeys((width_at, height_at, aspect_at))), frame.at)


def _value(tree: Tree, what: str, number: Read | Stated) -> tuple[float, str]:
    if isinstance(number, Stated):
        return number.value, held(tree, what, number.rests_on)
    text = _plain(tree.read(number.file))
    found = list(re.finditer(number.pattern, text, re.MULTILINE))
    if not found:
        raise ScanError(f"{number.file}: '{number.pattern}', which gives {what}, matches nothing")
    values = {tuple(_float(number, what, group) for group in match.groups()) for match in found}
    if len(values) > 1:
        raise ScanError(f"{number.file}: '{number.pattern}', which gives {what}, matches {len(values)} different numbers")
    numerator, denominator = (*values.pop(), 1.0)[:2]  # one group is the number itself, two are a ratio
    if not denominator:
        raise ScanError(f"{number.file}: {what} divides by 0")
    if number.rests_on:
        held(tree, what, number.rests_on)
    return numerator / denominator, _at(number.file, text, found[0].start(1))


def _float(number: Read, what: str, text: str) -> float:
    try:
        return float(text)
    except ValueError as exc:
        raise ScanError(f"{number.file}: '{number.pattern}', which gives {what}, matches {text!r}, not a number") from exc


def held(tree: Tree, what: str, pins: tuple[Pin, ...], fix: str = "read how the source works it out now, and fix its Frame or PerGame") -> str:
    """The first pin's path:line, once every pin matches. One that matches twice could hold by the line that doesn't count.
    `fix` is what a pin that matches nothing asks of the maintainer."""
    if not pins:
        raise ScanError(f"{what} names no line it rests on")
    first = ""
    for file, pattern in pins:
        text = _plain(tree.read(file))
        found = list(re.finditer(pattern, text, re.MULTILINE))
        if len(found) > 1:
            raise ScanError(f"{file}: '{pattern}', which {what} rests on, matches {len(found)} places: start it at the function or the branch that runs")
        if not found:
            raise ScanError(f"{file}: '{pattern}', which {what} rests on, matches nothing: {fix}")
        first = first or _at(file, text, found[0].end() - len(found[0][0].lstrip()))  # a `^\s*` can start on a blank line above
    return first


def _whole(value: float) -> float:
    return int(value) if float(value).is_integer() else value  # Native refuses what isn't whole


def _at(file: str, text: str, start: int) -> str:
    return f"{file}:{text.count(chr(10), 0, start) + 1}"


@lru_cache(maxsize=16)  # a Frame's numbers often share a file
def _plain(text: str) -> str:
    """The text without its // comments or the spaces at the ends of its lines, each line still at its number."""
    return "\n".join(strip_comment(line).rstrip() for line in text.splitlines())

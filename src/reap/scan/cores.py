"""A libretro core's facts: its library_name, the frame it draws each system at and its own options, read from the core's
source at the head of the branch the libretro buildbot builds it from (docs/topics/scanning.md#cores).

RetroArch names a core's config, remap and options folders after the library_name the core sets in
retro_get_system_info, and only the core's source says what it is. One reader serves every core, driven by the core's
Spec: the file that holds retro_get_system_info, and where the name's value lives when the assignment doesn't spell it
out: a macro read from another file, or a value the build passes with -D. reap.scan.apps.native reads the frames, and
reap.scan.coreoptions the options, or reap.scan.assembled those of a core that puts its list together as it runs. The
Specs are in reap.scan.corespecs: the names' were seeded from the earlier project's facts and checked against each
repository. A missing file, a macro that matches nothing, or a line that matches nothing or two places is a ScanError
naming it, fixed in the Spec (docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import json
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from typing import Any

from reap.appdata import CoreFrame, CoreMapping, CoreOption, Setting, StoredCore, core_mapping_problems, option_json
from reap.errors import ScanError
from reap.scan.apps.cpp import find, strip_comment
from reap.scan.apps.native import Reading
from reap.scan.assembled import read_assembled
from reap.scan.compare import Report, _count, native_diff, native_text
from reap.scan.coreoptions import OptionsReading, read_options
from reap.scan.corespecs import SPECS, Spec
from reap.scan.gitcache import GitCache
from reap.scan.release import Release
from reap.scan.tree import Tree

FUNCTION = "retro_get_system_info"
_ASSIGNMENT = re.compile(r"library_name\s*=\s*(.+?)\s*;")
_TOKEN = re.compile(r'\s*(?:"([^"\\]*)"|([A-Za-z_]\w*))')  # a literal with no escape in it, or an identifier


def newest(cache: GitCache, spec: Spec) -> Release:
    """The head of the branch the buildbot builds the core from: cores come from its nightlies and have no releases."""
    return Release(spec.branch, f"refs/heads/{spec.branch}", cache.branch(spec.repository, spec.branch))


def library_name(tree: Tree, spec: Spec) -> tuple[str, str]:
    """The core's library_name and the path:line of its assignment, the first `library_name = …;` from the line
    holding retro_get_system_info on, comments aside. A right-hand side that is one identifier or a call (such as
    stella.getCoreName()) is the Spec's macro's value when it has one. Otherwise it is literals and identifiers,
    concatenated as C joins adjacent literals, each identifier the Spec's defines' value, else a same-file
    `#define <identifier> "…"`'s; with a macro given, it may hold no identifier, since the macro gives a whole name.
    What none of those gives is a ScanError naming the line and its text."""
    text = tree.read(spec.file)
    lines = text.splitlines()
    start = find(lines, FUNCTION, spec.file, "the core's source")
    for number in range(start, len(lines) + 1):
        assignment = _ASSIGNMENT.search(strip_comment(lines[number - 1]))
        if assignment:
            break
    else:
        raise ScanError(f"{spec.file}: no library_name assignment after {FUNCTION} (line {start})")
    where, rhs = f"{spec.file}:{number}", assignment.group(1)
    tokens = _tokens(rhs)
    lone = tokens is None or (len(tokens) == 1 and tokens[0][0] is None)  # a call, or one identifier
    if spec.macro is not None and lone:
        name = _macro(tree, spec, where)
    elif spec.macro is not None and any(identifier is not None for _literal, identifier in tokens):
        raise ScanError(f"{where}: library_name is {rhs!r}, which this scanner can't read: the Spec's macro gives a lone identifier's or a call's value")
    elif tokens is None:
        name = None
    else:
        parts = [literal if literal is not None else _identifier(text, spec, identifier) for literal, identifier in tokens]
        name = None if None in parts else "".join(parts)
    if name is None:
        raise ScanError(f"{where}: library_name is {rhs!r}, which this scanner can't read")
    if not name:
        raise ScanError(f"{where}: library_name is empty")
    return name, where


def _tokens(rhs: str) -> list[tuple[str | None, str | None]] | None:
    """The right-hand side as (literal, identifier) pairs, one of each pair set; None when it isn't only those."""
    tokens, at = [], 0
    while at < len(rhs):
        token = _TOKEN.match(rhs, at)
        if token is None:
            return None
        tokens.append(token.groups())
        at = token.end()
    return tokens


def _identifier(text: str, spec: Spec, identifier: str) -> str | None:
    """An identifier's value: the build's -D (the Spec's defines) first, else the file's own #define."""
    if identifier in spec.defines:
        return spec.defines[identifier]
    return _defined(text, identifier)


def _defined(text: str, identifier: str) -> str | None:
    """The value of the file's `#define <identifier> "…"`, a whole line holding one literal and at most a // comment.
    None when the file doesn't define it, defines it any other way (`"Beetle " MODULE`), or defines it to two values
    under #ifs: which one the build takes isn't the reader's to guess. A commented-out define isn't one."""
    name = re.escape(identifier)
    values = set()
    for line in re.findall(rf"^[ \t]*#[ \t]*define[ \t]+{name}\b.*$", text, re.MULTILINE):
        literal = re.fullmatch(rf'\s*#\s*define\s+{name}\s+"([^"\\]*)"\s*(?://.*)?', line)
        if literal is None:
            return None
        values.add(literal.group(1))
    return values.pop() if len(values) == 1 else None


def _macro(tree: Tree, spec: Spec, where: str) -> str:
    file, pattern = spec.macro
    found = re.search(pattern, tree.read(file), re.MULTILINE)
    if found is None:
        raise ScanError(f"{file}: the Spec's macro '{pattern}' matches nothing; it reads {where}'s library_name")
    return found.group(1)


def _json(value: str | dict[str, str] | None) -> str:
    return json.dumps(value, ensure_ascii=False)


def options(tree: Tree, spec: Spec) -> OptionsReading | None:
    """The core's own options, or None for a core whose Spec says no reader reads them yet."""
    if spec.options is None:
        return None
    return (read_assembled if spec.options.assembled else read_options)(tree, spec.options)


def off_default(core: str, natives: Mapping[str, Reading], read: OptionsReading | None) -> list[str]:
    """What is wrong with the options the frames were read at, one line for each option: each has to be at its default. With another
    the core draws another size than the Spec says, and nothing else would show it. An option or a value that has gone is Broken
    (`gone_from_frames`), not a problem of the scanner's."""
    options = read.options if read is not None else {}
    return [
        f"{_drawn(core, drawn, key, value)}, and its default is {_json(options[key].default)} now ({read.where[key]}): {_READ_AGAIN}"
        for (key, value), drawn in _read_at(natives) if key in options and _has(options, key, value) and options[key].default != value
    ]


_READ_AGAIN = "read the size again, and fix its Frame and the Frame's `at`"


def _read_at(natives: Mapping[str, Reading]) -> list[tuple[tuple[str, str], list[str]]]:
    """Each option a frame was read at, with its value there, and the systems whose frames were."""
    systems: dict[tuple[str, str], list[str]] = {}
    for system, reading in natives.items():
        for option in reading.at.items():
            systems.setdefault(option, []).append(system)
    return sorted(systems.items())


def _drawn(core: str, systems: list[str], key: str, value: str) -> str:
    return f"the size {core} draws {', '.join(sorted(systems))} at is the one with {key} at {_json(value)}"


def _has(options: Mapping[str, CoreOption], key: str, value: Any) -> bool:
    return key in options and options[key].choice(value) is not None


@dataclass(frozen=True)
class BuiltIn:
    """A built-in value of an option, as defaults.yaml or a built-in profile gives it: `where` it is, the option's `key`, and whether it's
    for a system, which may run on another core."""

    where: str
    key: str
    value: Any
    of_a_system: bool = False


def gone_from_frames(core: str, natives: Mapping[str, Reading], read: OptionsReading | None) -> list[str]:
    """Each option a frame was read at that the core no longer has, or no longer with that choice: Broken, one line each."""
    options = read.options if read is not None else {}
    return [
        f"{_drawn(core, drawn, key, value)}, and {'it has no such choice' if key in options else 'the core has no such option'} now: {_READ_AGAIN}"
        for (key, value), drawn in _read_at(natives) if not _has(options, key, value)
    ]


def broken(
    stored: StoredCore | None, natives: Mapping[str, Reading], read: OptionsReading | None, mapping: CoreMapping | None,
    settings: Mapping[str, Setting], built_in: Collection[BuiltIn],
) -> list[str]:
    """What is wrong with what else reap's own data uses of the core's options, against the ones just `read`: its mapping, with the
    frames in `natives`, and the built-in values."""
    options = read.options if read is not None else {}
    before = (stored.options if stored is not None else None) or {}
    lines = []
    if mapping is not None:
        frames = {system: CoreFrame(reading.native, reading.at) for system, reading in natives.items()}
        lines += [f"{mapping.core}.yaml: {problem}" for problem in core_mapping_problems(mapping, options, frames, settings)]
    for use in built_in:
        if use.of_a_system and use.key not in options and use.key not in before:  # another core's
            continue
        if not _has(options, use.key, use.value):
            lines.append(f"{use.where}: {use.key} {f'has no choice {_json(use.value)}' if use.key in options else 'is gone'}")
    return lines


@dataclass
class CoreReport(Report):
    """A core's report: against the stored facts' commit, since a branch's name stays while its head moves. `notes` are
    lines that report no change: options that aren't read, and declared defaults RetroArch can't use."""

    name: str = ""
    options: int = 0
    notes: list[str] = field(default_factory=list)

    def _against(self) -> str:
        return f"the stored facts ({self.against[:7]})" if self.against else "no stored facts"

    def _nothing_stored(self) -> str:
        counts = [_count(number, word) for number, word in ((self.systems, "system"), (self.options, "option")) if number]
        if not counts:
            return f"No stored facts yet: library_name {_json(self.name)}. Accept to store it."
        return f"No stored facts yet: library_name {_json(self.name)}, with {' and '.join(counts)}. Accept to store them."

    def render(self) -> str:
        return "\n".join([super().render(), *(f"  {note}" for note in self.notes)])


def compare(
    core: str, release: Release, stored: StoredCore | None, name: str, where: str, natives: Mapping[str, Reading] | None,
    read: OptionsReading | None = None,
) -> CoreReport:
    """The name, the frames and the options read at the branch's head against the stored ones. A difference is New, Gone or
    Changed: reap goes by the stored facts until the new ones are accepted. What reap's own data uses and has gone is
    for `broken` and `gone_from_frames` to say. `natives` or `read` is None where they can't be read, or no reader reads them: nothing is said of those."""
    report = CoreReport(
        core, release.name, release.commit, stored.source.commit if stored else None, systems=len(natives or {}), name=name, options=len(read.options) if read else 0,
    )
    if read is not None and read.first_choice:
        report.notes.append(
            f"{_count(len(read.first_choice), 'option')} declared with a default that is none of the choices, or none, so RetroArch starts at the first: {', '.join(read.first_choice)}"
        )
    if stored is None:
        return report
    if stored.library_name != name:
        report.changed.append(f"library_name: {_json(stored.library_name)} -> {_json(name)} ({where})")
    if natives is not None:
        _compare_natives(report, stored, natives)
    if read is not None:
        _compare_options(report, stored, read)
    return report


def _compare_natives(report: CoreReport, stored: StoredCore, natives: Mapping[str, Reading]) -> None:
    for system in sorted(natives.keys() - stored.native.keys()):
        report.new.append(f"native {system}: {_frame_text(natives[system])} ({natives[system].where})")
    for system in sorted(stored.native.keys() - natives.keys()):
        report.gone.append(f"native {system} (was {_frame_text(stored.native[system])})")
    for system in sorted(natives.keys() & stored.native.keys()):
        before, now = stored.native[system], natives[system]
        differs = [native_diff(before.native, now.native)] if before.native != now.native else []
        if before.at != now.at:
            differs.append(f"at {_at(before.at)} -> {_at(now.at)}")
        if differs:
            report.changed.append(f"native {system}: {', '.join(differs)} ({now.where})")


def _at(options: Mapping[str, str]) -> str:
    return _json(dict(sorted(options.items())))


def _frame_text(frame: CoreFrame | Reading) -> str:
    return native_text(frame.native) + (f", at {_at(frame.at)}" if frame.at else "")


def _compare_options(report: CoreReport, facts: StoredCore, read: OptionsReading) -> None:
    stored = facts.options
    if stored is None:
        report.changed.append(f"options: none stored -> {_count(len(read.options), 'option')} ({next(iter(read.where.values()))})")
        return
    for key in sorted(read.options.keys() - stored.keys()):
        report.new.append(f"option {key}: {_json(option_json(read.options[key]))} ({read.where[key]})")
    for key in sorted(stored.keys() - read.options.keys()):
        report.gone.append(f"option {key} (was {_json(stored[key].label)})")
    for key in sorted(read.options.keys() & stored.keys()):
        old, new = stored[key], read.options[key]
        before, now = option_json(old), option_json(new)
        fields = [f"{name} {_json(before.get(name))} -> {_json(now.get(name))}" for name in ("label", "default", "open") if before.get(name) != now.get(name)]
        if old.values != new.values:
            fields.append(_choices_diff(dict(old.values), dict(new.values)))
        if fields:
            report.changed.append(f"option {key}: {', '.join(fields)} ({read.where[key]})")
    for pattern in sorted(read.made_keys.keys() | facts.made_keys.keys()):
        old, new = facts.made_keys.get(pattern), read.made_keys.get(pattern)
        if old is None:
            report.new.append(f"keys {pattern}, one for {new}")
        elif new is None:
            report.gone.append(f"keys {pattern} (was one for {old})")
        elif old != new:
            report.changed.append(f"keys {pattern}: one for {old} -> one for {new}")


def _choices_diff(before: dict[str, str | None], now: dict[str, str | None]) -> str:
    """What differs between two lists of choices, which may run to a hundred each."""
    parts = [f"{word} {', '.join(map(_json, found))}" for word, found in (
        ("new", [value for value in now if value not in before]), ("gone", [value for value in before if value not in now]),
    ) if found]
    parts += [f"{_json(value)} labelled {_json(before[value])} -> {_json(now[value])}" for value in now if value in before and before[value] != now[value]]
    return f"values {'; '.join(parts) or 'in another order'}"

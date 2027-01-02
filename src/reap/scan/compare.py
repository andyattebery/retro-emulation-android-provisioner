"""Comparing a scan with the stored scan (docs/topics/scanning.md#the-app-scan)."""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from typing import Any

from reap.appdata import (
    Input, Key, Native, Place, Scan, StoredScan, Themes, dump_stored, input_json, key_item, key_json, place_item, place_json, system_item,
    system_json, theme_item, theme_json, themes_json,
)


@dataclass
class Report:
    """A scan's report, in scanning.md's sections. `against` names what was stored, None when nothing was. The cores'
    report (reap.scan.cores) words its header and its nothing-stored line in its own _against and _nothing_stored, and
    the shader facts' (reap.scan.shaderpack) its whole first line, in _header."""

    app: str
    release: str
    commit: str
    against: str | None
    keys: int = 0
    places: int = 0
    systems: int = 0
    problems: list[str] = field(default_factory=list)
    broken: list[str] = field(default_factory=list)
    new: list[str] = field(default_factory=list)
    gone: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return bool(self.problems or self.broken)

    def _against(self) -> str:
        return f"the stored scan ({self.against})" if self.against else "no stored scan"

    def _nothing_stored(self) -> str:
        """The report's one line when nothing is stored yet and nothing is wrong."""
        systems = f", with {_count(self.systems, 'system')}" if self.systems else ""
        return f"No stored scan yet: {_count(self.keys, 'key')} in {_count(self.places, 'place')}{systems}. Accept to store them."

    def _header(self) -> str:
        return f"{self.app} {self.release} ({self.commit[:7]}) against {self._against()}"

    def render(self) -> str:
        lines = [self._header()]
        for title, items in (
            ("Scanner problem", self.problems),
            ("Broken", self.broken),
            ("New", self.new),
            ("Gone", self.gone),
            ("Changed", self.changed),
        ):
            if items:
                lines.append(f"  {title} ({len(items)}):")
                lines += [f"    {item}" for item in items]
        if len(lines) == 1:
            lines.append(f"  {self._nothing_stored()}" if self.against is None else "  No change.")
        return "\n".join(lines)


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _input(value: Input | None) -> dict[str, Any] | None:
    return input_json(value) if value else None


def _at(scan: Scan, item: str) -> str:
    where = scan.where.get(item)
    return f" ({where})" if where else ""


def _key_diff(before: Key, after: Key) -> str:
    old, new = key_json(before), key_json(after)
    fields = ("type", "default", "values", "values_from", "written_as", "held_as", "scale", "label", "menu_path", "secret", "saved", "per_game", "list")
    return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))


def _place_diff(before: Place, after: Place) -> str:
    old, new = place_json(before), place_json(after)
    fields = ("kind", "purpose", "format", "keys_from", "takes", "keeps_foreign", "made", "scope", "layering", "at", "moved_by", "marker", "holds", "carries", "written", "read", "turns_off")
    return ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in fields if old.get(name) != new.get(name))


def native_text(native: Native | None) -> str:
    return "null" if native is None else f"size {list(native.size)}, aspect {native.aspect}"


def native_diff(before: Native | None, after: Native | None) -> str:
    if before is None or after is None:
        return f"{native_text(before)} -> {native_text(after)}"
    return ", ".join(
        f"{name} {_json(old)} -> {_json(new)}"
        for name, old, new in (("size", list(before.size), list(after.size)), ("aspect", before.aspect, after.aspect))
        if old != new
    )


def _compare_themes(report: Report, before: Themes | None, after: Themes | None, scan: Scan, was: str) -> None:
    """What the source says of the frontend's themes, a line for each field, and each theme in it New, Gone or Changed."""
    old, new = themes_json(before) if before else {}, themes_json(after) if after else {}
    if diff := ", ".join(f"{name} {_json(old.get(name))} -> {_json(new.get(name))}" for name in {**old, **new} if old.get(name) != new.get(name)):
        report.changed.append(f"themes: {diff}{_at(scan, 'themes')}")
    old_themes, new_themes = before.bundled if before else {}, after.bundled if after else {}
    report.new += [f"{theme_item(name)}{_at(scan, theme_item(name))}" for name in sorted(new_themes.keys() - old_themes.keys())]
    report.gone += [f"{theme_item(name)} {was}" for name in sorted(old_themes.keys() - new_themes.keys())]
    for name in sorted(old_themes.keys() & new_themes.keys()):
        one, other = theme_json(old_themes[name]), theme_json(new_themes[name])
        if diff := ", ".join(f"{field} {_json(one[field])} -> {_json(other[field])}" for field in one if one[field] != other[field]):
            report.changed.append(f"{theme_item(name)}: {diff}{_at(scan, theme_item(name))}")


def compare(
    app: str, release: str, commit: str, stored: StoredScan | None, scan: Scan, uses: set[tuple[str, tuple[str, ...]]],
    shows: set[tuple[str, tuple[str, ...]]] | frozenset[tuple[str, tuple[str, ...]]] = frozenset(),
) -> Report:
    """What changed between the stored scan and a new scan. A gone key that a mapping uses is Broken, and with
    no stored scan, so is a used key the new scan lacks. So is one of `shows`, which a mapping sends you to by its label,
    its menu_path and its values' labels, that has lost any of them."""
    if stored is None:
        report = Report(app, release, commit, None, keys=len(scan.facts.keys), places=len(scan.facts.places), systems=len(scan.facts.systems or {}))
        for file, key in sorted(uses - {(s.file, s.key) for s in scan.facts.keys}):
            report.broken.append(f"{key_item(file, key)} (not in {release}): a mapping uses it")
        return report
    report = Report(app, release, commit, stored.source.release)
    was = f"(was in {stored.source.release})"
    old = {(s.file, s.key): s for s in stored.facts.keys}
    new = {(s.file, s.key): s for s in scan.facts.keys}
    for file, key in sorted(new.keys() - old.keys()):
        report.new.append(f"{key_item(file, key)}{_at(scan, key_item(file, key))}")
    for file, key in sorted(old.keys() - new.keys()):
        line = f"{key_item(file, key)} {was}"
        if (file, key) in uses:
            report.broken.append(f"{line}: a mapping uses it")
        else:
            report.gone.append(line)
    for file, key in sorted(old.keys() & new.keys()):
        diff = _key_diff(old[file, key], new[file, key])
        before, after = old[file, key], new[file, key]
        lost = [name for name in ("label", "menu_path", "values") if getattr(before, name) is not None and getattr(after, name) is None]
        if (file, key) in shows and lost:
            report.broken.append(f"{key_item(file, key)} lost its {' and '.join(lost)} {was}: a mapping sends you to it")
        elif diff:
            report.changed.append(f"{key_item(file, key)}: {diff}{_at(scan, key_item(file, key))}")
    old_places, new_places = stored.facts.places, scan.facts.places
    for name in sorted(new_places.keys() - old_places.keys()):
        report.new.append(f"{place_item(name)}{_at(scan, place_item(name))}")
    for name in sorted(old_places.keys() - new_places.keys()):
        report.gone.append(f"{place_item(name)} {was}")
    for name in sorted(old_places.keys() & new_places.keys()):
        diff = _place_diff(old_places[name], new_places[name])
        if diff:
            report.changed.append(f"{place_item(name)}: {diff}{_at(scan, place_item(name))}")
    old_systems, new_systems = stored.facts.systems or {}, scan.facts.systems or {}
    for name in sorted(new_systems.keys() - old_systems.keys()):
        report.new.append(f"{system_item(name)}{_at(scan, system_item(name))}")
    for name in sorted(old_systems.keys() - new_systems.keys()):
        report.gone.append(f"{system_item(name)} {was}")
    for name in sorted(old_systems.keys() & new_systems.keys()):
        before, after = system_json(old_systems[name]), system_json(new_systems[name])
        if before != after:
            report.changed.append(f"{system_item(name)}: {_json(before)} -> {_json(after)}{_at(scan, system_item(name))}")
    _compare_themes(report, stored.facts.themes, scan.facts.themes, scan, was)
    if stored.facts.build != scan.facts.build:
        fields = ", ".join(
            f"{name} {_json(getattr(stored.facts.build, name))} -> {_json(getattr(scan.facts.build, name))}"
            for name in ("package", "flavor", "target_sdk")
            if getattr(stored.facts.build, name) != getattr(scan.facts.build, name)
        )
        report.changed.append(f"build: {fields}{_at(scan, 'build')}")
    if stored.facts.version != scan.facts.version:
        report.changed.append(f"version: {_json(stored.facts.version)} -> {_json(scan.facts.version)}{_at(scan, 'version')}")
    if stored.facts.input != scan.facts.input:
        report.changed.append(f"input: {_json(_input(stored.facts.input))} -> {_json(_input(scan.facts.input))}{_at(scan, 'input')}")
    if stored.facts.native != scan.facts.native:
        report.changed.append(f"native: {native_diff(stored.facts.native, scan.facts.native)}{_at(scan, 'native')}")
    return report


def reproduce(stored: StoredScan, scan: Scan) -> list[str]:
    """How the text `accept` would write for this scan differs from the stored scan, as a unified diff. Empty
    when a scan of the reviewed commit reproduces the stored scan exactly."""
    before = dump_stored(stored).split("\n")
    after = dump_stored(StoredScan(stored.app, stored.source, scan.facts)).split("\n")
    return list(difflib.unified_diff(before, after, "stored", "scanned", n=0, lineterm=""))

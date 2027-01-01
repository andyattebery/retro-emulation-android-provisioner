"""The theme a frontend is to use, `apps.<app>.theme` (docs/topics/writing.md#a-frontends-theme), for the settings step: found in the
folders the app keeps themes in, its choices checked against what it declares, and its keys wanted only once it is there, since a
frontend replaces the name of a theme it can't find. Which keys, folders and file is the mapping's `theme` block's to say."""

from __future__ import annotations

from dataclasses import dataclass, replace

from reap.appdata import THEME_CHOICES, Theme, ThemeKeys, UnreadableTheme, read_capabilities
from reap.errors import DeviceError
from reap.settings.files import FileWork, Reads, _listing
from reap.settings.wanted import Instruction, KeyChange, Note

_LABEL = "theme."  # what a change to one of the theme's keys is labelled with, before the config's word for it


@dataclass(frozen=True)
class _Found:
    """A theme the app has: its folder's name, as it is spelled there, and what it declares."""

    name: str
    theme: Theme


@dataclass
class ThemeWanted:
    """What comes of `apps.<app>.theme` on this device: the keys to write, or what is yours to do and a note; and what is wrong."""

    items: list[KeyChange | Instruction | Note]
    problems: list[str]


def _in_folders(reads: Reads, keys: ThemeKeys, name: str) -> str | None:
    """The folder of the theme called `name`, in any case, in the first of the app's places that has one. A folder that lacks the file
    that describes a theme isn't one: a download that was cut short, say."""
    for place in keys.folders:
        folder = reads.located(place).path
        if folder is None or not reads.exists(folder):
            continue
        for each in _listing(reads.dev, folder):
            if each.casefold() == name.casefold() and reads.exists(f"{folder}/{each}/{keys.describes}"):
                return f"{folder}/{each}"
    return None


def _find(reads: Reads, keys: ThemeKeys, name: str) -> _Found | None:
    """The theme as the app would load it: a copy in one of its folders, else the one it ships. None where it has neither."""
    themes = reads.facts.themes
    folder = _in_folders(reads, keys, name)
    if folder is not None:
        text = reads.dev.read(f"{folder}/{keys.describes}").decode("utf-8-sig", errors="replace")
        try:
            return _Found(folder.rsplit("/", 1)[-1], read_capabilities(text, themes.words))
        except UnreadableTheme as exc:
            raise UnreadableTheme(f"{folder}/{keys.describes}: {exc}") from exc
    if name.casefold() == themes.fallback.casefold():
        return _Found(themes.fallback, themes.bundled[themes.fallback])
    return None


def _no_such(app: str, found: _Found, choice: str, value: str, takes: tuple[str, ...]) -> str:
    """What is wrong with a choice the theme doesn't take, with the names it does."""
    what = choice.replace("_", " ")
    listed = f"it has: {', '.join(takes)}" if takes else "it has none to choose from"
    if found.theme.holds_back(choice, value):
        return f"{app}: {found.name} keeps its {what} '{value}' for itself, so it can't be chosen; {listed}"
    return f"{app}: {found.name} has no {what} '{value}'; {listed}"


def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str]) -> ThemeWanted:
    """`given` is the config's `apps.<app>.theme`, checked by its form as it loaded."""
    app, line = reads.app, f"apps.{reads.app}.theme"
    if "name" not in given:
        return ThemeWanted([], [])
    try:
        found = _find(reads, keys, given["name"])
    except (DeviceError, UnreadableTheme) as exc:
        return ThemeWanted([], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"])
    if found is None:
        name = given["name"]
        get = Instruction("theme", f"theme: {keys.by_hand}: download {name}", repeats=True)
        return ThemeWanted([get, Note(f"{app}: its theme's settings wait for {name} to be on the device")], [])
    wanted = ThemeWanted([KeyChange(keys.file, keys.name, found.name, f"{_LABEL}name", why=line)], [])
    for choice in [choice for choice in THEME_CHOICES if choice in given]:
        takes = found.theme.takes(choice, reads.facts.themes.words)
        if given[choice] in takes:
            wanted.items.append(KeyChange(keys.file, keys.choices[choice], given[choice], f"{_LABEL}{choice}", why=line))
        else:
            wanted.problems.append(_no_such(app, found, choice, given[choice], takes))
    return wanted


def only_planned(files: list[FileWork], planned: list[FileWork]) -> tuple[list[FileWork], list[str]]:
    """`files` without each of the theme's keys that `plan` didn't list, and what those are: a theme can arrive, or be updated, between
    the two, and you see every change before it is made."""
    listed = {(change.file, change.key) for file in planned for change in file.changes}
    late = [change for file in files for change in file.changes if change.label.startswith(_LABEL) and (change.file, change.key) not in listed]
    if not late:
        return files, []
    kept = [replace(file, changes=[change for change in file.changes if change not in late]) for file in files]
    return [file for file in kept if file.changes], [f"{change.file} {'/'.join(change.key)}" for change in late]

"""The theme a frontend is to use, `apps.<app>.theme` (docs/topics/writing.md#a-frontends-theme), for the settings step: found in the
folders the app keeps themes in, or in your workspace, or in the app's own list of themes (reap.themelist), from where it is copied
(reap.settings.theme_copy); its choices checked against what it
declares; and its keys written only once it is there, since a frontend replaces the name of a theme it can't find. Which keys, folders and
file is the mapping's `theme` block's to say."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from reap.appdata import THEME_CHOICES, Theme, ThemeKeys, UnreadableTheme, read_capabilities
from reap.device.staged import STAGED
from reap.errors import DeviceError, ThemeError
from reap.settings.files import FileWork, Reads, ThemeCopy, _listing
from reap.settings.theme_copy import CantCopy, on_computer, place_for, theme_copy
from reap.settings.wanted import Instruction, KeyChange, Note
from reap.themelist import ThemeList, holds

_LABEL = "theme."  # what a change to one of the theme's keys is labelled with, before the config's word for it


@dataclass(frozen=True)
class _Found:
    """A theme the app has: its folder's name, as it is spelled there, and what it declares."""

    name: str
    theme: Theme


@dataclass
class ThemeWanted:
    """What comes of `apps.<app>.theme` on this device: the keys to write, or what is yours to do and a note; what is wrong; and the theme to
    copy first, when it is on this computer and not on the device."""

    items: list[KeyChange | Instruction | Note]
    problems: list[str]
    missing: bool
    copy: ThemeCopy | None = None


def named_keys(keys: ThemeKeys, given: dict[str, str]) -> list[tuple[str, ...]]:
    """The keys that the config's `apps.<app>.theme` has a line for."""
    return [key for line, key in (("name", keys.name), *keys.choices.items()) if line in given]


def _in_folders(reads: Reads, keys: ThemeKeys, name: str) -> str | None:
    """The folder of the theme called `name`, in any case, in the first of the app's places that has one. A folder that lacks the file
    that describes a theme isn't one: a download that was cut short, say."""
    for place in keys.folders if not name.endswith(STAGED) else ():  # a stopped copy's is no theme
        folder = reads.located(place).path
        if folder is None or not reads.exists(folder):
            continue
        for each in _listing(reads.dev, folder):
            if each.casefold() == name.casefold() and reads.exists(f"{folder}/{each}/{keys.describes}"):
                return f"{folder}/{each}"
    return None


def _declared(reads: Reads, path: str, data: bytes) -> Theme:
    """What the theme's file at `path` declares."""
    try:
        return read_capabilities(data.decode("utf-8-sig", errors="replace"), reads.facts.themes.words)
    except UnreadableTheme as exc:
        raise UnreadableTheme(f"{path}: {exc}") from exc


def _find(reads: Reads, keys: ThemeKeys, name: str) -> _Found | None:
    """The theme as the app would load it: a copy in one of its folders, else the one it ships. None where it has neither."""
    themes = reads.facts.themes
    folder = _in_folders(reads, keys, name)
    if folder is not None:
        path = f"{folder}/{keys.describes}"
        return _Found(folder.rsplit("/", 1)[-1], _declared(reads, path, reads.dev.read(path)))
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


def theme_wanted(
    reads: Reads, keys: ThemeKeys, given: dict[str, str], themes: Path, lists: ThemeList, picking: str | None, planning: bool,
) -> ThemeWanted:
    """`given` is the config's `apps.<app>.theme`, checked by its form as it loaded; `themes` the folder you keep themes in; `lists` the
    frontends' own lists of themes; `picking` the folder that is still to be picked as the app's data folder, if any; and `planning` is False in `apply`, which downloads nothing."""
    app, line = reads.app, f"apps.{reads.app}.theme"
    if "name" not in given:
        return ThemeWanted([], [], missing=False)
    name, source, fetched, no_theme, missing = given["name"], None, None, [], False
    waiting = Note(f"{app}: its theme's settings wait for {name} to be on the device")
    try:
        found = _find(reads, keys, name)
        missing = found is None
        if missing:
            yours = on_computer(themes, name)
            source = next((folder for folder in yours if holds(folder, keys.describes)), None)
            if source is None:
                no_theme = [Note(f"{app}: {folder} has no {keys.describes} at its top, so it isn't copied: it is no theme to {app}") for folder in yours]
            listed = lists.find(app, reads.facts.themes.list_, name, keys.describes) if source is None else None
            if listed is not None:
                source = listed.folder
                if source is None:  # a download can be hundreds of MB, so only for a copy that can be made
                    if place_for(reads, keys, listed.name, picking) is None:
                        return ThemeWanted([waiting, *no_theme], [], missing=missing)
                    try:
                        source, fetched = lists.download(app, listed, keys.describes, planning)
                    except ThemeError as exc:
                        raise ThemeError(f"{exc}. Or get it in {app}: {keys.by_hand}") from exc
            if source is not None:
                path = source / keys.describes
                try:
                    found = _Found(source.name, _declared(reads, str(path), path.read_bytes()))
                except UnreadableTheme as exc:
                    raise exc if listed is None else UnreadableTheme(f"{exc}; remove that folder, and reap downloads it again") from exc
    except ThemeError as exc:
        return ThemeWanted([*no_theme], [f"{app}: {exc}"], missing=missing)
    except CantCopy as exc:
        return ThemeWanted([*no_theme], [f"{app}: {name} {exc}"], missing=missing)
    except (DeviceError, UnreadableTheme, OSError) as exc:
        return ThemeWanted([*no_theme], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"], missing=missing)
    if found is None:
        get = Instruction("theme", f"theme: {keys.by_hand}: download {name}", repeats=True)
        proper = lists.titled(reads.facts.themes.list_, name)
        said = f"has '{name}' as {proper}, which is the name to write" if proper else (
            f"has no theme {name}: check the name, which is its folder's, or put that folder in themes/ in your workspace")
        return ThemeWanted([get, waiting, Note(f"{app}: its theme list {said}"), *no_theme], [], missing=missing)
    wanted = ThemeWanted([KeyChange(keys.file, keys.name, found.name, f"{_LABEL}name", why=line)], [], missing=missing)
    for choice in [choice for choice in THEME_CHOICES if choice in given]:
        takes = found.theme.takes(choice, reads.facts.themes.words)
        if given[choice] in takes:
            wanted.items.append(KeyChange(keys.file, keys.choices[choice], given[choice], f"{_LABEL}{choice}", why=line))
        else:
            wanted.problems.append(_no_such(app, found, choice, given[choice], takes))
    if source is None:
        return wanted
    try:
        wanted.copy = theme_copy(reads, keys, source, picking)
        if wanted.copy is not None:
            wanted.copy = replace(wanted.copy, fetched=fetched)
    except (CantCopy, DeviceError, OSError) as exc:
        return ThemeWanted([*no_theme], [f"{app}: {source.name} {exc}" if isinstance(exc, CantCopy) else f"{app}: {source.name} can't be copied: {exc}"], missing=missing)
    if picking is not None and reads.document(keys.file) is not None:
        wanted.items = [waiting]  # the file there is the one in the folder the app is to leave
    wanted.items += no_theme
    return wanted


def without_theme(files: list[FileWork]) -> list[FileWork]:
    """`files` without the theme's keys, for a theme that isn't there after all."""
    kept = [replace(file, changes=[change for change in file.changes if not change.label.startswith(_LABEL)]) for file in files]
    return [file for file in kept if file.changes or file.whole is not None]


def only_planned(files: list[FileWork], planned: list[FileWork]) -> tuple[list[FileWork], list[str]]:
    """`files` without each of the theme's keys that `plan` didn't list, and what those are: a theme can arrive, or be updated, between
    the two, and you see every change before it is made."""
    listed = {(change.file, change.key) for file in planned for change in file.changes}
    late = [change for file in files for change in file.changes if change.label.startswith(_LABEL) and (change.file, change.key) not in listed]
    if not late:
        return files, []
    kept = [replace(file, changes=[change for change in file.changes if change not in late]) for file in files]
    return [file for file in kept if file.changes], [f"{change.file} {'/'.join(change.key)}" for change in late]

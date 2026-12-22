"""Your system files (BIOS, firmware and disk images), and how each reaches the app that needs it
(docs/topics/writing.md#system-files), for the settings step. They are in `folders.system_files`, a folder for each
system, and the app's mapping says whose each of its places takes. Some apps only take them from inside the app, which
is an instruction; and `plan` warns when a system's games won't start for want of one."""

from __future__ import annotations

import shlex

from reap.appdata import NeededFile, SystemFeed
from reap.device.adb import DeviceLike
from reap.errors import DeviceError
from reap.run import DeviceRun
from reap.settings.files import AppWork, Reads, _lost
from reap.settings.moving import _FOUND
from reap.settings.places import SYSTEM_PURPOSES, picker_refuses, system_files
from reap.settings.scoped import _runs, _system_file_folders
from reap.settings.wanted import Instruction, join_and, join_or

_Files = dict[str, int]  # each file's path under a folder, with its size in bytes


def _tree(dev: DeviceLike, folder: str) -> _Files:
    """The files in a folder and its subfolders; none when it isn't there. Hidden files, and those in a hidden folder, are
    left out."""
    if not dev.exists(folder):
        return {}
    got = {}
    for line in dev.shell(f"find {shlex.quote(folder)} -type f -exec stat -c '%s %n' {{}} +").split("\n"):
        size, _, path = line.partition(" ")
        name = path.removeprefix(f"{folder}/")
        if size.isdecimal() and name != path:
            if not any(part.startswith(".") for part in name.split("/")):
                got[name] = int(size)
    return got


def _held(dev: DeviceLike, work: AppWork, folder: str) -> _Files | None:
    """`_tree`, or None, with a note, for a folder the device won't list. A lost device is raised: what `apply` was to
    copy then fails, rather than going unsaid."""
    try:
        return _tree(dev, folder)
    except DeviceError as exc:
        if _lost(dev):
            raise
        work.notes.append(f"{work.key}: can't list {folder}, so reap can't see the system files in it: {exc}")
        return None


def _inside(name: str, folder: str) -> str | None:
    """A file's path under `folder`; None when it isn't in it. Case doesn't matter, as in Android's shared storage."""
    return name[len(folder) + 1 :] if name.casefold().startswith(f"{folder.casefold()}/") else None


def _under(files: _Files, folder: str) -> _Files:
    """The files in one subfolder, by their path under it."""
    return {inner: size for name, size in files.items() if (inner := _inside(name, folder)) is not None}


def _unmet(feed: SystemFeed, files: _Files) -> list[tuple[NeededFile, ...]]:
    """The groups of a system's needs that none of `files` meets."""
    return [
        group for group in feed.needs
        if not any(item.named(name) and item.fits(size) for item in group for name, size in files.items())
    ]


def _size(count: int) -> str:
    """A byte count as a person reads it, exact: `512 KiB`, `4 MiB`, `8208 bytes`."""
    for unit, size in (("MiB", 1 << 20), ("KiB", 1 << 10)):
        if count % size == 0:
            return f"{count // size} {unit}"
    return f"{count} bytes"


def _sizes(item: NeededFile) -> str:
    return " to ".join(_size(each) for each in item.range) if item.range else join_or([_size(each) for each in item.sizes])


def _what(item: NeededFile) -> str:
    """A needed file in words: its name, or `a file` where any will do, and the size the emulator takes."""
    name = item.name if item.name != "*" else "a file"
    return f"{name} of {_sizes(item)}" if item.range or item.sizes else name


def _lacks(system: str, feed: SystemFeed, unmet: list[tuple[NeededFile, ...]], looked: list[str]) -> str:
    what = join_and([join_or([_what(item) for item in group]) for group in unmet])
    hint = f"; {feed.hint}" if feed.hint is not None else ""
    return f"{system} may not work without {what}: none in {join_or(list(dict.fromkeys(looked)))}{hint}"


def _system_files(run: DeviceRun, reads: Reads | None, work: AppWork, root: str) -> list[Instruction]:
    """What the app's system-files places get, for the systems it runs, from your folder `root`: the instructions
    returned, and warnings and notes in `work`. `reads` is None for an app set by hand, which has no place reap knows."""
    dev, key, block = run.device, work.key, work.mapping.system_files
    if reads is not None:  # each located, needed here or not: a folder that holds one is never moved from
        places = {name: reads.located(name) for name, place in reads.facts.places.items() if place.purpose in SYSTEM_PURPOSES}
        work.found |= {name: each.path for name, each in places.items() if each.path is not None and each.how in _FOUND}
        unsaid = [each for name, each in places.items() if name not in block]
        if unsaid:  # until its mapping says whose files they take
            work.notes.append(system_files(key, unsaid).text)
    folders = _system_file_folders(run.values, key, root)
    feeds = [(name, files, *feed) for name, files in block.items() for feed in files.feeds(_runs(run.values, key))]
    if not feeds:
        return []
    yours = _held(dev, work, root)
    if yours is None:
        return []
    got: list[Instruction] = []
    for name, files, system, feed in feeds:
        source = f"{folders[system]}/{feed.from_}" if feed.from_ is not None else folders[system]
        mine = _under(yours, source.removeprefix(f"{root}/"))
        if reads is None:
            if unmet := _unmet(feed, mine):
                work.warnings.append(_lacks(system, feed, unmet, [source]))
        elif files.ask is not None:
            got += _asked(dev, reads, work, name, files.ask, system, feed, source, mine)
    return got


def _asked(
    dev: DeviceLike, reads: Reads, work: AppWork, name: str, ask: str, system: str, feed: SystemFeed, source: str,
    mine: _Files,
) -> list[Instruction]:
    """A place only the app can fill: where in it to pick your folder, while the app's own doesn't meet the system's needs
    and yours has the rest. The app takes what is at the top of the folder you pick."""
    place = reads.located(name).path
    theirs = None
    if feed.needs and place is not None:
        theirs = _held(dev, work, place)
        if theirs is None:  # its note is all reap can say
            return []
    missing = _unmet(feed, theirs or {})
    if theirs is not None and not missing:
        return []
    if unmet := [group for group in _unmet(feed, mine) if group in missing]:  # each folder on its own: names can repeat
        work.warnings.append(_lacks(system, feed, unmet, [source, *([place] if place is not None else [])]))
        return []
    if not any("/" not in path for path in mine):
        return []
    if refused := picker_refuses(work.key, reads.facts.places[name].purpose or name, source):
        work.notes.append(refused.text)
        return []
    text = f"pick {source} {ask}"
    return [Instruction(f"folders.system_files.{system}.{name}", text, folder=source, repeats=theirs is not None)]

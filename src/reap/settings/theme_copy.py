"""A frontend's theme copied from your computer (docs/topics/writing.md#a-theme-copied-from-your-computer), for the settings step: in `plan`, the
theme on your computer and what stands in the way of a copy or comes before it; in `apply`, the copy, made beside its place and given its name once
it is whole, so the app never sees half of one."""

from __future__ import annotations

import os
import re
import shlex
from contextlib import suppress
from pathlib import Path

from reap.appdata import ThemeKeys
from reap.config.paths import PRIMARY, volume_of
from reap.device.adb import DeviceLike
from reap.device.staged import STAGED
from reap.errors import DeviceError
from reap.library.check import size
from reap.run import DeviceRun, Outcome
from reap.settings.files import Reads, ThemeCopy, _files_in, _listing, _lost
from reap.settings.places import data_place

KEPT_FREE = 10**9  # bytes left free: what a card takes beyond the files' own sizes, and what Android needs to work
_LEFT_OUT = ".git"  # at the top of a theme got by `git clone`, and often as large as the theme


class CantCopy(Exception):
    """Why a theme of yours isn't copied, to follow its name."""


def on_computer(themes: Path, name: str) -> list[Path]:
    """Your folders for the theme called `name`, in any case: one, but for a disk that tells `A` from `a`."""
    if not themes.is_dir() or name.endswith(STAGED):  # reap removes a folder of such a name from the device
        return []
    return sorted(each for each in themes.iterdir() if each.name.casefold() == name.casefold() and each.is_dir())


def _refuse(exc: OSError) -> None:
    raise exc


def _files(source: Path, describes: str) -> dict[str, int]:
    """Each file to copy, by its path under `source`, with its size, `describes` last."""
    got = {}
    for folder, folders, names in os.walk(source, onerror=_refuse):
        here = Path(folder)
        if here == source:
            folders[:], names = [each for each in folders if each != _LEFT_OUT], [each for each in names if each != _LEFT_OUT]
        folders.sort()
        for name in (*folders, *sorted(names)):
            if (here / name).is_symlink():
                raise CantCopy(f"isn't copied: {here / name} is a link, which a device can't hold; put what it points to in its place")
        got.update({(here / name).relative_to(source).as_posix(): (here / name).stat().st_size for name in sorted(names)})
    return {**{name: count for name, count in got.items() if name != describes}, describes: got[describes]}


def free_on(dev: DeviceLike, path: str) -> int:
    """The bytes free on the storage a path is on, the path there or not."""
    root = PRIMARY if volume_of(path) == "primary" else "/".join(path.split("/")[:3])
    said = dev.shell(f"df -k {shlex.quote(root)}")
    found = re.search(r"\s\d+\s+\d+\s+(\d+)\s+\d+%", said)
    if found is None:
        raise DeviceError(f"reap can't tell how much is free on {root} from what df says: {said.strip()!r}")
    return int(found[1]) * 1024


def place_for(reads: Reads, keys: ThemeKeys, name: str, picking: str | None) -> str | None:
    """The folder the theme called `name`, which the app hasn't got, is to go into. None where it is in the folder you are to pick already, and where the
    app's folder for themes is nowhere reap can see, as its settings file then is, of which the step says so. CantCopy when something else is in its
    place."""
    folder = reads.located(keys.copy_to).path
    if folder is None:
        return None
    if picking is not None:  # the app keeps its themes in the folder you are to pick, once you have
        folder = picking + folder.removeprefix(reads.located(data_place(reads.facts)).path)
    if reads.exists(folder):
        there = next((each for each in _listing(reads.dev, folder) if each.casefold() == name.casefold()), None)
        if there is not None:
            if reads.exists(f"{folder}/{there}/{keys.describes}"):
                return None
            raise CantCopy(f"isn't copied: {folder}/{there} is there and has no {keys.describes}, so it is no theme to {reads.app}, and reap"
                           " replaces none; remove it, then run plan again")
    return folder


def theme_copy(reads: Reads, keys: ThemeKeys, source: Path, picking: str | None) -> ThemeCopy | None:
    """The copy of the theme at `source`, which the app hasn't got, or None where it has no place for it (`place_for`). CantCopy also when it
    doesn't fit, or for a link in it."""
    folder = place_for(reads, keys, source.name, picking)
    if folder is None:
        return None
    files = _files(source, keys.describes)
    need, free = sum(files.values()), free_on(reads.dev, folder)
    if picking is None:
        free += sum(sum(_files_in(reads.dev, each).values()) for each in left_themes(reads, keys))  # which goes first
    if free - need < KEPT_FREE:
        on = "internal storage" if volume_of(folder) == "primary" else "the card"
        raise CantCopy(f"needs {size(need)} and {on} has {size(free)} free, {size(KEPT_FREE)} of it to be left free: not copied")
    waits = None
    if not reads.exists(reads.located(keys.file).path):
        waits = f"once you have opened {reads.app} and it has made {keys.file}"
    elif picking is not None:
        waits = "once you have picked its data folder"
    return ThemeCopy(source.name, source, folder, files, waits)


def left_themes(reads: Reads, keys: ThemeKeys) -> list[str]:
    """The folders a stopped copy of a theme left. None where the device won't list the folder they would be in."""
    folder = reads.located(keys.copy_to).path
    with suppress(DeviceError):
        if folder is not None and reads.exists(folder):
            return [f"{folder}/{each}" for each in _listing(reads.dev, folder) if each.endswith(STAGED)]
    return []


def _put(dev: DeviceLike, copy: ThemeCopy, staged: str) -> str | None:
    """The theme pushed into `staged`, made afresh, and given its name; or why it wasn't given it. Each entry of its folder is pushed by itself:
    what is left out stays behind, and the file that says it is a theme goes last, so that what is there until then is none."""
    there, free = shlex.quote(staged), shlex.quote(copy.target)
    dev.shell(f"rm -rf {there} && mkdir -p {there}")
    *rest, describes = dict.fromkeys(name.split("/")[0] for name in copy.files)
    for entries in (rest, [describes]):  # the second only once the first is whole
        for entry in entries:
            dev.push(copy.source / entry, f"{staged}/{entry}")
        came = _files_in(dev, staged)
        due = {name: count for name, count in copy.files.items() if name != describes or entries == [describes]}
        if wrong := [name for name in {**due, **came} if came.get(name) != due.get(name)]:
            return f"{len(wrong):,} of its files didn't arrive as they are on your computer, {wrong[0]} the first"
    if dev.shell(f"if [ ! -e {free} ]; then mv -n {there} {free}; fi && if [ -e {there} ]; then echo kept; fi").strip():
        return "a folder of that name is there now"
    return None


def copy_theme(run: DeviceRun, app: str, copy: ThemeCopy) -> tuple[Outcome, bool, bool]:
    """The copy, in `apply`: its outcome, whether the theme is there now, and whether adb lost the device. One that failed is removed, unless the
    device is lost: then the next run removes it."""
    dev, staged = run.device, f"{copy.target}{STAGED}"
    if copy.waits is not None:
        return Outcome(True, f"{app}: {copy.name} is copied {copy.waits}; do that, then run again", pending=True), False, False
    print(f"copying the theme {copy.name} ({copy.size}) to the device, which can take minutes", file=run.ctx.err, flush=True)
    try:
        why = _put(dev, copy, staged)
    except DeviceError as exc:
        why = str(exc)
        if _lost(dev):
            return Outcome(False, f"{app}: {copy.name} not copied to {copy.folder}: {why}"), False, True
    if why is None:
        run.state.record_theme(app, copy.name, copy.source.relative_to(run.ctx.workspace.root).as_posix())
        return Outcome(True, f"{app}: copied {copy.name} to {copy.folder}"), True, False
    with suppress(DeviceError):  # what went wrong first is what to report
        dev.shell(f"rm -rf {shlex.quote(staged)}")
    return Outcome(False, f"{app}: {copy.name} not copied to {copy.folder}: {why}"), False, False

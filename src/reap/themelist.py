"""A frontend's own list of themes, and a theme of it downloaded to this computer (docs/topics/writing.md#a-theme-from-the-frontends-list).

The list is the one the frontend's downloader offers: a git repository with one JSON file, whose address is in the frontend's stored scan. It names
each theme's repository. A theme is taken as its host's own archive of the head of that repository, and kept under `var/cache/themes/`."""

from __future__ import annotations

import os
import re
import shutil
import stat
import tempfile
import time
import zipfile
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import quote

from reap.errors import NetError, ThemeError
from reap.net import Http

# What the frontend's downloader reads of its list; its scanner checks that it still does.
_LIST_FILE = "themes.json"
_PARTS = ("themes", "themesAndroid")
_REPOSITORY = re.compile(r"https://(?P<host>[A-Za-z0-9.-]+)/(?P<path>[\w.-]+(?:/[\w.-]+)+)", re.ASCII)
_LEFT_BEHIND = 24 * 60 * 60  # seconds after which a folder that a download works in is one that a killed run left
_FOLDER = re.compile(r"[A-Za-z0-9_-][\w.-]*", re.ASCII)

# By host: a repository's archive at the head of its default branch, and a file of a repository there.
_ARCHIVES: dict[str, Callable[[str], str]] = {
    "github.com": lambda path: f"https://github.com/{path}/archive/HEAD.zip",  # its web pages, which its API's hourly limit doesn't count
    "gitlab.com": lambda path: f"https://gitlab.com/{path}/-/archive/HEAD/{path.rsplit('/', 1)[-1]}-HEAD.zip",
}
_LIST_FILES: dict[str, Callable[[str, str], str]] = {
    "gitlab.com": lambda path, name: f"https://gitlab.com/{path}/-/raw/HEAD/{quote(name)}",
}


@dataclass(frozen=True)
class Listed:
    """A theme that is in a frontend's list: its folder's `name`; the `folder` of the copy kept on this computer, or None where there is none yet; and
    the `address` of its repository and the `title` the list shows people, both empty for one that is kept."""

    name: str
    folder: Path | None
    address: str = ""
    title: str = ""


def _repository(address: str) -> tuple[str, str]:
    """A repository's host and its path there. ThemeError for an address that is no HTTPS one of a repository."""
    found = _REPOSITORY.fullmatch(address)
    path = found["path"].removesuffix(".git") if found is not None else ""
    if found is None or any(part in ("", ".", "..") for part in path.split("/")):
        raise ThemeError(f"{address!r} isn't the address of a repository that reap can follow")
    return found["host"].lower(), path


def holds(folder: Path, describes: str) -> bool:
    """Whether a folder on this computer has the file that says it is a theme, by that very name: a disk that ignores case finds one spelled another
    way too, and an app on a device may not."""
    return any(each.name == describes and each.is_file() for each in folder.iterdir())


def _unpack(archive: Path, into: Path) -> None:
    """The files of a repository's archive, without the one folder that holds them all."""
    tops: set[str] = set()
    with zipfile.ZipFile(archive) as bundle:
        for entry in bundle.infolist():
            path = PurePosixPath(entry.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in entry.filename or ":" in entry.filename:
                raise ThemeError(f"its archive has a path that reap won't follow, {entry.filename!r}")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ThemeError(f"its archive holds a link, {entry.filename!r}, which a device can't hold")
            tops.update(path.parts[:1])
            if len(tops) > 1 or (len(path.parts) < 2 and not entry.is_dir()):
                raise ThemeError(f"its archive has {entry.filename!r} beside the theme's folder, which no repository's has")
            target = into.joinpath(*path.parts[1:])
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(entry) as source, open(target, "wb") as sink:  # read to its end, which checks its CRC
                shutil.copyfileobj(source, sink)


class ThemeList:
    """One run's look at the lists of its frontends: each is asked for once, and a theme that can't be downloaded is tried once, for all the run's
    devices. `folder` is where themes are kept, a folder for each frontend, and `say` tells the person what takes a while. Every error is a
    ThemeError, whose text names the theme and says why."""

    def __init__(self, http: Http, folder: Path, say: Callable[[str], None]):
        self._http = http
        self._folder = folder
        self._say = say
        self._lists: dict[str, dict[str, Listed] | str] = {}  # by address; the text is why there is none
        self._failed: dict[tuple[str, str], str] = {}

    def find(self, app: str, address: str, name: str, describes: str) -> Listed | None:
        """The theme called `name`, in any case: the one kept from an earlier run, with no look at the list; else as the list at `address` has it,
        or None where it has no such theme. `describes` is the file that says a folder is a theme."""
        try:
            folder = self._folder / app
            kept = next((each for each in sorted(folder.iterdir()) if each.name.casefold() == name.casefold()), None) if folder.is_dir() else None
            if kept is not None and not holds(kept, describes):
                raise ThemeError(f"{kept}, where reap keeps the theme it downloaded, has no {describes}; remove that folder, and reap downloads it again")
        except OSError as exc:
            raise ThemeError(f"{name} can't be looked for among the themes reap downloaded: {exc}") from exc
        if kept is not None:
            return Listed(kept.name, kept)
        if address not in self._lists:
            try:
                self._lists[address] = self._read(address)
            except (ThemeError, NetError, RecursionError) as exc:  # the last for JSON nested too deep
                self._lists[address] = str(exc)
        listed = self._lists[address]
        if isinstance(listed, str):
            raise ThemeError(f"{name} isn't on the device or in themes/, and {app}'s theme list, which may have it, can't be read: {listed}")
        return listed.get(name.casefold())

    def titled(self, address: str, title: str) -> str | None:
        """The name of the theme that the list at `address`, which `find` has looked in, shows people as `title`, in any case."""
        listed = self._lists.get(address)
        themes = listed.values() if isinstance(listed, dict) else ()
        return next((each.name for each in themes if each.title.casefold() == title.casefold()), None)

    def _read(self, address: str) -> dict[str, Listed]:
        """The themes of a list, by name in small letters. An entry with no name or no address is passed over, as the frontend does."""
        host, path = _repository(address)
        if host not in _LIST_FILES:
            raise ThemeError(f"it is on {host}, which reap can't read one from")
        url = _LIST_FILES[host](path, _LIST_FILE)
        data = self._http.get_json(url)
        parts = [data.get(part, []) for part in _PARTS] if isinstance(data, dict) else []
        got: dict[str, Listed] = {}
        for entry in (entry for part in parts if isinstance(part, list) for entry in part if isinstance(entry, dict)):
            name, where = entry.get("reponame"), entry.get("url")
            if isinstance(name, str) and isinstance(where, str):
                got.setdefault(name.casefold(), Listed(name, None, where, str(entry.get("name") or "")))
        if not got or not all(isinstance(part, list) for part in parts):
            raise ThemeError(f"{url}: it isn't a list of themes that reap can follow")
        return got

    def download(self, app: str, listed: Listed, describes: str, planning: bool) -> tuple[Path, str]:
        """A theme of the list that isn't kept yet: its folder on this computer, and the repository it came from. Only while `planning`: `apply`
        copies what `plan` listed."""
        key = (app, listed.name)
        if key not in self._failed:
            if not planning:
                raise ThemeError(f"{listed.name} isn't on the device or on this computer, and the plan didn't download it; run plan again")
            try:
                return self._download(app, listed, describes)
            except (ThemeError, NetError) as exc:
                self._failed[key] = f"{listed.name} can't be downloaded: {exc}"
            except OSError as exc:
                self._failed[key] = f"{listed.name} can't be downloaded: reap's folder for it can't be read or written: {exc}"
        raise ThemeError(self._failed[key])

    def _download(self, app: str, listed: Listed, describes: str) -> tuple[Path, str]:
        name = listed.name
        host, path = _repository(listed.address)
        if _FOLDER.fullmatch(name) is None:
            raise ThemeError("its name in the list is no folder's")
        if host not in _ARCHIVES:
            raise ThemeError(f"it is on {host}, which reap can't download from. Put its folder in themes/ in your workspace, as this does there:"
                             f" git clone {listed.address} themes/{name}")
        url, folder = _ARCHIVES[host](path), self._folder / app / name
        folder.parent.mkdir(parents=True, exist_ok=True)
        for left in self._folder.glob(f"{app}.part-*"):
            with suppress(OSError):  # another run's, which can end at any moment
                if time.time() - left.stat().st_mtime > _LEFT_BEHIND:
                    shutil.rmtree(left)
        self._say(f"downloading the theme {name} from {host}, which can take minutes")
        part = Path(tempfile.mkdtemp(prefix=f"{app}.part-", dir=self._folder))  # this run's own: another may be downloading too
        try:
            archive, whole = part / "archive.zip", part / name
            response = self._http.download(url, archive)
            expected, came = response.headers.get("content-length", ""), archive.stat().st_size
            if expected.isdigit() and came != int(expected):  # urllib gives a body cut short as a 200 (reap.buildbot.fetch)
                raise ThemeError(f"{url}: download stopped after {came} of {expected} bytes")
            whole.mkdir()
            try:
                _unpack(archive, whole)
            except (FileExistsError, IsADirectoryError, NotADirectoryError) as exc:
                raise ThemeError(f"{url}: what came has a file and a folder of one name ({exc})") from exc
            except (ThemeError, OSError):
                raise
            except Exception as exc:  # what zipfile raises on a bad archive is an open set
                raise ThemeError(f"{url}: what came can't be unpacked ({exc})") from exc
            if not holds(whole, describes):
                raise ThemeError(f"it has no {describes} at its top, so it is no theme to {app}")
            try:
                os.rename(whole, folder)
            except OSError:
                if not folder.is_dir() or not holds(folder, describes):
                    raise  # else another run was first, and its copy is as good
        finally:
            shutil.rmtree(part, ignore_errors=True)
        return folder, f"{host}/{path}"

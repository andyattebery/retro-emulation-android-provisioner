"""Where a frontend keeps its artwork (docs/topics/library.md#where-the-artwork-goes): the folder the library's games step has your
copy tool fill, and `library.artwork`, which points the frontend at one on the storage you name. reap moves no artwork."""

from __future__ import annotations

from reap.appdata import Apps
from reap.config.library import ARTWORK_FOLDER, library_of
from reap.config.paths import PRIMARY, alike, volume_of
from reap.device.adb import DeviceLike
from reap.device.facts import removable_volumes
from reap.errors import DeviceError
from reap.library.step import ON, ArtworkFolder
from reap.run import DeviceRun, StepPlan
from reap.settings.files import AppWork, Reads
from reap.settings.formats import FormatError, parse
from reap.settings.moving import _left
from reap.settings.places import _base, _holding, _under, data_place
from reap.settings.wanted import KeyChange

ARTWORK = "downloaded_media"  # the place a frontend's stored scan gives its artwork folder
LINE = "library.artwork"


def artwork_on(run: DeviceRun, earlier: dict[str, StepPlan]) -> str | None:
    """The storage `library.artwork` names, in a run that copies artwork: with --no-library the library's steps aren't in it."""
    library = library_of(run.values) if "library files" in earlier else None
    return library.artwork if library is not None and "artwork" in library.copy else None


def _card(dev: DeviceLike) -> str:
    """The folder of the device's one mounted card; a DeviceError, worded to follow "library.artwork is card, and", where there isn't one."""
    mounted = [volume.path for volume in removable_volumes(dev) if volume.path is not None]
    if len(mounted) != 1:
        raise DeviceError(f"this device has {f'{len(mounted)} removable volumes, ' + ' and '.join(mounted) if mounted else 'no SD card'}")
    return mounted[0]


class Artwork:
    """One app's artwork folder, for an app with a place for it. `change` is the key that points the app at the storage `on`,
    where `library.artwork` names one and the app looks elsewhere now; it goes with the app's other keys, and `folder` then says where
    the app looks once this run is over."""

    def __init__(self, dev: DeviceLike, reads: Reads, work: AppWork, on: str | None):
        self._reads, self._work, self._on = reads, work, on
        self.change: KeyChange | None = None
        self._refused: str | None = None
        place = reads.facts.places.get(ARTWORK)
        self._keys = [(mover.file, mover.key) for mover in place.moved_by if mover.by == "key"] if place is not None else []
        self._yours = next((change.value for change in work.raw if (change.file, change.key) in self._keys), None)
        if on is None or not self._keys:
            return
        file, key = self._keys[0]
        if self._yours is not None:
            work.notes.append(f"{work.key} {LINE}: apps.{work.key}.raw sets {'/'.join(key)} instead")
            return
        try:
            root = PRIMARY if on == "internal" else _card(dev)
        except DeviceError as exc:
            self._refused = f"{LINE} is {on}, and {exc}"
            return
        target = f"{root}/{ARTWORK_FOLDER}"
        if alike(self._now()) == alike(target):
            return
        volume, access = volume_of(target), reads.ctx.access
        if not (access.can_read(volume) and access.can_write(volume)):
            self._refused = f"{LINE} is {on}, and {work.key} can't read and write on {ON[on]}"
            return
        self.change = KeyChange(file, key, target, LINE, folder=target, why=LINE)
        _left(reads, work, ARTWORK, reads.located(ARTWORK), self.change, {}, False)  # what it leaves there is warned about

    def _now(self) -> str:
        """The folder a key of the app's names, by your config where that sets it, else by the app's file; else the one in its data
        folder: where that is, or will be once you've picked it, or, for an app never opened, where the app makes it."""
        reads = self._reads
        located = reads.located(ARTWORK)
        if self._yours is None and located.how == "key":
            return located.path
        data = data_place(reads.facts)
        folder = self._work.moving.get(data) or reads.located(data).path
        if folder is None:
            default = _holding(reads.ctx, reads.facts.places[data])
            folder = _under(_base(reads.ctx, default.base, frozenset({data}))[0], default.path)
        if self._yours:  # an empty one is the app's own folder again
            return self._yours if self._yours.startswith("/") else f"{folder}/{self._yours}"
        return _under(folder, reads.facts.places[ARTWORK].at[0].path)

    def folder(self) -> ArtworkFolder | None:
        """Where the app looks once the files in its work are written; None for an app with no place for artwork. Until its first
        run has made the file its key is in, the artwork waits: copied before, it would be where the app doesn't look."""
        app = self._work.key
        if ARTWORK not in self._reads.facts.places:
            return None
        if self._refused is not None:
            return ArtworkFolder(None, self._refused)
        if self.change is None:
            return ArtworkFolder(self._now(), set_by=f"apps.{app}.raw" if self._yours is not None else None)
        if any(file.present and self.change in file.changes for file in self._work.files):
            return ArtworkFolder(self.change.value)
        if self._work.first_run is not None or self._work.setup is not None:
            rest = f"{app} makes {self.change.file}, which says so, when you first open it: open {app}, then run reap apply again"
        else:
            rest = f"reap can't write {app}'s {self.change.file}, which says so, in this run"
        return ArtworkFolder(None, f"{LINE} puts it on {ON[self._on]}, and {rest}")


def artwork_folder(run: DeviceRun, plan: StepPlan) -> ArtworkFolder:
    """The artwork folder of the frontend in a settings plan, or why there is none. A frontend reap doesn't set up may still be on
    the device."""
    for work in plan.data.apps:
        if work.artwork is not None:
            return work.artwork
    apps = Apps()
    for app, spec in run.values["apps"].items():
        if spec.get("package") in run.installed and (stored := apps.stored(app)) is not None and ARTWORK in stored.facts.places:
            return ArtworkFolder(None, f"{app} is on this device and reap isn't setting it up, so it doesn't know where its artwork goes;"
                                       f" apps.{app}.install: true, with its APK in extra-apks/, has reap set it up")
    return ArtworkFolder(None, "this device has no ES-DE")


def artwork_missed(run: DeviceRun, plan: StepPlan) -> str | None:
    """Once the settings step has run: why the frontend doesn't look where `library.artwork` was to point it, as its file has it now;
    None where it does, and where the plan had nothing to change."""
    for work in plan.data.apps:
        for file, change in [(file, change) for file in work.files for change in file.changes if change.label == LINE]:
            try:
                there = parse(file.format, run.device.read(file.path)).get(change.key)
            except (DeviceError, FormatError):
                there = None
            if there is None or alike(there) != alike(change.value):
                return f"{work.key} doesn't look there yet, since {file.shown} wasn't written; run plan again"
    return None

"""Where a frontend keeps its artwork (docs/topics/library.md#where-the-artwork-goes): the folder the library's games step has your
copy tool fill, and the key that points the frontend at the storage `library.artwork` names. The `library artwork` step has it
written, by `SettingsStep.point_artwork`, where the artwork will be there. reap moves no artwork."""

from __future__ import annotations

from reap.appdata import Apps
from reap.config.card import card_root
from reap.config.library import ARTWORK_FOLDER, library_of
from reap.config.paths import PRIMARY, alike, volume_of
from reap.errors import ConfigError, DeviceError
from reap.library.step import ON, ArtworkFolder
from reap.run import DeviceRun, StepPlan
from reap.settings.files import AppWork, FileWork, Reads
from reap.settings.formats import FormatError, parse
from reap.settings.moving import _count, _names
from reap.settings.places import _base, _holding, _under, data_place, is_volume_root
from reap.settings.wanted import KeyChange

ARTWORK = "downloaded_media"  # the place a frontend's stored scan gives its artwork folder
LINE = "library.artwork"


def _now(reads: Reads, work: AppWork, yours: str | None) -> str:
    """The folder a key of the app's names, `yours` by your config, else by the app's file; else the one in its data folder: where
    that is, or will be once you've picked it, or, for an app never opened, where the app makes it."""
    located = reads.located(ARTWORK)
    if yours is None and located.how == "key":
        return located.path
    data = data_place(reads.facts)
    folder = work.moving.get(data) or reads.located(data).path
    if folder is None:
        default = _holding(reads.ctx, reads.facts.places[data])
        folder = _under(_base(reads.ctx, default.base, frozenset({data}))[0], default.path)
    if yours:  # an empty one is the app's own folder again
        return yours if yours.startswith("/") else f"{folder}/{yours}"
    return _under(folder, reads.facts.places[ARTWORK].at[0].path)


def _waits(reads: Reads, work: AppWork, file: str) -> str | None:
    """What has to be done before the file that names the artwork folder can be written, or None when it can be now."""
    data = data_place(reads.facts)
    if data in work.moving and reads.located(data).path is not None:
        return f"{work.key}'s data folder, which has the {file} that says so, is still to be picked: pick it, then run reap apply again"
    if reads.document(file) is not None:
        return None
    return f"{work.key} makes {file}, which says so, when you first open it: open {work.key}, then run reap apply again"


def _unreadable(reads: Reads, file: str) -> bool:
    """Whether the file that names the artwork folder is there and reap can't tell what it says."""
    path = reads.located(file).path
    return reads.document(file) is None and path is not None and reads.exists(path)


def _left(reads: Reads, work: AppWork, new: str) -> list[str]:
    """The warning on what the folder the app looks in now holds, since the app won't see it any more."""
    old = reads.located(ARTWORK).path
    if old is None or is_volume_root(old) or not reads.exists(old):
        return []
    try:
        count = len(_names(reads.dev, old, new))
    except DeviceError as exc:
        return [f"  {'warning':<16} {work.key:<14} can't list {old}, so reap can't say what's left in it: {exc}"]
    return [f"  {'warning':<16} {work.key:<14} {_count(count)} in {old} won't be seen after the change; reap never moves artwork"] if count else []


def plan_artwork(run: DeviceRun, reads: Reads, work: AppWork) -> ArtworkFolder | None:
    """Where the app looks for its artwork, or is to look by `library.artwork`, whose key then goes in `work.pointing`; None for an
    app with no place for artwork. Worked out once the rest of the app's work is."""
    place = reads.facts.places.get(ARTWORK)
    if place is None:
        return None
    keys = [(mover.file, mover.key) for mover in place.moved_by if mover.by == "key"]
    if unread := next((file for file, _key in keys if _unreadable(reads, file)), None):
        return ArtworkFolder(None, f"reap can't read {work.key}'s {unread}, which says where its artwork is")
    yours = next((change.value for change in work.raw if (change.file, change.key) in keys), None)
    now = ArtworkFolder(_now(reads, work, yours), set_by=f"apps.{work.key}.raw" if yours is not None else None)
    library = library_of(run.values)
    on = library.artwork if library is not None and "artwork" in library.copy else None
    if on is None or not keys or yours is not None:
        return now
    file, key = keys[0]
    try:
        root = PRIMARY if on == "internal" else card_root(run.device, f"{LINE} (card)", f"set {LINE} to internal")
    except ConfigError as exc:  # only the artwork needs the card here, so the rest of the device's plan goes on
        return ArtworkFolder(None, str(exc))
    target = f"{root}/{ARTWORK_FOLDER}"
    if alike(now.path) == alike(target):
        return now
    volume, access = volume_of(target), reads.ctx.access
    if not (access.can_read(volume) and access.can_write(volume)):
        return ArtworkFolder(None, f"{LINE} is {on}, and {work.key} can't read and write on {ON[on]}")
    if (why := _waits(reads, work, file)) is not None:
        return ArtworkFolder(None, f"{LINE} puts it on {ON[on]}, and {why}")
    change = KeyChange(file, key, target, LINE, folder=target, why=LINE)
    old = {key: reads.document(file).get(key)}
    work.pointing = FileWork(file, reads.located(file).path, reads.facts.places[file].format, [change], True, old)
    return ArtworkFolder(target, lines=(*work.pointing.lines(work.key), *_left(reads, work, target)))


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
    """Once the key that names the artwork folder was to be written, `library.artwork`'s or your `raw`'s: why the frontend doesn't look
    there, by its file as it is now; None where it does, and where nothing was to be written. --move-files may have moved the file, with
    the data folder it is in."""
    for work in plan.data.apps:
        if work.artwork is None:
            continue
        facts = Apps().stored(work.key).facts
        keys = [(mover.file, mover.key) for mover in facts.places[ARTWORK].moved_by if mover.by == "key"]
        for file in [*work.files, *([work.pointing] if work.pointing is not None else [])]:
            for change in [change for change in file.changes if file.present and (change.file, change.key) in keys]:
                data = data_place(facts)
                old, new = work.located.get(data), work.moving.get(data)
                moved = file.path.startswith(f"{old}/") and new is not None and run.device.exists(f"{new}{file.path.removeprefix(old)}")
                try:
                    there = parse(file.format, run.device.read(f"{new}{file.path.removeprefix(old)}" if moved else file.path)).get(change.key)
                except (DeviceError, FormatError):
                    there = None
                if there != change.value:
                    return f"{work.key} doesn't look there yet, since its {file.shown} doesn't say so"
    return None

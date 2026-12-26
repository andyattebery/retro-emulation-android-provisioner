"""Where a frontend keeps its artwork (docs/topics/library.md#how-the-two-tools-stay-in-step), which the library's games step
compares with where your copy tool puts it. reap moves nothing there: the folder is ES-DE's to name."""

from __future__ import annotations

from reap.appdata import Apps
from reap.run import DeviceRun, StepPlan
from reap.settings.files import AppWork, Reads
from reap.settings.places import _base, _holding, _under, data_place

ARTWORK = "downloaded_media"  # the place a frontend's stored scan gives its artwork folder


def _artwork(reads: Reads, work: AppWork) -> str | None:
    """The folder a key of the app's names, by your config where that sets it, else by the app's file; else the one in its data
    folder: where that is, or will be once you've picked it, or, for an app never opened, where the app makes it. None for an
    app with no such place."""
    place = reads.facts.places.get(ARTWORK)
    if place is None:
        return None
    keys = [(mover.file, mover.key) for mover in place.moved_by if mover.by == "key"]
    yours = next((change.value for change in work.raw if (change.file, change.key) in keys), None)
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
    return _under(folder, place.at[0].path)


def artwork_folder(run: DeviceRun, plan: StepPlan) -> tuple[str | None, str]:
    """The artwork folder of the frontend in a settings plan; None, with why, where there is none. A frontend reap doesn't set
    up may still be on the device."""
    for work in plan.data.apps:
        if work.artwork is not None:
            return work.artwork, ""
    apps = Apps()
    for app, spec in run.values["apps"].items():
        if spec.get("package") in run.installed and (stored := apps.stored(app)) is not None and ARTWORK in stored.facts.places:
            return None, (f"{app} is on this device and reap isn't setting it up, so it doesn't know where its artwork goes;"
                          f" apps.{app}.install: true, with its APK in extra-apks/, has reap set it up")
    return None, "this device has no ES-DE"

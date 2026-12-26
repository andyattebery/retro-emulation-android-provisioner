"""Where a frontend keeps its artwork (docs/topics/library.md#how-the-two-tools-stay-in-step), which the library's games step
compares with where your copy tool puts it. reap moves nothing there: the folder is ES-DE's to name."""

from __future__ import annotations

from reap.run import StepPlan
from reap.settings.files import AppWork, Reads
from reap.settings.places import _base, _holding, _under, data_place

ARTWORK = "downloaded_media"  # the place a frontend's stored scan gives its artwork folder


def _artwork(reads: Reads, work: AppWork) -> str | None:
    """The folder a key of the app's names, else the one in its data folder: where that is, or will be once you've picked it,
    or, for an app never opened, where the app makes it. None for an app with no such place."""
    place = reads.facts.places.get(ARTWORK)
    if place is None:
        return None
    located = reads.located(ARTWORK)
    if located.how == "key":
        return located.path
    data = data_place(reads.facts)
    folder = work.moving.get(data) or reads.located(data).path
    if folder is None:
        default = _holding(reads.ctx, reads.facts.places[data])
        folder = _under(_base(reads.ctx, default.base, frozenset({data}))[0], default.path)
    return _under(folder, place.at[0].path)


def artwork_folder(plan: StepPlan) -> str | None:
    """The artwork folder of the frontend in a settings plan; None for a device with none."""
    return next((work.artwork for work in plan.data.apps if work.artwork is not None), None)

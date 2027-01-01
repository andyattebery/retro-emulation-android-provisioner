"""One scanner per app (docs/topics/scanning.md#the-app-scan).

Each scanner module has SOURCE (its repository), newest(cache) -> Release, and `scan(tree) -> Scan`, where
`tree.read(path)` returns a file's text at the release's commit or raises ScanError, `tree.paths(prefix)` lists the
commit's files, `tree.fetch(paths)` brings many of them in one go before they're read, and `tree.release` is the
release's name; and `BEYOND`, the storage it knows it leaves alone. A Scan's `where` names the path and
line behind every item, for the report; the stored scan keeps none of it.
"""

from reap.scan.apps import armsx2, dolphin, esde, flycast, hakux, melonds, obtainium, ppsspp, retroarch, watermelonds

SCANNERS = {
    "retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds, "hakux": hakux, "armsx2": armsx2,
    "dolphin": dolphin, "flycast": flycast, "obtainium": obtainium,
}

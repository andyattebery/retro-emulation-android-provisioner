"""One scanner per app (docs/topics/scanning.md#the-app-scan).

Each scanner module has SOURCE (its repository), newest(cache) -> Release, and `scan(tree) -> Scan`, where
`tree.read(path)` returns a file's text at the release's commit or raises ScanError and `tree.paths(prefix)`
lists the commit's files; and `BEYOND`, the storage it knows it leaves alone. A Scan's `where` names the path and
line behind every item, for the report; the stored scan keeps none of it.
"""

from reap.scan.apps import dolphin, esde, hakux, melonds, ppsspp, retroarch, watermelonds

SCANNERS = {
    "retroarch": retroarch, "esde": esde, "ppsspp": ppsspp, "melonds": melonds, "watermelonds": watermelonds, "hakux": hakux,
    "dolphin": dolphin,
}

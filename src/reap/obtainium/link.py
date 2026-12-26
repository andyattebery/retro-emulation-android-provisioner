"""The pack as obtainium://apps/ links, and sending one (docs/topics/obtainium.md#import)."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote

from reap.device.adb import DeviceLike
from reap.errors import ReapError

# In the query, not the path: Dart's Uri.parse turns a path's `\` into `/` and resolves its `/../` away.
PREFIX = "obtainium://apps/?url="
# The signs JSON is full of, which go as they are. Left to `quote`: what a query gives another meaning (`%&+#`), and the `'`
# that would end the script's quotes.
UNESCAPED = ':,/"{}[]\\'
LIMIT = 131_071  # bytes in one argument on Android with 4 KB pages (docs/topics/obtainium.md#how-long-a-link-can-be)
STAGING = "/data/local/tmp/reap"
SCRIPT = f"{STAGING}/obtainium-import.sh"


class LinkTooLong(ReapError):
    """One entry alone makes a link Android won't take."""


@dataclass(frozen=True)
class PackLink:
    link: str
    entries: tuple[Any, ...]  # the pack's entries in it, as published


def _link(entries: list[str]) -> str:
    return f"{PREFIX}[{','.join(entries)}]"


def pack_links(apps: Iterable[Any]) -> list[PackLink]:
    """Every entry as published, as compact JSON, in as few links as hold them in order, none longer than LIMIT."""
    parts: list[list[str]] = [[]]
    held: list[list[Any]] = [[]]
    for app in apps:
        entry = quote(json.dumps(app, separators=(",", ":")), safe=UNESCAPED)
        if len(_link([*parts[-1], entry])) > LIMIT:
            alone = len(_link([entry]))
            if alone > LIMIT:
                name = app.get("name") or app.get("id") if isinstance(app, dict) else None
                raise LinkTooLong(f"its entry {name or '(no name)'} makes a link of {alone:,} bytes, and Android takes {LIMIT:,}")
            parts.append([])
            held.append([])
        parts[-1].append(entry)
        held[-1].append(app)
    return [PackLink(_link(part), tuple(entries)) for part, entries in zip(parts, held)]


def send(device: DeviceLike, link: str) -> str | None:
    """Starts Obtainium on the link. Returns None when it was delivered, else the `Error` line `am start` printed.

    A link can be over adb's command-length limit, so `am start` runs from a one-line script staged on the device,
    which is deleted whatever happens (docs/topics/obtainium.md#how-it-is-sent).
    """
    device.shell(f"mkdir -p {STAGING}")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "obtainium-import.sh"
            # Bytes, not write_text: on Windows, text mode would end the line with \r, and sh would pass it on
            # as part of the link. 2>&1, because `shell` returns only stdout when the command exits 0, and `am`
            # may print its Error line on stderr.
            script.write_bytes(f"am start -a android.intent.action.VIEW -d '{link}' 2>&1\n".encode("ascii"))
            device.push(script, SCRIPT)
        output = device.shell(f"sh {SCRIPT}")
    finally:
        device.shell(f"rm -f {SCRIPT}")
    # "Activity not started, its current task has been brought to the front" isn't an error: Obtainium was
    # already open, and the link is delivered anyway (docs/topics/devices.md#results, check 6).
    return next((line for line in output.splitlines() if line.startswith("Error")), None)

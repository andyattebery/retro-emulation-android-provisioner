"""The pack as one obtainium://apps/ link, and sending it (docs/topics/obtainium.md#import)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from urllib.parse import quote

from reap.device.adb import DeviceLike

PREFIX = "obtainium://apps/"
STAGING = "/data/local/tmp/reap"
SCRIPT = f"{STAGING}/obtainium-import.sh"


def pack_link(apps) -> str:
    """Every entry as published, as compact JSON, percent-encoded but for `:`, `,` and `/`, which a URI's path may hold and the
    JSON is full of: Android takes no argument over 131,072 bytes. Nothing in the link needs care inside single quotes."""
    return PREFIX + quote(json.dumps(list(apps), separators=(",", ":")), safe=":,/")


def send(device: DeviceLike, link: str) -> str | None:
    """Starts Obtainium on the link. Returns None when it was delivered, else the `Error` line `am start` printed.

    The link is over adb's command-length limit, so `am start` runs from a one-line script staged on the device,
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

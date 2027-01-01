"""A file's new bytes on their way to a device (docs/topics/writing.md#secrets): they may hold a secret, so each copy is there only while
it's needed."""

from __future__ import annotations

import shlex
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from reap.device.adb import DeviceLike
from reap.errors import DeviceError

STAGED = ".reap-tmp"  # what a staged copy's name ends in, on a device


@contextmanager
def staged(dev: DeviceLike, data: bytes, path: str, folder: Path) -> Iterator[str]:
    """`data` on the device beside `path`, as `<path>.reap-tmp`, while the block runs: the copy's path. On the computer it is in `folder`
    only while it's pushed, in a file that only you can read. Both are removed however this ends. A device lost by then keeps its copy, for
    the next run to remove (reap.settings.kept)."""
    copy = f"{path}{STAGED}"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        # Closed before the push and removed after it: Windows can't reopen a file that is deleted on close.
        handle = tempfile.NamedTemporaryFile(dir=folder, delete=False)
        try:
            with handle:
                handle.write(data)
            dev.push(Path(handle.name), copy)
        finally:
            Path(handle.name).unlink(missing_ok=True)
            with suppress(OSError):  # another file is in it
                folder.rmdir()
        yield copy
    except BaseException:
        with suppress(DeviceError):  # what went wrong first is what to report
            dev.shell(f"rm -f {shlex.quote(copy)}")
        raise
    dev.shell(f"rm -f {shlex.quote(copy)}")

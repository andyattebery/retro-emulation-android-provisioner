"""The buildbot's Android core index and build choice (docs/topics/retroarch.md#index-and-crc, #build-choice)."""

from __future__ import annotations

import re

from reap.errors import CoreError, NetError
from reap.net import Http

BUILDBOT = "https://buildbot.libretro.com/nightly/android/latest"
SUFFIX = "_libretro_android.so"
_CRC32 = re.compile(r"[0-9a-fA-F]{8}")


def _entries(text: str) -> dict[str, tuple[str, str]]:
    """Each file's CRC and the day it was built."""
    entries = {}
    for line in text.splitlines():
        parts = line.split()
        # The CRC must be 8 hex digits: an error page served as a 200 can have 3-word lines too (nginx's 502 page has two).
        if len(parts) == 3 and _CRC32.fullmatch(parts[1]):
            date, crc, name = parts
            entries[name] = crc.lower(), date
    return entries


def parse_index(text: str) -> dict[str, str]:
    return {name: crc for name, (crc, _date) in _entries(text).items()}


def core_url(abi: str, build_id: str) -> str:
    return f"{BUILDBOT}/{abi}/{build_id}{SUFFIX}.zip"


class IndexCache:
    """One fresh fetch per ABI per run. Never on disk: a stale index would answer wrongly."""

    def __init__(self, http: Http):
        self._http = http
        self._by_abi: dict[str, dict[str, tuple[str, str]]] = {}

    def _read(self, abi: str) -> dict[str, tuple[str, str]]:
        if abi not in self._by_abi:
            try:
                entries = _entries(self._http.get(f"{BUILDBOT}/{abi}/.index-extended").text())
            except NetError as exc:
                raise CoreError(f"could not read the core index for {abi}: {exc}") from exc
            if not entries:  # an error page served as a 200, say: no core is missing, the index is unreadable
                raise CoreError(f"could not read the core index for {abi}: it lists no cores")
            self._by_abi[abi] = entries
        return self._by_abi[abi]

    def crcs(self, abi: str) -> dict[str, str]:
        return {name: crc for name, (crc, _date) in self._read(abi).items()}

    def build(self, abi: str, build_id: str) -> tuple[str, str] | None:
        """A build's CRC and the day it was built, as the index writes it; None for one it doesn't list."""
        return self._read(abi).get(f"{build_id}{SUFFIX}.zip")


def choose_build(builds: list[dict], crcs: dict[str, str], gles_major: int) -> tuple[str, str] | None:
    for build in builds:
        if build.get("min_gles", 0) > gles_major:
            continue
        crc = crcs.get(f"{build['id']}{SUFFIX}.zip")
        if crc:
            return build["id"], crc
    return None

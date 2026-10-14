"""Downloaded APKs, keyed by URL and named by content hash (docs/topics/install.md#state-and-cache)."""

from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path

from reap.apk.inspect import file_sha256
from reap.errors import CacheError, NetError
from reap.net import Http
from reap.state import write_json_atomic


class ApkCache:
    def __init__(self, directory: Path, http: Http):
        self.dir = Path(directory)
        self.http = http
        self.index_path = self.dir / "index.json"

    def _load(self) -> dict:
        """The index. One that is missing, can't be read or isn't an object counts as empty; the next write rebuilds it."""
        try:
            index = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return index if isinstance(index, dict) else {}

    @staticmethod
    def _entry(index: dict, url: str) -> dict | None:
        """The index entry for `url`. One without a sha256 counts as missing."""
        entry = index.get(url)
        return entry if isinstance(entry, dict) and isinstance(entry.get("sha256"), str) else None

    def _save(self, index: dict) -> None:
        write_json_atomic(self.index_path, index)

    def fetch(self, url: str) -> Path:
        index = self._load()
        entry = self._entry(index, url)
        cached = self.dir / f"{entry['sha256']}.apk" if entry else None
        part = self.dir / "download.part"
        try:
            headers = {}
            if cached is not None and cached.exists():  # can raise when the cache folder can't be read
                if entry.get("etag"):
                    headers["If-None-Match"] = entry["etag"]
                if entry.get("last_modified"):
                    headers["If-Modified-Since"] = entry["last_modified"]
            response = self.http.download(url, part, headers)  # makes the folder and opens `part`; doesn't wrap an OSError from either
            if response.status == 304 and cached is not None and cached.exists():
                return cached
            if response.status != 200:
                raise NetError(f"{url}: HTTP {response.status} instead of a file")
            # urllib reports a body cut short as a 200, so check it against Content-Length.
            expected, size = response.headers.get("content-length", ""), part.stat().st_size
            if expected.isdigit() and size != int(expected):
                raise NetError(f"{url}: download stopped after {size} of {expected} bytes")
            digest = file_sha256(part)
            final = self.dir / f"{digest}.apk"
            os.replace(part, final)
            index[url] = {"sha256": digest, "etag": response.headers.get("etag"), "last_modified": response.headers.get("last-modified")}
            self._save(index)
        except OSError as exc:  # the cache folder can't be read or written: this app fails, not the run
            raise CacheError(f"{url}: the APK cache can't be read or written ({exc})") from exc
        finally:
            with contextlib.suppress(OSError):  # a broken cache folder fails this too; the real error must win
                part.unlink(missing_ok=True)  # whatever is left is empty, partial or not wanted
        return final

    def forget(self, url: str) -> None:
        index = self._load()
        entry = self._entry(index, url)
        if entry:
            del index[url]
            (self.dir / f"{entry['sha256']}.apk").unlink(missing_ok=True)
            self._save(index)

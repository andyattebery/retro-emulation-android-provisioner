"""Downloaded APKs, keyed by URL and named by content hash (docs/topics/install.md#state-and-cache)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from reap.apk.inspect import file_sha256
from reap.errors import NetError
from reap.net import Http


class ApkCache:
    def __init__(self, directory: Path, http: Http):
        self.dir = Path(directory)
        self.http = http
        self.index_path = self.dir / "index.json"

    def _load(self) -> dict:
        if self.index_path.exists():
            return json.loads(self.index_path.read_text(encoding="utf-8"))
        return {}

    def _save(self, index: dict) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.index_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(index, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self.index_path)

    def fetch(self, url: str) -> Path:
        index = self._load()
        entry = index.get(url)
        cached = self.dir / f"{entry['sha256']}.apk" if entry else None
        headers = {}
        if cached is not None and cached.exists():
            if entry.get("etag"):
                headers["If-None-Match"] = entry["etag"]
            if entry.get("last_modified"):
                headers["If-Modified-Since"] = entry["last_modified"]
        part = self.dir / "download.part"
        try:
            response = self.http.download(url, part, headers)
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
        finally:
            part.unlink(missing_ok=True)  # whatever is left is empty, partial or not wanted
        index[url] = {"sha256": digest, "etag": response.headers.get("etag"), "last_modified": response.headers.get("last-modified")}
        self._save(index)
        return final

    def forget(self, url: str) -> None:
        index = self._load()
        entry = index.pop(url, None)
        if entry:
            (self.dir / f"{entry['sha256']}.apk").unlink(missing_ok=True)
            self._save(index)

# Pack and Install Implementation Plan

**Status:** done 2026-10-13. Merged to `main` at `5d1383a` (fast-forward from `09fa053`, 40 commits). The code departs from this plan in many rulings, all in `tasks/2026-10-12-impl-02-run.md`. Notable: reap sends browser headers and a pack entry's own headers; the top-level `obtainium.install` is gone (`apps.obtainium.install` decides); errors from bad data, corrupt files, a failed grant or a lost device stop only their item or device.

> **How to run this plan:** with superpowers:subagent-driven-development, one fresh subagent per task, on branch `impl-02-pack-and-install` created from `main` in a worktree (superpowers:using-git-worktrees). The user's choice, 2026-10-12: "impl-02, impl-03, impl-04 should be changed to be executed by sub agents and in branches". Steps use checkbox (`- [ ]`) syntax for tracking.
>
> `plans/` is git-ignored, so the worktree has no copy of this file: give the skill this file's path in the main checkout. If the worktree's directory isn't git-ignored, adding it to `.gitignore` is a commit on `main`, which needs the user's word.

**Goal:** Resolve the apps a device needs from the Obtainium Emulation Pack exactly as Obtainium would, download them, read them, decide per app, and install them, via `reap plan`, `reap apply` and `reap pack`.

**Architecture:**
- **Pack and resolver.** Fetch the pack release, then resolve each entry to one APK URL with a port of Obtainium's GitHub and HTML sources (`docs/topics/pack.md`).
- **APKs.** Cache APKs by URL. Read their manifest and signers with small parsers of reap's own.
- **Decisions.** Decide per app as `docs/topics/install.md#outcomes` describes. Install through the device layer from impl-01, and record the result in the device's state.
- **Steps.** All of this runs as the apps and grants steps of a pipeline, under the step contract in `docs/architecture.md#steps`. The step order lives only in `pipeline.default_steps`, so impl-03 and impl-04 each add a step without touching anything else.

**Tech Stack:** Python ≥3.11 standard library (`urllib`, `html.parser`, `zipfile`, `struct`, `hashlib`), PyYAML, pytest.

**Spec:** `docs/spec.md` features 5, 6, 9, 10. The mechanisms are in `docs/topics/pack.md` (resolver, refusals, HTTP) and `docs/topics/install.md` (wanted apps, outcomes, signer check, grants, errors, state). Code layout and the step contract are in `docs/architecture.md`.

**Prerequisite:** impl-01 is complete. This plan uses `reap.device.adb`, `reap.device.facts`, `reap.config.*`, `reap.commands.common`, `tests/fakes.py` and the `reap.cli.commands()` registry.

## Global Constraints

- **Obtainium is the authority for resolution.** For the same entry, reap must pick the same APK Obtainium would. The functions to port are named in `docs/topics/pack.md`. If code and doc disagree, re-read Obtainium's source and fix whichever is wrong.
- **HTTPS only.** Any `http://` URL, including one reached by a redirect, is an error.
- **User-Agent** is `reap/<version>`, plus ` (+<project URL>)` once `reap.PROJECT_URL` is set. A pack entry's `User-Agent` header is never sent.
- **Never** uninstall, downgrade, clear data, or bypass `INSTALL_FAILED_DEPRECATED_SDK_VERSION` (`docs/topics/install.md#safety-rules`).
- **Upgrades** compare versionCode only.
- **No real network in tests.** Tests use `tests/fakenet.py`. The single opt-in live test is skipped unless `REAP_LIVE=1`.
- **Layers:** every import follows `docs/architecture.md#layers`. `tests/test_architecture.py` (impl-01 Task 12) checks it. New units in this plan (`reap.net`, `reap.pack`, `reap.apk`, `reap.state`, `reap.run`, `reap.install`, `reap.pipeline`) are already in the table.
- **Git:** work on branch `impl-02-pack-and-install`, not `main`. The subagent-driven-development implementer commits each task on that branch. The user authorized that on 2026-10-12, asked whether subagents could commit each task on the plan branch: "yes they can. the sub agent approach doesn't work without it". Quote it in each implementer's brief. Merging into `main`, pushing, or opening a PR still needs the user's word.

## Review Focus

1. **A release with only `.xapk` assets for an app.** It must be refused with a clear message, not fall back to an older `.apk` release, which Obtainium wouldn't do. Test in Task 7, `test_a_chosen_bundle_is_refused`.
2. **A server that redirects to `http://`.** It must be refused. Test in Task 1, `test_redirect_to_http_is_refused`.
3. **An app already installed from another source (Play Store, another fork).** Signers differ, so the app is blocked with the explanation and not reinstalled. Test in Task 12, `test_signer_mismatch_blocks_with_the_explanation`.
4. **An extra APK with the same package as a pack app.** The extra wins and the plan says so. Two extras with the same package is a problem. Tests in Task 16, `test_extra_apk_supersedes_pack_app` and `test_two_extras_with_one_package_is_a_problem`.
5. **A corrupt cached download (`INSTALL_PARSE_FAILED_*`).** The cache entry must be dropped so the next run downloads it again. Test in Task 15, `test_parse_failure_forgets_the_download`.
6. **An app whose install fails during `apply`,** for example because the device is out of storage. The failure is reported, nothing that needs the app is attempted (no grant), and the run carries on. Test in Task 16, `test_a_failed_install_is_reported_and_not_granted`.

---

### Task 1: HTTP client, and the fake web for tests

**Files:**
- Modify: `src/reap/__init__.py` (add `PROJECT_URL`)
- Modify: `src/reap/errors.py` (add `NetError`, `ResolveError`, `ApkError`)
- Create: `src/reap/net.py`
- Create: `tests/fakenet.py`
- Create: `tests/test_net.py`

**Interfaces:**
- Produces:
  - `reap.PROJECT_URL: str | None`
  - errors: `NetError(ReapError)`, `ResolveError(ReapError)`, `ApkError(ReapError)`
  - `reap.net.Response(status: int, url: str, headers: dict[str, str], body: bytes)`, with `.text()` and `.json()`
  - `reap.net.Http(agent=None, github_token=None, transport=None)`, with `.has_token -> bool` and:
    - `.get(url, headers=None) -> Response`, which raises `NetError` on HTTP ≥ 400 or a non-HTTPS URL;
    - `.get_json(url, headers=None)`;
    - `.download(url, dest: Path, headers=None) -> Response`, which streams to `dest` and returns status 200 or 304
  - `reap.net.user_agent() -> str`
  - `tests.fakenet.FakeWeb(pages: dict[str, Page])`, where `Page(body=b"", status=200, headers=None, final_url=None)`, with `.requests` (a list of `(url, headers)`)

- [x] **Step 1: Write the failing tests**

`tests/fakenet.py`:

```python
"""A stand-in for the network. Unknown URLs fail the test."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import BinaryIO

from reap.net import Response


@dataclass
class Page:
    body: bytes = b""
    status: int = 200
    headers: dict[str, str] = field(default_factory=dict)
    final_url: str | None = None


class FakeWeb:
    def __init__(self, pages: dict[str, Page | bytes | str]):
        self.pages = {
            url: page if isinstance(page, Page) else Page(page.encode() if isinstance(page, str) else page)
            for url, page in pages.items()
        }
        self.requests: list[tuple[str, dict[str, str]]] = []

    def __call__(self, request, sink: BinaryIO | None = None) -> Response:
        url = request.full_url
        headers = {k.lower(): v for k, v in request.header_items()}
        self.requests.append((url, headers))
        if url not in self.pages:
            raise AssertionError(f"FakeWeb: unexpected request {url}")
        page = self.pages[url]
        body = page.body
        if page.status == 304:
            body = b""
        if sink is not None:
            sink.write(body)
            body = b""
        return Response(page.status, page.final_url or url, {k.lower(): v for k, v in page.headers.items()}, body)
```

`tests/test_net.py`:

```python
import pytest

from reap import __version__
from reap.errors import NetError
from reap.net import Http, user_agent
from tests.fakenet import FakeWeb, Page


def test_user_agent_is_honest():
    assert user_agent() == f"reap/{__version__}"


def test_get_sends_reaps_user_agent_and_drops_any_other():
    web = FakeWeb({"https://example.org/": "hi"})
    Http(transport=web).get("https://example.org/", {"User-Agent": "Obtainium/1.0", "X-Thing": "1"})
    _url, headers = web.requests[0]
    assert headers["user-agent"] == f"reap/{__version__}"
    assert headers["x-thing"] == "1"


def test_github_api_gets_the_token_and_accept_header():
    web = FakeWeb({"https://api.github.com/repos/a/b/releases": "[]"})
    Http(github_token="tok", transport=web).get_json("https://api.github.com/repos/a/b/releases")
    _url, headers = web.requests[0]
    assert headers["authorization"] == "Bearer tok"
    assert headers["accept"] == "application/vnd.github+json"


def test_token_is_not_sent_elsewhere():
    web = FakeWeb({"https://example.org/": "x"})
    Http(github_token="tok", transport=web).get("https://example.org/")
    assert "authorization" not in web.requests[0][1]


def test_plain_http_is_refused():
    with pytest.raises(NetError, match="HTTPS"):
        Http(transport=FakeWeb({})).get("http://example.org/")


def test_redirect_to_http_is_refused():
    web = FakeWeb({"https://example.org/a": Page(b"x", final_url="http://example.org/a")})
    with pytest.raises(NetError, match="HTTPS"):
        Http(transport=web).get("https://example.org/a")


def test_http_errors_raise_with_the_status():
    web = FakeWeb({"https://example.org/missing": Page(b"", status=404)})
    with pytest.raises(NetError, match="404"):
        Http(transport=web).get("https://example.org/missing")


def test_download_streams_to_a_file_and_passes_304(tmp_path):
    web = FakeWeb({
        "https://example.org/a.apk": Page(b"APK", headers={"ETag": '"v1"'}),
        "https://example.org/b.apk": Page(status=304),
    })
    http = Http(transport=web)
    first = http.download("https://example.org/a.apk", tmp_path / "a.part")
    assert (first.status, (tmp_path / "a.part").read_bytes(), first.headers["etag"]) == (200, b"APK", '"v1"')
    second = http.download("https://example.org/b.apk", tmp_path / "b.part", {"If-None-Match": '"v1"'})
    assert second.status == 304
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_net.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.net'`.

- [x] **Step 3: Write the implementation**

Add to `src/reap/__init__.py`:

```python
# The public repository URL, sent in the User-Agent once the project is published (docs/topics/pack.md#http).
PROJECT_URL: str | None = None
```

Append to `src/reap/errors.py`:

```python
class NetError(ReapError):
    """A download or API request failed."""


class ResolveError(ReapError):
    """A pack entry could not be resolved to one APK."""


class ApkError(ReapError):
    """A file is not a readable APK."""
```

`src/reap/net.py`:

```python
"""reap's only HTTP client: HTTPS only, honest User-Agent (docs/topics/pack.md#http)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Callable
from urllib.parse import urlparse

import reap
from reap.errors import NetError

_TIMEOUT = 60
_CHUNK = 1 << 16


@dataclass(frozen=True)
class Response:
    status: int
    url: str
    headers: dict[str, str]
    body: bytes

    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.body)


Transport = Callable[[urllib.request.Request, "BinaryIO | None"], Response]


def user_agent() -> str:
    return f"reap/{reap.__version__}" + (f" (+{reap.PROJECT_URL})" if reap.PROJECT_URL else "")


def _urllib_transport(request: urllib.request.Request, sink: BinaryIO | None = None) -> Response:
    try:
        response = urllib.request.urlopen(request, timeout=_TIMEOUT)
    except urllib.error.HTTPError as exc:
        headers = {k.lower(): v for k, v in (exc.headers or {}).items()}
        return Response(exc.code, exc.geturl() or request.full_url, headers, b"")
    except urllib.error.URLError as exc:
        raise NetError(f"{request.full_url}: {exc.reason}") from exc
    with response:
        headers = {k.lower(): v for k, v in response.headers.items()}
        if sink is None:
            return Response(response.status, response.geturl(), headers, response.read())
        while chunk := response.read(_CHUNK):
            sink.write(chunk)
        return Response(response.status, response.geturl(), headers, b"")


def _require_https(url: str) -> None:
    if urlparse(url).scheme.lower() != "https":
        raise NetError(f"refusing {url}: reap only uses HTTPS")


class Http:
    def __init__(self, agent: str | None = None, github_token: str | None = None, transport: Transport | None = None):
        self._user_agent = agent or user_agent()
        self._token = github_token if github_token is not None else os.environ.get("GITHUB_TOKEN") or None
        self._transport = transport or _urllib_transport

    @property
    def has_token(self) -> bool:
        return bool(self._token)

    def _request(self, url: str, headers: dict[str, str] | None) -> urllib.request.Request:
        _require_https(url)
        merged = {k: v for k, v in (headers or {}).items() if k.lower() != "user-agent"}
        merged["User-Agent"] = self._user_agent
        if urlparse(url).hostname == "api.github.com":
            merged["Accept"] = "application/vnd.github+json"
            if self._token:
                merged["Authorization"] = f"Bearer {self._token}"
        return urllib.request.Request(url, headers=merged)

    def _send(self, url: str, headers: dict[str, str] | None, sink: BinaryIO | None) -> Response:
        response = self._transport(self._request(url, headers), sink)
        _require_https(response.url)
        if response.status >= 400:
            raise NetError(f"{url}: HTTP {response.status}")
        return response

    def get(self, url: str, headers: dict[str, str] | None = None) -> Response:
        return self._send(url, headers, None)

    def get_json(self, url: str, headers: dict[str, str] | None = None) -> Any:
        return self.get(url, headers).json()

    def download(self, url: str, dest: Path, headers: dict[str, str] | None = None) -> Response:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as sink:
            return self._send(url, headers, sink)
```

`urllib` raises `HTTPError` for 304 when a conditional request is answered "not modified". The
transport returns it as a `Response` with status 304, which `_send` lets through because it is below
400.

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_net.py -v`
Expected: 8 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/__init__.py src/reap/errors.py src/reap/net.py tests/fakenet.py tests/test_net.py
git commit -m "feat: HTTPS-only HTTP client with honest User-Agent"
```

---

### Task 2: Pack entries and the refusal rules

**Files:**
- Create: `src/reap/pack/__init__.py` (empty)
- Create: `src/reap/pack/model.py`
- Create: `src/reap/pack/settings.py`
- Create: `tests/test_pack_model.py`

**Interfaces:**
- Produces:
  - `reap.pack.model.PackEntry(id, name, url, source, preferred_apk_index: int, settings: dict, allow_id_change: bool, raw: dict)`, with `.track_only -> bool`
  - `reap.pack.model.Pack(tag, variant, entries: tuple[PackEntry, ...])`, with `.by_id(id) -> PackEntry | None`
  - parsers: `parse_entry(raw) -> PackEntry`, `parse_pack(data, tag, variant) -> Pack`
  - `entry_from_source(key, source) -> PackEntry`, for an inline source; its `raw` is `{}`
  - `reap.pack.settings.refusal_reasons(entry) -> list[str]`
  - `reap.pack.settings.STEP_KEYS`

- [x] **Step 1: Write the failing tests**

`tests/test_pack_model.py`:

```python
import json

from reap.pack.model import Pack, entry_from_source, parse_entry, parse_pack
from reap.pack.settings import refusal_reasons


def raw_entry(**settings):
    base = {"sortMethodChoice": "date", "fallbackToOlderReleases": True, "apkFilterRegEx": ""}
    base.update(settings)
    return {
        "id": "org.example.app", "url": "https://github.com/o/r", "author": "o", "name": "App",
        "preferredApkIndex": 0, "additionalSettings": json.dumps(base), "categories": ["Emulator"],
        "overrideSource": "GitHub", "allowIdChange": False,
    }


def test_parse_entry_decodes_the_settings_string():
    entry = parse_entry(raw_entry(apkFilterRegEx="vanilla"))
    assert entry.settings["apkFilterRegEx"] == "vanilla"
    assert entry.source == "GitHub"
    assert entry.preferred_apk_index == 0
    assert entry.raw["id"] == "org.example.app"


def test_missing_preferred_index_is_minus_one_like_obtainium():
    raw = raw_entry()
    raw["preferredApkIndex"] = None
    assert parse_entry(raw).preferred_apk_index == -1


def test_pack_lookup_by_id():
    pack = parse_pack({"apps": [raw_entry()], "settings": {}}, "v7.19.0", "standard")
    assert isinstance(pack, Pack)
    assert pack.by_id("org.example.app").name == "App"
    assert pack.by_id("nope") is None


def test_inline_source_becomes_an_entry():
    entry = entry_from_source("obtainium", {
        "url": "https://github.com/ImranR98/Obtainium", "overrideSource": "GitHub",
        "additionalSettings": {"apkFilterRegEx": "fdroid", "invertAPKFilter": True, "sortMethodChoice": "date"},
    })
    assert (entry.id, entry.source, entry.raw) == ("obtainium", "GitHub", {})
    assert refusal_reasons(entry) == []


def test_a_plain_entry_is_not_refused():
    assert refusal_reasons(parse_entry(raw_entry(verifyLatestTag=True, filterByLinkText=False))) == []


def test_refusals_are_all_reported():
    raw = raw_entry(includeZips=True, zippedApkFilterRegEx="x", sortMethodChoice="smartname", someNewSetting=1)
    reasons = refusal_reasons(parse_entry(raw))
    assert "includeZips is on" in reasons
    assert "zippedApkFilterRegEx is set" in reasons
    assert "sortMethodChoice is 'smartname', not 'date'" in reasons
    assert "unknown setting someNewSetting" in reasons


def test_unsupported_source_types_are_refused():
    raw = raw_entry()
    raw["overrideSource"] = "GitLab"
    assert "source type GitLab is not supported (only GitHub and HTML)" in refusal_reasons(parse_entry(raw))


def test_missing_sort_method_means_obtainiums_default_and_is_refused():
    raw = raw_entry()
    settings = json.loads(raw["additionalSettings"])
    del settings["sortMethodChoice"]
    raw["additionalSettings"] = json.dumps(settings)
    assert "sortMethodChoice is 'smartname-datefallback', not 'date'" in refusal_reasons(parse_entry(raw))


def test_html_entries_have_no_sort_method_and_are_not_refused_for_it():
    raw = raw_entry()
    settings = json.loads(raw["additionalSettings"])
    del settings["sortMethodChoice"]
    raw["additionalSettings"] = json.dumps(settings)
    raw["overrideSource"] = "HTML"
    assert refusal_reasons(parse_entry(raw)) == []


def test_unknown_intermediate_step_keys_are_refused():
    step = {"customLinkFilterRegex": "x", "somethingNew": True}
    raw = raw_entry(intermediateLink=[step])
    raw["overrideSource"] = "HTML"
    assert "unknown intermediate-link setting somethingNew" in refusal_reasons(parse_entry(raw))
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_pack_model.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.pack'`.

- [x] **Step 3: Write the implementation**

`src/reap/pack/__init__.py`: an empty file.

`src/reap/pack/model.py`:

```python
"""Pack entries as reap reads them (docs/topics/pack.md#entry-format)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PackEntry:
    id: str
    name: str
    url: str
    source: str
    preferred_apk_index: int
    settings: dict[str, Any]
    allow_id_change: bool
    raw: dict[str, Any]

    @property
    def track_only(self) -> bool:
        return self.settings.get("trackOnly") is True


@dataclass(frozen=True)
class Pack:
    tag: str
    variant: str
    entries: tuple[PackEntry, ...]

    def by_id(self, entry_id: str) -> PackEntry | None:
        return next((e for e in self.entries if e.id == entry_id), None)


def parse_entry(raw: dict[str, Any]) -> PackEntry:
    settings = raw.get("additionalSettings") or "{}"
    if isinstance(settings, str):
        settings = json.loads(settings)
    index = raw.get("preferredApkIndex")
    return PackEntry(
        id=str(raw["id"]),
        name=str(raw.get("name", "")),
        url=str(raw["url"]),
        source=str(raw.get("overrideSource") or ""),
        preferred_apk_index=-1 if index is None else int(index),
        settings=dict(settings),
        allow_id_change=bool(raw.get("allowIdChange")),
        raw=raw,
    )


def parse_pack(data: dict[str, Any], tag: str, variant: str) -> Pack:
    return Pack(tag, variant, tuple(parse_entry(raw) for raw in data.get("apps", [])))


def entry_from_source(key: str, source: dict[str, Any]) -> PackEntry:
    """A built-in inline source (Obtainium itself) in the shape of a pack entry."""
    return PackEntry(
        id=key,
        name=key,
        url=str(source["url"]),
        source=str(source.get("overrideSource") or ""),
        preferred_apk_index=-1,
        settings=dict(source.get("additionalSettings") or {}),
        allow_id_change=False,
        raw={},
    )
```

`src/reap/pack/settings.py`:

```python
"""Which entry settings reap implements, ignores or refuses (docs/topics/pack.md#settings-reap-refuses)."""

from __future__ import annotations

from reap.pack.model import PackEntry

SUPPORTED_SOURCES = ("GitHub", "HTML")
OBTAINIUM_DEFAULT_SORT = "smartname-datefallback"
IMPLEMENTED = {
    "includePrereleases", "fallbackToOlderReleases", "filterReleaseTitlesByRegEx",
    "filterReleaseNotesByRegEx", "verifyLatestTag", "sortMethodChoice", "apkFilterRegEx",
    "invertAPKFilter", "autoApkFilterByArch", "trackOnly", "intermediateLink",
    "customLinkFilterRegex", "filterByLinkText", "matchLinksOutsideATags", "skipSort",
    "reverseSort", "sortByLastLinkSegment", "requestHeader", "versionExtractionRegEx",
    "matchGroupToUse", "versionExtractWholePage",
}
IGNORED = {
    "about", "appName", "appAuthor", "versionDetection", "releaseTitleAsVersion",
    "releaseDateAsVersion", "useVersionCodeAsOSVersion", "defaultPseudoVersioningMethod",
    "skipUpdateNotifications", "exemptFromBackgroundUpdates", "refreshBeforeDownload",
    "shizukuPretendToBeGooglePlay",
}
REFUSED_WHEN_TRUE = ("includeZips", "allowInsecure", "useLatestAssetDateAsReleaseDate", "directAPKLink")
REFUSED_WHEN_SET = ("zippedApkFilterRegEx", "github-creds", "GHReqPrefix")
STEP_KEYS = {
    "customLinkFilterRegex", "filterByLinkText", "skipSort", "reverseSort",
    "sortByLastLinkSegment", "matchLinksOutsideATags", "autoLinkFilterByArch",
}
_KNOWN = IMPLEMENTED | IGNORED | set(REFUSED_WHEN_TRUE) | set(REFUSED_WHEN_SET)


def refusal_reasons(entry: PackEntry) -> list[str]:
    s = entry.settings
    reasons = []
    if entry.source not in SUPPORTED_SOURCES:
        reasons.append(f"source type {entry.source or '(none)'} is not supported (only GitHub and HTML)")
    reasons += [f"{key} is on" for key in REFUSED_WHEN_TRUE if s.get(key) is True]
    reasons += [f"{key} is set" for key in REFUSED_WHEN_SET if s.get(key)]
    if entry.source == "GitHub":
        sort = s.get("sortMethodChoice", OBTAINIUM_DEFAULT_SORT)
        if sort != "date":
            reasons.append(f"sortMethodChoice is {sort!r}, not 'date'")
    reasons += [f"unknown setting {key}" for key in sorted(set(s) - _KNOWN)]
    for step in s.get("intermediateLink") or []:
        reasons += [f"unknown intermediate-link setting {key}" for key in sorted(set(step) - STEP_KEYS)]
    return reasons
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_pack_model.py -v`
Expected: 10 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/pack tests/test_pack_model.py
git commit -m "feat: pack entries and refusal rules"
```

---

### Task 3: Fetching and caching the pack

**Files:**
- Create: `src/reap/pack/fetch.py`
- Create: `tests/test_pack_fetch.py`

**Interfaces:**
- Consumes: `Http` (Task 1); `parse_pack` (Task 2); `ResolveError`.
- Produces:
  - `reap.pack.fetch.asset_name(tag, variant) -> str`
  - `reap.pack.fetch.fetch_pack(http, cache_dir: Path, version: str, variant: str) -> Pack`
  - `reap.pack.fetch.PACK_API = "https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack"`

- [x] **Step 1: Write the failing tests**

`tests/test_pack_fetch.py`:

```python
import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.fetch import PACK_API, asset_name, fetch_pack
from tests.fakenet import FakeWeb

PACK = {"apps": [{"id": "a.b", "url": "https://github.com/o/r", "name": "A", "overrideSource": "GitHub",
                  "preferredApkIndex": 0, "additionalSettings": "{}"}], "settings": {}}


def release(tag):
    return json.dumps({"tag_name": tag, "assets": [
        {"name": f"obtainium-emulation-pack-{tag}.json", "browser_download_url": f"https://dl.example/std-{tag}.json"},
        {"name": f"obtainium-emulation-pack-dual-screen-{tag}.json", "browser_download_url": f"https://dl.example/dual-{tag}.json"},
    ]})


def test_asset_names():
    assert asset_name("v7.19.0", "standard") == "obtainium-emulation-pack-v7.19.0.json"
    assert asset_name("v7.19.0", "dual-screen") == "obtainium-emulation-pack-dual-screen-v7.19.0.json"


def test_latest_resolves_the_tag_and_caches_the_variant(tmp_path):
    web = FakeWeb({f"{PACK_API}/releases/latest": release("v7.19.0"), "https://dl.example/dual-v7.19.0.json": json.dumps(PACK)})
    pack = fetch_pack(Http(transport=web), tmp_path, "latest", "dual-screen")
    assert (pack.tag, pack.variant, pack.entries[0].id) == ("v7.19.0", "dual-screen", "a.b")
    assert (tmp_path / "v7.19.0" / "dual-screen.json").exists()


def test_a_cached_pinned_tag_needs_no_network(tmp_path):
    (tmp_path / "v7.18.0").mkdir()
    (tmp_path / "v7.18.0" / "standard.json").write_text(json.dumps(PACK), encoding="utf-8")
    pack = fetch_pack(Http(transport=FakeWeb({})), tmp_path, "v7.18.0", "standard")
    assert pack.tag == "v7.18.0"


def test_latest_reuses_the_cached_file_for_a_known_tag(tmp_path):
    (tmp_path / "v7.19.0").mkdir()
    (tmp_path / "v7.19.0" / "standard.json").write_text(json.dumps(PACK), encoding="utf-8")
    web = FakeWeb({f"{PACK_API}/releases/latest": release("v7.19.0")})
    fetch_pack(Http(transport=web), tmp_path, "latest", "standard")
    assert [url for url, _ in web.requests] == [f"{PACK_API}/releases/latest"]


def test_a_release_without_the_variant_is_an_error(tmp_path):
    web = FakeWeb({f"{PACK_API}/releases/tags/v1.0.0": json.dumps({"tag_name": "v1.0.0", "assets": []})})
    with pytest.raises(ResolveError, match="obtainium-emulation-pack-v1.0.0.json"):
        fetch_pack(Http(transport=web), tmp_path, "v1.0.0", "standard")
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_pack_fetch.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.pack.fetch'`.

- [x] **Step 3: Write the implementation**

`src/reap/pack/fetch.py`:

```python
"""Fetches a pack release asset and caches it by tag (docs/topics/pack.md#releases)."""

from __future__ import annotations

import json
from pathlib import Path

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.model import Pack, parse_pack

PACK_API = "https://api.github.com/repos/RJNY/Obtainium-Emulation-Pack"


def asset_name(tag: str, variant: str) -> str:
    middle = "" if variant == "standard" else "dual-screen-"
    return f"obtainium-emulation-pack-{middle}{tag}.json"


def _load(path: Path, tag: str, variant: str) -> Pack:
    return parse_pack(json.loads(path.read_text(encoding="utf-8")), tag, variant)


def fetch_pack(http: Http, cache_dir: Path, version: str, variant: str) -> Pack:
    if version != "latest":
        cached = cache_dir / version / f"{variant}.json"
        if cached.exists():
            return _load(cached, version, variant)
    url = f"{PACK_API}/releases/latest" if version == "latest" else f"{PACK_API}/releases/tags/{version}"
    release = http.get_json(url)
    tag = release["tag_name"]
    cached = cache_dir / tag / f"{variant}.json"
    if not cached.exists():
        name = asset_name(tag, variant)
        asset = next((a for a in release.get("assets", []) if a.get("name") == name), None)
        if asset is None:
            raise ResolveError(f"pack release {tag} has no {name}")
        body = http.get(asset["browser_download_url"]).body
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(body)
    return _load(cached, tag, variant)
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_pack_fetch.py -v`
Expected: 5 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/pack/fetch.py tests/test_pack_fetch.py
git commit -m "feat: fetch and cache pack releases"
```

---

### Task 4: Obtainium's string ordering and APK choice

**Files:**
- Create: `src/reap/pack/compare.py`
- Create: `src/reap/pack/choose.py`
- Create: `tests/test_choose.py`

**Interfaces:**
- Produces:
  - `reap.pack.compare.compare_alphanumeric(a: str, b: str) -> int`, a port of Obtainium's `lib/utils/string_compare.dart`
  - `reap.pack.choose.Candidate(name: str, url: str)`
  - constants: `APK_TYPES`, `BUNDLE_TYPES`, `ABI_ALIASES`
  - `is_apk_type(name) -> bool`
  - filters: `filter_apks(cands, regex, invert) -> list[Candidate]`, `filter_by_arch(cands, abis) -> list[Candidate]`
  - `pick(cands, preferred_index) -> Candidate | None`

- [x] **Step 1: Write the failing tests**

`tests/test_choose.py`:

```python
from functools import cmp_to_key

from reap.pack.choose import Candidate, filter_apks, filter_by_arch, is_apk_type, pick
from reap.pack.compare import compare_alphanumeric


def c(*names):
    return [Candidate(n, f"https://dl.example/{n}") for n in names]


def test_digit_runs_compare_as_numbers():
    names = ["v1.10.apk", "v1.9.apk", "v1.2.apk"]
    assert sorted(names, key=cmp_to_key(compare_alphanumeric)) == ["v1.2.apk", "v1.9.apk", "v1.10.apk"]


def test_number_sorts_after_text_and_shorter_first():
    assert compare_alphanumeric("1", "a") == 1
    assert compare_alphanumeric("a", "1") == -1
    assert compare_alphanumeric("app", "app2") == -1
    assert compare_alphanumeric("same", "same") == 0


def test_apk_types_include_bundles():
    assert is_apk_type("x.APK") and is_apk_type("x.xapk") and is_apk_type("x.apkm") and is_apk_type("x.apks")
    assert not is_apk_type("x.apk.sha256")


def test_filter_apks_and_invert():
    cands = c("app-release.apk", "app-fdroid-release.apk")
    assert [x.name for x in filter_apks(cands, "fdroid", False)] == ["app-fdroid-release.apk"]
    assert [x.name for x in filter_apks(cands, "fdroid", True)] == ["app-release.apk"]
    assert filter_apks(cands, "", False) == cands


def test_arch_filter_takes_the_first_abi_that_narrows():
    cands = c("app-arm64-v8a-release.apk", "app-armeabi-v7a-release.apk", "app-release.apk", "app-x86_64-release.apk")
    assert [x.name for x in filter_by_arch(cands, ("arm64-v8a", "armeabi-v7a"))] == ["app-arm64-v8a-release.apk"]


def test_arch_filter_uses_aliases_and_ignores_case():
    assert [x.name for x in filter_by_arch(c("Emu-AARCH64.apk", "Emu-x86.apk"), ("arm64-v8a",))] == ["Emu-AARCH64.apk"]


def test_arch_filter_keeps_all_when_nothing_narrows():
    cands = c("a.apk", "b.apk")
    assert filter_by_arch(cands, ("arm64-v8a",)) == cands


def test_pick_clamps_the_index_like_obtainium():
    cands = c("a.apk", "b.apk")
    assert pick(cands, -1).name == "a.apk"
    assert pick(cands, 1).name == "b.apk"
    assert pick(cands, 4).name == "b.apk"
    assert pick([], 0) is None
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_choose.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.pack.compare'`.

- [x] **Step 3: Write the implementation**

`src/reap/pack/compare.py`:

```python
"""Obtainium's compareAlphaNumeric (lib/utils/string_compare.dart): digit runs compare as numbers."""

from __future__ import annotations


def _is_digit(part: str) -> bool:
    return bool(part) and "0" <= part[0] <= "9"


def _split(text: str) -> list[str]:
    if not text:
        return []
    parts, buffer = [], text[0]
    numeric = _is_digit(text[0])
    for char in text[1:]:
        if _is_digit(char) == numeric:
            buffer += char
        else:
            parts.append(buffer)
            buffer, numeric = char, _is_digit(char)
    parts.append(buffer)
    return parts


def _cmp(a, b) -> int:
    return (a > b) - (a < b)


def compare_alphanumeric(a: str, b: str) -> int:
    a_parts, b_parts = _split(a), _split(b)
    for a_part, b_part in zip(a_parts, b_parts):
        a_num, b_num = _is_digit(a_part), _is_digit(b_part)
        if a_num and b_num:
            result = _cmp(int(a_part), int(b_part))
        elif not a_num and not b_num:
            result = _cmp(a_part, b_part)
        else:
            return 1 if a_num else -1
        if result:
            return result
    return _cmp(len(a_parts), len(b_parts))
```

`src/reap/pack/choose.py`:

```python
"""Narrowing candidates to one APK, in Obtainium's order (docs/topics/pack.md#choosing-one-apk)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

APK_TYPES = (".apk", ".xapk", ".apkm", ".apks")
BUNDLE_TYPES = (".xapk", ".apkm", ".apks")
ABI_ALIASES = {"arm64-v8a": ("aarch64", "arm64"), "armeabi-v7a": ("armv7", "armeabi"), "x86_64": ("x64",)}


@dataclass(frozen=True)
class Candidate:
    name: str
    url: str


def is_apk_type(name: str) -> bool:
    return name.lower().endswith(APK_TYPES)


def filter_apks(cands: Iterable[Candidate], regex: str | None, invert: bool | None) -> list[Candidate]:
    cands = list(cands)
    if not regex:
        return cands
    pattern = re.compile(regex)
    return [x for x in cands if bool(pattern.search(x.name)) != bool(invert)]


def filter_by_arch(cands: Sequence[Candidate], abis: Sequence[str]) -> list[Candidate]:
    cands = list(cands)
    if len(cands) <= 1:
        return cands
    for abi in abis:
        variants = (abi, *ABI_ALIASES.get(abi, ()))
        pattern = re.compile(".*(?:" + "|".join(re.escape(v) for v in variants) + ").*", re.IGNORECASE)
        narrowed = [x for x in cands if pattern.search(x.name)]
        if narrowed and len(narrowed) < len(cands):
            return narrowed
    return cands


def pick(cands: Sequence[Candidate], preferred_index: int) -> Candidate | None:
    if not cands:
        return None
    index = min(preferred_index, len(cands) - 1)
    return cands[max(index, 0)]
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_choose.py -v`
Expected: 8 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/pack/compare.py src/reap/pack/choose.py tests/test_choose.py
git commit -m "feat: Obtainium string ordering and APK choice"
```

---

### Task 5: The GitHub source

**Files:**
- Create: `src/reap/pack/github.py`
- Create: `tests/test_github_source.py`

**Interfaces:**
- Consumes: `Http`, `PackEntry`, `Candidate`, `is_apk_type`, `filter_apks`, `ResolveError`.
- Produces:
  - `reap.pack.github.Found(version: str, candidates: list[Candidate])`; the HTML source in Task 6 returns the same type
  - `reap.pack.github.resolve_github(entry, http) -> Found`

The port follows `_fetchReleaseDetails`, `_sortGitHubReleases` (date), `_positionLatestRelease` and
`_selectGitHubTargetRelease` in Obtainium's `lib/app_sources/github.dart`, as summarised in
`docs/topics/pack.md`. The pack has no minimum-age settings, so `minAgeDays` is 0.

- [x] **Step 1: Write the failing tests**

`tests/test_github_source.py`:

```python
import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.github import resolve_github
from reap.pack.model import PackEntry
from tests.fakenet import FakeWeb

API = "https://api.github.com/repos/o/r/releases"


def entry(**settings):
    base = {"fallbackToOlderReleases": True, "sortMethodChoice": "date"}
    base.update(settings)
    return PackEntry("org.example", "Example", "https://github.com/o/r", "GitHub", 0, base, False, {})


def rel(tag, date, *assets, prerelease=False, draft=False, name=None, body=""):
    return {"tag_name": tag, "name": name if name is not None else tag, "published_at": date,
            "prerelease": prerelease, "draft": draft, "body": body,
            "assets": [{"name": a, "browser_download_url": f"https://github.com/o/r/releases/download/{tag}/{a}"} for a in assets]}


def resolve(releases, latest=None, **settings):
    pages = {f"{API}?per_page=100": json.dumps(releases)}
    if latest is not None:
        pages[f"{API}/latest"] = json.dumps(latest)
    return resolve_github(entry(**settings), Http(transport=FakeWeb(pages)))


def test_newest_by_date_wins_regardless_of_api_order():
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "a-v1.apk"), rel("v2", "2026-02-01T00:00:00Z", "a-v2.apk")])
    assert found.version == "v2"
    assert [x.name for x in found.candidates] == ["a-v2.apk"]


def test_prereleases_and_drafts_are_skipped():
    found = resolve([
        rel("v3", "2026-03-01T00:00:00Z", "a.apk", prerelease=True),
        rel("v2", "2026-02-01T00:00:00Z", "a.apk", draft=True),
        rel("v1", "2026-01-01T00:00:00Z", "a.apk"),
    ], fallbackToOlderReleases=False)
    assert found.version == "v1"


def test_without_fallback_the_first_eligible_release_must_match():
    releases = [rel("v2", "2026-02-01T00:00:00Z", "notes.txt"), rel("v1", "2026-01-01T00:00:00Z", "a.apk")]
    with pytest.raises(ResolveError, match="no release"):
        resolve(releases, fallbackToOlderReleases=False)
    assert resolve(releases, fallbackToOlderReleases=True).version == "v1"


def test_apk_filter_applies_to_asset_names():
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "azahar-vanilla.apk", "azahar-other.apk")], apkFilterRegEx="vanilla")
    assert [x.name for x in found.candidates] == ["azahar-vanilla.apk"]


def test_bundles_stay_candidates():
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "a.xapk", "a.apk.sha256")])
    assert [x.name for x in found.candidates] == ["a.xapk"]


def test_title_filter_uses_tag_when_name_is_empty():
    found = resolve([
        rel("stable-2", "2026-02-01T00:00:00Z", "a.apk", name=""),
        rel("nightly-3", "2026-03-01T00:00:00Z", "a.apk", name=""),
    ], filterReleaseTitlesByRegEx="^stable")
    assert found.version == "stable-2"


def test_verify_latest_tag_puts_githubs_latest_first():
    older_but_latest = rel("v5", "2026-01-01T00:00:00Z", "a-v5.apk")
    newer = rel("v6-beta", "2026-02-01T00:00:00Z", "a-v6.apk")
    found = resolve([newer, older_but_latest], latest=older_but_latest, verifyLatestTag=True)
    assert found.version == "v5"


def test_verify_latest_tag_adds_a_latest_missing_from_the_list():
    latest = rel("v9", "2026-05-01T00:00:00Z", "a-v9.apk")
    found = resolve([rel("v1", "2026-01-01T00:00:00Z", "a-v1.apk")], latest=latest, verifyLatestTag=True)
    assert found.version == "v9"
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_github_source.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.pack.github'`.

- [x] **Step 3: Write the implementation**

`src/reap/pack/github.py`:

```python
"""Port of Obtainium's GitHub source (lib/app_sources/github.dart), 'date' sorting only."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.choose import Candidate, filter_apks, is_apk_type
from reap.pack.model import PackEntry

_YEAR_ZERO = datetime(1, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Found:
    version: str
    candidates: list[Candidate]


def _tag(release: dict[str, Any]) -> Any:
    tag = release.get("tag_name")
    return tag if tag is not None else release.get("name")


def _published(release: dict[str, Any]) -> datetime:
    value = release.get("published_at")
    if not isinstance(value, str):
        return _YEAR_ZERO
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return _YEAR_ZERO


def _owner_repo(url: str) -> tuple[str, str]:
    parts = [p for p in urlparse(url).path.split("/") if p]
    if len(parts) < 2:
        raise ResolveError(f"{url} does not name a GitHub owner and repository")
    return parts[0], parts[1]


def _position_latest(releases: list[dict], latest: dict | None) -> None:
    if latest is None or _tag(latest) is None or not releases or _tag(latest) == _tag(releases[-1]):
        return
    for index, release in enumerate(releases):
        if _tag(release) == _tag(latest):
            releases.append(releases.pop(index))
            return


def _select(releases: list[dict], s: dict[str, Any]) -> tuple[dict, list[Candidate]] | None:
    include_pre = s.get("includePrereleases") is True
    fallback = s.get("fallbackToOlderReleases") is True
    title_re = re.compile(s["filterReleaseTitlesByRegEx"]) if s.get("filterReleaseTitlesByRegEx") else None
    notes_re = re.compile(s["filterReleaseNotesByRegEx"]) if s.get("filterReleaseNotesByRegEx") else None
    skipped = 0
    for index, release in enumerate(releases):
        if not fallback and index > skipped:
            break
        if not include_pre and release.get("prerelease") is True:
            skipped += 1
            continue
        if release.get("draft") is True:
            skipped += 1
            continue
        title = release.get("name") or ""
        if not title.strip():
            title = str(release.get("tag_name") or "")
        if title_re and not title_re.search(title.strip()):
            continue
        if notes_re and not notes_re.search((release.get("body") or "").strip()):
            continue
        assets = [
            Candidate(a["name"], a["browser_download_url"])
            for a in release.get("assets", [])
            if is_apk_type(a.get("name", ""))
        ]
        candidates = filter_apks(assets, s.get("apkFilterRegEx"), s.get("invertAPKFilter"))
        if not candidates and s.get("trackOnly") is not True:
            continue
        return release, candidates
    return None


def resolve_github(entry: PackEntry, http: Http) -> Found:
    owner, repo = _owner_repo(entry.url)
    base = f"https://api.github.com/repos/{owner}/{repo}/releases"
    settings = entry.settings
    latest = http.get_json(f"{base}/latest") if settings.get("verifyLatestTag") is True else None
    releases = list(http.get_json(f"{base}?per_page=100"))
    if latest is not None and not any(_tag(r) == _tag(latest) for r in releases):
        releases = [latest, *releases]
    releases.sort(key=_published)
    _position_latest(releases, latest)
    releases.reverse()
    chosen = _select(releases, settings)
    if chosen is None:
        raise ResolveError(f"{entry.name}: no release with a matching APK in {owner}/{repo}")
    release, candidates = chosen
    return Found(version=str(_tag(release) or ""), candidates=candidates)
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_github_source.py -v`
Expected: 8 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/pack/github.py tests/test_github_source.py
git commit -m "feat: GitHub source ported from Obtainium"
```

---

### Task 6: The HTML source

**Files:**
- Create: `src/reap/pack/links.py`
- Create: `src/reap/pack/html.py`
- Create: `tests/test_html_source.py`

**Interfaces:**
- Consumes: `Http`, `PackEntry`, `Candidate`, `is_apk_type`, `filter_by_arch`, `compare_alphanumeric`, `Found` (Task 5), `ResolveError`.
- Produces:
  - `reap.pack.links.Link(url: str, text: str)`
  - `reap.pack.links.grab_links(body: str, page_url: str, settings: dict) -> list[Link]`, a port of `grabLinksCommon`
  - `reap.pack.links.links_in_lines(text) -> list[Link]`
  - `reap.pack.html.resolve_html(entry, http, abis) -> Found`, where `Found.candidates` always has exactly one item
  - `reap.pack.html.extract_version(regex, group, text) -> str | None`

- [x] **Step 1: Write the failing tests**

`tests/test_html_source.py`:

```python
import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.html import extract_version, resolve_html
from reap.pack.links import grab_links, links_in_lines
from reap.pack.model import PackEntry
from tests.fakenet import FakeWeb


def entry(url, **settings):
    base = {"sortMethodChoice": "date"}
    base.update(settings)
    return PackEntry("x", "X", url, "HTML", 0, base, False, {})


def test_anchor_links_are_absolute_and_keep_their_text():
    links = grab_links('<a href="/f/a-1.apk">Get it</a><a href="b-2.apk"></a>', "https://h.example/dir/", {})
    assert [(l.url, l.text) for l in links] == [
        ("https://h.example/dir/b-2.apk", "b-2.apk"),
        ("https://h.example/f/a-1.apk", "Get it"),
    ]


def test_without_a_regex_only_apk_links_are_kept_and_sorted():
    body = '<a href="x-1.10.apk">.</a><a href="x-1.9.apk">.</a><a href="notes.html">.</a>'
    assert [l.url.rsplit("/", 1)[1] for l in grab_links(body, "https://h.example/", {})] == ["x-1.9.apk", "x-1.10.apk"]


def test_custom_regex_tests_the_decoded_url_or_the_text():
    body = '<a href="/dl/My%20App.apk">Download stable</a><a href="/dl/other.apk">Nightly</a>'
    by_url = grab_links(body, "https://h.example/", {"customLinkFilterRegex": "My App"})
    by_text = grab_links(body, "https://h.example/", {"customLinkFilterRegex": "stable", "filterByLinkText": True})
    assert [l.url for l in by_url] == ["https://h.example/dl/My%20App.apk"]
    assert [l.url for l in by_text] == ["https://h.example/dl/My%20App.apk"]


def test_json_body_contributes_urls_from_its_strings():
    body = json.dumps({"assets": [{"browser_download_url": "https://git.example/Eden-Android-1.0-standard.apk"}]})
    links = grab_links(body, "https://stable.example/latest/release.json", {"customLinkFilterRegex": r"Eden-Android-.*-standard\.apk$"})
    assert [l.url for l in links] == ["https://git.example/Eden-Android-1.0-standard.apk"]


def test_match_outside_a_tags_merges_text_and_attribute_urls():
    body = '<a href="/a.apk">a</a> see https://h.example/b.apk. <div data-x="/c.apk"></div>'
    links = grab_links(body, "https://h.example/", {"matchLinksOutsideATags": True})
    assert sorted(l.url for l in links) == ["https://h.example/a.apk", "https://h.example/b.apk", "https://h.example/c.apk"]


def test_trailing_punctuation_is_trimmed_from_text_urls():
    assert [l.url for l in links_in_lines("get https://h.example/a.apk, now")] == ["https://h.example/a.apk"]


def test_sort_by_last_segment_and_reverse():
    body = '<a href="/z/app-2.apk">.</a><a href="/a/app-10.apk">.</a>'
    links = grab_links(body, "https://h.example/", {"sortByLastLinkSegment": True, "reverseSort": True})
    assert [l.url for l in links] == ["https://h.example/a/app-10.apk", "https://h.example/z/app-2.apk"]


def test_intermediate_steps_then_last_link_like_retroarch():
    root = "https://buildbot.example/stable"
    web = FakeWeb({
        root: '<a href="/stable/1.21.0/">1.21.0</a><a href="/stable/1.22.2/">1.22.2</a>',
        "https://buildbot.example/stable/1.22.2/": '<a href="/stable/1.22.2/android/">android</a>',
        "https://buildbot.example/stable/1.22.2/android/":
            '<a href="/stable/1.22.2/android/RetroArch.apk">a</a><a href="/stable/1.22.2/android/RetroArch_aarch64.apk">b</a>',
    })
    e = entry(root, intermediateLink=[
        {"customLinkFilterRegex": r"/stable/\d+\.\d+\.\d+/"},
        {"customLinkFilterRegex": r"/stable/\d+\.\d+\.\d+/android/"},
    ], customLinkFilterRegex=r"/stable/\d+\.\d+\.\d+/android/RetroArch_aarch64.apk", skipSort=True,
       versionExtractionRegEx=r"\d+\.\d+\.\d+")
    found = resolve_html(e, Http(transport=web), ("arm64-v8a",))
    assert [(x.name, x.url) for x in found.candidates] == [
        ("RetroArch_aarch64.apk", "https://buildbot.example/stable/1.22.2/android/RetroArch_aarch64.apk")]
    assert found.version == "1.22.2"


def test_steps_without_a_regex_are_skipped():
    web = FakeWeb({"https://h.example/": '<a href="/a-1.apk">a</a>'})
    found = resolve_html(entry("https://h.example/", intermediateLink=[{"customLinkFilterRegex": ""}]), Http(transport=web), ())
    assert found.candidates[0].name == "a-1.apk"


def test_no_matching_link_is_an_error():
    web = FakeWeb({"https://h.example/": "<p>nothing</p>"})
    with pytest.raises(ResolveError, match="no APK link"):
        resolve_html(entry("https://h.example/"), Http(transport=web), ())


def test_entry_headers_are_sent_but_not_user_agent():
    web = FakeWeb({"https://h.example/": '<a href="/a.apk">a</a>'})
    e = entry("https://h.example/", requestHeader=[{"requestHeader": "User-Agent: Obtainium/1.0"}, {"requestHeader": "X-Key: a:b"}])
    resolve_html(e, Http(transport=web), ())
    headers = web.requests[0][1]
    assert headers["x-key"] == "a:b"
    assert headers["user-agent"].startswith("reap/")


def test_extract_version_with_match_groups():
    assert extract_version(r"/(\d+)_(\d+)_(\d+)/ppsspp\.apk$", "$1.$2.$3", "https://x/files/1_19_3/ppsspp.apk") == "1.19.3"
    assert extract_version(r"dolphin-(.+)\.apk", "1", "dolphin-2509.apk") == "2509"
    assert extract_version("", "", "x") is None
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_html_source.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.pack.html'`.

- [x] **Step 3: Write the implementation**

`src/reap/pack/links.py`:

```python
"""Port of grabLinksCommon from Obtainium's lib/app_sources/html.dart (docs/topics/pack.md, HTML)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cmp_to_key
from html.parser import HTMLParser
from typing import Any
from urllib.parse import unquote, urljoin, urlparse

from reap.pack.choose import is_apk_type
from reap.pack.compare import compare_alphanumeric

_URL_IN_TEXT = re.compile(r"""(?:(?:http|https|ftp)://)[^\s"'<>()\[\]{}]+""")
_TRAILING = re.compile(r"[.,;:!?]+$")
_ABSOLUTE = re.compile(r"^(https?|ftp)://", re.IGNORECASE)


@dataclass(frozen=True)
class Link:
    url: str
    text: str


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: list[tuple[str, list[str]]] = []
        self.attribute_values: list[str] = []
        self._open: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.attribute_values.extend(value for _name, value in attrs if value is not None)
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self._open = []
            self.anchors.append((href, self._open))

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._open = None

    def handle_data(self, data: str) -> None:
        if self._open is not None:
            self._open.append(data)


def _last_segment(url: str) -> str:
    return url.split("/")[-1]


def links_in_lines(text: str) -> list[Link]:
    found = []
    for match in _URL_IN_TEXT.finditer(text):
        url = _TRAILING.sub("", match.group(0))
        if url:
            found.append(Link(url, _last_segment(url)))
    return found


def _links_in_attributes(values: list[str], page_url: str) -> list[Link]:
    found = []
    for value in values:
        trimmed = value.strip()
        if not trimmed or not (_ABSOLUTE.match(trimmed) or trimmed.startswith("/")):
            continue
        resolved = urljoin(page_url, trimmed)
        if urlparse(resolved).scheme.lower() in ("http", "https", "ftp"):
            found.append(Link(resolved, _last_segment(resolved)))
    return found


def _json_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [s for item in value for s in _json_strings(item)]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _json_strings(item)]
    return []


def grab_links(body: str, page_url: str, settings: dict[str, Any]) -> list[Link]:
    collector = _Collector()
    collector.feed(body)
    collector.close()
    links = [
        Link(urljoin(page_url, href), "".join(parts) or _last_segment(href))
        for href, parts in collector.anchors
        if href
    ]
    outside = settings.get("matchLinksOutsideATags") is True
    if not links or outside:
        merged = {link.url: link for link in links}

        def add(found: list[Link]) -> None:
            for link in found:
                merged.setdefault(link.url, link)

        if not links:
            try:
                strings = _json_strings(json.loads(body))
                found = links_in_lines("\n".join(strings))
                if not found:
                    found = links_in_lines("\n".join(urljoin(page_url, s) for s in strings))
                add(found)
            except ValueError:
                add(links_in_lines(body))
        if outside:
            add(links_in_lines(body))
            add(_links_in_attributes(collector.attribute_values, page_url))
        links = list(merged.values())

    by_text = settings.get("filterByLinkText") is True
    regex = settings.get("customLinkFilterRegex") or ""
    if regex:
        pattern = re.compile(regex)
        links = [l for l in links if pattern.search(l.text if by_text else unquote(l.url))]
    else:
        links = [l for l in links if is_apk_type(urlparse((l.text if by_text else unquote(l.url)).strip()).path)]

    if settings.get("skipSort") is not True:
        if settings.get("sortByLastLinkSegment") is True:
            def key(link: Link) -> str:
                segments = [s for s in link.url.split("/") if s]
                return segments[-1] if segments else link.url
        else:
            def key(link: Link) -> str:
                return link.url
        links.sort(key=cmp_to_key(lambda a, b: compare_alphanumeric(key(a), key(b))))
    if settings.get("reverseSort") is True:
        links.reverse()
    return links
```

`src/reap/pack/html.py`:

```python
"""Port of Obtainium's HTML source getLatestAPKDetails (lib/app_sources/html.dart)."""

from __future__ import annotations

import re
from typing import Any, Sequence
from urllib.parse import unquote, urlparse

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.choose import Candidate, filter_by_arch
from reap.pack.github import Found
from reap.pack.links import Link, grab_links
from reap.pack.model import PackEntry

MAX_STEPS = 10


def _headers(settings: dict[str, Any]) -> dict[str, str]:
    headers = {}
    for item in settings.get("requestHeader") or []:
        line = (item or {}).get("requestHeader") or ""
        if line:
            name, _sep, value = line.partition(":")
            headers[name.strip()] = value.strip()
    return headers


def _arch(links: list[Link], abis: Sequence[str]) -> list[Link]:
    as_candidates = [Candidate(l.text, l.url) for l in links]
    kept = {c.url for c in filter_by_arch(as_candidates, abis)}
    return [l for l in links if l.url in kept]


def extract_version(regex: str | None, group: str | None, text: str) -> str | None:
    """Display only: reap compares versionCode (docs/topics/pack.md, version strings)."""
    if not regex:
        return None
    match = re.search(regex, text)
    if not match:
        return None
    if not group:
        return match.group(0)
    template = f"${group}" if re.fullmatch(r"\d+", group) else group
    tokens = re.findall(r"\$(\d+)", template)
    if not tokens:
        return None
    for token in tokens:
        template = template.replace(f"${token}", match.group(int(token)) or "")
    return template


def resolve_html(entry: PackEntry, http: Http, abis: Sequence[str]) -> Found:
    s = entry.settings
    headers = _headers(s)
    current = entry.url
    steps = [step for step in (s.get("intermediateLink") or []) if step.get("customLinkFilterRegex")][:MAX_STEPS]
    for step in steps:
        page = http.get(current, headers)
        links = grab_links(page.text(), current, step)
        if step.get("autoLinkFilterByArch") is True:
            links = _arch(links, abis)
        if not links:
            raise ResolveError(f"{entry.name}: no link matched `{step['customLinkFilterRegex']}` on {current}")
        current = links[-1].url
    page = http.get(current, headers)
    links = grab_links(page.text(), current, s)
    if s.get("apkFilterRegEx"):
        pattern = re.compile(s["apkFilterRegEx"])
        links = [l for l in links if bool(pattern.search(l.url)) != bool(s.get("invertAPKFilter"))]
    if not links:
        raise ResolveError(f"{entry.name}: no APK link on {current}")
    chosen = links[-1].url
    whole_page = page.text().replace("\r\n", "\n").replace("\n", "\\n")
    version = extract_version(
        s.get("versionExtractionRegEx"),
        s.get("matchGroupToUse"),
        whole_page if s.get("versionExtractWholePage") is True else unquote(chosen),
    )
    name = urlparse(chosen).path.rsplit("/", 1)[-1] or chosen
    return Found(version=version or "unknown", candidates=[Candidate(name, chosen)])
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_html_source.py -v`
Expected: 12 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/pack/links.py src/reap/pack/html.py tests/test_html_source.py
git commit -m "feat: HTML source ported from Obtainium"
```

---

### Task 7: Resolving an entry to one APK, memoised per run

**Files:**
- Create: `src/reap/pack/resolve.py`
- Create: `tests/test_resolve_entry.py`

**Interfaces:**
- Consumes: `refusal_reasons` (Task 2); `resolve_github` and `Found` (Task 5); `resolve_html` (Task 6); `filter_apks`, `filter_by_arch`, `pick` and `BUNDLE_TYPES` (Task 4).
- Produces:
  - `reap.pack.resolve.Resolution(entry: PackEntry, url: str, file_name: str, version: str)`
  - `reap.pack.resolve.Resolver(http)`, with `.resolve(entry, abis) -> Resolution`; results are memoised by `(entry.id, entry.url, abis)` for the run

- [x] **Step 1: Write the failing tests**

`tests/test_resolve_entry.py`:

```python
import json

import pytest

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.model import PackEntry
from reap.pack.resolve import Resolver
from tests.fakenet import FakeWeb

API = "https://api.github.com/repos/o/r/releases"


def gh_entry(index=0, **settings):
    base = {"fallbackToOlderReleases": True, "sortMethodChoice": "date", "autoApkFilterByArch": True}
    base.update(settings)
    return PackEntry("org.example", "Example", "https://github.com/o/r", "GitHub", index, base, False, {})


def web_with_assets(*names):
    release = {"tag_name": "v1", "name": "v1", "published_at": "2026-01-01T00:00:00Z", "prerelease": False, "draft": False,
               "assets": [{"name": n, "browser_download_url": f"https://github.com/o/r/releases/download/v1/{n}"} for n in names]}
    return FakeWeb({f"{API}?per_page=100": json.dumps([release])})


def test_arch_then_index_pick_one_apk():
    web = web_with_assets("app-arm64-v8a-release.apk", "app-armeabi-v7a-release.apk", "app-release.apk")
    resolution = Resolver(Http(transport=web)).resolve(gh_entry(), ("arm64-v8a",))
    assert resolution.file_name == "app-arm64-v8a-release.apk"
    assert resolution.version == "v1"


def test_preferred_index_after_filters():
    web = web_with_assets("a.apk", "b.apk", "c.apk")
    assert Resolver(Http(transport=web)).resolve(gh_entry(index=1), ("arm64-v8a",)).file_name == "b.apk"


def test_a_chosen_bundle_is_refused():
    with pytest.raises(ResolveError, match="split-APK bundle"):
        Resolver(Http(transport=web_with_assets("app.xapk"))).resolve(gh_entry(), ("arm64-v8a",))


def test_refused_entries_never_touch_the_network():
    entry = PackEntry("x", "X", "https://gitlab.com/o/r", "GitLab", 0, {"sortMethodChoice": "date"}, False, {})
    with pytest.raises(ResolveError, match="refused: source type GitLab"):
        Resolver(Http(transport=FakeWeb({}))).resolve(entry, ())


def test_track_only_entries_are_never_installed():
    entry = gh_entry(trackOnly=True)
    with pytest.raises(ResolveError, match="track-only"):
        Resolver(Http(transport=FakeWeb({}))).resolve(entry, ())


def test_results_are_memoised_for_the_run():
    web = web_with_assets("a.apk")
    resolver = Resolver(Http(transport=web))
    resolver.resolve(gh_entry(), ("arm64-v8a",))
    resolver.resolve(gh_entry(), ("arm64-v8a",))
    assert len(web.requests) == 1
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_resolve_entry.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.pack.resolve'`.

- [x] **Step 3: Write the implementation**

`src/reap/pack/resolve.py`:

```python
"""One pack entry -> one APK URL, the way Obtainium would choose it (docs/topics/pack.md)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.errors import ResolveError
from reap.net import Http
from reap.pack.choose import BUNDLE_TYPES, filter_apks, filter_by_arch, pick
from reap.pack.github import resolve_github
from reap.pack.html import resolve_html
from reap.pack.model import PackEntry
from reap.pack.settings import refusal_reasons


@dataclass(frozen=True)
class Resolution:
    entry: PackEntry
    url: str
    file_name: str
    version: str


class Resolver:
    def __init__(self, http: Http):
        self._http = http
        self._memo: dict[tuple[str, str, tuple[str, ...]], Resolution] = {}

    def resolve(self, entry: PackEntry, abis: tuple[str, ...]) -> Resolution:
        key = (entry.id, entry.url, tuple(abis))
        if key not in self._memo:
            self._memo[key] = self._resolve(entry, tuple(abis))
        return self._memo[key]

    def _resolve(self, entry: PackEntry, abis: tuple[str, ...]) -> Resolution:
        reasons = refusal_reasons(entry)
        if reasons:
            raise ResolveError(f"{entry.name}: refused: " + "; ".join(reasons))
        if entry.track_only:
            raise ResolveError(f"{entry.name}: track-only entries are never installed")
        if entry.source == "GitHub":
            found = resolve_github(entry, self._http)
        else:
            found = resolve_html(entry, self._http, abis)
        candidates = filter_apks(found.candidates, entry.settings.get("apkFilterRegEx"), entry.settings.get("invertAPKFilter"))
        if entry.settings.get("autoApkFilterByArch") is True:
            candidates = filter_by_arch(candidates, abis)
        chosen = pick(candidates, entry.preferred_apk_index)
        if chosen is None:
            raise ResolveError(f"{entry.name}: no APK left after filtering")
        if chosen.name.lower().endswith(BUNDLE_TYPES):
            raise ResolveError(f"{entry.name}: the chosen file {chosen.name} is a split-APK bundle, which reap does not install yet")
        return Resolution(entry, chosen.url, chosen.name, found.version)
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_resolve_entry.py -v`
Expected: 6 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/pack/resolve.py tests/test_resolve_entry.py
git commit -m "feat: resolve a pack entry to one APK"
```

---

### Task 8: Reading the binary AndroidManifest.xml

**Files:**
- Create: `src/reap/apk/__init__.py` (empty)
- Create: `src/reap/apk/axml.py`
- Create: `tests/apkbuild.py`
- Create: `tests/test_axml.py`

**Interfaces:**
- Produces:
  - `reap.apk.axml.Manifest(package: str, version_code: int, version_name: str, min_sdk: int)`
  - `reap.apk.axml.parse_manifest(data: bytes) -> Manifest`, which raises `ApkError`
  - `tests.apkbuild.build_axml(elements, utf8=False) -> bytes`, where `elements` is a list of `(tag, [(name, value, android: bool)])`
  - `tests.apkbuild.manifest_xml(package, version_code, version_name, min_sdk, utf8=False) -> bytes`

The format (Android's `ResXMLTree`): a 0x0003 header, then chunks. reap reads the string pool
(0x0001, UTF-8 or UTF-16), the resource map (0x0180), and start elements (0x0102). The android
attributes are identified by resource id: versionCode `0x0101021b`, versionName `0x0101021c`,
minSdkVersion `0x0101020c`. That keeps working when names are obfuscated.

- [x] **Step 1: Write the test builder and the failing tests**

`tests/apkbuild.py`:

```python
"""Builds minimal binary manifests and APKs for tests (no Android SDK needed)."""

from __future__ import annotations

import io
import struct
import zipfile

ANDROID_NS = "http://schemas.android.com/apk/res/android"
RES_IDS = {"versionCode": 0x0101021B, "versionName": 0x0101021C, "minSdkVersion": 0x0101020C}


def _chunk(chunk_type: int, header: bytes, body: bytes) -> bytes:
    header_size = 8 + len(header)
    return struct.pack("<HHI", chunk_type, header_size, header_size + len(body)) + header + body


def _string_pool(strings: list[str], utf8: bool) -> bytes:
    data, offsets = b"", []
    for s in strings:
        offsets.append(len(data))
        if utf8:
            encoded = s.encode("utf-8")
            data += bytes([len(s), len(encoded)]) + encoded + b"\x00"
        else:
            encoded = s.encode("utf-16-le")
            data += struct.pack("<H", len(encoded) // 2) + encoded + b"\x00\x00"
    while len(data) % 4:
        data += b"\x00"
    header = struct.pack("<IIIII", len(strings), 0, 0x100 if utf8 else 0, 28 + 4 * len(strings), 0)
    return _chunk(0x0001, header, b"".join(struct.pack("<I", o) for o in offsets) + data)


def build_axml(elements, utf8: bool = False) -> bytes:
    strings: list[str] = []

    def index(s: str) -> int:
        if s not in strings:
            strings.append(s)
        return strings.index(s)

    android_names = []
    for _tag, attrs in elements:
        for name, _value, android in attrs:
            if android and name not in android_names:
                android_names.append(name)
    for name in android_names:
        index(name)
    for s in (ANDROID_NS, "android"):
        index(s)
    for tag, attrs in elements:
        index(tag)
        for name, value, _android in attrs:
            index(name)
            if isinstance(value, str):
                index(value)

    node = struct.pack("<II", 0, 0xFFFFFFFF)
    body = _chunk(0x0180, b"", b"".join(struct.pack("<I", RES_IDS[n]) for n in android_names))
    body += _chunk(0x0100, node, struct.pack("<II", index("android"), index(ANDROID_NS)))
    for tag, attrs in elements:
        attr_bytes = b""
        for name, value, android in attrs:
            ns = index(ANDROID_NS) if android else 0xFFFFFFFF
            if isinstance(value, str):
                raw, data_type, data = index(value), 0x03, index(value)
            else:
                raw, data_type, data = 0xFFFFFFFF, 0x10, value
            attr_bytes += struct.pack("<IIIHBBI", ns, index(name), raw, 8, 0, data_type, data)
        ext = struct.pack("<IIHHHHHH", 0xFFFFFFFF, index(tag), 20, 20, len(attrs), 0, 0, 0)
        body += _chunk(0x0102, node, ext + attr_bytes)
        body += _chunk(0x0103, node, struct.pack("<II", 0xFFFFFFFF, index(tag)))
    body += _chunk(0x0101, node, struct.pack("<II", index("android"), index(ANDROID_NS)))
    pool = _string_pool(strings, utf8)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(pool) + len(body)) + pool + body


def manifest_xml(package: str, version_code: int, version_name: str = "1.0", min_sdk: int = 21, utf8: bool = False) -> bytes:
    return build_axml(
        [
            ("manifest", [("versionCode", version_code, True), ("versionName", version_name, True), ("package", package, False)]),
            ("uses-sdk", [("minSdkVersion", min_sdk, True)]),
        ],
        utf8=utf8,
    )


def make_zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()
```

`tests/test_axml.py`:

```python
import pytest

from reap.apk.axml import Manifest, parse_manifest
from reap.errors import ApkError
from tests.apkbuild import build_axml, manifest_xml


@pytest.mark.parametrize("utf8", [False, True])
def test_reads_package_versions_and_min_sdk(utf8):
    data = manifest_xml("com.retroarch.aarch64", 1597175272, "1.22.2", 21, utf8=utf8)
    assert parse_manifest(data) == Manifest("com.retroarch.aarch64", 1597175272, "1.22.2", 21)


def test_attributes_are_found_by_resource_id_even_when_names_are_odd():
    data = build_axml([
        ("manifest", [("versionCode", 7, True), ("package", "org.example", False)]),
    ])
    data = data.replace("versionCode".encode("utf-16-le"), "xxxxxxxxxxx".encode("utf-16-le"))
    assert parse_manifest(data).version_code == 7


def test_missing_values_have_defaults():
    data = build_axml([("manifest", [("package", "org.example", False)])])
    assert parse_manifest(data) == Manifest("org.example", 0, "", 1)


def test_not_a_binary_manifest():
    with pytest.raises(ApkError, match="binary AndroidManifest"):
        parse_manifest(b"<?xml version='1.0'?><manifest/>")


def test_manifest_without_package_is_an_error():
    with pytest.raises(ApkError, match="no package"):
        parse_manifest(build_axml([("manifest", [("versionCode", 1, True)])]))
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_axml.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.apk'`.

- [x] **Step 3: Write the implementation**

`src/reap/apk/__init__.py`: an empty file.

`src/reap/apk/axml.py`:

```python
"""Reads package, versionCode, versionName and minSdkVersion from a binary AndroidManifest.xml."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any

from reap.errors import ApkError

_XML, _STRING_POOL, _RESOURCE_MAP, _START_ELEMENT = 0x0003, 0x0001, 0x0180, 0x0102
_TYPE_STRING, _TYPE_INT_DEC, _TYPE_INT_HEX = 0x03, 0x10, 0x11
_UTF8_FLAG = 0x100
_ATTR_BY_ID = {0x0101021B: "versionCode", 0x0101021C: "versionName", 0x0101020C: "minSdkVersion"}
_WANTED = {"manifest": ("package", "versionCode", "versionName"), "uses-sdk": ("minSdkVersion",)}


@dataclass(frozen=True)
class Manifest:
    package: str
    version_code: int
    version_name: str
    min_sdk: int


def _length8(data: bytes, pos: int) -> tuple[int, int]:
    n = data[pos]
    pos += 1
    if n & 0x80:
        n = ((n & 0x7F) << 8) | data[pos]
        pos += 1
    return n, pos


def _length16(data: bytes, pos: int) -> tuple[int, int]:
    n = struct.unpack_from("<H", data, pos)[0]
    pos += 2
    if n & 0x8000:
        n = ((n & 0x7FFF) << 16) | struct.unpack_from("<H", data, pos)[0]
        pos += 2
    return n, pos


def _string_pool(data: bytes, start: int) -> list[str]:
    _t, header_size, _size, count, _styles, flags, strings_start, _styles_start = struct.unpack_from("<HHIIIIII", data, start)
    offsets = struct.unpack_from(f"<{count}I", data, start + header_size)
    base = start + strings_start
    strings = []
    for offset in offsets:
        pos = base + offset
        if flags & _UTF8_FLAG:
            _chars, pos = _length8(data, pos)
            n, pos = _length8(data, pos)
            strings.append(data[pos : pos + n].decode("utf-8", errors="replace"))
        else:
            n, pos = _length16(data, pos)
            strings.append(data[pos : pos + 2 * n].decode("utf-16-le", errors="replace"))
    return strings


def _value(strings: list[str], raw: int, data_type: int, data: int) -> Any:
    if data_type == _TYPE_STRING:
        index = raw if raw != 0xFFFFFFFF else data
        return strings[index] if index < len(strings) else None
    if data_type in (_TYPE_INT_DEC, _TYPE_INT_HEX):
        return data
    return None


def _element(data, start, header_size, strings, resource_ids, values) -> None:
    ext = start + header_size
    _ns, name, attr_start, attr_size, attr_count = struct.unpack_from("<IIHHH", data, ext)
    tag = strings[name] if name < len(strings) else ""
    wanted = _WANTED.get(tag)
    if not wanted:
        return
    for i in range(attr_count):
        pos = ext + attr_start + i * attr_size
        _ans, aname, raw, _size, _res0, data_type, value_data = struct.unpack_from("<IIIHBBI", data, pos)
        if aname < len(resource_ids) and resource_ids[aname] in _ATTR_BY_ID:
            attr = _ATTR_BY_ID[resource_ids[aname]]
        else:
            attr = strings[aname] if aname < len(strings) else ""
        if attr in wanted and attr not in values:
            value = _value(strings, raw, data_type, value_data)
            if value is not None:
                values[attr] = value


def _int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_manifest(data: bytes) -> Manifest:
    if len(data) < 8 or struct.unpack_from("<H", data, 0)[0] != _XML:
        raise ApkError("not a binary AndroidManifest.xml")
    strings: list[str] = []
    resource_ids: list[int] = []
    values: dict[str, Any] = {}
    pos = struct.unpack_from("<H", data, 2)[0]
    end = min(len(data), struct.unpack_from("<I", data, 4)[0])
    try:
        while pos + 8 <= end:
            chunk_type, header_size, chunk_size = struct.unpack_from("<HHI", data, pos)
            if chunk_size < 8:
                raise ApkError("corrupt AndroidManifest.xml chunk")
            if chunk_type == _STRING_POOL:
                strings = _string_pool(data, pos)
            elif chunk_type == _RESOURCE_MAP:
                count = (chunk_size - header_size) // 4
                resource_ids = list(struct.unpack_from(f"<{count}I", data, pos + header_size))
            elif chunk_type == _START_ELEMENT:
                _element(data, pos, header_size, strings, resource_ids, values)
            pos += chunk_size
    except struct.error as exc:
        raise ApkError(f"corrupt AndroidManifest.xml: {exc}") from exc
    if "package" not in values:
        raise ApkError("AndroidManifest.xml has no package")
    return Manifest(
        package=str(values["package"]),
        version_code=_int(values.get("versionCode"), 0),
        version_name=str(values.get("versionName", "")),
        min_sdk=_int(values.get("minSdkVersion"), 1),
    )
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_axml.py -v`
Expected: 6 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/apk tests/apkbuild.py tests/test_axml.py
git commit -m "feat: read binary AndroidManifest.xml"
```

---

### Task 9: Signers, and inspecting a whole APK

**Files:**
- Create: `src/reap/apk/signing.py`
- Create: `src/reap/apk/inspect.py`
- Modify: `tests/apkbuild.py` (add `add_signing_block`, `scheme_value`, `make_apk`)
- Create: `tests/test_apk_inspect.py`

**Interfaces:**
- Consumes: `parse_manifest` (Task 8); `ApkError`.
- Produces:
  - `reap.apk.signing.signer_digests(path) -> tuple[str, ...]`: the SHA-256 of every certificate in the v3 and v2 blocks, v3 first, deduplicated; `()` if there is no signing block
  - `reap.apk.signing.signers_match(a, b) -> bool | None`: `None` when either side is unknown
  - `reap.apk.inspect.ApkInfo(package, version_code, version_name, min_sdk, abis: tuple[str, ...], signers: tuple[str, ...], sha256: str)`
  - `reap.apk.inspect.inspect_apk(path) -> ApkInfo`
  - `tests.apkbuild.make_apk(package, version_code, version_name="1.0", min_sdk=21, abis=("arm64-v8a",), certs=(b"cert-A",)) -> bytes`

The format is APK Signature Scheme v2/v3: a block that ends just before the zip's central directory,
with the magic `APK Sig Block 42`. ID `0x7109871a` is v2 and `0xf05368c0` is v3. reap compares any
certificate across v2 and v3, so a v3 key rotation, where the old key stays in v2, still matches
(`docs/topics/install.md#signer-check`).

- [x] **Step 1: Extend the builder and write the failing tests**

Append to `tests/apkbuild.py`:

```python
V2_ID, V3_ID = 0x7109871A, 0xF05368C0


def _prefixed(data: bytes) -> bytes:
    return struct.pack("<I", len(data)) + data


def scheme_value(certs: list[bytes]) -> bytes:
    """A v2/v3 block value with one signer holding `certs` (digests and signatures left empty)."""
    signed_data = _prefixed(b"") + _prefixed(b"".join(_prefixed(c) for c in certs)) + _prefixed(b"")
    signer = _prefixed(signed_data) + _prefixed(b"") + _prefixed(b"")
    return _prefixed(_prefixed(signer))


def add_signing_block(zip_bytes: bytes, pairs: dict[int, bytes]) -> bytes:
    eocd = zip_bytes.rfind(b"PK\x05\x06")
    cd_offset = struct.unpack_from("<I", zip_bytes, eocd + 16)[0]
    content = b"".join(struct.pack("<QI", len(v) + 4, k) + v for k, v in pairs.items())
    size = len(content) + 24
    block = struct.pack("<Q", size) + content + struct.pack("<Q", size) + b"APK Sig Block 42"
    out = zip_bytes[:cd_offset] + block + zip_bytes[cd_offset:]
    eocd += len(block)
    return out[: eocd + 16] + struct.pack("<I", cd_offset + len(block)) + out[eocd + 20 :]


def make_apk(package, version_code, version_name="1.0", min_sdk=21, abis=("arm64-v8a",), certs=(b"cert-A",)) -> bytes:
    files = {"AndroidManifest.xml": manifest_xml(package, version_code, version_name, min_sdk)}
    for abi in abis:
        files[f"lib/{abi}/libmain.so"] = b"\x7fELF"
    apk = make_zip(files)
    return add_signing_block(apk, {V2_ID: scheme_value(list(certs))}) if certs else apk
```

`tests/test_apk_inspect.py`:

```python
import hashlib

import pytest

from reap.apk.inspect import inspect_apk
from reap.apk.signing import signer_digests, signers_match
from reap.errors import ApkError
from tests.apkbuild import V2_ID, V3_ID, add_signing_block, make_apk, make_zip, manifest_xml, scheme_value


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_inspect_reads_manifest_abis_signers_and_hash(tmp_path):
    data = make_apk("org.example", 42, "4.2", 26, abis=("arm64-v8a", "armeabi-v7a"))
    path = tmp_path / "a.apk"
    path.write_bytes(data)
    info = inspect_apk(path)
    assert (info.package, info.version_code, info.version_name, info.min_sdk) == ("org.example", 42, "4.2", 26)
    assert info.abis == ("arm64-v8a", "armeabi-v7a")
    assert info.signers == (sha(b"cert-A"),)
    assert info.sha256 == sha(data)


def test_v3_and_v2_certificates_are_both_kept_v3_first(tmp_path):
    apk = make_zip({"AndroidManifest.xml": manifest_xml("org.example", 1)})
    apk = add_signing_block(apk, {V2_ID: scheme_value([b"old-key"]), V3_ID: scheme_value([b"new-key"])})
    path = tmp_path / "rotated.apk"
    path.write_bytes(apk)
    assert signer_digests(path) == (sha(b"new-key"), sha(b"old-key"))


def test_signers_match_on_any_shared_certificate():
    assert signers_match(("a", "b"), ("b",)) is True
    assert signers_match(("a",), ("c",)) is False
    assert signers_match((), ("c",)) is None


def test_unsigned_or_v1_only_apk_has_unknown_signers(tmp_path):
    path = tmp_path / "v1.apk"
    path.write_bytes(make_apk("org.example", 1, certs=()))
    assert signer_digests(path) == ()


def test_not_a_zip_is_an_apk_error(tmp_path):
    path = tmp_path / "bad.apk"
    path.write_bytes(b"not a zip")
    with pytest.raises(ApkError, match="bad.apk"):
        inspect_apk(path)
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_apk_inspect.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.apk.inspect'`.

- [x] **Step 3: Write the implementation**

`src/reap/apk/signing.py`:

```python
"""Signer certificates from the APK Signing Block, v3 then v2 (docs/topics/install.md#signer-check)."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

from reap.errors import ApkError

_MAGIC = b"APK Sig Block 42"
_V2, _V3 = 0x7109871A, 0xF05368C0
_EOCD = b"PK\x05\x06"


def _signing_block(path: Path) -> bytes | None:
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        tail_len = min(size, 65535 + 22)
        f.seek(size - tail_len)
        tail = f.read(tail_len)
        eocd = tail.rfind(_EOCD)
        if eocd < 0 or eocd + 20 > len(tail):
            raise ApkError(f"{path.name}: not a zip file")
        cd_offset = struct.unpack_from("<I", tail, eocd + 16)[0]
        if cd_offset < 32:
            return None
        f.seek(cd_offset - 24)
        footer = f.read(24)
        if footer[8:] != _MAGIC:
            return None
        block_size = struct.unpack_from("<Q", footer, 0)[0]
        start = cd_offset - block_size - 8
        if start < 0:
            raise ApkError(f"{path.name}: corrupt signing block")
        f.seek(start)
        return f.read(block_size + 8)


def _pairs(block: bytes) -> dict[int, bytes]:
    pairs, pos, end = {}, 8, len(block) - 24
    while pos + 12 <= end:
        length = struct.unpack_from("<Q", block, pos)[0]
        ident = struct.unpack_from("<I", block, pos + 8)[0]
        pairs[ident] = block[pos + 12 : pos + 8 + length]
        pos += 8 + length
    return pairs


def _prefixed(buf: bytes, pos: int) -> tuple[bytes, int]:
    n = struct.unpack_from("<I", buf, pos)[0]
    return buf[pos + 4 : pos + 4 + n], pos + 4 + n


def _certificates(value: bytes) -> list[bytes]:
    signers, _ = _prefixed(value, 0)
    signer, _ = _prefixed(signers, 0)
    signed_data, _ = _prefixed(signer, 0)
    _digests, pos = _prefixed(signed_data, 0)
    sequence, _ = _prefixed(signed_data, pos)
    certs, offset = [], 0
    while offset < len(sequence):
        cert, offset = _prefixed(sequence, offset)
        certs.append(cert)
    return certs


def signer_digests(path: Path) -> tuple[str, ...]:
    block = _signing_block(Path(path))
    if block is None:
        return ()
    pairs = _pairs(block)
    digests: list[str] = []
    try:
        for scheme in (_V3, _V2):
            if scheme in pairs:
                for cert in _certificates(pairs[scheme]):
                    digest = hashlib.sha256(cert).hexdigest()
                    if digest not in digests:
                        digests.append(digest)
    except struct.error as exc:
        raise ApkError(f"{Path(path).name}: corrupt signing block: {exc}") from exc
    return tuple(digests)


def signers_match(a: tuple[str, ...], b: tuple[str, ...]) -> bool | None:
    if not a or not b:
        return None
    return bool(set(a) & set(b))
```

`src/reap/apk/inspect.py`:

```python
"""Everything reap reads from an APK file, without Android SDK tools (docs/topics/install.md)."""

from __future__ import annotations

import hashlib
import zipfile
from dataclasses import dataclass
from pathlib import Path

from reap.apk.axml import parse_manifest
from reap.apk.signing import signer_digests
from reap.errors import ApkError


@dataclass(frozen=True)
class ApkInfo:
    package: str
    version_code: int
    version_name: str
    min_sdk: int
    abis: tuple[str, ...]
    signers: tuple[str, ...]
    sha256: str


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_apk(path: Path) -> ApkInfo:
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as archive:
            manifest = parse_manifest(archive.read("AndroidManifest.xml"))
            abis = sorted({
                name.split("/")[1]
                for name in archive.namelist()
                if name.startswith("lib/") and name.count("/") >= 2 and name.endswith(".so")
            })
    except (zipfile.BadZipFile, KeyError) as exc:
        raise ApkError(f"{path.name}: not an APK ({exc})") from exc
    return ApkInfo(
        package=manifest.package,
        version_code=manifest.version_code,
        version_name=manifest.version_name,
        min_sdk=manifest.min_sdk,
        abis=tuple(abis),
        signers=signer_digests(path),
        sha256=file_sha256(path),
    )
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_apk_inspect.py tests/test_axml.py -v`
Expected: all passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/apk tests/apkbuild.py tests/test_apk_inspect.py
git commit -m "feat: APK signers and inspection"
```

---

### Task 10: The APK download cache

**Files:**
- Create: `src/reap/install/__init__.py` (empty)
- Create: `src/reap/install/cache.py`
- Create: `tests/test_apk_cache.py`

**Interfaces:**
- Consumes: `Http.download` (Task 1); `file_sha256` (Task 9).
- Produces: `reap.install.cache.ApkCache(directory: Path, http)`, with:
  - `.fetch(url) -> Path`, which returns `<dir>/<sha256>.apk`;
  - `.forget(url) -> None`.

  The index file is `<dir>/index.json`, mapping a URL to `{sha256, etag, last_modified}`
  (`docs/topics/install.md#download-and-inspect`).

- [x] **Step 1: Write the failing tests**

`tests/test_apk_cache.py`:

```python
import hashlib

from reap.install.cache import ApkCache
from reap.net import Http
from tests.fakenet import FakeWeb, Page

URL = "https://dl.example/app.apk"


def test_first_fetch_downloads_and_names_by_hash(tmp_path):
    web = FakeWeb({URL: Page(b"APK1", headers={"ETag": '"e1"'})})
    path = ApkCache(tmp_path, Http(transport=web)).fetch(URL)
    assert path == tmp_path / f"{hashlib.sha256(b'APK1').hexdigest()}.apk"
    assert path.read_bytes() == b"APK1"


def test_revalidates_with_etag_and_reuses_on_304(tmp_path):
    ApkCache(tmp_path, Http(transport=FakeWeb({URL: Page(b"APK1", headers={"ETag": '"e1"'})}))).fetch(URL)
    web = FakeWeb({URL: Page(status=304)})
    path = ApkCache(tmp_path, Http(transport=web)).fetch(URL)
    assert path.read_bytes() == b"APK1"
    assert web.requests[0][1]["if-none-match"] == '"e1"'


def test_without_validators_it_downloads_again(tmp_path):
    ApkCache(tmp_path, Http(transport=FakeWeb({URL: Page(b"APK1")}))).fetch(URL)
    web = FakeWeb({URL: Page(b"APK2")})
    assert ApkCache(tmp_path, Http(transport=web)).fetch(URL).read_bytes() == b"APK2"
    assert "if-none-match" not in web.requests[0][1]


def test_forget_drops_the_entry_and_file(tmp_path):
    cache = ApkCache(tmp_path, Http(transport=FakeWeb({URL: Page(b"APK1", headers={"ETag": '"e1"'})})))
    path = cache.fetch(URL)
    cache.forget(URL)
    assert not path.exists()
    web = FakeWeb({URL: Page(b"APK1")})
    ApkCache(tmp_path, Http(transport=web)).fetch(URL)
    assert "if-none-match" not in web.requests[0][1]
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_apk_cache.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.install'`.

- [x] **Step 3: Write the implementation**

`src/reap/install/__init__.py`: an empty file.

`src/reap/install/cache.py`:

```python
"""Downloaded APKs, keyed by URL and named by content hash (docs/topics/install.md#state-and-cache)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from reap.apk.inspect import file_sha256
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
        response = self.http.download(url, part, headers)
        if response.status == 304 and cached is not None and cached.exists():
            part.unlink(missing_ok=True)
            return cached
        digest = file_sha256(part)
        final = self.dir / f"{digest}.apk"
        os.replace(part, final)
        index[url] = {"sha256": digest, "etag": response.headers.get("etag"), "last_modified": response.headers.get("last-modified")}
        self._save(index)
        return final

    def forget(self, url: str) -> None:
        index = self._load()
        entry = index.pop(url, None)
        if entry:
            (self.dir / f"{entry['sha256']}.apk").unlink(missing_ok=True)
            self._save(index)
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_apk_cache.py -v`
Expected: 4 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/install tests/test_apk_cache.py
git commit -m "feat: APK download cache"
```

---

### Task 11: The wanted apps

**Files:**
- Create: `src/reap/install/wanted.py`
- Create: `tests/test_wanted.py`

**Interfaces:**
- Consumes: the resolved config values (impl-01); `Pack` and `entry_from_source` (Task 2); `is_package_name` (impl-01).
- Produces:
  - `reap.install.wanted.Want(key: str, kind: str, entry: PackEntry | None, expected_package: str | None, hold: bool, path: Path | None)`, where `kind` is `"pack" | "source" | "extra"`
  - `reap.install.wanted.wanted_apps(values, pack, extra_dir) -> tuple[list[Want], list[str]]`, which returns the wants in apply order (`docs/topics/install.md#order-of-an-apply`) and the problems

- [x] **Step 1: Write the failing tests**

`tests/test_wanted.py`:

```python
import json

from reap.install.wanted import wanted_apps
from reap.pack.model import parse_pack


def pack_with(*ids):
    apps = [{"id": i, "url": f"https://github.com/o/{i}", "name": i, "overrideSource": "GitHub",
             "preferredApkIndex": 0, "additionalSettings": json.dumps({"sortMethodChoice": "date"})} for i in ids]
    return parse_pack({"apps": apps}, "v7.19.0", "standard")


def values(**over):
    v = {
        "systems": {
            "nintendo_snes": {"enabled": True, "emulator": "retroarch", "core": "snes9x"},
            "nintendo_nes": {"enabled": True, "emulator": "retroarch", "core": "mesen"},
            "sony_playstation_portable": {"enabled": True, "emulator": "ppsspp"},
            "nintendo_ds": {"enabled": False, "emulator": "melonds"},
        },
        "apps": {
            "retroarch": {"pack_id": "487343354", "package": "com.retroarch.aarch64", "install": False, "hold": False},
            "ppsspp": {"pack_id": "org.ppsspp.ppsspp", "install": False, "hold": True},
            "melonds": {"pack_id": "me.magnum.melonds", "install": False, "hold": False},
            "syncthing": {"pack_id": "com.github.catfriend1.syncthingfork", "install": True, "hold": False},
            "obtainium": {"package": "dev.imranr.obtainium", "install": False, "hold": False,
                          "source": {"url": "https://github.com/ImranR98/Obtainium", "overrideSource": "GitHub",
                                     "additionalSettings": {"sortMethodChoice": "date"}}},
        },
        "obtainium": {"install": True, "import": True},
    }
    v.update(over)
    return v


def test_enabled_systems_install_flags_extras_then_obtainium(tmp_path):
    extra = tmp_path / "extra-apks"
    extra.mkdir()
    (extra / "ES-DE.apk").write_bytes(b"x")
    (extra / "notes.txt").write_text("ignored")
    wants, problems = wanted_apps(values(), pack_with("487343354", "org.ppsspp.ppsspp", "com.github.catfriend1.syncthingfork"), extra)
    assert problems == []
    assert [(w.key, w.kind) for w in wants] == [
        ("retroarch", "pack"), ("ppsspp", "pack"), ("syncthing", "pack"), ("ES-DE.apk", "extra"), ("obtainium", "source"),
    ]
    assert wants[0].expected_package == "com.retroarch.aarch64"
    assert wants[1].hold is True and wants[1].expected_package == "org.ppsspp.ppsspp"


def test_obtainium_is_left_out_when_turned_off(tmp_path):
    wants, _ = wanted_apps(values(obtainium={"install": False, "import": False}), pack_with("487343354", "org.ppsspp.ppsspp", "com.github.catfriend1.syncthingfork"), tmp_path / "none")
    assert "obtainium" not in [w.key for w in wants]


def test_an_app_missing_from_the_pack_is_a_problem(tmp_path):
    wants, problems = wanted_apps(values(), pack_with("487343354", "com.github.catfriend1.syncthingfork"), tmp_path / "none")
    assert problems == ["ppsspp: pack v7.19.0 (standard) has no entry org.ppsspp.ppsspp"]
    assert "ppsspp" not in [w.key for w in wants]
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_wanted.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.install.wanted'`.

- [x] **Step 3: Write the implementation**

`src/reap/install/wanted.py`:

```python
"""Which apps a device should have: its wanted apps (docs/topics/install.md#wanted-apps)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reap.config.validate import is_package_name
from reap.pack.model import Pack, PackEntry, entry_from_source


@dataclass(frozen=True)
class Want:
    key: str
    kind: str
    entry: PackEntry | None
    expected_package: str | None
    hold: bool
    path: Path | None


def _expected(spec: dict[str, Any]) -> str | None:
    if spec.get("package"):
        return str(spec["package"])
    pack_id = str(spec.get("pack_id", ""))
    return pack_id if is_package_name(pack_id) else None


def wanted_apps(values: dict[str, Any], pack: Pack, extra_dir: Path) -> tuple[list[Want], list[str]]:
    apps = values["apps"]
    keys = {spec["emulator"] for spec in values["systems"].values() if spec.get("enabled")}
    keys |= {key for key, spec in apps.items() if spec.get("install")}
    if values["obtainium"]["install"] and "obtainium" in apps:
        keys.add("obtainium")

    pack_wants, source_wants, problems = [], [], []
    for key in [k for k in apps if k in keys]:
        spec = apps[key]
        if "source" in spec:
            source_wants.append(Want(key, "source", entry_from_source(key, spec["source"]), _expected(spec), bool(spec.get("hold")), None))
            continue
        entry = pack.by_id(str(spec["pack_id"]))
        if entry is None:
            problems.append(f"{key}: pack {pack.tag} ({pack.variant}) has no entry {spec['pack_id']}")
            continue
        pack_wants.append(Want(key, "pack", entry, _expected(spec), bool(spec.get("hold")), None))

    extra_wants = []
    if extra_dir.is_dir():
        extra_wants = [Want(p.name, "extra", None, None, False, p) for p in sorted(extra_dir.glob("*.apk"))]
    return pack_wants + extra_wants + source_wants, problems
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_wanted.py -v`
Expected: 3 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/install/wanted.py tests/test_wanted.py
git commit -m "feat: the wanted apps"
```

---

### Task 12: Deciding each app's outcome, including the signer check

**Files:**
- Create: `src/reap/install/plan.py`
- Create: `tests/test_app_plan.py`

**Interfaces:**
- Consumes: `Want` (Task 11); `ApkInfo` and `signers_match` (Task 9); `DeviceFacts` (impl-01); `signer_digests`.
- Produces:
  - `reap.install.plan.AppPlan(want, outcome: str, package: str, installed_code: int | None, apk: ApkInfo | None, apk_path: Path | None, source_url: str | None, reason: str = "", warning: str = "")`
  - `reap.install.plan.decide(want, apk, apk_path, source_url, installed, facts, updates_on, signers_of) -> AppPlan`, where `signers_of(package, version_code) -> tuple[str, ...]`
  - `reap.install.plan.InstalledSigners(device, cache_dir)`, callable as `(package, version_code) -> tuple[str, ...]`
  - `reap.install.plan.CHANGES = ("install", "upgrade")`
  - `reap.install.plan.SIGNER_MISMATCH`: the explanation text

- [x] **Step 1: Write the failing tests**

`tests/test_app_plan.py`:

```python
from pathlib import Path

from reap.apk.inspect import ApkInfo
from reap.device.facts import DeviceFacts
from reap.install.plan import SIGNER_MISMATCH, InstalledSigners, decide
from reap.install.wanted import Want
from reap.pack.model import PackEntry
from tests.apkbuild import make_apk
from tests.fakes import FakeDevice

FACTS = DeviceFacts("T1", "S1", "AYN", "TestThor", "thor", "SM8550", ("arm64-v8a",), 34, 3)


def want(hold=False, expected="org.example", allow_change=False):
    entry = PackEntry("org.example", "Example", "https://github.com/o/r", "GitHub", 0, {}, allow_change, {})
    return Want("example", "pack", entry, expected, hold, None)


def apk(code=10, package="org.example", min_sdk=21, abis=("arm64-v8a",), signers=("k1",)):
    return ApkInfo(package, code, "1.0", min_sdk, abis, signers, "sha")


def plan(installed=None, updates_on=True, signers=("k1",), **kw):
    return decide(kw.pop("w", want()), kw.pop("a", apk()), Path("x.apk"), "https://dl/x.apk",
                  installed or {}, FACTS, updates_on, lambda package, code: signers)


def test_not_installed_is_install():
    assert plan().outcome == "install"


def test_higher_version_code_is_upgrade():
    assert plan(installed={"org.example": 5}).outcome == "upgrade"


def test_same_is_unchanged_and_lower_is_never_a_downgrade():
    assert plan(installed={"org.example": 10}).outcome == "unchanged"
    assert plan(installed={"org.example": 11}).outcome == "newer installed"


def test_hold_and_updates_off_show_update_available():
    assert plan(installed={"org.example": 5}, w=want(hold=True)).outcome == "update available"
    assert plan(installed={"org.example": 5}, updates_on=False).outcome == "update available"


def test_signer_mismatch_blocks_with_the_explanation():
    result = plan(installed={"org.example": 5}, signers=("someone-else",))
    assert result.outcome == "blocked"
    assert result.reason == SIGNER_MISMATCH
    assert "uninstalling first would delete" in SIGNER_MISMATCH


def test_unknown_installed_signers_do_not_block():
    assert plan(installed={"org.example": 5}, signers=()).outcome == "upgrade"


def test_identity_min_sdk_and_abi_block():
    assert "is com.other" in plan(a=apk(package="com.other")).reason
    assert plan(a=apk(min_sdk=35)).outcome == "blocked"
    assert plan(a=apk(abis=("x86_64",))).outcome == "blocked"


def test_allow_id_change_accepts_with_a_warning():
    result = plan(a=apk(package="com.new"), w=want(allow_change=True))
    assert result.outcome == "install"
    assert "com.new" in result.warning


def test_installed_signers_pull_base_apk_once_per_version(tmp_path):
    dev = FakeDevice(packages={"org.example": 5})
    dev.on("pm path org.example", lambda c: "package:/data/app/~~x/org.example-1/base.apk\npackage:/data/app/~~x/org.example-1/split_a.apk\n")
    dev.remote_files["/data/app/~~x/org.example-1/base.apk"] = make_apk("org.example", 5, certs=(b"cert-A",))
    lookup = InstalledSigners(dev, tmp_path)
    first = lookup("org.example", 5)
    second = lookup("org.example", 5)
    assert first == second and len(first) == 1
    assert len(dev.pulled) == 1
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_app_plan.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.install.plan'`.

- [x] **Step 3: Write the implementation**

`src/reap/install/plan.py`:

```python
"""One outcome per app (docs/topics/install.md#outcomes, #signer-check)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from reap.apk.inspect import ApkInfo
from reap.apk.signing import signer_digests, signers_match
from reap.device.adb import DeviceLike
from reap.device.facts import DeviceFacts
from reap.install.wanted import Want

CHANGES = ("install", "upgrade")
SIGNER_MISMATCH = (
    "the installed copy is signed by someone else, probably from another source (Play Store or another fork). "
    "Android refuses to update it, and uninstalling first would delete the app's data, saves included. "
    "reap leaves it alone; uninstall it yourself if you want reap to manage it."
)

SignersOf = Callable[[str, int], tuple[str, ...]]


@dataclass(frozen=True)
class AppPlan:
    want: Want
    outcome: str
    package: str
    installed_code: int | None
    apk: ApkInfo | None
    apk_path: Path | None
    source_url: str | None
    reason: str = ""
    warning: str = ""


def decide(
    want: Want,
    apk: ApkInfo,
    apk_path: Path,
    source_url: str | None,
    installed: dict[str, int],
    facts: DeviceFacts,
    updates_on: bool,
    signers_of: SignersOf,
) -> AppPlan:
    current = installed.get(apk.package)

    def make(outcome: str, reason: str = "", warning: str = "") -> AppPlan:
        return AppPlan(want, outcome, apk.package, current, apk, apk_path, source_url, reason, warning)

    warning = ""
    if want.expected_package and apk.package != want.expected_package:
        if want.entry is not None and want.entry.allow_id_change:
            warning = f"the pack's APK is now {apk.package} (was {want.expected_package}); update the catalog"
        else:
            return make("blocked", f"the APK is {apk.package}, not {want.expected_package}; the pack entry now points at a different app")
    if apk.min_sdk > facts.sdk:
        return make("blocked", f"needs Android SDK {apk.min_sdk}; the device has {facts.sdk}")
    if apk.abis and not set(apk.abis) & set(facts.abis):
        return make("blocked", f"built for {', '.join(apk.abis)}; the device runs {', '.join(facts.abis)}")
    if current is None:
        return make("install", warning=warning)
    if apk.version_code > current:
        if want.hold:
            return make("update available", "held", warning)
        if not updates_on:
            return make("update available", "updates.apps is off", warning)
        if signers_match(signers_of(apk.package, current), apk.signers) is False:
            return make("blocked", SIGNER_MISMATCH, warning)
        return make("upgrade", warning=warning)
    if apk.version_code == current:
        return make("unchanged", warning=warning)
    return make("newer installed", warning=warning)


class InstalledSigners:
    """Signers of the installed copy: pull base.apk once per package and versionCode."""

    def __init__(self, device: DeviceLike, cache_dir: Path):
        self._device = device
        self._dir = Path(cache_dir)

    def __call__(self, package: str, version_code: int) -> tuple[str, ...]:
        record = self._dir / f"{package}-{version_code}.json"
        if record.exists():
            return tuple(json.loads(record.read_text(encoding="utf-8")))
        lines = [l.strip()[len("package:"):] for l in self._device.shell(f"pm path {package}").splitlines() if l.strip().startswith("package:")]
        if not lines:
            return ()
        remote = next((l for l in lines if l.endswith("/base.apk")), lines[0])
        self._dir.mkdir(parents=True, exist_ok=True)
        local = self._dir / f"{package}-{version_code}.apk"
        self._device.pull(remote, local)
        digests = signer_digests(local)
        local.unlink(missing_ok=True)
        record.write_text(json.dumps(list(digests)), encoding="utf-8")
        return digests
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_app_plan.py -v`
Expected: 9 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/install/plan.py tests/test_app_plan.py
git commit -m "feat: per-app outcomes and signer check"
```

---

### Task 13: Grants

**Files:**
- Create: `src/reap/install/grants.py`
- Create: `tests/test_grants.py`

**Interfaces:**
- Consumes: `AppPlan` (Task 12); `DeviceLike`.
- Produces:
  - `reap.install.grants.Grant(package: str, kind: str, name: str)`, where `kind` is `"permission"` (granted with `pm grant`) or `"appop"` (set with `appops set … allow`)
  - `GRANTS: dict[str, tuple[tuple[str, str], ...]]`, mapping an app key to its `(kind, name)` grants (`docs/topics/install.md#grants`)
  - `needed_grants(device, plans) -> list[Grant]`
  - `apply_grant(device, grant) -> None`

- [x] **Step 1: Write the failing tests**

`tests/test_grants.py`:

```python
from reap.install.grants import Grant, apply_grant, needed_grants
from reap.install.plan import AppPlan
from reap.install.wanted import Want
from tests.fakes import FakeDevice

READ = "android.permission.READ_EXTERNAL_STORAGE"
WRITE = "android.permission.WRITE_EXTERNAL_STORAGE"


def app_plan(key, package, outcome):
    return AppPlan(Want(key, "pack", None, package, False, None), outcome, package, None, None, None, None)


def test_new_installs_always_need_their_grants():
    dev = FakeDevice()
    grants = needed_grants(dev, [app_plan("retroarch", "com.retroarch.aarch64", "install"), app_plan("ppsspp", "org.ppsspp.ppsspp", "install")])
    assert grants == [Grant("com.retroarch.aarch64", "permission", READ), Grant("com.retroarch.aarch64", "permission", WRITE)]
    assert dev.commands == []


def test_installed_apps_are_asked_first():
    dev = FakeDevice(dumpsys={"com.retroarch.aarch64": f"      {READ}: granted=true, flags=[ ]\n      {WRITE}: granted=false, flags=[ ]\n"})
    dev.on("appops get dev.imranr.obtainium REQUEST_INSTALL_PACKAGES", lambda c: "REQUEST_INSTALL_PACKAGES: default\n")
    grants = needed_grants(dev, [app_plan("retroarch", "com.retroarch.aarch64", "unchanged"), app_plan("obtainium", "dev.imranr.obtainium", "unchanged")])
    assert grants == [
        Grant("com.retroarch.aarch64", "permission", WRITE),
        Grant("dev.imranr.obtainium", "appop", "REQUEST_INSTALL_PACKAGES"),
    ]


def test_blocked_apps_get_no_grant():
    assert needed_grants(FakeDevice(), [app_plan("retroarch", "com.retroarch.aarch64", "blocked")]) == []


def test_apply_grant_uses_pm_for_permissions_and_appops_for_app_ops():
    dev = FakeDevice()
    dev.on("pm grant", lambda c: "")
    dev.on("appops set", lambda c: "")
    apply_grant(dev, Grant("com.retroarch.aarch64", "permission", READ))
    apply_grant(dev, Grant("dev.imranr.obtainium", "appop", "REQUEST_INSTALL_PACKAGES"))
    assert dev.commands == [
        f"pm grant com.retroarch.aarch64 {READ}",
        "appops set dev.imranr.obtainium REQUEST_INSTALL_PACKAGES allow",
    ]
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_grants.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.install.grants'`.

- [x] **Step 3: Write the implementation**

`src/reap/install/grants.py`:

```python
"""Grants reap gives the apps it installs (docs/topics/install.md#grants)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.device.adb import DeviceLike

# App key -> its grants. A "permission" is a runtime permission, given with `pm grant`: RetroArch's
# buildbot build targets SDK 28 and uses legacy storage, which runs on the two storage permissions
# (docs/topics/install.md#storage-access). An "appop" is set with `appops set`.
GRANTS: dict[str, tuple[tuple[str, str], ...]] = {
    "retroarch": (
        ("permission", "android.permission.READ_EXTERNAL_STORAGE"),
        ("permission", "android.permission.WRITE_EXTERNAL_STORAGE"),
    ),
    "obtainium": (("appop", "REQUEST_INSTALL_PACKAGES"),),
}


@dataclass(frozen=True)
class Grant:
    package: str
    kind: str
    name: str


def _in_place(device: DeviceLike, grant: Grant) -> bool:
    if grant.kind == "permission":
        state = device.shell(f"dumpsys package {grant.package}")
        return re.search(rf"\b{re.escape(grant.name)}: granted=true\b", state) is not None
    state = device.shell(f"appops get {grant.package} {grant.name}")
    return re.search(rf"\b{grant.name}: allow\b", state) is not None


def needed_grants(device: DeviceLike, plans) -> list[Grant]:
    grants = []
    for plan in plans:
        if plan.outcome == "blocked":
            continue
        for kind, name in GRANTS.get(plan.want.key, ()):
            grant = Grant(plan.package, kind, name)
            if plan.outcome == "install" or not _in_place(device, grant):
                grants.append(grant)
    return grants


def apply_grant(device: DeviceLike, grant: Grant) -> None:
    if grant.kind == "permission":
        device.shell(f"pm grant {grant.package} {grant.name}")
    else:
        device.shell(f"appops set {grant.package} {grant.name} allow")
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_grants.py -v`
Expected: 4 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/install/grants.py tests/test_grants.py
git commit -m "feat: permission and app-op grants"
```

---

### Task 14: Device state

**Files:**
- Create: `src/reap/state.py`
- Create: `tests/test_state.py`

**Interfaces:**
- Produces: `reap.state.DeviceState`, with:
  - `.load(path) -> DeviceState` (a classmethod) and `.data` (a dict with `pack`, `apps`, `cores`, `retroarch` and `obtainium_import` keys);
  - `.record_pack(tag, variant)`;
  - `.record_app(package, key, version_code, version_name, sha256, source_url)`;
  - `.save()`, which writes atomically.

  `reap.state.now() -> str` gives UTC ISO seconds; tests monkeypatch it.

  The module imports nothing from reap, so it sits at layer 0 of `docs/architecture.md#layers`, where every step can use it.

- [x] **Step 1: Write the failing tests**

`tests/test_state.py`:

```python
import json

from reap import state as state_module
from reap.state import DeviceState


def test_new_state_has_empty_sections(tmp_path):
    state = DeviceState.load(tmp_path / "S1" / "state.json")
    assert state.data == {"pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None}


def test_records_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(state_module, "now", lambda: "2026-10-12T17:00:00+00:00")
    path = tmp_path / "S1" / "state.json"
    state = DeviceState.load(path)
    state.record_pack("v7.19.0", "dual-screen")
    state.record_app("org.ppsspp.ppsspp", "ppsspp", 7, "1.19.3", "abc", "https://dl/p.apk")
    state.save()
    saved = json.loads(path.read_text())
    assert saved["pack"] == {"tag": "v7.19.0", "variant": "dual-screen"}
    assert saved["apps"]["org.ppsspp.ppsspp"] == {
        "key": "ppsspp", "version_code": 7, "version_name": "1.19.3", "source_url": "https://dl/p.apk",
        "sha256": "abc", "installed_at": "2026-10-12T17:00:00+00:00",
    }
    assert DeviceState.load(path).data == saved
    assert not path.with_suffix(".json.tmp").exists()
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_state.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.state'`.

- [x] **Step 3: Write the implementation**

`src/reap/state.py`:

```python
"""What reap did to one device: var/devices/<serial>/state.json (docs/topics/install.md#state-and-cache)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

EMPTY = {"pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DeviceState:
    def __init__(self, path: Path, data: dict):
        self.path = Path(path)
        self.data = data

    @classmethod
    def load(cls, path: Path) -> DeviceState:
        path = Path(path)
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        return cls(path, {**json.loads(json.dumps(EMPTY)), **data})

    def record_pack(self, tag: str, variant: str) -> None:
        self.data["pack"] = {"tag": tag, "variant": variant}

    def record_app(
        self, package: str, key: str, version_code: int, version_name: str, sha256: str, source_url: str | None
    ) -> None:
        self.data["apps"][package] = {
            "key": key,
            "version_code": version_code,
            "version_name": version_name,
            "source_url": source_url,
            "sha256": sha256,
            "installed_at": now(),
        }

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.data, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self.path)
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_state.py -v`
Expected: 2 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/state.py tests/test_state.py
git commit -m "feat: per-device state"
```

---

### Task 15: Installing apps

**Files:**
- Create: `src/reap/install/apply.py`
- Create: `tests/test_apply_apps.py`

**Interfaces:**
- Consumes: `AppPlan` and `CHANGES` (Task 12); `DeviceState` (Task 14); `ApkCache` (Task 10); `InstallResult` (impl-01).
- Produces:
  - `reap.install.apply.AppResult(plan: AppPlan, ok: bool, message: str)`
  - `reap.install.apply.apply_apps(device, plans, state, cache) -> list[AppResult]`
  - `reap.install.apply.ERROR_HINTS`

- [x] **Step 1: Write the failing tests**

`tests/test_apply_apps.py`:

```python
from pathlib import Path

from reap.apk.inspect import ApkInfo
from reap.device.adb import InstallResult
from reap.install.apply import apply_apps
from reap.install.plan import AppPlan
from reap.install.wanted import Want
from reap.state import DeviceState
from tests.fakes import FakeDevice


class Cache:
    def __init__(self):
        self.forgotten = []

    def forget(self, url):
        self.forgotten.append(url)


def app_plan(outcome, name="x.apk"):
    info = ApkInfo("org.example", 10, "1.0", 21, ("arm64-v8a",), ("k",), "sha")
    return AppPlan(Want("example", "pack", None, "org.example", False, None), outcome, "org.example", None, info, Path(name), "https://dl/x.apk")


def test_only_install_and_upgrade_are_carried_out(tmp_path):
    dev = FakeDevice()
    state = DeviceState.load(tmp_path / "state.json")
    results = apply_apps(dev, [app_plan("install"), app_plan("unchanged", "y.apk"), app_plan("blocked", "z.apk")], state, Cache())
    assert dev.installed == [Path("x.apk")]
    assert [(r.ok, r.message) for r in results] == [(True, "installed 1.0")]
    assert DeviceState.load(tmp_path / "state.json").data["apps"]["org.example"]["sha256"] == "sha"


def test_failure_is_reported_with_a_hint_and_not_recorded(tmp_path):
    dev = FakeDevice()
    dev.install_outputs["x.apk"] = InstallResult(False, "Failure [INSTALL_FAILED_DEPRECATED_SDK_VERSION: ...]")
    state = DeviceState.load(tmp_path / "state.json")
    (result,) = apply_apps(dev, [app_plan("install")], state, Cache())
    assert result.ok is False
    assert result.message.startswith("INSTALL_FAILED_DEPRECATED_SDK_VERSION: ")
    assert "never bypasses" in result.message
    assert state.data["apps"] == {}


def test_parse_failure_forgets_the_download(tmp_path):
    dev = FakeDevice()
    dev.install_outputs["x.apk"] = InstallResult(False, "Failure [INSTALL_PARSE_FAILED_NOT_APK: ...]")
    cache = Cache()
    apply_apps(dev, [app_plan("upgrade")], DeviceState.load(tmp_path / "s.json"), cache)
    assert cache.forgotten == ["https://dl/x.apk"]
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_apply_apps.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.install.apply'`.

- [x] **Step 3: Write the implementation**

`src/reap/install/apply.py`:

```python
"""Carries out install and upgrade outcomes (docs/topics/install.md#order-of-an-apply, #errors)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.device.adb import DeviceLike
from reap.install.plan import CHANGES, AppPlan
from reap.state import DeviceState

DONE = {"install": "installed", "upgrade": "upgraded"}
ERROR_HINTS = {
    "INSTALL_FAILED_UPDATE_INCOMPATIBLE": "signed by someone else; reap never uninstalls to get past this",
    "INSTALL_FAILED_OLDER_SDK": "the app needs a newer Android than this device has",
    "INSTALL_FAILED_NO_MATCHING_ABIS": "the app has no build for this device's CPU",
    "INSTALL_FAILED_DEPRECATED_SDK_VERSION": "the app targets an Android version this device rejects; reap never bypasses this",
    "INSTALL_FAILED_VERSION_DOWNGRADE": "reap tried to downgrade, which is a reap bug; please report it",
    "INSTALL_FAILED_INSUFFICIENT_STORAGE": "the device is out of storage",
}
PARSE_HINT = "the downloaded file is damaged; it was removed from the cache and is downloaded again next run"


@dataclass(frozen=True)
class AppResult:
    plan: AppPlan
    ok: bool
    message: str


def apply_apps(device: DeviceLike, plans: list[AppPlan], state: DeviceState, cache) -> list[AppResult]:
    results = []
    for plan in plans:
        if plan.outcome not in CHANGES:
            continue
        outcome = device.install(plan.apk_path)
        if outcome.ok:
            apk = plan.apk
            state.record_app(plan.package, plan.want.key, apk.version_code, apk.version_name, apk.sha256, plan.source_url)
            state.save()
            results.append(AppResult(plan, True, f"{DONE[plan.outcome]} {apk.version_name}"))
            continue
        code = outcome.failure_code
        if code and code.startswith("INSTALL_PARSE_FAILED") and plan.source_url:
            cache.forget(plan.source_url)
            hint = PARSE_HINT
        else:
            hint = ERROR_HINTS.get(code or "", outcome.output)
        results.append(AppResult(plan, False, f"{code or 'install failed'}: {hint}"))
    return results
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_apply_apps.py -v`
Expected: 3 passed.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/install/apply.py tests/test_apply_apps.py
git commit -m "feat: install and upgrade apps"
```

---

### Task 16: Steps, the pipeline, and `reap plan` / `reap apply` / `reap pack`

This task builds the step contract and the pipeline from `docs/architecture.md#steps`. Each concern is
a step that plans, prints and applies its own part, and the order lives in one function. impl-03 and
impl-04 each add a step and touch nothing else in the pipeline.

**Files:**
- Create: `src/reap/run.py`
- Create: `src/reap/install/step.py`
- Create: `src/reap/pipeline.py`
- Create: `src/reap/commands/plan_apply.py`
- Create: `src/reap/commands/pack.py`
- Modify: `src/reap/context.py` (add `http` and `ask`)
- Modify: `src/reap/cli.py` (register `plan`, `apply`, `pack`; accept `http=` and `ask=` in `main`)
- Modify: `src/reap/commands/doctor.py` (network checks)
- Modify: `tests/test_doctor.py` (serve the network checks)
- Modify: `tests/fakes.py` (add `InstallingDevice`)
- Create: `tests/test_pipeline.py`
- Create: `tests/test_apps_plan.py`
- Create: `tests/test_plan_apply_commands.py`

**Interfaces:**
- Consumes: Tasks 1–15; impl-01's `Context`, `load_configs`, `select`, `add_device_options`, `resolve` and `installed_packages`.
- Produces:
  - the step contract (`docs/architecture.md#steps`):
    - `reap.run.DeviceRun(ctx, device, facts, resolved, pack, installed, state)`, with `.values`. `installed` is read for planning; during apply the pipeline re-reads it before each step after the first.
    - `reap.run.StepPlan(name, data=None, lines=[], changes=False, failed=False, problems=[], notes=[])`
    - `reap.run.Outcome(ok, message, pending=False)`
    - `reap.run.Step`, a Protocol with `name`, `plan(run, earlier) -> StepPlan` and `apply(run, plan, earlier) -> list[Outcome]`
  - the first two steps:
    - `reap.install.step.AppsStep(http, verifiers=None)`, whose `StepPlan.data` is an `AppsPlan`
    - `reap.install.step.AppsPlan(items: tuple[AppPlan, ...])`: iterable, with `get(key) -> AppPlan | None` and `installed_after(installed) -> dict[str, int]`. Later steps read the apps plan only through it.
    - `reap.install.step.GrantsStep()`, whose `data` is a `list[Grant]`. At apply time it skips, as a failed `Outcome`, any grant whose app isn't installed.
    - `reap.install.step.Verifier = Callable[[Http, str, ApkInfo], str]` and `settle_packages(plans)`
  - the pipeline:
    - `reap.pipeline.DevicePlan(run, steps: dict[str, StepPlan], error: str | None = None)`, with `.changes` and `.failed`
    - `default_steps(ctx, args) -> list[Step]`, the only place the step order lives; impl-03 and impl-04 add their steps here
    - `plan_device(ctx, device, facts, builtin, user, steps) -> DevicePlan`. A `ReapError` from a step's plan stops planning that device and sets `error`; such a device is never applied.
    - `apply_device(plan, steps) -> list[Outcome]`. A `ReapError` from a step's apply becomes a failed `Outcome` naming the steps that didn't run, and the outcomes so far are returned.
    - `render_plan(plan) -> str` and `render_outcomes(serial, outcomes) -> str`
  - the commands: `reap.commands.plan_apply.run_plan` and `run_apply`, with exit codes as in `docs/topics/cli.md#exit-codes`. `run_apply` exits 2 when any `Outcome` is pending.
  - the CLI plumbing:
    - `Context.http` and `Context.ask`
    - `cli.main(..., http=None, ask=None)`; a bare transport (such as a `FakeWeb`) passed as `http=` is wrapped in an `Http`
  - the test helper `tests.fakes.InstallingDevice(..., fail_packages=None)`: a `FakeDevice` whose successful installs show up in `pm list packages`. `fail_packages` maps a package to the failure code its install returns. impl-03 and impl-04 use it too.

- [x] **Step 1: Write the failing tests**

Modify `tests/fakes.py` (impl-01). Add the import at the top and the class at the end. The grants step
now checks the device after the apps step, so command tests need a device whose package list follows
its installs:

```python
from reap.apk.inspect import inspect_apk


class InstallingDevice(FakeDevice):
    """A FakeDevice whose successful installs show up in `pm list packages`, as on a real device.

    `fail_packages` maps a package to the failure code its install returns.
    """

    def __init__(self, *args, fail_packages: dict[str, str] | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fail_packages = dict(fail_packages or {})

    def install(self, apk: Path) -> InstallResult:
        info = inspect_apk(apk)
        if info.package in self.fail_packages:
            self.installed.append(Path(apk))
            return InstallResult(False, f"Failure [{self.fail_packages[info.package]}]")
        result = super().install(apk)
        if result.ok:
            self.packages[info.package] = info.version_code
        return result
```

`tests/test_pipeline.py` tests the step contract with stand-in steps:

```python
import io

from reap import pipeline
from reap.config.builtin import load_builtin
from reap.context import Context
from reap.device.facts import read_facts
from reap.errors import DeviceError
from reap.pack.model import Pack
from reap.run import Outcome, StepPlan
from reap.state import DeviceState
from reap.workspace import Workspace
from tests.fakes import FakeDevice


class Recorder:
    """A stand-in step. `fails_in="plan"` or `"apply"` makes it raise, as a step does when adb loses the device."""

    def __init__(self, name, changes=False, pending=False, problem=None, fails_in=None):
        self.name = name
        self._changes, self._pending, self._problem, self._fails_in = changes, pending, problem, fails_in
        self.saw = None
        self.installed_at_apply = None

    def plan(self, run, earlier):
        self.saw = list(earlier)
        if self._fails_in == "plan":
            raise DeviceError("device went away")
        return StepPlan(self.name, lines=[f"  {self.name}"], changes=self._changes,
                        problems=[self._problem] if self._problem else [])

    def apply(self, run, plan, earlier):
        self.installed_at_apply = dict(run.installed)
        if self._fails_in == "apply":
            raise DeviceError("device went away")
        return [Outcome(True, f"{self.name} done", pending=self._pending)]


class Installer(Recorder):
    """Installs a package while applying, as the apps step does."""

    def apply(self, run, plan, earlier):
        run.device.packages["org.example"] = 1
        return super().apply(run, plan, earlier)


def planned(tmp_path, monkeypatch, steps):
    monkeypatch.setattr(pipeline, "fetch_pack", lambda http, cache, version, variant: Pack("v7.19.0", variant, ()))
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    device = FakeDevice()
    return pipeline.plan_device(ctx, device, read_facts(device), load_builtin(), {}, steps)


def test_steps_plan_in_order_and_see_only_earlier_steps(tmp_path, monkeypatch):
    first, second = Recorder("first"), Recorder("second", changes=True)
    plan = planned(tmp_path, monkeypatch, [first, second])
    assert (first.saw, second.saw) == ([], ["first"])
    assert list(plan.steps) == ["first", "second"]
    assert plan.changes and not plan.failed


def test_render_prints_each_steps_lines_then_problems(tmp_path, monkeypatch):
    plan = planned(tmp_path, monkeypatch, [Recorder("first", problem="it broke"), Recorder("second")])
    assert pipeline.render_plan(plan).splitlines()[1:] == ["  first", "  second", f"  {'problem':<16} it broke"]
    assert plan.failed


def test_apply_records_the_pack_and_passes_outcomes_through(tmp_path, monkeypatch):
    steps = [Recorder("first"), Recorder("second", pending=True)]
    plan = planned(tmp_path, monkeypatch, steps)
    assert pipeline.apply_device(plan, steps) == [Outcome(True, "first done"), Outcome(True, "second done", pending=True)]
    saved = DeviceState.load(tmp_path / "var" / "devices" / "THOR0001" / "state.json").data
    assert saved["pack"] == {"tag": "v7.19.0", "variant": "standard"}


def test_each_apply_sees_what_earlier_steps_installed(tmp_path, monkeypatch):
    steps = [Installer("first"), Recorder("second")]
    pipeline.apply_device(planned(tmp_path, monkeypatch, steps), steps)
    assert steps[0].installed_at_apply == {}
    assert steps[1].installed_at_apply == {"org.example": 1}


def test_an_apply_error_stops_the_device_and_keeps_what_was_done(tmp_path, monkeypatch):
    steps = [Recorder("first"), Recorder("second", fails_in="apply"), Recorder("third")]
    outcomes = pipeline.apply_device(planned(tmp_path, monkeypatch, steps), steps)
    assert outcomes == [
        Outcome(True, "first done"),
        Outcome(False, "second: device went away; stopped, so third did not run"),
    ]
    assert steps[2].installed_at_apply is None


def test_a_plan_error_leaves_the_device_alone(tmp_path, monkeypatch):
    steps = [Recorder("first", changes=True), Recorder("second", fails_in="plan"), Recorder("third")]
    plan = planned(tmp_path, monkeypatch, steps)
    assert list(plan.steps) == ["first"]
    assert plan.failed and not plan.changes
    assert pipeline.render_plan(plan).splitlines()[-1] == (
        f"  {'problem':<16} second: device went away; planning stopped, so nothing is applied to this device"
    )
```

`tests/test_apps_plan.py` tests what later steps ask the apps plan:

```python
from reap.apk.inspect import ApkInfo
from reap.install.plan import AppPlan
from reap.install.step import AppsPlan
from reap.install.wanted import Want


def app(key, package, outcome, code=2):
    apk = ApkInfo(package, code, "2.0", 21, ("arm64-v8a",), ("k",), "sha")
    return AppPlan(Want(key, "pack", None, package, False, None), outcome, package, None, apk, None, None)


PLAN = AppsPlan((
    app("retroarch", "com.retroarch.aarch64", "install"),
    app("ppsspp", "org.ppsspp.ppsspp", "upgrade", code=9),
    app("dolphin", "org.dolphinemu.dolphinemu", "blocked"),
    app("melonds", "me.magnum.melonds", "unchanged"),
))


def test_get_finds_an_app_by_key_and_the_plan_iterates_in_order():
    assert PLAN.get("ppsspp").package == "org.ppsspp.ppsspp"
    assert PLAN.get("eden") is None
    assert [a.want.key for a in PLAN] == ["retroarch", "ppsspp", "dolphin", "melonds"]


def test_installed_after_adds_installs_and_upgrades_only():
    now = {"org.ppsspp.ppsspp": 7, "me.magnum.melonds": 2, "org.dolphinemu.dolphinemu": 1}
    assert PLAN.installed_after(now) == {
        "org.ppsspp.ppsspp": 9, "me.magnum.melonds": 2, "org.dolphinemu.dolphinemu": 1, "com.retroarch.aarch64": 2,
    }
```

`tests/test_plan_apply_commands.py` tests the commands end to end through the CLI:

```python
import io
import json

from reap import cli
from reap.pack.fetch import PACK_API
from tests.apkbuild import make_apk
from tests.fakenet import FakeWeb, Page
from tests.fakes import FakeAdb, InstallingDevice

PPSSPP_PAGE = "https://www.ppsspp.example/download/"


def pack_json():
    apps = [
        {"id": "org.ppsspp.ppsspp", "url": PPSSPP_PAGE, "name": "PPSSPP", "overrideSource": "HTML", "preferredApkIndex": 0,
         "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"ppsspp\.apk$"})},
        {"id": "dev.imranr.obtainium.fake", "url": "https://github.com/x/y", "name": "Unused", "overrideSource": "GitHub",
         "preferredApkIndex": 0, "additionalSettings": json.dumps({"sortMethodChoice": "date"})},
    ]
    return json.dumps({"apps": apps, "settings": {}})


def web(ppsspp_code=7, obtainium_code=3):
    releases = [{"tag_name": "v1.6.17", "name": "v1.6.17", "published_at": "2026-09-13T00:00:00Z", "prerelease": False, "draft": False,
                 "assets": [{"name": "app-arm64-v8a-release.apk", "browser_download_url": "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk"}]}]
    return FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v7.19.0", "assets": [
            {"name": "obtainium-emulation-pack-v7.19.0.json", "browser_download_url": "https://dl.example/pack.json"}]}),
        "https://dl.example/pack.json": pack_json(),
        PPSSPP_PAGE: '<a href="/files/1_19_3/ppsspp.apk">dl</a>',
        "https://www.ppsspp.example/files/1_19_3/ppsspp.apk": Page(make_apk("org.ppsspp.ppsspp", ppsspp_code)),
        "https://api.github.com/repos/ImranR98/Obtainium/releases?per_page=100": json.dumps(releases),
        "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk": Page(make_apk("dev.imranr.obtainium", obtainium_code)),
    })


def workspace(tmp_path, config="systems:\n  sony_playstation_portable: {enabled: true}\n"):
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    return tmp_path


def device(**packages):
    dev = InstallingDevice(packages=packages)
    dev.on("appops", lambda c: "")
    return dev


def run(tmp_path, args, dev, web_, answers=()):
    out = io.StringIO()
    replies = list(answers)
    code = cli.main(["--workspace", str(tmp_path), *args], adb=FakeAdb([dev]), out=out, http=web_, ask=lambda q: replies.pop(0))
    return code, out.getvalue()


def test_plan_lists_changes_and_exits_2(tmp_path):
    code, text = run(workspace(tmp_path), ["plan"], device(), web())
    assert code == 2
    assert "pack v7.19.0 (standard)" in text
    assert "install" in text and "ppsspp" in text and "org.ppsspp.ppsspp" in text
    assert "https://www.ppsspp.example/files/1_19_3/ppsspp.apk" in text
    assert "grant" in text and "REQUEST_INSTALL_PACKAGES" in text


def test_apply_installs_and_a_second_plan_is_empty(tmp_path):
    dev = device()
    code, _ = run(workspace(tmp_path), ["apply", "--yes"], dev, web())
    assert code == 0
    assert len(dev.installed) == 2
    dev.on("appops get dev.imranr.obtainium REQUEST_INSTALL_PACKAGES", lambda c: "REQUEST_INSTALL_PACKAGES: allow\n")
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 0, text


def test_apply_asks_and_a_no_changes_nothing(tmp_path):
    dev = device()
    code, text = run(workspace(tmp_path), ["apply"], dev, web(), answers=[False])
    assert dev.installed == []
    assert "nothing changed" in text
    assert code == 2


def test_a_failed_install_is_reported_and_not_granted(tmp_path):
    dev = device()
    dev.fail_packages["dev.imranr.obtainium"] = "INSTALL_FAILED_INSUFFICIENT_STORAGE"
    code, text = run(workspace(tmp_path), ["apply", "--yes"], dev, web())
    assert code == 1
    assert "ppsspp: installed" in text
    assert "obtainium: INSTALL_FAILED_INSUFFICIENT_STORAGE: the device is out of storage" in text
    assert "grant REQUEST_INSTALL_PACKAGES to dev.imranr.obtainium: not granted, because the app isn't installed" in text
    assert not any(c.startswith("appops set") for c in dev.commands)


def test_extra_apk_supersedes_pack_app(tmp_path):
    ws = workspace(tmp_path)
    (ws / "extra-apks").mkdir()
    (ws / "extra-apks" / "ppsspp-gold.apk").write_bytes(make_apk("org.ppsspp.ppsspp", 9))
    code, text = run(ws, ["plan"], device(), web())
    assert "ppsspp-gold.apk" in text
    assert "replaced by extra-apks/ppsspp-gold.apk" in text


def test_two_extras_with_one_package_is_a_problem(tmp_path):
    ws = workspace(tmp_path, config="obtainium: {install: false}\n")
    (ws / "extra-apks").mkdir()
    (ws / "extra-apks" / "a.apk").write_bytes(make_apk("org.same", 1))
    (ws / "extra-apks" / "b.apk").write_bytes(make_apk("org.same", 2))
    code, text = run(ws, ["plan"], device(), web())
    assert code == 1
    assert "a.apk and b.apk are both org.same" in text


def test_pack_resolve_shows_urls_without_installing(tmp_path):
    dev = device()
    code, text = run(workspace(tmp_path), ["pack", "--resolve"], dev, web())
    assert code == 0
    assert "ppsspp" in text and "https://www.ppsspp.example/files/1_19_3/ppsspp.apk" in text
    assert dev.installed == []
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_pipeline.py tests/test_apps_plan.py tests/test_plan_apply_commands.py -v`
Expected: FAIL. `test_pipeline.py` and `test_apps_plan.py` fail during collection with `ModuleNotFoundError` (`reap.pipeline`, `reap.install.step`).

- [x] **Step 3: Write the implementation**

Modify `src/reap/context.py` (full file):

```python
from dataclasses import dataclass, field
from typing import Any, Callable, TextIO

from reap.workspace import Workspace


def _ask_stdin(question: str) -> bool:
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


@dataclass
class Context:
    """What every command gets: where it works, how it reaches devices and the web, where it prints."""

    workspace: Workspace
    adb: Any
    out: TextIO
    err: TextIO
    http: Any = None
    ask: Callable[[str], bool] = field(default=_ask_stdin)
```

Modify `src/reap/cli.py`. Replace `commands()` and `main`:

```python
def commands() -> dict[str, tuple[AddParser, Run]]:
    """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
    from reap.commands import config_show, devices, doctor, pack, plan_apply

    return {
        "devices": (devices.add_parser, devices.run),
        "config": (config_show.add_parser, config_show.run),
        "doctor": (doctor.add_parser, doctor.run),
        "plan": (plan_apply.add_plan_parser, plan_apply.run_plan),
        "apply": (plan_apply.add_apply_parser, plan_apply.run_apply),
        "pack": (pack.add_parser, pack.run),
    }


def main(
    argv: list[str] | None = None,
    *,
    adb: Any = None,
    out: TextIO | None = None,
    err: TextIO | None = None,
    http: Any = None,
    ask: Any = None,
) -> int:
    table = commands()
    parser = build_parser(table)
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(out or sys.stdout)
        return 1
    if adb is None:
        from reap.device.adb import Adb

        adb = Adb()
    from reap.net import Http

    if http is None:
        http = Http()
    elif not isinstance(http, Http):
        http = Http(transport=http)
    ctx = Context(
        workspace=Workspace((args.workspace or Path.cwd()).resolve()),
        adb=adb,
        out=out or sys.stdout,
        err=err or sys.stderr,
        http=http,
    )
    if ask is not None:
        ctx.ask = ask
    _add, run = table[args.command]
    try:
        return run(ctx, args)
    except ReapError as exc:
        print(f"reap: error: {exc}", file=ctx.err)
        return 1
```

`src/reap/run.py`:

```python
"""What one device run carries, and the contract every step meets (docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from reap.config.resolve import Resolved
from reap.context import Context
from reap.device.adb import DeviceLike
from reap.device.facts import DeviceFacts
from reap.pack.model import Pack
from reap.state import DeviceState


@dataclass
class DeviceRun:
    """Everything a step may read about one device in one run."""

    ctx: Context
    device: DeviceLike
    facts: DeviceFacts
    resolved: Resolved
    pack: Pack
    installed: dict[str, int]  # read for planning; during apply the pipeline re-reads it before each later step
    state: DeviceState

    @property
    def values(self) -> dict[str, Any]:
        return self.resolved.values


@dataclass
class StepPlan:
    """One step's part of `reap plan`: its own data, what to print, and whether it changes or fails anything."""

    name: str
    data: Any = None
    lines: list[str] = field(default_factory=list)
    changes: bool = False
    failed: bool = False
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Outcome:
    """One line of `reap apply` output. `pending` means it waits on the user, such as a tap reap can't see."""

    ok: bool
    message: str
    pending: bool = False


class Step(Protocol):
    name: str

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan: ...

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]: ...
```

`src/reap/install/step.py`:

```python
"""The apps and grants steps (docs/topics/install.md, docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Iterator

from reap.apk.inspect import ApkInfo, inspect_apk
from reap.errors import ReapError
from reap.install.apply import apply_apps
from reap.install.cache import ApkCache
from reap.install.grants import apply_grant, needed_grants
from reap.install.plan import CHANGES, AppPlan, InstalledSigners, decide
from reap.install.wanted import wanted_apps
from reap.net import Http
from reap.pack.resolve import Resolver
from reap.run import DeviceRun, Outcome, StepPlan

# Checks a download against something its source publishes. Returns a warning ("" when verified),
# or raises ReapError to refuse the download.
Verifier = Callable[[Http, str, ApkInfo], str]


@dataclass(frozen=True)
class AppsPlan:
    """The apps step's plan as later steps read it. They ask it about apps rather than reading AppPlan fields."""

    items: tuple[AppPlan, ...]

    def __iter__(self) -> Iterator[AppPlan]:
        return iter(self.items)

    def get(self, key: str) -> AppPlan | None:
        return next((app for app in self.items if app.want.key == key), None)

    def installed_after(self, installed: dict[str, int]) -> dict[str, int]:
        """What the device should have once the apps step has run: `installed`, plus every install and upgrade."""
        return {**installed, **{app.package: app.apk.version_code for app in self.items if app.outcome in CHANGES}}


def settle_packages(plans: list[AppPlan]) -> tuple[list[AppPlan], list[str], list[str]]:
    """An extra APK replaces a pack app with the same package; two extras with one package is a problem."""
    problems, notes = [], []
    extras: dict[str, AppPlan] = {}
    for plan in [p for p in plans if p.want.kind == "extra"]:
        if plan.package in extras:
            problems.append(f"{extras[plan.package].want.key} and {plan.want.key} are both {plan.package}; keep one in extra-apks/")
        else:
            extras[plan.package] = plan
    clashing = {pkg for pkg in extras if sum(1 for p in plans if p.want.kind == "extra" and p.package == pkg) > 1}
    kept = []
    for plan in plans:
        if plan.package in clashing:
            continue
        if plan.want.kind != "extra" and plan.package in extras:
            notes.append(f"{plan.want.key} ({plan.package}) is replaced by extra-apks/{extras[plan.package].want.key}")
            continue
        kept.append(plan)
    return kept, problems, notes


def _lines(plans: list[AppPlan]) -> list[str]:
    lines = []
    for app in plans:
        installed = "-" if app.installed_code is None else str(app.installed_code)
        line = f"  {app.outcome:<16} {app.want.key:<14} {app.package:<34} {installed} -> {app.apk.version_code} ({app.apk.version_name})"
        if app.source_url and app.outcome in CHANGES:
            line += f"  from {app.source_url}"
        lines.append(line)
        if app.reason:
            lines.append(f"  {'':<16} {'':<14} {app.reason}")
        if app.warning:
            lines.append(f"  {'':<16} {'':<14} warning: {app.warning}")
    return lines


class AppsStep:
    name = "apps"

    def __init__(self, http: Http, verifiers: dict[str, Verifier] | None = None):
        self._http = http
        self._resolver = Resolver(http)
        self._verifiers = dict(verifiers or {})

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        workspace, values = run.ctx.workspace, run.values
        wants, problems = wanted_apps(values, run.pack, workspace.extra_apks_dir(values["extra_apks"]["dir"]))
        cache = ApkCache(workspace.cache / "apks", self._http)
        signers = InstalledSigners(run.device, workspace.cache / "signers" / run.facts.serial)
        plans: list[AppPlan] = []
        for want in wants:
            try:
                if want.kind == "extra":
                    path, url = want.path, None
                else:
                    resolution = self._resolver.resolve(want.entry, run.facts.abis)
                    path, url = cache.fetch(resolution.url), resolution.url
                apk = inspect_apk(path)
                verify = self._verifiers.get(want.key)
                extra_warning = verify(self._http, url, apk) if verify and url else ""
                app = decide(want, apk, path, url, run.installed, run.facts, values["updates"]["apps"], signers)
                if extra_warning:
                    app = replace(app, warning="; ".join(w for w in (app.warning, extra_warning) if w))
                plans.append(app)
            except ReapError as exc:
                problems.append(f"{want.key}: {exc}")
        plans, clash_problems, notes = settle_packages(plans)
        problems += clash_problems
        return StepPlan(
            self.name,
            data=AppsPlan(tuple(plans)),
            lines=_lines(plans),
            changes=any(p.outcome in CHANGES for p in plans),
            failed=bool(problems) or any(p.outcome == "blocked" for p in plans),
            problems=problems,
            notes=notes,
        )

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        cache = ApkCache(run.ctx.workspace.cache / "apks", self._http)
        return [Outcome(r.ok, f"{r.plan.want.key}: {r.message}") for r in apply_apps(run.device, plan.data, run.state, cache)]


class GrantsStep:
    name = "grants"

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        grants = needed_grants(run.device, earlier["apps"].data)
        lines = [f"  {'grant':<16} {g.package} {g.name}" for g in grants]
        return StepPlan(self.name, data=grants, lines=lines, changes=bool(grants))

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        outcomes = []
        for grant in plan.data:
            if grant.package not in run.installed:
                message = f"grant {grant.name} to {grant.package}: not granted, because the app isn't installed"
                outcomes.append(Outcome(False, message))
                continue
            apply_grant(run.device, grant)
            outcomes.append(Outcome(True, f"granted {grant.name} to {grant.package}"))
        return outcomes
```

`src/reap/pipeline.py`:

```python
"""Runs the steps for each device, in one declared order (docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.config.resolve import resolve
from reap.device.facts import installed_packages
from reap.errors import ReapError
from reap.install.step import AppsStep, GrantsStep
from reap.pack.fetch import fetch_pack
from reap.run import DeviceRun, Outcome, Step, StepPlan
from reap.state import DeviceState


@dataclass
class DevicePlan:
    run: DeviceRun
    steps: dict[str, StepPlan]
    error: str | None = None  # a step's plan raised: the device is reported and never applied

    @property
    def changes(self) -> bool:
        return self.error is None and any(s.changes for s in self.steps.values())

    @property
    def failed(self) -> bool:
        return self.error is not None or any(s.failed or s.problems for s in self.steps.values())


def default_steps(ctx, args) -> list[Step]:
    """The pipeline, in docs/topics/install.md#order-of-an-apply order. The order lives here and nowhere else."""
    return [
        AppsStep(ctx.http),
        GrantsStep(),
    ]


def plan_device(ctx, device, facts, builtin, user, steps: list[Step]) -> DevicePlan:
    resolved = resolve(builtin, user, facts)
    values = resolved.values
    pack = fetch_pack(ctx.http, ctx.workspace.cache / "packs", values["pack"]["version"], values["pack"]["variant"])
    state = DeviceState.load(ctx.workspace.device_dir(facts.serial) / "state.json")
    run = DeviceRun(ctx, device, facts, resolved, pack, installed_packages(device), state)
    plans: dict[str, StepPlan] = {}
    for step in steps:
        try:
            plans[step.name] = step.plan(run, plans)
        except ReapError as exc:
            return DevicePlan(run, plans, error=f"{step.name}: {exc}")
    return DevicePlan(run, plans)


def apply_device(plan: DevicePlan, steps: list[Step]) -> list[Outcome]:
    """Each step in order. A ReapError stops this device, and what was already done is still returned."""
    run = plan.run
    run.state.record_pack(run.pack.tag, run.pack.variant)
    run.state.save()
    outcomes: list[Outcome] = []
    for index, step in enumerate(steps):
        try:
            if index:
                # Earlier steps changed the device: each step's apply sees what is installed now.
                run.installed = installed_packages(run.device)
            outcomes += step.apply(run, plan.steps[step.name], plan.steps)
        except ReapError as exc:
            rest = ", ".join(s.name for s in steps[index + 1 :])
            outcomes.append(Outcome(False, f"{step.name}: {exc}" + (f"; stopped, so {rest} did not run" if rest else "")))
            break
        finally:
            run.state.save()
    return outcomes


def render_plan(plan: DevicePlan) -> str:
    facts, pack = plan.run.facts, plan.run.pack
    lines = [f"{facts.serial} ({facts.manufacturer} {facts.model}): pack {pack.tag} ({pack.variant})"]
    for step_plan in plan.steps.values():
        lines += step_plan.lines
    for step_plan in plan.steps.values():
        lines += [f"  {'note':<16} {note}" for note in step_plan.notes]
        lines += [f"  {'problem':<16} {problem}" for problem in step_plan.problems]
    if plan.error:
        lines.append(f"  {'problem':<16} {plan.error}; planning stopped, so nothing is applied to this device")
    if not plan.changes and not plan.failed:
        lines.append("  nothing to do")
    return "\n".join(lines)


def render_outcomes(serial: str, outcomes: list[Outcome]) -> str:
    return "\n".join([f"{serial}:"] + [f"  {'ok  ' if o.ok else 'FAIL'}  {o.message}" for o in outcomes])
```

`src/reap/commands/plan_apply.py`:

```python
"""`reap plan` and `reap apply` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import add_device_options, load_configs, select
from reap.pipeline import apply_device, default_steps, plan_device, render_outcomes, render_plan


def add_plan_parser(sub) -> None:
    parser = sub.add_parser("plan", help="show what apply would do; change nothing")
    add_device_options(parser, allow_all=True)


def add_apply_parser(sub) -> None:
    parser = sub.add_parser("apply", help="show the plan, ask, then carry it out")
    add_device_options(parser, allow_all=True)
    parser.add_argument("--yes", action="store_true", help="don't ask before applying")


def _plans(ctx, args, steps):
    builtin, user = load_configs(ctx)
    chosen = select(ctx, builtin, user, args.device, args.all, offer_all=True)
    return [plan_device(ctx, c.device, c.facts, builtin, user, steps) for c in chosen]


def run_plan(ctx, args) -> int:
    plans = _plans(ctx, args, default_steps(ctx, args))
    for plan in plans:
        print(render_plan(plan), file=ctx.out)
    if any(p.failed for p in plans):
        return 1
    return 2 if any(p.changes for p in plans) else 0


def run_apply(ctx, args) -> int:
    steps = default_steps(ctx, args)
    plans = _plans(ctx, args, steps)
    for plan in plans:
        print(render_plan(plan), file=ctx.out)
    to_apply = [p for p in plans if p.changes]
    failed = any(p.failed for p in plans)
    if not to_apply:
        return 1 if failed else 0
    if not args.yes and not ctx.ask("Apply these changes?"):
        print("nothing changed", file=ctx.out)
        return 2
    waiting = False
    for plan in to_apply:
        outcomes = apply_device(plan, steps)
        print(render_outcomes(plan.run.facts.serial, outcomes), file=ctx.out)
        failed = failed or any(not o.ok for o in outcomes)
        waiting = waiting or any(o.pending for o in outcomes)
    if failed:
        return 1
    return 2 if waiting else 0
```

`src/reap/commands/pack.py`:

```python
"""`reap pack [--resolve]` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import add_device_options, load_configs, select
from reap.config.resolve import resolve
from reap.errors import ReapError
from reap.install.wanted import wanted_apps
from reap.pack.fetch import fetch_pack
from reap.pack.resolve import Resolver


def add_parser(sub) -> None:
    parser = sub.add_parser("pack", help="show the pack release and variant; --resolve shows each app's APK")
    add_device_options(parser, allow_all=False)
    parser.add_argument("--resolve", action="store_true", help="resolve every app the device needs, without installing")


def run(ctx, args) -> int:
    builtin, user = load_configs(ctx)
    (chosen,) = select(ctx, builtin, user, args.device, False)
    values = resolve(builtin, user, chosen.facts).values
    pack = fetch_pack(ctx.http, ctx.workspace.cache / "packs", values["pack"]["version"], values["pack"]["variant"])
    print(f"{chosen.facts.serial}: pack {pack.tag} ({pack.variant}), {len(pack.entries)} entries", file=ctx.out)
    if not args.resolve:
        return 0
    wants, problems = wanted_apps(values, pack, ctx.workspace.extra_apks_dir(values["extra_apks"]["dir"]))
    resolver = Resolver(ctx.http)
    failed = bool(problems)
    for want in wants:
        if want.kind == "extra":
            print(f"  {want.key:<16} extra-apks/{want.key}", file=ctx.out)
            continue
        try:
            resolution = resolver.resolve(want.entry, chosen.facts.abis)
            print(f"  {want.key:<16} {resolution.version:<14} {resolution.url}", file=ctx.out)
        except ReapError as exc:
            failed = True
            print(f"  {want.key:<16} FAIL {exc}", file=ctx.out)
    for problem in problems:
        print(f"  problem          {problem}", file=ctx.out)
    return 1 if failed else 0
```

Modify `src/reap/commands/doctor.py`. Add `network_checks` and call it from `run`:

```python
from reap.errors import NetError


def network_checks(ctx) -> list[Check]:
    checks = []
    try:
        limit = ctx.http.get_json("https://api.github.com/rate_limit")["resources"]["core"]
        token = "with GITHUB_TOKEN" if ctx.http.has_token else "anonymous; set GITHUB_TOKEN for more"
        checks.append(Check(True, "github", f"{limit['remaining']} of {limit['limit']} API requests left ({token})"))
    except (NetError, KeyError, ValueError) as exc:
        checks.append(Check(False, "github", f"api.github.com not reachable: {exc}"))
    try:
        ctx.http.get("https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended")
        checks.append(Check(True, "buildbot", "buildbot.libretro.com reachable"))
    except NetError as exc:
        checks.append(Check(False, "buildbot", f"not reachable: {exc}"))
    return checks


def run(ctx, args) -> int:
    checks = local_checks(ctx) + network_checks(ctx)
    for check in checks:
        print(f"{'ok  ' if check.ok else 'FAIL'}  {check.name}: {check.detail}", file=ctx.out)
    return 0 if all(check.ok for check in checks) else 1
```

Modify `tests/test_doctor.py` (impl-01). Its `run_doctor` helper now serves the two network checks:

```python
from tests.fakenet import FakeWeb

NET = {
    "https://api.github.com/rate_limit": '{"resources": {"core": {"remaining": 59, "limit": 60}}}',
    "https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended": "2026-10-12 00000000 x_libretro_android.so.zip\n",
}


def run_doctor(tmp_path, adb):
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), "doctor"], adb=adb, out=out, http=FakeWeb(NET))
    return code, out.getvalue()
```

- [x] **Step 4: Run the whole suite**

Run: `uv run pytest -v`
Expected: every test passes, including `tests/test_architecture.py` (impl-01 Task 12). The new units
`reap.state`, `reap.run` and `reap.pipeline` are already in the layer table, and no import points
upward. If the architecture test fails, fix the import, not the table, unless the doc is wrong.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap tests/fakes.py tests/test_pipeline.py tests/test_apps_plan.py tests/test_plan_apply_commands.py tests/test_doctor.py
git commit -m "feat: step pipeline with reap plan, apply and pack"
```

---

### Task 17: The opt-in live resolution test

**Files:**
- Create: `tests/conftest.py`
- Create: `tests/test_live.py`
- Modify: `pyproject.toml` (register the `live` marker)

**Interfaces:**
- Consumes: `fetch_pack`, `Resolver`, `load_builtin`, `Http`.

- [x] **Step 1: Register the marker and the skip rule**

Append to the `[tool.pytest.ini_options]` table in `pyproject.toml`:

```toml
markers = ["live: talks to the real network; run with REAP_LIVE=1"]
```

`tests/conftest.py`:

```python
import os

import pytest


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REAP_LIVE") == "1":
        return
    skip = pytest.mark.skip(reason="live test; set REAP_LIVE=1 to run")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip)
```

- [x] **Step 2: Write the live test**

`tests/test_live.py`:

```python
import pytest

from reap.config.builtin import load_builtin
from reap.net import Http
from reap.pack.fetch import fetch_pack
from reap.pack.model import entry_from_source
from reap.pack.resolve import Resolver


@pytest.mark.live
@pytest.mark.parametrize("variant", ["standard", "dual-screen"])
def test_every_catalog_app_resolves_to_an_https_apk(tmp_path, variant):
    apps = load_builtin().defaults["apps"]
    http = Http()
    pack = fetch_pack(http, tmp_path, "latest", variant)
    resolver = Resolver(http)
    failures = []
    for key, spec in apps.items():
        entry = entry_from_source(key, spec["source"]) if "source" in spec else pack.by_id(str(spec["pack_id"]))
        if entry is None:
            failures.append(f"{key}: not in pack {pack.tag} ({variant})")
            continue
        try:
            resolution = resolver.resolve(entry, ("arm64-v8a", "armeabi-v7a"))
        except Exception as exc:
            failures.append(f"{key}: {exc}")
            continue
        if not resolution.url.startswith("https://") or not resolution.file_name.lower().endswith(".apk"):
            failures.append(f"{key}: odd result {resolution}")
    assert failures == []
```

- [x] **Step 3: Run it**

Run: `uv run pytest tests/test_live.py -v`
Expected: 2 skipped.

Run: `REAP_LIVE=1 uv run pytest tests/test_live.py -v` (needs network; set `GITHUB_TOKEN` if the
anonymous limit is low)
Expected: 2 passed. A failure names the app and the reason. Each one is either a resolver bug (fix it
against Obtainium's source) or a pack change (record it in `docs/topics/pack.md`).

- [x] **Step 4: Commit (only with authorization)**

```bash
git add tests/conftest.py tests/test_live.py pyproject.toml
git commit -m "test: opt-in live resolution of every catalog app"
```

# RetroArch Cores Implementation Plan

**Status:** done 2026-10-13, on branch `impl-03-retroarch-cores` (14 commits, `54d8db6..746e617`, the last 3 a follow-up the user asked for: a broken APK cache fails the app, not the run; `plan` warns that installing cores closes RetroArch; the core cache keeps only the latest build). Merged to `main` at `746e617`, a fast-forward from `54d8db6`. Step 5 passed on the Nova: both cores installed, then a second `plan` listed nothing; fbneo's 72 MB copy took 1.74 s of the 4 s ceiling. The code departs from this plan in the rulings in `tasks/2026-10-13-impl-03-run.md`. Notable: an index line counts only with an 8-hex CRC; everything zipfile raises is a `CoreError`; a broken core cache fails the core, not the run; a lost device stops the cores loop and marks the rest not attempted; an empty `firstInstallTime` still settles the record; `plan` gives reasons for a held-back update, a reinstall with core updates off, and a RetroArch reinstall; core records go through `DeviceState.record_core`.

> **How to run this plan:** with superpowers:subagent-driven-development, one fresh Opus subagent per task, on branch `impl-03-retroarch-cores` created from `impl-02-pack-and-install` (or from `main`, if that branch has been merged) in a worktree (superpowers:using-git-worktrees). The user's choice, 2026-10-12: "impl-02, impl-03, impl-04 should be changed to be executed by sub agents and in branches". Steps use checkbox (`- [ ]`) syntax for tracking.
>
> Until `plans/` is committed, give the skill this plan's path in the main checkout. If the worktree's directory isn't git-ignored, adding it to `.gitignore` is a commit on `main`, which needs the user's word. Before the worktree is removed, copy every file in its `tasks/` and `plans/` to the main checkout, then ask the user before removing it.
>
> **Task 5 Step 5 is a device step,** so no subagent runs it. Task 5's subagent does Steps 1–4 and 6. After Task 5's review, the main session runs Step 5 with the user: say what to look for, wait for their "ready", run only that step, then ask what they saw. A fix it needs is one more commit on the branch.

**Goal:** Install the RetroArch cores that the enabled systems need. Download each from the libretro buildbot, check it against the buildbot's CRC, and hand it to RetroArch's exported `CoreSideloadActivity`. Record what was installed so later runs only install what changed.

**Architecture:**
- **Index:** the buildbot index is fetched fresh once per run and ABI. Each core's build is chosen by the device's GLES version.
- **Plan:** the core plan compares the index CRC with a per-device record, which is dropped when RetroArch's `firstInstallTime` changes.
- **Apply:** the cores step runs after the apps and grants steps (`docs/architecture.md#steps`). It launches RetroArch once, then sideloads each core from `/data/local/tmp/reap/` and reads success from logcat.

**Tech Stack:** Python ≥3.11 standard library (`zipfile`, `zlib`), pytest.

**Spec:** `docs/spec.md` feature 7 (and 9 for core updates). The mechanism is in `docs/topics/retroarch.md`, and the ordering in `docs/topics/install.md#order-of-an-apply`. Code layout and the step contract are in `docs/architecture.md`.

**Prerequisite:** impl-02 is complete. This plan adds one step: it registers `CoresStep` in `pipeline.default_steps` and adds `--reinstall-cores` to the `apply` parser. Nothing else in the pipeline changes.

## Global Constraints

- **Source:** cores come only from `https://buildbot.libretro.com/nightly/android/latest/<abi>/` (`docs/topics/retroarch.md#source`).
- **Index:** `.index-extended` is fetched fresh every run and never written to disk.
- **CRC:** the CRC32 is computed over the **extracted `.so`**, compared as 8 lowercase hex digits.
- **Staging:** files are staged only in `/data/local/tmp/reap/`, and reap deletes only the files it staged there. The staged name must stay `<build>_libretro_android.so`, because the activity keeps the file name.
- **Success:** the only success signal is `Running RetroArch with core` under logcat tag `sideload`, on a line that ends with this core's staged file name. reap reads logcat from a timestamp and never clears it. The timestamp is the start of the current second, so the read can include the previous core's success line, which names another file and must not count.
- **Force-stop:** RetroArch is force-stopped after each sideload. A normal exit would rewrite its config (`docs/topics/retroarch.md#note-for-the-settings-revisions`).
- **Layers:** `reap.cores` is at layer 5 of `docs/architecture.md#layers`, so it imports only units at layers 0–4. In particular it never imports `reap.obtainium`, which shares its layer. `tests/test_architecture.py` (impl-01 Task 12) checks it.
- **Git:** work on branch `impl-03-retroarch-cores`, not `main`. Each implementer subagent (Opus) commits its own work on that branch without asking. The user's words: "sub agents should commit on their own in this repo and don't prompt me". Quote them in each implementer's brief. Merging into `main` needs the user's word, and "merge" means the merge only: not a push, and not removing the branch or the worktree. Pushing or opening a PR also needs the user's word.

## Review Focus

1. **A device with GLES below 3.** `mupen64plus_next` must fall back to `_gles2`. Test in Task 1, `test_gles2_device_falls_back`.
2. **A downloaded zip whose `.so` doesn't match the index CRC.** It must be refused and not cached. Test in Task 2, `test_crc_mismatch_is_refused_and_not_cached`.
3. **RetroArch reinstalled, so its cores are gone, while the record still lists them.** A changed `firstInstallTime` must drop the record. Test in Task 3, `test_reinstalled_retroarch_drops_the_record`.
4. **A sideload that logs nothing,** because the folder is missing or the file is unreadable. It must report that, and still force-stop and delete the staged file. Test in Task 4, `test_silent_sideload_is_reported_and_cleaned_up`.
5. **RetroArch blocked** (for example, a signer mismatch). No core work happens, and the plan says why. Test in Task 5, `test_blocked_retroarch_means_no_cores`.
6. **The previous core's success line, logged in the same second.** It must not count for the next core. Test in Task 4, `test_the_previous_cores_success_line_does_not_count`.

---

### Task 1: The buildbot index and build choice

**Files:**
- Modify: `src/reap/errors.py` (add `CoreError`)
- Create: `src/reap/cores/__init__.py` (empty)
- Create: `src/reap/cores/index.py`
- Create: `tests/test_core_index.py`

**Interfaces:**
- Produces:
  - `reap.errors.CoreError(ReapError)`
  - constants: `reap.cores.index.BUILDBOT`, `SUFFIX = "_libretro_android.so"`
  - `parse_index(text) -> dict[str, str]`, mapping a zip file name to its CRC
  - `core_url(abi, build_id) -> str`
  - `IndexCache(http)`, with `.crcs(abi) -> dict[str, str]`. It raises `CoreError` "could not read the core index for <abi>" when the fetch fails or the index parses to no entries, so an unreadable index never shows as "no Android build" for every core.
  - `choose_build(builds, crcs, gles_major) -> tuple[str, str] | None`, returning `(build_id, crc)`

- [x] **Step 1: Write the failing tests**

`tests/test_core_index.py`:

```python
import pytest

from reap.cores.index import BUILDBOT, IndexCache, choose_build, core_url, parse_index
from reap.errors import CoreError
from reap.net import Http
from tests.fakenet import FakeWeb

INDEX = (
    "2026-10-11 d6b5c36e snes9x_libretro_android.so.zip\n"
    "2026-10-12 052910A4 mupen64plus_next_gles3_libretro_android.so.zip\n"
    "2026-10-12 c81556ca mupen64plus_next_gles2_libretro_android.so.zip\n"
    "\n"
)
N64 = [{"id": "mupen64plus_next_gles3", "min_gles": 3}, {"id": "mupen64plus_next_gles2"}]


def test_parse_index_lowercases_crcs():
    crcs = parse_index(INDEX)
    assert crcs["snes9x_libretro_android.so.zip"] == "d6b5c36e"
    assert crcs["mupen64plus_next_gles3_libretro_android.so.zip"] == "052910a4"
    assert len(crcs) == 3


def test_core_url():
    assert core_url("arm64-v8a", "snes9x") == f"{BUILDBOT}/arm64-v8a/snes9x_libretro_android.so.zip"


def test_gles3_device_takes_the_gles3_build():
    assert choose_build(N64, parse_index(INDEX), 3) == ("mupen64plus_next_gles3", "052910a4")


def test_gles2_device_falls_back():
    assert choose_build(N64, parse_index(INDEX), 2) == ("mupen64plus_next_gles2", "c81556ca")


def test_a_build_missing_from_the_index_is_skipped():
    assert choose_build([{"id": "nope"}, {"id": "snes9x"}], parse_index(INDEX), 3) == ("snes9x", "d6b5c36e")
    assert choose_build([{"id": "nope"}], parse_index(INDEX), 3) is None


def test_index_is_fetched_once_per_abi_per_run():
    web = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": INDEX})
    cache = IndexCache(Http(transport=web))
    cache.crcs("arm64-v8a")
    cache.crcs("arm64-v8a")
    assert len(web.requests) == 1


def test_an_index_with_no_entries_is_unreadable_not_a_missing_build():
    web = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": "<html><body>Bad gateway</body></html>\n"})
    with pytest.raises(CoreError, match="could not read the core index for arm64-v8a"):
        IndexCache(Http(transport=web)).crcs("arm64-v8a")
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_core_index.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.cores'`.

- [x] **Step 3: Write the implementation**

Append to `src/reap/errors.py`:

```python
class CoreError(ReapError):
    """A RetroArch core could not be downloaded, checked or sideloaded."""
```

`src/reap/cores/__init__.py`: an empty file.

`src/reap/cores/index.py`:

```python
"""The buildbot's Android core index and build choice (docs/topics/retroarch.md#index-and-crc, #build-choice)."""

from __future__ import annotations

from reap.errors import CoreError, NetError
from reap.net import Http

BUILDBOT = "https://buildbot.libretro.com/nightly/android/latest"
SUFFIX = "_libretro_android.so"


def parse_index(text: str) -> dict[str, str]:
    crcs = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 3:
            _date, crc, name = parts
            crcs[name] = crc.lower()
    return crcs


def core_url(abi: str, build_id: str) -> str:
    return f"{BUILDBOT}/{abi}/{build_id}{SUFFIX}.zip"


class IndexCache:
    """One fresh fetch per ABI per run. Never on disk: a stale index would answer wrongly."""

    def __init__(self, http: Http):
        self._http = http
        self._by_abi: dict[str, dict[str, str]] = {}

    def crcs(self, abi: str) -> dict[str, str]:
        if abi not in self._by_abi:
            try:
                crcs = parse_index(self._http.get(f"{BUILDBOT}/{abi}/.index-extended").text())
            except NetError as exc:
                raise CoreError(f"could not read the core index for {abi}: {exc}") from exc
            if not crcs:  # an error page served as a 200, say: no core is missing, the index is unreadable
                raise CoreError(f"could not read the core index for {abi}: it lists no cores")
            self._by_abi[abi] = crcs
        return self._by_abi[abi]


def choose_build(builds: list[dict], crcs: dict[str, str], gles_major: int) -> tuple[str, str] | None:
    for build in builds:
        if build.get("min_gles", 0) > gles_major:
            continue
        crc = crcs.get(f"{build['id']}{SUFFIX}.zip")
        if crc:
            return build["id"], crc
    return None
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_core_index.py -v`
Expected: 7 passed.

- [x] **Step 5: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/errors.py src/reap/cores tests/test_core_index.py
git commit -m "feat: buildbot core index and build choice"
```

---

### Task 2: Downloading and checking a core

**Files:**
- Create: `src/reap/cores/fetch.py`
- Create: `tests/test_core_fetch.py`

**Interfaces:**
- Consumes:
  - `Http.download` (impl-02). It sends browser headers, and raises `NetError` on HTTP ≥ 400 or when the connection or the read fails;
  - the download pattern of `ApkCache.fetch` (`src/reap/install/cache.py:48-63`): download to a `.part`, check its size against Content-Length, and remove the `.part` in a `finally`;
  - `core_url` and `SUFFIX` (Task 1); `CoreError`.
- Produces: `reap.cores.fetch.fetch_core(http, cache_dir, abi, build_id, crc) -> Path`, returning `cache_dir/<build>-<crc>.so`. Every failure is a `ReapError` (`NetError` or `CoreError`), never a raw exception, and leaves no partial file behind.

- [x] **Step 1: Write the failing tests**

`tests/test_core_fetch.py`:

```python
import zlib

import pytest

from reap.cores.fetch import fetch_core
from reap.cores.index import core_url
from reap.errors import CoreError, ReapError
from reap.net import Http
from tests.apkbuild import make_zip
from tests.fakenet import FakeWeb, Page

SO = b"\x7fELF fake core"
CRC = f"{zlib.crc32(SO) & 0xFFFFFFFF:08x}"


def web(files):
    return FakeWeb({core_url("arm64-v8a", "snes9x"): Page(make_zip(files))})


def test_extracts_checks_and_caches(tmp_path):
    w = web({"snes9x_libretro_android.so": SO})
    path = fetch_core(Http(transport=w), tmp_path, "arm64-v8a", "snes9x", CRC)
    assert path == tmp_path / f"snes9x-{CRC}.so"
    assert path.read_bytes() == SO
    fetch_core(Http(transport=w), tmp_path, "arm64-v8a", "snes9x", CRC)
    assert len(w.requests) == 1
    assert not list(tmp_path.glob("*.part"))


def test_crc_mismatch_is_refused_and_not_cached(tmp_path):
    with pytest.raises(CoreError, match="does not match"):
        fetch_core(Http(transport=web({"snes9x_libretro_android.so": SO})), tmp_path, "arm64-v8a", "snes9x", "00000000")
    assert list(tmp_path.iterdir()) == []


def test_zip_must_hold_exactly_one_so(tmp_path):
    with pytest.raises(CoreError, match="expected one .so"):
        fetch_core(Http(transport=web({"a.so": SO, "b.so": SO})), tmp_path, "arm64-v8a", "snes9x", CRC)


@pytest.mark.parametrize(
    "page",
    [
        Page(b"Not Found", status=404),
        Page(make_zip({"snes9x_libretro_android.so": SO}), headers={"Content-Length": "100000"}),
        Page(b"<html>busy</html>"),
    ],
    ids=["http-error", "short-body", "not-a-zip"],
)
def test_a_failed_download_is_a_reap_error_and_leaves_no_file(tmp_path, page):
    with pytest.raises(ReapError):
        fetch_core(Http(transport=FakeWeb({core_url("arm64-v8a", "snes9x"): page})), tmp_path, "arm64-v8a", "snes9x", CRC)
    assert list(tmp_path.iterdir()) == []
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_core_fetch.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.cores.fetch'`.

- [x] **Step 3: Write the implementation**

`src/reap/cores/fetch.py`:

```python
"""Download, extract and CRC-check one core (docs/topics/retroarch.md#index-and-crc)."""

from __future__ import annotations

import os
import zipfile
import zlib
from pathlib import Path

from reap.cores.index import core_url
from reap.errors import CoreError, NetError
from reap.net import Http


def fetch_core(http: Http, cache_dir: Path, abi: str, build_id: str, crc: str) -> Path:
    """Every failure is a ReapError and leaves no file behind, so the step can report it as this core's."""
    cache_dir = Path(cache_dir)
    dest = cache_dir / f"{build_id}-{crc}.so"
    if dest.exists():
        return dest
    url = core_url(abi, build_id)
    archive = cache_dir / f"{build_id}.zip.part"
    tmp = dest.with_suffix(".so.tmp")
    try:
        response = http.download(url, archive)
        # As ApkCache.fetch: urllib reports a body cut short as a 200, so check it against Content-Length.
        expected, size = response.headers.get("content-length", ""), archive.stat().st_size
        if expected.isdigit() and size != int(expected):
            raise NetError(f"{url}: download stopped after {size} of {expected} bytes")
        try:
            with zipfile.ZipFile(archive) as bundle:
                names = [n for n in bundle.namelist() if n.endswith(".so")]
                if len(names) != 1:
                    raise CoreError(f"{build_id}: expected one .so in the zip, found {len(names)}")
                payload = bundle.read(names[0])
        except (zipfile.BadZipFile, OSError, zlib.error, EOFError) as exc:  # the last two: a corrupt deflate stream
            raise CoreError(f"{build_id}: the download could not be unpacked ({exc})") from exc
        actual = f"{zlib.crc32(payload) & 0xFFFFFFFF:08x}"
        if actual != crc:
            raise CoreError(f"{build_id}: CRC {actual} does not match the index's {crc}")
        tmp.write_bytes(payload)
        os.replace(tmp, dest)
    except OSError as exc:  # the cache folder can't be written: this core fails, not the run
        raise CoreError(f"{build_id}: {exc}") from exc
    finally:
        archive.unlink(missing_ok=True)  # whatever is left is partial or not wanted
        tmp.unlink(missing_ok=True)
    return dest
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_core_fetch.py -v`
Expected: 6 passed.

- [x] **Step 5: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/cores/fetch.py tests/test_core_fetch.py
git commit -m "feat: download and CRC-check cores"
```

---

### Task 3: Which cores to install

**Files:**
- Create: `src/reap/cores/plan.py`
- Create: `tests/test_core_plan.py`

**Interfaces:**
- Consumes: `choose_build` (Task 1); the resolved config values.
- Produces:
  - `reap.cores.plan.CorePlan(core: str, build: str | None, crc: str | None, action: str, reason: str = "")`, where `action` is one of `"install"`, `"update"`, `"unchanged"`, `"update available"`, `"failed"`
  - `CORE_CHANGES = ("install", "update")`
  - `wanted_cores(values) -> list[str]`, sorted
  - `plan_cores(values, crcs, gles_major, record, reinstall) -> list[CorePlan]`
  - `effective_record(state_data, first_install_time) -> dict`

- [x] **Step 1: Write the failing tests**

`tests/test_core_plan.py`:

```python
from reap.cores.plan import effective_record, plan_cores, wanted_cores

CRCS = {"snes9x_libretro_android.so.zip": "aaaa0001", "gambatte_libretro_android.so.zip": "bbbb0002"}


def values(updates_cores=True):
    return {
        "systems": {
            "nintendo_snes": {"enabled": True, "emulator": "retroarch", "core": "snes9x"},
            "nintendo_game_boy": {"enabled": True, "emulator": "retroarch", "core": "gambatte"},
            "nintendo_game_boy_color": {"enabled": True, "emulator": "retroarch", "core": "gambatte"},
            "sega_saturn": {"enabled": False, "emulator": "retroarch", "core": "yabasanshiro"},
            "sony_playstation_portable": {"enabled": True, "emulator": "ppsspp"},
        },
        "cores": {"snes9x": {"builds": [{"id": "snes9x"}]}, "gambatte": {"builds": [{"id": "gambatte"}]},
                  "yabasanshiro": {"builds": [{"id": "yabasanshiro"}]}},
        "updates": {"apps": True, "cores": updates_cores},
    }


def actions(plans):
    return {p.core: p.action for p in plans}


def test_only_enabled_retroarch_systems_count_and_each_core_once():
    assert wanted_cores(values()) == ["gambatte", "snes9x"]


def test_unrecorded_cores_install_and_matching_crc_is_unchanged():
    record = {"snes9x": {"build": "snes9x", "crc": "aaaa0001"}}
    assert actions(plan_cores(values(), CRCS, 3, record, False)) == {"gambatte": "install", "snes9x": "unchanged"}


def test_changed_crc_updates_unless_updates_are_off():
    record = {"snes9x": {"build": "snes9x", "crc": "old00000"}, "gambatte": {"build": "gambatte", "crc": "bbbb0002"}}
    assert actions(plan_cores(values(), CRCS, 3, record, False))["snes9x"] == "update"
    assert actions(plan_cores(values(updates_cores=False), CRCS, 3, record, False))["snes9x"] == "update available"


def test_reinstall_flag_installs_everything():
    record = {"snes9x": {"build": "snes9x", "crc": "aaaa0001"}, "gambatte": {"build": "gambatte", "crc": "bbbb0002"}}
    assert set(actions(plan_cores(values(), CRCS, 3, record, True)).values()) == {"install"}


def test_core_missing_from_the_index_fails_with_a_reason():
    plans = plan_cores(values(), {"snes9x_libretro_android.so.zip": "aaaa0001"}, 3, {}, False)
    failed = [p for p in plans if p.action == "failed"]
    assert [p.core for p in failed] == ["gambatte"]
    assert "no Android build" in failed[0].reason


def test_reinstalled_retroarch_drops_the_record():
    state = {"retroarch": {"first_install_time": "2026-10-01 10:00:00"}, "cores": {"snes9x": {"crc": "x"}}}
    assert effective_record(state, "2026-10-01 10:00:00") == {"snes9x": {"crc": "x"}}
    assert effective_record(state, "2026-10-12 09:00:00") == {}
    assert effective_record(state, None) == {}
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_core_plan.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.cores.plan'`.

- [x] **Step 3: Write the implementation**

`src/reap/cores/plan.py`:

```python
"""Which cores to install or update (docs/topics/retroarch.md#the-record)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.cores.index import choose_build

CORE_CHANGES = ("install", "update")


@dataclass(frozen=True)
class CorePlan:
    core: str
    build: str | None
    crc: str | None
    action: str
    reason: str = ""


def wanted_cores(values: dict) -> list[str]:
    return sorted({
        spec["core"]
        for spec in values["systems"].values()
        if spec.get("enabled") and spec.get("emulator") == "retroarch"
    })


def effective_record(state_data: dict, first_install_time: str | None) -> dict:
    """The core record, unless RetroArch is missing or was reinstalled (its cores went with its data)."""
    if not first_install_time:
        return {}
    if (state_data.get("retroarch") or {}).get("first_install_time") != first_install_time:
        return {}
    return state_data.get("cores") or {}


def plan_cores(values: dict, crcs: dict[str, str], gles_major: int, record: dict, reinstall: bool) -> list[CorePlan]:
    plans = []
    for core in wanted_cores(values):
        chosen = choose_build(values["cores"][core]["builds"], crcs, gles_major)
        if chosen is None:
            plans.append(CorePlan(core, None, None, "failed", f"no Android build for GLES {gles_major} on the buildbot"))
            continue
        build, crc = chosen
        known = record.get(core)
        if reinstall or known is None:
            action = "install"
        elif known.get("crc") == crc and known.get("build") == build:
            action = "unchanged"
        elif values["updates"]["cores"]:
            action = "update"
        else:
            action = "update available"
        plans.append(CorePlan(core, build, crc, action))
    return plans
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_core_plan.py -v`
Expected: 6 passed.

- [x] **Step 5: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/cores/plan.py tests/test_core_plan.py
git commit -m "feat: core plan against the per-device record"
```

---

### Task 4: The sideload procedure on the device

**Files:**
- Create: `src/reap/cores/sideload.py`
- Create: `tests/fakeretroarch.py`
- Create: `tests/test_sideload.py`

**Interfaces:**
- Consumes: `DeviceLike` (impl-01); `SUFFIX` (Task 1); `tests.fakes.InstallingDevice` (impl-02).
- Produces:
  - `reap.cores.sideload.first_launch(device, package) -> None`
  - `reap.cores.sideload.sideload(device, package, local: Path, build_id) -> tuple[bool, str]`. A failed push and a refused `am start` (an `Error` line, or a non-zero exit, which `AdbDevice.shell` raises as `DeviceError`) each fail the core with their own message.
  - constants: `STAGING = "/data/local/tmp/reap"`, `ACTIVITY`, `SUCCESS`, `POLLS = 16` (every 0.25 s, so a fixed 4 s ceiling)
  - `reap.cores.sideload.sleep`, the module-level sleep that tests replace
  - `tests.fakeretroarch.retroarch_device(installed=True, sideload_works=True, first_install_time="2026-10-12 11:00:00") -> InstallingDevice`, a device that behaves like RetroArch for these commands. Its clock never moves, so every logcat read returns every sideload line so far, as a real read from the start of the same second can. `dev.sideload_works` can be changed between sideloads.

- [x] **Step 1: Write the fake RetroArch device and the failing tests**

`tests/fakeretroarch.py`:

```python
"""A FakeDevice that answers RetroArch's sideload commands the way docs/topics/retroarch.md describes."""

from __future__ import annotations

from tests.fakes import InstallingDevice, device_props

PACKAGE = "com.retroarch.aarch64"


def retroarch_device(installed: bool = True, sideload_works: bool = True, first_install_time: str = "2026-10-12 11:00:00"):
    dev = InstallingDevice(props=device_props(), packages={PACKAGE: 1597175272} if installed else {})
    dev.sideload_works = sideload_works
    dev.log = []  # the `sideload` tag's lines; the clock never moves, so every read returns all of them
    dev.granted = set()

    def dumpsys(command):
        if PACKAGE not in dev.packages:
            return f"Unable to find package: {PACKAGE}\n"
        granted = "".join(f"      {name}: granted=true, flags=[ ]\n" for name in sorted(dev.granted))
        return f"    versionName=1.22.2\n    primaryCpuAbi=arm64-v8a\n    firstInstallTime={first_install_time}\n{granted}"

    def grant(command):
        dev.granted.add(command.split()[-1])
        return ""

    def start(command):
        if dev.sideload_works:
            staged = command.split("--es LIBRETRO ")[1].strip()
            name = staged.rsplit("/", 1)[1]
            dev.log += [f"10-12 17:00:00.100 D sideload: Copying {staged} to /data/user/0/{PACKAGE}/cores/{name}",
                        f"10-12 17:00:00.200 D sideload: Running RetroArch with core /data/user/0/{PACKAGE}/cores/{name}"]
        return "Starting: Intent { cmp=... }\n"

    def logcat(command):
        return "".join(line + "\n" for line in dev.log)

    dev.on(f"dumpsys package {PACKAGE}", dumpsys)
    dev.on("pm grant", grant)
    dev.on("am start -n", start)
    dev.on("logcat -d -T", logcat)
    for prefix in ("monkey -p", "am force-stop", "mkdir -p", "rm -f"):
        dev.on(prefix, lambda command: "")
    dev.on("date", lambda command: "10-12 17:00:00.000\n")
    return dev
```

`tests/test_sideload.py`:

```python
import pytest

from reap.cores import sideload as sideload_module
from reap.cores.sideload import ACTIVITY, STAGING, first_launch, sideload
from reap.errors import DeviceError
from tests.fakeretroarch import PACKAGE, retroarch_device


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(sideload_module, "sleep", lambda seconds: None)


def core_file(tmp_path):
    path = tmp_path / "snes9x-abc.so"
    path.write_bytes(b"\x7fELF core")
    return path


def test_first_launch_opens_then_force_stops():
    dev = retroarch_device()
    first_launch(dev, PACKAGE)
    assert dev.commands == [f"monkey -p {PACKAGE} -c android.intent.category.LAUNCHER 1", f"am force-stop {PACKAGE}"]


def test_successful_sideload(tmp_path):
    dev = retroarch_device()
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    staged = f"{STAGING}/snes9x_libretro_android.so"
    assert (ok, message) == (True, "installed")
    assert dev.pushed[staged] == b"\x7fELF core"
    assert f"am start -n {PACKAGE}/{ACTIVITY} --es LIBRETRO {staged}" in dev.commands
    assert "logcat -d -T '10-12 17:00:00.000' -s sideload:D" in dev.commands
    assert dev.commands[-2:] == [f"am force-stop {PACKAGE}", f"rm -f {staged}"]


def test_silent_sideload_is_reported_and_cleaned_up(tmp_path):
    dev = retroarch_device(sideload_works=False)
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    assert ok is False
    assert "logged nothing" in message
    assert dev.commands[-2:] == [f"am force-stop {PACKAGE}", f"rm -f {STAGING}/snes9x_libretro_android.so"]


def test_logcat_is_never_cleared(tmp_path):
    dev = retroarch_device()
    sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    assert not any(c.startswith("logcat -c") for c in dev.commands)


def test_the_previous_cores_success_line_does_not_count(tmp_path):
    dev = retroarch_device()
    assert sideload(dev, PACKAGE, core_file(tmp_path), "snes9x") == (True, "installed")
    dev.sideload_works = False  # the next core logs nothing, and the read still holds snes9x's lines
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "gambatte")
    assert ok is False
    assert "logged nothing" in message


def test_a_failed_push_fails_the_core_with_its_own_message(tmp_path):
    dev = retroarch_device()

    def no_space(local, remote):
        raise DeviceError(f"FAKE1: push {local} -> {remote} failed: No space left on device")

    dev.push = no_space
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    assert ok is False
    assert message.startswith("could not stage the core") and "No space left" in message
    assert not any(c.startswith("am start") for c in dev.commands)
    assert dev.commands[-1] == f"rm -f {STAGING}/snes9x_libretro_android.so"


@pytest.mark.parametrize("refusal", ["error-line", "non-zero-exit"])
def test_a_refused_start_fails_the_core_with_its_own_message(tmp_path, refusal):
    dev = retroarch_device()

    def refuse(command):
        if refusal == "non-zero-exit":
            raise DeviceError(f"FAKE1: `{command}` failed: exit 255")  # what AdbDevice.shell raises
        return f"Starting: Intent {{ cmp={PACKAGE}/{ACTIVITY} }}\nError: Activity class {{...}} does not exist.\n"

    dev.on(f"am start -n {PACKAGE}/{ACTIVITY}", refuse)  # longer than the fake's own prefix, so it answers first
    ok, message = sideload(dev, PACKAGE, core_file(tmp_path), "snes9x")
    assert ok is False
    assert "refused to start" in message
    assert not any(c.startswith("logcat") for c in dev.commands)
    assert dev.commands[-2:] == [f"am force-stop {PACKAGE}", f"rm -f {STAGING}/snes9x_libretro_android.so"]
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_sideload.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.cores.sideload'`.

- [x] **Step 3: Write the implementation**

`src/reap/cores/sideload.py`:

```python
"""RetroArch's CoreSideloadActivity over adb (docs/topics/retroarch.md#procedure, #what-coresideloadactivity-does)."""

from __future__ import annotations

import time
from pathlib import Path

from reap.cores.index import SUFFIX
from reap.device.adb import DeviceLike
from reap.errors import DeviceError

ACTIVITY = "com.retroarch.browser.debug.CoreSideloadActivity"
STAGING = "/data/local/tmp/reap"
SUCCESS = "Running RetroArch with core"
POLLS = 16  # every 0.25 s: a fixed 4 s ceiling, which worked in earlier work; a 6 MB core copied in about 100 ms
sleep = time.sleep


def first_launch(device: DeviceLike, package: str) -> None:
    """One launch so RetroArch's private cores folder exists; the sideload refuses without it."""
    device.shell(f"monkey -p {package} -c android.intent.category.LAUNCHER 1")
    sleep(3)
    device.shell(f"am force-stop {package}")


def _installed(log: str, name: str) -> bool:
    """The success line ends with the installed file, which keeps the staged name. The log is read from the
    start of a second, so it can hold the previous core's success line; that one names another file."""
    return any(SUCCESS in line and line.rstrip().endswith(f"/{name}") for line in log.splitlines())


def sideload(device: DeviceLike, package: str, local: Path, build_id: str) -> tuple[bool, str]:
    name = f"{build_id}{SUFFIX}"
    remote = f"{STAGING}/{name}"
    device.shell(f"mkdir -p {STAGING}")
    try:
        try:
            device.push(Path(local), remote)
        except DeviceError as exc:
            return False, f"could not stage the core on the device: {exc}"
        since = device.shell("date +'%m-%d %H:%M:%S.000'").strip()
        try:
            started = device.shell(f"am start -n {package}/{ACTIVITY} --es LIBRETRO {remote}")
        except DeviceError as exc:  # a non-zero exit
            return False, f"the sideload activity refused to start: {exc}"
        errors = [line.strip() for line in started.splitlines() if line.startswith("Error")]
        if errors:
            return False, f"the sideload activity refused to start: {'; '.join(errors)}"
        log = ""
        for _ in range(POLLS):
            sleep(0.25)
            log = device.shell(f"logcat -d -T '{since}' -s sideload:D")
            if _installed(log, name):
                return True, "installed"
    finally:
        device.shell(f"am force-stop {package}")
        device.shell(f"rm -f {remote}")
    if f"Copying {remote} " in log:
        return False, "the copy started but never finished; see `adb logcat -s sideload`"
    return False, (
        "the sideload logged nothing: RetroArch could not read the staged file, "
        "or its cores folder does not exist yet (open RetroArch once and run again)"
    )
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_sideload.py -v`
Expected: 8 passed.

- [x] **Step 5: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/cores/sideload.py tests/fakeretroarch.py tests/test_sideload.py
git commit -m "feat: sideload cores through RetroArch's activity"
```

---

### Task 5: The cores step

**Files:**
- Create: `src/reap/cores/step.py`
- Modify: `src/reap/pipeline.py` (add the cores step to `default_steps`)
- Modify: `src/reap/commands/plan_apply.py` (`--reinstall-cores` on `apply`)
- Create: `tests/test_cores_commands.py`

**Interfaces:**
- Consumes:
  - Tasks 1–4;
  - impl-02's step contract (`reap.run`: `DeviceRun`, `StepPlan`, `Outcome`) and `reap.state.now`;
  - the apps step's plan, `earlier["apps"].data`, an `AppsPlan` (impl-02, `reap.install.step`). The step asks it for RetroArch with `get("retroarch")`. When that is None, it asks `failure("retroarch")`, so a RetroArch that failed is reported as "RetroArch failed: <text>", not as "not in the plan";
  - `run.installed`, which the pipeline re-reads before this step's apply, so it shows whether RetroArch's install worked;
  - impl-01's `package_info`.
- Produces:
  - `reap.cores.step.CoresStep(http, reinstall=False)`. Its `StepPlan.data` is `CoreWork(package, abi, cores)`, or `None` when no enabled system uses RetroArch.
  - the `default_steps` order becomes apps, grants, cores;
  - `reap apply --reinstall-cores`.

- [x] **Step 1: Write the failing tests**

`tests/test_cores_commands.py`:

```python
import io
import json
import zlib

import pytest

from reap import cli
from reap.cores import sideload as sideload_module
from reap.cores.index import BUILDBOT
from reap.state import DeviceState
from reap.pack.fetch import PACK_API
from tests.apkbuild import make_apk, make_zip
from tests.fakenet import FakeWeb, Page
from tests.fakeretroarch import PACKAGE, retroarch_device
from tests.fakes import FakeAdb

SO = b"\x7fELF snes9x core"
CRC = f"{zlib.crc32(SO) & 0xFFFFFFFF:08x}"
CONFIG = "apps:\n  obtainium: {install: false}\nsystems:\n  nintendo_snes: {enabled: true}\n"


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(sideload_module, "sleep", lambda seconds: None)


def web(retroarch_certs=(b"cert-A",)):
    entry = {"id": "487343354", "url": "https://buildbot.example/stable/", "name": "RetroArch (AArch64)",
             "overrideSource": "HTML", "preferredApkIndex": 0,
             "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"RetroArch_aarch64\.apk$"})}
    return FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v7.19.0", "assets": [
            {"name": "obtainium-emulation-pack-v7.19.0.json", "browser_download_url": "https://dl.example/pack.json"}]}),
        "https://dl.example/pack.json": json.dumps({"apps": [entry]}),
        "https://buildbot.example/stable/": '<a href="/stable/1.22.2/android/RetroArch_aarch64.apk">x</a>',
        "https://buildbot.example/stable/1.22.2/android/RetroArch_aarch64.apk":
            Page(make_apk(PACKAGE, 1597175272, "1.22.2", certs=retroarch_certs)),
        f"{BUILDBOT}/arm64-v8a/.index-extended": f"2026-10-12 {CRC} snes9x_libretro_android.so.zip\n",
        f"{BUILDBOT}/arm64-v8a/snes9x_libretro_android.so.zip": Page(make_zip({"snes9x_libretro_android.so": SO})),
    })


def run(tmp_path, args, dev, w):
    (tmp_path / "config.yaml").write_text(CONFIG, encoding="utf-8")
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), *args], adb=FakeAdb([dev]), out=out, http=w, ask=lambda q: True)
    return code, out.getvalue()


def test_apply_installs_retroarch_then_sideloads_the_core(tmp_path):
    dev = retroarch_device(installed=False)
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 0, text
    assert dev.pushed["/data/local/tmp/reap/snes9x_libretro_android.so"] == SO
    state = DeviceState.load(tmp_path / "var" / "devices" / "THOR0001" / "state.json").data
    assert state["cores"]["snes9x"]["crc"] == CRC
    assert state["retroarch"]["first_install_time"] == "2026-10-12 11:00:00"
    assert "core snes9x (snes9x): installed" in text


def test_second_plan_shows_the_core_unchanged(tmp_path):
    dev = retroarch_device(installed=False)
    run(tmp_path, ["apply", "--yes"], dev, web())
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 0, text
    assert "unchanged core" in text


def test_reinstall_cores_sideloads_again(tmp_path):
    dev = retroarch_device(installed=False)
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, _ = run(tmp_path, ["apply", "--yes", "--reinstall-cores"], dev, web())
    assert code == 0
    assert "/data/local/tmp/reap/snes9x_libretro_android.so" in dev.pushed


def test_blocked_retroarch_means_no_cores(tmp_path):
    dev = retroarch_device(installed=True)
    dev.packages[PACKAGE] = 1
    dev.on(f"pm path {PACKAGE}", lambda c: f"package:/data/app/x/{PACKAGE}-1/base.apk\n")
    dev.remote_files[f"/data/app/x/{PACKAGE}-1/base.apk"] = make_apk(PACKAGE, 1, certs=(b"play-store-key",))
    code, text = run(tmp_path, ["plan"], dev, web())
    assert code == 1
    assert "blocked" in text
    assert "cores: RetroArch is blocked, so no core can be installed" in text


def test_failed_retroarch_is_reported_as_failed_not_missing(tmp_path):
    w = web()
    w.pages["https://buildbot.example/stable/1.22.2/android/RetroArch_aarch64.apk"] = Page(b"", status=404)
    code, text = run(tmp_path, ["plan"], retroarch_device(installed=False), w)
    assert code == 1
    assert "cores: RetroArch failed: " in text
    assert "not in the plan" not in text
```

`CONFIG` turns Obtainium off with `apps: obtainium: {install: false}`. impl-02 removed the top-level
`obtainium.install`, and validation refuses it.

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_cores_commands.py -v`
Expected: FAIL. `--reinstall-cores` is unknown, and no core is pushed.

- [x] **Step 3: Write the implementation**

`src/reap/cores/step.py`:

```python
"""The cores step (docs/topics/retroarch.md, docs/architecture.md#steps)."""

from __future__ import annotations

from dataclasses import dataclass

from reap.cores.fetch import fetch_core
from reap.cores.index import IndexCache
from reap.cores.plan import CORE_CHANGES, CorePlan, effective_record, plan_cores, wanted_cores
from reap.cores.sideload import first_launch, sideload
from reap.device.facts import package_info
from reap.errors import ReapError
from reap.install.step import AppsPlan
from reap.net import Http
from reap.run import DeviceRun, Outcome, StepPlan
from reap.state import now


@dataclass(frozen=True)
class CoreWork:
    package: str
    abi: str
    cores: list[CorePlan]


class CoresStep:
    name = "cores"

    def __init__(self, http: Http, reinstall: bool = False):
        self._http = http
        self._index = IndexCache(http)
        self._reinstall = reinstall

    def _problem(self, message: str) -> StepPlan:
        return StepPlan(self.name, failed=True, problems=[message])

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        if not wanted_cores(run.values):
            return StepPlan(self.name)
        apps: AppsPlan = earlier["apps"].data
        retroarch = apps.get("retroarch")
        if retroarch is None:
            failure = apps.failure("retroarch")
            if failure:
                return self._problem(f"cores: RetroArch failed: {failure}")
            return self._problem("cores: RetroArch is not in the plan, so no core can be installed")
        if retroarch.outcome == "blocked":
            return self._problem("cores: RetroArch is blocked, so no core can be installed")
        info = package_info(run.device, retroarch.package)
        if info and info.primary_cpu_abi not in ("", "null"):
            abi = info.primary_cpu_abi
        else:
            abi = next((a for a in run.facts.abis if a in retroarch.apk.abis), run.facts.abis[0])
        record = effective_record(run.state.data, info.first_install_time if info else None)
        try:
            crcs = self._index.crcs(abi)
        except ReapError as exc:  # a CoreError: "could not read the core index for <abi>: ..."
            return self._problem(f"cores: {exc}")
        cores = plan_cores(run.values, crcs, run.facts.gles_major, record, self._reinstall)
        return StepPlan(
            self.name,
            data=CoreWork(retroarch.package, abi, cores),
            lines=[f"  {c.action + ' core':<16} {c.core:<14} {c.build or '-'}" for c in cores],
            changes=any(c.action in CORE_CHANGES for c in cores),
            failed=any(c.action == "failed" for c in cores),
            problems=[f"core {c.core}: {c.reason}" for c in cores if c.action == "failed"],
        )

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        work = plan.data
        todo = [c for c in work.cores if c.action in CORE_CHANGES] if work else []
        if not todo:
            return []
        device = run.device
        if work.package not in run.installed:
            return [Outcome(False, "cores: RetroArch is not installed, so no core was installed")]
        info = package_info(device, work.package)
        if info and (run.state.data["retroarch"] or {}).get("first_install_time") != info.first_install_time:
            run.state.data["cores"] = {}
            run.state.data["retroarch"] = {"first_install_time": info.first_install_time}
            run.state.save()
        first_launch(device, work.package)
        outcomes = []
        for core in todo:
            try:
                local = fetch_core(self._http, run.ctx.workspace.cache / "cores" / work.abi, work.abi, core.build, core.crc)
                ok, message = sideload(device, work.package, local, core.build)
            except ReapError as exc:  # what fetch_core and sideload raise for one core: it fails, the rest go on
                ok, message = False, str(exc)
            if ok:
                run.state.data["cores"][core.core] = {"build": core.build, "crc": core.crc, "installed_at": now()}
                run.state.save()
            outcomes.append(Outcome(ok, f"core {core.core} ({core.build}): {message}"))
        return outcomes
```

Modify `src/reap/pipeline.py`. Import the step and add it to `default_steps`. Nothing else in the
pipeline changes.

```python
from reap.cores.step import CoresStep


def default_steps(ctx, args) -> list[Step]:
    """The pipeline, in docs/topics/install.md#order-of-an-apply order. The order lives here and nowhere else."""
    return [
        AppsStep(ctx.http),
        GrantsStep(),
        CoresStep(ctx.http, reinstall=getattr(args, "reinstall_cores", False)),
    ]
```

Modify `src/reap/commands/plan_apply.py`. Add the flag to the apply parser:

```python
def add_apply_parser(sub) -> None:
    parser = sub.add_parser("apply", help="show the plan, ask, then carry it out")
    add_device_options(parser, allow_all=True)
    parser.add_argument("--yes", action="store_true", help="don't ask before applying")
    parser.add_argument("--reinstall-cores", action="store_true", help="sideload every needed core again")
```

- [x] **Step 4: Run the whole suite**

Run: `uv run pytest -v`
Expected: every test passes, including `tests/test_architecture.py`. impl-02's command tests enable no
RetroArch system, so their cores step plans nothing and fetches no index.

- [x] **Step 5: Try it on a real device (manual)**

On a device of one target model, put `systems: {nintendo_game_boy: {enabled: true}}` in `config.yaml`, then run
`uv run reap apply`.
Expected:
- the output shows `install core gambatte`, then `core gambatte (gambatte): installed`;
- RetroArch's "Load Core" list now shows Gambatte;
- `adb shell ls /data/local/tmp/reap/` is empty afterwards.

Record the result under check 2 in `docs/topics/devices.md` if impl-00 hasn't covered that device.

- [x] **Step 6: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap tests/test_cores_commands.py
git commit -m "feat: the cores step"
```

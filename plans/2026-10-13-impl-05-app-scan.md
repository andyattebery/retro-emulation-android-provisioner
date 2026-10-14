# App Scan Implementation Plan

> **How to run this plan:** use superpowers:subagent-driven-development, with one fresh Opus subagent per
> task, on branch `impl-05-app-scan` created from `main` in a worktree (superpowers:using-git-worktrees).
> That's the run mode of impl-02 to impl-04, and the default the app-configuration plan names. Steps use
> checkbox (`- [ ]`) syntax for tracking.
>
> - **Task 6 needs the network:** it fetches RetroArch's source from GitHub with `git`. A subagent can run
>   it, because it isn't a device step.
> - **Before the worktree is removed,** copy every file in its `tasks/` and `plans/` to the main
>   checkout, then ask the user before removing it.

**Goal:** Build the maintainer command `reap-scan apps`. It reads each app's source at a release with a
deterministic scanner, compares the result with the stored list, and stores it on `accept`. Also build
the loader for the files it writes, and RetroArch's scanner, the first one, and store RetroArch's list.

**Architecture:**
- **`reap.appdata` (layer 1):** reads and writes the two files each app has in `src/reap/data/apps/`.
  - `<app>.keys.json`, the stored list: every setting plus the scan's other facts, generated. It's
    written one setting per line, so a diff shows exactly what changed.
  - `<app>.yaml`, the mapping, edited by people. `accept` changes only its one `reviewed` line.
- **`reap.scan` (layer 3):**
  - a bare, blob-less git cache under `var/sources/`;
  - release rules;
  - one scanner module per app;
  - the comparison and its report;
  - the `reap-scan` command line.

  A scanner is a pure function from file contents to a `Scan`, so its tests run on a made-up tree with
  no git and no network.

**Tech Stack:** Python ≥3.11, PyYAML (already a dependency), the `git` executable (maintainers only),
pytest.

**Spec:**
- `docs/spec.md` feature 13;
- the mechanism: `docs/topics/scanning.md`;
- the settings that use these files later: `docs/topics/settings.md` and `docs/topics/writing.md`;
- layers and seams: `docs/architecture.md` ("Where revision 2 plugs in");
- the decisions behind it: `plans/2026-10-13-app-configuration.md`, feature 2.

**Prerequisite:** `main` with the docs from the user's review of this plan committed (`scanning.md`'s
Locations and `set_by`, the checkout rule in its "Running it", and the rest), so that the branch starts
from docs that describe this plan. The phase 1 commit, `bc4d84f`, doesn't have them. Nothing here
touches the `reap` pipeline: `reap` never imports `reap.scan`.

**Not in this plan:**
- the other apps' scanners, the cores' scanners, and the mappings' routes (phase 3 of the app-configuration
  plan, one app per task, with mapping questions going to the user);
- `reap-scan models` (impl-06).

## Global Constraints

- **Docs first** (project CLAUDE.md): the docs already describe this plan. `scanning.md`, `writing.md`,
  `settings.md`, `configuration.md`, `install.md` and `spec.md` were updated before it. Every task keeps
  `docs/architecture.md` true for the code it adds.
- **Layers** (`docs/architecture.md#layers`, enforced by `tests/test_architecture.py`):
  - `reap.appdata` is layer 1 and imports only layer 0 (`reap.errors`), plus PyYAML;
  - `reap.scan` is layer 3 and imports only layers 0–2;
  - no unit imports `reap.scan`;
  - each new unit joins the layer table in the change that creates it.
- **Determinism:** the same commit always gives byte-identical stored-list text. The settings are sorted
  by key, there's one setting per line, every JSON object has its keys sorted, and lines end in LF on
  every OS (`newline="\n"`).
- **The stored list** is `src/reap/data/apps/<app>.keys.json` and is never edited by hand.
- **The mapping** is `src/reap/data/apps/<app>.yaml`. `accept` rewrites only the single
  `reviewed: {...}` line and keeps every other line, comments included. A `reviewed:` written in block
  style is refused, so that it can't be half-rewritten.
- **Line numbers in `where`** never count as a change between releases. They do count when a scan of the
  reviewed commit is checked against the stored list, which must match exactly.
- **Exit codes of `reap-scan`:** 1 when anything is Broken, a scanner problem is open, a fetch fails, or
  a reviewed scan doesn't reproduce; otherwise 0. A usage error exits 1, like `reap`.
- **No network in tests.** Git tests use a local `file://` repository and are skipped when `git` isn't
  installed. CLI tests use a fake cache.
- **Python:** run the whole suite on both supported versions: `uv run pytest -q` and
  `uv run --isolated --python 3.11 pytest -q`. Without `--isolated`, uv rebuilds `.venv` on 3.11.
- **Git:** work on branch `impl-05-app-scan`, not `main`. Each implementer subagent (Opus) commits its own
  work on that branch without asking. The user's standing words for this repo: "sub agents should commit
  on their own in this repo and don't prompt me". Quote them in each implementer's brief. Merging into
  `main`, pushing, or opening a PR needs the user's word, and "merge" means the merge only.

## Review Focus

1. **A release that removes or moves a file the scanner reads.** It must be a scanner problem, with no
   comparison, and never shown as every setting Gone. Test in Task 5,
   `test_a_missing_file_is_a_scanner_problem_not_everything_gone`.
2. **Tags compared as text.** `v1.10.0` is newer than `v1.9.0`. Test in Task 2,
   `test_highest_tag_compares_numbers_not_text`.
3. **Line numbers that moved between releases.** They're not changes; only file, type, default and
   allowed values count. Test in Task 4, `test_moved_lines_are_not_changes`.
4. **A hand-edited mapping when `accept` records a release.** Comments and every other line survive.
   Test in Task 1, `test_save_reviewed_keeps_comments_and_other_lines`.
5. **A key that a mapping uses, gone in the newest release.** It's Broken, `accept` refuses, and
   nothing is written. Test in Task 5, `test_accept_refuses_while_a_used_key_is_gone`.

---

### Task 1: `reap.appdata`, the stored list and the mapping

**Files:**
- Create: `src/reap/appdata.py`
- Create: `tests/test_appdata.py`
- Modify: `docs/architecture.md` (the layer table, the Modules table, and one sentence in "Where revision
  2 plugs in")

**Interfaces:**
- Produces, all in `reap.appdata`:
  - frozen dataclasses:
    - `FileFact(format: str, roots: tuple[str, ...], where: str, set_by: tuple[dict, ...] = ())`. Each
      `set_by` entry has `"by"` set to `"setting"`, `"preference"`, `"folder_pick"` or `"launcher"`, plus
      its details and a `"where"`. Empty means only the app decides the location
    - `Setting(file: str, type: str, default: str | None, allowed: tuple[str, ...] | None, where: str)`
    - `Scan(files: dict[str, FileFact], settings: dict[str, Setting], facts: dict[str, Any])`
    - `StoredList(app: str, release: str, repository: str, commit: str, scan: Scan)`
    - `Reviewed(release: str, commit: str, version: str)`
    - `Mapping(app: str, reviewed: Reviewed | None, settings: dict[str, dict])`, with
      `.uses() -> set[tuple[str, str]]`: the `(file, key)` of every file route
  - `data_dir() -> Path`: `reap/data` in the installed package, which is `src/reap/data` in a checkout
  - `dump_stored(stored) -> str`, `save_stored(apps_dir, stored)`,
    `load_stored(apps_dir, app) -> StoredList | None`
  - `load_mapping(apps_dir, app) -> Mapping | None`, `save_reviewed(apps_dir, app, reviewed)`
  - every malformed file raises `reap.errors.ConfigError` naming the file

- [ ] **Step 1: Write the failing tests**

`tests/test_appdata.py`:

```python
import json

import pytest

from reap.appdata import (
    FileFact,
    Reviewed,
    Scan,
    Setting,
    StoredList,
    dump_stored,
    load_mapping,
    load_stored,
    save_reviewed,
    save_stored,
)
from reap.errors import ConfigError

LAUNCHER = {"by": "launcher", "extra": "CONFIGFILE", "where": "platform_unix.c:1430"}
SCAN = Scan(
    files={"retroarch.cfg": FileFact("retroarch_cfg", ("app_external",), "UserPreferences.java:69", (LAUNCHER,))},
    settings={
        "video_smooth": Setting("retroarch.cfg", "bool", "false", None, "configuration.c:1896"),
        "aspect_ratio_index": Setting("retroarch.cfg", "int", "22", ("0", "1", "22"), "configuration.c:2400"),
        "input_player1_a_btn": Setting("retroarch.cfg", "button", None, None, "configuration.c:307"),
    },
    facts={"imports": [], "version": {"name": "1.22.2", "where": "AndroidManifest.xml:6"}},
)
COMMIT = "69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576"
STORED = StoredList("retroarch", "v1.22.2", "https://github.com/libretro/RetroArch.git", COMMIT, SCAN)


def test_a_stored_list_round_trips(tmp_path):
    save_stored(tmp_path, STORED)
    assert load_stored(tmp_path, "retroarch") == STORED


def test_the_stored_list_has_one_setting_per_line_in_key_order():
    text = dump_stored(STORED)
    line = '    "video_smooth": {"default": "false", "file": "retroarch.cfg", "type": "bool", "where": "configuration.c:1896"}'
    assert line in text.splitlines()
    positions = [text.index(f'"{key}":') for key in ("aspect_ratio_index", "input_player1_a_btn", "video_smooth")]
    assert positions == sorted(positions)
    assert json.loads(text)["commit"] == COMMIT
    assert dump_stored(STORED) == text


def test_a_missing_stored_list_is_none(tmp_path):
    assert load_stored(tmp_path, "retroarch") is None


def test_an_unreadable_stored_list_is_a_config_error(tmp_path):
    (tmp_path / "retroarch.keys.json").write_text("{", encoding="utf-8")
    with pytest.raises(ConfigError, match="retroarch.keys.json: not a readable stored list"):
        load_stored(tmp_path, "retroarch")


def test_a_stored_list_for_another_app_is_refused(tmp_path):
    save_stored(tmp_path, STORED)
    (tmp_path / "retroarch.keys.json").rename(tmp_path / "dolphin.keys.json")
    with pytest.raises(ConfigError, match="it is retroarch's"):
        load_stored(tmp_path, "dolphin")


def test_uses_lists_file_routes_only(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "reviewed: {release: v1.22.2, commit: abc, version: '1.22.2'}\n"
        "settings:\n"
        "  hotkeys.save_state: {route: file, file: retroarch.cfg, key: input_save_state_btn, encoder: keycode}\n"
        "  folders.roms: {route: by_hand, where: Settings > Directory}\n",
        encoding="utf-8",
    )
    mapping = load_mapping(tmp_path, "retroarch")
    assert mapping.reviewed == Reviewed("v1.22.2", "abc", "1.22.2")
    assert mapping.uses() == {("retroarch.cfg", "input_save_state_btn")}


def test_a_file_route_without_a_key_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg}\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="settings.hotkeys.menu: a file route needs file and key"):
        load_mapping(tmp_path, "retroarch")


def test_save_reviewed_creates_a_mapping(tmp_path):
    save_reviewed(tmp_path, "retroarch", Reviewed("v1.22.2", "abc", "1.22.2"))
    mapping = load_mapping(tmp_path, "retroarch")
    assert mapping.reviewed == Reviewed("v1.22.2", "abc", "1.22.2")
    assert mapping.settings == {}


def test_save_reviewed_keeps_comments_and_other_lines(tmp_path):
    path = tmp_path / "retroarch.yaml"
    path.write_text(
        "# RetroArch's mapping\n"
        'reviewed: {"release": "v1.22.1", "commit": "old", "version": "1.22.1"}\n'
        "settings:\n"
        "  # the hotkey-enable button\n"
        "  hotkeys.modifier: {route: file, file: retroarch.cfg, key: input_enable_hotkey_btn}\n",
        encoding="utf-8",
    )
    save_reviewed(tmp_path, "retroarch", Reviewed("v1.22.2", "new", "1.22.2"))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# RetroArch's mapping"
    assert lines[1] == 'reviewed: {"release": "v1.22.2", "commit": "new", "version": "1.22.2"}'
    assert lines[3] == "  # the hotkey-enable button"
    assert load_mapping(tmp_path, "retroarch").uses() == {("retroarch.cfg", "input_enable_hotkey_btn")}


def test_a_block_style_reviewed_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "reviewed:\n  release: v1\n  commit: c\n  version: '1'\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="on one line"):
        save_reviewed(tmp_path, "retroarch", Reviewed("v2", "d", "2"))
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_appdata.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.appdata'`.

- [ ] **Step 3: Write the implementation**

`src/reap/appdata.py`:

```python
"""reap's stored facts about each app: the stored list and the mapping in reap/data/apps
(docs/topics/scanning.md#the-two-files-for-each-app)."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from reap.errors import ConfigError


@dataclass(frozen=True)
class FileFact:
    """One config file: its format, the roots it can live under in order of preference (the default first),
    where the source says so, and what can change its location (docs/topics/scanning.md#locations). Each
    entry of `set_by` is a dict whose "by" is "setting", "preference", "folder_pick" or "launcher", with the
    details and a "where". An empty `set_by` means only the app decides."""

    format: str
    roots: tuple[str, ...]
    where: str
    set_by: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class Setting:
    """One setting an app has. `file` names one of the scan's files, or `preferences` for private
    preferences."""

    file: str
    type: str
    default: str | None
    allowed: tuple[str, ...] | None
    where: str


@dataclass(frozen=True)
class Scan:
    """What a scanner finds at one commit."""

    files: dict[str, FileFact]
    settings: dict[str, Setting]
    facts: dict[str, Any]


@dataclass(frozen=True)
class StoredList:
    app: str
    release: str
    repository: str
    commit: str
    scan: Scan


@dataclass(frozen=True)
class Reviewed:
    release: str
    commit: str
    version: str


@dataclass(frozen=True)
class Mapping:
    app: str
    reviewed: Reviewed | None
    settings: dict[str, dict[str, Any]]

    def uses(self) -> set[tuple[str, str]]:
        """(file, key) for every shared setting that reaches the app by the file route."""
        return {(route["file"], route["key"]) for route in self.settings.values() if route.get("route") == "file"}


def data_dir() -> Path:
    """reap/data in the installed package: src/reap/data in a development checkout."""
    return Path(str(resources.files("reap") / "data"))


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _setting_json(setting: Setting) -> dict[str, Any]:
    out: dict[str, Any] = {"file": setting.file, "type": setting.type, "where": setting.where}
    if setting.default is not None:
        out["default"] = setting.default
    if setting.allowed is not None:
        out["allowed"] = list(setting.allowed)
    return out


def _entries(items: list[tuple[str, Any]]) -> list[str]:
    return [f"    {_json(name)}: {_json(value)}{',' if i < len(items) - 1 else ''}" for i, (name, value) in enumerate(items)]


def dump_stored(stored: StoredList) -> str:
    """The stored list as text: one setting per line, sorted, so that a diff shows exactly what changed."""
    files = [
        (name, {"format": f.format, "roots": list(f.roots), "set_by": list(f.set_by), "where": f.where})
        for name, f in sorted(stored.scan.files.items())
    ]
    settings = [(key, _setting_json(s)) for key, s in sorted(stored.scan.settings.items())]
    lines = [
        "{",
        f'  "app": {_json(stored.app)},',
        f'  "release": {_json(stored.release)},',
        f'  "repository": {_json(stored.repository)},',
        f'  "commit": {_json(stored.commit)},',
        f'  "facts": {_json(stored.scan.facts)},',
        '  "files": {',
        *_entries(files),
        "  },",
        '  "settings": {',
        *_entries(settings),
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def _write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def save_stored(apps_dir: Path, stored: StoredList) -> None:
    _write_atomic(Path(apps_dir) / f"{stored.app}.keys.json", dump_stored(stored))


def load_stored(apps_dir: Path, app: str) -> StoredList | None:
    path = Path(apps_dir) / f"{app}.keys.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        files = {
            name: FileFact(f["format"], tuple(f["roots"]), f["where"], tuple(f["set_by"])) for name, f in data["files"].items()
        }
        settings = {
            key: Setting(s["file"], s["type"], s.get("default"), tuple(s["allowed"]) if "allowed" in s else None, s["where"])
            for key, s in data["settings"].items()
        }
        stored = StoredList(data["app"], data["release"], data["repository"], data["commit"], Scan(files, settings, data["facts"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ConfigError(f"{path}: not a readable stored list ({exc})") from exc
    if stored.app != app:
        raise ConfigError(f"{path}: it is {stored.app}'s stored list, not {app}'s")
    return stored


def load_mapping(apps_dir: Path, app: str) -> Mapping | None:
    path = Path(apps_dir) / f"{app}.yaml"
    if not path.exists():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ConfigError(f"{path}: not readable YAML ({exc})") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: not a mapping")
    reviewed = None
    if data.get("reviewed") is not None:
        r = data["reviewed"]
        if not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in ("release", "commit", "version")):
            raise ConfigError(f"{path}: reviewed needs release, commit and version, as text")
        reviewed = Reviewed(r["release"], r["commit"], r["version"])
    settings = data.get("settings") or {}
    if not isinstance(settings, dict) or not all(isinstance(route, dict) for route in settings.values()):
        raise ConfigError(f"{path}: settings must map each shared setting to its route")
    for name, route in settings.items():
        if route.get("route") == "file" and not (isinstance(route.get("file"), str) and isinstance(route.get("key"), str)):
            raise ConfigError(f"{path}: settings.{name}: a file route needs file and key")
    return Mapping(app, reviewed, settings)


_REVIEWED = re.compile(r"^reviewed:[ \t]*(\S.*)?$", re.MULTILINE)


def save_reviewed(apps_dir: Path, app: str, reviewed: Reviewed) -> None:
    """Write the `reviewed` line and nothing else: comments and every other line of the mapping stay as they
    are. A new mapping starts with no routes."""
    path = Path(apps_dir) / f"{app}.yaml"
    line = "reviewed: " + json.dumps({"release": reviewed.release, "commit": reviewed.commit, "version": reviewed.version})
    if not path.exists():
        text = f"# {app}'s mapping (docs/topics/scanning.md#the-two-files-for-each-app).\n{line}\nsettings: {{}}\n"
    else:
        text = path.read_text(encoding="utf-8")
        match = _REVIEWED.search(text)
        if match is None:
            text = line + "\n" + text
        elif match.group(1) is None:
            raise ConfigError(f"{path}: keep reviewed on one line, as {{release: ..., commit: ..., version: ...}}")
        else:
            text = text[: match.start()] + line + text[match.end() :]
    _write_atomic(path, text)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_appdata.py -v`
Expected: 10 passed.

- [ ] **Step 5: Record the new unit in `docs/architecture.md`**

- In the layer table, change the layer 1 row to:

  ```markdown
  | 1 | `reap.context`, `reap.net`, `reap.device`, `reap.appdata` | what every command gets; the only HTTP client; the only adb code, and device facts; reap's stored facts about apps |
  ```
- In the Modules table, after the `net.py` row, add:

  ```markdown
  | `appdata.py` | the stored lists and mappings in `data/apps/`: `Scan`, `Setting`, `FileFact`, `StoredList`, `Mapping`; reading them, and writing them deterministically | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
  ```
- In "## Where revision 2 plugs in", replace `None of their units exists yet. Each joins the [layer
  table](#layers) in the change that creates it.` with `Units that exist are in the [layer
  table](#layers). Each of the others joins it in the change that creates it.`

Run: `uv run pytest tests/test_architecture.py -q`
Expected: 3 passed.

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass, with 10 more tests than before.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/appdata.py tests/test_appdata.py docs/architecture.md
git commit -m "feat: the stored list and the mapping, read and written deterministically"
```

---

### Task 2: The git cache and release rules

**Files:**
- Modify: `src/reap/errors.py` (add `ScanError`)
- Create: `src/reap/scan/__init__.py` (empty)
- Create: `src/reap/scan/gitcache.py`
- Create: `src/reap/scan/release.py`
- Create: `tests/test_scan_git.py`
- Modify: `docs/architecture.md` (the layer table and the Modules table)

**Interfaces:**
- Produces:
  - `reap.errors.ScanError(ReapError)`
  - `reap.scan.gitcache.GitCache(root: Path, run=subprocess.run)`, with:
    - `.repo_dir(url) -> Path`: `root/<host or "local">/<path without .git>`
    - `.tags(url) -> dict[str, str]`: tag to commit, with annotated tags peeled
    - `.fetch(url, ref) -> str`: the commit `ref` names. It fetches shallow and blob-less unless the
      cache already has it
    - `.read(url, commit, path) -> str | None`: the file's text, or None if the commit has no such file
  - `reap.scan.release.Release(name: str, ref: str, commit: str)`, a frozen dataclass
  - `highest_tag(cache, url, pattern) -> Release`: compares the numbers in `pattern`'s groups
  - `tag_release(cache, url, name) -> Release`
  - every git failure, a missing `git` included, raises `ScanError`

- [ ] **Step 1: Write the failing tests**

`tests/test_scan_git.py`:

```python
import shutil
import subprocess

import pytest

from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import highest_tag, tag_release

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git isn't installed")


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def upstream(tmp_path):
    """A made-up source repository: an annotated v1.9.0, then a lightweight v1.10.0 and a nightly tag."""
    repo = tmp_path / "upstream"
    repo.mkdir()
    _git(repo, "init", "--quiet", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    _git(repo, "config", "uploadpack.allowFilter", "true")
    _git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
    (repo / "a.txt").write_text("one\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "--quiet", "-m", "one")
    _git(repo, "tag", "-a", "v1.9.0", "-m", "v1.9.0")
    (repo / "a.txt").write_text("two\n")
    (repo / "dir").mkdir()
    (repo / "dir" / "b.txt").write_text("bee\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "--quiet", "-m", "two")
    _git(repo, "tag", "v1.10.0")
    _git(repo, "tag", "nightly")
    return repo


def test_tags_peels_annotated_tags(tmp_path, upstream):
    tags = GitCache(tmp_path / "cache").tags(upstream.as_uri())
    assert tags["v1.9.0"] == _git(upstream, "rev-parse", "v1.9.0^{commit}")
    assert tags["v1.10.0"] == _git(upstream, "rev-parse", "v1.10.0")


def test_highest_tag_compares_numbers_not_text(tmp_path, upstream):
    release = highest_tag(GitCache(tmp_path / "cache"), upstream.as_uri(), r"v(\d+)\.(\d+)\.(\d+)")
    assert (release.name, release.ref) == ("v1.10.0", "refs/tags/v1.10.0")
    assert release.commit == _git(upstream, "rev-parse", "v1.10.0")


def test_fetch_and_read(tmp_path, upstream):
    cache = GitCache(tmp_path / "cache")
    commit = cache.fetch(upstream.as_uri(), "refs/tags/v1.10.0")
    assert commit == _git(upstream, "rev-parse", "v1.10.0")
    assert cache.read(upstream.as_uri(), commit, "dir/b.txt") == "bee\n"
    assert cache.read(upstream.as_uri(), commit, "missing.txt") is None
    assert (cache.repo_dir(upstream.as_uri()) / "HEAD").exists()
    assert cache.repo_dir(upstream.as_uri()).is_relative_to(tmp_path / "cache" / "local")


def test_a_commit_in_the_cache_is_not_fetched_again(tmp_path, upstream):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return subprocess.run(args, **kwargs)

    cache = GitCache(tmp_path / "cache", run=run)
    cache.fetch(upstream.as_uri(), "refs/tags/v1.9.0")
    cache.fetch(upstream.as_uri(), "refs/tags/v1.9.0")
    assert sum(1 for args in calls if args[1] == "fetch") == 1


def test_a_tag_that_isnt_there_is_a_scan_error(tmp_path, upstream):
    with pytest.raises(ScanError, match="git fetch"):
        GitCache(tmp_path / "cache").fetch(upstream.as_uri(), "refs/tags/v9.9.9")
    with pytest.raises(ScanError, match="no tag v9.9.9"):
        tag_release(GitCache(tmp_path / "cache"), upstream.as_uri(), "v9.9.9")
    with pytest.raises(ScanError, match="no tag matches"):
        highest_tag(GitCache(tmp_path / "cache"), upstream.as_uri(), r"release-(\d+)")


def test_missing_git_is_a_scan_error(tmp_path):
    def run(args, **kwargs):
        raise FileNotFoundError("git")

    with pytest.raises(ScanError, match="git isn't installed"):
        GitCache(tmp_path / "cache", run=run).tags("https://example.invalid/app.git")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_git.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan'`.

- [ ] **Step 3: Write the implementation**

Append to `src/reap/errors.py`:

```python
class ScanError(ReapError):
    """reap-scan couldn't fetch or read an app's source, or a scanner found something it can't read."""
```

`src/reap/scan/__init__.py`: an empty file.

`src/reap/scan/gitcache.py`:

```python
"""Bare, blob-less git caches of app sources under var/sources (docs/topics/scanning.md#the-app-scan).

A commit is fetched shallow and without file contents. Git keeps the source as a promisor remote, so the
first read of a file downloads that one file and nothing else.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from reap.errors import ScanError

Runner = Callable[..., subprocess.CompletedProcess]


class GitCache:
    def __init__(self, root: Path, run: Runner = subprocess.run):
        self.root = Path(root)
        self._run = run

    def _git(self, *args: str, cwd: Path | None = None) -> str:
        try:
            proc = self._run(
                ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
            )
        except FileNotFoundError as exc:
            raise ScanError("git isn't installed, and reap-scan needs it") from exc
        if proc.returncode != 0:
            raise ScanError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.returncode}")
        return proc.stdout

    def repo_dir(self, url: str) -> Path:
        parsed = urlparse(url)
        path = parsed.path.strip("/")
        if path.endswith(".git"):
            path = path[: -len(".git")]
        return self.root / (parsed.hostname or "local") / path

    def tags(self, url: str) -> dict[str, str]:
        """Every tag on the remote, name -> commit. An annotated tag is peeled to its commit."""
        tags: dict[str, str] = {}
        for line in self._git("ls-remote", "--tags", url).splitlines():
            sha, _, ref = line.partition("\t")
            name = ref.removeprefix("refs/tags/")
            if name.endswith("^{}"):
                tags[name[: -len("^{}")]] = sha
            else:
                tags.setdefault(name, sha)
        return tags

    def fetch(self, url: str, ref: str) -> str:
        """The commit `ref` names, fetched shallow and without file contents, unless the cache has it already."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            repo.mkdir(parents=True, exist_ok=True)
            self._git("init", "--quiet", "--bare", str(repo))
        try:
            return self._git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", cwd=repo).strip()
        except ScanError:
            pass
        self._git("fetch", "--quiet", "--depth", "1", "--filter=blob:none", url, f"+{ref}:{ref}", cwd=repo)
        return self._git("rev-parse", "--verify", f"{ref}^{{commit}}", cwd=repo).strip()

    def read(self, url: str, commit: str, path: str) -> str | None:
        """One file's text at `commit`, downloaded on its first read. None if the commit has no such file."""
        repo = self.repo_dir(url)
        if not self._git("ls-tree", commit, "--", path, cwd=repo).strip():
            return None
        return self._git("show", f"{commit}:{path}", cwd=repo)
```

`src/reap/scan/release.py`:

```python
"""Release rules: which release of an app's source is the newest (docs/topics/scanning.md#release-rules)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.errors import ScanError
from reap.scan.gitcache import GitCache


@dataclass(frozen=True)
class Release:
    name: str
    ref: str
    commit: str


def highest_tag(cache: GitCache, url: str, pattern: str) -> Release:
    """The tag whose numbers, read from `pattern`'s groups, are highest. v1.10.0 beats v1.9.0."""
    best = None
    for name, commit in cache.tags(url).items():
        match = re.fullmatch(pattern, name)
        if match:
            key = tuple(int(group) for group in match.groups())
            if best is None or key > best[0]:
                best = (key, name, commit)
    if best is None:
        raise ScanError(f"{url}: no tag matches {pattern}")
    _key, name, commit = best
    return Release(name, f"refs/tags/{name}", commit)


def tag_release(cache: GitCache, url: str, name: str) -> Release:
    """A tag named in advance, such as a mapping's reviewed release."""
    tags = cache.tags(url)
    if name not in tags:
        raise ScanError(f"{url}: no tag {name}")
    return Release(name, f"refs/tags/{name}", tags[name])
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_git.py -v`
Expected: 6 passed. If they're all skipped, `git` isn't on `PATH`: install it, because reap-scan needs
it.

- [ ] **Step 5: Record the new unit in `docs/architecture.md`**

- In the layer table, change the layer 3 row to:

  ```markdown
  | 3 | `reap.run`, `reap.scan` | the step contract; `reap-scan`, the maintainer command |
  ```
- In the Modules table, after the `run.py` row, add:

  ```markdown
  | `scan/gitcache.py`, `scan/release.py` | the bare, blob-less git caches under `var/sources/`; release rules | [scanning.md](topics/scanning.md#the-app-scan) |
  ```

Run: `uv run pytest tests/test_architecture.py -q`
Expected: 3 passed.

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/errors.py src/reap/scan/__init__.py src/reap/scan/gitcache.py src/reap/scan/release.py tests/test_scan_git.py docs/architecture.md
git commit -m "feat: blob-less git caches of app sources, and release rules"
```

---

### Task 3: RetroArch's scanner

These are the facts the scanner reads, as found in RetroArch v1.22.2 (commit `69a4f0ea1e8a`) while
writing this plan:

- **`configuration.c`:**
  - every setting is one line, `SETTING_<TYPE>("key", <variable>, <default_enable>, <default>,
    <handle>);`. There are 793 keys, and 3 keys repeat under different `#if`s;
  - binds come from `input_config_bind_map`: 36 `DECLARE_BIND(base, …)` and 59
    `DECLARE_META_BIND(level, base, …)`, of which 58 are unique;
  - `input_config_save_keybinds_user` writes each bind as `<prefix>_<base>` (a keyboard key) plus
    `_btn`, `_axis` and `_mbtn`. The prefix is `input_player1` to `input_player16` for a player bind,
    and `input` for a hotkey (player 1 only);
  - loops build `input_player<N>_<suffix>` keys (5 suffixes) and `<name>_p<N>` keys (2 names);
  - about 30 keys are read or written by name in direct `config_get_*`/`config_set_*` calls. Nine of
    them aren't `SETTING_*` lines: `current_resolution_id`, `flicker_filter_enable`,
    `flicker_filter_index`, `gamma_correction`, `log_verbosity`, `perfcnt_enable`,
    `soft_filter_enable`, `soft_filter_index` and `video_message_color`. A write stores a boolean as a
    string, so a read call's type is the one to trust;
  - other files have their own keys, which aren't in `retroarch.cfg`:
    - remap files (`config_load_remap`, `input_remapping_*`);
    - autoconfig profiles (`config_save_autoconf_profile`, for example `input_vendor_id`);
    - the salamander config (`config_*_file_salamander`, `libretro_path`).
- **`config.def.h`:** has 712 `#define DEFAULT_*` lines, and 75 names are defined more than once, once
  per platform.
- **`UserPreferences.java`:** `getDefaultConfigPath` puts `retroarch.cfg` in `getExternalFilesDir(null)`.
- **`platform_unix.c`:** saves, states, system and config go under `<storage>/RetroArch` when shared
  storage is writable (`case INTERNAL_STORAGE_WRITABLE:`), and otherwise under the app's own external
  folder.
- **`AndroidManifest.xml` and `build.gradle`:**
  - the manifest sets `requestLegacyExternalStorage="true"` and asks for the two storage permissions;
  - defaultConfig has `targetSdkVersion 28`, which the `aarch64` flavor doesn't override;
  - the manifest's `versionName` is `1.22.2`, and the buildbot's versionCode is the build time.

**Files:**
- Create: `src/reap/scan/apps/__init__.py`
- Create: `src/reap/scan/apps/retroarch.py`
- Create: `tests/test_scan_retroarch.py`
- Modify: `docs/architecture.md` (the Modules table)

**Interfaces:**
- Consumes: `reap.appdata.{FileFact, Scan, Setting}` (Task 1); `ScanError`, `GitCache` and
  `Release, highest_tag` (Task 2).
- Produces:
  - `reap.scan.apps.SCANNERS: dict[str, module]`. Each scanner module has:
    - `SOURCE: str`, the repository URL;
    - `newest(cache) -> Release`;
    - `scan(read: Callable[[str], str]) -> Scan`, where `read(path)` returns a file's text or raises
      `ScanError`. Every scan's facts include `version: {"name": str, "where": str}`, because
      `accept` records it.
  - `reap.scan.apps.retroarch`, with the constants `SOURCE`, `CONFIG`, `DEFAULTS`, `PREFERENCES`,
    `PLATFORM`, `MANIFEST`, `GRADLE` (the paths it reads), `CFG = "retroarch.cfg"` and `PLAYERS = 16`.

- [ ] **Step 1: Write the failing tests**

`tests/test_scan_retroarch.py`:

```python
import pytest

from reap.appdata import FileFact, Setting
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, retroarch

CONFIG = """\
#define DECLARE_BIND(base, bind, desc) { #base, desc, 0, bind, true }
#define DECLARE_META_BIND(level, base, bind, desc) { #base, desc, level, bind, true }

const struct input_bind_map input_config_bind_map[RARCH_BIND_LIST_END_NULL] = {
   DECLARE_BIND(b,                             RETRO_DEVICE_ID_JOYPAD_B,     MENU_ENUM_LABEL_VALUE_INPUT_JOYPAD_B),
   DECLARE_BIND(a,                             RETRO_DEVICE_ID_JOYPAD_A,     MENU_ENUM_LABEL_VALUE_INPUT_JOYPAD_A),
   DECLARE_META_BIND(2, enable_hotkey,         RARCH_ENABLE_HOTKEY,          MENU_ENUM_LABEL_VALUE_INPUT_META_ENABLE_HOTKEY),
   DECLARE_META_BIND(2, save_state,            RARCH_SAVE_STATE_KEY,         MENU_ENUM_LABEL_VALUE_INPUT_META_SAVE_STATE_KEY),
   DECLARE_META_BIND(2, save_state,            RARCH_SAVE_STATE_KEY,         MENU_ENUM_LABEL_VALUE_INPUT_META_SAVE_STATE_KEY),
};

static struct config_bool_setting *populate_settings_bool(settings_t *settings, int *size)
{
   SETTING_BOOL("video_smooth",                  &settings->bools.video_smooth, true, DEFAULT_VIDEO_SMOOTH, false);
   SETTING_BOOL("config_save_on_exit",           &settings->bools.config_save_on_exit, true, DEFAULT_CONFIG_SAVE_ON_EXIT, false);
   SETTING_BOOL("input_autodetect_enable",       &settings->bools.input_autodetect_enable, true, input_autodetect_enable, false);
   SETTING_BOOL("config_save_on_exit",           &settings->bools.config_save_on_exit, true, false, false);
}

static struct config_uint_setting *populate_settings_uint(settings_t *settings, int *size)
{
   SETTING_UINT("content_history_size",          &settings->uints.content_history_size, true, DEFAULT_CONTENT_HISTORY_SIZE, false);
   SETTING_FLOAT("video_scale",                  &settings->floats.video_scale, true, 3.0f, false);
   SETTING_PATH("system_directory",              settings->paths.directory_system, false, NULL, true);
   SETTING_ARRAY("audio_driver",                 settings->arrays.audio_driver, false, NULL, true);
   for (i = 0; i < MAX_USERS; i++)
   {
      char key[32];
      size_t _len  = strlcpy(key, "input_player", sizeof(key));
      _len += snprintf(key + _len, sizeof(key) - _len, "%u", i + 1);
      strlcpy(key + _len, "_reserved_device", sizeof(key) - _len);
      SETTING_ARRAY(strdup(key), settings->arrays.input_reserved_devices[i], false, NULL, true);
   }
}

static bool config_load_file(global_t *global, const char *path, settings_t *settings)
{
   {
      char tmp[64];
      size_t _len = strlcpy(tmp, "network_remote_enable_user_p", sizeof(tmp));
      for (i = 0; i < MAX_USERS; i++)
      {
         bool tmp_bool = false;
         snprintf(tmp + _len, sizeof(tmp) - _len, "%u", i + 1);
         if (config_get_bool(conf, tmp, &tmp_bool))
            configuration_set_bool(settings, settings->bools.network_remote_enable_user[i], tmp_bool);
      }
   }
   {
      char prefix[64];
      size_t _len    = strlcpy(prefix, "input_player", sizeof(prefix));
      for (i = 0; i < MAX_USERS; i++)
      {
         strlcpy(prefix + _len, "_joypad_index", sizeof(prefix) - _len);
         CONFIG_GET_INT_BASE(conf, settings, uints.input_joypad_index[i], prefix);
      }
   }
   if (config_get_bool(conf, "log_verbosity", &tmp_bool))
      verbosity_enable();
   if (config_get_hex(conf, "video_message_color", &msg_color))
      settings->floats.video_msg_color_r = 1.0f;
}

bool config_save_file(const char *path)
{
   config_set_string(conf, "log_verbosity", verbosity_is_enabled() ? "true" : "false");
}

static bool config_save_autoconf_profile(const char *device_name, unsigned user)
{
   config_set_int(conf, "input_vendor_id", vendor_id);
}

static bool config_save_file_salamander(void)
{
   config_set_path(conf, "libretro_path", libretro_path);
}

bool input_remapping_save_file(const char *path)
{
      _len = strlcpy(s1, "input_libretro_device_p", sizeof(s1));
      strlcpy(s1 + _len, "_btn", sizeof(s1) - _len);
      strlcpy(s2 + _len, "_stk", sizeof(s2) - _len);
}
"""

DEFAULTS = """\
#if defined(HAVE_X)
#define DEFAULT_VIDEO_SMOOTH true
#else
#define DEFAULT_VIDEO_SMOOTH false
#endif
#define DEFAULT_CONFIG_SAVE_ON_EXIT true
#define DEFAULT_CONTENT_HISTORY_SIZE 200
"""

PREFERENCES = """\
	public static String getDefaultConfigPath(Context ctx)
	{
		final String internal = ctx.getFilesDir().getAbsolutePath();
		String external = null;
		File extsd = ctx.getExternalFilesDir(null);
		external = extsd.getAbsolutePath();
		final boolean globalConfigEnabled = prefs.getBoolean("global_config_enable", true);
			append_path = File.separator + "retroarch.cfg";
	}
"""

PLATFORM = """\
      jstring jstr = (*env)->CallObjectMethod(env, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "CONFIGFILE"));
            switch (storage_permissions)
            {
               case INTERNAL_STORAGE_APPDIR_WRITABLE:
                  strlcpy(parent_path, internal_storage_app_path, sizeof(parent_path));
                  break;
               case INTERNAL_STORAGE_WRITABLE:
                  fill_pathname_join(parent_path,
                        internal_storage_path, "RetroArch",
                        sizeof(parent_path));
                  break;
            }
"""

MANIFEST = """\
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    android:versionCode="1597175267"
    android:versionName="1.22.2">
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE"/>
    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE"/>
    <uses-permission android:name="android.permission.INTERNET" />
    <application
        android:requestLegacyExternalStorage="true">
"""

GRADLE = """\
android {
  compileSdkVersion 30
  defaultConfig {
    minSdkVersion 16
    targetSdkVersion 28
  }
  productFlavors {
    aarch64 {
      applicationIdSuffix '.aarch64'
    }
    playStoreAarch64 {
      minSdkVersion 21
      targetSdkVersion 35
    }
  }
}
"""


def tree(**changes):
    files = {
        retroarch.CONFIG: CONFIG,
        retroarch.DEFAULTS: DEFAULTS,
        retroarch.PREFERENCES: PREFERENCES,
        retroarch.PLATFORM: PLATFORM,
        retroarch.MANIFEST: MANIFEST,
        retroarch.GRADLE: GRADLE,
    }
    files.update({getattr(retroarch, name): text for name, text in changes.items()})

    def read(path):
        if path not in files:
            raise ScanError(f"{path} is missing")
        return files[path]

    return read


def line_of(text, needle):
    return next(n for n, line in enumerate(text.splitlines(), 1) if needle in line)


def where(needle, text=CONFIG, path=retroarch.CONFIG):
    return f"{path}:{line_of(text, needle)}"


def test_retroarch_is_registered():
    assert SCANNERS["retroarch"] is retroarch


def test_settings_come_with_types_and_plain_defaults():
    s = retroarch.scan(tree()).settings
    assert s["config_save_on_exit"] == Setting("retroarch.cfg", "bool", "true", None, where('"config_save_on_exit"'))
    assert s["content_history_size"] == Setting("retroarch.cfg", "int", "200", None, where('"content_history_size"'))
    assert s["video_scale"] == Setting("retroarch.cfg", "float", "3.0", None, where('"video_scale"'))
    assert s["system_directory"] == Setting("retroarch.cfg", "path", None, None, where('"system_directory"'))
    assert s["audio_driver"] == Setting("retroarch.cfg", "string", None, None, where('"audio_driver"'))


def test_a_default_defined_per_platform_or_not_a_macro_is_left_out():
    s = retroarch.scan(tree()).settings
    assert s["video_smooth"].default is None
    assert s["input_autodetect_enable"].default is None


def test_binds_cover_every_player_and_each_form():
    s = retroarch.scan(tree()).settings
    bind_line = where("DECLARE_BIND(a,")
    assert s["input_player1_a"] == Setting("retroarch.cfg", "key", None, None, bind_line)
    assert s["input_player1_a_btn"].type == "button"
    assert s["input_player1_a_axis"].type == "axis"
    assert s["input_player16_b_mbtn"].type == "mouse_button"
    assert "input_player17_a" not in s


def test_hotkeys_have_no_player_number():
    s = retroarch.scan(tree()).settings
    assert s["input_enable_hotkey_btn"] == Setting(
        "retroarch.cfg", "button", None, None, where("enable_hotkey,")
    )
    assert s["input_save_state_axis"].type == "axis"
    assert "input_player1_save_state" not in s


def test_per_player_and_per_port_keys_take_their_types():
    s = retroarch.scan(tree()).settings
    assert s["input_player1_reserved_device"].type == "string"
    assert s["input_player16_joypad_index"].type == "int"
    assert s["network_remote_enable_user_p3"].type == "bool"


def test_keys_read_or_written_by_name_take_the_read_calls_type():
    s = retroarch.scan(tree()).settings
    assert s["log_verbosity"] == Setting("retroarch.cfg", "bool", None, None, where('config_get_bool(conf, "log_verbosity"'))
    assert s["video_message_color"].type == "hex"


def test_other_files_keys_are_left_out():
    s = retroarch.scan(tree()).settings
    assert "input_vendor_id" not in s
    assert "libretro_path" not in s
    assert not any(key.startswith("input_libretro_device_p") for key in s)


def test_every_setting_is_counted_once():
    # 7 settings, 2 binds x 16 players x 4 forms, 2 hotkeys x 4 forms, 3 per-player or per-port families x 16,
    # 2 keys read by name
    assert len(retroarch.scan(tree()).settings) == 7 + 128 + 8 + 48 + 2


def test_retroarch_cfg_is_the_file_its_launcher_passes():
    assert retroarch.scan(tree()).files == {
        "retroarch.cfg": FileFact(
            "retroarch_cfg",
            ("app_external",),
            where('"retroarch.cfg"', PREFERENCES, retroarch.PREFERENCES),
            (
                {"by": "launcher", "extra": "CONFIGFILE", "where": where('"CONFIGFILE"', PLATFORM, retroarch.PLATFORM)},
                {
                    "by": "preference",
                    "name": "global_config_enable",
                    "where": where('"global_config_enable"', PREFERENCES, retroarch.PREFERENCES),
                },
            ),
        )
    }


def test_facts():
    facts = retroarch.scan(tree()).facts
    assert facts["storage"] == {
        "model": "legacy",
        "target_sdk": 28,
        "legacy_flag": True,
        "permissions": ["READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"],
        "where": f"{where('targetSdkVersion 28', GRADLE, retroarch.GRADLE)}, "
        f"{where('requestLegacyExternalStorage', MANIFEST, retroarch.MANIFEST)}",
    }
    assert facts["version"] == {"name": "1.22.2", "where": where("versionName", MANIFEST, retroarch.MANIFEST)}
    assert facts["data_root"] == {
        "roots": ["shared:RetroArch", "app_external"],
        "set_by": [],
        "where": where('"RetroArch"', PLATFORM, retroarch.PLATFORM),
    }
    assert facts["controllers"] == {
        "auto_map": "by_name",
        "modifier": "input_enable_hotkey",
        "chords": False,
        "where": where("enable_hotkey,"),
    }
    assert facts["imports"] == []
    assert facts["first_run"]["asks"] == "nothing"


def test_the_aarch64_flavors_own_target_sdk_wins():
    gradle = GRADLE.replace("applicationIdSuffix '.aarch64'", "applicationIdSuffix '.aarch64'\n      targetSdkVersion 30")
    storage = retroarch.scan(tree(GRADLE=gradle)).facts["storage"]
    assert (storage["target_sdk"], storage["model"]) == (30, "scoped")


def test_a_config_with_no_settings_is_a_scanner_problem():
    with pytest.raises(ScanError, match="no settings found"):
        retroarch.scan(tree(CONFIG="/* moved elsewhere */\n"))


def test_a_config_path_that_moved_is_a_scanner_problem():
    with pytest.raises(ScanError, match="can't find where retroarch.cfg lives"):
        retroarch.scan(tree(PREFERENCES="public class UserPreferences {}\n"))
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_retroarch.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan.apps'`.

- [ ] **Step 3: Write the implementation**

`src/reap/scan/apps/__init__.py`:

```python
"""One scanner per app (docs/topics/scanning.md#the-app-scan).

Each scanner module has SOURCE (its repository), newest(cache) -> Release, and scan(read) -> Scan, where
read(path) returns a file's text at the release's commit or raises ScanError. A scan's facts always include
version: {"name": ..., "where": ...}, which accept records as the mapping's reviewed version.
"""

from reap.scan.apps import retroarch

SCANNERS = {"retroarch": retroarch}
```

`src/reap/scan/apps/retroarch.py`:

```python
"""RetroArch's scanner: retroarch.cfg's settings and the facts around them, read from RetroArch's source.

At the release's commit it reads:
- configuration.c: every setting (SETTING_* lines), every bind (input_config_bind_map), the per-player keys,
  and the keys read or written by name;
- config.def.h: defaults, where a DEFAULT_* macro has exactly one plain definition;
- UserPreferences.java: where retroarch.cfg lives;
- platform_unix.c: the data folder (saves, states, system, config);
- AndroidManifest.xml and build.gradle: the storage model and the version.
"""

from __future__ import annotations

import re
from typing import Callable

from reap.appdata import FileFact, Scan, Setting
from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag

SOURCE = "https://github.com/libretro/RetroArch.git"
CONFIG = "configuration.c"
DEFAULTS = "config.def.h"
PREFERENCES = "pkg/android/phoenix-common/src/com/retroarch/browser/preferences/util/UserPreferences.java"
PLATFORM = "frontend/drivers/platform_unix.c"
MANIFEST = "pkg/android/phoenix/AndroidManifest.xml"
GRADLE = "pkg/android/phoenix/build.gradle"
FLAVOR = "aarch64"  # the build reap installs (docs/topics/retroarch.md#which-retroarch)
CFG = "retroarch.cfg"
PLAYERS = 16  # MAX_USERS

_TYPES = {"BOOL": "bool", "FLOAT": "float", "INT": "int", "UINT": "int", "SIZE": "int", "PATH": "path", "ARRAY": "string"}
_SETTING = re.compile(r'^\s*SETTING_(BOOL|FLOAT|INT|UINT|SIZE|PATH|ARRAY)\(\s*"([^"]+)"\s*,([^;]*)\)\s*;')
_BIND = re.compile(r"^\s*DECLARE_BIND\(\s*(\w+)\s*,")
_META_BIND = re.compile(r"^\s*DECLARE_META_BIND\(\s*\d+\s*,\s*(\w+)\s*,")
_BIND_FORMS = {"": "key", "_btn": "button", "_axis": "axis", "_mbtn": "mouse_button"}
_SUFFIX = re.compile(r'strlcpy\(\w+\s*\+\s*_len\s*,\s*"_([a-z0-9_]+)"')
_FAMILY = re.compile(r'strlcpy\(\w+\s*,\s*"([a-z0-9_]+_p)"')
_NOT_PLAYER_KEYS = {"btn", "axis", "mbtn", "key", "stk"}  # binds, and the remap files' keys
_DIRECT = re.compile(r'config_(get|set)_([a-z0-9_]+)\(\s*\w+\s*,\s*"([a-z0-9_]+)"')
_CALL_TYPES = {"bool": "bool", "int": "int", "uint": "int", "uint64": "int", "float": "float", "hex": "hex", "path": "path"}
_OTHER_FILES = ("remap", "autoconf", "salamander")  # code that reads or writes a file other than retroarch.cfg
_KIND = re.compile(r"(?:config_(?:set|get)_|CONFIG_GET_|SETTING_)(int|uint|uint64|bool|float|string|path|array)", re.IGNORECASE)
_FUNCTION = re.compile(r"^[A-Za-z_][\w \t\*]*?\b(\w+)\s*\([^;]*$")
_DEFINE = re.compile(r"^\s*#\s*define\s+(DEFAULT_\w+)\s+(.+?)\s*$")
_LITERAL = re.compile(r'^(true|false|-?\d+(?:\.\d+)?f?|"[^"]*")$')
_PERMISSION = re.compile(r'uses-permission\s+android:name="android\.permission\.(\w+)"')
_STORAGE_PERMISSIONS = {"READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE", "MANAGE_EXTERNAL_STORAGE"}
_TARGET = re.compile(r"^\s*targetSdkVersion\s+(\d+)")
_VERSION = re.compile(r'android:versionName="([^"]+)"')


def newest(cache: GitCache) -> Release:
    """The highest vN.N.N tag: the buildbot's stable folder builds each tagged release."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)\.(\d+)")


def scan(read: Callable[[str], str]) -> Scan:
    config = read(CONFIG).splitlines()
    settings: dict[str, Setting] = {}
    _settings(config, _defaults(read(DEFAULTS).splitlines()), settings)
    meta = _binds(config, settings)
    _other_keys(config, settings)
    if not settings:
        raise ScanError(f"{CONFIG}: no settings found")
    manifest = read(MANIFEST).splitlines()
    platform = read(PLATFORM).splitlines()
    return Scan(
        files={CFG: _config_file(read(PREFERENCES).splitlines(), platform)},
        settings=settings,
        facts={
            "controllers": _controllers(settings, meta),
            "data_root": _data_root(platform),
            "first_run": {"asks": "nothing", "why": "legacy storage: reap grants the two storage permissions first"},
            "imports": [],
            "storage": _storage(manifest, read(GRADLE).splitlines()),
            "version": _version(manifest),
        },
    )


def _first(lines: list[str], text: str) -> int | None:
    return next((number for number, line in enumerate(lines, 1) if text in line), None)


def _plain(literal: str) -> str:
    """A C literal as a stored default: "abc" -> abc, 1.5f -> 1.5."""
    if literal.startswith('"'):
        return literal[1:-1]
    if literal.endswith("f") and literal not in ("true", "false"):
        return literal[:-1]
    return literal


def _defaults(lines: list[str]) -> dict[str, str]:
    """DEFAULT_* macros defined exactly once, as a plain literal. Ones defined once per platform are left out."""
    seen: dict[str, list[str]] = {}
    for line in lines:
        match = _DEFINE.match(line)
        if match:
            seen.setdefault(match.group(1), []).append(match.group(2))
    return {name: _plain(values[0]) for name, values in seen.items() if len(values) == 1 and _LITERAL.match(values[0])}


def _settings(lines: list[str], defaults: dict[str, str], settings: dict[str, Setting]) -> None:
    for number, line in enumerate(lines, 1):
        match = _SETTING.match(line)
        if not match or match.group(2) in settings:
            continue  # a key defined twice, under different #ifs: the first one counts
        kind, key, rest = match.groups()
        args = [arg.strip() for arg in rest.split(",")]
        default = None
        if len(args) >= 3:
            if _LITERAL.match(args[2]):
                default = _plain(args[2])
            elif args[2] in defaults:
                default = defaults[args[2]]
        settings[key] = Setting(CFG, _TYPES[kind], default, None, f"{CONFIG}:{number}")


def _binds(lines: list[str], settings: dict[str, Setting]) -> dict[str, int]:
    """Every player bind, for players 1-16, and every hotkey (player 1 only, prefix "input"), in each form."""
    binds: dict[str, int] = {}
    meta: dict[str, int] = {}
    for number, line in enumerate(lines, 1):
        if match := _BIND.match(line):
            binds.setdefault(match.group(1), number)
        elif match := _META_BIND.match(line):
            meta.setdefault(match.group(1), number)
    for base, number in binds.items():
        for player in range(1, PLAYERS + 1):
            for form, kind in _BIND_FORMS.items():
                settings.setdefault(f"input_player{player}_{base}{form}", Setting(CFG, kind, None, None, f"{CONFIG}:{number}"))
    for base, number in meta.items():
        for form, kind in _BIND_FORMS.items():
            settings.setdefault(f"input_{base}{form}", Setting(CFG, kind, None, None, f"{CONFIG}:{number}"))
    return meta


def _kind(lines: list[str], index: int) -> str:
    """The type of the config read or write within the next six lines."""
    for line in lines[index + 1 : index + 7]:
        match = _KIND.search(line)
        if match:
            kind = match.group(1).lower()
            if kind in ("int", "uint", "uint64"):
                return "int"
            return kind if kind in ("bool", "float") else "string"
    return "string"


def _other_keys(lines: list[str], settings: dict[str, Setting]) -> None:
    """Keys that aren't SETTING_* lines:
    - ones a loop builds for each player (input_player<N>_<suffix>) or port (<name>_p<N>);
    - ones read or written by name in direct config_get_*/config_set_* calls.
    A read call's type wins, because a write stores a boolean as a string. Code for other files (remaps,
    autoconfig profiles, the salamander config) is left out."""
    function = ""
    direct: dict[str, list[tuple[str, str, int]]] = {}
    for index, line in enumerate(lines):
        if line[:1].isalpha() or line[:1] == "_":
            match = _FUNCTION.match(line)
            if match:
                function = match.group(1)
        if any(word in function for word in _OTHER_FILES):
            continue
        where = f"{CONFIG}:{index + 1}"
        for suffix in _SUFFIX.findall(line):
            if suffix not in _NOT_PLAYER_KEYS:
                kind = _kind(lines, index)
                for player in range(1, PLAYERS + 1):
                    settings.setdefault(f"input_player{player}_{suffix}", Setting(CFG, kind, None, None, where))
        for family in _FAMILY.findall(line):
            kind = _kind(lines, index)
            for port in range(1, PLAYERS + 1):
                settings.setdefault(f"{family}{port}", Setting(CFG, kind, None, None, where))
        for verb, kind, key in _DIRECT.findall(line):
            direct.setdefault(key, []).append((verb, kind, index + 1))
    for key, calls in direct.items():
        _verb, kind, number = next((call for call in calls if call[0] == "get"), calls[0])
        settings.setdefault(key, Setting(CFG, _CALL_TYPES.get(kind, "string"), None, None, f"{CONFIG}:{number}"))


def _config_file(preferences: list[str], platform: list[str]) -> FileFact:
    """RetroArch uses the config file its launcher passes as CONFIGFILE. Its own launcher passes
    getExternalFilesDir(null)/retroarch.cfg, or a per-core file when the private preference
    global_config_enable is off."""
    external = _first(preferences, "getExternalFilesDir(null)")
    name = _first(preferences, f'"{CFG}"')
    if external is None or name is None:
        raise ScanError(f"{PREFERENCES}: can't find where {CFG} lives")
    set_by = []
    launcher = _first(platform, '"CONFIGFILE"')
    if launcher is not None:
        set_by.append({"by": "launcher", "extra": "CONFIGFILE", "where": f"{PLATFORM}:{launcher}"})
    preference = _first(preferences, '"global_config_enable"')
    if preference is not None:
        set_by.append({"by": "preference", "name": "global_config_enable", "where": f"{PREFERENCES}:{preference}"})
    return FileFact("retroarch_cfg", ("app_external",), f"{PREFERENCES}:{name}", tuple(set_by))


def _data_root(lines: list[str]) -> dict:
    """Saves, states, system and config go under <storage>/RetroArch when shared storage is writable, which
    legacy storage with the two permissions gives. Otherwise they go under the app's own external folder."""
    for number, line in enumerate(lines, 1):
        if "case INTERNAL_STORAGE_WRITABLE:" in line:
            for follow_number, follow in enumerate(lines[number : number + 4], number + 1):
                if '"RetroArch"' in follow:
                    # set_by is empty because the app picks this folder itself. Each folder under it is its own
                    # setting in retroarch.cfg (savefile_directory and the others), which mappings point at.
                    return {"roots": ["shared:RetroArch", "app_external"], "set_by": [], "where": f"{PLATFORM}:{follow_number}"}
    raise ScanError(f"{PLATFORM}: can't find RetroArch's data folder")


def _target_sdk(lines: list[str]) -> tuple[int, str]:
    """defaultConfig's targetSdkVersion, unless the aarch64 flavor sets its own."""
    found = None
    depth = None
    for number, line in enumerate(lines, 1):
        if depth is None and re.match(rf"{FLAVOR}\s*\{{", line.strip()):
            depth = 0
        if depth is not None:
            depth += line.count("{") - line.count("}")
            match = _TARGET.match(line)
            if match:
                return int(match.group(1)), f"{GRADLE}:{number}"
            if depth <= 0:
                depth = None
            continue
        match = _TARGET.match(line)
        if match and found is None:
            found = (int(match.group(1)), f"{GRADLE}:{number}")
    if found is None:
        raise ScanError(f"{GRADLE}: no targetSdkVersion")
    return found


def _storage(manifest: list[str], gradle: list[str]) -> dict:
    """The storage model (docs/topics/install.md#storage-access), from the target SDK, the legacy flag and the
    permissions."""
    permissions = sorted(
        {match.group(1) for line in manifest if (match := _PERMISSION.search(line)) and match.group(1) in _STORAGE_PERMISSIONS}
    )
    legacy = _first(manifest, 'android:requestLegacyExternalStorage="true"')
    target, where = _target_sdk(gradle)
    if target <= 28 or (target == 29 and legacy is not None):
        model = "legacy"
    elif "MANAGE_EXTERNAL_STORAGE" in permissions:
        model = "all_files"
    else:
        model = "scoped"
    if legacy is not None:
        where = f"{where}, {MANIFEST}:{legacy}"
    return {"model": model, "target_sdk": target, "legacy_flag": legacy is not None, "permissions": permissions, "where": where}


def _version(manifest: list[str]) -> dict:
    for number, line in enumerate(manifest, 1):
        match = _VERSION.search(line)
        if match:
            return {"name": match.group(1), "where": f"{MANIFEST}:{number}"}
    raise ScanError(f"{MANIFEST}: no versionName")


def _controllers(settings: dict[str, Setting], meta: dict[str, int]) -> dict:
    """RetroArch maps a pad by its name, from its autoconfig profiles, and has a hotkey-enable button."""
    if "enable_hotkey" not in meta:
        raise ScanError(f"{CONFIG}: no enable_hotkey bind")
    return {
        "auto_map": "by_name" if "input_autodetect_enable" in settings else "none",
        "modifier": "input_enable_hotkey",
        "chords": False,
        "where": f"{CONFIG}:{meta['enable_hotkey']}",
    }
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_retroarch.py -v`
Expected: 14 passed.

- [ ] **Step 5: Add the module to `docs/architecture.md`**

In the Modules table, after the `scan/gitcache.py` row, add:

```markdown
| `scan/apps/` | one scanner per app (`retroarch`), registered in `SCANNERS` | [scanning.md](topics/scanning.md#building-or-fixing-a-scanner) |
```

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/apps/__init__.py src/reap/scan/apps/retroarch.py tests/test_scan_retroarch.py docs/architecture.md
git commit -m "feat: RetroArch's scanner"
```

---

### Task 4: Comparing a scan with the stored list

**Files:**
- Create: `src/reap/scan/compare.py`
- Create: `tests/test_scan_compare.py`
- Modify: `docs/architecture.md` (the Modules table)

**Interfaces:**
- Consumes: `reap.appdata.{FileFact, Scan, Setting, StoredList}` (Task 1).
- Produces, in `reap.scan.compare`:
  - `Report(app, release, commit, against, settings=0, files=0, problems=[], broken=[], new=[], gone=[],
    changed=[])`, with `.failed -> bool` (any problems or broken) and `.render() -> str`. `against` is
    the stored release, or None when there's no stored list; `settings` and `files` count the scan
    in that case.
  - `compare(app, release, commit, stored: StoredList | None, scan: Scan, uses: set[tuple[str, str]]) ->
    Report`
  - `reproduce(stored: StoredList, scan: Scan) -> list[str]`: every difference, line numbers
    included. It's empty when they match exactly.

- [ ] **Step 1: Write the failing tests**

`tests/test_scan_compare.py`:

```python
from reap.appdata import FileFact, Scan, Setting, StoredList
from reap.scan.compare import compare, reproduce

FILES = {"a.cfg": FileFact("ini", ("app_external",), "Paths.java:3")}
FACTS = {"version": {"name": "1.0", "where": "Manifest.xml:2"}}


def make_scan(settings, facts=FACTS, files=FILES):
    return Scan(files, {key: Setting("a.cfg", kind, default, None, where) for key, (kind, default, where) in settings.items()}, facts)


OLD = make_scan({"speed": ("int", "1", "Config.cpp:10"), "turbo": ("bool", "false", "Config.cpp:11")})
STORED = StoredList("app", "v1", "https://example.invalid/app.git", "c1c1c1c1", OLD)


def test_no_stored_list_reports_counts_not_every_key():
    report = compare("app", "v1", "c1c1c1c1", None, OLD, set())
    assert not report.failed
    assert report.new == []
    assert report.render() == (
        "app v1 (c1c1c1c) against no stored list\n"
        "  No stored list yet: 2 settings in 1 file. Accept to store them."
    )


def test_moved_lines_are_not_changes():
    moved = make_scan(
        {"speed": ("int", "1", "Config.cpp:99"), "turbo": ("bool", "false", "Config.cpp:100")},
        facts={"version": {"name": "1.0", "where": "Manifest.xml:7"}},
        files={"a.cfg": FileFact("ini", ("app_external",), "Paths.java:40")},
    )
    report = compare("app", "v2", "c2c2c2c2", STORED, moved, set())
    assert report.render() == "app v2 (c2c2c2c) against the stored list (v1)\n  No change."


def test_new_gone_and_changed():
    newer = make_scan({"speed": ("int", "2", "Config.cpp:10"), "vsync": ("bool", "true", "Config.cpp:12")})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.new == ["setting vsync (Config.cpp:12)"]
    assert report.gone == ["setting turbo (was Config.cpp:11)"]
    assert report.changed == ["setting speed: default 1 -> 2 (Config.cpp:10)"]
    assert not report.failed
    assert "  New (1):\n    setting vsync (Config.cpp:12)" in report.render()


def test_a_gone_key_that_a_mapping_uses_is_broken():
    newer = make_scan({"speed": ("int", "1", "Config.cpp:10")})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, {("a.cfg", "turbo")})
    assert report.broken == ["setting turbo (was Config.cpp:11): a mapping uses it"]
    assert report.gone == []
    assert report.failed


def test_a_changed_fact_is_reported_without_its_line():
    newer = make_scan(
        {"speed": ("int", "1", "Config.cpp:10"), "turbo": ("bool", "false", "Config.cpp:11")},
        facts={"version": {"name": "1.1", "where": "Manifest.xml:2"}},
    )
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.changed == ["fact version: {'name': '1.0'} -> {'name': '1.1'}"]


def test_a_moved_config_file_is_a_change():
    newer = make_scan(
        {"speed": ("int", "1", "Config.cpp:10"), "turbo": ("bool", "false", "Config.cpp:11")},
        files={"a.cfg": FileFact("ini", ("shared:App",), "Paths.java:9")},
    )
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.changed == ["file a.cfg: ini ['app_external'] -> ini ['shared:App'] (Paths.java:9)"]


def test_a_new_way_to_change_a_files_location_is_a_change():
    newer = make_scan(
        {"speed": ("int", "1", "Config.cpp:10"), "turbo": ("bool", "false", "Config.cpp:11")},
        files={"a.cfg": FileFact("ini", ("app_external",), "Paths.java:3", ({"by": "preference", "name": "home", "where": "Prefs.kt:7"},))},
    )
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.changed == [
        "file a.cfg: ini ['app_external'] -> ini ['app_external'] set by [{'by': 'preference', 'name': 'home'}] (Paths.java:3)"
    ]


def test_reproduce_is_exact_including_lines():
    assert reproduce(STORED, OLD) == []
    moved = make_scan({"speed": ("int", "1", "Config.cpp:99"), "turbo": ("bool", "false", "Config.cpp:11")})
    diffs = reproduce(STORED, moved)
    assert len(diffs) == 1
    assert diffs[0].startswith("setting speed: stored ")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_compare.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan.compare'`.

- [ ] **Step 3: Write the implementation**

`src/reap/scan/compare.py`:

```python
"""Comparing a scan with the stored list (docs/topics/scanning.md#the-app-scan)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from reap.appdata import FileFact, Scan, Setting, StoredList


@dataclass
class Report:
    app: str
    release: str
    commit: str
    against: str | None
    settings: int = 0
    files: int = 0
    problems: list[str] = field(default_factory=list)
    broken: list[str] = field(default_factory=list)
    new: list[str] = field(default_factory=list)
    gone: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return bool(self.problems or self.broken)

    def render(self) -> str:
        against = f"the stored list ({self.against})" if self.against else "no stored list"
        lines = [f"{self.app} {self.release} ({self.commit[:7]}) against {against}"]
        for title, items in (
            ("Scanner problem", self.problems),
            ("Broken", self.broken),
            ("New", self.new),
            ("Gone", self.gone),
            ("Changed", self.changed),
        ):
            if items:
                lines.append(f"  {title} ({len(items)}):")
                lines += [f"    {item}" for item in items]
        if len(lines) == 1:
            if self.against is None:
                lines.append(
                    f"  No stored list yet: {_count(self.settings, 'setting')} in {_count(self.files, 'file')}. "
                    "Accept to store them."
                )
            else:
                lines.append("  No change.")
        return "\n".join(lines)


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _diff(before: Setting, after: Setting) -> str:
    return ", ".join(
        f"{name} {getattr(before, name)} -> {getattr(after, name)}"
        for name in ("file", "type", "default", "allowed")
        if getattr(before, name) != getattr(after, name)
    )


def _without_where(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: item for key, item in value.items() if key != "where"}
    return value


def _file_view(file: FileFact) -> str:
    """A file as the report shows it, without line numbers: format, roots, and what can change its location."""
    view = f"{file.format} {list(file.roots)}"
    if file.set_by:
        view += f" set by {[_without_where(entry) for entry in file.set_by]}"
    return view


def compare(app: str, release: str, commit: str, stored: StoredList | None, scan: Scan, uses: set[tuple[str, str]]) -> Report:
    """What changed between the stored list and a new scan. Lines that moved don't count, and a gone key that a
    mapping uses is Broken."""
    if stored is None:
        return Report(app, release, commit, None, settings=len(scan.settings), files=len(scan.files))
    report = Report(app, release, commit, stored.release)
    old = stored.scan
    for key in sorted(scan.settings.keys() - old.settings.keys()):
        report.new.append(f"setting {key} ({scan.settings[key].where})")
    for key in sorted(old.settings.keys() - scan.settings.keys()):
        line = f"setting {key} (was {old.settings[key].where})"
        if (old.settings[key].file, key) in uses:
            report.broken.append(f"{line}: a mapping uses it")
        else:
            report.gone.append(line)
    for key in sorted(old.settings.keys() & scan.settings.keys()):
        before, after = old.settings[key], scan.settings[key]
        if _diff(before, after):
            report.changed.append(f"setting {key}: {_diff(before, after)} ({after.where})")
    for name in sorted(scan.files.keys() - old.files.keys()):
        report.new.append(f"file {name} ({scan.files[name].where})")
    for name in sorted(old.files.keys() - scan.files.keys()):
        report.gone.append(f"file {name} (was {old.files[name].where})")
    for name in sorted(old.files.keys() & scan.files.keys()):
        before, after = old.files[name], scan.files[name]
        if _file_view(before) != _file_view(after):
            report.changed.append(f"file {name}: {_file_view(before)} -> {_file_view(after)} ({after.where})")
    for fact in sorted(old.facts.keys() | scan.facts.keys()):
        before, after = _without_where(old.facts.get(fact)), _without_where(scan.facts.get(fact))
        if before != after:
            report.changed.append(f"fact {fact}: {before} -> {after}")
    return report


def reproduce(stored: StoredList, scan: Scan) -> list[str]:
    """Every way a scan of the reviewed commit differs from the stored list, line numbers included."""
    old = stored.scan
    diffs = [
        f"setting {key}: stored {old.settings.get(key)}, scanned {scan.settings.get(key)}"
        for key in sorted(old.settings.keys() | scan.settings.keys())
        if old.settings.get(key) != scan.settings.get(key)
    ]
    diffs += [
        f"file {name}: stored {old.files.get(name)}, scanned {scan.files.get(name)}"
        for name in sorted(old.files.keys() | scan.files.keys())
        if old.files.get(name) != scan.files.get(name)
    ]
    if old.facts != scan.facts:
        diffs.append(f"facts: stored {old.facts}, scanned {scan.facts}")
    return diffs
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_compare.py -v`
Expected: 8 passed.

- [ ] **Step 5: Add the module to `docs/architecture.md`**

In the Modules table, after the `scan/apps/` row, add:

```markdown
| `scan/compare.py` | comparing a scan with the stored list (New, Gone, Changed, Broken), checking that a reviewed scan reproduces it, and the report | [scanning.md](topics/scanning.md#the-app-scan) |
```

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/compare.py tests/test_scan_compare.py docs/architecture.md
git commit -m "feat: compare a scan with the stored list"
```

---

### Task 5: The `reap-scan apps` command line

**Files:**
- Create: `src/reap/scan/cli.py`
- Create: `src/reap/scan/__main__.py`
- Create: `tests/test_scan_cli.py`
- Modify: `pyproject.toml` (the `reap-scan` script)
- Modify: `docs/architecture.md` (the Modules table)

**Interfaces:**
- Consumes:
  - from Task 1: `reap.appdata` (`load_stored`, `load_mapping`, `save_stored`, `save_reviewed`,
    `StoredList`, `Reviewed`, `data_dir`);
  - from Task 2: `GitCache`, `tag_release`;
  - from Task 3: `SCANNERS`;
  - from Task 4: `Report`, `compare`, `reproduce`.
- Produces:
  - `reap.scan.cli.main(argv=None, *, out=None, err=None, cache=None, scanners=None, data=None) -> int`.
    `cache` is any object with `tags`, `fetch` and `read` like `GitCache`'s; `scanners` replaces
    `SCANNERS`; and `data` is the folder holding `apps/`, for tests. Without `data`, reap-scan writes into
    the source checkout at or above the current folder (or `--repo`), never into an installed package.
  - `python -m reap.scan`, and the console script `reap-scan`.

- [ ] **Step 1: Write the failing tests**

`tests/test_scan_cli.py`:

```python
import io
import types

from reap.appdata import FileFact, Reviewed, Scan, Setting, load_mapping, load_stored
from reap.errors import ScanError
from reap.scan.cli import main
from reap.scan.release import highest_tag

URL = "https://example.invalid/app.git"


def scan_settings_txt(read):
    settings = {}
    for number, line in enumerate(read("settings.txt").splitlines(), 1):
        key, kind = line.split("=")
        settings[key] = Setting("app.cfg", kind, None, None, f"settings.txt:{number}")
    if not settings:
        raise ScanError("settings.txt: no settings found")
    files = {"app.cfg": FileFact("ini", ("app_external",), "Paths.java:1")}
    return Scan(files, settings, {"version": {"name": read("VERSION").strip(), "where": "VERSION:1"}})


FAKE = types.SimpleNamespace(SOURCE=URL, newest=lambda cache: highest_tag(cache, URL, r"v(\d+)"), scan=scan_settings_txt)
V1 = {"settings.txt": "speed=int\nturbo=bool\n", "VERSION": "1.0\n"}
V2 = {"settings.txt": "speed=int\nvsync=bool\n", "VERSION": "2.0\n"}


class FakeCache:
    """Each tag's commit is "commit-<tag>"; `releases` maps a tag to its files."""

    def __init__(self, releases):
        self.releases = releases

    def tags(self, url):
        return {tag: f"commit-{tag}" for tag in self.releases}

    def fetch(self, url, ref):
        return f"commit-{ref.removeprefix('refs/tags/')}"

    def read(self, url, commit, path):
        return self.releases[commit.removeprefix("commit-")].get(path)


def run(tmp_path, cache, *argv):
    out, err = io.StringIO(), io.StringIO()
    code = main(
        ["--workspace", str(tmp_path), *argv], out=out, err=err, cache=cache, scanners={"app": FAKE}, data=tmp_path / "data"
    )
    return code, out.getvalue(), err.getvalue()


def apps_dir(tmp_path):
    return tmp_path / "data" / "apps"


def test_scan_with_no_stored_list_asks_for_accept(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan")
    assert code == 0
    assert "app v1 (commit-) against no stored list" in out
    assert "No stored list yet: 2 settings in 1 file. Accept to store them." in out


def test_accept_stores_the_list_and_reviewed(tmp_path):
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    assert code == 0
    assert "app: accepted v1 (commit-): 2 settings" in out
    assert load_stored(apps_dir(tmp_path), "app").release == "v1"
    assert load_mapping(apps_dir(tmp_path), "app").reviewed == Reviewed("v1", "commit-v1", "1.0")


def test_scan_after_accept_reports_no_change(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app")
    assert code == 0
    assert out.endswith("No change.\n")


def test_a_new_release_reports_new_and_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "scan")
    assert code == 0
    assert "  New (1):\n    setting vsync (settings.txt:2)" in out
    assert "  Gone (1):\n    setting turbo (was settings.txt:2)" in out


def test_accept_refuses_while_a_used_key_is_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    mapping = apps_dir(tmp_path) / "app.yaml"
    mapping.write_text(
        mapping.read_text(encoding="utf-8").replace(
            "settings: {}", "settings:\n  hotkeys.menu: {route: file, file: app.cfg, key: turbo}"
        ),
        encoding="utf-8",
    )
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": V2}), "apps", "accept", "app")
    assert code == 1
    assert "Broken (1):" in out
    assert "app: not accepted while anything is Broken" in out
    assert load_stored(apps_dir(tmp_path), "app").release == "v1"


def test_a_missing_file_is_a_scanner_problem_not_everything_gone(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1, "v2": {"VERSION": "2.0\n"}}), "apps", "scan")
    assert code == 1
    assert "Scanner problem (1):" in out
    assert "settings.txt isn't in" in out
    assert "Gone" not in out


def test_reviewed_scan_reproduces(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    code, out, _err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 0
    assert "app v1: reproduces the stored list" in out


def test_reviewed_scan_that_differs_fails(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")
    changed = {"v1": {**V1, "settings.txt": "speed=int\nturbo=int\n"}}
    code, out, _err = run(tmp_path, FakeCache(changed), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "doesn't reproduce the stored list" in out
    assert "setting turbo" in out


def test_a_moved_tag_is_reported(tmp_path):
    run(tmp_path, FakeCache({"v1": V1}), "apps", "accept", "app")

    class MovedTag(FakeCache):
        def tags(self, url):
            return {"v1": "commit-elsewhere"}

    code, out, _err = run(tmp_path, MovedTag({"v1": V1}), "apps", "scan", "app", "--reviewed")
    assert code == 1
    assert "tag v1 now points at commit-, not the reviewed commit-" in out


def test_outside_a_source_checkout_is_an_error(tmp_path):
    out, err = io.StringIO(), io.StringIO()
    code = main(["--repo", str(tmp_path), "apps", "scan"], out=out, err=err, cache=FakeCache({"v1": V1}), scanners={"app": FAKE})
    assert code == 1
    assert "no reap source checkout" in err.getvalue()


def test_an_unknown_app_is_an_error(tmp_path):
    code, _out, err = run(tmp_path, FakeCache({"v1": V1}), "apps", "scan", "nope")
    assert code == 1
    assert "reap-scan: error: unknown app nope; scanners exist for: app" in err
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_scan_cli.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.scan.cli'`.

- [ ] **Step 3: Write the implementation**

`src/reap/scan/cli.py`:

```python
"""reap-scan, the maintainer command (docs/topics/scanning.md#running-it)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Callable, NoReturn, TextIO

from reap import appdata
from reap.errors import ReapError, ScanError
from reap.scan.apps import SCANNERS
from reap.scan.compare import Report, compare, reproduce
from reap.scan.gitcache import GitCache
from reap.scan.release import tag_release
from reap.workspace import Workspace

_SHOWN = 20  # differences shown when a reviewed scan doesn't reproduce its stored list


class _Parser(argparse.ArgumentParser):
    """A usage error exits 1, like every other failure."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(1, f"reap-scan: error: {message}\n")


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="reap-scan", description="Keep reap's facts about apps current. For maintainers.")
    parser.add_argument("--workspace", type=Path, default=None, help="where var/sources/ is kept (default: current directory)")
    parser.add_argument("--repo", type=Path, default=None, help="the reap source checkout to write into (default: found from the current folder)")
    parts = parser.add_subparsers(dest="part", metavar="PART")
    apps = parts.add_parser("apps", help="scan apps' source")
    actions = apps.add_subparsers(dest="action", metavar="ACTION")
    scan = actions.add_parser("scan", help="scan the newest release of each app, or the reviewed commit")
    scan.add_argument("apps", nargs="*", metavar="APP", help="apps to scan (default: every app with a scanner)")
    scan.add_argument("--reviewed", action="store_true", help="scan the reviewed commit, which must reproduce the stored list")
    accept = actions.add_parser("accept", help="store the newest scan and record it as reviewed")
    accept.add_argument("app", metavar="APP")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    out: TextIO | None = None,
    err: TextIO | None = None,
    cache: Any = None,
    scanners: dict[str, Any] | None = None,
    data: Path | None = None,
) -> int:
    out = out or sys.stdout
    err = err or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.part != "apps" or args.action is None:
        parser.print_help(out)
        return 1
    scanners = SCANNERS if scanners is None else scanners
    workspace = Workspace((args.workspace or Path.cwd()).resolve())
    cache = cache or GitCache(workspace.var / "sources")
    try:
        apps_dir = (Path(data) if data else _checkout_data(args.repo or Path.cwd())) / "apps"
        if args.action == "accept":
            return _accept(args.app, scanners, cache, apps_dir, out)
        return _scan(args.apps or sorted(scanners), args.reviewed, scanners, cache, apps_dir, out)
    except ReapError as exc:
        print(f"reap-scan: error: {exc}", file=err)
        return 1


def _checkout_data(start: Path) -> Path:
    """src/reap/data in the reap source checkout at or above `start`. reap-scan writes into the repository,
    never into an installed package."""
    for folder in [start.resolve(), *start.resolve().parents]:
        pyproject = folder / "pyproject.toml"
        if pyproject.is_file() and 'name = "reap"' in pyproject.read_text(encoding="utf-8") and (folder / "src" / "reap" / "data").is_dir():
            return folder / "src" / "reap" / "data"
    raise ScanError(f"no reap source checkout at or above {start}; run reap-scan in one, or pass --repo")


def _scanner(scanners: dict[str, Any], name: str) -> Any:
    if name not in scanners:
        raise ScanError(f"unknown app {name}; scanners exist for: {', '.join(sorted(scanners))}")
    return scanners[name]


def _reader(cache: Any, url: str, commit: str) -> Callable[[str], str]:
    read_already: dict[str, str] = {}

    def read(path: str) -> str:
        if path not in read_already:
            text = cache.read(url, commit, path)
            if text is None:
                raise ScanError(f"{path} isn't in {url} at {commit[:7]}")
            read_already[path] = text
        return read_already[path]

    return read


def _scan(names: list[str], reviewed: bool, scanners: dict[str, Any], cache: Any, apps_dir: Path, out: TextIO) -> int:
    failed = False
    for name in names:
        scanner = _scanner(scanners, name)
        stored = appdata.load_stored(apps_dir, name)
        mapping = appdata.load_mapping(apps_dir, name)
        if reviewed:
            failed |= _scan_reviewed(name, scanner, cache, stored, mapping, out)
            continue
        try:
            release = scanner.newest(cache)
            commit = cache.fetch(scanner.SOURCE, release.ref)
        except ScanError as exc:
            print(f"{name}: couldn't fetch its source: {exc}", file=out)
            failed = True
            continue
        try:
            scan = scanner.scan(_reader(cache, scanner.SOURCE, commit))
        except ScanError as exc:
            report = Report(name, release.name, commit, stored.release if stored else None)
            report.problems.append(str(exc))
        else:
            report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set())
        print(report.render(), file=out)
        failed |= report.failed
    return 1 if failed else 0


def _scan_reviewed(name: str, scanner: Any, cache: Any, stored: Any, mapping: Any, out: TextIO) -> bool:
    """True when the reviewed commit's scan doesn't reproduce the stored list, or can't be made."""
    if stored is None or mapping is None or mapping.reviewed is None:
        print(f"{name}: nothing reviewed yet; run `reap-scan apps accept {name}` first", file=out)
        return True
    if stored.commit != mapping.reviewed.commit:
        print(f"{name}: the stored list is from {stored.commit[:7]}, but the mapping reviewed {mapping.reviewed.commit[:7]}", file=out)
        return True
    release = tag_release(cache, scanner.SOURCE, mapping.reviewed.release)
    if release.commit != mapping.reviewed.commit:
        print(f"{name}: tag {release.name} now points at {release.commit[:7]}, not the reviewed {mapping.reviewed.commit[:7]}", file=out)
        return True
    commit = cache.fetch(scanner.SOURCE, release.ref)
    diffs = reproduce(stored, scanner.scan(_reader(cache, scanner.SOURCE, commit)))
    if not diffs:
        print(f"{name} {release.name}: reproduces the stored list", file=out)
        return False
    print(f"{name} {release.name}: the scan doesn't reproduce the stored list, so the scanner has changed:", file=out)
    for diff in diffs[:_SHOWN]:
        print(f"  {diff}", file=out)
    if len(diffs) > _SHOWN:
        print(f"  ... and {len(diffs) - _SHOWN} more", file=out)
    return True


def _accept(name: str, scanners: dict[str, Any], cache: Any, apps_dir: Path, out: TextIO) -> int:
    scanner = _scanner(scanners, name)
    stored = appdata.load_stored(apps_dir, name)
    mapping = appdata.load_mapping(apps_dir, name)
    release = scanner.newest(cache)
    commit = cache.fetch(scanner.SOURCE, release.ref)
    scan = scanner.scan(_reader(cache, scanner.SOURCE, commit))
    report = compare(name, release.name, commit, stored, scan, mapping.uses() if mapping else set())
    if report.failed:
        print(report.render(), file=out)
        print(f"{name}: not accepted while anything is Broken", file=out)
        return 1
    version = scan.facts.get("version", {}).get("name")
    if not isinstance(version, str):
        raise ScanError(f"{name}: the scanner found no version name")
    appdata.save_stored(apps_dir, appdata.StoredList(name, release.name, scanner.SOURCE, commit, scan))
    appdata.save_reviewed(apps_dir, name, appdata.Reviewed(release.name, commit, version))
    print(f"{name}: accepted {release.name} ({commit[:7]}): {len(scan.settings)} settings", file=out)
    return 0
```

`src/reap/scan/__main__.py`:

```python
"""`python -m reap.scan`, which calls reap.scan.cli."""

from reap.scan.cli import main

raise SystemExit(main())
```

In `pyproject.toml`, under `[project.scripts]`, add a line after `reap = "reap.cli:main"`:

```toml
reap-scan = "reap.scan.cli:main"
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_scan_cli.py -v`
Expected: 11 passed.

- [ ] **Step 5: Check the entry points**

Run: `uv run python -m reap.scan --help`
Expected: usage for `reap-scan` with the part `apps`, exit 0.

Run: `uv sync && uv run reap-scan apps --help`
Expected: usage listing `scan` and `accept`, exit 0.

- [ ] **Step 6: Add the modules to `docs/architecture.md`**

In the Modules table, after the `scan/compare.py` row, add:

```markdown
| `scan/cli.py`, `scan/__main__.py` | `reap-scan apps scan` and `accept`, and `python -m reap.scan` | [scanning.md](topics/scanning.md#running-it) |
```

- [ ] **Step 7: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass.

- [ ] **Step 8: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/scan/cli.py src/reap/scan/__main__.py tests/test_scan_cli.py pyproject.toml docs/architecture.md
git commit -m "feat: reap-scan apps scan and accept"
```

---

### Task 6: Store RetroArch's list

This is the scanner's first real run. It fetches RetroArch's source from GitHub, so it needs the network.

**Files:**
- Create (generated by `accept`): `src/reap/data/apps/retroarch.keys.json`
- Create (generated by `accept`): `src/reap/data/apps/retroarch.yaml`
- Modify: `docs/architecture.md` (the Modules table)
- Modify: the implementer's task file, for the comparison with the earlier facts

**Interfaces:**
- Consumes: everything from Tasks 1–5.
- Produces: RetroArch's stored list and mapping, which impl-07 (raw-key validation) and phase 3 (the
  mapping lines) build on.

- [ ] **Step 1: Scan RetroArch**

Run: `uv run python -m reap.scan apps scan retroarch`
Expected, for v1.22.2:

```text
retroarch v1.22.2 (69a4f0e) against no stored list
  No stored list yet: 3450 settings in 1 file. Accept to store them.
```

That adds up as:

- 793 `SETTING_*` keys;
- 36 binds × 16 players × 4 forms;
- 58 hotkeys × 4 forms;
- (5 per-player + 2 per-port families) × 16;
- 9 keys read or written by name.

This plan's code gave exactly that when it was run against v1.22.2 while writing the plan. If RetroArch
has tagged a newer release since, the release and the numbers differ: record what you got in the task
file.

A failure here is a scanner problem with the real source. Fix the scanner and its test on a made-up tree
in the new shape, then rerun. If one round of fixing doesn't settle it, stop and report what's unknown.

- [ ] **Step 2: Compare with the earlier facts**

The user's earlier work recorded 4,352 RetroArch settings, in
`retro-emulation-scripts/discovered/apps/retroarch.json`, a file the user named for this purpose. Compare
the two lists by key family with a short script in your scratch folder, not in the repo:

- group `input_player<N>_*` keys by suffix;
- group hotkey keys by form;
- group `*_p<N>` keys by name;
- put everything else in one group.

Then write in the task file how many keys each group has on each side, and why each group differs. These
are the expected differences, to check rather than assume:

Only in the earlier data, 1,652 keys:

- **`_btn_label` and `_axis_label` keys:** 1,152 for players and 116 for hotkeys. Check whether
  `configuration.c` reads or writes any `*_label` key for `retroarch.cfg`.
- **Remap-file keys, attributed to `retroarch.cfg`:** `input_player<N>_btn_*` and
  `input_player<N>_stk_*`, 384 of them. They belong to remap files (`config_load_remap`,
  `input_remapping_*`).

Only in the scan, 750 keys:

- **The keyboard bind keys:** `input_player<N>_<base>` with no suffix (576) and `input_<base>` for the
  hotkeys (58). `input_config_save_keybinds_user` writes them.
- **The per-player keys:** `input_player<N>_joypad_index` and four more suffixes, 80 keys. And two
  per-port families, `input_device_p<N>` and `network_remote_enable_user_p<N>`, 32 keys.
- **Four keys written by name in `video_driver_save_settings`:** `current_resolution_id`,
  `flicker_filter_index`, `gamma_correction` and `soft_filter_index`.

That's 4,352 − 1,652 + 750 = 3,450. A dry run of this plan's code against v1.22.2, while the plan was
written, found exactly these differences. Every other earlier key is in the scan.

If a group differs in a way that shows the scanner missing real `retroarch.cfg` keys, fix the scanner
before accepting.

- [ ] **Step 3: Accept**

Run: `uv run python -m reap.scan apps accept retroarch`
Expected: `retroarch: accepted v1.22.2 (69a4f0e): 3450 settings`. `src/reap/data/apps/retroarch.keys.json`
and `retroarch.yaml` now exist. The mapping holds the `reviewed` line and `settings: {}`. Its routes are
phase 3's work, with the user.

- [ ] **Step 4: Check that the scan is deterministic**

Run: `uv run python -m reap.scan apps scan retroarch --reviewed`
Expected: `retroarch v1.22.2: reproduces the stored list`.

Run: `uv run python -m reap.scan apps scan retroarch`
Expected: the report ends with `No change.`

- [ ] **Step 5: Add the data files to `docs/architecture.md`**

In the Modules table, after the `data/defaults.yaml` row, add:

```markdown
| `data/apps/<app>.keys.json`, `data/apps/<app>.yaml` | each app's stored list (generated by `reap-scan apps accept`) and its mapping | [scanning.md](topics/scanning.md#the-two-files-for-each-app) |
```

- [ ] **Step 6: Run the whole suite on both Pythons**

Run: `uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q`
Expected: both pass. The data files don't change any test, because nothing reads them yet.

- [ ] **Step 7: Commit on the branch (authorized in Global Constraints, Git)**

```bash
git add src/reap/data/apps/retroarch.keys.json src/reap/data/apps/retroarch.yaml docs/architecture.md
git commit -m "feat: RetroArch's stored list, from v1.22.2"
```

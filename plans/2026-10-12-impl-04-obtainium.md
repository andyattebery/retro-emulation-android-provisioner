# Obtainium Hand-off Implementation Plan

**Status:** done 2026-10-14, on branch `impl-04-obtainium` from `main` `b3d1bdb` (7 commits, `b3d1bdb..e4d290e`). Merged into `main` at `17ddec3`, a merge commit because `main` had moved on (two doc conflicts, resolved). Tasks 1 and 2 are done (`917ea9a`, `766f260`, both reviews clean). The final review's fix is done (`9e76411`, `4601518`, re-review clean). Task 3 ran on the Thor: the dual-screen pack (69 apps) imported, though Continue needed a second press, and a second `plan` listed nothing. Check 4's answer: Obtainium shows RetroArch, with its placeholder id, as "Not Installed" until one Install tap. Recorded in `78c3fc2`, with `428fce8` (reap says "Tap Continue") and `e4d290e` (review fixes). The suite gives 388 passed, 2 skipped on 3.13 and 3.11. The code departs from this plan in the rulings in `tasks/2026-10-13-impl-04-run.md`. Notable: the staged script line ends with ` 2>&1`; the step records through `DeviceState.record_obtainium_import`; `tests/test_cores_commands.py`'s lost-device test gains the import step's FAIL line. On the user's word ("do 1"), the pack is sent again when the tag, the variant or Obtainium's `firstInstallTime` changes, not only the tag, and `plan` gives the reason (spec.md feature 8 changed first).

> **How to run this plan:** with superpowers:subagent-driven-development, one fresh Opus subagent per task, on branch `impl-04-obtainium` created from `main` in a worktree (superpowers:using-git-worktrees). impl-03 is merged into `main` and its branch is gone (2026-10-13). The user's choice, 2026-10-12: "impl-02, impl-03, impl-04 should be changed to be executed by sub agents and in branches". Steps use checkbox (`- [ ]`) syntax for tracking.
>
> `plans/` is tracked (since `54d8db6`), so the worktree has this file as of its branch point. A worktree session can't write to the main checkout, so edits made to this plan during the run go in the worktree's copy, uncommitted, and are copied to the main checkout when the run ends. The skill reads the task texts from the main checkout's copy (the same text): its workspace is keyed to the path it was first given. The worktree's directory, `.claude/worktrees/`, is ignored by `.git/info/exclude`, so `.gitignore` needs no change. Before the worktree is removed, copy every file in its `tasks/` and `plans/` that isn't committed to the main checkout, then ask the user before removing it.
>
> **Task 3 is a device step,** so no subagent runs it. After Task 2's review, the main session runs Task 3 with the user: say what to look for, wait for their "ready", run only that step, then ask what they saw. A fix it needs is one more commit on the branch.
>
> Rewritten 2026-10-13. The user dropped the import set, the id rewriting, the split links and the SHA-256 check of Obtainium's APK: "the pack gets updated and the only way to update it is to re-import the whole pack".

**Goal:** After installing apps, send Obtainium the whole pack for the device's variant, every entry exactly as published, as one `obtainium://apps/` link. Record the pack tag sent, and send again only when the tag changes or on `--reimport`.

**Architecture:**
- **The link:** `parse_pack` keeps the pack's `apps` list as published (`Pack.published`). `reap.obtainium.link` encodes it as one link.
- **Sending:** the link (110,773 bytes for v7.19.0 standard) is over adb's command-length limit, so `am start` runs from a one-line script staged in `/data/local/tmp/reap/`, which is then deleted. This is how check 6 sent it on the Nova (`docs/topics/devices.md#results`).
- **Step:** the import is the last step of the pipeline (`docs/architecture.md#steps`). Its `Outcome` is pending, so `apply` exits 2: the import waits on a tap reap can't see.
- **Change detection:** the state records the pack tag sent (`obtainium_import`).

**Tech Stack:** Python ≥3.11 standard library (`json`, `urllib.parse`, `tempfile`), pytest.

**Spec:** `docs/spec.md` features 8 and 9. The mechanism is in `docs/topics/obtainium.md#import`; ordering and state are in `docs/topics/install.md`; exit codes are in `docs/topics/cli.md#exit-codes`. Code layout and the step contract are in `docs/architecture.md`.

**Prerequisite:** impl-03 is complete. This plan adds one step: it registers `ObtainiumImportStep` in `pipeline.default_steps` and adds `--reimport` to the `apply` parser. It also adds `Pack.published`, removes the apps step's verifier hook (only the dropped SHA-256 check was to use it), and gives impl-02's command-test device the three adb commands the import sends.

## Global Constraints

- **What is sent:** every item of the pack's `apps` list, exactly as published, in one link. That includes entries `parse_pack` skips, such as one without an id. Nothing is edited, added, removed or split (`docs/topics/obtainium.md#what-reap-sends`).
- **Staging:** the script is staged only at `/data/local/tmp/reap/obtainium-import.sh`, and a `finally` deletes it whether pushing or running it failed. It is written as bytes ending in `\n`, so Windows doesn't add a `\r` to the link.
- **Sent or not:** "Activity not started, its current task has been brought to the front" means sent: Obtainium was already open, and the link was delivered anyway (check 6). Only a non-zero exit or a line starting with `Error` means not sent, and then nothing is recorded.
- **Honest output:** reap never claims the import happened. The output says the user must tap Import, and that reap can't check it.
- **Layers:** `reap.obtainium` is at layer 5 of `docs/architecture.md#layers`, so it imports only units at layers 0–4, `reap.install` included. In particular it never imports `reap.cores`, which shares its layer. `tests/test_architecture.py` checks it.
- **Git:** work on branch `impl-04-obtainium`, not `main`. Each implementer subagent (Opus) commits its own work on that branch without asking. The user's words: "sub agents should commit on their own in this repo and don't prompt me". Quote them in each implementer's brief. Merging into `main` needs the user's word, and "merge" means the merge only: not a push, and not removing the branch or the worktree. Pushing or opening a PR also needs the user's word.

## Review Focus

1. **A second `apply` with the same pack tag.** It must not send again, which would mean another dialog. A new tag must. Test in Task 2, `test_sent_again_only_when_the_tag_changes`.
2. **`am start` when Obtainium is already open.** "brought to the front" is success; an `Error` line isn't, and records nothing. Tests: Task 1, `test_only_an_error_line_means_not_sent`; Task 2, `test_an_error_from_am_start_fails_and_records_nothing`.
3. **The staged script when running it fails.** It is still deleted. Test in Task 1, `test_the_script_is_deleted_when_running_it_fails`.
4. **`apps.obtainium.install: false`.** With Obtainium already on the device, the pack still goes out. Without it, the import is skipped with a note, not a failure. Tests in Task 2, `test_obtainium_already_installed_still_gets_the_pack` and `test_without_obtainium_the_import_is_skipped_with_a_note`.

---

### Task 1: The link, and sending it

**Files:**
- Modify: `src/reap/pack/model.py` (`Pack.published`)
- Create: `src/reap/obtainium/__init__.py` (empty)
- Create: `src/reap/obtainium/link.py`
- Create: `tests/test_obtainium_link.py`

**Interfaces:**
- Consumes: `DeviceLike` (impl-01); `parse_pack` (impl-02).
- Produces:
  - `Pack.published: tuple`, the pack's `apps` list exactly as published. It isn't part of `Pack`'s equality.
  - `reap.obtainium.link.pack_link(apps) -> str`, giving `obtainium://apps/<percent-encoded compact JSON array>`
  - `reap.obtainium.link.send(device, link) -> str | None`: `None` when the link was delivered, else the `Error` line `am start` printed. It raises `DeviceError` when adb fails or `am start` exits non-zero.
  - `reap.obtainium.link.STAGING`, `SCRIPT`

- [x] **Step 1: Write the failing tests**

`tests/test_obtainium_link.py`:

```python
import json
from urllib.parse import unquote

import pytest

from reap.errors import DeviceError
from reap.obtainium.link import SCRIPT, pack_link, send
from reap.pack.model import parse_pack
from tests.fakes import FakeDevice

APPS = [
    {"id": "487343354", "url": "https://buildbot.libretro.com/stable", "name": "RetroArch (AArch64)",
     "additionalSettings": json.dumps({"sortMethodChoice": "date"})},
    {"url": "https://github.com/x/no-id", "name": "No Id, which parse_pack skips"},
    {"id": "org.example", "url": "https://example.org/", "name": "It's \"quoted\"; ünicode $(x) & more"},
]
LINK = "obtainium://apps/%5B%5D"


def test_the_link_holds_every_entry_exactly_as_published():
    pack = parse_pack({"apps": APPS, "settings": {"buryNonInstalled": True}}, "v7.19.0", "standard")
    link = pack_link(pack.published)
    assert link.startswith("obtainium://apps/")
    assert json.loads(unquote(link[len("obtainium://apps/"):])) == APPS
    assert not set(link) & set("'\" ;&|<>$`\\\n")


def device(am_start):
    dev = FakeDevice()
    dev.on("mkdir -p", lambda c: "")
    dev.on("rm -f", lambda c: "")
    dev.on("sh ", am_start)
    return dev


def test_send_runs_a_staged_script_then_deletes_it():
    dev = device(lambda c: "Starting: Intent { act=android.intent.action.VIEW }\n")
    assert send(dev, LINK) is None
    assert dev.pushed[SCRIPT] == f"am start -a android.intent.action.VIEW -d '{LINK}'\n".encode()
    assert dev.commands == ["mkdir -p /data/local/tmp/reap", f"sh {SCRIPT}", f"rm -f {SCRIPT}"]


@pytest.mark.parametrize("output, error", [
    # Obtainium already open (check 6, the Nova, 2026-10-13): exit 0, and the link is delivered anyway.
    ("Starting: Intent { ... }\nActivity not started, its current task has been brought to the front\n", None),
    ("Starting: Intent { ... }\nError: Activity not started, unable to resolve Intent { ... }\n",
     "Error: Activity not started, unable to resolve Intent { ... }"),
], ids=["brought-to-front", "error"])
def test_only_an_error_line_means_not_sent(output, error):
    assert send(device(lambda c: output), LINK) == error


def test_the_script_is_deleted_when_running_it_fails():
    def fails(command):
        raise DeviceError(f"FAKE1: `{command}` failed: exit 1")

    dev = device(fails)
    with pytest.raises(DeviceError):
        send(dev, LINK)
    assert dev.commands[-1] == f"rm -f {SCRIPT}"
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_obtainium_link.py -v`
Expected: FAIL during collection with `ModuleNotFoundError: No module named 'reap.obtainium'`.

- [x] **Step 3: Write the implementation**

In `src/reap/pack/model.py`, import `field` (`from dataclasses import dataclass, field`), add the field to `Pack`, and fill it in `parse_pack`:

```python
@dataclass(frozen=True)
class Pack:
    tag: str
    variant: str
    entries: tuple[PackEntry, ...]
    skipped: tuple[str, ...] = ()  # one line for each entry without an id, which no app can name
    # The `apps` list exactly as published, every item, for the Obtainium import (docs/topics/obtainium.md#what-reap-sends).
    published: tuple[Any, ...] = field(default=(), compare=False, repr=False)
```

The last line of `parse_pack` becomes:

```python
    return Pack(tag, variant, tuple(entries), tuple(skipped), tuple(data.get("apps", [])))
```

`src/reap/obtainium/__init__.py`: an empty file.

`src/reap/obtainium/link.py`:

```python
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
    """Every entry as published, as compact JSON, percent-encoded as one path segment. With safe="" the link
    holds only unreserved characters and %XX, so it is safe inside single quotes."""
    return PREFIX + quote(json.dumps(list(apps), separators=(",", ":")), safe="")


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
            # as part of the link.
            script.write_bytes(f"am start -a android.intent.action.VIEW -d '{link}'\n".encode("ascii"))
            device.push(script, SCRIPT)
        output = device.shell(f"sh {SCRIPT}")
    finally:
        device.shell(f"rm -f {SCRIPT}")
    # "Activity not started, its current task has been brought to the front" isn't an error: Obtainium was
    # already open, and the link is delivered anyway (docs/topics/devices.md#results, check 6).
    return next((line for line in output.splitlines() if line.startswith("Error")), None)
```

- [x] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/test_obtainium_link.py tests/test_pack_model.py -v`
Expected: every test passes; `tests/test_obtainium_link.py` has 5.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap/pack/model.py src/reap/obtainium tests/test_obtainium_link.py
git commit -m "feat: the pack as one Obtainium link, sent from a staged script"
```

---

### Task 2: The Obtainium import step

**Files:**
- Create: `src/reap/obtainium/step.py`
- Modify: `src/reap/pipeline.py` (add the import step to `default_steps`)
- Modify: `src/reap/commands/plan_apply.py` (`--reimport` on `apply`)
- Modify: `src/reap/install/step.py` (remove the verifier hook)
- Modify: `tests/test_plan_apply_commands.py` (impl-02's tests: the device now receives the import)
- Create: `tests/test_obtainium_commands.py`

**Interfaces:**
- Consumes:
  - Task 1;
  - the step contract (`reap.run`: `DeviceRun`, `StepPlan`, `Outcome`) and `reap.state.now`;
  - the apps step's plan, `earlier["apps"].data`, an `AppsPlan` (`reap.install.step`), with `installed_after(installed)`;
  - `run.installed`, which the pipeline re-reads before this step's apply;
  - `run.values["obtainium"]["import"]` and `run.values["apps"]["obtainium"]["package"]` (`src/reap/data/defaults.yaml`).
- Produces:
  - `reap.obtainium.step.ObtainiumImportStep(reimport=False)`. Its `StepPlan.data` is the link when the import is due, otherwise `None`.
  - the `default_steps` order becomes apps, grants, cores, obtainium import;
  - `reap apply --reimport`;
  - `AppsStep(http)` with no `verifiers` argument.

`run_apply` already exits 2 when any `Outcome` is pending, so the exit code needs no change here.

- [x] **Step 1: Write the failing tests**

`tests/test_obtainium_commands.py`:

```python
import io
import json
from urllib.parse import unquote

from reap import cli
from reap.obtainium.link import SCRIPT
from reap.pack.fetch import PACK_API
from reap.state import DeviceState
from tests.apkbuild import make_apk
from tests.fakenet import FakeWeb, Page
from tests.fakes import FakeAdb, InstallingDevice

OBT = "https://github.com/ImranR98/Obtainium/releases/download/v1.6.17/app-arm64-v8a-release.apk"
PSP_PAGE = "https://www.ppsspp.example/download/"
APPS = [  # one app reap installs, one it doesn't, one track-only
    {"id": "org.ppsspp.ppsspp", "url": PSP_PAGE, "name": "PPSSPP", "overrideSource": "HTML", "preferredApkIndex": 0,
     "additionalSettings": json.dumps({"sortMethodChoice": "date", "customLinkFilterRegex": r"ppsspp\.apk$"})},
    {"id": "487343354", "url": "https://buildbot.example/stable/", "name": "RetroArch (AArch64)", "overrideSource": "HTML"},
    {"id": "904332840", "url": "https://github.com/RJNY/Obtainium-Emulation-Pack", "name": "Obtainium Emulation Pack",
     "overrideSource": "GitHub", "additionalSettings": json.dumps({"trackOnly": True})},
]
CONFIG = "systems:\n  sony_playstation_portable: {enabled: true}\n"
NO_OBTAINIUM = CONFIG + "apps:\n  obtainium: {install: false}\n"


def web(tag="v7.19.0"):
    releases = [{"tag_name": "v1.6.17", "name": "v1.6.17", "published_at": "2026-09-13T00:00:00Z", "prerelease": False,
                 "draft": False, "assets": [{"name": "app-arm64-v8a-release.apk", "browser_download_url": OBT}]}]
    return FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": tag, "assets": [
            {"name": f"obtainium-emulation-pack-{tag}.json", "browser_download_url": "https://dl.example/pack.json"}]}),
        "https://dl.example/pack.json": json.dumps({"apps": APPS, "settings": {}}),
        PSP_PAGE: '<a href="/files/1_19_3/ppsspp.apk">dl</a>',
        "https://www.ppsspp.example/files/1_19_3/ppsspp.apk": Page(make_apk("org.ppsspp.ppsspp", 7)),
        "https://api.github.com/repos/ImranR98/Obtainium/releases?per_page=100": json.dumps(releases),
        OBT: Page(make_apk("dev.imranr.obtainium", 3)),
    })


def device(**packages):
    dev = InstallingDevice(packages=packages)
    for prefix in ("appops set", "mkdir -p", "rm -f"):
        dev.on(prefix, lambda c: "")
    dev.on("appops get", lambda c: "REQUEST_INSTALL_PACKAGES: allow\n")
    dev.on("sh ", lambda c: "Starting: Intent { act=android.intent.action.VIEW }\n")
    return dev


def run(tmp_path, args, dev, w, config=CONFIG):
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    out = io.StringIO()
    code = cli.main(["--workspace", str(tmp_path), *args], adb=FakeAdb([dev]), out=out, http=w, ask=lambda q: True)
    return code, out.getvalue()


def sent(dev):
    """The apps in the link of the script reap pushed, or None if it pushed none."""
    script = dev.pushed.get(SCRIPT)
    if script is None:
        return None
    link = script.decode().split("-d '")[1].split("'")[0]
    return json.loads(unquote(link[len("obtainium://apps/"):]))


def recorded(tmp_path):
    return DeviceState.load(tmp_path / "var" / "devices" / "THOR0001" / "state.json").data["obtainium_import"]


def test_apply_sends_the_whole_pack_as_published_and_exits_2(tmp_path):
    dev = device()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 2, text
    assert sent(dev) == APPS
    assert dev.commands[-2:] == [f"sh {SCRIPT}", f"rm -f {SCRIPT}"]
    assert "sent pack v7.19.0 to Obtainium. Tap Import on the device; reap can't check that you did." in text
    assert recorded(tmp_path)["tag"] == "v7.19.0"


def test_sent_again_only_when_the_tag_changes(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert (code, sent(dev)) == (0, None), text
    code, _ = run(tmp_path, ["apply", "--yes"], dev, web(tag="v7.20.0"))
    assert (code, sent(dev)) == (2, APPS)
    assert recorded(tmp_path)["tag"] == "v7.20.0"


def test_reimport_sends_the_same_tag_again(tmp_path):
    dev = device()
    run(tmp_path, ["apply", "--yes"], dev, web())
    dev.pushed.clear()
    code, _ = run(tmp_path, ["apply", "--yes", "--reimport"], dev, web())
    assert (code, sent(dev)) == (2, APPS)


def test_without_obtainium_the_import_is_skipped_with_a_note(tmp_path):
    code, text = run(tmp_path, ["plan"], device(), web(), config=NO_OBTAINIUM)
    assert code == 2  # PPSSPP is still to install
    assert "Obtainium import skipped: Obtainium is not installed" in text


def test_obtainium_already_installed_still_gets_the_pack(tmp_path):
    dev = device(**{"dev.imranr.obtainium": 3})
    code, _ = run(tmp_path, ["apply", "--yes"], dev, web(), config=NO_OBTAINIUM)
    assert (code, sent(dev)) == (2, APPS)


def test_an_error_from_am_start_fails_and_records_nothing(tmp_path):
    dev = device()
    dev.on(f"sh {SCRIPT}", lambda c: "Error: Activity not started, unable to resolve Intent { ... }\n")
    code, text = run(tmp_path, ["apply", "--yes"], dev, web())
    assert code == 1
    assert "FAIL  obtainium import: Error: Activity not started, unable to resolve Intent" in text
    assert recorded(tmp_path) is None
```

- [x] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_obtainium_commands.py -v`
Expected: 6 failed. No import is sent, and `--reimport` is unknown.

- [x] **Step 3: Write the implementation**

`src/reap/obtainium/step.py`:

```python
"""The Obtainium import step (docs/topics/obtainium.md#import, docs/architecture.md#steps)."""

from __future__ import annotations

from reap.install.step import AppsPlan
from reap.obtainium.link import pack_link, send
from reap.run import DeviceRun, Outcome, StepPlan
from reap.state import now

SKIPPED = "Obtainium import skipped: Obtainium is not installed"


class ObtainiumImportStep:
    name = "obtainium import"

    def __init__(self, reimport: bool = False):
        self._reimport = reimport

    def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
        if not run.values["obtainium"]["import"]:
            return StepPlan(self.name)
        apps: AppsPlan = earlier["apps"].data
        if run.values["apps"]["obtainium"]["package"] not in apps.installed_after(run.installed):
            return StepPlan(self.name, notes=[SKIPPED])
        sent = run.state.data.get("obtainium_import") or {}
        if sent.get("tag") == run.pack.tag and not self._reimport:
            return StepPlan(self.name)
        line = f"  {'import':<16} pack {run.pack.tag} ({run.pack.variant}) into Obtainium; you tap Import on the device"
        return StepPlan(self.name, data=pack_link(run.pack.published), lines=[line], changes=True)

    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
        if not plan.changes:
            return []
        if run.values["apps"]["obtainium"]["package"] not in run.installed:  # its install failed
            return [Outcome(False, "obtainium import: Obtainium isn't installed, so the pack was not sent")]
        error = send(run.device, plan.data)
        if error:
            return [Outcome(False, f"obtainium import: {error}")]
        run.state.data["obtainium_import"] = {"tag": run.pack.tag, "sent_at": now()}
        message = f"sent pack {run.pack.tag} to Obtainium. Tap Import on the device; reap can't check that you did."
        return [Outcome(True, message, pending=True)]
```

`apply_device` saves the state after each step, so the record is written without a save here. If adb fails, or `am start` exits non-zero, `send` raises `DeviceError`, the pipeline reports it as this step's failure, and nothing is recorded.

Modify `src/reap/pipeline.py`. Import the step and add it last in `default_steps`. Nothing else in the pipeline changes:

```python
from reap.obtainium.step import ObtainiumImportStep


def default_steps(ctx, args) -> list[Step]:
    """The pipeline, in docs/topics/install.md#order-of-an-apply order. The order lives here and nowhere else."""
    return [
        AppsStep(ctx.http),
        GrantsStep(),
        CoresStep(ctx.http, reinstall=getattr(args, "reinstall_cores", False)),
        ObtainiumImportStep(reimport=getattr(args, "reimport", False)),
    ]
```

Modify `src/reap/commands/plan_apply.py`. Add the flag to the apply parser:

```python
def add_apply_parser(sub) -> None:
    parser = sub.add_parser("apply", help="show the plan, ask, then carry it out")
    add_device_options(parser, allow_all=True)
    parser.add_argument("--yes", action="store_true", help="don't ask before applying")
    parser.add_argument("--reinstall-cores", action="store_true", help="sideload every needed core again")
    parser.add_argument("--reimport", action="store_true", help="send the pack to Obtainium even if its tag hasn't changed")
```

Modify `src/reap/install/step.py`. Remove the verifier hook, which only the dropped SHA-256 check was to use:
- delete the `Verifier` alias and the two comment lines above it, and drop `Callable` from the `typing` import;
- `AppsStep.__init__` becomes `def __init__(self, http: Http):`, without `self._verifiers`;
- the end of `_plan_app`, from `verify = self._verifiers.get(want.key)` on, becomes:

```python
        return decide(want, apk, path, url, run.installed, run.facts, run.values["updates"]["apps"], signers)
```

Modify `tests/test_plan_apply_commands.py` (impl-02):
- its `device()` helper must now accept the import's commands. Add, before `return dev`:

```python
    for prefix in ("mkdir -p", "rm -f"):
        dev.on(prefix, lambda c: "")
    dev.on("sh ", lambda c: "Starting: Intent { act=android.intent.action.VIEW }\n")
```

- in `test_apply_installs_and_a_second_plan_is_empty`, the first `apply` now sends the import, so its `assert code == 0` becomes `assert code == 2`. The second `plan` still expects 0, because the tag is recorded.

`test_a_failed_install_is_reported_and_not_granted` needs no change: Obtainium never got installed, so the import step reports that the pack wasn't sent, and the run still exits 1.

- [x] **Step 4: Run the whole suite**

Run: `uv run pytest -v`
Expected: every test passes, including `tests/test_architecture.py`. `reap.obtainium` imports only lower layers, and only `reap.pipeline` imports it.

- [x] **Step 5: Commit (only with authorization)**

```bash
git add src/reap tests/test_obtainium_commands.py tests/test_plan_apply_commands.py
git commit -m "feat: the Obtainium import step"
```

---

### Task 3: Try it on a real device (manual)

This answers the one question nothing else does (open check 4, `docs/topics/devices.md#open-checks`): does Obtainium match RetroArch's placeholder id `487343354` to a RetroArch that adb installed? Check 6 couldn't show it, because Obtainium had already updated RetroArch on the Nova. It is also the first run of reap's own sending code on a device.

- [x] **Step 1: Run reap on a device whose Obtainium has never installed or updated RetroArch**

For example a target model reap hasn't set up yet; the Thor also sends the larger dual-screen link. With a RetroArch system enabled in `config.yaml`, run `uv run reap apply`.
Expected:
- reap installs the apps and Obtainium, prints "sent pack <tag> to Obtainium. Tap Import on the device; reap can't check that you did.", and exits 2;
- `adb shell ls /data/local/tmp/reap/` shows no `obtainium-import.sh`;
- Obtainium shows the import dialog, after its first-run screens. Tap Import. It reports the pack's entry count;
- in Obtainium's list, note whether RetroArch shows as installed.

- [x] **Step 2: Record the result**

Record what RetroArch showed under check 4 in `docs/topics/devices.md#results`, with the device and date. If it showed as not installed, say in `docs/topics/obtainium.md#what-reap-cant-verify` that Obtainium offers to install the same build once. Commit the doc change on the branch (only with authorization).

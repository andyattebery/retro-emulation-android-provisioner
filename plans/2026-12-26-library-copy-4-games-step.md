# Library copy, piece 4: the `library games` step copies. Implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task by task.

**Status:** carried out on 2026-12-26. The code blocks are as built; what the build and the review changed afterwards is in the task file's Progress and in git.

**Goal:** `reap apply` ends by having your copy tool copy the games and then the artwork, with everything that is yours to do already on
screen, and can be stopped, resumed, and run beside.

**Architecture:** the caller in `reap.library.tool` learns to start a copy; a new module `reap.library.record` holds the record and the lock; the
steps' base class gets one method that copies whatever the step planned; `reap.pipeline` hands each step's outcomes over as it ends.

**Spec:** `plans/2026-12-25-library-copy-design.md` (row 4 of its pieces), `tasks/2026-12-26-copy-library-interface.md`,
`docs/topics/library.md` (written first; the code follows it). The decisions and their reasons are in
`tasks/2026-12-26-library-copy-4-games-step.md`.

## Global constraints

- Python 3.11 and 3.13. No new dependency. Imports only from a lower layer (`tests/test_architecture.py`).
- Tests use no network, no library machine, no real copy tool, no handheld, and never wait on a terminal. No golden or expected-output files.
- A report always has `--rsync-dry-run --json`; a copy is the same command without them. `--force` never, nothing deleted.
- What happened is read from the exit code and a new report, never from the tool's text.
- `state.json` isn't written once a copy has started.
- Commits: subject line only, no body, no trailers. Never push, merge or rebase.
- Not in this piece: the `library files` step's copy and the settings step's planning (piece 3, another branch), `library.artwork`,
  `systems.<system>.library.set`, `MediaDirectory` (piece 5).

## Pieces and flow

| unit | does |
|---|---|
| `reap.run` | `Outcome.stopped`: you pressed Ctrl-C in a step that catches it |
| `reap.state` | `save` writes only what changed, so the last step writes nothing |
| `reap.pipeline`, `reap.commands.plan_apply` | outcomes printed as each step ends; a stop ends the device and the run; a device's record is read again when its turn comes |
| `reap.library.record` (new) | `library.json` and `library.lock` |
| `reap.library.tool` | `copy`: the terminal handed over, Ctrl-C noted and left to the tool |
| `reap.library.step` | `_copy`: lock, announce, copy, ask again, record, say; the games step uses it |

```
apply_device ─► … ─► obtainium import ─► show(outcomes) ─► library games
                                                             ├─ hold the lock ── held by another run ─► "left to that one"
                                                             └─ for games, then artwork:
                                                                  "the games copy starts now: …"
                                                                  tool.copy ── the tool has the terminal; Ctrl-C ends it, not reap
                                                                  ask for a new report on that kind ── none ─► "can't ask what is left", and end
                                                                  record what is left, and the games' speed
                                                                  nothing left ─► ok · something left ─► FAIL, exit 1 · Ctrl-C ─► end the run
```

`library.json`: `{"kinds": {"<kind>": {"asked": "<ISO time>", "left": <bytes>}}, "speed": <bytes a second, or null>}`.
`library.lock`: `{"pid": <number>, "since": "<ISO time>"}`, meaningful only while the operating system says it is locked.

## Review focus

- **Ctrl-C under `ssh -t`:** no signal reaches reap; exit 130 has to be enough (`test_exit_130_is_ctrl_c_too`).
- **The library's disk goes away mid-copy:** its machine still answers with nothing to send, which must never read as done
  (`test_a_folder_the_library_lost_meanwhile_counts_as_left`, `test_no_report_to_be_had_afterwards`).
- **A killed run:** the next one must not be blocked (`test_the_lock_goes_with_a_killed_process`).
- **Exit 0 with artwork left out for room:** no success (`test_an_exit_of_0_with_something_left_is_no_success`).
- **`--all` with hours between the plan and a device's turn:** the record as it is then, not as it was (`test_apply_goes_by_the_record_as_it_is_now`).

## Task 1: Outcomes as each step ends, Ctrl-C's end of a run, and a state file written only when it changed

**Produces:** `Outcome.stopped: bool = False`; `apply_device(plan, steps, show=...) -> list[Outcome]`, `show` being given each step's outcomes as it ends; `render_outcomes(outcomes) -> str` (the header line is the command's); `DeviceState.save()` writes only a change.

- [x] **Step 1: the tests.** Apply:

`tests/test_pipeline.py`:

````diff
--- a/tests/test_pipeline.py
+++ b/tests/test_pipeline.py
@@ -16,9 +16,9 @@ from tests.fakes import FakeDevice
 class Recorder:
     """A stand-in step. `fails_in="plan"` or `"apply"` makes it raise, as a step does when adb loses the device."""
 
-    def __init__(self, name, changes=False, pending=False, problem=None, fails_in=None):
+    def __init__(self, name, changes=False, pending=False, problem=None, fails_in=None, stopped=False):
         self.name = name
-        self._changes, self._pending, self._problem, self._fails_in = changes, pending, problem, fails_in
+        self._changes, self._pending, self._problem, self._fails_in, self._stopped = changes, pending, problem, fails_in, stopped
         self.saw = None
         self.saw_at_apply = None
         self.installed_at_apply = None
@@ -35,7 +35,7 @@ class Recorder:
         self.installed_at_apply = dict(run.installed)
         if self._fails_in == "apply":
             raise DeviceError("device went away")
-        return [Outcome(True, f"{self.name} done", pending=self._pending)]
+        return [Outcome(True, f"{self.name} done", pending=self._pending, stopped=self._stopped)]
 
 
 def planned(tmp_path, monkeypatch, steps):
@@ -79,6 +79,39 @@ def test_an_apply_error_stops_the_device_and_keeps_what_was_done(tmp_path, monke
     assert steps[2].installed_at_apply is None
 
 
+def test_outcomes_are_shown_as_each_step_ends(tmp_path, monkeypatch):
+    seen = []
+    steps = [Recorder("first"), Recorder("second"), Recorder("third", fails_in="apply")]
+    plan = planned(tmp_path, monkeypatch, steps)
+    second = steps[1].apply
+    steps[1].apply = lambda *given: seen.append("second starts") or second(*given)
+    outcomes = pipeline.apply_device(plan, steps, lambda done: seen.append(done))
+    assert seen == [outcomes[:1], "second starts", outcomes[1:2], outcomes[2:]] and len(outcomes) == 3
+
+
+def test_a_step_you_stopped_ends_the_device(tmp_path, monkeypatch):
+    steps = [Recorder("first", stopped=True), Recorder("second"), Recorder("third")]
+    assert pipeline.apply_device(planned(tmp_path, monkeypatch, steps), steps) == [
+        Outcome(True, "first done", stopped=True), Outcome(False, "first: stopped, so second, third did not run")]
+    assert steps[1].installed_at_apply is None
+    [last] = [Recorder("last", stopped=True)]
+    assert pipeline.apply_device(planned(tmp_path, monkeypatch, [last]), [last]) == [Outcome(True, "last done", stopped=True)]
+
+
+def test_apply_goes_by_the_record_as_it_is_now(tmp_path, monkeypatch):
+    """Another run can have written it since this one's plan, while the device before this one copied its library."""
+    steps = [Recorder("first")]
+    plan = planned(tmp_path, monkeypatch, steps)
+    path = tmp_path / "var" / "devices" / "THOR0001" / "state.json"
+    path.parent.mkdir(parents=True)
+    path.write_text('{"cores": {"snes9x": {"build": "b"}}}', encoding="utf-8")
+    pipeline.apply_device(plan, steps)
+    assert json.loads(path.read_text(encoding="utf-8"))["cores"] == {"snes9x": {"build": "b"}}
+    path.write_text("[]", encoding="utf-8")
+    [outcome] = pipeline.apply_device(plan, steps)
+    assert not outcome.ok and "record of this device can't be read" in outcome.message
+
+
 def test_apply_passes_over_a_step_with_no_part_in_the_run(tmp_path, monkeypatch):
     steps = [Recorder("first", fails_in="apply"), Recorder("idle"), Recorder("last")]
     plan = planned(tmp_path, monkeypatch, steps)
````

`tests/test_state.py`:

````diff
--- a/tests/test_state.py
+++ b/tests/test_state.py
@@ -141,3 +141,17 @@ def test_a_write_cut_off_counts_as_typed_only_where_the_value_was(tmp_path):
     assert record.known({"x": "2", "y": "2", "z": "1"}.get, typed=False) == {"x": "2", "y": "2"}
     state.keep_options("retroarch", {"/a.opt": {"x": True, "y": False}}, "t1")  # y is typed no more, z not wanted
     assert state.options_recorded("retroarch", "t1")["/a.opt"].begun == {"x": ("1", "2", False), "y": ("1", "2", False)}
+
+
+def test_the_file_is_written_only_when_something_changed(tmp_path):
+    path = tmp_path / "S1" / "state.json"
+    state = DeviceState.load(path)
+    state.record_pack("v1")
+    state.save()
+    path.write_text("another run's", encoding="utf-8")
+    state.record_pack("v1")
+    state.save()
+    assert path.read_text(encoding="utf-8") == "another run's"
+    state.record_pack("v2")
+    state.save()
+    assert DeviceState.load(path).data["pack"] == {"tag": "v2"}
````

- [x] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_pipeline.py tests/test_state.py` fails, on what this task adds.
- [x] **Step 3: the code.** Apply:

`src/reap/run.py`:

````diff
--- a/src/reap/run.py
+++ b/src/reap/run.py
@@ -64,11 +64,13 @@ class StepPlan:
 
 @dataclass(frozen=True)
 class Outcome:
-    """One line of `reap apply` output. `pending` means it waits on the user, such as a tap reap can't see."""
+    """One line of `reap apply` output. `pending` means it waits on the user, such as a tap reap can't see. `stopped` means the
+    user pressed Ctrl-C in a step that catches it: no later step runs, and no further device."""
 
     ok: bool
     message: str
     pending: bool = False
+    stopped: bool = False
 
 
 class Step(Protocol):
````

`src/reap/state.py`:

````diff
--- a/src/reap/state.py
+++ b/src/reap/state.py
@@ -56,6 +56,7 @@ class DeviceState:
     def __init__(self, path: Path, data: dict):
         self.path = Path(path)
         self.data = data
+        self._written: str | None = None  # what the file holds, as far as this run knows
 
     @classmethod
     def load(cls, path: Path) -> DeviceState:
@@ -65,11 +66,14 @@ class DeviceState:
         data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
         if not isinstance(data, dict):
             raise ValueError("not a JSON object")
+        written = json.dumps(data, sort_keys=True)
         for section in ("pack", "obtainium_import"):
             # A file from while the pack had two files also names the variant. It's ignored and goes with the next write.
             if isinstance(data.get(section), dict):
                 data[section].pop("variant", None)
-        return cls(path, {**json.loads(json.dumps(EMPTY)), **data})
+        state = cls(path, {**json.loads(json.dumps(EMPTY)), **data})
+        state._written = written
+        return state
 
     def record_pack(self, tag: str) -> None:
         self.data["pack"] = {"tag": tag}
@@ -230,4 +234,9 @@ class DeviceState:
                 }
 
     def save(self) -> None:
-        write_json_atomic(self.path, self.data)
+        """Writes the file only where something changed since this run last read or wrote it: during the long copy of a library
+        another run may be the one that writes here (docs/topics/library.md#a-second-run-beside-the-copy)."""
+        data = json.dumps(self.data, sort_keys=True)
+        if data != self._written:
+            write_json_atomic(self.path, self.data)
+            self._written = data
````

`src/reap/pipeline.py`:

````diff
--- a/src/reap/pipeline.py
+++ b/src/reap/pipeline.py
@@ -3,6 +3,7 @@
 from __future__ import annotations
 
 import re
+from collections.abc import Callable
 from dataclasses import dataclass
 from pathlib import Path
 
@@ -86,26 +87,42 @@ def plan_device(ctx, device, facts: DeviceFacts, builtin, user, steps: list[Step
     return DevicePlan(facts, run, plans)
 
 
-def apply_device(plan: DevicePlan, steps: list[Step]) -> list[Outcome]:
-    """Each step in order. A ReapError stops this device, and what was already done is still returned."""
+def apply_device(
+    plan: DevicePlan, steps: list[Step], show: Callable[[list[Outcome]], None] = lambda outcomes: None
+) -> list[Outcome]:
+    """Each step in order, with `show` given its outcomes as it ends. A ReapError stops this device, and so does your Ctrl-C in a
+    step that catches it; what was already done is still returned."""
     run = plan.run
+    try:
+        # Another run may have written the record since the plan: hours ago, when the device before this one had a library to copy.
+        run.state = _load_state(run.state.path)
+    except ReapError as exc:
+        outcomes = [Outcome(False, str(exc))]
+        show(outcomes)
+        return outcomes
     run.state.record_pack(run.pack.tag)
     run.state.save()
     outcomes: list[Outcome] = []
     active = [step for step in steps if not plan.steps[step.name].idle]
     for index, step in enumerate(active):
         earlier = {s.name: plan.steps[s.name] for s in steps[: steps.index(step)]}  # an idle step's plan is there to read
+        rest = ", ".join(s.name for s in active[index + 1 :])
         try:
             if index:
                 # Earlier steps changed the device: each step's apply sees what is installed now.
                 run.installed = installed_packages(run.device)
-            outcomes += step.apply(run, plan.steps[step.name], earlier)
+            done = step.apply(run, plan.steps[step.name], earlier)
+            over = any(outcome.stopped for outcome in done)
+            if over and rest:
+                done = [*done, Outcome(False, f"{step.name}: stopped, so {rest} did not run")]
         except ReapError as exc:
-            rest = ", ".join(s.name for s in active[index + 1 :])
-            outcomes.append(Outcome(False, f"{step.name}: {exc}" + (f"; stopped, so {rest} did not run" if rest else "")))
-            break
+            done, over = [Outcome(False, f"{step.name}: {exc}" + (f"; stopped, so {rest} did not run" if rest else ""))], True
         finally:
             run.state.save()
+        outcomes += done
+        show(done)
+        if over:
+            break
     return outcomes
 
 
@@ -130,11 +147,8 @@ def render_plan(plan: DevicePlan) -> str:
     return "\n".join(lines)
 
 
-def render_outcomes(serial: str, outcomes: list[Outcome]) -> str:
-    lines = [f"{serial}:"] + [f"  {'ok  ' if o.ok else 'FAIL'}  {o.message}" for o in outcomes]
-    if any(o.pending for o in outcomes):
-        lines.append("  `reap by-hand` lists what is yours to do, at any time")
-    return "\n".join(lines)
+def render_outcomes(outcomes: list[Outcome]) -> str:
+    return "\n".join(f"  {'ok  ' if o.ok else 'FAIL'}  {o.message}" for o in outcomes)
 
 
 _POSITION = re.compile(r"\b(?:north|east|south|west)\b")
````

`src/reap/commands/plan_apply.py`:

````diff
--- a/src/reap/commands/plan_apply.py
+++ b/src/reap/commands/plan_apply.py
@@ -56,12 +56,25 @@ def run_apply(ctx, args) -> int:
     if not args.yes and not ctx.ask("Apply these changes?"):
         print("nothing changed", file=ctx.out)
         return 1 if failed else 2
+
+    def show(outcomes) -> None:
+        """Each step's outcomes at once, past any buffer: the next step may take hours."""
+        if outcomes:
+            print(render_outcomes(outcomes), file=ctx.out, flush=True)
+
     waiting = False
-    for plan in to_apply:
-        outcomes = apply_device(plan, steps)
-        print(render_outcomes(plan.facts.serial, outcomes), file=ctx.out)
+    for index, plan in enumerate(to_apply):
+        print(f"{plan.facts.serial}:", file=ctx.out, flush=True)
+        outcomes = apply_device(plan, steps, show)
+        if any(o.pending for o in outcomes):
+            print("  `reap by-hand` lists what is yours to do, at any time", file=ctx.out)
+            waiting = True
         failed = failed or any(not o.ok for o in outcomes)
-        waiting = waiting or any(o.pending for o in outcomes)
+        if any(o.stopped for o in outcomes):
+            if missed := [each.facts.serial for each in to_apply[index + 1 :]]:
+                print(f"stopped, so nothing was done on {', '.join(missed)}", file=ctx.out)
+                failed = True
+            break
     if failed:
         return 1
     return 2 if waiting else 0
````

- [x] **Step 4:** the same command passes.
- [x] **Step 5:** `git add -A src tests && git commit -m "apply prints each step's outcomes as it ends"`

## Task 2: The record and the lock

**Produces:** `record.load(folder) -> Record(kinds: dict[str, Left(bytes, asked)], speed)`, `record.save(folder, left: Mapping[str, int], speed=None)`, `record.hold(folder)`, a context manager giving the open file's number or None while another run has the lock, and `record.holder(folder) -> str | None`.

- [x] **Step 1: the tests.** Apply:

`tests/test_library_record.py` (new):

````diff
--- /dev/null
+++ b/tests/test_library_record.py
@@ -0,0 +1,66 @@
+"""The record and the lock beside a device's state.json (docs/topics/library.md)."""
+
+import json
+import os
+import signal
+import subprocess
+import sys
+
+import pytest
+
+from reap.errors import LibraryError
+from reap.library import record
+
+
+def test_a_report_is_laid_over_what_was_on_record_of_the_other_kinds(tmp_path, monkeypatch):
+    days = iter(["2026-12-24T10:00:00+00:00", "2026-12-25T10:00:00+00:00"])
+    monkeypatch.setattr(record, "now", lambda: next(days))
+    record.save(tmp_path, {"system_files": 0, "games": 9}, speed=84.6)
+    record.save(tmp_path, {"games": 5})
+    got = record.load(tmp_path)
+    assert {kind: (each.bytes, each.asked.day) for kind, each in got.kinds.items()} == {"system_files": (0, 24), "games": (5, 25)}
+    assert got.speed == 85
+
+
+@pytest.mark.parametrize("text", [None, "", "[]", "{}", '{"kinds": {"games": 5}, "speed": null}', '{"kinds": {}, "speed": "fast"}'])
+def test_a_record_that_cant_be_read_is_empty(tmp_path, text):
+    if text is not None:
+        (tmp_path / "library.json").write_text(text)
+    assert record.load(tmp_path) == record.Record()
+    record.save(tmp_path, {"games": 5})
+    assert record.load(tmp_path).kinds["games"].bytes == 5
+
+
+def test_one_run_at_a_time_holds_the_lock(tmp_path):
+    folder = tmp_path / "devices" / "X1"
+    assert record.holder(folder) is None
+    with record.hold(folder) as lock:
+        assert lock is not None and record.holder(folder).startswith(f"process {os.getpid()}, since ")
+        with record.hold(folder) as second:
+            assert second is None
+        assert record.holder(folder) is not None  # the second gave nothing up
+    assert record.holder(folder) is None
+    with record.hold(folder) as lock:
+        assert lock is not None
+
+
+def test_the_lock_goes_with_a_killed_process(tmp_path):
+    script = "import sys, time\nfrom pathlib import Path\nfrom reap.library import record\n" \
+             "with record.hold(Path(sys.argv[1])):\n    print('held', flush=True)\n    time.sleep(60)\n"
+    other = subprocess.Popen([sys.executable, "-c", script, str(tmp_path)], stdout=subprocess.PIPE, text=True)
+    try:
+        assert other.stdout.readline() == "held\n"
+        assert record.holder(tmp_path).startswith(f"process {other.pid}, since ")
+    finally:
+        other.send_signal(signal.SIGKILL)
+        other.wait()
+        other.stdout.close()
+    assert json.loads((tmp_path / "library.lock").read_text())["pid"] == other.pid  # the file is still there, and means nothing
+    assert record.holder(tmp_path) is None
+
+
+def test_a_lock_that_cant_be_had_is_said(tmp_path):
+    (tmp_path / "library.lock").mkdir()
+    with pytest.raises(LibraryError, match="library.lock can't be written"):
+        with record.hold(tmp_path):
+            pass
````

- [x] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_library_record.py` fails, on what this task adds.
- [x] **Step 3: the code.** Apply:

`src/reap/library/record.py` (new):

````diff
--- /dev/null
+++ b/src/reap/library/record.py
@@ -0,0 +1,129 @@
+"""What reap keeps of the copies to one device, in two files beside its state.json: the record of what your copy tool last
+reported (docs/topics/library.md#what-reap-records), and the lock a copy holds (docs/topics/library.md#a-second-run-beside-the-copy)."""
+
+from __future__ import annotations
+
+import json
+import os
+from collections.abc import Iterator, Mapping
+from contextlib import contextmanager
+from dataclasses import dataclass, field
+from datetime import datetime
+from pathlib import Path
+from typing import IO
+
+from reap.errors import LibraryError
+from reap.state import now, write_json_atomic
+
+try:
+    import fcntl
+except ImportError:  # Windows
+    fcntl = None
+    import msvcrt
+
+_FAR = 1 << 30  # Windows locks bytes, and nobody can read a locked one: so one far behind what the file says
+
+
+@dataclass(frozen=True)
+class Left:
+    """How many bytes a report had left to send of a kind, and when that was."""
+
+    bytes: int
+    asked: datetime
+
+
+@dataclass(frozen=True)
+class Record:
+    """What the last reports said, by kind, and the speed of the last games copy in bytes a second, when there was one."""
+
+    kinds: dict[str, Left] = field(default_factory=dict)
+    speed: float | None = None
+
+
+def load(folder: Path) -> Record:
+    """The device's record. One that isn't there or can't be read is empty: it only ever words a line."""
+    try:
+        data = json.loads((folder / "library.json").read_text(encoding="utf-8"))
+        kinds = {kind: Left(int(each["left"]), datetime.fromisoformat(each["asked"])) for kind, each in data["kinds"].items()}
+        speed = data["speed"]
+        return Record(kinds, float(speed) if speed else None)
+    except (OSError, ValueError, TypeError, KeyError, AttributeError):
+        return Record()
+
+
+def save(folder: Path, left: Mapping[str, int], speed: float | None = None) -> None:
+    """What a report just said is left, by kind, over what was on record of the others; and the speed, when a copy gave one."""
+    old, asked = load(folder), now()
+    kinds = {kind: {"left": each.bytes, "asked": each.asked.isoformat()} for kind, each in old.kinds.items()}
+    kinds.update({kind: {"left": count, "asked": asked} for kind, count in left.items()})
+    write_json_atomic(folder / "library.json", {"kinds": kinds, "speed": round(speed) if speed else old.speed})
+
+
+def _take(file: IO[str], shared: bool = False) -> bool:
+    """The lock on the file, if nobody has it. `shared` is for a look: it stops a copy only while it lasts."""
+    try:
+        if fcntl is not None:
+            fcntl.flock(file, (fcntl.LOCK_SH if shared else fcntl.LOCK_EX) | fcntl.LOCK_NB)
+        else:
+            os.lseek(file.fileno(), _FAR, os.SEEK_SET)
+            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
+    except (BlockingIOError, PermissionError):
+        return False
+    return True
+
+
+def _give(file: IO[str]) -> None:
+    """The lock let go, for whoever else has the file open through this run: a program the tool left behind can't keep it."""
+    if fcntl is not None:
+        fcntl.flock(file, fcntl.LOCK_UN)
+    else:
+        os.lseek(file.fileno(), _FAR, os.SEEK_SET)
+        msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
+
+
+@contextmanager
+def hold(folder: Path) -> Iterator[int | None]:
+    """The lock for as long as a copy takes: the number of its open file, which the tool is to have too, or None while another
+    run has it. It is the operating system's, so it goes with the last process that has the file open."""
+    path = folder / "library.lock"
+    try:
+        folder.mkdir(parents=True, exist_ok=True)
+        file = open(path, "a+", encoding="utf-8")
+    except OSError as exc:
+        raise LibraryError(f"{path} can't be written ({exc.strerror or exc}), and reap copies nothing without it") from exc
+    with file:
+        try:
+            taken = _take(file)
+        except OSError as exc:
+            raise LibraryError(f"{path} can't be locked ({exc.strerror or exc}), and reap copies nothing without it") from exc
+        if not taken:
+            yield None
+            return
+        try:
+            file.seek(0)
+            file.truncate()
+            file.write(json.dumps({"pid": os.getpid(), "since": now()}))
+            file.flush()
+            yield file.fileno()
+        finally:
+            _give(file)
+
+
+def holder(folder: Path) -> str | None:
+    """Who is copying to the device now, in words; None when nobody is."""
+    try:
+        with open(folder / "library.lock", encoding="utf-8") as file:
+            if _take(file, shared=True):
+                _give(file)
+                return None
+            file.seek(0)
+            said = file.read()
+    except OSError:  # no such file; or no lock to be had here, which `hold` then says
+        return None
+    try:
+        data = json.loads(said)
+        since = datetime.fromisoformat(data["since"]).astimezone()
+        today = since.date() == datetime.now().astimezone().date()
+        return f"process {int(data['pid'])}, since {since:{'%H:%M' if today else '%Y-%m-%d %H:%M'}}"
+    except (ValueError, TypeError, KeyError):
+        return "another process"
````

- [x] **Step 4:** the same command passes.
- [x] **Step 5:** `git add -A src tests && git commit -m "A record and a lock for the library's copies"`

## Task 3: Starting a real copy

**Consumes:** `record.hold` (in a test). **Produces:** `tool.arguments(library, kinds, systems, artwork_on=None, copying=False)`, `tool.copy(library, serial, kind, systems, artwork_on=None, lock=None) -> Ended(code, stopped, seconds)`, `check.duration(seconds) -> str`; in tests, `FakeLibrary.copies(...)` and `.copied`.

- [x] **Step 1: the tests.** Apply:

`tests/fakelibrary.py`:

````diff
--- a/tests/fakelibrary.py
+++ b/tests/fakelibrary.py
@@ -1,5 +1,6 @@
 """A stand-in for your copy tool: a script `library.command` starts like the real one. It prints the parts of a made-up report
-that its `--only` asks for, and writes down how it was started. Nothing here is a real library, device or tool."""
+that its `--only` asks for, or pretends to copy them, after which its report has less left; and it writes down how it was started.
+Nothing here is a real library, device or tool."""
 
 from __future__ import annotations
 
@@ -13,12 +14,32 @@ from reap.appdata import Apps
 CARD, INTERNAL = "/storage/1234-ABCD", "/storage/emulated/0"
 GB = 10**9
 _SCRIPT = '''
-import json, os, sys
+import json, os, signal, sys
 from pathlib import Path
 here = Path(__file__).parent
-with open(here / "calls.jsonl", "a") as calls:
-    calls.write(json.dumps({"argv": sys.argv[1:], "serial": os.environ.get("ANDROID_SERIAL"), "stdin": sys.stdin.read()}) + "\\n")
+copying = sys.argv[1] == "copy" and "--json" not in sys.argv
+with open(here / "calls.jsonl", "a") as calls:  # a copy's input is the terminal: reading it would wait for you
+    calls.write(json.dumps({"argv": sys.argv[1:], "serial": os.environ.get("ANDROID_SERIAL"),
+                            "stdin": None if copying else sys.stdin.read()}) + "\\n")
 answer = json.loads((here / "answer.json").read_text())
+if copying:
+    kind, how = sys.argv[sys.argv.index("--only") + 1], json.loads((here / "copy.json").read_text())
+    sys.stdout.write(how["says"])
+    sys.stdout.flush()
+    sent = 0
+    for each in answer["stdout"]["transfers"]:
+        if each["kind"] == kind and each["send"]["files"] and (how["systems"] is None or sent < how["systems"]):
+            each["send"], sent = {"files": 0, "bytes": 0}, sent + 1
+    if how["then"] is not None:
+        answer.update(how["then"])
+    (here / "answer.json").write_text(json.dumps(answer))
+    for path, text in how["writes"].items():
+        Path(path).write_text(text)
+    if how["ctrl_c"]:  # the terminal sends it to both; this one ends as the real one does
+        os.kill(os.getppid(), signal.SIGINT)
+        sys.stderr.write("Stopped.\\n")
+        sys.exit(130)
+    sys.exit(how["exit"])
 sys.stderr.write(answer["stderr"])
 said = answer["stdout"]
 if not isinstance(said, str):
@@ -57,11 +78,25 @@ class FakeLibrary:
         script.write_text(_SCRIPT, encoding="utf-8")
         self.command = shlex.join([Path(sys.executable).as_posix(), script.as_posix()])
         self.answers(report())
+        self.copies()
 
     def answers(self, stdout, exit: int = 0, stderr: str = "", fill: bool = True, only: bool = True) -> None:
         said = json.dumps({"stdout": stdout, "exit": exit, "stderr": stderr, "fill": fill, "only": only, "folders": Apps().folders()})
         (self.folder / "answer.json").write_text(said, encoding="utf-8")
 
+    def copies(self, systems: int | None = None, exit: int = 0, says: str = "", ctrl_c: bool = False, then: dict | None = None,
+               writes: dict | None = None) -> None:
+        """What a copy does: how many `systems` of its kind it finishes (all, unless given), what it `says`, and how it ends. With
+        `ctrl_c`, as when you press that key. `then` is laid over the answer for the reports after it. `writes` are files that
+        change while it copies, by path."""
+        said = {"systems": systems, "exit": exit, "says": says, "ctrl_c": ctrl_c, "then": then, "writes": writes or {}}
+        (self.folder / "copy.json").write_text(json.dumps(said), encoding="utf-8")
+
+    @property
+    def copied(self) -> list[str]:
+        """The kinds it was told to copy, in order, in the tool's words."""
+        return [call["argv"][call["argv"].index("--only") + 1] for call in self.calls if "--only" in call["argv"] and "--json" not in call["argv"]]
+
     @property
     def calls(self) -> list[dict]:
         log = self.folder / "calls.jsonl"
````

`tests/test_library_tool.py`:

````diff
--- a/tests/test_library_tool.py
+++ b/tests/test_library_tool.py
@@ -1,6 +1,8 @@
 import ast
 import itertools
 import os
+import shlex
+import sys
 from pathlib import Path
 
 import pytest
@@ -9,7 +11,8 @@ import reap.library
 from reap.config.library import KINDS, STORAGES, library_of
 from reap.errors import LibraryError
 from reap.library.report import Refusal
-from reap.library.tool import arguments, ask, starts
+from reap.library import record
+from reap.library.tool import arguments, ask, copy, starts
 from tests.fakelibrary import GB, FakeLibrary, files, games, refusal, report
 
 
@@ -39,15 +42,58 @@ def test_the_command_line():
     ]
 
 
-def test_every_command_line_only_asks():
-    """docs/topics/library.md#what-reap-never-does: always the dry run, never --force, never `clean`."""
+def test_every_command_line_only_asks_or_only_copies():
+    """docs/topics/library.md#what-reap-never-does: a report always with the dry run; never --force, never `clean`."""
     for count in range(1, len(KINDS) + 1):
-        for kinds, storage in itertools.product(itertools.combinations(KINDS, count), (None, *STORAGES)):
-            words = arguments(library(), kinds, ["nintendo_snes"], storage)
-            assert words[0] == "copy" and {"--adb", "--rsync-dry-run", "--json"} <= set(words)
+        for kinds, storage, copying in itertools.product(itertools.combinations(KINDS, count), (None, *STORAGES), (False, True)):
+            words = arguments(library(), kinds, ["nintendo_snes"], storage, copying)
+            assert words[0] == "copy" and "--adb" in words
+            assert {"--rsync-dry-run", "--json"} & set(words) == (set() if copying else {"--rsync-dry-run", "--json"})
             assert not {"--force", "--yes", "--delete", "clean"} & set(words)
 
 
+def test_a_copy_is_the_command_of_its_report(tmp_path):
+    asked = arguments(library(), ["artwork"], ["nintendo_snes"], "card")
+    copies = arguments(library(), ["artwork"], ["nintendo_snes"], "card", copying=True)
+    assert copies == [word for word in asked if word not in ("--rsync-dry-run", "--json")]
+
+
+def test_a_copy_has_reaps_own_terminal(tmp_path):
+    """Asked of the tool itself, with a terminal of the test's own in reap's place."""
+    script = tmp_path / "tool.py"
+    script.write_text("import os, pathlib\npathlib.Path(__file__).with_name('said').write_text(str([os.isatty(n) for n in (0, 1, 2)]))\n")
+    ours, theirs = os.openpty()
+    kept = [os.dup(number) for number in (0, 1, 2)]
+    try:
+        for number in (0, 1, 2):
+            os.dup2(theirs, number)
+        ended = copy(library(shlex.join([sys.executable, str(script)])), "FAKE1", "games", ["nintendo_snes"])
+    finally:
+        for number, old in enumerate(kept):
+            os.dup2(old, number)
+            os.close(old)
+        os.close(ours)
+        os.close(theirs)
+    assert (ended.code, ended.stopped) == (0, False) and (tmp_path / "said").read_text() == "[True, True, True]"
+
+
+def test_the_tool_can_still_be_stopped_when_reap_is_stopped(tmp_path):
+    """A signal reap ignored would be ignored by the tool too: Ctrl-C could then not end it."""
+    script = tmp_path / "tool.py"
+    script.write_text("import signal, sys\nsys.exit(7 if signal.getsignal(signal.SIGINT) is signal.default_int_handler else 8)\n")
+    assert copy(library(shlex.join([sys.executable, str(script)])), "FAKE1", "games", ["nintendo_snes"]).code == 7
+
+
+def test_the_tool_holds_the_lock_too(tmp_path):
+    """So one that goes on after reap was killed still counts."""
+    script = tmp_path / "tool.py"
+    script.write_text("import os, sys\nos.fstat(int(sys.argv[4]))\n")  # an error, and exit 1, for a file it doesn't have
+    command = library(shlex.join([sys.executable, str(script)]))
+    with record.hold(tmp_path) as lock:
+        assert copy(command, "FAKE1", "games", [str(lock)], None, lock).code == 0
+        assert copy(command, "FAKE1", "games", [str(lock)]).code == 1
+
+
 def test_the_library_fetches_nothing():
     for path in Path(reap.library.__file__).parent.glob("*.py"):
         for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
````

`tests/test_library_check.py`:

````diff
--- a/tests/test_library_check.py
+++ b/tests/test_library_check.py
@@ -1,6 +1,6 @@
 import json
 
-from reap.library.check import disagreement, room, size
+from reap.library.check import disagreement, duration, room, size
 from reap.library.report import read_report
 from tests.fakelibrary import CARD, GB, INTERNAL, files, games, report
 
@@ -47,3 +47,7 @@ def test_what_fits_to_the_byte_has_nothing_spare_and_one_more_is_short():
 
 def test_size():
     assert [size(n) for n in (0, 999, 8_500_000, GB - 1, 402 * GB)] == ["0 B", "999 B", "8.5 MB", "1.0 GB", "402.0 GB"]
+
+
+def test_duration():
+    assert [duration(each) for each in (0.4, 45, 59.6, 181, 4920, 90061)] == ["0 s", "45 s", "1 min 0 s", "3 min 1 s", "1 h 22 min", "25 h 1 min"]
````

- [x] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_library_tool.py tests/test_library_check.py` fails, on what this task adds.
- [x] **Step 3: the code.** Apply:

`src/reap/library/tool.py`:

````diff
--- a/src/reap/library/tool.py
+++ b/src/reap/library/tool.py
@@ -1,11 +1,14 @@
-"""The caller of your copy tool (docs/topics/library.md#the-command-reap-runs): the only code that knows its command line. It
-only ever asks for a report: the tool then writes to neither side."""
+"""The caller of your copy tool (docs/topics/library.md#the-command-reap-runs): the only code that knows its command line. It asks
+for a report, with which the tool writes to neither side, or has it copy one kind."""
 
 from __future__ import annotations
 
 import os
+import signal
 import subprocess
 from collections.abc import Collection, Sequence
+from dataclasses import dataclass
+from time import monotonic
 
 from reap.config.library import Library
 from reap.errors import LibraryError
@@ -14,11 +17,26 @@ from reap.library.report import Refusal, Report, read_report
 
 _KIND = {ours: theirs for theirs, ours in report.KINDS.items()}
 _STORAGE = {ours: theirs for theirs, ours in report.STORAGES.items()}
+_CTRL_C = 130  # the tool's exit code when Ctrl-C ended it; -SIGINT when that came before it was ready
 
 
-def arguments(library: Library, kinds: Sequence[str], systems: Sequence[str], artwork_on: str | None = None) -> list[str]:
-    """What follows the command: a report on these kinds for these systems. `artwork_on` is the storage artwork goes to."""
-    words = ["copy", "android", "/", ",".join(systems), "--adb", "--rsync-dry-run", "--json"]
+@dataclass(frozen=True)
+class Ended:
+    """How a copy ended: the tool's exit code, whether you stopped it with Ctrl-C, and how long it took."""
+
+    code: int
+    stopped: bool
+    seconds: float
+
+
+def arguments(
+    library: Library, kinds: Sequence[str], systems: Sequence[str], artwork_on: str | None = None, copying: bool = False
+) -> list[str]:
+    """What follows the command: a report on these kinds for these systems or, `copying`, the copy it is about. `artwork_on` is
+    the storage artwork goes to."""
+    words = ["copy", "android", "/", ",".join(systems), "--adb"]
+    if not copying:
+        words += ["--rsync-dry-run", "--json"]
     for kind in kinds:
         words += ["--only", _KIND[kind]]
     for storage, gb in library.keep_free.items():
@@ -28,17 +46,26 @@ def arguments(library: Library, kinds: Sequence[str], systems: Sequence[str], ar
     return words
 
 
+def _env(serial: str) -> dict[str, str]:
+    """The device the tool's adb calls are for: a second one plugged in is never the one it means."""
+    return {**os.environ, "ANDROID_SERIAL": serial}
+
+
+def _not_started(words: Sequence[str], exc: OSError) -> LibraryError:
+    return LibraryError(f"your copy tool can't be started: {words[0]}: {exc.strerror or exc}")
+
+
 def _run(words: Sequence[str], serial: str | None = None) -> subprocess.CompletedProcess:
     """The command run to its end, however long that takes. Its input is empty, so it can't take an answer meant for reap;
     ssh asks for a password on the terminal itself."""
-    env = {**os.environ, "ANDROID_SERIAL": serial} if serial is not None else None
+    env = _env(serial) if serial is not None else None
     try:
         return subprocess.run(
             list(words), stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
             check=False,
         )
     except OSError as exc:
-        raise LibraryError(f"your copy tool can't be started: {words[0]}: {exc.strerror or exc}") from exc
+        raise _not_started(words, exc) from exc
 
 
 def _why(done: subprocess.CompletedProcess) -> str:
@@ -73,6 +100,29 @@ def ask(
     return got
 
 
+def copy(
+    library: Library, serial: str, kind: str, systems: Sequence[str], artwork_on: str | None = None, lock: int | None = None
+) -> Ended:
+    """One kind copied to the device adb names `serial`, with the terminal the tool's until it ends: reap reads nothing of what it
+    says. `lock` is the open file of the copy's lock, which the tool then holds too.
+
+    Ctrl-C reaches the tool by itself, from the terminal, and reap only takes note and waits for it to end. The handler for that is
+    a function, since a signal reap *ignored* would be ignored by the tool as well. Under `ssh -t` the key goes to the library's
+    machine and no signal comes here: the exit code then says it."""
+    words = [*library.command, *arguments(library, [kind], systems, artwork_on, copying=True)]
+    shared = {} if lock is None or os.name == "nt" else {"pass_fds": (lock,)}
+    pressed: list[int] = []
+    before = signal.signal(signal.SIGINT, lambda number, frame: pressed.append(number))
+    began = monotonic()
+    try:
+        code = subprocess.Popen(words, env=_env(serial), **shared).wait()
+    except OSError as exc:
+        raise _not_started(words, exc) from exc
+    finally:
+        signal.signal(signal.SIGINT, signal.SIG_DFL if before is None else before)
+    return Ended(code, bool(pressed) or code in (_CTRL_C, -signal.SIGINT), monotonic() - began)
+
+
 def starts(command: Sequence[str]) -> str | None:
     """Why the command doesn't start, for `reap doctor`; None when it does."""
     try:
````

`src/reap/library/check.py`:

````diff
--- a/src/reap/library/check.py
+++ b/src/reap/library/check.py
@@ -44,6 +44,15 @@ def room(report: Report, kind: str, taken: Mapping[str, int]) -> Room:
     return Room(name, sum(each.send_bytes for each in transfers), storage.free - taken.get(name, 0), storage.keep_free)
 
 
+def duration(seconds: float) -> str:
+    """A time as a person says it: `1 h 22 min`, `3 min 1 s`, `45 s`."""
+    minutes, rest = divmod(round(seconds), 60)
+    hours, minutes = divmod(minutes, 60)
+    if hours:
+        return f"{hours} h {minutes} min"
+    return f"{minutes} min {rest} s" if minutes else f"{rest} s"
+
+
 def size(count: int) -> str:
     """Bytes as a person reads them, in decimal units, as on a card's label."""
     for unit, factor in (("GB", 10**9), ("MB", 10**6), ("KB", 10**3)):
````

- [x] **Step 4:** the same command passes.
- [x] **Step 5:** `git add -A src tests && git commit -m "The copy tool's caller can start a copy, with the terminal handed over"`

## Task 4: The games step copies

**Consumes:** all of the above. **Produces:** `_LibraryStep._copy(run, plan, aside="") -> list[Outcome]`, which piece 3's files step calls too.

- [x] **Step 1: the tests.** Apply:

`tests/test_library_step.py`:

````diff
--- a/tests/test_library_step.py
+++ b/tests/test_library_step.py
@@ -1,6 +1,8 @@
 """The library's two steps on a device with a card, against the stand-in tool."""
 
 import io
+import os
+import signal
 from types import SimpleNamespace
 
 import pytest
@@ -9,8 +11,9 @@ from reap.commands.common import load_configs
 from reap.config.resolve import resolve
 from reap.context import Context
 from reap.device.facts import read_facts
+from reap.library import record, tool as caller
 from reap.library.step import NOT_YET, LibraryFilesStep, LibraryGamesStep
-from reap.run import Asked, Outcome
+from reap.run import Asked, Outcome, StepPlan
 from reap.workspace import Workspace
 from tests.fakelibrary import CARD, GB, INTERNAL, FakeLibrary, artwork, files, games, refusal, report
 from tests.fakes import FakeDevice
@@ -35,13 +38,26 @@ def plans(tmp_path, tool, library="", folders=ON_CARD, media=MEDIA):
     ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
     builtin, user = load_configs(ctx)
     device = FakeDevice()
-    run = SimpleNamespace(ctx=ctx, device=device, values=resolve(builtin, user, read_facts(device)).values)
+    facts = read_facts(device)
+    run = SimpleNamespace(ctx=ctx, device=device, facts=facts, values=resolve(builtin, user, facts).values)
     first = LibraryFilesStep().plan(run, {})
     last = LibraryGamesStep(artwork=lambda run, earlier: (media, "no frontend")).plan(run, {"library files": first})
     assert not [command for command in device.commands if command != "getprop"]  # the tool asks the device, not reap
     return SimpleNamespace(first=first, last=last, run=run, said=ctx.err.getvalue())
 
 
+def folder(tmp_path):
+    """Where the device's record and lock are."""
+    return tmp_path / "var" / "devices" / "THOR0001"
+
+
+def copied(tmp_path, tool, *transfers, card=402 * GB, **given):
+    """The games step planned and applied: its outcomes, and what it printed for you and beside that."""
+    tool.answers(report(*transfers, card=card))
+    got = plans(tmp_path, tool, **given)
+    return LibraryGamesStep(artwork=None).apply(got.run, got.last, {"library files": got.first}), got.run.ctx
+
+
 def line(what, text):
     return f"  {'library':<16} {what:<14} {text}"
 
@@ -56,8 +72,9 @@ def test_everything_still_to_copy(tmp_path, tool):
         line("games", f"2 systems, 100.0 GB -> {CARD}/ROMs   (fits: 290.0 GB spare, keeping 10)"),  # less the system files
         line("artwork", f"1 system, 5.0 GB -> {MEDIA}   (fits: 90.0 GB spare, keeping 10)"),
     ]
-    assert got.first.notes == [NOT_YET] and got.last.notes == []  # said once
-    assert got.first.changes and got.first.waiting and got.last.changes and got.last.waiting
+    assert got.first.notes == [NOT_YET]
+    assert got.last.notes == ["library: `apply` copies the games and artwork last; what is yours to do can be done meanwhile"]
+    assert got.first.changes and got.first.waiting and got.last.changes and not got.last.waiting
     assert [call["argv"][7:] for call in tool.calls] == [
         ["--only", "bios", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10"],
         ["--only", "roms", "--only", "media", "--keep-free-gb", "sd=10", "--keep-free-gb", "internal=10", "--esde-dir", "internal"],
@@ -65,13 +82,175 @@ def test_everything_still_to_copy(tmp_path, tool):
     assert got.said.count("asking your copy tool") == 2
 
 
-def test_what_apply_and_by_hand_say_of_a_copy(tmp_path, tool):
+def test_the_system_files_are_still_yours_to_copy(tmp_path, tool):
+    tool.answers(report(files("sony_playstation", 2 * GB)))
+    got = plans(tmp_path, tool)
+    copying = f"system files for 1 system (2.0 GB) to {CARD}/BIOS"
+    assert LibraryFilesStep().apply(got.run, got.first, {}) == [
+        Outcome(True, f"library: {copying} not copied: reap doesn't copy them yet; run your copy tool", pending=True)]
+    assert got.first.asked == [Asked("library", f"copy the {copying} with your copy tool: reap doesn't copy them yet", unseen=False)]
+    assert tool.copied == [] and got.last.asked == []
+
+
+def test_the_games_are_copied_and_then_the_artwork(tmp_path, tool, monkeypatch):
+    times = iter([0, 4920, 5000, 5364])
+    monkeypatch.setattr("reap.library.tool.monotonic", lambda: next(times))
+    outcomes, ctx = copied(
+        tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 97 * GB, 95 * GB),
+        artwork("snes", "nintendo_snes", 5 * GB))
+    assert outcomes == [Outcome(True, "library: games for 2 systems copied in 1 h 22 min"),
+                        Outcome(True, "library: artwork for 1 system copied in 6 min 4 s")]
+    assert tool.copied == ["roms", "media"]
+    asked, copying = tool.calls[-4]["argv"], tool.calls[-4]
+    assert asked == ["copy", "android", "/", "nintendo_snes,sony_playstation", "--adb", "--only", "roms", "--keep-free-gb", "sd=10",
+                     "--keep-free-gb", "internal=10"]
+    assert copying["serial"] == "FAKE1" and tool.calls[-2]["argv"][-2:] == ["--esde-dir", "internal"]
+    assert ctx.out.getvalue().splitlines() == [
+        "  the games copy starts now: 98.0 GB. Ctrl-C stops it; the next apply goes on from there",
+        "  the artwork copy starts now: 5.0 GB. Ctrl-C stops it; the next apply goes on from there"]
+    kept = record.load(folder(tmp_path))
+    assert {kind: each.bytes for kind, each in kept.kinds.items()} == {"system_files": 0, "games": 0, "artwork": 0}
+    assert kept.speed == round(98 * GB / 4920)  # the games' alone
+    again = plans(tmp_path, tool)
+    assert again.last.lines == [] and not again.last.changes and again.last.idle
+
+
+def test_what_is_yours_to_do_is_named_as_the_copy_starts(tmp_path, tool):
+    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
+    got = plans(tmp_path, tool)
+    earlier = {"library files": got.first, "settings": StepPlan("settings", asked=[Asked("esde", "pick it", unseen=False)])}
+    LibraryGamesStep(artwork=None).apply(got.run, got.last, earlier)
+    assert "3.0 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it" in got.run.ctx.out.getvalue()
+    earlier["settings"].asked = [Asked("esde", "pick it", unseen=True, told=True)]  # an earlier run listed it, and this one didn't
+    LibraryGamesStep(artwork=None).apply(got.run, got.last, earlier)
+    assert "listed above" not in got.run.ctx.out.getvalue().splitlines()[-1]
+
+
+def test_ctrl_c_stops_the_copy_and_the_next_run_goes_on(tmp_path, tool):
+    mine = signal.getsignal(signal.SIGINT)
+    tool.copies(systems=1, ctrl_c=True)
+    [stopped, never], ctx = copied(
+        tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 97 * GB),
+        artwork("snes", "nintendo_snes", 5 * GB))
+    assert stopped == Outcome(
+        False, "library: you stopped the games copy with 97.0 GB left for 1 system: the next apply goes on from there", stopped=True)
+    assert never == Outcome(False, f"library: artwork for 1 system (5.0 GB) to {MEDIA} not copied: this run ended with the games copy")
+    assert tool.copied == ["roms"] and signal.getsignal(signal.SIGINT) is mine
+    assert "Ctrl-C again leaves that out" in ctx.err.getvalue()
+    assert plans(tmp_path, tool).last.lines[0].startswith(line("games", f"1 system, 97.0 GB of 100.0 GB still to copy -> {CARD}/ROMs"))
+
+
+def test_exit_130_is_ctrl_c_too(tmp_path, tool):
+    """Under `ssh -t` the key goes to the library's machine, and reap gets no signal."""
+    tool.copies(systems=0, exit=130)
+    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB))
+    assert outcome.stopped and outcome.message.startswith("library: you stopped the games copy with 3.0 GB left")
+
+
+def test_ctrl_c_while_reap_asks_what_is_left(tmp_path, tool, monkeypatch):
     tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
     got = plans(tmp_path, tool)
-    copying = f"games for 1 system (3.0 GB) to {CARD}/ROMs"
+
+    def pressed(*given):
+        raise KeyboardInterrupt
+    monkeypatch.setattr("reap.library.step.ask", pressed)
+    tool.copies(systems=0, ctrl_c=True)
     assert LibraryGamesStep(artwork=None).apply(got.run, got.last, {}) == [
-        Outcome(True, f"library: {copying} not copied: reap doesn't copy yet; run your copy tool", pending=True)]
-    assert got.last.asked == [Asked("library", f"copy the {copying} with your copy tool: reap doesn't copy yet", unseen=False)]
+        Outcome(False, "library: you stopped the games copy and reap can't ask what is left: run plan", stopped=True)]
+    tool.copies()
+    assert LibraryGamesStep(artwork=None).apply(got.run, got.last, {}) == [  # the copy was over: the run ends all the same
+        Outcome(True, "library: the games copy ended (exit 0) and reap can't ask what is left: run plan", pending=True, stopped=True)]
+
+
+def test_a_transfer_that_fails_leaves_the_others_and_is_named(tmp_path, tool):
+    tool.copies(systems=1, exit=1)
+    [roms, media], _ = copied(
+        tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 4 * GB),
+        artwork("snes", "nintendo_snes", 5 * GB))
+    assert roms == Outcome(False, "library: the games copy ended (exit 1) with 4.0 GB left for sony_playstation: the next apply goes on"
+                                  " from there")
+    assert media.ok and tool.copied == ["roms", "media"]
+
+
+def test_an_exit_of_0_with_something_left_is_no_success(tmp_path, tool):
+    tool.copies(systems=0)
+    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB))
+    assert not outcome.ok and "ended (exit 0) with 3.0 GB left for nintendo_snes" in outcome.message
+
+
+@pytest.mark.parametrize("then", [
+    {"stdout": refusal("adb sees no Android device", "unreachable"), "exit": 1},
+    {"stdout": "", "exit": 1},
+    {"stdout": report(not_copied=[("roms", "nintendo_snes", MISSING), ("roms", "sony_playstation", MISSING)])},
+])
+def test_no_report_to_be_had_afterwards(tmp_path, tool, then):
+    transfers = games("nintendo_snes", "snes", 3 * GB), artwork("snes", "nintendo_snes", 5 * GB)
+    tool.copies(exit=1, then=then)
+    [stopped, never], _ = copied(tmp_path, tool, *transfers)
+    assert stopped == Outcome(False, "library: the games copy stopped (exit 1) and reap can't ask what is left: run plan")
+    assert not never.ok and tool.copied == ["roms"]
+    tool.copies(then=then)
+    [ended], _ = copied(tmp_path, tool, transfers[0])
+    assert ended == Outcome(True, "library: the games copy ended (exit 0) and reap can't ask what is left: run plan", pending=True)
+
+
+def test_a_folder_the_library_lost_meanwhile_counts_as_left(tmp_path, tool):
+    tool.copies(then={"stdout": report(games("nintendo_snes", "snes", 3 * GB, 0), not_copied=[("roms", "sony_playstation", MISSING)])})
+    [outcome], _ = copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB), games("sony_playstation", "psx", 4 * GB))
+    assert not outcome.ok and "with 4.0 GB left for sony_playstation" in outcome.message
+
+
+def test_a_tool_that_no_longer_starts(tmp_path, tool, monkeypatch):
+    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
+    got = plans(tmp_path, tool)
+    got.run.values["library"]["command"] = "no-such-tool-anywhere"
+    [outcome] = LibraryGamesStep(artwork=None).apply(got.run, got.last, {})
+    assert not outcome.ok and "your copy tool can't be started: no-such-tool-anywhere" in outcome.message
+    assert record.holder(folder(tmp_path)) is None
+
+
+def test_the_tool_has_the_terminal_and_its_lines_go_through_untouched(tmp_path, tool, capfd):
+    tool.answers(report(games("nintendo_snes", "snes", GB)))
+    tool.copies(says="[1/1] roms\r  0.5 GB of 1.0 GB\r")
+    got = plans(tmp_path, tool)
+    capfd.readouterr()
+    LibraryGamesStep(artwork=None).apply(got.run, got.last, {})
+    assert capfd.readouterr().out == "[1/1] roms\r  0.5 GB of 1.0 GB\r"
+    assert "roms" not in got.run.ctx.out.getvalue()
+
+
+def test_a_copy_running_elsewhere_leaves_the_library_out(tmp_path, tool):
+    tool.answers(report(games("nintendo_snes", "snes", 3 * GB)))
+    ready = plans(tmp_path, tool)
+    asked = len(tool.calls)
+    with record.hold(folder(tmp_path)):
+        got = plans(tmp_path, tool)
+        [note] = got.first.notes
+        assert note.startswith(f"library: reap is copying to this device now (process {os.getpid()}, since ") and note.endswith("left out of this run")
+        assert got.first.unchecked and got.last.notes == got.last.lines == got.first.asked == [] and not got.last.changes
+        assert LibraryGamesStep(artwork=None).apply(ready.run, ready.last, {}) == [  # it began after this run's plan
+            Outcome(True, "library: another run is copying to this device now: left to that one")]
+        assert len(tool.calls) == asked
+    assert plans(tmp_path, tool).last.lines
+
+
+def test_the_lock_is_held_while_the_tool_copies(tmp_path, tool, monkeypatch):
+    held = []
+    monkeypatch.setattr("reap.library.step.copy", lambda *given: held.append(record.holder(folder(tmp_path))) or caller.Ended(0, False, 1))
+    copied(tmp_path, tool, games("nintendo_snes", "snes", 3 * GB))
+    assert held[0].startswith(f"process {os.getpid()}") and record.holder(folder(tmp_path)) is None
+
+
+def test_a_time_once_there_is_a_speed(tmp_path, tool):
+    record.save(folder(tmp_path), {}, 100 * 10**6)
+    tool.answers(report(games("nintendo_snes", "snes", 3 * GB), artwork("snes", "nintendo_snes", 5 * GB)))
+    roms, media = plans(tmp_path, tool).last.lines
+    assert roms.endswith("spare, keeping 10; about 30 s at the last copy's 100.0 MB/s)") and "about" not in media
+
+
+def test_a_small_copy_gives_no_speed(tmp_path, tool):
+    copied(tmp_path, tool, games("nintendo_snes", "snes", 10**8))
+    assert record.load(folder(tmp_path)).speed is None
 
 
 def test_nothing_left_is_no_line_and_no_change(tmp_path, tool):
@@ -167,6 +346,23 @@ def test_an_unreachable_library_is_one_note_and_isnt_asked_again(tmp_path, tool)
     assert got.first.unchecked and asked.unseen and "nas" in asked.text and not got.last.unchecked
 
 
+def test_an_unreachable_library_says_what_was_last_reported(tmp_path, tool, monkeypatch):
+    monkeypatch.setattr("reap.library.record.now", lambda: "2026-12-25T12:00:00+00:00")
+    away = "library: couldn't reach your library or the device (away): not checked"
+
+    def note(**given):
+        tool.answers(refusal("away", "unreachable"), exit=1)
+        return plans(tmp_path, tool, **given).first.notes
+    assert note() == [away]
+    record.save(folder(tmp_path), {"system_files": 0})
+    assert note() == [f"{away}. It last reported the system files copied on 2026-12-25"]
+    record.save(folder(tmp_path), {"games": 0, "artwork": 0})
+    assert note() == [f"{away}. It last reported everything copied on 2026-12-25"]
+    record.save(folder(tmp_path), {"games": 3 * GB})
+    assert note() == [f"{away}. It last reported 3.0 GB still to copy on 2026-12-25"]
+    assert note(library="  copy: [system_files]\n") == [f"{away}. It last reported everything copied on 2026-12-25"]
+
+
 def test_any_other_refusal_or_a_broken_tool_is_a_problem_and_isnt_asked_again(tmp_path, tool):
     tool.answers(refusal("two removable volumes"), exit=1)
     got = plans(tmp_path, tool)
````

`tests/test_library_commands.py`:

````diff
--- a/tests/test_library_commands.py
+++ b/tests/test_library_commands.py
@@ -1,6 +1,8 @@
 """`library:` through the commands: `plan`, `apply`, `by-hand` and `doctor` on a device whose games go on its card, with ES-DE from
 extra-apks/, against the stand-in tool."""
 
+import json
+
 import pytest
 
 from tests.apkbuild import make_apk
@@ -44,26 +46,57 @@ def test_plan_lists_the_copies_around_the_settings(ws):
     system_files, roms, media = library_lines(text)
     assert system_files.split()[1:3] == ["system", "files"] and f"-> {CARD}/BIOS" in system_files
     assert f"-> {CARD}/ROMs" in roms and f"-> {INTERNAL}/ES-DE/downloaded_media" in media  # ES-DE was never opened
-    assert text.count("reap doesn't copy yet") == 1
+    assert text.count("reap doesn't copy the system files yet") == 1
+    assert "library: `apply` copies the games and artwork last; what is yours to do can be done meanwhile" in text
     lines = text.splitlines()
     [pick] = [at for at, each in enumerate(lines) if "pick" in each and "esde's roms folder" in each]
     assert lines.index(system_files) < pick < lines.index(roms)
     assert [call["serial"] for call in ws.calls] == ["FAKE1", "FAKE1"]
 
 
-def test_apply_says_plainly_that_it_copies_nothing(ws):
+def applied(text):
+    """What `apply` printed after its plan."""
+    return text.split("\nTHOR0001:\n")[1].splitlines()
+
+
+def test_apply_copies_last_with_everything_else_on_screen(ws):
     code, text = run(ws.root, ["apply", "--yes"], device(), web())
-    assert code == 2
-    outcomes = [each for each in text.splitlines() if "library:" in each and each.startswith("  ok")]
-    assert len(outcomes) == 3 and all("not copied: reap doesn't copy yet; run your copy tool" in each for each in outcomes)
-    assert all({"--rsync-dry-run", "--json"} <= set(call["argv"]) for call in ws.calls)
+    lines = applied(text)
+    starts = lines.index("  the games copy starts now: 3.0 GB. What is listed above is yours to do meanwhile. Ctrl-C stops it; the next apply"
+                         " goes on from there")
+    assert any("esde's roms folder" in each for each in lines[:starts])
+    assert [each.rsplit(" in ", 1)[0] for each in lines[starts + 1 :]] == [
+        "  the artwork copy starts now: 1.0 GB. Ctrl-C stops it; the next apply goes on from there",
+        "  ok    library: games for 1 system copied", "  ok    library: artwork for 1 system copied",
+        "  `reap by-hand` lists what is yours to do, at any time"]
+    assert code == 2 and ws.copied == ["roms", "media"]  # the picks and the system files are yours
+    _, text = run(ws.root, ["plan"], device(), web())
+    assert [each.split()[1] for each in library_lines(text)] == ["system"]
+
+
+def test_the_copying_run_leaves_state_json_to_a_second_one(ws):
+    state = ws.root / "var" / "devices" / "THOR0001" / "state.json"
+    ws.copies(writes={str(state): '{"from": "the second run"}'})
+    run(ws.root, ["apply", "--yes"], device(), web())
+    assert ws.copied and json.loads(state.read_text()) == {"from": "the second run"}
+
+
+def test_ctrl_c_ends_the_run_with_the_next_device_untouched(ws):
+    ws.copies(systems=0, ctrl_c=True)
+    second = InstallingDevice("FAKE2", device_props(**{"ro.serialno": "THOR0002"}))
+    code, text = run(ws.root, ["apply", "--all", "--yes"], [device(), second], web())
+    assert code == 1 and ws.copied == ["roms"]
+    assert "  FAIL  library: you stopped the games copy with 3.0 GB left for 1 system: the next apply goes on from there" in text
+    assert text.splitlines()[-1] == "stopped, so nothing was done on THOR0002"
+    assert ESDE not in second.packages
 
 
 def test_by_hand_lists_the_copies(ws):
     code, text = run(ws.root, ["by-hand"], device(), web())
     assert code == 0
     under = text.split("\nlibrary\n")[1].split("\n\n")[0].splitlines()
-    assert len(under) == 3 and all(each.startswith("  to do  copy the ") for each in under)
+    assert len(under) == 1 and under[0].startswith("  to do  copy the system files ")  # `apply` copies the rest
+    assert "`reap apply` still has changes of its own to make" in text
 
 
 @pytest.mark.parametrize("command", [["plan"], ["apply", "--yes"], ["by-hand"]])
@@ -96,7 +129,7 @@ def test_a_library_nobody_checked_is_never_nothing_to_do(ws):
     _, text = run(ws.root, ["plan"], dev, web())
     assert "nothing else to do" in text and "  nothing to do" not in text
     _, text = run(ws.root, ["by-hand"], dev, web())
-    assert "1 thing for you to do" in text and "  check  copy what is left of your library, which reap couldn't see" in text
+    assert "1 thing for you to do" in text and "  check  run `reap apply` again once reap can see your library" in text
 
 
 def test_doctor_says_whether_each_command_starts(tmp_path):
````

- [x] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_library_step.py tests/test_library_commands.py` fails, on what this task adds.
- [x] **Step 3: the code.** Apply:

`src/reap/library/step.py`:

````diff
--- a/src/reap/library/step.py
+++ b/src/reap/library/step.py
@@ -1,24 +1,28 @@
 """The library's two steps (docs/topics/library.md#the-two-steps): the system files before the settings step, the games and the
-artwork last. Each asks your copy tool what a copy would do to this device, checks the answer and lists what is left.
-`apply` doesn't copy yet: it lists the same copies as yours to do."""
+artwork last. Each asks your copy tool what a copy would do to this device, checks the answer and lists what is left. The games
+step then has the tool copy it; the files step doesn't yet, and lists the same copies as yours to do."""
 
 from __future__ import annotations
 
 from collections.abc import Callable
 from dataclasses import dataclass, field
+from pathlib import Path
 
 from reap.appdata import Apps
 from reap.config.library import Library, library_of
 from reap.config.paths import volume_of, your_folder
 from reap.errors import LibraryError
-from reap.library.check import Room, disagreement, room, size
+from reap.library import record
+from reap.library.check import Room, disagreement, duration, room, size
 from reap.library.report import MISSING, NO_PLACE, NONE_IN_LIBRARY, Refusal, Report
-from reap.library.tool import ask
+from reap.library.tool import ask, copy
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
 
 WORDS = {"system_files": "system files", "games": "games", "artwork": "artwork"}
 ON = {"card": "the card", "internal": "internal storage"}
-NOT_YET = "library: reap doesn't copy yet, so `apply` leaves these to you: run your copy tool"
+NOT_YET = "library: reap doesn't copy the system files yet, so `apply` leaves them to you: run your copy tool"
+GOES_ON = "the next apply goes on from there"
+SPEED_FROM = 10**9  # bytes: a smaller copy is mostly the tool getting ready, and says nothing of how long a large one takes
 
 
 @dataclass(frozen=True)
@@ -37,13 +41,14 @@ class Copying:
 
 @dataclass
 class LibraryPlan:
-    """One step's data. `taken` is what its copies add to each storage. `stopped` says the tool gave no report, so the other
-    step doesn't ask again."""
+    """One step's data. `taken` is what its copies add to each storage. `stopped` says the tool gave no report or a copy is
+    running, so the other step doesn't ask. `speed` is what the last games copy to this device ran at, in bytes a second."""
 
     report: Report | None = None
     copies: list[Copying] = field(default_factory=list)
     taken: dict[str, int] = field(default_factory=dict)
     stopped: bool = False
+    speed: float | None = None
 
 
 def _count(number: int, what: str) -> str:
@@ -59,13 +64,30 @@ def _names(systems: list[str]) -> str:
     return systems[0] if len(systems) == 1 else f"{', '.join(systems[:-1])} and {systems[-1]}"
 
 
-def _unchecked(plan: StepPlan, why: str) -> None:
-    """Something reap couldn't look at: a note, and a line for `reap by-hand`, since what is left to copy is still yours."""
-    plan.notes.append(f"library: {why}")
-    plan.asked.append(Asked("library", f"copy what is left of your library, which reap couldn't see: {why}", unseen=True))
+def _folder(run: DeviceRun) -> Path:
+    """Where the record and the lock of this device's copies are: beside its state.json."""
+    return run.ctx.workspace.device_dir(run.facts.serial)
+
+
+def _unchecked(plan: StepPlan, why: str, last: str = "") -> None:
+    """Something reap couldn't look at: a note, with what the `last` report said, and a line for `reap by-hand`."""
+    plan.notes.append(f"library: {why}{last}")
+    plan.asked.append(Asked("library", f"run `reap apply` again once reap can see your library: {why}", unseen=True))
     plan.unchecked = True
 
 
+def _last(run: DeviceRun, kinds: tuple[str, ...]) -> str:
+    """What the last reports said of these kinds, as a sentence to add; "" when there was none. Its day is the oldest one's."""
+    on_record = record.load(_folder(run)).kinds
+    known = {kind: on_record[kind] for kind in kinds if kind in on_record}
+    if not known:
+        return ""
+    day = min(each.asked for each in known.values()).astimezone().date()
+    if left := sum(each.bytes for each in known.values()):
+        return f". It last reported {size(left)} still to copy on {day}"
+    return f". It last reported {'everything' if len(known) == len(kinds) else _names([f'the {WORDS[kind]}' for kind in known])} copied on {day}"
+
+
 class _LibraryStep:
     name: str
 
@@ -73,10 +95,17 @@ class _LibraryStep:
         self.apps = apps if apps is not None else Apps()
 
     def _start(self, run: DeviceRun, *kinds: str) -> tuple[Library | None, list[str], StepPlan]:
-        """The device's library, the kinds of this step it copies, and a plan with nothing in it yet."""
-        library = library_of(run.values)
-        wanted = [kind for kind in kinds if library is not None and kind in library.copy and _systems(run)]
-        return library, wanted, StepPlan(self.name, data=LibraryPlan(), idle=True)
+        """The device's library, the kinds of this step it copies, and a plan with nothing in it yet. While another run copies to
+        this device there is no kind to copy, and the plan says so."""
+        library, plan = library_of(run.values), StepPlan(self.name, data=LibraryPlan(), idle=True)
+        if library is None or not library.copy or not _systems(run):
+            return library, [], plan
+        if (who := record.holder(_folder(run))) is not None:
+            plan.notes.append(f"library: reap is copying to this device now ({who}): left out of this run")
+            plan.unchecked = plan.data.stopped = True
+            return library, [], plan
+        plan.data.speed = record.load(_folder(run)).speed
+        return library, [kind for kind in kinds if kind in library.copy], plan
 
     def _ask(self, run: DeviceRun, plan: StepPlan, library: Library, kinds: list[str], artwork_on: str | None = None) -> Report | None:
         """The tool's report, which `plan` then has; None, with why in the plan, when it gave none or had nothing to compare."""
@@ -90,12 +119,13 @@ class _LibraryStep:
             return None
         if isinstance(got, Refusal):
             if got.unreachable:
-                _unchecked(plan, f"couldn't reach your library or the device ({got.message}): not checked")
+                _unchecked(plan, f"couldn't reach your library or the device ({got.message}): not checked", _last(run, library.copy))
             else:
                 plan.problems.append(f"library: your copy tool refuses: {got.message}")
             plan.data.stopped = True
             return None
         plan.data.report = got
+        record.save(_folder(run), {kind: sum(each.send_bytes for each in got.of(kind)) for kind in kinds if not got.missing(kind)})
         gone = [WORDS[kind] for kind in kinds if got.missing(kind)]
         if gone:
             _unchecked(plan, f"your library's machine has no folder of {' or '.join(gone)} for any of these systems: is the library's"
@@ -121,13 +151,13 @@ class _LibraryStep:
         left = [each for each in transfers if each.send_files]
         whole = sum(each.bytes for each in transfers)
         amount = size(here.need) if here.need == whole else f"{size(here.need)} of {size(whole)} still to copy"
+        speed = plan.data.speed if kind == "games" else None  # thousands of small pictures go at a speed of their own
+        takes = f"; about {duration(here.need / speed)} at the last copy's {speed / 10**6:.1f} MB/s" if speed else ""
         plan.lines.append(f"  {'library':<16} {WORDS[kind]:<14} {_count(len(left), 'system')}, {amount} -> {root}"
-                          f"   (fits: {size(here.spare)} spare, keeping {here.keep / 10**9:g})")
-        copying = Copying(kind, len(left), here.need, root)
-        plan.data.copies.append(copying)
+                          f"   (fits: {size(here.spare)} spare, keeping {here.keep / 10**9:g}{takes})")
+        plan.data.copies.append(Copying(kind, len(left), here.need, root))
         plan.data.taken[here.storage] = plan.data.taken.get(here.storage, 0) + here.need
-        plan.asked.append(Asked("library", f"copy the {copying.text} with your copy tool: reap doesn't copy yet", unseen=False))
-        plan.changes = plan.waiting = True
+        plan.changes = True
         plan.idle = False
 
     def _files_or_games(
@@ -154,9 +184,70 @@ class _LibraryStep:
         self._list(plan, kind, root, here)
         return True
 
-    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
-        return [Outcome(True, f"library: {copying.text} not copied: reap doesn't copy yet; run your copy tool", pending=True)
-                for copying in plan.data.copies]
+    def _copy(self, run: DeviceRun, plan: StepPlan, aside: str = "") -> list[Outcome]:
+        """The step's copies made, a kind at a time, and what became of each. `aside` is what the line before the first one adds.
+        Nothing is asked before a copy: the tool works out for itself what the device lacks, and whether there is room."""
+        library, outcomes, copies = library_of(run.values), [], plan.data.copies
+        try:
+            with record.hold(_folder(run)) as lock:
+                if lock is None:
+                    return [Outcome(True, "library: another run is copying to this device now: left to that one")]
+                for index, copying in enumerate(copies):
+                    print(f"  the {WORDS[copying.kind]} copy starts now: {size(copying.bytes)}.{'' if index else aside} Ctrl-C stops it;"
+                          f" {GOES_ON}", file=run.ctx.out, flush=True)
+                    outcome, goes_on = self._copy_one(run, plan.data.report, library, copying, lock)
+                    outcomes.append(outcome)
+                    if not goes_on:
+                        outcomes += [Outcome(False, f"library: {later.text} not copied: this run ended with the {WORDS[copying.kind]} copy")
+                                     for later in copies[index + 1 :]]
+                        break
+        except LibraryError as exc:
+            outcomes.append(Outcome(False, f"library: {exc}"))
+        return outcomes
+
+    def _copy_one(self, run: DeviceRun, report: Report, library: Library, copying: Copying, lock: int) -> tuple[Outcome, bool]:
+        """One kind copied, and what a new report says of it: the tool's exit code alone doesn't say what the device has now. Also
+        whether another copy can follow."""
+        kind, what = copying.kind, WORDS[copying.kind]
+        on = report.of(kind)[0].storage if kind == "artwork" else None
+        ended = copy(library, run.device.connection_id, kind, _systems(run), on, lock)
+        stopped = ended.stopped
+        try:
+            left = self._left(run, report, library, kind, on, stopped)
+        except KeyboardInterrupt:  # you don't want to wait for the answer: the copy itself is over
+            left, stopped = None, True
+        how = f"you stopped the {what} copy" if ended.stopped else f"the {what} copy {{}} (exit {ended.code})"
+        if left is None:
+            fine = ended.code == 0 and not ended.stopped
+            how = how.format("ended" if fine else "stopped")
+            return Outcome(fine, f"library: {how} and reap can't ask what is left: run plan", pending=fine, stopped=stopped), False
+        sent = copying.bytes - sum(left.values())
+        speed = sent / ended.seconds if kind == "games" and sent >= SPEED_FROM and ended.seconds else None
+        record.save(_folder(run), {kind: sum(left.values())}, speed)
+        if not left:
+            text = f"library: {what} for {_count(copying.systems, 'system')} copied in {duration(ended.seconds)}"
+            return Outcome(True, text, stopped=ended.stopped), not ended.stopped
+        still = _names(list(left)) if not ended.stopped else _count(len(left), "system")
+        text = f"library: {how.format('ended')} with {size(sum(left.values()))} left for {still}: {GOES_ON}"
+        return Outcome(False, text, stopped=ended.stopped), not ended.stopped
+
+    def _left(
+        self, run: DeviceRun, before: Report, library: Library, kind: str, on: str | None, stopped: bool
+    ) -> dict[str, int] | None:
+        """What a new report has left of a kind just copied, in bytes by system; None when there is no such report. A system the
+        copy was for that the report has no folder of counts as left: the library's disk may be gone, with its machine still
+        answering."""
+        print(f"asking your copy tool what is left of the {WORDS[kind]}, which can take minutes"
+              + (": Ctrl-C again leaves that out" if stopped else ""), file=run.ctx.err, flush=True)
+        try:
+            got = ask(library, run.device.connection_id, [kind], _systems(run), on)
+        except LibraryError:
+            return None
+        if isinstance(got, Refusal) or got.missing(kind):
+            return None
+        there = {each.system for each in got.of(kind)}
+        lost = {each.system: each.send_bytes for each in before.of(kind) if each.send_files and each.system not in there}
+        return {**{each.system: each.send_bytes for each in got.of(kind) if each.send_files}, **lost}
 
 
 def _free(here: Room) -> str:
@@ -172,10 +263,21 @@ class LibraryFilesStep(_LibraryStep):
             return plan
         root = your_folder(run.values["device"]["storage"], run.values["settings"]["folders"]["system_files"])
         self._files_or_games(plan, "system_files", root, "settings.folders.system_files", {each: each for each in _systems(run)}, {})
-        if plan.data.copies:
+        for copying in plan.data.copies:
+            plan.asked.append(Asked("library", f"copy the {copying.text} with your copy tool: reap doesn't copy them yet", unseen=False))
             plan.notes.append(NOT_YET)
+            plan.waiting = True
         return plan
 
+    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
+        return [Outcome(True, f"library: {copying.text} not copied: reap doesn't copy them yet; run your copy tool", pending=True)
+                for copying in plan.data.copies]
+
+
+def _something_to_do(earlier: dict[str, StepPlan]) -> bool:
+    """Whether a step before this one lists something for you to do."""
+    return any(not asked.told for step in earlier.values() for asked in step.asked)
+
 
 class LibraryGamesStep(_LibraryStep):
     name = "library games"
@@ -186,9 +288,11 @@ class LibraryGamesStep(_LibraryStep):
         self._artwork_folder = artwork
 
     def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
-        library, kinds, plan = self._start(run, "games", "artwork")
         files: StepPlan = earlier["library files"]
-        if files.data.stopped or not kinds:
+        if files.data.stopped:
+            return StepPlan(self.name, data=LibraryPlan(), idle=True)
+        library, kinds, plan = self._start(run, "games", "artwork")
+        if not kinds:
             return plan
         artwork, why = self._artwork_folder(run, earlier) if "artwork" in kinds else (None, "")
         if "artwork" in kinds and artwork is None:
@@ -207,12 +311,16 @@ class LibraryGamesStep(_LibraryStep):
             taken[storage] = taken.get(storage, 0) + count
         if artwork is not None:
             self._artwork(plan, artwork, table, taken, going)
-        if plan.data.copies and NOT_YET not in files.notes:
-            plan.notes.append(NOT_YET)
+        if plan.data.copies and _something_to_do(earlier):
+            what = _names([WORDS[copying.kind] for copying in plan.data.copies])
+            plan.notes.append(f"library: `apply` copies the {what} last; what is yours to do can be done meanwhile")
         if report.macos_files:
             plan.notes.append(f"library: {_count(report.macos_files, 'file')} macOS left on this device; your copy tool's `clean` removes them")
         return plan
 
+    def apply(self, run: DeviceRun, plan: StepPlan, earlier: dict[str, StepPlan]) -> list[Outcome]:
+        return self._copy(run, plan, " What is listed above is yours to do meanwhile." if _something_to_do(earlier) else "")
+
     def _artwork(self, plan: StepPlan, root: str, table: dict[str, str], taken: dict[str, int], going: bool) -> None:
         """The artwork: a note where the tool can't fill ES-DE's folder, a warning where it has no room. On the games' storage
         it waits for them (`going`: nothing stands in their way)."""
````

- [x] **Step 4:** the same command passes.
- [x] **Step 5:** `git add -A src tests && git commit -m "The library games step copies the games and then the artwork"`

## After the tasks

- [x] Both suites: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.
- [x] A fresh independent review of the branch against the design's row 4 and `docs/topics/library.md`.
- [x] `reap plan` and `reap apply` in a pseudo-terminal, on the simulated device, with a stand-in tool that takes its time: a copy, ^C in the middle, a
  second run beside it, the run after, and a `plan` once all is there.

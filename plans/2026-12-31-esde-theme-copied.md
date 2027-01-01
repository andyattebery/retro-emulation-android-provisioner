# ES-DE's theme, copied: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development or superpowers:executing-plans, task by task. Steps use `- [ ]`.

**Goal:** a theme named in `apps.esde.theme` that isn't on the handheld is copied there from `themes/` in the workspace, and then chosen.

**Architecture:** `settings/theme.py` looks for the theme on the device and then on your computer, and checks its choices against whichever it found. `settings/theme_copy.py`
(new) works out the copy in `plan` and makes it in `apply`: staged beside its place, checked, then renamed. The step makes the copy before ES-DE's file is written,
and drops the theme's keys where the copy didn't end well.

**Tech stack:** Python 3.11+, pytest, the repo's simulated device (`tests/fakes.py`).

**Spec:** `plans/2026-12-31-esde-settings-design.md`, piece 5; the docs are written already (`4647fa7`): `docs/topics/writing.md`, "A theme copied from your computer".

## Global constraints

- Only piece 5: nothing is fetched (6), nothing is left as changed on the device (4).
- No code outside the scanner names ES-DE. Code imports from a lower layer only (`tests/test_architecture.py`).
- The folder is staged as `<name>.reap-tmp`, and `capabilities.xml` goes last. Never over a theme that is there.
- 1 GB (`10**9` bytes) is left free. `.git` at the top of a theme isn't copied. A link inside one is a problem.
- No backslash inside an f-string's braces: Python 3.11 refuses it.
- No format number moves. No golden or expected-output tests. No handheld is touched.
- A commit is a subject line only. Nothing is pushed or merged.

## Review focus

Each has its test in Task 2:

1. Ctrl-C in the middle of the copy: no folder ES-DE would take for a theme is left, and the next run starts it again.
2. The theme on the device goes, or turns up on the computer, between `plan` and `apply`: no key is written for a theme that isn't there, and no copy is made that wasn't listed.
3. A theme got by `git clone`, one unpacked a folder too deep, or one whose file is `Capabilities.xml`, which a Mac finds as the right one.
4. A folder of the theme's name on the device that is no theme: `mv` would put the copy inside it.
5. Room that goes between `plan` and `apply`, or that is wanted on the card ES-DE's data folder is to move to.

## What the pre-flight changed (2026-12-31)

An Opus agent ran the first version on its own clone: the steps did what they say, and seven findings are fixed in the diffs below, each with a test but the last two.

1. `Capabilities.xml` on a disk that ignores case ended `plan` in a traceback: the file is looked for by its very name.
2. With a data folder still to be picked, the target, the room and what is in the way were the old folder's: they are the new one's, and `picking` is that folder.
3. Ctrl-C during the look at the files' sizes left a folder ES-DE takes for a theme: `capabilities.xml` is pushed once the rest is whole.
4. A theme named `….reap-tmp` was copied by one run and removed by the next: it is no theme.
5. A stopped copy in a data folder ES-DE has left since isn't looked for: the docs say so, and the backlog has it.
6. A device lost before the copy is not asked again.
7. Two docstrings said a choice is checked on the device.

## Files

| file | what changes |
|---|---|
| `src/reap/workspace.py` | `themes_dir` |
| `src/reap/state.py` | `record_theme(app: str, name: str, source: str) -> None`, in the section `themes` |
| `src/reap/appdata/mapping.py`, `src/reap/data/apps/esde.yaml` | `ThemeKeys.copy_to: str`, one of `folders` |
| `src/reap/settings/files.py` | `ThemeCopy`; `AppWork.theme`; `_files_in(dev, folder) -> dict[str, int]`, taken out of `system_files._tree` |
| `src/reap/settings/theme_copy.py` (new) | `on_computer`, `holds`, `free_on`, `theme_copy`, `left_themes`, `copy_theme`, `CantCopy` |
| `src/reap/settings/theme.py` | `theme_wanted(reads, keys, given, themes: Path, picking: str \| None)`, whose `ThemeWanted` has `copy`; `without_theme(files)` |
| `src/reap/settings/step.py`, `kept.py` | the line in `plan`, the copy in `apply`, the leftovers |
| `tests/fakes.py` | `push` of a folder, as adb does it; `rm -rf` of a `.reap-tmp`; `df -k`, by `free` |

---

### Task 1: where a theme comes from, goes to and is recorded

**Produces:** `Workspace.themes_dir: Path`; `DeviceState.record_theme(app, name, source)`; `ThemeKeys.copy_to: str`.

- [ ] **Step 1: the tests.** Apply:

````diff
diff --git a/tests/test_appdata_theme_block.py b/tests/test_appdata_theme_block.py
index 0971333..269facf 100644
--- a/tests/test_appdata_theme_block.py
+++ b/tests/test_appdata_theme_block.py
@@ -12,7 +12,7 @@ SETTINGS = load_settings()
 STORED = load_stored(data_dir() / "apps", "esde")
 CHOICES = {"variant": "ThemeVariant", "color_scheme": "ThemeColorScheme", "font_size": "ThemeFontSize", "aspect_ratio": "ThemeAspectRatio",
            "transitions": "ThemeTransitions"}
-BLOCK = {"file": CFG, "name": "Theme", "choices": CHOICES, "folders": ["downloaded_themes", "themes"], "describes": "capabilities.xml", "by_hand": "Main menu"}
+BLOCK = {"file": CFG, "name": "Theme", "choices": CHOICES, "folders": ["downloaded_themes", "themes"], "copy_to": "themes", "describes": "capabilities.xml", "by_hand": "Main menu"}
 
 
 def mapping(tmp_path, extra="", **changed):
@@ -52,6 +52,7 @@ def test_a_scan_that_says_nothing_of_themes_and_a_by_hand_mapping_take_no_theme_
     ({"describes": "theme/capabilities.xml"}, "theme: describes is a file at the top of a theme's folder"),
     ({"folders": "themes"}, "theme: folders is a list of places"),
     ({"by_hand": ""}, "theme: by_hand is non-empty text"),
+    ({"copy_to": "data"}, "theme: copy_to is one of folders, not 'data'"),
 ])
 def test_a_theme_blocks_shape_is_checked(tmp_path, changed, problem):
     with pytest.raises(ConfigError) as info:
````

- [ ] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_appdata_theme_block.py`. Expected: fails, `copy_to` is unknown.
- [ ] **Step 3: the code.** Apply:

````diff
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index 6035f63..568c5cf 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -297,12 +297,13 @@ class Shader:
 class ThemeKeys:
     """How a frontend is told which theme to use (docs/topics/scanning.md#appyaml-the-mapping): in `file`, the key that holds the
     theme's `name` and the one of each of its `choices`; `folders`, the places it keeps themes in, the one it prefers first;
-    `describes`, the file in a theme's folder that declares its choices; and `by_hand`, where in the app you get a theme."""
+    `copy_to`, the one of them reap copies a theme to; `describes`, the file in a theme's folder that declares its choices; and `by_hand`, where in the app you get a theme."""
 
     file: str
     name: tuple[str, ...]
     choices: dict[str, tuple[str, ...]]
     folders: tuple[str, ...]
+    copy_to: str
     describes: str
     by_hand: str
 
@@ -320,6 +321,8 @@ class ThemeKeys:
         if not isinstance(self.folders, (list, tuple)) or not self.folders or not all(isinstance(place, str) for place in self.folders):
             raise ValueError(f"folders is a list of places, not {self.folders!r}")
         object.__setattr__(self, "folders", tuple(self.folders))
+        if self.copy_to not in self.folders:
+            raise ValueError(f"copy_to is one of folders, not {self.copy_to!r}")
 
     def keys(self) -> tuple[tuple[str, ...], ...]:
         return self.name, *self.choices.values()
diff --git a/src/reap/appdata/themes.py b/src/reap/appdata/themes.py
index 60f7778..7c7d5dd 100644
--- a/src/reap/appdata/themes.py
+++ b/src/reap/appdata/themes.py
@@ -226,7 +226,7 @@ def read_capabilities(text: str, words: ThemeWords) -> Theme:
 
 def theme_line(themes: Themes, key: str, value: Any) -> str | None:
     """What is wrong with one line of a config's `apps.<app>.theme` by its form, or None: each is text, and the theme's name is a
-    folder's that the frontend takes for a theme. Whether the theme has a choice is for the theme on the device to say."""
+    folder's that the frontend takes for a theme. Whether the theme has a choice is for the theme itself to say."""
     if not isinstance(value, str) or not value:
         return f"expected text, not {value!r}{_QUOTE_IT if isinstance(value, (bool, int, float)) else ''}"
     if key != "name":
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index d9dbff9..38c0bb4 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -560,7 +560,7 @@ def _check_data_folder(value, here, app, problems, apps) -> None:
 
 def _check_theme(value, path, app, problems, apps) -> None:
     """A tier's `apps.<app>.theme`, for an app whose mapping has a theme block (docs/topics/settings.md#es-des-theme): its name and its
-    choices by their form. Whether the theme is there and has them is for the settings step to see on the device."""
+    choices by their form. Whether there is such a theme and it has them is for the settings step to see."""
     try:
         mapping = apps.mapping(app)
     except ConfigError:  # one that doesn't load is that app's problem in `plan`
diff --git a/src/reap/data/apps/esde.yaml b/src/reap/data/apps/esde.yaml
index 9fdbc81..823a516 100644
--- a/src/reap/data/apps/esde.yaml
+++ b/src/reap/data/apps/esde.yaml
@@ -7,6 +7,7 @@ theme:
   name: Theme
   choices: {variant: ThemeVariant, color_scheme: ThemeColorScheme, font_size: ThemeFontSize, aspect_ratio: ThemeAspectRatio, transitions: ThemeTransitions}
   folders: [downloaded_themes, themes]  # ES-DE takes a theme in both from the first
+  copy_to: themes  # a file adb makes in the other, ES-DE's downloader can't change
   describes: capabilities.xml
   by_hand: Main menu > UI Settings > Theme downloader
 settings:
diff --git a/src/reap/state.py b/src/reap/state.py
index e81a2d4..d06a800 100644
--- a/src/reap/state.py
+++ b/src/reap/state.py
@@ -11,7 +11,7 @@ from pathlib import Path
 
 EMPTY = {
     "pack": None, "apps": {}, "cores": {}, "retroarch": {}, "obtainium_import": None, "settings": {}, "places": {},
-    "presets": {}, "options": {},
+    "presets": {}, "options": {}, "themes": {},
 }
 
 
@@ -233,6 +233,11 @@ class DeviceState:
                     name: [old, new, was_typed and names[name]] for name, (old, new, was_typed) in record.get("begun", {}).items() if name in names
                 }
 
+    def record_theme(self, app: str, name: str, source: str) -> None:
+        """A theme reap copied to the device from `source`, its folder in the workspace. Nothing goes by it: the folders on the device say
+        what is there."""
+        self.data["themes"].setdefault(app, {}).setdefault("copied", {})[name] = {"from": source, "at": now()}
+
     def save(self) -> None:
         """Writes the file only where something changed since this run last read or wrote it: during the long copy of a library
         another run may be the one that writes here (docs/topics/library.md#a-second-run-beside-the-copy)."""
diff --git a/src/reap/workspace.py b/src/reap/workspace.py
index 8a49846..4d9e3d4 100644
--- a/src/reap/workspace.py
+++ b/src/reap/workspace.py
@@ -16,6 +16,11 @@ class Workspace:
     def secrets_path(self) -> Path:
         return self.root / "secrets.yaml"
 
+    @property
+    def themes_dir(self) -> Path:
+        """Where you keep a frontend's themes, for reap to copy to a device (docs/topics/writing.md#a-theme-copied-from-your-computer)."""
+        return self.root / "themes"
+
     @property
     def var(self) -> Path:
         return self.root / "var"
````

- [ ] **Step 4:** the same command passes, and so does `tests/test_state.py`.
- [ ] **Step 5:** commit, `ES-DE's theme, copied: where a theme comes from and goes to`.

### Task 2: the copy

**Consumes:** Task 1's three names.
**Produces:** what the table above lists for `settings/`.

- [ ] **Step 1: the simulated device and the tests.** Apply:

````diff
diff --git a/tests/fakes.py b/tests/fakes.py
index d1c847b..4930b57 100644
--- a/tests/fakes.py
+++ b/tests/fakes.py
@@ -39,8 +39,9 @@ class FakeDevice:
     """A scripted device, its files in `remote_files` and `remote_dirs`. It answers a command a test gave a handler (`on`), and:
 
     - `getprop`, `pm list packages` and `dumpsys package`, from `props`, `packages` and `dumpsys`;
-    - `mkdir -p`; `cp` with no flags; `mv`, onto a path that isn't there; `mv -n`; and `rm -f`, of a `.reap-tmp` copy only,
-      each listed in `deleted`;
+    - `mkdir -p`; `cp` with no flags; `mv`, onto a path that isn't there; `mv -n`; and `rm -f` and `rm -rf`, of a `.reap-tmp` copy only,
+      each file listed in `deleted`;
+    - `df -k`, with `free` bytes free on whatever storage;
     - `ls -A1`; `find <folder> -type f`, with each file's size; `stat -c %s`; and `cmp -s`, for some pairs;
     - `if [ -e … ]` with an `echo`, and `if [ ! -e … ]` with one of the commands above;
     - `if cd <folder> …`, Obtainium's app list: the `.json` files in it, or that there is no such folder;
@@ -74,6 +75,7 @@ class FakeDevice:
         self.deleted: list[str] = []
         self.reads: list[str] = []
         self.streams: list[list] = []
+        self.free = 64 * 10**9
         self._handlers: list[tuple[str, Callable[[str], str]]] = []
 
     def on(self, prefix: str, handler: Callable[[str], str]) -> None:
@@ -94,7 +96,7 @@ class FakeDevice:
         if command.startswith("dumpsys package "):
             package = command.split()[-1]
             return self.dumpsys.get(package, f"Unable to find package: {package}\n")
-        if command.startswith(("mkdir -p ", "cp ", "rm -f ", "ls -A1 ", "mv ", "if [ ! -e ")):
+        if command.startswith(("mkdir -p ", "cp ", "rm -f ", "rm -rf ", "ls -A1 ", "mv ", "if [ ! -e ")):
             words, _, then = command.partition(" && ")
             said = [self._on_files(shlex.split(each)) for each in (words, then) if each]
             if None not in said:
@@ -116,6 +118,9 @@ class FakeDevice:
                 asked, inside = words[1], f"{self._real(words[1])}/"  # it prints the folder by the name it was given
                 files = [(path, data) for path, data in self.remote_files.items() if path.startswith(inside)]
                 return "".join(f"{len(data)} {asked}/{path.removeprefix(inside)}\n" for path, data in files)
+        if command.startswith("df -k ") and len(command.split()) == 3:
+            return ("Filesystem     1K-blocks     Used Available Use% Mounted on\n"
+                    f"/dev/fuse      112345678 {112345678 - self.free // 1024} {self.free // 1024}  42% /storage/emulated\n")
         raise AssertionError(f"FakeDevice: unexpected shell command {command!r}")
 
     def _real(self, path: str) -> str:
@@ -139,10 +144,17 @@ class FakeDevice:
             return ""
         if words[:3] == ["stat", "-c", "%s"] and len(words) == 4:
             return f"{len(self.remote_files[words[3]])}\n"
-        if words[0] == "rm" and len(words) == 3 and words[2].endswith(".reap-tmp"):
+        if words[:2] == ["rm", "-f"] and len(words) == 3 and words[2].endswith(".reap-tmp"):
             if self.remote_files.pop(words[2], None) is not None:
                 self.deleted.append(words[2])
             return ""
+        if words[:2] == ["rm", "-rf"] and len(words) == 3 and words[2].endswith(".reap-tmp"):
+            gone = [path for path in self.remote_files if path == words[2] or path.startswith(words[2] + "/")]
+            self.deleted += gone
+            for path in gone:
+                del self.remote_files[path]
+            self.remote_dirs -= {path for path in self.remote_dirs if path == words[2] or path.startswith(words[2] + "/")}
+            return ""
         if words[0] == "ls" and len(words) == 3:
             inside = words[2].rstrip("/") + "/"
             paths = [*self.remote_files, *self.remote_dirs]
@@ -187,6 +199,12 @@ class FakeDevice:
         return gen()
 
     def push(self, local: Path, remote: str) -> None:
+        """As adb does, a folder goes into one that is there, under its own name, and else is the one named."""
+        if Path(local).is_dir():
+            into = f"{remote}/{Path(local).name}" if self.exists(remote) else remote
+            for each in sorted(path for path in Path(local).rglob("*") if path.is_file()):
+                self.push(each, f"{into}/{each.relative_to(local).as_posix()}")
+            return
         self.pushed[remote] = self.remote_files[self._real(remote)] = Path(local).read_bytes()
 
     def pull(self, remote: str, local: Path) -> None:
diff --git a/tests/test_settings_secrets.py b/tests/test_settings_secrets.py
index 8314872..2ae0c10 100644
--- a/tests/test_settings_secrets.py
+++ b/tests/test_settings_secrets.py
@@ -171,7 +171,7 @@ def test_a_leftover_the_device_wont_remove_fails_and_the_rest_goes_on_unless_the
         refusals.clear()
         return ""
 
-    b.dev.on("rm -f ", remove)
+    b.dev.on("rm -rf ", remove)
     b.dev.on("true", alive)
     outcomes = b.step.apply(b.run, plan, b.earlier)
     assert not outcomes[0].ok and outcomes[0].message.endswith("a copy that a stopped run left: refused")
@@ -183,7 +183,7 @@ def test_a_leftover_the_device_wont_remove_fails_and_the_rest_goes_on_unless_the
     c = nova_bench(tmp_path / "lost")
     c.dev.remote_files[f"{CFG_PATH}.reap-tmp"] = b"x"
     plan = c.step.plan(c.run, c.earlier)
-    for command in ("rm -f ", "true"):
+    for command in ("rm -rf ", "true"):
         c.dev.on(command, gone)
     lost = c.step.apply(c.run, plan, c.earlier)
     assert [each.ok for each in lost] == [False, False] and lost[1].message == f"retroarch: {NOT_ATTEMPTED}"
diff --git a/tests/test_settings_theme_copy.py b/tests/test_settings_theme_copy.py
new file mode 100644
index 0000000..b6aa7a3
--- /dev/null
+++ b/tests/test_settings_theme_copy.py
@@ -0,0 +1,294 @@
+"""A theme of yours copied to ES-DE's themes folder, on a simulated device (docs/topics/writing.md#a-theme-copied-from-your-computer)."""
+
+import pytest
+
+from reap.errors import DeviceError
+from reap.install.apply import NOT_ATTEMPTED
+from reap.run import Outcome
+from tests.test_settings_formats import ES
+from tests.test_settings_step import ES_SETTINGS, STORAGE, nova_device, set_lines
+from tests.test_settings_theme import BY_HAND, DOWNLOADED, GET, MADE_UP, WAITS, changes, opened, themed  # noqa: F401
+
+GB = 10**9
+NAME = "made-up-es-de"
+STAGED = f"{BY_HAND}/{NAME}.reap-tmp"
+FILES = {"capabilities.xml": MADE_UP, "theme.xml": b"<theme/>", "art/snes/logo.svg": b"<svg/>", "art/zz.png": b"png"}
+SIZE = sum(map(len, FILES.values()))
+LINE = f"  {'copy theme':<16} {'esde':<14} {NAME} -> {BY_HAND}   ({SIZE} B, 4 files)"
+COPIED = Outcome(True, f"esde: copied {NAME} to {BY_HAND}")
+NOT_COPIED = f"esde: {NAME} not copied to {BY_HAND}: "
+
+
+@pytest.fixture
+def yours(tmp_path):
+    """The theme in the workspace, as `git clone` leaves one."""
+    return put(tmp_path / "themes" / NAME, {**FILES, ".git/HEAD": b"ref: refs/heads/main\n", ".git/objects/pack": b"x" * 5000})
+
+
+def put(folder, files):
+    for name, data in files.items():
+        (folder / name).parent.mkdir(parents=True, exist_ok=True)
+        (folder / name).write_bytes(data)
+    return folder
+
+
+def under(dev, folder):
+    return {path.removeprefix(f"{folder}/"): data for path, data in dev.remote_files.items() if path.startswith(f"{folder}/")}
+
+
+def test_a_theme_on_your_computer_is_copied_and_chosen_in_one_run_and_a_second_plan_is_quiet(tmp_path, opened, yours):
+    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}")
+    assert LINE in b.plan.lines and set(changes(b.plan)) == {"Theme", "ThemeVariant"} and b.plan.problems == b.plan.notes == b.plan.asked == []
+    assert b.plan.changes and not b.plan.waiting and not opened.pushed
+    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
+    assert under(opened, BY_HAND) == {f"{NAME}/{name}": data for name, data in FILES.items()}  # and nothing of .git
+    assert list(opened.pushed)[:4][-1] == f"{STAGED}/capabilities.xml"  # until then it is no theme to ES-DE
+    record = b.run.state.data["themes"]["esde"]["copied"][NAME]
+    assert record["from"] == f"themes/{NAME}" and record["at"]
+    again = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}").plan
+    assert again.lines == [] and not again.changes
+
+
+def test_a_theme_chosen_already_is_copied_all_the_same(tmp_path, opened, yours):
+    opened.remote_files[ES_SETTINGS] = ES.replace(b"</", b"</", 1) + f'<string name="Theme" value="{NAME}" />\n'.encode()
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    assert b.plan.lines == [LINE] and b.plan.changes
+    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED]
+
+
+def test_its_choices_are_checked_against_the_copy_on_your_computer_and_its_name_is_as_its_folder_has_it(tmp_path, opened):
+    put(tmp_path / "themes" / "Made-Up-ES-DE", FILES)
+    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: carousel, color_scheme: dark}}")
+    assert b.plan.problems == ["esde: Made-Up-ES-DE has no variant 'carousel'; it has: grid, list"]
+    assert changes(b.plan)["Theme"].startswith("(absent) -> 'Made-Up-ES-DE'") and "ThemeColorScheme" in changes(b.plan)
+    b.step.apply(b.run, b.plan, b.earlier)
+    assert f"{BY_HAND}/Made-Up-ES-DE/theme.xml" in opened.remote_files
+
+
+@pytest.mark.parametrize("folder", [DOWNLOADED, BY_HAND])
+def test_a_theme_that_is_there_is_never_copied_over(tmp_path, opened, yours, folder):
+    opened.remote_files[f"{folder}/Made-Up-es-de/capabilities.xml"] = MADE_UP.replace(b'"grid"', b'"older"')
+    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: older}}")
+    assert b.plan.problems == [] and not any("copy theme" in line for line in b.plan.lines)
+    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
+    assert list(under(opened, folder)) == ["Made-Up-es-de/capabilities.xml"]
+
+
+def test_a_folder_of_that_name_that_is_no_theme_is_left_and_said(tmp_path, opened, yours):
+    opened.remote_files[f"{BY_HAND}/Made-Up-ES-DE/theme.xml"] = b"yours"
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    assert b.plan.problems == [f"esde: {NAME} isn't copied: {BY_HAND}/Made-Up-ES-DE is there and has no capabilities.xml, so it is no theme to esde,"
+                               " and reap replaces none; remove it, then run plan again"]
+    assert b.plan.lines == []
+    opened.remote_files[f"{DOWNLOADED}/{NAME}/theme.xml"] = opened.remote_files.pop(f"{BY_HAND}/Made-Up-ES-DE/theme.xml")  # ES-DE passes it over there
+    assert LINE in themed(tmp_path, opened, f"{{name: {NAME}}}").plan.lines
+
+
+def test_before_es_de_has_made_its_settings_file_the_copy_waits(tmp_path, opened, yours):
+    del opened.remote_files[ES_SETTINGS]
+    b = themed(tmp_path, opened, f"{{name: {NAME}, variant: list}}")
+    waits = "once you have opened esde and it has made es_settings.xml"
+    assert b.plan.lines[0] == LINE.replace("4 files)", f"4 files; {waits})") and set(changes(b.plan)) >= {"Theme", "ThemeVariant"}
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert outcomes[0] == Outcome(True, f"esde: {NAME} is copied {waits}; do that, then run again", pending=True) and all(each.pending for each in outcomes)
+    assert not opened.pushed and "themes" not in {path.split("/")[-1] for path in opened.remote_dirs}
+    opened.remote_files[ES_SETTINGS] = ES  # opened since that plan, which listed the copy and the keys
+    assert b.step.apply(b.run, b.plan, b.earlier) == [COPIED, Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
+    assert NAME.encode() in opened.remote_files[ES_SETTINGS]
+
+
+def test_a_handheld_with_no_es_de_lists_the_copy_and_the_keys(tmp_path, yours):
+    b = themed(tmp_path, nova_device(), f"{{name: {NAME}}}", outcome="install")
+    assert any("copy theme" in line and "once you have opened esde" in line for line in b.plan.lines) and set(changes(b.plan)) >= {"Theme"}
+
+
+def test_with_its_data_folder_still_to_be_picked_the_copy_waits_for_the_pick(tmp_path, opened, yours):
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}, data_folder: Emulators/ES-DE")
+    line = LINE.replace("/ES-DE/", "/Emulators/ES-DE/").replace("4 files)", "4 files; once you have picked its data folder)")
+    assert line in b.plan.lines
+    assert set_lines(b.plan) == [] and WAITS in b.plan.notes
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert Outcome(True, f"esde: {NAME} is copied once you have picked its data folder; do that, then run again", pending=True) in outcomes
+    assert not opened.pushed and opened.remote_files[ES_SETTINGS] == ES
+
+
+@pytest.mark.parametrize("full, fits", [(f"{STORAGE}", True), ("/storage/1234-ABCD", False)])
+def test_the_room_that_counts_is_where_the_data_folder_is_going(tmp_path, opened, yours, full, fits):
+    opened.on(f"df -k {full}", lambda command: "Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/fuse 100 90 10 90% /x\n")
+    opened.remote_files[f"{BY_HAND}/{NAME}/theme.xml"] = b"in the folder ES-DE is to leave"
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}, data_folder: /storage/1234-ABCD/ES-DE")
+    assert any("copy theme" in line for line in b.plan.lines) is fits
+    assert b.plan.problems == ([] if fits else [
+        f"esde: {NAME} needs {SIZE} B and the card has 10.2 KB free, 1.0 GB of it to be left free: not copied"])
+
+
+def test_a_data_folder_picked_since_the_plan_gets_the_theme_and_its_keys_wait_for_a_plan(tmp_path, opened, yours):
+    theme, new = f"{{name: {NAME}}}, data_folder: Emulators/ES-DE", f"{STORAGE}/Emulators/ES-DE"
+    b = themed(tmp_path, opened, theme)
+    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "primary%3AEmulators%2FES-DE")
+    opened.remote_files[f"{new}/settings/es_settings.xml"] = opened.remote_files.pop(ES_SETTINGS)
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)  # the plan listed the copy, to that folder, and no key
+    assert Outcome(True, f"esde: copied {NAME} to {new}/themes") in outcomes
+    assert Outcome(False, "esde: es_settings.xml Theme: not in the plan; run plan again") in outcomes
+    b = themed(tmp_path, opened, theme)
+    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 1 key in es_settings.xml")]
+
+
+def test_a_copy_goes_only_where_the_plan_said(tmp_path, opened, yours):
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    opened.grant_table = opened.grant_table.replace("primary%3AES-DE", "primary%3AMine")  # another data folder picked in ES-DE since
+    opened.remote_files[f"{STORAGE}/Mine/settings/es_settings.xml"] = opened.remote_files.pop(ES_SETTINGS)
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert Outcome(False, f"esde: copying the theme {NAME} to {STORAGE}/Mine/themes: not in the plan; run plan again") in outcomes and not opened.pushed
+    assert opened.remote_files[f"{STORAGE}/Mine/settings/es_settings.xml"] == ES
+
+
+@pytest.mark.parametrize("at", ["push", "look"])
+def test_a_copy_that_was_stopped_leaves_no_theme_and_the_next_run_starts_it_again(tmp_path, opened, yours, monkeypatch, at):
+    push = opened.push
+
+    def stop(local, remote):
+        if "capabilities.xml" in remote:
+            raise KeyboardInterrupt
+        push(local, remote)
+
+    def stop_looking(command):
+        raise KeyboardInterrupt
+
+    if at == "push":
+        monkeypatch.setattr(opened, "push", stop)
+    else:  # as its files are looked through, which takes a while for thousands
+        opened.on(f"find {STAGED}", stop_looking)
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    with pytest.raises(KeyboardInterrupt):
+        b.step.apply(b.run, b.plan, b.earlier)
+    left = under(opened, BY_HAND)
+    assert left and all(path.startswith(f"{NAME}.reap-tmp/") and "capabilities.xml" not in path for path in left) and opened.remote_files[ES_SETTINGS] == ES
+    monkeypatch.setattr(opened, "push", push)
+    opened._handlers = [each for each in opened._handlers if not each[0].startswith("find ")]
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    removes = f"  {'remove':<16} {'esde':<14} {NAME}.reap-tmp, a copy that a stopped run left"
+    assert removes in b.plan.lines and LINE in b.plan.lines
+    assert b.step.apply(b.run, b.plan, b.earlier)[:2] == [Outcome(True, f"esde: removed {NAME}.reap-tmp, a copy that a stopped run left"), COPIED]
+    assert under(opened, BY_HAND) == {f"{NAME}/{name}": data for name, data in FILES.items()}
+
+
+def test_a_copy_stopped_since_the_plan_is_started_again_too(tmp_path, opened, yours):
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    opened.remote_files[f"{STAGED}/art/gone-since.png"] = b"old"
+    assert b.step.apply(b.run, b.plan, b.earlier)[0] == COPIED and len(under(opened, BY_HAND)) == len(FILES)
+
+
+def test_a_stopped_copy_goes_whatever_the_config_names_now(tmp_path, opened):
+    opened.remote_files[f"{STAGED}/theme.xml"] = b"<theme/>"
+    b = themed(tmp_path, opened, "{name: linear-es-de}")
+    assert [line.split()[:3] for line in b.plan.lines] == [["remove", "esde", f"{NAME}.reap-tmp,"]] and b.plan.changes
+    b.step.apply(b.run, b.plan, b.earlier)
+    assert under(opened, BY_HAND) == {}
+
+
+@pytest.mark.parametrize("free, fits", [(GB + SIZE + 1024, True), (GB + 1024, False)])
+def test_a_theme_that_doesnt_fit_is_a_problem_and_nothing_of_it_is_listed(tmp_path, opened, yours, free, fits):
+    opened.free = free
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}, settings: {{controls: {{layout: nintendo}}}}")
+    assert (LINE in b.plan.lines) is fits and ("Theme" in changes(b.plan)) is fits and "InputSwapButtons" in changes(b.plan)
+    if not fits:
+        assert b.plan.problems == [f"esde: {NAME} needs {SIZE} B and internal storage has 1.0 GB free, 1.0 GB of it to be left free: not copied"]
+
+
+def test_what_a_stopped_copy_takes_counts_as_free(tmp_path, opened, yours):
+    opened.free = GB
+    opened.remote_files[f"{STAGED}/theme.xml"] = b"x" * (SIZE + 1024)
+    assert LINE in themed(tmp_path, opened, f"{{name: {NAME}}}").plan.lines
+
+
+def test_room_that_went_between_plan_and_apply_stops_the_copy_and_the_theme_isnt_chosen(tmp_path, opened, yours):
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    opened.free = 0
+    [outcome] = b.step.apply(b.run, b.plan, b.earlier)
+    assert not outcome.ok and "not copied" in outcome.message and opened.remote_files[ES_SETTINGS] == ES and not opened.pushed
+
+
+@pytest.mark.parametrize("lost", [False, True])
+def test_a_copy_that_fails_is_removed_and_the_theme_isnt_chosen(tmp_path, opened, yours, monkeypatch, lost):
+    push = opened.push
+
+    def fail(local, remote):
+        if remote.startswith(STAGED) and remote.endswith("zz.png"):
+            if lost:
+                opened.on("true", lambda command: fail(None, f"{STAGED}/zz.png"))
+            raise DeviceError("NOVA0001: push failed: no")
+        push(local, remote)
+
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}, settings: {{controls: {{layout: nintendo}}}}")
+    monkeypatch.setattr(opened, "push", fail)
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert outcomes[0] == Outcome(False, f"{NOT_COPIED}NOVA0001: push failed: no")
+    assert outcomes[1:] == ([Outcome(False, f"esde: es_settings.xml: {NOT_ATTEMPTED}")] if lost else [Outcome(True, "esde: wrote 1 key in es_settings.xml")])
+    assert NAME.encode() not in opened.remote_files[ES_SETTINGS] and bool(under(opened, BY_HAND)) is lost
+    assert b.run.state.data["themes"] == {}
+
+
+@pytest.mark.parametrize("spoil, why", [
+    (lambda dev: dev.remote_files.update({f"{STAGED}/art/zz.png": b""}), "1 of its files didn't arrive as they are on your computer, art/zz.png the first"),
+    (lambda dev: dev.remote_files.update({f"{BY_HAND}/{NAME}/theme.xml": b"yours"}), "a folder of that name is there now"),
+])
+def test_only_a_whole_copy_gets_the_name_and_never_over_one_that_came_since(tmp_path, opened, yours, monkeypatch, spoil, why):
+    push = opened.push
+
+    def spoiling(local, remote):
+        push(local, remote)
+        if remote == f"{STAGED}/capabilities.xml":
+            spoil(opened)
+
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    monkeypatch.setattr(opened, "push", spoiling)
+    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(False, NOT_COPIED + why)]
+    assert opened.remote_files[ES_SETTINGS] == ES and not under(opened, STAGED) and f"{BY_HAND}/{NAME}/capabilities.xml" not in opened.remote_files
+
+
+def test_a_theme_put_there_after_plan_is_not_copied_until_a_plan_shows_it(tmp_path, opened):
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    assert [each.text for each in b.plan.asked] == [GET]
+    put(tmp_path / "themes" / NAME, FILES)
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert Outcome(False, f"esde: copying the theme {NAME} to {BY_HAND}: not in the plan; run plan again") in outcomes
+    assert not any(outcome.ok for outcome in outcomes) and not opened.pushed and opened.remote_files[ES_SETTINGS] == ES
+
+
+def test_a_theme_gone_from_the_device_since_the_plan_isnt_chosen_though_you_have_it(tmp_path, opened, yours):
+    path = f"{DOWNLOADED}/{NAME}/capabilities.xml"
+    opened.remote_files[path] = MADE_UP
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    del opened.remote_files[path]
+    assert [outcome.ok for outcome in b.step.apply(b.run, b.plan, b.earlier)] == [False]
+    assert opened.remote_files[ES_SETTINGS] == ES and not opened.pushed
+
+
+def test_a_link_in_the_theme_is_a_problem(tmp_path, opened, yours):
+    (yours / "art" / "link.png").symlink_to(yours / "art" / "zz.png")
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    assert b.plan.problems == [f"esde: {NAME} isn't copied: {yours / 'art' / 'link.png'} is a link, which a device can't hold; put what it"
+                               " points to in its place"] and b.plan.lines == []
+
+
+@pytest.mark.parametrize("name", [f"{NAME}/capabilities.xml", "Capabilities.xml"])  # the second, a Mac finds as the right one
+def test_a_folder_of_yours_that_is_no_theme_is_said_and_the_theme_stays_yours_to_get(tmp_path, opened, name):
+    folder = put(tmp_path / "themes" / NAME, {name: MADE_UP})
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    assert [each.text for each in b.plan.asked] == [GET] and b.plan.problems == []
+    assert b.plan.notes == [WAITS, f"esde: {folder} has no capabilities.xml at its top, so it isn't copied: it is no theme to esde"]
+
+
+def test_a_theme_of_yours_reap_cant_follow_is_a_problem_and_isnt_copied(tmp_path, opened):
+    folder = put(tmp_path / "themes" / NAME, {"capabilities.xml": b"<theme/>"})
+    b = themed(tmp_path, opened, f"{{name: {NAME}}}")
+    [problem] = b.plan.problems
+    assert f"{folder / 'capabilities.xml'}: its root is theme" in problem and b.plan.lines == []
+
+
+def test_a_name_that_ends_as_a_staged_copy_does_is_no_theme(tmp_path, opened):
+    put(tmp_path / "themes" / f"{NAME}.reap-tmp", FILES)
+    opened.remote_files[f"{STAGED}/capabilities.xml"] = MADE_UP
+    b = themed(tmp_path, opened, f"{{name: {NAME}.reap-tmp}}")
+    assert [line.split()[0] for line in b.plan.lines] == ["remove", "by"] and b.plan.problems == []
````

- [ ] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_settings_theme_copy.py`. Expected: fails.
- [ ] **Step 3: the code.** Apply:

````diff
diff --git a/src/reap/settings/files.py b/src/reap/settings/files.py
index 5be721a..b83b4a1 100644
--- a/src/reap/settings/files.py
+++ b/src/reap/settings/files.py
@@ -15,6 +15,7 @@ from reap.appdata import Facts, Key, Mapping, find_key, same_value
 from reap.device.adb import DeviceLike, MissingFile
 from reap.device.staged import staged
 from reap.errors import DeviceError
+from reap.library.check import size
 from reap.library.step import ArtworkFolder
 from reap.run import Asked
 from reap.settings.arriving import Arriving
@@ -126,6 +127,33 @@ class Copies:
     arriving: int = 0
 
 
+@dataclass(frozen=True)
+class ThemeCopy:
+    """A theme of yours to copy to the device (writing.md#a-theme-copied-from-your-computer): `name`, its folder's, which is `source` on the
+    computer and goes into `folder`, the app's for themes. `files` holds each file's path under `source` with its size, the one that says
+    it is a theme last. `waits` is what has to come before the copy, in words; None when nothing has to."""
+
+    name: str
+    source: Path
+    folder: str
+    files: dict[str, int]
+    waits: str | None = None
+
+    @property
+    def target(self) -> str:
+        return f"{self.folder}/{self.name}"
+
+    @property
+    def size(self) -> str:
+        return size(sum(self.files.values()))
+
+    def line(self, app: str) -> str:
+        """What `plan` prints of it."""
+        count = f"{len(self.files):,} file{'' if len(self.files) == 1 else 's'}"
+        waits = f"; {self.waits}" if self.waits is not None else ""
+        return f"  {'copy theme':<16} {app:<14} {self.name} -> {self.folder}   ({self.size}, {count}{waits})"
+
+
 @dataclass
 class AppWork:
     """What the step does for one app. `found` maps a place to the folder where its marker, grant or key put it
@@ -149,7 +177,8 @@ class AppWork:
     maps a core options file to its options that are as wanted already and aren't on record so: `plan` lists it and `apply` records
     them. `in_effect` maps each options file's path to the options in effect for it, each with whether you typed it for that file, and `right`
     holds the paths of those that need nothing written: all is as the config wants. `arriving` holds the system files your library is
-    about to bring, which count as there, and those that are late, which don't. `left` are the copies a stopped run left beside the app's files."""
+    about to bring, which count as there, and those that are late, which don't. `left` are the copies a stopped run left beside the app's files.
+    `theme` is a theme of yours to copy to the device before its keys are written."""
 
     key: str
     package: str
@@ -184,6 +213,7 @@ class AppWork:
     right: set[str] = field(default_factory=set)
     arriving: Arriving = field(default_factory=Arriving)
     left: list[str] = field(default_factory=list)
+    theme: ThemeCopy | None = None
 
 
 def _lost(dev: DeviceLike) -> bool:
@@ -201,6 +231,17 @@ def _listing(dev: DeviceLike, folder: str) -> list[str]:
     return [name for name in dev.shell(f"ls -A1 {shlex.quote(folder)}").splitlines() if name]
 
 
+def _files_in(dev: DeviceLike, folder: str) -> dict[str, int]:
+    """Each file in a folder that is there and in its subfolders, by its path under it, with its size."""
+    got = {}
+    for line in dev.shell(f"find {shlex.quote(folder)} -type f -exec stat -c '%s %n' {{}} +").split("\n"):
+        size_, _, path = line.partition(" ")
+        name = path.removeprefix(f"{folder}/")
+        if size_.isdecimal() and name != path:
+            got[name] = int(size_)
+    return got
+
+
 class Reads:
     """What one app's work asks the device, each asked once: whether a path is there, where each place is, and each
     file's Document, a scoped place's for each of its files asked for. A file that can't be read or parsed has its
diff --git a/src/reap/settings/kept.py b/src/reap/settings/kept.py
index 6dfc759..77aad6b 100644
--- a/src/reap/settings/kept.py
+++ b/src/reap/settings/kept.py
@@ -1,5 +1,5 @@
-"""What earlier runs left that holds a secret (docs/topics/writing.md#secrets): the originals reap kept before it emptied the secrets in
-them, and the copies of a run that was stopped. `plan` lists them, and `apply` sees to them before the settings step's other work."""
+"""What earlier runs left (docs/topics/writing.md#secrets): the originals reap kept before it emptied the secrets in them, and the copies of a
+run that was stopped, a theme's among them (reap.settings.theme_copy). `plan` lists them, and `apply` sees to them before the settings step's other work."""
 
 from __future__ import annotations
 
@@ -137,7 +137,7 @@ def clear(dev: DeviceLike, left: Leftovers) -> list[Outcome]:
             outcomes.append(Outcome(False, f"{original.app}: can't empty {original}: {exc.strerror}"))
     for app, path in left.device:
         try:
-            dev.shell(f"rm -f {shlex.quote(path)}")
+            dev.shell(f"rm -rf {shlex.quote(path)}")  # a theme's is a folder
             outcomes.append(Outcome(True, f"{app}: removed {posixpath.basename(path)}, {_LEFT}"))
         except DeviceError as exc:
             outcomes.append(Outcome(False, f"{app}: {posixpath.basename(path)}, {_LEFT}: {exc}"))
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index ed7b9fe..650b7c8 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -49,7 +49,8 @@ from reap.settings.scoped import (
 )
 from reap.settings.shaders import begin
 from reap.settings.system_files import _count_files, _loose_notes, _system_files, system_files_to_come
-from reap.settings.theme import only_planned, theme_wanted
+from reap.settings.theme import only_planned, theme_wanted, without_theme
+from reap.settings.theme_copy import copy_theme, left_themes
 from reap.settings.wanted import Instruction, KeyChange, Note, Scoped, absolute, app_wanted, arrangement_for, your_folder
 
 sleep = time.sleep  # every wait; tests replace it
@@ -260,7 +261,7 @@ def _options(values: dict[str, str]) -> str:
 
 
 def _lines(work: AppWork, moving: bool) -> list[str]:
-    lines = []
+    lines = [work.theme.line(work.key)] if work.theme is not None else []
     for file in work.files:
         lines += file.lines(work.key)
     for folder in work.moves:
@@ -437,6 +438,7 @@ class SettingsStep:
             work.files or work.copies or work.adopt or work.recorded or _to_move(work, moving) for work in works
         )
         own = own or any(not run.device.exists(folder) for work in works for folder in work.folders)  # apply makes them
+        own = own or any(work.theme is not None and work.theme.waits is None for work in works)
         yours = any(work.instructions for work in works)
         return StepPlan(
             self.name,
@@ -511,8 +513,10 @@ class SettingsStep:
             given = (run.values["apps"].get(key) or {}).get("theme")
             if mapping.theme is not None and given and not any(within(stored.facts, mapping.theme.file, place) for place in pending):
                 # in a pending place its file waits for a pick, which a note says, and so does a theme in there
-                theme = theme_wanted(reads, mapping.theme, given)
+                picking = work.moving.get(data_place(stored.facts))
+                theme = theme_wanted(reads, mapping.theme, given, run.ctx.workspace.themes_dir, picking)
                 wanted += theme.items
+                work.theme = theme.copy
                 work.notes += [item.text for item in theme.items if isinstance(item, Note)]
                 work.problems += theme.problems
             wanted += _system_files(run, reads, work, yours, rom_folders)
@@ -542,7 +546,8 @@ class SettingsStep:
             work.moves = [folder for folder in work.moves if folder.by != "key" or folder.new in keyed]
             work.files = _keeping(work.files, held)
             work.located = reads.found()
-            work.left = left_on_device(run.device, reads) if predicted else []  # `plan` lists them, and `apply` goes by its list
+            if predicted:  # `plan` lists them, and `apply` goes by its list
+                work.left = left_on_device(run.device, reads) + (left_themes(reads, mapping.theme) if mapping.theme is not None else [])
             placed = set(work.located.values())
             work.picked = [grant for grant in reads.ctx.grants if grant not in placed and reads.exists(grant)]
             work.problems += [problem for problem in reads.problems.values() if problem not in work.problems]
@@ -677,7 +682,7 @@ class SettingsStep:
         todo = [
             app for app in work.apps
             if app.files or app.instructions or app.found or app.waits or app.copies or app.adopt or app.recorded
-            or _to_move(app, moving)
+            or _to_move(app, moving) or app.theme is not None
         ]
         cleared = clear(run.device, work.left)
         if not all(outcome.ok for outcome in cleared) and _lost(run.device):
@@ -702,7 +707,7 @@ class SettingsStep:
     ) -> tuple[list[Outcome], bool]:
         """One app: its work again from the device as it is now, which decides the values, kept to the files,
         instructions and, with --move-files, folders to move that the plan listed (you see every change first); then
-        its folders made, its first run, a key's folder moved, its files written, a pick's folder moved, its system files
+        its folders made, its first run, its theme copied, a key's folder moved, its files written, a pick's folder moved, its system files
         copied, its instructions listed and recorded. A key or a pick whose folder didn't all move, or whose move the
         plan didn't list, is held: the key isn't written and the pick isn't listed, so the app keeps seeing what's there.
         `works` are every app's, as planned, and `arriving` the system files your library didn't bring. Returns the outcomes, and whether adb lost the device. A command the device
@@ -730,6 +735,10 @@ class SettingsStep:
             outcomes.append(Outcome(True, f"{key}: its per-core and per-system files follow on the next run; run reap again",
                                     pending=True))
         unplanned = [file.shown for file in extra] + late
+        theme = now.theme
+        if theme is not None and (planned.theme is None or planned.theme.target != theme.target):
+            unplanned.append(f"copying the theme {theme.name} to {theme.folder}")
+            theme = None
         unplanned += [instruction.text for instruction in now.instructions if instruction.label not in labels]
         current = {(file.place, file.scoped) for file in now.files}
         for file in planned.files:  # what the plan listed and is no longer reap's to write: you changed it since
@@ -797,6 +806,13 @@ class SettingsStep:
                 outcomes.append(Outcome(False, f"{key}: opening it once to unpack its files: {exc}"))
                 lost = _lost(run.device)
                 work = replace(work, files=[file for file in work.files if file.whole is None])
+        if now.theme is not None and not lost:
+            copied = False
+            if theme is not None:
+                outcome, copied, lost = copy_theme(run, key, theme)
+                outcomes.append(outcome)
+            if not copied:  # a frontend replaces the name of a theme it can't find
+                work = replace(work, files=without_theme(work.files))
         if lost:
             outcomes += [Outcome(False, f"{key}: moving {f.old} to {f.new}: {NOT_ATTEMPTED}") for f in first]
         else:
diff --git a/src/reap/settings/system_files.py b/src/reap/settings/system_files.py
index e0edcd3..1b94dc8 100644
--- a/src/reap/settings/system_files.py
+++ b/src/reap/settings/system_files.py
@@ -16,7 +16,7 @@ from reap.device.adb import DeviceLike
 from reap.errors import DeviceError
 from reap.run import DeviceRun
 from reap.settings.arriving import Arriving
-from reap.settings.files import AppWork, Copies, Reads, _lost
+from reap.settings.files import AppWork, Copies, Reads, _files_in, _lost
 from reap.settings.moving import _FOUND
 from reap.settings.places import SYSTEM_PURPOSES, _by, _plain, locate, picker_refuses, system_files
 from reap.settings.scoped import _enabled, _runs, _system_file_folders
@@ -37,15 +37,7 @@ def _hidden(name: str) -> bool:
 def _tree(dev: DeviceLike, folder: str) -> _Files:
     """The files in a folder and its subfolders; none when it isn't there. Hidden files, and those in a hidden folder, are
     left out."""
-    if not dev.exists(folder):
-        return {}
-    got = {}
-    for line in dev.shell(f"find {shlex.quote(folder)} -type f -exec stat -c '%s %n' {{}} +").split("\n"):
-        size, _, path = line.partition(" ")
-        name = path.removeprefix(f"{folder}/")
-        if size.isdecimal() and name != path and not _hidden(name):
-            got[name] = int(size)
-    return got
+    return {name: size for name, size in _files_in(dev, folder).items() if not _hidden(name)} if dev.exists(folder) else {}
 
 
 def _held(dev: DeviceLike, work: AppWork, folder: str) -> _Files | None:
diff --git a/src/reap/settings/theme.py b/src/reap/settings/theme.py
index 0d6703f..4c34563 100644
--- a/src/reap/settings/theme.py
+++ b/src/reap/settings/theme.py
@@ -1,14 +1,18 @@
 """The theme a frontend is to use, `apps.<app>.theme` (docs/topics/writing.md#a-frontends-theme), for the settings step: found in the
-folders the app keeps themes in, its choices checked against what it declares, and its keys wanted only once it is there, since a
-frontend replaces the name of a theme it can't find. Which keys, folders and file is the mapping's `theme` block's to say."""
+folders the app keeps themes in, or in your workspace, from where it is copied (reap.settings.theme_copy); its choices checked against what it
+declares; and its keys written only once it is there, since a frontend replaces the name of a theme it can't find. Which keys, folders and
+file is the mapping's `theme` block's to say."""
 
 from __future__ import annotations
 
 from dataclasses import dataclass, replace
+from pathlib import Path
 
 from reap.appdata import THEME_CHOICES, Theme, ThemeKeys, UnreadableTheme, read_capabilities
+from reap.device.staged import STAGED
 from reap.errors import DeviceError
-from reap.settings.files import FileWork, Reads, _listing
+from reap.settings.files import FileWork, Reads, ThemeCopy, _listing
+from reap.settings.theme_copy import CantCopy, holds, on_computer, theme_copy
 from reap.settings.wanted import Instruction, KeyChange, Note
 
 _LABEL = "theme."  # what a change to one of the theme's keys is labelled with, before the config's word for it
@@ -24,16 +28,18 @@ class _Found:
 
 @dataclass
 class ThemeWanted:
-    """What comes of `apps.<app>.theme` on this device: the keys to write, or what is yours to do and a note; and what is wrong."""
+    """What comes of `apps.<app>.theme` on this device: the keys to write, or what is yours to do and a note; what is wrong; and the theme to
+    copy first, when it is on your computer and not on the device."""
 
     items: list[KeyChange | Instruction | Note]
     problems: list[str]
+    copy: ThemeCopy | None = None
 
 
 def _in_folders(reads: Reads, keys: ThemeKeys, name: str) -> str | None:
     """The folder of the theme called `name`, in any case, in the first of the app's places that has one. A folder that lacks the file
     that describes a theme isn't one: a download that was cut short, say."""
-    for place in keys.folders:
+    for place in keys.folders if not name.endswith(STAGED) else ():  # a stopped copy's is no theme
         folder = reads.located(place).path
         if folder is None or not reads.exists(folder):
             continue
@@ -43,16 +49,21 @@ def _in_folders(reads: Reads, keys: ThemeKeys, name: str) -> str | None:
     return None
 
 
+def _declared(reads: Reads, path: str, data: bytes) -> Theme:
+    """What the theme's file at `path` declares."""
+    try:
+        return read_capabilities(data.decode("utf-8-sig", errors="replace"), reads.facts.themes.words)
+    except UnreadableTheme as exc:
+        raise UnreadableTheme(f"{path}: {exc}") from exc
+
+
 def _find(reads: Reads, keys: ThemeKeys, name: str) -> _Found | None:
     """The theme as the app would load it: a copy in one of its folders, else the one it ships. None where it has neither."""
     themes = reads.facts.themes
     folder = _in_folders(reads, keys, name)
     if folder is not None:
-        text = reads.dev.read(f"{folder}/{keys.describes}").decode("utf-8-sig", errors="replace")
-        try:
-            return _Found(folder.rsplit("/", 1)[-1], read_capabilities(text, themes.words))
-        except UnreadableTheme as exc:
-            raise UnreadableTheme(f"{folder}/{keys.describes}: {exc}") from exc
+        path = f"{folder}/{keys.describes}"
+        return _Found(folder.rsplit("/", 1)[-1], _declared(reads, path, reads.dev.read(path)))
     if name.casefold() == themes.fallback.casefold():
         return _Found(themes.fallback, themes.bundled[themes.fallback])
     return None
@@ -67,19 +78,28 @@ def _no_such(app: str, found: _Found, choice: str, value: str, takes: tuple[str,
     return f"{app}: {found.name} has no {what} '{value}'; {listed}"
 
 
-def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str]) -> ThemeWanted:
-    """`given` is the config's `apps.<app>.theme`, checked by its form as it loaded."""
+def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str], themes: Path, picking: str | None) -> ThemeWanted:
+    """`given` is the config's `apps.<app>.theme`, checked by its form as it loaded; `themes` the folder you keep themes in; `picking` the
+    folder that is still to be picked as the app's data folder, if any."""
     app, line = reads.app, f"apps.{reads.app}.theme"
     if "name" not in given:
         return ThemeWanted([], [])
+    name, yours, source = given["name"], [], None
     try:
-        found = _find(reads, keys, given["name"])
-    except (DeviceError, UnreadableTheme) as exc:
+        found = _find(reads, keys, name)
+        if found is None:
+            yours = on_computer(themes, name)
+            source = next((folder for folder in yours if holds(folder, keys.describes)), None)
+            if source is not None:
+                path = source / keys.describes
+                found = _Found(source.name, _declared(reads, str(path), path.read_bytes()))
+    except (DeviceError, UnreadableTheme, OSError) as exc:
         return ThemeWanted([], [f"{app}: its theme's settings aren't written, since reap can't tell what the theme has: {exc}"])
+    waiting = Note(f"{app}: its theme's settings wait for {name} to be on the device")
     if found is None:
-        name = given["name"]
         get = Instruction("theme", f"theme: {keys.by_hand}: download {name}", repeats=True)
-        return ThemeWanted([get, Note(f"{app}: its theme's settings wait for {name} to be on the device")], [])
+        no_theme = [Note(f"{app}: {folder} has no {keys.describes} at its top, so it isn't copied: it is no theme to {app}") for folder in yours]
+        return ThemeWanted([get, waiting, *no_theme], [])
     wanted = ThemeWanted([KeyChange(keys.file, keys.name, found.name, f"{_LABEL}name", why=line)], [])
     for choice in [choice for choice in THEME_CHOICES if choice in given]:
         takes = found.theme.takes(choice, reads.facts.themes.words)
@@ -87,9 +107,23 @@ def theme_wanted(reads: Reads, keys: ThemeKeys, given: dict[str, str]) -> ThemeW
             wanted.items.append(KeyChange(keys.file, keys.choices[choice], given[choice], f"{_LABEL}{choice}", why=line))
         else:
             wanted.problems.append(_no_such(app, found, choice, given[choice], takes))
+    if source is None:
+        return wanted
+    try:
+        wanted.copy = theme_copy(reads, keys, source, picking)
+    except (CantCopy, DeviceError, OSError) as exc:
+        return ThemeWanted([], [f"{app}: {source.name} {exc}" if isinstance(exc, CantCopy) else f"{app}: {source.name} can't be copied: {exc}"])
+    if wanted.copy is not None and wanted.copy.waits is not None and reads.exists(reads.located(keys.file).path):
+        wanted.items = [waiting]  # the file there is the one in the folder the app is to leave
     return wanted
 
 
+def without_theme(files: list[FileWork]) -> list[FileWork]:
+    """`files` without the theme's keys, for a theme that isn't there after all."""
+    kept = [replace(file, changes=[change for change in file.changes if not change.label.startswith(_LABEL)]) for file in files]
+    return [file for file in kept if file.changes or file.whole is not None]
+
+
 def only_planned(files: list[FileWork], planned: list[FileWork]) -> tuple[list[FileWork], list[str]]:
     """`files` without each of the theme's keys that `plan` didn't list, and what those are: a theme can arrive, or be updated, between
     the two, and you see every change before it is made."""
diff --git a/src/reap/settings/theme_copy.py b/src/reap/settings/theme_copy.py
new file mode 100644
index 0000000..6e2d586
--- /dev/null
+++ b/src/reap/settings/theme_copy.py
@@ -0,0 +1,146 @@
+"""A frontend's theme copied from your workspace (docs/topics/writing.md#a-theme-copied-from-your-computer), for the settings step: in `plan`, the
+theme on your computer and what stands in the way of a copy or comes before it; in `apply`, the copy, made beside its place and given its name once
+it is whole, so the app never sees half of one."""
+
+from __future__ import annotations
+
+import os
+import re
+import shlex
+from contextlib import suppress
+from pathlib import Path
+
+from reap.appdata import ThemeKeys
+from reap.config.paths import PRIMARY, volume_of
+from reap.device.adb import DeviceLike
+from reap.device.staged import STAGED
+from reap.errors import DeviceError
+from reap.library.check import size
+from reap.run import DeviceRun, Outcome
+from reap.settings.files import Reads, ThemeCopy, _files_in, _listing, _lost
+from reap.settings.places import data_place
+
+KEPT_FREE = 10**9  # bytes left free: what a card takes beyond the files' own sizes, and what Android needs to work
+_LEFT_OUT = ".git"  # at the top of a theme got by `git clone`, and often as large as the theme
+
+
+class CantCopy(Exception):
+    """Why a theme of yours isn't copied, to follow its name."""
+
+
+def on_computer(themes: Path, name: str) -> list[Path]:
+    """Your folders for the theme called `name`, in any case: one, but for a disk that tells `A` from `a`."""
+    if not themes.is_dir() or name.endswith(STAGED):  # reap removes a folder of such a name from the device
+        return []
+    return sorted(each for each in themes.iterdir() if each.name.casefold() == name.casefold() and each.is_dir())
+
+
+def holds(folder: Path, describes: str) -> bool:
+    """Whether a folder of yours has the file that says it is a theme, by that very name: a disk that ignores case finds one spelled another
+    way too, and an app on a device may not."""
+    return any(each.name == describes and each.is_file() for each in folder.iterdir())
+
+
+def _refuse(exc: OSError) -> None:
+    raise exc
+
+
+def _files(source: Path, describes: str) -> dict[str, int]:
+    """Each file to copy, by its path under `source`, with its size, `describes` last."""
+    got = {}
+    for folder, folders, names in os.walk(source, onerror=_refuse):
+        here = Path(folder)
+        if here == source:
+            folders[:], names = [each for each in folders if each != _LEFT_OUT], [each for each in names if each != _LEFT_OUT]
+        folders.sort()
+        for name in (*folders, *sorted(names)):
+            if (here / name).is_symlink():
+                raise CantCopy(f"isn't copied: {here / name} is a link, which a device can't hold; put what it points to in its place")
+        got.update({(here / name).relative_to(source).as_posix(): (here / name).stat().st_size for name in sorted(names)})
+    return {**{name: count for name, count in got.items() if name != describes}, describes: got[describes]}
+
+
+def free_on(dev: DeviceLike, path: str) -> int:
+    """The bytes free on the storage a path is on, the path there or not."""
+    root = PRIMARY if volume_of(path) == "primary" else "/".join(path.split("/")[:3])
+    said = dev.shell(f"df -k {shlex.quote(root)}")
+    found = re.search(r"\s\d+\s+\d+\s+(\d+)\s+\d+%", said)
+    if found is None:
+        raise DeviceError(f"reap can't tell how much is free on {root} from what df says: {said.strip()!r}")
+    return int(found[1]) * 1024
+
+
+def theme_copy(reads: Reads, keys: ThemeKeys, source: Path, picking: str | None) -> ThemeCopy | None:
+    """The copy of the theme at `source`, which the device hasn't got. None where the app's folder for themes is nowhere reap can see, as its
+    settings file then is, of which the step says so. CantCopy when something is in its place, when it doesn't fit, or for a link in it."""
+    folder = reads.located(keys.copy_to).path
+    if folder is None:
+        return None
+    if picking is not None:  # the app keeps its themes in the folder you are to pick, once you have
+        folder = picking + folder.removeprefix(reads.located(data_place(reads.facts)).path)
+    elif reads.exists(folder):
+        there = next((each for each in _listing(reads.dev, folder) if each.casefold() == source.name.casefold()), None)
+        if there is not None:
+            raise CantCopy(f"isn't copied: {folder}/{there} is there and has no {keys.describes}, so it is no theme to {reads.app}, and reap"
+                           " replaces none; remove it, then run plan again")
+    files = _files(source, keys.describes)
+    need, free = sum(files.values()), free_on(reads.dev, folder)
+    if picking is None:
+        free += sum(sum(_files_in(reads.dev, each).values()) for each in left_themes(reads, keys))  # which goes first
+    if free - need < KEPT_FREE:
+        on = "internal storage" if volume_of(folder) == "primary" else "the card"
+        raise CantCopy(f"needs {size(need)} and {on} has {size(free)} free, {size(KEPT_FREE)} of it to be left free: not copied")
+    waits = None
+    if not reads.exists(reads.located(keys.file).path):
+        waits = f"once you have opened {reads.app} and it has made {keys.file}"
+    elif picking is not None:
+        waits = "once you have picked its data folder"
+    return ThemeCopy(source.name, source, folder, files, waits)
+
+
+def left_themes(reads: Reads, keys: ThemeKeys) -> list[str]:
+    """The folders a stopped copy of a theme left. None where the device won't list the folder they would be in."""
+    folder = reads.located(keys.copy_to).path
+    with suppress(DeviceError):
+        if folder is not None and reads.exists(folder):
+            return [f"{folder}/{each}" for each in _listing(reads.dev, folder) if each.endswith(STAGED)]
+    return []
+
+
+def _put(dev: DeviceLike, copy: ThemeCopy, staged: str) -> str | None:
+    """The theme pushed into `staged`, made afresh, and given its name; or why it wasn't given it. Each entry of its folder is pushed by itself:
+    what is left out stays behind, and the file that says it is a theme goes last, so that what is there until then is none."""
+    there, free = shlex.quote(staged), shlex.quote(copy.target)
+    dev.shell(f"rm -rf {there} && mkdir -p {there}")
+    *rest, describes = dict.fromkeys(name.split("/")[0] for name in copy.files)
+    for entries in (rest, [describes]):  # the second only once the first is whole
+        for entry in entries:
+            dev.push(copy.source / entry, f"{staged}/{entry}")
+        came = _files_in(dev, staged)
+        due = {name: count for name, count in copy.files.items() if name != describes or entries == [describes]}
+        if wrong := [name for name in {**due, **came} if came.get(name) != due.get(name)]:
+            return f"{len(wrong):,} of its files didn't arrive as they are on your computer, {wrong[0]} the first"
+    if dev.shell(f"if [ ! -e {free} ]; then mv -n {there} {free}; fi && if [ -e {there} ]; then echo kept; fi").strip():
+        return "a folder of that name is there now"
+    return None
+
+
+def copy_theme(run: DeviceRun, app: str, copy: ThemeCopy) -> tuple[Outcome, bool, bool]:
+    """The copy, in `apply`: its outcome, whether the theme is there now, and whether adb lost the device. One that failed is removed, unless the
+    device is lost: then the next run removes it."""
+    dev, staged = run.device, f"{copy.target}{STAGED}"
+    if copy.waits is not None:
+        return Outcome(True, f"{app}: {copy.name} is copied {copy.waits}; do that, then run again", pending=True), False, False
+    print(f"copying the theme {copy.name} ({copy.size}) to the device, which can take minutes", file=run.ctx.err, flush=True)
+    try:
+        why = _put(dev, copy, staged)
+    except DeviceError as exc:
+        why = str(exc)
+        if _lost(dev):
+            return Outcome(False, f"{app}: {copy.name} not copied to {copy.folder}: {why}"), False, True
+    if why is None:
+        run.state.record_theme(app, copy.name, copy.source.relative_to(run.ctx.workspace.root).as_posix())
+        return Outcome(True, f"{app}: copied {copy.name} to {copy.folder}"), True, False
+    with suppress(DeviceError):  # what went wrong first is what to report
+        dev.shell(f"rm -rf {shlex.quote(staged)}")
+    return Outcome(False, f"{app}: {copy.name} not copied to {copy.folder}: {why}"), False, False
````

- [ ] **Step 4:** the whole suite on both Pythons: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`. Expected: 3873 passed, 1 skipped on each.
- [ ] **Step 5:** commit, `ES-DE's theme, copied: the copy`.

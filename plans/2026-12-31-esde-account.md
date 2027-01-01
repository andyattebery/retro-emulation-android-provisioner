# ES-DE's account: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to
> implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `accounts.screenscraper` in the config names your ScreenScraper account, and reap writes it to ES-DE's two keys without showing either value.

**Architecture:** An app's mapping gets an `accounts` block: for each account, the key each of its parts goes in. The accounts the config may
name are the ones some mapping has a block for. The settings step looks each part up with piece 1's `Secrets`, checks it as a raw secret is
checked, and asks for it as a `KeyChange`; from there the file route does what it does for any secret key. No code names ES-DE or ScreenScraper.

**Tech Stack:** Python 3.11+, PyYAML, pytest. Nothing new.

**Spec:** `plans/2026-12-31-esde-settings-design.md` (row 2 of "The pieces, in build order"); the docs are changed already
(`docs/topics/settings.md#accounts`, `docs/topics/writing.md#an-account`, `docs/topics/scanning.md`, `docs/topics/configuration.md`).

## Pieces and flow

```
config.yaml  accounts.<name>.<part>: secret:… | env:… | command:… | none
   │ loads: validate._check_accounts, against Apps.accounts()   ◄── the `accounts` block of every mapping
   ▼
SettingsStep._work, for each app in the run with a mapping
   └─ accounts.accounts_wanted(app, mapping, stored, accounts, raw, found, look_up)
        for each account the mapping has: a part `raw` names ─► a note
                                         a part that can't be had ─► a problem, and none of the account
                                         a part whose `raw` key can't be had ─► none of the account
                                         else ─► KeyChange(file, key, value, why="accounts.<name>")
   ▼
_files ─► `plan`'s line ((absent) | (empty) | (another)) -> (secret) ─► rewrite, read back   (all piece 1's)
```

`src/reap/data/apps/esde.yaml` gains:

```yaml
accounts:
  screenscraper:
    username: {file: es_settings.xml, key: ScraperUsernameScreenScraper}
    password: {file: es_settings.xml, key: ScraperPasswordScreenScraper}
```

## Decisions made here, each small

- **Each tier that names an account gives every part,** so the check is made as the config loads and no device is needed for it. The tiers still
  merge as everything does. Why: merged part by part, a profile that gives one part would make an account of one person's name and another's
  password, with no message.
- **`none` goes for every part or for no part.** One `none` beside a name is one part without the other, which the design refuses.
- **The app's own key goes before the account,** as the design says, with a note like the one a beaten setting gets. Its `none` leaves that key too.
- **Where a part can't be had, the account's other part isn't written,** nor is it where the app's own key that stands for a part can't be, as the design's table of lines says. The problem names the part
  (`accounts.screenscraper.password`), which the design's sample line doesn't: a `command:` that fails names nothing else.
- **An unknown name under `accounts:` is never quoted:** after a slip with a colon or an indent it may be the password. The message gives the
  closest known name and lists the known ones.
- **The mapping's check needs the key to be marked `secret`,** since that mark is what keeps the value out of every line and record.

## Global Constraints

- Both Pythons, 3.11 and 3.13, pass. Python 3.11 refuses a backslash inside an f-string's braces.
- Every value in a test is made up and obviously fake. Nothing committed holds a real account, a token, a serial or a home path.
- `reap.secrets` and `reap.config.secrets` don't change. No stored-file `format` number changes.
- No second account is built; the one for RetroArch in the tests is made up in a temporary folder.
- Comments and docs: plain words, current facts only.
- Commits: a subject line only, no body, no trailers.

## Review Focus

1. A password that a slip in YAML makes a name or a map under `accounts:`: no message may quote it (Task 2, `test_a_secret_that_a_slip_makes_a_name_is_not_quoted`).
2. A profile that gives one part: refused, since the result would mix two accounts (Task 2).
3. One part that can't be looked up: the other isn't written, and the file's other keys are (Task 3).
4. The same key set under `raw`, `none` included: the raw one decides, and the account's secret isn't asked for (Task 3).
5. An account typed on the device: left where the config names none, in no kept original where it is replaced (Task 3).

Run the suite with `uv run --isolated --python 3.13 pytest -q` and the same for 3.11.

---

### Task 1: The mapping's `accounts` block

**Files:**
- Modify: `src/reap/appdata/mapping.py`, `src/reap/appdata/apps.py`, `src/reap/data/apps/esde.yaml`
- Create: `tests/test_appdata_accounts_block.py`

**Interfaces:**
- Produces: `Mapping.accounts: dict[str, dict[str, KeyRef]]` (account, part, key); `Apps.accounts() -> dict[str, tuple[str, ...]]` (each known account, its parts).

- [ ] **Step 1:** apply the test part of the diff below.
- [ ] **Step 2:** run `uv run --isolated --python 3.13 pytest -q tests/test_appdata_accounts_block.py`. Expected: the new tests fail, but for a few that check that something is absent.
- [ ] **Step 3:** apply the rest of the diff.
- [ ] **Step 4:** run the same tests: they pass. Then the suite on both Pythons: 3858 passed, 1 skipped on each.
- [ ] **Step 5:** commit, `git commit -m "An app's mapping names the keys of an account"`.

```diff
diff --git a/src/reap/appdata/apps.py b/src/reap/appdata/apps.py
index 1db422d..e32757d 100644
--- a/src/reap/appdata/apps.py
+++ b/src/reap/appdata/apps.py
@@ -54,6 +54,19 @@ class Apps:
             self._mappings[app] = mapping
         return self._mappings[app]
 
+    def accounts(self) -> dict[str, tuple[str, ...]]:
+        """Each account some app's mapping has a block for, with the parts the mappings name between them. A mapping that doesn't load
+        gives none: it is that app's problem in `plan`."""
+        got: dict[str, dict[str, None]] = {}
+        for path in sorted(self.apps_dir.glob("*.yaml")):
+            try:
+                mapping = self.mapping(path.stem)
+            except ConfigError:
+                continue
+            for name, parts in mapping.accounts.items():
+                got.setdefault(name, {}).update(dict.fromkeys(parts))
+        return {name: tuple(parts) for name, parts in got.items()}
+
     def folders(self) -> dict[str, str]:
         """Each system id's folder under the ROM folder, from folders.json beside `apps_dir`; empty when there's none."""
         if self._folders is None:
diff --git a/src/reap/appdata/mapping.py b/src/reap/appdata/mapping.py
index 6035f63..7e8cd41 100644
--- a/src/reap/appdata/mapping.py
+++ b/src/reap/appdata/mapping.py
@@ -455,7 +455,8 @@ class Mapping:
     that it takes buttons without the pad's name. `unbound` is what the app writes for a button bound to nothing, which a file route writes for a button setting's `none`.
     `by_hand` says every setting is set in the app, in place of routes. `emulator`, for a frontend, is where it keeps
     each system's emulator. `system_files` says whose files each of its system-files places takes. `shader` says how the
-    app takes a look from its own shader pack, and `theme`, for a frontend with themes, how it is told which to use."""
+    app takes a look from its own shader pack, and `theme`, for a frontend with themes, how it is told which to use. `accounts` gives, for
+    each account of yours the app signs in to, the key of each of its parts."""
 
     app: str
     reviewed: Reviewed | None
@@ -471,6 +472,7 @@ class Mapping:
     system_files: dict[str, SystemFiles] = field(default_factory=dict)
     shader: Shader | None = None
     theme: ThemeKeys | None = None
+    accounts: dict[str, dict[str, KeyRef]] = field(default_factory=dict)
 
     def shows(self) -> set[tuple[str, tuple[str, ...]]]:
         """(file, key) for every key a by-hand route or a by-hand binds block sends you to."""
@@ -486,7 +488,7 @@ class Mapping:
 
     def uses(self) -> set[tuple[str, tuple[str, ...]]]:
         """(file, key) for every key the mapping writes, reads or sends you to: each file route's, each by-hand route's that
-        names one, each of a bind slot's, the pad's name's, the emulator's, the shader block's three, and the theme block's."""
+        names one, each of a bind slot's, the pad's name's, the emulator's, the shader block's three, the theme block's, and the accounts'."""
         used = {(route.file, route.key) for route in self.settings.values() if route.route == "file"} | self.shows()
         if self.binds is not None:
             used |= {(self.binds.file, key) for keys in self.binds.slots.values() for key in keys}
@@ -498,6 +500,7 @@ class Mapping:
             used |= {(ref.file, ref.key) for ref in self.shader.keys()}
         if self.theme is not None:
             used |= {(self.theme.file, key) for key in self.theme.keys()}
+        used |= {(ref.file, ref.key) for parts in self.accounts.values() for ref in parts.values()}
         return used
 
 
@@ -518,7 +521,7 @@ def _read_mapping(path: Path) -> tuple[str, dict[str, Any]]:
 
 _MAPPING_BLOCKS = (
     "reviewed", "first_run", "chords", "unbound", "binds", "pad", "data_folder", "by_hand", "emulator", "system_files", "shader",
-    "theme", "settings",
+    "theme", "accounts", "settings",
 )
 
 
@@ -591,6 +594,14 @@ def _system_files_from(data: Any) -> dict[str, SystemFiles]:
     return {name: place(name, given) for name, given in _map(data).items()}
 
 
+def _accounts_from(data: Any) -> dict[str, dict[str, KeyRef]]:
+    accounts = {name: _named(name, lambda parts=parts: _map(parts)) for name, parts in _map(data).items()}
+    for name, parts in accounts.items():
+        if not all(isinstance(word, str) and word for word in (name, *parts)) or not parts:
+            raise ValueError(f"{name}: an account maps each of its parts, by name, to a key")
+    return {name: {part: _key_ref(f"{name}.{part}", ref) for part, ref in parts.items()} for name, parts in accounts.items()}
+
+
 def _block(path: Path, block: str, build: Callable[[Any], Any], data: Any) -> Any:
     """One block of the mapping, built; a shape error is a ConfigError naming the file and the block."""
     try:
@@ -647,6 +658,7 @@ def load_mapping(apps_dir: Path, app: str) -> Mapping | None:
         system_files=block("system_files", _system_files_from) or {},
         shader=block("shader", _shader_from),
         theme=block("theme", lambda d: ThemeKeys(**_map(d))),
+        accounts=block("accounts", _accounts_from) or {},
     )
 
 
@@ -807,6 +819,28 @@ def _theme_problems(mapping: Mapping, facts: Facts, own: dict, key_problem: Call
     return problems
 
 
+def _account_problems(mapping: Mapping, facts: Facts, own: dict, key_problem: Callable) -> list[str]:
+    """What is wrong with a mapping's accounts against the stored scan. Each part's key is a secret one, since that is what keeps its value
+    out of everything reap prints and records."""
+    problems = []
+    seen: set[KeyRef] = set()
+    for name, parts in mapping.accounts.items():
+        for part, ref in parts.items():
+            here, place = f"{name}.{part}", own.get(ref.file)
+            if place is None or place.scope is not None:
+                problems.append(f"{here}: {ref.file} isn't an unscoped file place with its own keys")
+            elif all(alternative.base == "private" for alternative in place.at):
+                problems.append(f"{here}: {ref.file} is in the app's own storage, where reap can't write")
+            elif problem := key_problem(ref.file, ref.key):
+                problems.append(f"{here}: {problem}")
+            elif not find_key(facts, ref.file, ref.key).secret:
+                problems.append(f"{here}: {'/'.join(ref.key)} isn't marked secret in the stored scan")
+            elif ref in seen:
+                problems.append(f"{here}: another part has {'/'.join(ref.key)} already")
+            seen.add(ref)
+    return problems
+
+
 def raw_refusal(app: str, mapping: Mapping | None, facts: Facts, key: Key) -> str | None:
     """Why `apps.<app>.raw` can't set a key, with what to set instead; None when it can (docs/topics/settings.md#an-apps-
     own-keys). A folder only a pick grants; a key that moves a folder reap has a setting for, which also makes the folder
@@ -852,6 +886,8 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
         problems.append("shader: a by_hand mapping takes no shader block")
     if mapping.by_hand is not None and mapping.theme is not None:
         problems.append("theme: a by_hand mapping takes no theme block")
+    if mapping.by_hand is not None and mapping.accounts:
+        problems.append("accounts: a by_hand mapping takes no accounts block")
     if stored is None:
         if mapping.by_hand is None or names_more or mapping.refusals:
             problems.append("no stored scan to check the mapping against; without one a mapping says by_hand and nothing that names a file or key")
@@ -943,6 +979,7 @@ def check_mapping(mapping: Mapping, stored: StoredScan | None, settings: dict[st
             problems.extend(f"shader: {problem}" for problem in _shader_problems(mapping, facts, own, settings, key_problem))
         if mapping.theme is not None:
             problems.extend(f"theme: {problem}" for problem in _theme_problems(mapping, facts, own, key_problem))
+        problems.extend(f"accounts.{problem}" for problem in _account_problems(mapping, facts, own, key_problem))
         # a file route writes a button setting's `none` as the mapping's `unbound`, so the two go together
         writes_buttons = any(
             route.route == "file" and (setting := settings.get(name)) is not None and setting.type == "button"
diff --git a/src/reap/data/apps/esde.yaml b/src/reap/data/apps/esde.yaml
index 9fdbc81..5c4986c 100644
--- a/src/reap/data/apps/esde.yaml
+++ b/src/reap/data/apps/esde.yaml
@@ -9,6 +9,10 @@ theme:
   folders: [downloaded_themes, themes]  # ES-DE takes a theme in both from the first
   describes: capabilities.xml
   by_hand: Main menu > UI Settings > Theme downloader
+accounts:
+  screenscraper:
+    username: {file: es_settings.xml, key: ScraperUsernameScreenScraper}
+    password: {file: es_settings.xml, key: ScraperPasswordScreenScraper}
 settings:
   controls.layout: {route: file, file: es_settings.xml, key: InputSwapButtons, encoder: text, values: {xbox: "false", nintendo: "true"}}
   controls.on_screen: {route: file, file: es_settings.xml, key: InputTouchOverlay, encoder: text, values: {shown: "true", hidden: "false"}}
diff --git a/tests/test_appdata_accounts_block.py b/tests/test_appdata_accounts_block.py
new file mode 100644
index 0000000..3cef1e8
--- /dev/null
+++ b/tests/test_appdata_accounts_block.py
@@ -0,0 +1,81 @@
+"""The mapping's `accounts` block (docs/topics/scanning.md#appyaml-the-mapping), held to the shipped stored scans."""
+
+import json
+import shutil
+
+import pytest
+
+from reap.appdata import Apps, check_mapping, data_dir, load_mapping, load_settings, load_stored
+from reap.errors import ConfigError
+
+SETTINGS = load_settings()
+NAME, PASSWORD = "ScraperUsernameScreenScraper", "ScraperPasswordScreenScraper"
+REVIEWED = "reviewed: {release: v1, commit: abc, version: '1'}\n"
+
+
+def mapping(tmp_path, accounts, app="esde", extra=""):
+    (tmp_path / f"{app}.yaml").write_text(f"{REVIEWED}accounts: {json.dumps(accounts)}\n{extra}", encoding="utf-8")
+    return load_mapping(tmp_path, app)
+
+
+def at(key, file="es_settings.xml"):
+    return {"file": file, "key": key}
+
+
+def checked(tmp_path, accounts, app="esde", extra=""):
+    got = mapping(tmp_path, accounts, app, extra)
+    check_mapping(got, load_stored(data_dir() / "apps", app), SETTINGS)
+    return got
+
+
+def test_an_accounts_keys_are_ones_the_mapping_uses(tmp_path):  # so a release that takes one away is Broken
+    got = checked(tmp_path, {"screenscraper": {"username": at(NAME), "password": at(PASSWORD)}})
+    assert got.uses() == {("es_settings.xml", (NAME,)), ("es_settings.xml", (PASSWORD,))} and got.shows() == set()
+
+
+@pytest.mark.parametrize("app, parts, problem", [
+    ("esde", {"username": at("ScraperUsername")}, "accounts.x.username: es_settings.xml has no key ScraperUsername"),
+    ("esde", {"region": at("ScraperRegion")}, "accounts.x.region: ScraperRegion isn't marked secret in the stored scan"),
+    ("esde", {"username": at(NAME, "gamelist.xml")}, "accounts.x.username: gamelist.xml isn't an unscoped file place with its own keys"),
+    ("esde", {"username": at(NAME, "nowhere.xml")}, "accounts.x.username: nowhere.xml isn't an unscoped file place"),
+    ("esde", {"username": at(NAME), "password": at(NAME)}, f"accounts.x.password: another part has {NAME} already"),
+    ("esde", {"username": at(NAME), "password": at(PASSWORD), "again": at(NAME)}, f"accounts.x.again: another part has {NAME} already"),
+    ("melonds", {"token": at("ra_token", "me.magnum.melonds_preferences.xml")}, "is in the app's own storage, where reap can't write"),
+])
+def test_an_accounts_block_is_held_to_the_stored_scan(tmp_path, app, parts, problem):
+    with pytest.raises(ConfigError) as info:
+        checked(tmp_path, {"x": parts}, app)
+    assert problem in str(info.value)
+
+
+def test_a_by_hand_mapping_takes_no_accounts(tmp_path):
+    with pytest.raises(ConfigError, match="accounts: a by_hand mapping takes no accounts block"):
+        checked(tmp_path, {"x": {"username": at(NAME)}}, extra="by_hand: {where: in its menu}\n")
+
+
+@pytest.mark.parametrize("accounts, problem", [
+    (["x"], "accounts: expected a map"), ({"x": NAME}, "accounts: x: expected a map"), ({"x": {}}, "accounts: x: an account maps each of its parts"),
+    ({"x": {"username": NAME}}, "accounts: x.username: expected a map"), ({"x": {"username": {"file": "es_settings.xml"}}}, "accounts: x.username: "),
+    ({"": {"username": at(NAME)}}, "an account maps each of its parts"), ({"x": {"": at(NAME)}}, "accounts: x: an account maps each of its parts"),
+])
+def test_an_accounts_blocks_shape_is_checked(tmp_path, accounts, problem):
+    with pytest.raises(ConfigError) as info:
+        mapping(tmp_path, accounts)
+    assert problem in str(info.value)
+
+
+def test_an_accounts_names_are_text(tmp_path):
+    for block in (f"1: {{username: {json.dumps(at(NAME))}}}", f"x: {{1: {json.dumps(at(NAME))}}}"):
+        (tmp_path / "esde.yaml").write_text(f"{REVIEWED}accounts: {{{block}}}\n", encoding="utf-8")
+        with pytest.raises(ConfigError, match="an account maps each of its parts, by name, to a key"):
+            load_mapping(tmp_path, "esde")
+
+
+def test_the_accounts_reap_knows_are_the_mappings_own(tmp_path):
+    assert Apps().accounts() == {"screenscraper": ("username", "password")}
+    shutil.copytree(data_dir() / "apps", tmp_path / "apps")
+    more = {"made_up": {"username": at("cheevos_username", "retroarch.cfg")}, "screenscraper": {"token": at("cheevos_token", "retroarch.cfg")}}
+    with (tmp_path / "apps" / "retroarch.yaml").open("a", encoding="utf-8") as file:
+        file.write(f"\naccounts: {json.dumps(more)}\n")
+    (tmp_path / "apps" / "broken.yaml").write_text("x: 1\n", encoding="utf-8")  # that app's problem, in `plan`
+    assert Apps(tmp_path / "apps").accounts() == {"screenscraper": ("username", "password", "token"), "made_up": ("username",)}
```

---

### Task 2: `accounts:` in the config, and its checks

**Files:**
- Modify: `src/reap/config/validate.py`, `src/reap/config/settings.py`
- Test: `tests/test_validate.py`, `tests/test_doctor.py`

**Interfaces:**
- Consumes: `Apps.accounts()`; `reap.config.secrets.NONE` and `secret_problem`.
- Produces: a checked `values["accounts"]`, `{account: {part: form}}`, absent where no tier names one; `named_secrets` with the paths `("accounts", account, part)`.

- [ ] **Step 1:** apply the test part of the diff below.
- [ ] **Step 2:** run `uv run --isolated --python 3.13 pytest -q tests/test_validate.py tests/test_doctor.py`. Expected: the new tests fail, but for a few that check that something is absent.
- [ ] **Step 3:** apply the rest of the diff.
- [ ] **Step 4:** run the same tests: they pass. Then the suite on both Pythons: 3874 passed, 1 skipped on each.
- [ ] **Step 5:** commit, `git commit -m "Accounts in the config, whole and by name"`.

```diff
diff --git a/src/reap/config/settings.py b/src/reap/config/settings.py
index 3a47ae9..d933d30 100644
--- a/src/reap/config/settings.py
+++ b/src/reap/config/settings.py
@@ -88,8 +88,9 @@ def _leaf_paths(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[st
 
 def named_secrets(values: dict, apps: Apps) -> dict[tuple[str, ...], str]:
     """Each secret a tier or a merged config names (docs/topics/configuration.md#secrets), by the path of its key:
-    `secret:…`, `env:…` or `command:…`. A key that says `none` names none."""
-    named: dict[tuple[str, ...], str] = {}
+    `secret:…`, `env:…` or `command:…`, an account's parts first. A key that says `none` names none."""
+    accounts = values.get("accounts") or {}
+    named = {("accounts", name, part): value for name, parts in accounts.items() for part, value in parts.items() if value != NONE}
     for app, spec in (values.get("apps") or {}).items():
         raw = spec.get("raw") if isinstance(spec, dict) else None
         if not isinstance(raw, dict) or (stored := apps.stored(app)) is None:
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index d9dbff9..13d5ea4 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -34,12 +34,12 @@ from reap.appdata import (
 from reap.config.library import KINDS, STORAGES, command_words, library_of
 from reap.config.match import match_tier
 from reap.config.options import options_of, owner, running_core
-from reap.config.secrets import secret_problem
+from reap.config.secrets import NONE, secret_problem
 from reap.errors import ConfigError
 
 TOP_KEYS = (
     "pack", "chipsets", "system_set", "systems", "apps", "cores", "extra_apks", "obtainium", "updates", "device", "settings",
-    "shaders", "library", "profiles",
+    "shaders", "library", "accounts", "profiles",
 )
 PROFILE_TOP_KEYS = tuple(k for k in TOP_KEYS if k not in ("chipsets", "profiles"))
 SECTION_KEYS = {
@@ -89,18 +89,21 @@ class _Problems:
         self.where = where
         self.items: list[str] = []
 
-    def unknown(self, path: str, key: Any, allowed: Iterable[str], moved_to: str | None = None, *, value: Any = "", quote: bool = True) -> None:
+    def unknown(
+        self, path: str, key: Any, allowed: Collection[str], moved_to: str | None = None, *, value: Any = "", quote: bool = True, also: str = "",
+    ) -> None:
         """A name reap doesn't know. YAML can take a password for one, or for the end of one, after a slip with a colon, so it's shown only where
-        it has a `value`, holds no `:` or `=`, and the caller lets it be `quote`d (docs/topics/configuration.md#secrets)."""
+        it has a `value`, holds no `:` or `=`, and the caller lets it be `quote`d (docs/topics/configuration.md#secrets). `also` ends the message."""
         if _SLIPPED.search(str(key)):
             name = _SLIPPED.split(str(key), maxsplit=1)[0].strip()
-            self.items.append(f"{path}: `{name}` needs a colon and a space after it, and then its value{_hint(name, allowed)}")
+            shown = f"`{name}`" if quote or name in allowed else "a name"
+            self.items.append(f"{path}: {shown} needs a colon and a space after it, and then its value{_hint(name, allowed)}{also}")
             return
         hint = f" (did you mean `{moved_to}`?)" if moved_to else _hint(key, allowed)
         if quote and value is not None:
-            self.items.append(f"{path}: unknown key `{key}`{hint}")
+            self.items.append(f"{path}: unknown key `{key}`{hint}{also}")
         else:
-            self.items.append(f"{path}: an unknown key{' with nothing after it' if value is None else ''}{hint}")
+            self.items.append(f"{path}: an unknown key{' with nothing after it' if value is None else ''}{hint}{also}")
 
     def add(self, message: str) -> None:
         self.items.append(message)
@@ -151,6 +154,8 @@ def _check_layer(data, prefix, problems, *, user, system_ids, system_sets, top,
             _check_shaders(value, path, problems)
         elif key == "library":
             _check_library(value, path, problems)
+        elif key == "accounts":
+            _check_accounts(value, path, problems, apps)
         else:
             _check_profiles(value, path, problems, user=user, system_ids=system_ids, system_sets=system_sets, settings=settings, apps=apps)
 
@@ -204,6 +209,34 @@ def _check_library(value, path, problems) -> None:
                     problems.add(f"{here}.{storage}: expected a number of GB, 0 or more, not {gb!r}")
 
 
+def _check_accounts(value, path, problems, apps) -> None:
+    """A tier's `accounts:` (docs/topics/settings.md#accounts): each one some app's mapping has a block for, with every part that names,
+    each a secret's form. A tier gives an account whole, so no merge can put one account's user name with another's password. A name reap
+    doesn't know is never quoted: after a slip with an indent or a colon it may be the password."""
+    if not isinstance(value, dict):
+        problems.add(f"{path}: expected a map")
+        return
+    known = apps.accounts()
+    for name, parts in value.items():
+        if name not in known:
+            listed = f"; the accounts reap knows: {', '.join(known)}"
+            problems.unknown(path, name, known, value=parts, quote=False, also=listed)
+            continue
+        here, needed = f"{path}.{name}", known[name]
+        if not isinstance(parts, dict):
+            problems.add(f"{here}: expected a map with {' and '.join(needed)}")
+            continue
+        for part, given in parts.items():
+            if part not in needed:
+                problems.unknown(here, part, needed, value=given, quote=False, also=f"; it takes {' and '.join(needed)}")
+            elif (message := secret_problem(given)) is not None:
+                problems.add(f"{here}.{part}: {message}")
+        if lacking := [part for part in needed if part not in parts]:
+            problems.add(f"{here}: needs {' and '.join(lacking)} too: an account has every part, in each tier that names it")
+        elif len({parts[part] == NONE for part in needed}) > 1:
+            problems.add(f"{here}: `none` goes for every part of an account, or for no part")
+
+
 def _check_system_library(value, path, problems) -> None:
     """A tier's `systems.<system>.library`: the set of its games to copy (docs/topics/library.md#what-you-write). Which sets there
     are only your copy tool knows, and it refuses a name it doesn't have."""
diff --git a/tests/test_doctor.py b/tests/test_doctor.py
index 1b68ccc..f4d7df1 100644
--- a/tests/test_doctor.py
+++ b/tests/test_doctor.py
@@ -127,5 +127,9 @@ def test_the_secrets_line_says_what_is_missing_and_runs_no_command(tmp_path):
     python = f'command:"{sys.executable}" -c "open(1/0)"'  # it would fail if it ran
     assert named("secret:a", "none", python) == (0, [
         f"ok    secrets: 3 named in your config, 1 by a command, which wasn't run; 3 in {tmp_path / 'secrets.yaml'}"])
+    (tmp_path / "config.yaml").write_text("accounts: {screenscraper: {username: 'secret:a', password: 'secret:gone'}}\n", encoding="utf-8")
+    assert "FAIL  secrets: secrets.yaml has no gone" in run_doctor(tmp_path, FakeAdb([FakeDevice()]))[1]
+    (tmp_path / "config.yaml").write_text("accounts: {screenscraper: {username: none, password: none}}\n", encoding="utf-8")
+    assert "ok    secrets: your config names none; 3 in" in run_doctor(tmp_path, FakeAdb([FakeDevice()]))[1]
     (tmp_path / "secrets.yaml").write_text("a: [zqMARKEDzq]\n", encoding="utf-8")
     assert named("none") == (1, [f"FAIL  secrets: {tmp_path / 'secrets.yaml'}: line 1: expected text after the name, not a map or a list"])
diff --git a/tests/test_validate.py b/tests/test_validate.py
index 2c88c09..b60dd94 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -222,6 +222,19 @@ def test_a_secret_in_a_profile_is_refused_as_at_the_top():
     ("apps: {cheevos_password:hunter2}", "apps: a name with no map after it"), ("apps: {hunter2}", "apps: a name with no map after it"),
     ("settings: {cheevos_password:hunter2}", "settings: `cheevos_password` needs"), ("cheevos_password:hunter2: x", "top level: `cheevos_password` needs"),
     ("settings: {folders: {cheevos_password:hunter2}}", "settings.folders: `cheevos_password` needs"),
+    ("apps:\n  retroarch:\n    raw:\n      retroarch.cfg:\n        cheevos_password:\n        hunter2:x: y", "retroarch.cfg: a name needs a colon"),
+    ("accounts: {screenscraper: {username: secret:a, password: hunter2}}", "accounts.screenscraper.password: this key is a secret"),
+    ("accounts: {screenscraper: {username: secret:a, password:hunter2}}", "accounts.screenscraper: `password` needs a colon and a space after it"),
+    ("accounts: {screenscraper: {username: secret:a, hunter2: x}}", "accounts.screenscraper: an unknown key; it takes username and password"),
+    ("accounts: {screenscraper: {username: secret:a, hunter2:x}}", "accounts.screenscraper: a name needs a colon and a space after it"),
+    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n      hunter2: x", "accounts.screenscraper.password: this key is a secret"),
+    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n    hunter2:", "screenscraper: an unknown key with nothing after it"),
+    ("accounts: {screenscraper: hunter2}", "accounts.screenscraper: expected a map with username and password"),
+    ("accounts:\n  screenscraper:\n  hunter2: x", "accounts: an unknown key; the accounts reap knows: screenscraper"),
+    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n  hunter2:\n    x: y", "accounts: an unknown key; the accounts"),
+    ("accounts:\n  screenscraper:\n    username: secret:a\n    password:\n  hunter2:x:\n    x: y", "accounts: a name needs a colon"),
+    ("accounts: {hunter2}", "accounts: an unknown key with nothing after it"), ("accounts: hunter2", "accounts: expected a map"),
+    ("accounts: {username:hunter2}", "accounts: a name needs a colon and a space after it, and then its value; the accounts reap knows: screenscraper"), ("accounts: [hunter2]", "accounts: expected a map"),
 ])
 def test_a_secret_that_a_slip_makes_a_name_is_not_quoted(tmp_path, config, says):
     (tmp_path / "config.yaml").write_text(f"{config}\n", encoding="utf-8")
@@ -230,6 +243,28 @@ def test_a_secret_that_a_slip_makes_a_name_is_not_quoted(tmp_path, config, says)
     assert says in str(info.value) and "hunter2" not in str(info.value)
 
 
+def test_an_account_is_one_a_mapping_has_with_every_part_in_each_tier():
+    def config(parts, name="screenscraper"):
+        return {"accounts": {name: parts}}
+
+    both = {"username": "secret:name", "password": "command:show it"}
+    for fine in (config(both), config({"username": "none", "password": "none"}), {"accounts": {}},
+                 {"profiles": [{"name": "a", "match": {"serial": "S1"}, **config({"username": "env:NAME", "password": "env:WORD"})}]}):
+        validate_layer(fine, "config.yaml", user=True, system_ids=IDS)
+    assert "accounts: an unknown key; the accounts reap knows: screenscraper" in problems(config(both, "retroachievements"))
+    assert "an unknown key (did you mean `screenscraper`?); the accounts reap knows: screenscraper" in problems(config(both, "screenscaper"))
+    assert "accounts: expected a map" in problems({"accounts": None})
+    assert "accounts.screenscraper: needs password too" in problems(config({"username": "secret:name"}))
+    assert "profiles[0].accounts.screenscraper: needs username too: an account has every part, in each tier that names it" in problems(
+        {**config(both), "profiles": [{"name": "a", "match": {"serial": "S1"}, **config({"password": "secret:other"})}]})
+    for empty in ({}, {"username": "secret:name", "password": None}, None):
+        assert "accounts.screenscraper" in problems(config(empty))
+    for half in ({"username": "none", "password": "secret:word"}, {"username": "secret:name", "password": "none"}):
+        assert "accounts.screenscraper: `none` goes for every part" in problems(config(half))
+    message = problems(config({"username": "secret:name", "pasword": "secret:word"}))
+    assert "an unknown key (did you mean `password`?); it takes username and password" in message and "needs password too" in message
+
+
 def test_a_config_that_cannot_be_read_is_a_config_error(tmp_path):
     (tmp_path / "config.yaml").mkdir()
     with pytest.raises(ConfigError, match="can't read"):
```

---

### Task 3: The settings step writes them

**Files:**
- Create: `src/reap/settings/accounts.py`, `tests/test_settings_accounts.py`
- Modify: `src/reap/settings/raw.py`, `src/reap/settings/step.py`
- Test: `tests/test_settings_secrets.py`

**Interfaces:**
- Consumes: `Mapping.accounts`; `values["accounts"]`.
- Produces: `raw.secret_value(key, format, value, look_up) -> tuple[str, str | None]`; `accounts.accounts_wanted(app, mapping, stored, accounts, raw, found, look_up) -> tuple[list[KeyChange | Note], list[str]]`.

- [ ] **Step 1:** apply the test part of the diff below.
- [ ] **Step 2:** run `uv run --isolated --python 3.13 pytest -q tests/test_settings_accounts.py tests/test_settings_secrets.py`. Expected: the new tests fail, but for a few that check that something is absent.
- [ ] **Step 3:** apply the rest of the diff.
- [ ] **Step 4:** run the same tests: they pass. Then the suite on both Pythons: 3903 passed, 1 skipped on each.
- [ ] **Step 5:** commit, `git commit -m "The settings step writes an account's keys"`.

```diff
diff --git a/src/reap/settings/accounts.py b/src/reap/settings/accounts.py
new file mode 100644
index 0000000..bd7e3c1
--- /dev/null
+++ b/src/reap/settings/accounts.py
@@ -0,0 +1,56 @@
+"""The accounts your config names, `accounts.<name>` (docs/topics/writing.md#an-account), for the settings step: each part looked up and put in
+the key that an app's mapping gives it. Which accounts an app takes, and where, is its mapping's `accounts` block's to say."""
+
+from __future__ import annotations
+
+from collections.abc import Callable
+from typing import Any
+
+from reap.appdata import KeyRef, Mapping, StoredScan, find_key
+from reap.config.secrets import NONE
+from reap.settings.raw import secret_value
+from reap.settings.wanted import KeyChange, Note
+
+
+def _own(raw: dict[str, dict], ref: KeyRef) -> Any:
+    """What the config's `apps.<app>.raw` says for a key; None where it says nothing."""
+    value: Any = raw.get(ref.file)
+    for name in ref.key:
+        value = value.get(name) if isinstance(value, dict) else None
+    return value
+
+
+def accounts_wanted(
+    app: str, mapping: Mapping, stored: StoredScan | None, accounts: dict[str, dict[str, str]], raw: dict[str, dict],
+    found: dict[str, dict], look_up: Callable[[str], str],
+) -> tuple[list[KeyChange | Note], list[str]]:
+    """What the accounts of a merged config ask of `app`, and a problem for each part that can't be had or that its file can't hold, which
+    names the part and never the value: no part of that account is then wanted. A part whose key `raw` names is the app's own key's to
+    set, or with `none` to leave, so it is looked up nowhere. `found` is `raw` with its secrets looked up (`with_secrets`): where such a key
+    isn't in it, its own problem says why, and no part of the account is wanted either."""
+    items: list[KeyChange | Note] = []
+    problems: list[str] = []
+    for name, parts in mapping.accounts.items():
+        line, given = f"accounts.{name}", accounts.get(name) or {}
+        changes, wrong, whole = [], [], True
+        for part, ref in parts.items():
+            if given.get(part, NONE) == NONE:
+                continue
+            shown = "/".join(ref.key)
+            if (own := _own(raw, ref)) is not None:
+                if own != NONE and _own(found, ref) is None:
+                    whole = False
+                    continue
+                does = f"leaves {shown} as {app} has it" if own == NONE else f"sets {shown} instead"
+                items.append(Note(f"{app} {line}: apps.{app}.raw {does}"))
+                continue
+            key = find_key(stored.facts, ref.file, ref.key)
+            value, why = secret_value(key, stored.facts.places[ref.file].format, given[part], look_up)
+            if why is None:
+                changes.append(KeyChange(ref.file, ref.key, value, line, why=line))
+            else:
+                wrong.append(f"{app}: {line}.{part}: {why}")
+        problems += wrong
+        if whole and not wrong:
+            items += changes
+    return items, problems
diff --git a/src/reap/settings/raw.py b/src/reap/settings/raw.py
index 196749c..f1bbd20 100644
--- a/src/reap/settings/raw.py
+++ b/src/reap/settings/raw.py
@@ -24,6 +24,16 @@ def _keys(level: dict, facts: Facts, file: str, prefix: tuple[str, ...] = ()) ->
             yield from _keys(value, facts, file, path)
 
 
+def secret_value(key: Key, format: str | None, value: str, look_up: Callable[[str], str]) -> tuple[str, str | None]:
+    """The value of a secret the config names, for `key` in a file of `format`, and why it can't be had or the file can't hold it, without the
+    value; None when it can be written."""
+    try:
+        found = look_up(value)
+    except SecretError as exc:
+        return "", str(exc)
+    return found, check_raw_value(key, found, format)
+
+
 def with_secrets(
     app: str, raw: dict[str, dict] | None, stored: StoredScan | None, look_up: Callable[[str], str]
 ) -> tuple[dict[str, dict], list[str]]:
@@ -45,11 +55,7 @@ def with_secrets(
             elif _is_private(stored.facts, file) and key.label is None:
                 got[name] = value  # a key reap can only say it can't write, so its value is asked of nobody
             else:
-                try:
-                    found = look_up(value)
-                    why = check_raw_value(key, found, stored.facts.places[file].format)
-                except SecretError as exc:
-                    why = str(exc)
+                found, why = secret_value(key, stored.facts.places[file].format, value, look_up)
                 if why is None:
                     got[name] = found
                 else:
diff --git a/src/reap/settings/step.py b/src/reap/settings/step.py
index ed7b9fe..9894a3d 100644
--- a/src/reap/settings/step.py
+++ b/src/reap/settings/step.py
@@ -28,6 +28,7 @@ from reap.install.plan import AppPlan
 from reap.install.step import CHANGES, AppsPlan
 from reap.run import Asked, DeviceRun, Outcome, StepPlan
 from reap.secrets import Secrets
+from reap.settings.accounts import accounts_wanted
 from reap.settings.arriving import Arriving
 from reap.settings.artwork import plan_artwork
 from reap.settings.controller import ModePlan, apply_mode, plan_mode
@@ -482,9 +483,13 @@ class SettingsStep:
                 return []
             return [roms[system]] if system in roms else [whole, *([f"{whole}/{table[system]}"] if system in table else [])]
 
+        def look_up(value: str) -> str:
+            return self._look_up(run, value)
+
         named = (run.values["apps"].get(key) or {}).get("raw")
-        found, missing = with_secrets(key, named, stored, lambda value: self._look_up(run, value))
-        work.problems += missing
+        found, missing = with_secrets(key, named, stored, look_up)
+        account, unmet = accounts_wanted(key, mapping, stored, run.values.get("accounts") or {}, named or {}, found, look_up)
+        work.problems += missing + unmet
         raw = raw_wanted(key, found, stored)
         work.raw = [item for item in raw if isinstance(item, KeyChange)]
         reach = reached(self.apps, run.values, key, stored.facts) if stored is not None else frozenset()
@@ -492,6 +497,7 @@ class SettingsStep:
             key, mapping, stored, self.settings, effects, arrangement, storage=storage, roms=list(roms.values()),
             system_files=list(_system_file_folders(run.values, key, yours).values()), fit=fit, raw=raw, passed=reach,
         )
+        wanted += account
         wanted += [_no_folder_known(key, system) for system, _spec in _runs(run.values, key) if system not in table]
         work.notes += [item.text for item in wanted if isinstance(item, Note)]
         listed = run.state.listed(key)
diff --git a/tests/test_settings_accounts.py b/tests/test_settings_accounts.py
new file mode 100644
index 0000000..30c3f11
--- /dev/null
+++ b/tests/test_settings_accounts.py
@@ -0,0 +1,170 @@
+"""An account from `accounts.<name>` to an app's settings file, on a simulated device (docs/topics/writing.md#an-account). Every value is made
+up; MINE is the config's and THEIRS the device's."""
+
+import json
+import shutil
+from dataclasses import replace
+
+import pytest
+
+from reap.appdata import Apps, KeyRef, data_dir
+from reap.run import Outcome
+from reap.settings.accounts import accounts_wanted
+from reap.settings.step import SettingsStep
+from reap.settings.wanted import KeyChange, Note
+from tests.test_settings_raw import secrets
+from tests.test_settings_step import CFG, CFG_PATH, ES_SETTINGS, ESDE, MANAGE, SNES, bench, nova_bench, original_of, planned
+from tests.test_settings_theme import changes, opened  # noqa: F401, a fixture
+
+NAME, PASSWORD = "ScraperUsernameScreenScraper", "ScraperPasswordScreenScraper"
+MINE, THEIRS = ("zqMYNAMEzq", "zqMYWORDzq"), ("zqTHEIRNAMEzq", "zqTHEIRWORDzq")
+BOTH = {"username": "secret:name", "password": "secret:word"}
+WHY = "(accounts.screenscraper)"
+
+
+def holding(*values):
+    """ES-DE's file with these for the user name and the password; None for a key that isn't there."""
+    lines = [f'<string name="{key}" value="{value}" />\n' for key, value in zip((NAME, PASSWORD), values) if value is not None]
+    return ('<?xml version="1.0"?>\n<bool name="InputSwapButtons" value="false" />\n' + "".join(lines)).encode()
+
+
+def run(tmp_path, dev, parts, raw=None, more="", outcome="unchanged"):
+    secrets(tmp_path, name=MINE[0], word=MINE[1])
+    esde = {"raw": {"es_settings.xml": raw}} if raw else {}
+    config = f"accounts: {{screenscraper: {json.dumps(parts)}}}\napps: {{obtainium: {{install: false}}, esde: {json.dumps(esde)}}}\n{more}"
+    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome=outcome, target_sdk=34, permissions=(MANAGE,))], config=config)
+    b.plan = b.step.plan(b.run, b.earlier)
+    return b
+
+
+@pytest.mark.parametrize("held, lines", [
+    ((None, None), {NAME: "(absent)", PASSWORD: "(absent)"}), (("", ""), {NAME: "(empty)", PASSWORD: "(empty)"}),
+    (THEIRS, {NAME: "(another)", PASSWORD: "(another)"}), ((MINE[0], THEIRS[1]), {PASSWORD: "(another)"}), (MINE, {}),
+])
+def test_what_the_device_has_is_told_from_the_configs_and_a_second_plan_is_quiet(tmp_path, opened, held, lines):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*held)
+    b = run(tmp_path, opened, BOTH)
+    assert b.plan.problems == [] and b.plan.notes == [] and b.plan.asked == []
+    assert changes(b.plan) == {key: f"{left} -> (secret)   {WHY}" for key, left in lines.items()} and b.plan.changes == bool(lines)
+    b.step.apply(b.run, b.plan, b.earlier)
+    assert opened.remote_files[ES_SETTINGS] == holding(*MINE)
+    again = run(tmp_path, opened, BOTH).plan
+    assert again.lines == [] and not again.changes
+
+
+@pytest.mark.parametrize("config", ["{}", "{username: none, password: none}"])
+def test_an_account_typed_in_on_the_device_stays_where_the_config_names_none(tmp_path, opened, config):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
+    accounts = "" if config == "{}" else f"accounts: {{screenscraper: {config}}}\n"
+    b = bench(tmp_path, opened, [planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))], config=accounts + "apps: {esde: {install: true}}\n")
+    assert b.step.plan(b.run, b.earlier).lines == []
+
+
+def test_the_original_kept_has_neither_value(tmp_path, opened):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
+    b = run(tmp_path, opened, BOTH)
+    assert b.step.apply(b.run, b.plan, b.earlier) == [Outcome(True, "esde: wrote 2 keys in es_settings.xml")]
+    assert original_of(b, ESDE, ES_SETTINGS).read_bytes() == holding("", "")
+
+
+def test_where_a_part_cant_be_had_neither_is_written_and_the_rest_is(tmp_path, opened):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
+    b = run(tmp_path, opened, {**BOTH, "password": "secret:gone"}, raw={"ScraperRegion": "us"})
+    problem = "esde: accounts.screenscraper.password: secrets.yaml has no gone"
+    assert b.plan.failed and b.plan.problems == [problem] and set(changes(b.plan)) == {"ScraperRegion"}
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert outcomes == [Outcome(False, problem), Outcome(True, "esde: wrote 1 key in es_settings.xml")]
+    assert all(value.encode() in opened.remote_files[ES_SETTINGS] for value in THEIRS)
+
+
+def test_each_part_that_cant_be_had_is_told(tmp_path, opened):  # noqa: F811
+    plan = run(tmp_path, opened, {"username": "secret:gone", "password": "secret:gone_too"}).plan
+    assert plan.problems == [
+        "esde: accounts.screenscraper.username: secrets.yaml has no gone", "esde: accounts.screenscraper.password: secrets.yaml has no gone_too",
+    ]
+
+
+def test_a_value_the_file_cant_hold_is_a_problem_that_doesnt_say_it(tmp_path, opened):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
+    b = run(tmp_path, opened, BOTH)
+    secrets(tmp_path, name=MINE[0], word=f"{MINE[1]}\nx")
+    plan = SettingsStep().plan(b.run, b.earlier)
+    assert plan.problems == ["esde: accounts.screenscraper.password: a value on a line format can't hold a line break"] and plan.lines == []
+
+
+def test_an_apps_own_key_goes_before_the_account_and_its_part_is_looked_up_nowhere(tmp_path, opened):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
+    b = run(tmp_path, opened, {**BOTH, "username": "secret:gone"}, raw={NAME: "secret:word"})
+    assert b.plan.problems == [] and b.plan.notes == [f"esde accounts.screenscraper: apps.esde.raw sets {NAME} instead"]
+    assert changes(b.plan) == {NAME: "(another) -> (secret)   (apps.esde.raw)", PASSWORD: f"(another) -> (secret)   {WHY}"}
+    b.step.apply(b.run, b.plan, b.earlier)
+    assert opened.remote_files[ES_SETTINGS] == holding(MINE[1], MINE[1])
+    left = run(tmp_path, opened, {**BOTH, "username": "secret:gone"}, raw={NAME: "none"}).plan
+    assert left.lines == [] and left.notes == [f"esde accounts.screenscraper: apps.esde.raw leaves {NAME} as esde has it"]
+
+
+def test_no_part_goes_with_an_apps_own_key_that_cant_be_had(tmp_path, opened):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
+    plan = run(tmp_path, opened, BOTH, raw={NAME: "secret:gone"}).plan
+    assert plan.problems == [f"esde: apps.esde.raw.es_settings.xml.{NAME}: secrets.yaml has no gone"] and plan.lines == [] and plan.notes == []
+    told = run(tmp_path, opened, {**BOTH, "password": "secret:gone"}, raw={NAME: "secret:word"}).plan  # the other way round: the own key is written
+    assert set(changes(told)) == {NAME} and told.notes == [f"esde accounts.screenscraper: apps.esde.raw sets {NAME} instead"]
+
+
+def test_a_profile_may_name_another_account_or_none(tmp_path, opened):  # noqa: F811
+    opened.remote_files[ES_SETTINGS] = holding(*THEIRS)
+
+    def profile(parts):
+        return f"profiles: [{{name: mine, match: {{serial: {opened.props['ro.serialno']}}}, accounts: {{screenscraper: {json.dumps(parts)}}}}}]\n"
+
+    gone = {"username": "secret:gone", "password": "secret:gone"}
+    assert run(tmp_path, opened, gone, more=profile({"username": "none", "password": "none"})).plan.lines == []
+    assert set(changes(run(tmp_path, opened, gone, more=profile(BOTH)).plan)) == {NAME, PASSWORD}
+
+
+def test_it_reaches_only_the_app_that_has_it(tmp_path):
+    b = nova_bench(tmp_path, config=f"accounts: {{screenscraper: {json.dumps(BOTH)}}}\n" + SNES)
+    plan = b.step.plan(b.run, b.earlier)  # RetroArch alone: nothing is looked up, and there is no secrets.yaml to look in
+    assert plan.problems == [] and not any("account" in text or "screenscraper" in text for text in [*plan.notes, *plan.lines])
+
+
+def test_another_apps_account_is_one_more_block(tmp_path):
+    """Made up for the test: a block alone brings an account to another app, in another file's format."""
+    shutil.copytree(data_dir(), tmp_path / "data")
+    block = {"made_up": {part: {"file": "retroarch.cfg", "key": f"cheevos_{part}"} for part in ("username", "password")}}
+    with (tmp_path / "data" / "apps" / "retroarch.yaml").open("a", encoding="utf-8") as file:
+        file.write(f"\naccounts: {json.dumps(block)}\n")
+    secrets(tmp_path, name=MINE[0], word=MINE[1])
+    b = nova_bench(tmp_path)
+    b.run.values["accounts"] = {"made_up": BOTH}
+    b.step = SettingsStep(Apps(tmp_path / "data" / "apps"))
+    b.dev.remote_files[CFG_PATH] = CFG
+    plan = b.step.plan(b.run, b.earlier)
+    assert changes(plan)["cheevos_password"] == "(absent) -> (secret)   (accounts.made_up)"
+    b.step.apply(b.run, plan, b.earlier)
+    assert f'cheevos_username = "{MINE[0]}"\ncheevos_password = "{MINE[1]}"\n'.encode() in b.dev.remote_files[CFG_PATH]
+
+
+def test_a_key_in_a_section_is_told_from_one_of_the_same_name_elsewhere():
+    """Made up for the test, in PPSSPP's file, whose keys have a section."""
+    stored = Apps().stored("ppsspp")
+    user = KeyRef("ppsspp.ini", ("Achievements", "AchievementsUserName"))
+    mapping = replace(Apps().mapping("ppsspp"), accounts={"made_up": {"username": user}})
+
+    def wanted(raw):
+        return accounts_wanted("ppsspp", mapping, stored, {"made_up": {"username": "secret:name"}}, raw, raw, lambda value: MINE[0])
+
+    asked = ([KeyChange("ppsspp.ini", user.key, MINE[0], "accounts.made_up", why="accounts.made_up")], [])
+    for raw in ({}, {"ppsspp.ini": {"General": {"AchievementsUserName": "x"}}}, {"ppsspp.ini": {"Achievements": "x"}}):
+        assert wanted(raw) == asked
+    note = Note("ppsspp accounts.made_up: apps.ppsspp.raw sets Achievements/AchievementsUserName instead")
+    assert wanted({"ppsspp.ini": {"Achievements": {"AchievementsUserName": "x"}}}) == ([note], [])
+
+
+def test_before_es_de_was_ever_opened_its_lines_wait_for_the_file(tmp_path, opened):  # noqa: F811
+    del opened.remote_files[ES_SETTINGS]
+    b = run(tmp_path, opened, BOTH)
+    got = changes(b.plan)
+    assert got[NAME] == got[PASSWORD] == f"(absent) -> (secret)   {WHY}"
+    outcomes = b.step.apply(b.run, b.plan, b.earlier)
+    assert outcomes and all(each.pending for each in outcomes) and ES_SETTINGS not in opened.remote_files
diff --git a/tests/test_settings_secrets.py b/tests/test_settings_secrets.py
index 8314872..e2ddcb2 100644
--- a/tests/test_settings_secrets.py
+++ b/tests/test_settings_secrets.py
@@ -247,6 +247,14 @@ def workspace(folder, keys, **named):
     return folder
 
 
+def account(folder, parts, **named):
+    """A workspace that names the account alone: `parts` by name, each where its value is."""
+    workspace(folder, {}, **named)
+    (folder / "config.yaml").write_text(
+        f"accounts: {{screenscraper: {json.dumps(parts)}}}\napps: {{obtainium: {{install: false}}, esde: {{install: true}}}}\n", encoding="utf-8")
+    return folder
+
+
 def reap(folder, dev, *args):
     """A command's exit code and all it printed, tracebacks of a crash included."""
     web = FakeWeb({
@@ -288,6 +296,25 @@ def test_a_secret_shows_nowhere_on_its_way_to_the_app(tmp_path, monkeypatch):
     assert not [path for path in dev.remote_files if path.endswith(".reap-tmp")] and not list((folder / "var/tmp").iterdir())
 
 
+def test_an_account_shows_nowhere_on_its_way_to_the_app_and_then_is_quiet(tmp_path, monkeypatch):
+    folder, dev = account(tmp_path / "ws", {"username": "secret:name", "password": "env:REAP_TEST_PASSWORD"}, name=f"{MARK}name"), Handheld()
+    monkeypatch.setenv("REAP_TEST_PASSWORD", f"{MARK}<&>")
+    assert reap(folder, dev, "apply", "--yes")[0] == 0
+    dev.remote_files[ES_SETTINGS] = ES.encode()  # an account typed in on the device since
+    said = [reap(folder, dev, *args) for args in (["config", "show"], ["plan"], ["by-hand"], ["apply", "--yes"], ["plan"], ["doctor"])]
+    shown, planned_, _asked, applied, again, doctor = said
+    assert "accounts.screenscraper.username" in shown[1] and "secret:name" in shown[1] and "env:REAP_TEST_PASSWORD" in shown[1]
+    for name in ("Username", "Password"):
+        assert f"Scraper{name}ScreenScraper   (another) -> (secret)   (accounts.screenscraper)" in planned_[1]
+    assert applied[0] == 0 and "esde: wrote 2 keys in es_settings.xml" in applied[1] and again[0] == 0 and "Scraper" not in again[1]
+    written = dev.remote_files[ES_SETTINGS].decode()
+    assert f'value="{MARK}name"' in written and f'value="{MARK}&lt;&amp;&gt;"' in written and THEIRS not in written
+    assert "ok    secrets: 2 named in your config; 1 in" in doctor[1]
+    original = (folder / "var/devices/HAND0001/originals" / ESDE / ES_SETTINGS.lstrip("/")).read_text()
+    assert original == ES.replace(THEIRS, "")
+    assert leaks(folder, dev, *(text for _code, text in said)) == []
+
+
 def breaking(monkeypatch, dev, folder, what):
     """One thing gone wrong, each at a point where a secret is at hand."""
     def fails(command):
@@ -316,12 +343,17 @@ def breaking(monkeypatch, dev, folder, what):
         subprocess.run(["git", "init", "-q", str(folder)], check=True)
 
 
+@pytest.mark.parametrize("how", ["raw", "account"])
 @pytest.mark.parametrize("what", [
     "cp", "rm", "push", "a file changed by something else", "a line reap can't follow", "config.yaml", "a value in config.yaml", "secrets.yaml",
     "a line break", "git",
 ])
-def test_a_secret_shows_nowhere_when_something_goes_wrong(tmp_path, monkeypatch, what):
-    folder, dev = workspace(tmp_path / "ws", KEYS, name=MARK), Handheld()
+def test_a_secret_shows_nowhere_when_something_goes_wrong(tmp_path, monkeypatch, what, how):
+    if how == "account":
+        folder = account(tmp_path / "ws", {"username": "secret:name", "password": "env:REAP_TEST_PASSWORD"}, name=MARK)
+    else:
+        folder = workspace(tmp_path / "ws", KEYS, name=MARK)
+    dev = Handheld()
     monkeypatch.setenv("REAP_TEST_PASSWORD", MARK)
     reap(folder, dev, "apply", "--yes")
     dev.remote_files[ES_SETTINGS] = ES.encode()
```

---

## After the tasks

- A fresh review of the whole branch, whose brief includes making either part of the account appear in output, a record or a file left behind.
- `reap plan`, `apply` and `config show` on the simulated device with made-up values: no account there, the same one, another one, and one part
  in the config.
- `docs/topics/devices.md` check 79 is what a real handheld has to show.

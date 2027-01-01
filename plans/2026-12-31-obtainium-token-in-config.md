# The token in the config: implementation plan

> **For agentic workers:** use superpowers:executing-plans, or superpowers:subagent-driven-development, task by task. Each task's code
> is a patch, complete: take it out of this file with the command in the task and apply it with `git apply`.

**Status:** built 2026-12-31 (`961fb40`, `875e7f2`). The patches below are as they were built from; what changed since is in
`tasks/2026-12-31-obtainium-token-in-config.md` and in git.

**Goal:** `obtainium.github_token` takes the name of a secret, `reap doctor` asks GitHub with it, and `plan` says that it isn't sent yet.

**Architecture:** the key joins reap's own config keys, and a short list in `reap.config.secrets` (layer 2) marks it secret, as a stored scan marks an app's. The
checks as the config loads and `named_secrets` go by that list, so the rest of the secrets scheme takes it in with no change. The doctor asks through the same HTTP
client with another token in place of reap's (`Http.with_token`, layer 1). The Obtainium step gains one note.

**Tech stack:** Python 3.11+, PyYAML, pytest. No new dependency.

**Spec:** `plans/2026-12-31-obtainium-settings-design.md`, piece 2: "What you write", the last bullet of "How reap knows it worked", its rows in "Enforced by code, or convention",
row 2 of the build order. The docs are changed already (`docs/spec.md` features 8 and 12, `docs/topics/obtainium.md#your-github-token`, `configuration.md`, `cli.md`, `pack.md`, `architecture.md`).

## Global constraints

- Only piece 2. No file for Obtainium, no push, no question, no record of a hand-over, no change to `--reimport`.
- Without the key everything behaves as before, but for three messages: an unknown key with nothing after it in `pack`, `extra_apks`, `obtainium` or `updates` is no longer quoted, nor is one of GitHub's tokens
  where a key goes, and a `GITHUB_TOKEN` no header can hold is no longer quoted in the error.
- Every token in a test or a trial is made up and says so. No test calls GitHub. The machine's own `GITHUB_TOKEN` is never read into anything printed.
- Nothing runs against the main checkout's `var/`, and no handheld is touched.
- No golden or expected-output tests. No message holds a token.
- A commit is a subject line only: no body, no trailers.
- Both Pythons pass before a task is done: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`.

## Files

| file | change | task |
|---|---|---|
| `src/reap/config/secrets.py` | `OBTAINIUM_TOKEN`, `SECRET_KEYS`: reap's own config keys that take a secret; `holds_token`; a token after a form is refused | 1 |
| `src/reap/config/validate.py` | the key; its value checked by `secret_problem`; a name after a slip isn't quoted | 1 |
| `src/reap/config/settings.py` | `named_secrets` gives reap's own keys too | 1 |
| `src/reap/obtainium/step.py` | `TOKEN_WAITS`, the note | 1 |
| `src/reap/errors.py`, `src/reap/net.py` | `NetError.status`; `Http.with_token`; a token no header can hold is refused, unquoted | 2 |
| `src/reap/commands/doctor.py` | `_token_checks`: a line for each different token | 2 |

## Decisions

- **The doctor runs no `command:`,** by the secrets scheme's rule, so such a token gets a line that says it wasn't asked about.
- **`plan` looks nothing up:** reap has no use for the value yet.
- **A token that can't be looked up has no line of its own:** the `secrets` line says why already.
- **Every unknown key of a section now follows the rule in `configuration.md`** ("shown only where it has a value"), not `obtainium`'s alone: the function is shared. `library`, `shaders` and a few more still don't; the backlog has it.
- **GitHub's tokens are told by how they start** (the pre-flight's findings 1 and 2, 2026-12-31). Otherwise `{github_token ghp_…: x}` and `secret:ghp_…` are printed, since a token is
  letters, digits and `_`, as a name is. Twenty characters have to follow the prefix, so `secret:ghp_for_obtainium` stays a name. A token of another shape after `secret:` still prints, as a password does (backlog).
- **The note doesn't name `reap doctor`** (finding 3): for a `command:` the doctor doesn't ask.
- **The doctor refuses a token with a space in it** (finding 4): GitHub's server would pass over one at its end, so the line would say that a wrong value is good.
- **The check of what a header can hold is the client's too,** not the doctor's, since `http.client`'s own error quotes the header, for `GITHUB_TOKEN` too.

## Review focus

What a person will meet that the design doesn't spell out. Each has its test, in the task named.

1. The token typed where its name goes, or as a key after a slip with a colon, a comma or a quote: never printed (1).
2. A token pasted with a line break or a space at its end, or a dash a web page made long: Python's error would quote `Bearer …` (2).
3. Two names for one token, in two profiles: asked about once, both names on the line (2).
4. `GITHUB_TOKEN` set beside it: the token's request carries the token alone, and the `github` line goes on with reap's own (2).
5. `obtainium.import: false`, or Obtainium neither there nor wanted: the note shows in the first, not in the second (1).

## Task 1: The config takes the token by name

**Produces:** `OBTAINIUM_TOKEN: tuple[str, str]` and `SECRET_KEYS: tuple[tuple[str, str], ...]` in `reap.config.secrets`; `named_secrets(values, apps)` with `("obtainium", "github_token")`
in it where a tier names a token; `TOKEN_WAITS: str` in `reap.obtainium.step`.

- [ ] Take the patch out and apply its tests alone, then run each file by itself: `test_validate.py` and `test_config_show.py` have failures (most of the slips were refused
  unquoted before), and `test_obtainium_commands.py` doesn't import.

```bash
awk '/^~~~~diff task-1$/{f=1;next} /^~~~~$/{f=0} f' plans/2026-12-31-obtainium-token-in-config.md > /tmp/token-task-1.patch && git apply --include='tests/*' /tmp/token-task-1.patch
```

- [ ] Apply the rest, and run them again: they pass.

```bash
git apply --exclude='tests/*' /tmp/token-task-1.patch && uv run --isolated --python 3.13 pytest -q tests/test_validate.py tests/test_config_show.py tests/test_obtainium_commands.py
```

- [ ] Run the suite on both Pythons, then commit: `obtainium.github_token: the config takes Obtainium's token by name, and plan says it isn't sent yet`

~~~~diff task-1
diff --git a/src/reap/config/secrets.py b/src/reap/config/secrets.py
index 0a8bf17..39a7f04 100644
--- a/src/reap/config/secrets.py
+++ b/src/reap/config/secrets.py
@@ -9,12 +9,15 @@ from typing import Any, NamedTuple
 from reap.config.library import command_words
 
 NONE = "none"  # reap leaves what the app has
+OBTAINIUM_TOKEN = ("obtainium", "github_token")  # the token Obtainium is to ask GitHub with (docs/topics/obtainium.md#your-github-token)
+SECRET_KEYS = (OBTAINIUM_TOKEN,)  # reap's own config keys that take a secret; an app's are marked in its stored scan
 _TYPED = (
     "this key is a secret, so its value can't be in this file: put it in secrets.yaml, beside config.yaml, as `<name>: <the value>`, and write"
     " `secret:<name>` here, with no space after the colon; or write `env:<NAME>`, `command:<command line>`, or `none` to leave what the app has"
 )
 SECRET_NAME = re.compile(r"[A-Za-z0-9_.-]+")
 _ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
+_TOKEN = re.compile(r"gh[opsur]_[A-Za-z0-9]{20}|github_pat_[A-Za-z0-9_]{20}")  # how each of GitHub's tokens starts
 
 
 class Reference(NamedTuple):
@@ -30,12 +33,17 @@ def reference(value: str) -> Reference:
     return Reference(form, name)
 
 
+def holds_token(text: str) -> bool:
+    """Whether a text holds one of GitHub's tokens, which are told by how they start. Such a text is never a name, and never shown."""
+    return _TOKEN.search(text) is not None
+
+
 def secret_problem(value: Any) -> str | None:
     """What is wrong with what a config says for a secret, without quoting it; None when it's one of the forms."""
     if value == NONE:
         return None
     form, colon, name = value.partition(":") if isinstance(value, str) else ("", "", "")
-    if not colon or form not in ("secret", "env", "command"):
+    if not colon or form not in ("secret", "env", "command") or holds_token(name):
         return _TYPED
     if form == "secret":
         return None if SECRET_NAME.fullmatch(name) else "`secret:` takes a name of letters, digits, `_`, `-` and `.`, with no space before it"
diff --git a/src/reap/config/settings.py b/src/reap/config/settings.py
index 3a47ae9..9ebd01a 100644
--- a/src/reap/config/settings.py
+++ b/src/reap/config/settings.py
@@ -8,7 +8,7 @@ from typing import Any, Iterator, NamedTuple
 
 from reap.appdata import Apps, Setting, find_key
 from reap.config.resolve import Resolved
-from reap.config.secrets import NONE
+from reap.config.secrets import NONE, SECRET_KEYS
 
 
 class InEffect(NamedTuple):
@@ -89,7 +89,7 @@ def _leaf_paths(values: dict, prefix: tuple[str, ...] = ()) -> Iterator[tuple[st
 def named_secrets(values: dict, apps: Apps) -> dict[tuple[str, ...], str]:
     """Each secret a tier or a merged config names (docs/topics/configuration.md#secrets), by the path of its key:
     `secret:…`, `env:…` or `command:…`. A key that says `none` names none."""
-    named: dict[tuple[str, ...], str] = {}
+    named: dict[tuple[str, ...], str] = {path: value for path in SECRET_KEYS if (value := _at(values, path)) not in (None, NONE)}
     for app, spec in (values.get("apps") or {}).items():
         raw = spec.get("raw") if isinstance(spec, dict) else None
         if not isinstance(raw, dict) or (stored := apps.stored(app)) is None:
diff --git a/src/reap/config/validate.py b/src/reap/config/validate.py
index d9dbff9..2dfe8cf 100644
--- a/src/reap/config/validate.py
+++ b/src/reap/config/validate.py
@@ -34,7 +34,7 @@ from reap.appdata import (
 from reap.config.library import KINDS, STORAGES, command_words, library_of
 from reap.config.match import match_tier
 from reap.config.options import options_of, owner, running_core
-from reap.config.secrets import secret_problem
+from reap.config.secrets import SECRET_KEYS, holds_token, secret_problem
 from reap.errors import ConfigError
 
 TOP_KEYS = (
@@ -45,7 +45,7 @@ PROFILE_TOP_KEYS = tuple(k for k in TOP_KEYS if k not in ("chipsets", "profiles"
 SECTION_KEYS = {
     "pack": ("version",),
     "extra_apks": ("dir",),
-    "obtainium": ("import",),
+    "obtainium": ("import", "github_token"),
     "updates": ("apps", "cores"),
 }
 MOVED_KEYS = {("obtainium", "install"): "apps.obtainium.install"}  # still unknown; the error names the new key
@@ -92,8 +92,11 @@ class _Problems:
     def unknown(self, path: str, key: Any, allowed: Iterable[str], moved_to: str | None = None, *, value: Any = "", quote: bool = True) -> None:
         """A name reap doesn't know. YAML can take a password for one, or for the end of one, after a slip with a colon, so it's shown only where
         it has a `value`, holds no `:` or `=`, and the caller lets it be `quote`d (docs/topics/configuration.md#secrets)."""
+        name = _SLIPPED.split(str(key), maxsplit=1)[0].strip()
+        if holds_token(name):
+            self.items.append(f"{path}: a GitHub token where a key goes; it belongs in secrets.yaml, and its name here")
+            return
         if _SLIPPED.search(str(key)):
-            name = _SLIPPED.split(str(key), maxsplit=1)[0].strip()
             self.items.append(f"{path}: `{name}` needs a colon and a space after it, and then its value{_hint(name, allowed)}")
             return
         hint = f" (did you mean `{moved_to}`?)" if moved_to else _hint(key, allowed)
@@ -221,11 +224,15 @@ def _check_section(section, value, path, problems) -> None:
     if not isinstance(value, dict):
         problems.add(f"{path}: expected a map")
         return
+    bare_secret = any(val is None and (section, key) in SECRET_KEYS for key, val in value.items())  # its value may be on the next line
     for key, val in value.items():
         if (section, key) in GONE_KEYS:
             problems.add(f"{path}.{key}: {GONE_KEYS[(section, key)]}")
         elif key not in SECTION_KEYS[section]:
-            problems.unknown(path, key, SECTION_KEYS[section], MOVED_KEYS.get((section, key)))
+            problems.unknown(path, key, SECTION_KEYS[section], MOVED_KEYS.get((section, key)), value=val, quote=not bare_secret)
+        elif (section, key) in SECRET_KEYS:
+            if (message := secret_problem(val)) is not None:
+                problems.add(f"{path}.{key}: {message}")
         elif key in BOOL_KEYS and not isinstance(val, bool):
             problems.add(f"{path}.{key}: expected true or false")
         elif section in ("pack", "extra_apks") and not isinstance(val, str):
diff --git a/src/reap/obtainium/step.py b/src/reap/obtainium/step.py
index c442049..c9d2197 100644
--- a/src/reap/obtainium/step.py
+++ b/src/reap/obtainium/step.py
@@ -6,6 +6,7 @@ import time
 from dataclasses import dataclass
 from typing import Any
 
+from reap.config.secrets import NONE, OBTAINIUM_TOKEN
 from reap.device.facts import PackageInfo, package_info
 from reap.install.step import AppsPlan
 from reap.obtainium.applist import AppList, form_hash, has_arrived, lacking, pack_entries, read_list
@@ -18,6 +19,7 @@ LOOKS, BETWEEN = 25, 2  # about a minute, with the time each look takes
 NAMED = 5  # how many entries `plan` names
 
 SKIPPED = "Obtainium import skipped: Obtainium is not installed"
+TOKEN_WAITS = "obtainium: your config has a GitHub token for it, which isn't sent: reap can't hand it over yet"
 # Why the pack is sent (docs/topics/obtainium.md#when-it-is-sent). `plan` prints the reason under the import line.
 REIMPORT = "--reimport"
 NOT_SENT = "not sent to this device before"
@@ -95,6 +97,12 @@ def _look(run: DeviceRun, package: str) -> _Seen:
     return _Seen(record, package_info(run.device, package), read_list(run.device, package))
 
 
+def _token(run: DeviceRun) -> str:
+    """Where your config says Obtainium's GitHub token is, or `none`. Nothing is looked up: reap has no use for the token yet."""
+    section, key = OBTAINIUM_TOKEN
+    return run.values[section].get(key, NONE)
+
+
 class ObtainiumImportStep:
     name = "obtainium import"
 
@@ -128,6 +136,12 @@ class ObtainiumImportStep:
         return published if len(due) == len(entries) else [entries[id] for id in due]
 
     def plan(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
+        plan = self._plan_import(run, earlier)
+        if _token(run) != NONE and run.values["apps"]["obtainium"]["package"] in earlier["apps"].data.installed_after(run.installed):
+            plan.notes.append(TOKEN_WAITS)
+        return plan
+
+    def _plan_import(self, run: DeviceRun, earlier: dict[str, StepPlan]) -> StepPlan:
         if not run.values["obtainium"]["import"]:
             return StepPlan(self.name)
         apps: AppsPlan = earlier["apps"].data
diff --git a/tests/test_config_show.py b/tests/test_config_show.py
index d0ac578..21ce994 100644
--- a/tests/test_config_show.py
+++ b/tests/test_config_show.py
@@ -67,6 +67,18 @@ def test_config_show_prints_a_secrets_name_and_looks_nothing_up(tmp_path):
     assert rows["apps.retroarch.raw.retroarch.cfg.cheevos_enable"] == "true"
 
 
+@pytest.mark.parametrize("profile, shown, tier", [
+    ("", "secret:mine", "config.yaml top level"), ("secret:another", "secret:another", '"lent" (serial)'), ("none", "none", '"lent" (serial)'),
+])
+def test_obtainiums_token_merges_like_any_value_and_shows_as_its_name(tmp_path, profile, shown, tier):
+    lent = f"profiles: [{{name: lent, match: {{serial: THOR0001}}, obtainium: {{github_token: '{profile}'}}}}]\n" if profile else ""
+    (tmp_path / "config.yaml").write_text("obtainium: {github_token: secret:mine}\n" + lent, encoding="utf-8")
+    out = io.StringIO()
+    assert cli.main(["--workspace", str(tmp_path), "config", "show"], adb=FakeAdb([FakeDevice()]), out=out) == 0
+    [row] = [line for line in out.getvalue().splitlines() if line.startswith("obtainium.github_token")]
+    assert row.split()[1] == shown and row.endswith(tier)
+
+
 def test_config_show_lists_controller_as_one_row():
     resolved = Resolved(values={"controller": NOVA_CONTROLLER, "pack": {"version": "latest"}},
                         sources={("controller",): 'built-in model profile "rp-nova"', ("pack", "version"): "built-in defaults"},
diff --git a/tests/test_obtainium_commands.py b/tests/test_obtainium_commands.py
index 942b61e..da7a1c2 100644
--- a/tests/test_obtainium_commands.py
+++ b/tests/test_obtainium_commands.py
@@ -271,6 +271,33 @@ def test_a_pack_that_fits_no_link_is_a_problem_that_says_what_to_do_and_stops_no
     assert "org.ppsspp.ppsspp" in dev.packages
 
 
+TOKEN = "obtainium: {github_token: 'command:no-such-program-here'}\n"  # a look-up would fail
+WAITS = f"  {'note':<16} {reap.obtainium.step.TOKEN_WAITS}"
+
+
+def test_a_token_in_the_config_is_one_note_that_looks_nothing_up_and_changes_nothing_else(tmp_path):
+    def both(name, config):
+        folder, dev = tmp_path / name, device()
+        folder.mkdir()
+        dev.tap = taps
+        return [run(folder, args, dev, web(), config=config) for args in (["plan"], ["apply", "--yes"], ["plan"], ["by-hand"])], sent(dev)
+
+    (without, links), (with_one, same) = both("without", CONFIG), both("with", CONFIG + TOKEN)
+    assert [code for code, _text in with_one] == [code for code, _text in without] and links == same == APPS
+    for (_code, text), (_code, plain), notes in zip(with_one, without, (1, 1, 1, 0)):  # apply prints its plan first; by-hand lists only what is yours
+        lines = text.splitlines()
+        assert lines.count(WAITS) == notes and [line for line in lines if line != WAITS] == plain.splitlines()
+    assert recorded(tmp_path / "with")["tag"] == "v7.19.0" and "no-such-program-here" not in state_file(tmp_path / "with").read_text(encoding="utf-8")
+
+
+def test_the_tokens_note_goes_by_obtainium_and_not_by_the_packs_switch(tmp_path):
+    for config, notes in (
+        (CONFIG + TOKEN.replace("{", "{import: false, "), 1), (CONFIG + "obtainium: {github_token: none}\n", 0), (NO_OBTAINIUM + TOKEN, 0),
+    ):
+        _code, text = run(tmp_path, ["plan"], device(), web(), config=config)
+        assert text.splitlines().count(WAITS) == notes, text
+
+
 def imported(tmp_path, apps=APPS, tap=taps):
     """A device that was sent the pack, and what you did with the dialog. Later links are missed until a test says otherwise."""
     dev = device()
diff --git a/tests/test_validate.py b/tests/test_validate.py
index 2c88c09..ed35f1d 100644
--- a/tests/test_validate.py
+++ b/tests/test_validate.py
@@ -53,6 +53,40 @@ def test_obtainium_install_is_an_unknown_key_that_names_apps_obtainium_install()
     assert "profiles[0].obtainium: unknown key `install` (did you mean `apps.obtainium.install`?)" in message
 
 
+MADE_UP = "ghp_zqMARKEDzq00000000000000000000000000"  # as long as GitHub's own
+
+
+def test_obtainiums_token_takes_a_secrets_forms_and_refuses_the_token_itself():
+    for form in ("secret:obtainium_github_token", "secret:ghp_for_obtainium", "env:A_TOKEN", "command:pass show github/obtainium", "none"):
+        validate_layer({"obtainium": {"github_token": form}, "profiles": [{"name": "a", "match": {"model": "M"}, "obtainium": {"github_token": form}}]},
+                       "config.yaml", user=True, system_ids=IDS)
+    pat = f"github_pat_{MADE_UP[4:]}"
+    for written in (MADE_UP, f"secret:{MADE_UP}", f"env:{pat}", f"command:echo {pat}", {"secret": MADE_UP}, 1234):
+        message = problems({"obtainium": {"github_token": written}, "profiles": [{"name": "a", "match": {"model": "M"}, "obtainium": {"github_token": written}}]})
+        for path in ("obtainium", "profiles[0].obtainium"):
+            assert f"{path}.github_token: this key is a secret, so its value can't be in this file" in message
+        assert "zqMARKEDzq" not in message and "1234" not in message
+
+
+@pytest.mark.parametrize("written", [
+    "{github_token:T}", "{github_token: , T: x}", "{github_token, T}", "{T}", "T", "{github_token=T: x}", "{github_token: *T}", "{github_token: !T x}",
+    "[github_token, T]", "\n  github_token:\n    T", "\n  import: true\n    T", "{github_token: secret: T}", "{github_token: {secret: T}}",
+    "{github_token T: x}", "{T: secret:x}", "{T:github_token}", "{T=: x}", "{github_token: '', T: x}", "{}\nT: x", "{}\napps: {obtainium: {T: x}}",
+])
+def test_a_slip_with_obtainiums_token_never_prints_it(tmp_path, written):
+    path = tmp_path / "config.yaml"
+    path.write_text(f"obtainium: {written}\n".replace("T", MADE_UP), encoding="utf-8")
+    with pytest.raises(ConfigError) as info:
+        load_user(path, IDS)
+    assert "zqMARKEDzq" not in str(info.value)
+
+
+def test_a_name_beside_an_empty_secret_isnt_shown_whatever_it_looks_like():
+    """As for an app's own secret keys: YAML takes a value on the next line for a name."""
+    assert "hunter2" not in problems({"obtainium": {"github_token": None, "hunter2": "x"}})
+    assert "obtainium: unknown key `hunter2`" in problems({"obtainium": {"import": None, "hunter2": "x"}})
+
+
 def test_pack_variant_is_gone_and_the_error_says_why():
     message = problems({
         "pack": {"variant": "dual-screen"},
~~~~

## Task 2: The doctor asks GitHub with it

**Uses:** task 1's names. **Produces:** `NetError(message, status=None)`; `Http.with_token(token: str) -> Http`; `local_checks(ctx) -> tuple[list[Check], list[str]]`;
`network_checks(ctx, tokens)`.

- [ ] Take the patch out and apply its tests alone, then run them: the new ones fail, but for those with no token to ask with.

```bash
awk '/^~~~~diff task-2$/{f=1;next} /^~~~~$/{f=0} f' plans/2026-12-31-obtainium-token-in-config.md > /tmp/token-task-2.patch && git apply --include='tests/*' /tmp/token-task-2.patch
```

- [ ] Apply the rest, and run them again: they pass.

```bash
git apply --exclude='tests/*' /tmp/token-task-2.patch && uv run --isolated --python 3.13 pytest -q tests/test_net.py tests/test_doctor.py tests/test_settings_secrets.py tests/test_architecture.py
```

- [ ] Run the suite on both Pythons, then commit: `reap doctor asks GitHub with each different token your config has for Obtainium`

~~~~diff task-2
diff --git a/src/reap/commands/doctor.py b/src/reap/commands/doctor.py
index 147578b..a558c33 100644
--- a/src/reap/commands/doctor.py
+++ b/src/reap/commands/doctor.py
@@ -2,16 +2,22 @@
 
 from __future__ import annotations
 
+import re
 from dataclasses import dataclass
 
 from reap.commands.common import connected, load_configs, why_unusable
 from reap.config.library import command_words
+from reap.config.secrets import OBTAINIUM_TOKEN
 from reap.config.settings import named_secrets
 from reap.errors import NetError, ReapError, SecretError
 from reap.install.wanted import extra_apk_files
 from reap.library.tool import starts
 from reap.secrets import Secrets
 
+RATE_LIMIT = "https://api.github.com/rate_limit"  # asking it costs nothing of the allowance
+TOKEN_CHECK = ".".join(OBTAINIUM_TOKEN)
+_ONE_WORD = re.compile(r"[\x21-\x7e]+")  # GitHub would pass over a space at a token's end, and Obtainium may not
+
 
 @dataclass(frozen=True)
 class Check:
@@ -24,11 +30,16 @@ def add_parser(sub) -> None:
     sub.add_parser("doctor", help="check adb, devices, network and the workspace")
 
 
-def _secrets_checks(ctx, builtin, user) -> list[Check]:
+def _named(builtin, user) -> list[dict[tuple[str, ...], str]]:
+    """The secrets each of your tiers names, whichever device it is for."""
+    return [named_secrets(tier, builtin.apps) for tier in (user, *user.get("profiles", []))]
+
+
+def _secrets_checks(ctx, tiers) -> list[Check]:
     """One line for the secrets, or one for each that is wrong (docs/topics/configuration.md#secrets). No command is run: it could ask you
     to unlock something."""
     secrets = Secrets(ctx.workspace.secrets_path)
-    named = dict.fromkeys(value for tier in (user, *user.get("profiles", [])) for value in named_secrets(tier, builtin.apps).values())
+    named = dict.fromkeys(value for tier in tiers for value in tier.values())
     wrong = [why for value in named if (why := secrets.missing(value)) is not None]
     said = "your config names none"
     if named:
@@ -43,8 +54,42 @@ def _secrets_checks(ctx, builtin, user) -> list[Check]:
     return [Check(False, "secrets", why) for why in dict.fromkeys(wrong)] or [Check(True, "secrets", said)]
 
 
-def local_checks(ctx) -> list[Check]:
-    checks = []
+def _left(http) -> str:
+    """How much is left of GitHub's allowance for the token `http` has."""
+    limit = http.get_json(RATE_LIMIT)["resources"]["core"]
+    return f"{limit['remaining']} of {limit['limit']} API requests left"
+
+
+def _token_checks(ctx, tokens: list[str]) -> list[Check]:
+    """What GitHub says of each different token your config has for Obtainium (docs/topics/obtainium.md#your-github-token), asked with that token
+    and never with reap's own. One that can't be looked up is in the secrets lines, and no command is run."""
+    secrets = Secrets(ctx.workspace.secrets_path)
+    checks, names = [], {}
+    for named in dict.fromkeys(tokens):
+        if secrets.missing(named) is not None:
+            continue
+        if named.startswith("command:"):
+            checks.append(Check(True, TOKEN_CHECK, f"{named}: not asked about, since doctor runs no command"))
+        else:
+            names.setdefault(secrets.look_up(named), []).append(named)
+    for token, same in names.items():
+        whose = " and ".join(same)
+        if not _ONE_WORD.fullmatch(token):
+            checks.append(Check(False, TOKEN_CHECK, f"{whose}: GitHub wasn't asked: it holds a character no token has, such as a space or a line break"))
+            continue
+        try:
+            checks.append(Check(True, TOKEN_CHECK, f"{whose}: GitHub takes it; {_left(ctx.http.with_token(token))}"))
+        except NetError as exc:
+            why = "GitHub refuses it: it's mistyped, has expired or was revoked" if exc.status == 401 else f"GitHub couldn't be asked: {exc}"
+            checks.append(Check(False, TOKEN_CHECK, f"{whose}: {why}"))
+        except (KeyError, TypeError, ValueError):
+            checks.append(Check(False, TOKEN_CHECK, f"{whose}: api.github.com sent an unexpected rate_limit answer"))
+    return checks
+
+
+def local_checks(ctx) -> tuple[list[Check], list[str]]:
+    """What needs no network, and the tokens your config names for Obtainium."""
+    checks, tokens = [], []
     version = ctx.adb.version()
     checks.append(
         Check(True, "adb", version) if version
@@ -74,7 +119,9 @@ def local_checks(ctx) -> list[Check]:
             checks.append(Check(True, "config", f"{ctx.workspace.config_path} ({len(enabled)} systems enabled by name at top level{picked})"))
         else:
             checks.append(Check(True, "config", "no config.yaml (built-in defaults only)"))
-        checks += _secrets_checks(ctx, builtin, user)
+        tiers = _named(builtin, user)
+        tokens = [tier[OBTAINIUM_TOKEN] for tier in tiers if OBTAINIUM_TOKEN in tier]
+        checks += _secrets_checks(ctx, tiers)
         configured = user.get("extra_apks", {}).get("dir", builtin.defaults["extra_apks"]["dir"])
         folder = ctx.workspace.extra_apks_dir(configured)
         if not folder.is_dir():
@@ -89,14 +136,13 @@ def local_checks(ctx) -> list[Check]:
         for command in dict.fromkeys(command for command in named if command is not None):
             why = starts(command_words(command))
             checks.append(Check(why is None, "library", f"{command}: {why or 'starts'}"))
-    return checks
+    return checks, tokens
 
 
-def network_checks(ctx) -> list[Check]:
+def network_checks(ctx, tokens: list[str]) -> list[Check]:
     checks = []
     try:
-        limit = ctx.http.get_json("https://api.github.com/rate_limit")["resources"]["core"]
-        left = f"{limit['remaining']} of {limit['limit']} API requests left"
+        left = _left(ctx.http)
     except NetError as exc:
         checks.append(Check(False, "github", f"api.github.com not reachable: {exc}"))
     except (KeyError, TypeError, ValueError):
@@ -104,6 +150,7 @@ def network_checks(ctx) -> list[Check]:
     else:
         token = "with GITHUB_TOKEN" if ctx.http.has_token else "anonymous; set GITHUB_TOKEN for more"
         checks.append(Check(True, "github", f"{left} ({token})"))
+    checks += _token_checks(ctx, tokens)
     try:
         ctx.http.get("https://buildbot.libretro.com/nightly/android/latest/arm64-v8a/.index-extended")
         checks.append(Check(True, "buildbot", "buildbot.libretro.com reachable"))
@@ -113,7 +160,8 @@ def network_checks(ctx) -> list[Check]:
 
 
 def run(ctx, args) -> int:
-    checks = local_checks(ctx) + network_checks(ctx)
+    checks, tokens = local_checks(ctx)
+    checks += network_checks(ctx, tokens)
     for check in checks:
         print(f"{'ok  ' if check.ok else 'FAIL'}  {check.name}: {check.detail}", file=ctx.out)
     return 0 if all(check.ok for check in checks) else 1
diff --git a/src/reap/errors.py b/src/reap/errors.py
index e986c8d..1c8bc47 100644
--- a/src/reap/errors.py
+++ b/src/reap/errors.py
@@ -11,7 +11,11 @@ class DeviceError(ReapError):
 
 
 class NetError(ReapError):
-    """A download or API request failed."""
+    """A download or API request failed. `status` is the HTTP status of an answer that refuses it; None when none came."""
+
+    def __init__(self, message: str, status: int | None = None):
+        super().__init__(message)
+        self.status = status
 
 
 class ResolveError(ReapError):
diff --git a/src/reap/net.py b/src/reap/net.py
index fd50c64..1f3d850 100644
--- a/src/reap/net.py
+++ b/src/reap/net.py
@@ -5,6 +5,7 @@ from __future__ import annotations
 import http.client
 import json
 import os
+import re
 import urllib.error
 import urllib.request
 from dataclasses import dataclass
@@ -24,6 +25,7 @@ BROWSER_HEADERS = {
     "Accept-Language": "en-US,en;q=0.9",
 }
 GITHUB_ACCEPT = "application/vnd.github+json"
+_UNSENDABLE = re.compile(r"[\r\n]|[^\x00-\xff]")  # http.client refuses a header with one of these, and its error quotes the whole header
 
 
 @dataclass(frozen=True)
@@ -100,6 +102,10 @@ class Http:
     def has_token(self) -> bool:
         return bool(self._token)
 
+    def with_token(self, token: str) -> Http:
+        """The same client with another GitHub token in place of its own, which these requests never use."""
+        return Http(token, self._transport)
+
     def _request(self, url: str, headers: dict[str, str] | None) -> urllib.request.Request:
         _require_https(url)
         # add_header, which Request calls for each of these in turn, replaces a header of the same name in any case.
@@ -107,6 +113,8 @@ class Http:
         if urlparse(url).hostname == "api.github.com":
             request.add_header("Accept", GITHUB_ACCEPT)
             if self._token:
+                if _UNSENDABLE.search(self._token):
+                    raise NetError(f"{url}: not sent: the GitHub token holds a line break or a character no header can")
                 request.add_header("Authorization", f"Bearer {self._token}")
         return request
 
@@ -114,7 +122,7 @@ class Http:
         response = self._transport(self._request(url, headers), sink)
         _require_https(response.url)
         if response.status >= 400:
-            raise NetError(f"{url}: HTTP {response.status}")
+            raise NetError(f"{url}: HTTP {response.status}", response.status)
         return response
 
     def get(self, url: str, headers: dict[str, str] | None = None) -> Response:
diff --git a/tests/test_doctor.py b/tests/test_doctor.py
index 1b68ccc..35bb419 100644
--- a/tests/test_doctor.py
+++ b/tests/test_doctor.py
@@ -1,8 +1,12 @@
 import io
+import json
 import sys
 
+import pytest
+
 from reap import cli
 from reap.errors import NetError
+from reap.net import Response
 from tests.fakenet import FakeWeb
 from tests.fakes import FakeAdb, FakeDevice
 
@@ -129,3 +133,82 @@ def test_the_secrets_line_says_what_is_missing_and_runs_no_command(tmp_path):
         f"ok    secrets: 3 named in your config, 1 by a command, which wasn't run; 3 in {tmp_path / 'secrets.yaml'}"])
     (tmp_path / "secrets.yaml").write_text("a: [zqMARKEDzq]\n", encoding="utf-8")
     assert named("none") == (1, [f"FAIL  secrets: {tmp_path / 'secrets.yaml'}: line 1: expected text after the name, not a map or a list"])
+
+
+# --- Obtainium's token. Every token is made up, and GitHub is a stand-in that knows two of them. -----------------------------------------
+
+GOOD, OTHER, BAD, OWN = "zqGOODzq", "zqOTHERzq", "zqBADzq", "zqOWNzq"
+
+
+class GitHub:
+    """The stand-in network, whose GitHub answers by the token it is asked with."""
+
+    def __init__(self, answer=None):
+        self.asked, self.answer = [], answer  # the token of each rate_limit request; None for a request with none
+
+    def __call__(self, request, sink=None):
+        if request.full_url != RATE_LIMIT:
+            return FakeWeb(NET)(request, sink)
+        token = (request.get_header("Authorization") or "").removeprefix("Bearer ") or None
+        self.asked.append(token)
+        if token in (None, OWN):
+            return Response(200, RATE_LIMIT, {}, NET[RATE_LIMIT].encode())
+        if self.answer is not None:
+            return self.answer(request)
+        left = {GOOD: 4999, OTHER: 0}.get(token)
+        body = b"" if left is None else b'{"resources": {"core": {"remaining": %d, "limit": 5000}}}' % left
+        return Response(401 if left is None else 200, RATE_LIMIT, {}, body)
+
+
+def tokens(tmp_path, monkeypatch, config, github=None, own=OWN, **named):
+    """The doctor's exit code, its lines about Obtainium's token, and the tokens GitHub was asked with; nothing printed holds one."""
+    monkeypatch.setenv("GITHUB_TOKEN", own)
+    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
+    (tmp_path / "secrets.yaml").write_text("".join(f"{name}: {json.dumps(value)}\n" for name, value in named.items()), encoding="utf-8")
+    github = github or GitHub()
+    code, text = run_doctor(tmp_path, FakeAdb([FakeDevice()]), github)
+    assert not [token for token in (GOOD, OTHER, BAD, OWN) if token in text], text
+    return code, [line.replace("obtainium.github_token: ", "") for line in text.splitlines() if "obtainium.github_token: " in line], github.asked
+
+
+def test_each_different_token_for_obtainium_is_asked_about_once_and_never_with_reaps_own(tmp_path, monkeypatch):
+    monkeypatch.setenv("REAP_TEST_TOKEN", GOOD)
+    config = "obtainium: {github_token: secret:a}\nprofiles:\n" + "".join(
+        f"- {{name: p{n}, match: {{serial: S{n}}}, obtainium: {{github_token: '{value}'}}}}\n"
+        for n, value in enumerate(("env:REAP_TEST_TOKEN", "secret:b", "none", "secret:a", "command:no-such-program-here", f'command:"{sys.executable}" -c "open(1/0)"')))
+    code, lines, asked = tokens(tmp_path, monkeypatch, config, a=GOOD, b=OTHER)
+    assert code == 1  # the program that isn't there, which the secrets line names
+    assert lines == [
+        f'ok    command:"{sys.executable}" -c "open(1/0)": not asked about, since doctor runs no command',
+        "ok    secret:a and env:REAP_TEST_TOKEN: GitHub takes it; 4999 of 5000 API requests left",
+        "ok    secret:b: GitHub takes it; 0 of 5000 API requests left",
+    ]
+    assert asked == [OWN, GOOD, OTHER]
+
+
+@pytest.mark.parametrize("config", ["", "obtainium: {import: true}\n", "obtainium: {github_token: none}\n", "obtainium: {github_token: secret:gone}\n"])
+def test_with_no_token_to_ask_with_github_is_asked_once_and_no_line_says_more(tmp_path, monkeypatch, config):
+    code, lines, asked = tokens(tmp_path, monkeypatch, config)
+    assert (code, lines, asked) == (1 if "gone" in config else 0, [], [OWN])
+
+
+def refusing(request):
+    raise NetError(f"{request.full_url}: timed out")
+
+
+@pytest.mark.parametrize("value, answer, says", [
+    (BAD, None, "GitHub refuses it: it's mistyped, has expired or was revoked"),
+    (GOOD, lambda request: Response(403, RATE_LIMIT, {}, b""), f"GitHub couldn't be asked: {RATE_LIMIT}: HTTP 403"),
+    (GOOD, refusing, f"GitHub couldn't be asked: {RATE_LIMIT}: timed out"),
+    (GOOD, lambda request: Response(200, RATE_LIMIT, {}, b"[]"), "api.github.com sent an unexpected rate_limit answer"),
+    *((value, None, "GitHub wasn't asked: it holds a character no token has, such as a space or a line break")
+      for value in (f"{GOOD}\n", f"{GOOD} ", f"{GOOD}\u2014", f"{GOOD}\t")),
+])
+def test_a_token_github_wont_take_or_that_cant_be_asked_about_fails_by_its_name(tmp_path, monkeypatch, value, answer, says):
+    code, lines, _asked = tokens(tmp_path, monkeypatch, "obtainium: {github_token: secret:mine}\n", GitHub(answer), mine=value)
+    assert (code, lines) == (1, [f"FAIL  secret:mine: {says}"])
+
+
+def test_a_token_is_asked_about_though_reaps_own_cant_be_used(tmp_path, monkeypatch):
+    code, lines, asked = tokens(tmp_path, monkeypatch, "obtainium: {github_token: secret:mine}\n", own=f"{OWN}\n", mine=GOOD)
+    assert (code, lines, asked) == (1, ["ok    secret:mine: GitHub takes it; 4999 of 5000 API requests left"], [GOOD])
diff --git a/tests/test_net.py b/tests/test_net.py
index 90ea12a..dd76d21 100644
--- a/tests/test_net.py
+++ b/tests/test_net.py
@@ -43,6 +43,35 @@ def test_github_api_gets_the_token_and_accept_header():
     assert is_desktop_chrome(headers["user-agent"]), headers["user-agent"]
 
 
+def test_another_token_takes_the_place_of_reaps_own(monkeypatch):
+    monkeypatch.setenv("GITHUB_TOKEN", "own")
+    web = FakeWeb({"https://api.github.com/a": "[]", "https://example.org/": "x"})
+    http = Http(transport=web)
+    other = http.with_token("other")
+    for client in (other, http):
+        client.get("https://api.github.com/a")
+        client.get("https://example.org/")
+    assert [headers.get("authorization") for _url, headers in web.requests] == ["Bearer other", None, "Bearer own", None]
+
+
+@pytest.mark.parametrize("token", ["zqMARKEDzq\n", "zqMARKEDzq\r\nX-Thing: 1", "zq\u2014MARKEDzq"])
+def test_a_token_no_header_can_hold_is_never_sent_nor_quoted(monkeypatch, token):
+    def no_network(*args, **kwargs):
+        raise AssertionError("the test reached the network")
+
+    monkeypatch.setattr("socket.create_connection", no_network)
+    with pytest.raises(NetError) as info:
+        Http(token).get("https://api.github.com/a")
+    assert str(info.value) == "https://api.github.com/a: not sent: the GitHub token holds a line break or a character no header can"
+    assert info.value.__cause__ is info.value.__context__ is None  # nor in what a traceback would show
+
+
+def test_a_refusal_carries_its_status():
+    with pytest.raises(NetError, match="^https://example.org/: HTTP 401$") as info:
+        Http(transport=FakeWeb({"https://example.org/": Page(status=401)})).get("https://example.org/")
+    assert info.value.status == 401 and NetError("x").status is None
+
+
 def test_token_is_not_sent_elsewhere():
     web = FakeWeb({"https://example.org/": "x"})
     Http(github_token="tok", transport=web).get("https://example.org/")
diff --git a/tests/test_settings_secrets.py b/tests/test_settings_secrets.py
index 8314872..ea77100 100644
--- a/tests/test_settings_secrets.py
+++ b/tests/test_settings_secrets.py
@@ -12,6 +12,7 @@ import pytest
 from reap import cli
 from reap.errors import DeviceError
 from reap.install.apply import NOT_ATTEMPTED
+from reap.obtainium.step import TOKEN_WAITS
 from reap.pack.fetch import PACK_API
 from reap.run import Outcome
 from reap.settings.kept import left_on_computer
@@ -329,3 +330,18 @@ def test_a_secret_shows_nowhere_when_something_goes_wrong(tmp_path, monkeypatch,
     said = [reap(folder, dev, *args) for args in (["plan"], ["apply", "--yes"], ["by-hand"], ["config", "show"], ["doctor"])]
     assert said[1][0] == 1  # the apply failed, so the case is the one it means to be
     assert leaks(folder, dev, *(text for _code, text in said)) == []
+
+
+@pytest.mark.parametrize("form", ["secret:name", "env:REAP_TEST_PASSWORD", "command"])
+def test_obtainiums_token_shows_nowhere(tmp_path, monkeypatch, form):
+    folder, dev = workspace(tmp_path / "ws", KEYS, name=MARK), Handheld()
+    dev.packages["dev.imranr.obtainium"] = 1
+    monkeypatch.setenv("REAP_TEST_PASSWORD", MARK)
+    if form == "command":
+        form = f"command:{shlex.quote(sys.executable)} -c {shlex.quote('import yaml; print(yaml.safe_load(open(%r))[%r])' % (str(folder / 'secrets.yaml'), 'name'))}"
+    with open(folder / "config.yaml", "a", encoding="utf-8") as config:
+        config.write(f"obtainium: {{github_token: {json.dumps(form)}}}\n")
+    said = [reap(folder, dev, *args) for args in (["plan"], ["apply", "--yes"], ["by-hand"], ["config", "show"], ["doctor"])]
+    assert [code for code, _text in said] == [2, 0, 0, 0, 0], said
+    assert all(TOKEN_WAITS in text for _code, text in said[:2]) and form in said[3][1] and f"obtainium.github_token: {form}: " in said[4][1]
+    assert leaks(folder, dev, *(text for _code, text in said)) == []
~~~~

## Afterwards

- A fresh review that tries to make the token show in output, an error, a process list or a record.
- `reap plan`, `config show` and `doctor` on the simulated handheld with each form and made-up values. The doctor's real line once, with no token and with an obviously made-up one.
- `tasks/backlog.md`: the line for "the Obtainium settings design's plan" (one `Secrets` for a run) goes to piece 3, which is the first to look the token up in a run.

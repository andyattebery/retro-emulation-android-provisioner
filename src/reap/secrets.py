"""Looking up the secrets your config names (docs/topics/configuration.md#secrets), and the one way to tell whether a secret is the one
reap handed over to an app whose file it can't read (docs/topics/writing.md#secrets).

No error here quotes the text of `secrets.yaml` or what a command printed. Each says where reap looked and what was wrong there. A value
goes only to the code that writes it into a file."""

from __future__ import annotations

import hashlib
import hmac
import os
import shutil
import subprocess
import unicodedata
from collections.abc import Mapping
from pathlib import Path

import yaml

from reap.config.library import command_words
from reap.config.secrets import SECRET_NAME, reference
from reap.config.user import over_lines, read_text, yaml_place
from reap.errors import ConfigError, SecretError

_ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")  # what would point git at another repository than the workspace's
_SCRYPT = {"n": 2**15, "r": 8, "p": 1, "maxmem": 2**26}  # 32 MB and some 0.1 s for each guess


class Secrets:
    """One run's look-ups: each secret is looked up once, however many devices and keys ask for it, so a password manager asks you once.
    `path` is the workspace's `secrets.yaml`, read only when a name asks for it."""

    def __init__(self, path: Path, env: Mapping[str, str] | None = None):
        self._path = Path(path).absolute()
        self._env = os.environ if env is None else env
        self._found: dict[str, str | SecretError] = {}
        self._named: dict[str, str] | SecretError | None = None

    def look_up(self, value: str) -> str:
        """The value of a secret as your config names it (`secret:…`, `env:…` or `command:…`, never `none`). SecretError when there is
        none, when it's empty, or when it holds what no app's file can."""
        if value not in self._found:
            try:
                self._found[value] = self._look_up(value)
            except SecretError as exc:
                self._found[value] = exc
        found = self._found[value]
        if isinstance(found, SecretError):
            raise found
        return found

    def missing(self, value: str) -> str | None:
        """Why a secret can't be looked up, as far as reap can tell without running a command; None when nothing is wrong."""
        where = reference(value)
        if where.form == "command":
            program = command_words(where.name)[0]
            return None if shutil.which(program) else f"{program} isn't a program reap can find"
        try:
            self.look_up(value)
        except SecretError as exc:
            return str(exc)
        return None

    def named(self) -> dict[str, str]:
        """Each entry of `secrets.yaml`. SecretError when it isn't there, can't be read, or git could commit it."""
        if self._named is None:
            try:
                self._named = _read(self._path)
            except SecretError as exc:
                self._named = exc
        if isinstance(self._named, SecretError):
            raise self._named
        return self._named

    def _look_up(self, value: str) -> str:
        form, name = reference(value)
        if form == "secret":
            named = self.named()
            if name not in named:
                raise SecretError(f"secrets.yaml has no {name}")
            found, where = named[name], f"{name} in secrets.yaml"
        elif form == "env":
            if name not in self._env:
                raise SecretError(f"the environment has no {name}")
            found, where = self._env[name], f"{name} in the environment"
        else:
            found, where = _printed(command_words(name)), "what its command printed"
        if not found:
            raise SecretError(f"{where} is empty")
        if any(unicodedata.category(char) in ("Cc", "Cs") and char not in "\t\r\n" for char in found):
            raise SecretError(f"{where} holds a control character or a byte that isn't UTF-8 text")
        return found


def _printed(words: tuple[str, ...]) -> str:
    """What a command prints, less one line ending. It gets no input, and what it says on standard error is dropped: either could hold the
    secret, or wait for an answer nobody sees it ask for. A password manager asks on the terminal itself."""
    try:
        done = subprocess.run(list(words), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    except OSError as exc:
        raise SecretError(f"its command can't be started: {words[0]}: {exc.strerror or 'not a program'}") from None
    except ValueError:  # a NUL in it, which YAML's "\0" gives
        raise SecretError("its command line holds a character no command can") from None
    if done.returncode != 0:
        raise SecretError(f"its command failed (exit {done.returncode}); run it yourself to see why")
    try:
        text = done.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise SecretError("what its command printed isn't UTF-8 text") from None
    return text.removesuffix("\n").removesuffix("\r") if text.endswith("\n") else text


def _read(path: Path) -> dict[str, str]:
    """`secrets.yaml`: a flat map of names to text, each value the text as it was typed."""
    if not path.exists():
        raise SecretError("there is no secrets.yaml beside config.yaml")
    if (why := _could_be_committed(path.resolve())) is not None:
        raise SecretError(f"reap won't read {path}: {why}")
    try:
        text = read_text(path)
    except ConfigError as exc:
        raise SecretError(str(exc)) from None
    try:
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as exc:
        raise SecretError(f"{path}: not valid YAML: {yaml_place(exc, text)}") from None
    except RecursionError:
        raise SecretError(f"{path}: expected a map of names to text") from None
    if root is None:
        return {}
    if not isinstance(root, yaml.MappingNode):
        raise SecretError(f"{path}: expected a map of names to text")
    named: dict[str, str] = {}
    for key, value in root.value:
        line = f"{path}: line {key.start_mark.line + 1}"
        if not isinstance(key, yaml.ScalarNode) or not SECRET_NAME.fullmatch(key.value):
            raise SecretError(f"{line}: a name takes letters, digits, `_`, `-` and `.`")
        if key.value in named:
            raise SecretError(f"{line}: a name that is in the file already")
        if not isinstance(value, yaml.ScalarNode):
            raise SecretError(f"{line}: expected text after the name, not a map or a list")
        if value.tag == "tag:yaml.org,2002:null":
            raise SecretError(f"{line}: nothing after the name; where the value starts with # or is null, quote it")
        if over_lines(value):
            raise SecretError(f"{line}: the value goes on over more than one line; quote it, or mend the indent of the line after")
        if text[value.start_mark.index] in "!&":  # the rest of the value, up to a space, would be lost without a word
            raise SecretError(f"{line}: the value starts with a mark that YAML takes for its own; quote the value")
        named[key.value] = value.value
    return named


def _could_be_committed(path: Path) -> str | None:
    """Why git could commit a file, the one a link leads to, or None where it can't: it ignores the file, the folder is in no repository, or there's no git here to ask."""
    if not any((folder / ".git").exists() for folder in path.parents):
        return None
    env = {name: value for name, value in os.environ.items() if name not in _ELSEWHERE}

    def git(*words: str) -> int:
        quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        return subprocess.run(["git", *words, "--", path.name], cwd=path.parent, env=env, check=False, **quiet).returncode

    try:
        ignored = git("check-ignore", "-q")
        if ignored == 0:
            return None
        if ignored != 1:
            return f"git can't say whether it ignores it (exit {ignored}); run `git check-ignore {path.name}` there to see why"
        if git("ls-files", "--error-unmatch") == 0:
            return f"git tracks it, so its secrets are in your history; run `git rm --cached {path.name}`, add the line `{path.name}` to" \
                   f" {path.parent / '.gitignore'}, and change the secrets"
    except OSError:
        return None
    return f"git doesn't ignore it, so it could be committed; add the line `{path.name}` to {path.parent / '.gitignore'}"


def handed_over(value: str) -> dict[str, str]:
    """A record of a secret handed to an app whose file reap can't read: a salted, slow hash. A random token can't be got back from it; a
    short password could be guessed by someone who has the record. So it's only for an app reap can't read the secret back from."""
    salt = os.urandom(16)
    return {"salt": salt.hex(), "scrypt": _hashed(value, salt).hex()}


def is_handed_over(value: str, record: Mapping[str, str]) -> bool:
    """Whether a secret is the one a record of `handed_over` was made from."""
    return hmac.compare_digest(_hashed(value, bytes.fromhex(record["salt"])), bytes.fromhex(record["scrypt"]))


def _hashed(value: str, salt: bytes) -> bytes:
    return hashlib.scrypt(value.encode("utf-8"), salt=salt, **_SCRYPT)

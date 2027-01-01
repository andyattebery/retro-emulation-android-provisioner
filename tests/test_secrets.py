"""Looking a secret up (docs/topics/configuration.md#secrets). Every value here is made up. MARK stands for a secret's text: no message may
hold it."""

import json
import shlex
import subprocess
import sys

import pytest

from reap.config.secrets import Reference, reference, secret_problem
from reap.device.adb import Adb
from reap.device.staged import staged
from reap.errors import DeviceError, SecretError
from reap.secrets import Secrets, handed_over, is_handed_over
from tests.fakes import FakeDevice

MARK = "zqMARKEDzq"


def python(code):
    return f"command:{shlex.quote(sys.executable)} -c {shlex.quote(code)}"


def refused(secrets, value):
    with pytest.raises(SecretError) as info:
        secrets.look_up(value)
    assert MARK not in str(info.value)
    return str(info.value)


def in_git(folder, *ignored):
    subprocess.run(["git", "init", "-q", str(folder)], check=True)
    (folder / ".gitignore").write_text("".join(f"{line}\n" for line in ignored), encoding="utf-8")


@pytest.mark.parametrize("value", ["secret:screen.scraper_1-a", "env:MY_TOKEN", "command:op read 'op://x/y z/password'", "none"])
def test_the_forms_a_config_may_use(value):
    assert secret_problem(value) is None


@pytest.mark.parametrize("value, says", [
    (MARK, "this key is a secret, so its value can't be in this file: put it in secrets.yaml"),
    (f"https://{MARK}", "can't be in this file"), (f"Secret:{MARK}", "can't be in this file"), (1234, "can't be in this file"),
    (None, "can't be in this file"), ("", "can't be in this file"), ({"secret": MARK}, "with no space after the colon"),
    (f"secret: {MARK}", "`secret:` takes a name of letters"), ("secret:", "`secret:` takes a name of letters"),
    (f"env:{MARK}-1", "`env:` takes the name of an environment variable"),
    (f"command:echo '{MARK}", "`command:` has a quote that is never closed"), ("command:  ", "`command:` takes a command line"),
])
def test_anything_else_is_refused_without_quoting_it(value, says):
    message = secret_problem(value)
    assert says in message and MARK not in message


def test_a_reference_is_split_at_its_first_colon():
    assert reference("command:op read op://a/b") == Reference("command", "op read op://a/b")


def test_each_form_is_looked_up(tmp_path):
    (tmp_path / "secrets.yaml").write_text("pin: 0123\nyes_no: yes\nquoted: 'a # b: c'\nemoji: pä🎮\n", encoding="utf-8")
    secrets = Secrets(tmp_path / "secrets.yaml", env={"TOKEN": "from env "})
    assert [secrets.look_up(f"secret:{name}") for name in ("pin", "yes_no", "quoted", "emoji")] == ["0123", "yes", "a # b: c", "pä🎮"]
    assert secrets.look_up("env:TOKEN") == "from env "
    for printed, taken in ((r"a b\n", "a b"), (r"a\r\n", "a"), (r"a\n\n", "a\n"), ("a", "a")):  # less one line ending
        assert secrets.look_up(python(f"import sys; sys.stdout.buffer.write(b'{printed}')")) == taken


def test_a_secret_is_looked_up_once_found_or_not(tmp_path):
    def asks(name, ends):
        return python(f"open({str(tmp_path / name)!r}, 'a').write('x'); print('v'); raise SystemExit({ends})")

    secrets = Secrets(tmp_path / "secrets.yaml")
    for _device in range(3):
        assert secrets.look_up(asks("good", 0)) == "v"
        refused(secrets, asks("bad", 3))
    assert (tmp_path / "good").read_text() == (tmp_path / "bad").read_text() == "x"


def test_what_cant_be_looked_up_says_where_reap_looked_and_no_more(tmp_path):
    path = tmp_path / "secrets.yaml"
    assert refused(Secrets(path), "secret:mine") == "there is no secrets.yaml beside config.yaml"
    path.write_text(f"other: {MARK}\nblank: ''\nbell: \"{MARK}\\a\"\n", encoding="utf-8")
    secrets = Secrets(path, env={"EMPTY": "", "ESC": f"\x1b[1m{MARK}", "BYTE": f"{MARK}\udcff"})
    assert refused(secrets, "secret:mine") == "secrets.yaml has no mine"
    assert refused(secrets, "secret:blank") == "blank in secrets.yaml is empty"
    assert refused(secrets, "secret:bell").startswith("bell in secrets.yaml holds a control character")
    assert refused(secrets, "env:NOT_SET") == "the environment has no NOT_SET"
    assert refused(secrets, "env:EMPTY") == "EMPTY in the environment is empty"
    for name in ("ESC", "BYTE"):
        assert refused(secrets, f"env:{name}").startswith(f"{name} in the environment holds a control character or a byte")
    assert refused(secrets, "command:no-such-program-here get x") == "its command can't be started: no-such-program-here: No such file or directory"
    assert refused(secrets, f"command:echo {MARK}\0") == "its command line holds a character no command can"
    noisy = f"import sys; print('{MARK}'); print('{MARK}', file=sys.stderr); raise SystemExit(7)"
    assert refused(secrets, python(noisy.replace(MARK, "zq' 'MARKEDzq"))) == "its command failed (exit 7); run it yourself to see why"
    assert refused(secrets, python("print()")) == "what its command printed is empty"
    assert refused(secrets, python(r"import sys; sys.stdout.buffer.write(b'\xff')")) == "what its command printed isn't UTF-8 text"


def test_a_commands_standard_error_isnt_shown_and_it_gets_no_input(tmp_path, capfd):
    assert Secrets(tmp_path / "secrets.yaml").look_up(python("import sys; sys.stderr.write('loud'); print(len(sys.stdin.read()))")) == "0"
    assert capfd.readouterr() == ("", "")


@pytest.mark.parametrize("text, says", [
    (f"a: x\nmine: *{MARK}\n", "not valid YAML: line 2, column 7"), (f"mine: {MARK}: x\n", "not valid YAML: line 1, column 17"),
    (f"mine: '{MARK}\n", "not valid YAML: line 2, column 1"), (f"a: x\nb: {MARK}\x07\n", "not valid YAML: line 2, column 14"),
    (MARK, "expected a map of names to text"), (f"- {MARK}\n", "expected a map of names to text"),
    (f"a: x\nmine: [{MARK}]\n", "line 2: expected text after the name, not a map or a list"),
    (f"mine:\n  {MARK}: x\n", "line 1: expected text after the name, not a map or a list"),
    (f"mine: {MARK}\nmine: x\n", "line 2: a name that is in the file already"), (f"{MARK} x: y\n", "line 1: a name takes letters"),
    (f"a: x\nmine: !{MARK} rest\n", "line 2: the value starts with a mark that YAML takes for its own; quote"),
    (f"mine: &{MARK} rest\n", "line 1: the value starts with a mark"), ("mine: " + "[" * 5000, "expected a map of names to text"),
    (f"a: x\n  mine:{MARK}\n", "line 1: the value goes on over more than one line"),
    ("a: x\nmine:\n", "line 2: nothing after the name"), ("mine: #x\n", "line 1: nothing after the name"),
])
def test_a_secrets_file_that_isnt_a_map_of_names_to_text_is_refused_by_its_line(tmp_path, text, says):
    path = tmp_path / "secrets.yaml"
    path.write_text(text, encoding="utf-8")
    assert refused(Secrets(path), "secret:mine").startswith(f"{path}: {says}")


def test_an_empty_secrets_file_has_no_names_and_one_that_isnt_utf8_is_refused(tmp_path):
    path = tmp_path / "secrets.yaml"
    path.write_text("# none yet\n", encoding="utf-8")
    assert refused(Secrets(path), "secret:mine") == "secrets.yaml has no mine"
    path.write_bytes(b"mine: \xff\n")
    assert refused(Secrets(path), "secret:mine") == f"{path}: not UTF-8 text; save it as UTF-8"


def test_in_git_the_file_is_read_only_where_git_ignores_it(tmp_path, monkeypatch):
    workspace = tmp_path / "repo" / "handhelds"  # the workspace may be a folder of the repository
    workspace.mkdir(parents=True)
    path = workspace / "secrets.yaml"
    path.write_text(f"mine: {MARK}\n", encoding="utf-8")
    in_git(tmp_path / "repo")
    line = f"add the line `secrets.yaml` to {workspace / '.gitignore'}"
    assert refused(Secrets(path), "secret:mine") == f"reap won't read {path}: git doesn't ignore it, so it could be committed; {line}"
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere"))  # as inside a git hook: the workspace's own repository is asked all the same
    (workspace / ".gitignore").write_text("secrets.yaml\n", encoding="utf-8")
    assert Secrets(path).look_up("secret:mine") == MARK
    monkeypatch.delenv("GIT_DIR")
    subprocess.run(["git", "-C", str(workspace), "add", "-f", "secrets.yaml"], check=True)
    assert "git tracks it, so its secrets are in your history" in refused(Secrets(path), "secret:mine")  # whatever .gitignore says


def test_a_link_to_a_file_git_tracks_is_refused(tmp_path):
    dotfiles, workspace = tmp_path / "dotfiles", tmp_path / "workspace"
    for folder in (dotfiles, workspace):
        folder.mkdir()
    in_git(dotfiles)
    (dotfiles / "secrets.yaml").write_text(f"mine: {MARK}\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(dotfiles), "add", "secrets.yaml"], check=True)
    (workspace / "secrets.yaml").symlink_to(dotfiles / "secrets.yaml")
    said = refused(Secrets(workspace / "secrets.yaml"), "secret:mine")
    assert "git tracks it" in said and str(dotfiles / ".gitignore") in said


def test_without_git_here_or_where_git_cant_tell(tmp_path, monkeypatch):
    path = tmp_path / "secrets.yaml"
    path.write_text("mine: x\n", encoding="utf-8")
    (tmp_path / ".git").write_text("gitdir: nowhere\n", encoding="utf-8")  # a repository git can't read: it can't say, so reap doesn't read
    assert "git can't say whether it ignores it (exit 128)" in refused(Secrets(path), "secret:mine")
    monkeypatch.setenv("PATH", str(tmp_path))
    assert Secrets(path).look_up("secret:mine") == "x"


def test_what_is_missing_is_told_without_running_a_command(tmp_path):
    secrets = Secrets(tmp_path / "secrets.yaml", env={"SET": "x"})
    ran = tmp_path / "ran"
    assert secrets.missing(python(f"open({str(ran)!r}, 'w')")) is None and not ran.exists()
    assert secrets.missing("command:no-such-program-here x") == "no-such-program-here isn't a program reap can find"
    assert secrets.missing("env:SET") is None and secrets.missing("env:UNSET") == "the environment has no UNSET"
    assert secrets.missing("secret:a") == "there is no secrets.yaml beside config.yaml"


def test_a_record_of_what_was_handed_over_tells_it_from_another_and_doesnt_hold_it():
    one, two = handed_over(MARK), handed_over(MARK)
    assert is_handed_over(MARK, one) and is_handed_over(MARK, two) and not is_handed_over(MARK + "x", one)
    assert one["salt"] != two["salt"] and one["scrypt"] != two["scrypt"]  # so two records of one secret don't show they are
    assert MARK not in json.dumps(one) and MARK.encode().hex() not in json.dumps(one)


class Interrupted(FakeDevice):
    """A device whose push, or whose block, ends badly."""

    def push(self, local, remote):
        super().push(local, remote)
        self.seen = (local, local.read_bytes(), local.stat().st_mode & 0o777)
        if getattr(self, "fails", None):
            raise self.fails


@pytest.mark.parametrize("fails", [DeviceError("lost"), KeyboardInterrupt(), OSError("disk")])
def test_a_staged_copy_is_gone_however_the_push_ends(tmp_path, fails):
    dev = Interrupted()
    dev.fails = fails
    with pytest.raises(type(fails)):
        with staged(dev, b"new", "/sdcard/a b.cfg", tmp_path / "tmp" / "S1"):
            raise AssertionError("the block doesn't run")
    assert dev.deleted == ["/sdcard/a b.cfg.reap-tmp"] and dev.remote_files == {} and list((tmp_path / "tmp").iterdir()) == []


@pytest.mark.parametrize("fails", [None, DeviceError("refused"), KeyboardInterrupt()])
def test_a_staged_copy_is_there_for_the_block_alone_and_on_the_computer_only_for_the_push(tmp_path, fails):
    dev, folder = Interrupted(), tmp_path / "tmp" / "S1"
    try:
        with staged(dev, b"new", "/sdcard/a.cfg", folder) as copy:
            assert dev.remote_files == {copy: b"new"} and not folder.exists()
            if fails is not None:
                raise fails
    except type(fails) if fails is not None else ():
        pass
    local, data, mode = dev.seen
    assert data == b"new" and mode == 0o600 and local.parent == folder
    assert dev.remote_files == {} and not local.exists()


def test_when_the_device_is_lost_what_went_wrong_first_is_reported(tmp_path):
    dev = FakeDevice()

    def gone(command):
        raise DeviceError("rm: no device")

    dev.on("rm -f ", gone)
    with pytest.raises(DeviceError, match="^first$"):
        with staged(dev, b"new", "/sdcard/a.cfg", tmp_path):
            raise DeviceError("first")


def test_a_read_that_stops_part_way_never_says_what_it_had_read():
    answer = subprocess.CompletedProcess([], 0, "yes\n", "")
    partial = subprocess.CompletedProcess([], 1, f'cheevos_password = "{MARK}"'.encode(), b"")
    dev = Adb(runner=lambda args: answer, binary_runner=lambda args: partial).device("X")
    with pytest.raises(DeviceError, match=r"^X: reading /sdcard/x\.cfg failed: exit 1$"):
        dev.read("/sdcard/x.cfg")

import io
from pathlib import Path

import pytest

from reap import __version__, cli
from reap.errors import ReapError


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"reap {__version__}"


def test_reap_error_is_reported_and_exits_1(monkeypatch):
    def add(sub):
        sub.add_parser("boom")

    def run(ctx, args):
        raise ReapError("something specific went wrong")

    monkeypatch.setattr(cli, "commands", lambda: {"boom": (add, run)})
    err = io.StringIO()
    assert cli.main(["boom"], adb=object(), err=err) == 1
    assert err.getvalue() == "reap: error: something specific went wrong\n"


def test_ctrl_c_ends_a_command_with_a_line_and_exit_1(monkeypatch):
    def run(ctx, args):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "commands", lambda: {"boom": (lambda sub: sub.add_parser("boom"), run)})
    err = io.StringIO()
    assert cli.main(["boom"], adb=object(), err=err) == 1
    assert err.getvalue() == "\nreap: stopped by Ctrl-C\n"


def test_usage_errors_exit_1_because_2_means_pending(capsys):
    for argv in (["no-such-command"], ["config"]):
        with pytest.raises(SystemExit) as exit_info:
            cli.main(argv)
        assert exit_info.value.code == 1
        assert "reap: error:" in capsys.readouterr().err

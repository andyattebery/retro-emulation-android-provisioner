import io
from pathlib import Path

import pytest

from reap import __version__, cli
from reap.errors import ReapError
from reap.workspace import Workspace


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


def test_workspace_option_sets_the_root(monkeypatch, tmp_path):
    seen = {}

    def add(sub):
        sub.add_parser("where")

    def run(ctx, args):
        seen["root"] = ctx.workspace.root
        return 0

    monkeypatch.setattr(cli, "commands", lambda: {"where": (add, run)})
    assert cli.main(["--workspace", str(tmp_path), "where"], adb=object()) == 0
    assert seen["root"] == tmp_path.resolve()


def test_workspace_paths(tmp_path):
    ws = Workspace(tmp_path)
    assert ws.config_path == tmp_path / "config.yaml"
    assert ws.cache == tmp_path / "var" / "cache"
    assert ws.device_dir("ABC") == tmp_path / "var" / "devices" / "ABC"
    assert ws.extra_apks_dir("extra-apks") == tmp_path / "extra-apks"
    elsewhere = tmp_path / "elsewhere"
    assert ws.extra_apks_dir(str(elsewhere)) == elsewhere


def test_usage_errors_exit_1_because_2_means_pending(capsys):
    for argv in (["no-such-command"], ["config"]):
        with pytest.raises(SystemExit) as exit_info:
            cli.main(argv)
        assert exit_info.value.code == 1
        assert "reap: error:" in capsys.readouterr().err

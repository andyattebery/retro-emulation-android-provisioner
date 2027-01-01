"""The `reap` command line: parsing and dispatch (docs/topics/cli.md)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Callable, NoReturn, TextIO

from reap import __version__
from reap.context import Context
from reap.errors import ReapError
from reap.workspace import Workspace

AddParser = Callable[[Any], None]
Run = Callable[[Context, argparse.Namespace], int]


def commands() -> dict[str, tuple[AddParser, Run]]:
    """Every subcommand: name -> (adds its parser, runs it). Later tasks add entries here."""
    from reap.commands import by_hand, config, devices, doctor, pack, plan_apply

    return {
        "devices": (devices.add_parser, devices.run),
        "config": (config.add_parser, config.run),
        "doctor": (doctor.add_parser, doctor.run),
        "plan": (plan_apply.add_plan_parser, plan_apply.run_plan),
        "apply": (plan_apply.add_apply_parser, plan_apply.run_apply),
        "by-hand": (by_hand.add_parser, by_hand.run),
        "pack": (pack.add_parser, pack.run),
    }


class _Parser(argparse.ArgumentParser):
    """A usage error exits 1 like any other failure, because 2 means something is pending
    (docs/topics/cli.md#exit-codes). Subcommand parsers inherit this class."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(1, f"reap: error: {message}\n")


def build_parser(table: dict[str, tuple[AddParser, Run]]) -> argparse.ArgumentParser:
    parser = _Parser(
        prog="reap",
        description="Install and configure emulation apps on Android retro handhelds over ADB.",
    )
    parser.add_argument("--version", action="version", version=f"reap {__version__}")
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="folder holding config.yaml, extra-apks/ and var/ (default: current directory)",
    )
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    for add_parser, _run in table.values():
        add_parser(sub)
    return parser


def main(
    argv: list[str] | None = None,
    *,
    adb: Any = None,
    out: TextIO | None = None,
    err: TextIO | None = None,
    http: Any = None,
    ask: Callable[[str], bool] | None = None,
) -> int:
    """`http` is an `Http`, or a bare transport (such as a test's `FakeWeb`) to wrap in one."""
    table = commands()
    parser = build_parser(table)
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(out or sys.stdout)
        return 1
    if adb is None:
        from reap.device.adb import Adb

        adb = Adb()
    from reap.net import Http

    if http is None:
        http = Http()
    elif not isinstance(http, Http):
        http = Http(transport=http)
    if out is None and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # a `?` for a character that Windows's code page lacks, where output is piped
    ctx = Context(
        workspace=Workspace((args.workspace or Path.cwd()).resolve()),
        adb=adb,
        out=out or sys.stdout,
        err=err or sys.stderr,
        http=http,
    )
    if ask is not None:
        ctx.ask = ask
    _add, run = table[args.command]
    try:
        return run(ctx, args)
    except ReapError as exc:
        print(f"reap: error: {exc}", file=ctx.err)
        return 1
    except KeyboardInterrupt:  # anywhere but in a copy of your library, which catches it itself
        print("\nreap: stopped by Ctrl-C", file=ctx.err)
        return 1

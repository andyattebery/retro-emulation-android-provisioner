"""`reap config show` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import add_device_options, load_configs, select
from reap.config.options import unused_options
from reap.config.resolve import resolve
from reap.config.settings import secret_paths
from reap.config.show import render
from reap.settings.rules import answers


def add_parser(sub) -> None:
    config = sub.add_parser("config", help="inspect the merged config")
    actions = config.add_subparsers(dest="config_command", required=True, metavar="ACTION")
    show = actions.add_parser("show", help="print a device's merged config and where each value came from")
    add_device_options(show, allow_all=False)


def run(ctx, args) -> int:
    builtin, user = load_configs(ctx)
    (chosen,) = select(ctx, builtin, user, args.device, False)
    resolved = resolve(builtin, user, chosen.facts)
    if resolved.family is None:
        print(
            f"warning: {chosen.facts.soc_model or 'empty ro.soc.model'} is in no chipset family; "
            "no chipset tier applies",
            file=ctx.err,
        )
    worked_out = answers(resolved, builtin.settings, builtin.apps)
    secret, unused = secret_paths(resolved.values, builtin.apps), unused_options(resolved.values, builtin.apps)
    print(render(resolved, secret, worked_out, unused), file=ctx.out)
    return 0

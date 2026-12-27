"""`reap config show` and `reap config options` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.appdata import Apps
from reap.commands.common import add_device_options, load_configs, select
from reap.config.card import put_on_card
from reap.config.options import listing, options_of, unused_options
from reap.config.resolve import resolve
from reap.config.settings import secret_paths
from reap.config.show import render
from reap.config.validate import no_options
from reap.errors import ConfigError
from reap.settings.rules import answers


def add_parser(sub) -> None:
    config = sub.add_parser("config", help="inspect the merged config, or list a core's options")
    actions = config.add_subparsers(dest="config_command", required=True, metavar="ACTION")
    show = actions.add_parser("show", help="print a device's merged config and where each value came from")
    add_device_options(show, allow_all=False)
    options = actions.add_parser("options", help="list a RetroArch core's own options, their choices and their defaults")
    options.add_argument("core", metavar="CORE", help="a core's name, as under `cores`")


def run(ctx, args) -> int:
    return _options(ctx, args.core) if args.config_command == "options" else _show(ctx, args)


def _options(ctx, core: str) -> int:
    """No device and no config.yaml is read, so a config with a mistake in it doesn't stop you looking one up."""
    apps = Apps()
    if (why := no_options(core, apps)) is not None:
        raise ConfigError(why)
    print(listing(core, options_of(core, apps)), file=ctx.out)
    return 0


def _show(ctx, args) -> int:
    builtin, user = load_configs(ctx)
    (chosen,) = select(ctx, builtin, user, args.device, False)
    resolved = put_on_card(resolve(builtin, user, chosen.facts), chosen.device)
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

"""`reap config show`, `reap config options` and `reap config keys` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.appdata import Apps
from reap.commands.common import add_device_options, load_configs, select
from reap.config.card import put_on_card
from reap.config.keys import listing as key_listing, no_keys
from reap.config.options import listing, options_of, unused_options
from reap.config.resolve import resolve
from reap.config.show import render
from reap.config.validate import no_options
from reap.errors import ConfigError
from reap.settings.rules import answers


def add_parser(sub) -> None:
    config = sub.add_parser("config", help="inspect the merged config, or list a core's options or an app's keys")
    actions = config.add_subparsers(dest="config_command", required=True, metavar="ACTION")
    show = actions.add_parser("show", help="print a device's merged config and where each value came from")
    add_device_options(show, allow_all=False)
    options = actions.add_parser("options", help="list a RetroArch core's own options, their choices and their defaults")
    options.add_argument("core", metavar="CORE", help="a core's name, as under `cores`")
    keys = actions.add_parser("keys", help="list an app's own keys, as `apps.<app>.raw` takes them, with their menus, choices and defaults")
    keys.add_argument("app", metavar="APP", help="an app's key, as under `apps`")
    keys.add_argument("word", metavar="WORD", nargs="?", help="only the keys whose file, name, menu or name on screen holds this, in any case")


def run(ctx, args) -> int:
    if args.config_command == "options":
        return _options(ctx, args.core)
    if args.config_command == "keys":
        return _keys(ctx, args.app, args.word)
    return _show(ctx, args)


def _options(ctx, core: str) -> int:
    """No device and no config.yaml is read, so a config with a mistake in it doesn't stop you looking one up."""
    apps = Apps()
    if (why := no_options(core, apps)) is not None:
        raise ConfigError(why)
    print(listing(core, options_of(core, apps)), file=ctx.out)
    return 0


def _keys(ctx, app: str, word: str | None) -> int:
    """As _options: no device and no config.yaml is read."""
    apps = Apps()
    if (why := no_keys(app, apps)) is not None:
        raise ConfigError(why)
    print(key_listing(app, apps.stored(app).facts, apps.mapping(app), word), file=ctx.out)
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
    print(render(resolved, worked_out, unused_options(resolved.values, builtin.apps)), file=ctx.out)
    return 0

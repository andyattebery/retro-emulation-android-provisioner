"""`reap pack [--resolve]` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import add_device_options, load_configs, select
from reap.config.resolve import resolve
from reap.errors import ReapError
from reap.install.wanted import wanted_apps
from reap.pack.fetch import fetch_pack
from reap.pack.resolve import Resolver


def add_parser(sub) -> None:
    parser = sub.add_parser("pack", help="show the pack release and variant; --resolve shows each app's APK")
    add_device_options(parser, allow_all=False)
    parser.add_argument("--resolve", action="store_true", help="resolve every app the device needs, without installing")


def run(ctx, args) -> int:
    builtin, user = load_configs(ctx)
    (chosen,) = select(ctx, builtin, user, args.device, False)
    values = resolve(builtin, user, chosen.facts).values
    pack = fetch_pack(ctx.http, ctx.workspace.cache / "packs", values["pack"]["version"], values["pack"]["variant"])
    print(f"{chosen.facts.serial}: pack {pack.tag} ({pack.variant}), {len(pack.entries)} entries", file=ctx.out)
    if not args.resolve:
        return 0
    wants, problems = wanted_apps(values, pack, ctx.workspace.extra_apks_dir(values["extra_apks"]["dir"]))
    resolver = Resolver(ctx.http)
    failed = bool(problems)
    for want in wants:
        if want.kind == "extra":
            print(f"  {want.key:<16} extra-apks/{want.key}", file=ctx.out)
            continue
        try:
            resolution = resolver.resolve(want.entry, chosen.facts.abis)
            print(f"  {want.key:<16} {resolution.version:<14} {resolution.url}", file=ctx.out)
        except ReapError as exc:
            failed = True
            print(f"  {want.key:<16} FAIL {exc}", file=ctx.out)
    for problem in problems:
        print(f"  {'problem':<16} {problem}", file=ctx.out)
    return 1 if failed else 0

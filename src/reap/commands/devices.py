"""`reap devices` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import STATE_HINTS, connected, load_configs
from reap.config.match import chipset_family, matches
from reap.config.resolve import merged_chipsets


def add_parser(sub) -> None:
    sub.add_parser("devices", help="list connected devices and the profiles that match them")


def run(ctx, args) -> int:
    builtin, user = load_configs(ctx)
    chipsets = merged_chipsets(builtin, user)
    ready, unusable = connected(ctx)
    for found in ready:
        f = found.facts
        family = chipset_family(f.soc_model, chipsets)
        builtins = [p["name"] for p in builtin.profiles if matches(p["match"], f, family)]
        yours = [p["name"] for p in user.get("profiles", []) if matches(p["match"], f, family)]
        print(f"{f.serial}  ({f.connection_id})", file=ctx.out)
        print(f"  model      {f.manufacturer} {f.model} (codename {f.codename})", file=ctx.out)
        print(f"  chipset    {f.soc_model or '(empty ro.soc.model)'} -> {family or 'no family'}", file=ctx.out)
        print(f"  android    SDK {f.sdk}, ABIs {', '.join(f.abis) or 'unknown'}", file=ctx.out)
        print(f"  profiles   built-in: {', '.join(builtins) or 'none'}; config.yaml: {', '.join(yours) or 'none'}", file=ctx.out)
    for entry in unusable:
        print(f"{entry.connection_id}  {entry.state}: {STATE_HINTS.get(entry.state, 'not usable')}", file=ctx.out)
    if not ready and not unusable:
        print("no devices connected", file=ctx.out)
    return 0

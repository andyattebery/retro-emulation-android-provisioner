"""`reap by-hand` (docs/topics/cli.md#commands): what is yours to do on each device, worked out as `reap plan` does."""

from __future__ import annotations

from reap.commands.common import add_device_options, add_library_option
from reap.commands.plan_apply import plans_for
from reap.pipeline import default_steps, render_by_hand


def add_parser(sub) -> None:
    parser = sub.add_parser("by-hand", help="list everything there is for you to do on the device; change nothing")
    add_device_options(parser, allow_all=True)
    add_library_option(parser)


def run(ctx, args) -> int:
    plans = plans_for(ctx, args, default_steps(ctx, args))
    print("\n\n".join(render_by_hand(plan) for plan in plans), file=ctx.out)
    return 1 if any(plan.failed for plan in plans) else 0

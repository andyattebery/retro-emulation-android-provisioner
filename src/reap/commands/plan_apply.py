"""`reap plan` and `reap apply` (docs/topics/cli.md#commands)."""

from __future__ import annotations

from reap.commands.common import add_device_options, add_library_option, load_configs, select
from reap.pipeline import apply_device, default_steps, plan_device, render_outcomes, render_plan


def add_plan_parser(sub) -> None:
    parser = sub.add_parser("plan", help="show what apply would do; change nothing")
    add_device_options(parser, allow_all=True)
    add_library_option(parser)


def add_apply_parser(sub) -> None:
    parser = sub.add_parser("apply", help="show the plan, ask, then carry it out")
    add_device_options(parser, allow_all=True)
    add_library_option(parser)
    parser.add_argument("--yes", action="store_true", help="don't ask before applying")
    parser.add_argument("--reinstall-cores", action="store_true", help="sideload every needed core again")
    parser.add_argument("--reimport", action="store_true", help="send the whole pack to Obtainium, whatever its app list holds")
    parser.add_argument(
        "--move-files", action="store_true",
        help="when a folder setting changes, move the files in the old folder into the new one, but nothing out of a ROM"
             " folder reap knows, or, with folders.roms: none, out of one that may hold your games",
    )


def plans_for(ctx, args, steps):
    """Each chosen device's plan."""
    builtin, user = load_configs(ctx)
    chosen = select(ctx, builtin, user, args.device, args.all, offer_all=True)
    return [plan_device(ctx, c.device, c.facts, builtin, user, steps) for c in chosen]


def run_plan(ctx, args) -> int:
    plans = plans_for(ctx, args, default_steps(ctx, args))
    for plan in plans:
        print(render_plan(plan), file=ctx.out)
    if any(p.failed for p in plans):
        return 1
    return 2 if any(p.changes for p in plans) else 0


def run_apply(ctx, args) -> int:
    """Exit codes as in docs/topics/cli.md#exit-codes: 1 for any failure, planned or applied; else 2 when
    you answer no, or an outcome waits on you; else 0."""
    steps = default_steps(ctx, args)
    plans = plans_for(ctx, args, steps)
    for plan in plans:
        print(render_plan(plan), file=ctx.out)
    to_apply = [p for p in plans if p.changes]
    failed = any(p.failed for p in plans)
    if not to_apply:
        return 1 if failed else 0
    if not args.yes and not ctx.ask("Apply these changes?"):
        print("nothing changed", file=ctx.out)
        return 1 if failed else 2

    def show(outcomes) -> None:
        """Each step's outcomes at once, past any buffer: the next step may take hours."""
        if outcomes:
            print(render_outcomes(outcomes), file=ctx.out, flush=True)

    waiting = False
    for index, plan in enumerate(to_apply):
        print(f"{plan.facts.serial}:", file=ctx.out, flush=True)
        outcomes = apply_device(plan, steps, show)
        if any(o.pending for o in outcomes):
            print("  `reap by-hand` lists what is yours to do, at any time", file=ctx.out)
            waiting = True
        failed = failed or any(not o.ok for o in outcomes)
        if any(o.stopped for o in outcomes):
            if missed := [each.facts.serial for each in to_apply[index + 1 :]]:
                print(f"stopped, so nothing was done on {', '.join(missed)}", file=ctx.out)
                failed = True
            break
    if failed:
        return 1
    return 2 if waiting else 0

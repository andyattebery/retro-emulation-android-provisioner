"""Runs the steps for each device, in one declared order (docs/architecture.md#steps)."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from reap.config.card import card_notes, put_on_card
from reap.config.resolve import resolve
from reap.cores.step import CoresStep
from reap.device.facts import DeviceFacts, installed_packages
from reap.errors import ReapError
from reap.install.step import AppsStep, GrantsStep
from reap.library.step import LibraryArtworkStep, LibraryFilesStep, LibraryGamesStep
from reap.obtainium.step import ObtainiumImportStep
from reap.pack.fetch import fetch_pack
from reap.run import Asked, DeviceRun, Outcome, Step, StepPlan
from reap.settings.artwork import artwork_folder, artwork_missed
from reap.settings.step import SettingsStep
from reap.state import DeviceState


@dataclass
class DevicePlan:
    """One device's plan. With `error` set, planning stopped there: the device is reported and never applied.
    `run` is None when it stopped before the steps, for example on the pack or the installed packages."""

    facts: DeviceFacts
    run: DeviceRun | None
    steps: dict[str, StepPlan]
    error: str | None = None

    @property
    def changes(self) -> bool:
        return self.error is None and any(s.changes for s in self.steps.values())

    @property
    def failed(self) -> bool:
        return self.error is not None or any(s.failed or s.problems for s in self.steps.values())


    @property
    def asked(self) -> list[Asked]:
        """Everything there is for you to do on the device, in the steps' order."""
        return [asked for step in self.steps.values() for asked in step.asked]


def default_steps(ctx, args) -> list[Step]:
    """The pipeline, in docs/topics/install.md#order-of-an-apply order. The order lives here and nowhere else."""
    library = not getattr(args, "no_library", False)
    settings = SettingsStep(move_files=getattr(args, "move_files", False))
    return [
        AppsStep(ctx.http),
        GrantsStep(),
        CoresStep(ctx.http, reinstall=getattr(args, "reinstall_cores", False)),
        *([LibraryFilesStep()] if library else []),
        settings,
        *([LibraryArtworkStep(
            artwork=lambda run, earlier: artwork_folder(run, earlier["settings"]),
            point=lambda run, earlier: settings.point_artwork(run, earlier["settings"]),
        )] if library else []),
        ObtainiumImportStep(reimport=getattr(args, "reimport", False)),
        *([LibraryGamesStep(missed=lambda run, earlier: artwork_missed(run, earlier["settings"]))] if library else []),
    ]


def _load_state(path: Path) -> DeviceState:
    """A state file reap can't read stops this device, naming the file (docs/topics/install.md#state-and-cache)."""
    try:
        return DeviceState.load(path)
    except (OSError, ValueError) as exc:
        raise ReapError(f"{path}: reap's record of this device can't be read ({getattr(exc, 'strerror', None) or exc})") from exc


def plan_device(ctx, device, facts: DeviceFacts, builtin, user, steps: list[Step]) -> DevicePlan:
    """A ReapError, before the steps or in one, stops planning this device only (install.md#order-of-an-apply)."""
    try:
        resolved = put_on_card(resolve(builtin, user, facts), device)
        values = resolved.values
        pack = fetch_pack(ctx.http, ctx.workspace.cache / "packs", values["pack"]["version"])
        state = _load_state(ctx.workspace.device_dir(facts.serial) / "state.json")
        run = DeviceRun(ctx, device, facts, resolved, pack, installed_packages(device), state)
    except ReapError as exc:
        return DevicePlan(facts, None, {}, error=str(exc))
    plans: dict[str, StepPlan] = {}
    for step in steps:
        try:
            plans[step.name] = step.plan(run, dict(plans))
        except ReapError as exc:
            return DevicePlan(facts, run, plans, error=f"{step.name}: {exc}")
    return DevicePlan(facts, run, plans)


def apply_device(
    plan: DevicePlan, steps: list[Step], show: Callable[[list[Outcome]], None] = lambda outcomes: None
) -> list[Outcome]:
    """Each step in order, with `show` given its outcomes as it ends. A ReapError stops this device, and so does your Ctrl-C in a
    step that catches it; what was already done is still returned."""
    run = plan.run
    try:
        # Another run may have written the record since the plan: hours ago, when the device before this one had a library to copy.
        run.state = _load_state(run.state.path)
    except ReapError as exc:
        outcomes = [Outcome(False, str(exc))]
        show(outcomes)
        return outcomes
    run.state.record_pack(run.pack.tag)
    run.state.save()
    outcomes: list[Outcome] = []
    active = [step for step in steps if not plan.steps[step.name].idle]
    for index, step in enumerate(active):
        earlier = {s.name: plan.steps[s.name] for s in steps[: steps.index(step)]}  # an idle step's plan is there to read
        rest = ", ".join(s.name for s in active[index + 1 :])
        try:
            # Earlier steps changed the device, and before the first one another run may have: each step sees what is installed now.
            run.installed = installed_packages(run.device)
            done = step.apply(run, plan.steps[step.name], earlier)
            over = any(outcome.stopped for outcome in done)
            if over and rest:
                done = [*done, Outcome(False, f"{step.name}: stopped, so {rest} did not run")]
        except ReapError as exc:
            done, over = [Outcome(False, f"{step.name}: {exc}" + (f"; stopped, so {rest} did not run" if rest else ""))], True
        finally:
            run.state.save()
        outcomes += done
        show(done)
        if over:
            break
    return outcomes


def render_plan(plan: DevicePlan) -> str:
    facts = plan.facts
    header = f"{facts.serial} ({facts.manufacturer} {facts.model})"
    lines = [header + (f": pack {plan.run.pack.tag}" if plan.run else "")]
    for step_plan in plan.steps.values():
        lines += step_plan.lines
    if plan.run:
        lines += [f"  {'note':<16} {note}" for note in card_notes(plan.run.resolved)]
    for step_plan in plan.steps.values():
        lines += [f"  {'note':<16} {note}" for note in step_plan.notes]
        lines += [f"  {'problem':<16} {problem}" for problem in step_plan.problems]
    if plan.error:
        lines.append(f"  {'problem':<16} {plan.error}; planning stopped, so nothing is applied to this device")
    told = sum(asked.told for asked in plan.asked)
    if told:
        lines.append(f"  {'note':<16} {told} thing{'' if told == 1 else 's'} for you to do {'was' if told == 1 else 'were'} listed"
                     f" before, and reap can't see whether {'it is' if told == 1 else 'they are'} done: `reap by-hand` lists"
                     f" {'it' if told == 1 else 'them'}")
    if not plan.changes and not plan.failed:
        lines.append("  nothing else to do" if any(step.unchecked for step in plan.steps.values()) else "  nothing to do")
    return "\n".join(lines)


def render_outcomes(outcomes: list[Outcome]) -> str:
    return "\n".join(f"  {'ok  ' if o.ok else 'FAIL'}  {o.message}" for o in outcomes)


_POSITION = re.compile(r"\b(?:north|east|south|west)\b")


def render_by_hand(plan: DevicePlan) -> str:
    """What `reap by-hand` prints for one device (docs/topics/writing.md#what-is-yours-to-do): by app, what reap can see
    isn't done before what it can't check."""
    facts, asked = plan.facts, plan.asked
    count = f"{len(asked)} thing{'' if len(asked) == 1 else 's'}" if asked else "nothing"
    lines = [f"{facts.serial} ({facts.manufacturer} {facts.model}): {count} for you to do"]
    if plan.error:
        lines = [f"{facts.serial} ({facts.manufacturer} {facts.model}): {plan.error}; planning stopped, so this isn't everything"]
    elif plan.failed:
        lines.append("something failed in this device's plan, so an app may be missing here: `reap plan` says what")
    if any(step.changes and not step.waiting for step in plan.steps.values()):
        lines.append("`reap apply` still has changes of its own to make")
    if plan.run:
        lines += card_notes(plan.run.resolved)
    for app in dict.fromkeys(each.app for each in asked):
        lines += ["", app]
        theirs = sorted((each for each in asked if each.app == app), key=lambda each: each.unseen)
        lines += [f"  {'check' if each.unseen else 'to do':<6} {each.text}" for each in theirs]
    legend = []
    if any(not each.unseen for each in asked):
        legend.append("to do: reap can see it isn't done yet")
    if any(each.unseen for each in asked):
        legend.append("check: reap can't see whether it's done")
    if any(_POSITION.search(each.text) for each in asked):
        legend.append("north, east, south and west are the four face buttons, by where they sit")
    return "\n".join(lines + ([""] + legend if legend else []))

"""The options in effect for a core and for each system on it (docs/topics/settings.md#a-setting-that-reaches-a-cores-option): the
ones the config names, and the one each of reap's settings sets that the core's mapping has a line for, whichever is the more
specific. Which app runs cores comes from its stored scan's places: nothing here names an app or a core."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from reap.appdata import Apps, CoreMapping, Facts, MappedOption, Screen, Setting, StoredCore, scales, text
from reap.config.resolve import Resolved
from reap.config.settings import InEffect, effective, effective_options
from reap.settings.rules import core_fit, work_out
from reap.settings.scoped import _cores, _runs


@dataclass(frozen=True)
class Wanted:
    """An option's value in effect at one level: `where` it's from, whether it's `yours`, whether it is set for the system itself
    (`own`), and `why`, a rule's sentence for a value it worked out."""

    value: str
    where: str
    yours: bool
    own: bool = False
    why: str | None = None

    @property
    def typed(self) -> bool:
        """Whether you typed the value, for this level or a less specific one: what a rule works out nobody did, and no built-in one."""
        return self.yours and self.why is None


def reached(apps: Apps, values: dict[str, Any], app: str, facts: Facts) -> frozenset[str]:
    """The settings that reach a core of an enabled system the app runs, as one of the core's options."""
    if not any(place.keys_from == "cores" for place in facts.places.values()):  # it runs none; `core` is left from another emulator
        return frozenset()
    mappings = [apps.core_mapping(core) for core in _cores(_runs(values, app))]
    return frozenset(name for mapping in mappings if mapping is not None for name in mapping.settings)


def wanted_options(
    apps: Apps, resolved: Resolved, settings: dict[str, Setting], app: str, core: str, stored: StoredCore, system: str | None,
    screen: Screen | None,
) -> tuple[dict[str, Wanted], list[str]]:
    """Each option in effect for a core, or for one `system` on it, and what there is to say of the settings that reach it. Of an option
    and the setting that sets it, any of yours beats a built-in one, and then the more specific level: at one level the option. A
    setting that comes to nothing, a scale the core hasn't got or one no rule can work out, leaves the option as the config names it."""
    options = effective_options(resolved, stored.options, core, system)
    got = {name: _named(each) for name, each in options.items()}
    notes: list[str] = []
    mapping = apps.core_mapping(core)
    if mapping is None:
        return got, notes
    effects = effective(resolved, settings, app=app, core=core, system=system)
    for name, line in mapping.settings.items():
        if name not in effects:
            continue
        setting, option = effects[name], options.get(line.option)
        if option is not None and _before(option, setting):
            if setting.yours and option.yours:
                notes.append(f"{name}: {option.where} sets {line.option} instead")
            continue
        value = _mapped(settings, name, line, effects, stored, screen)
        if value is not None:
            got[line.option] = value
        elif setting.yours and settings[name].rule_for(setting.value) is None:
            notes.append(f"{name}: it has no {text(setting.value)}")
    return got, notes


def _named(option: InEffect) -> Wanted:
    return Wanted(option.value, option.where, option.yours, own=_of_a_system(option))


def _of_a_system(each: InEffect) -> bool:
    return each.where.startswith("systems.")


def _before(option: InEffect, setting: InEffect) -> bool:
    """Whether an option the config names goes before the setting that sets it too."""
    if option.yours != setting.yours:
        return option.yours
    return _of_a_system(option) or not _of_a_system(setting)


def _mapped(
    settings: dict[str, Setting], name: str, line: MappedOption, effects: dict[str, InEffect], stored: StoredCore, screen: Screen | None,
) -> Wanted | None:
    """The option's choice for a setting's value in effect, a derived one worked out for the core first; None where there is none."""
    setting, went_by, why = effects[name], [effects[name]], None
    value = setting.value
    if (rule := settings[name].rule_for(value)) is not None:
        fit = core_fit(screen, stored, line.option, scales(line, settings[name]))
        derived = work_out(rule, fit, {each: effect.value for each, effect in effects.items()})
        if derived.value is None:
            return None
        value, why = derived.value, derived.why or "worked out"
        went_by += [effects[each] for each in effects if settings[each].input == rule]
    choice = dict(line.values).get(text(value))
    if choice is None:
        return None
    return Wanted(choice, setting.where, setting.yours, own=any(_of_a_system(each) for each in went_by), why=why)


def mapped_scales(mapping: CoreMapping | None, settings: dict[str, Setting]) -> dict[str, dict[str, int]]:
    """The scale each choice is, for each option of a core that multiplies its frame."""
    lines = mapping.settings.items() if mapping is not None else ()
    return {line.option: by for name, line in lines if (by := scales(line, settings[name]))}

"""A core's mapping, reap/data/cores/<core>.yaml (docs/topics/scanning.md#a-cores-mapping): which of the core's own options one
of reap's settings sets, and which of the option's choices each of the setting's values is. People edit it. load_core_mapping
checks its shape, and core_mapping_problems what it names, against the core's options and the settings list."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from reap.appdata.common import _record, text
from reap.appdata.cores import CoreFrame, CoreOption
from reap.appdata.mapping import _hint, _read_mapping, _values
from reap.appdata.settings import Setting
from reap.errors import ConfigError

SCALES = "resolution_fit"  # the rule of a setting whose value multiplies the frame


@dataclass(frozen=True)
class MappedOption:
    """How one setting reaches the core: `option`, `values`, the option's choice for each of the setting's values the core has, as
    text, and `others`, its choices that are none of them."""

    option: str
    values: tuple[tuple[str, str], ...]
    others: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.option, str) or not self.option:
            raise ValueError(f"option is one of the core's options, as text, not {self.option!r}")
        object.__setattr__(self, "values", _values(self.values))
        if not isinstance(self.others, (list, tuple)) or not all(isinstance(each, (str, int, float)) for each in self.others):
            raise ValueError(f"others is a list of the option's choices, not {self.others!r}")
        object.__setattr__(self, "others", tuple(text(each) for each in self.others))


@dataclass(frozen=True)
class CoreMapping:
    """A core's mapping: `settings`, a MappedOption by the name of each setting that reaches the core."""

    core: str
    settings: dict[str, MappedOption] = field(default_factory=dict)


def scales(line: MappedOption, setting: Setting) -> dict[str, int]:
    """The scale each of the option's choices is, by the choice; empty for a setting whose value multiplies no frame."""
    if SCALES not in dict(setting.derived).values():
        return {}
    return {choice: int(scale) for scale, choice in line.values if scale.isdecimal()}


def load_core_mapping(cores_dir: Path, core: str) -> CoreMapping | None:
    """The core's mapping, or None when it has none. Only its shape is checked here."""
    path = Path(cores_dir) / f"{core}.yaml"
    if not path.exists():
        return None
    _text, data = _read_mapping(path)
    try:
        _record(data, "", ("settings",))
        if not isinstance(data["settings"], dict) or not data["settings"]:
            raise ValueError("settings must map each setting to the option it reaches")
        lines = {}
        for name, line in data["settings"].items():
            here = f"settings.{name}"
            _record(line, here, ("option", "values"), ("others",))
            try:
                lines[name] = MappedOption(line["option"], line["values"], line.get("others", ()))
            except ValueError as exc:
                raise ValueError(f"{here}: {exc}") from exc
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    return CoreMapping(core, lines)


def core_mapping_problems(
    mapping: CoreMapping, options: Mapping[str, CoreOption] | None, native: Mapping[str, CoreFrame], settings: Mapping[str, Setting],
) -> list[str]:
    """What is wrong with what a mapping names: against the core's `options`, None where they aren't read, the frames it draws
    (`native`) and the settings list."""
    problems = []
    taken = Counter(line.option for line in mapping.settings.values())
    for name, line in mapping.settings.items():
        here = f"settings.{name}"
        setting = settings.get(name)
        if setting is None:
            problems.append(f"{here}: not a setting{_hint(name, settings)}")
            continue
        allowed = _plain_values(setting)
        if allowed is None:
            problems.append(f"{here}: can't reach a core's option: it isn't an enum, a bool or a whole number, or it is the device's own, a"
                            f" number a rule reads, or worked out by another rule than {SCALES}")
            continue
        if unknown := sorted({value for value, _choice in line.values} - set(allowed)):
            problems.append(f"{here}: values: unknown {', '.join(unknown)}")
        if taken[line.option] > 1:
            problems.append(f"{here}: another setting reaches {line.option} too")
        option = (options or {}).get(line.option)
        if option is None:
            problems.append(f"{here}: the core has no option {line.option}{_hint(line.option, options or ())}")
            continue
        problems += [f"{here}: {line.option} {problem}" for problem in _choice_problems(line, option)]
        problems += [f"{here}: {problem}" for problem in _frame_problems(line, option, scales(line, setting), native)]
    return problems


def _plain_values(setting: Setting) -> tuple[str, ...] | None:
    """Every plain value a setting takes, as text; None for one whose values are no closed list, that reaches nothing, or that
    a rule works out from more than a core's own size."""
    if setting.device_wide or setting.input is not None or {rule for _word, rule in setting.derived} - {SCALES}:
        return None
    if setting.type == "number" and setting.whole:
        return tuple(text(number) for number in range(setting.min, setting.max + 1))
    return {"enum": setting.values, "bool": ("true", "false")}.get(setting.type)


def _choice_problems(line: MappedOption, option: CoreOption) -> list[str]:
    """What is wrong with where the option's choices are placed: each is in `values` or `others`, once, and its default in `values`."""
    named = Counter([choice for _value, choice in line.values] + list(line.others))
    choices = [name for name, _label in option.values]
    problems = []
    if gone := [choice for choice in named if choice not in choices]:
        problems.append(f"has no choice {', '.join(gone)}")
    if twice := [choice for choice, count in named.items() if count > 1]:
        problems.append(f"has {', '.join(twice)} named twice")
    if left := [choice for choice in choices if choice not in named]:
        problems.append(f"has {', '.join(left)} too: say which of the setting's values each is, or put it in others")
    if option.default not in {choice for _value, choice in line.values}:
        problems.append(f"starts at {option.default}, which has to be one of values")
    return problems


def _frame_problems(line: MappedOption, option: CoreOption, scale: dict[str, int], native: Mapping[str, CoreFrame]) -> list[str]:
    """For the setting that multiplies the frame: each size the core has goes by the option, and is whole at 1x."""
    if option.default not in scale:
        return []
    problems = []
    for system, frame in sorted(native.items()):
        if frame.native is None:
            continue
        if line.option not in frame.at:
            problems.append(f"the size of {system} doesn't say it was read at {line.option}")
        elif any(number % scale[option.default] for number in frame.native.size):
            problems.append(f"the size of {system} is no whole number of pixels at 1x")
    return problems

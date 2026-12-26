"""The cores' own options in a merged config (docs/topics/settings.md#a-cores-options): which core has one, which of a
system's are unused, each value as its core's own word, and the text of `reap config options`."""

from __future__ import annotations

from typing import Any, Iterator

from reap.appdata import Apps, CoreOption


def options_of(core: str | None, apps: Apps) -> dict[str, CoreOption]:
    """A core's stored options; empty for no core, and for one reap knows no options of."""
    stored = apps.core(core) if core else None
    return (stored.options if stored is not None else None) or {}


def owner(name: str, apps: Apps) -> str | None:
    """The core of reap's that has an option of this name, or None."""
    return next((core for core in apps.cores() if name in options_of(core, apps)), None)


def running_core(spec: dict[str, Any]) -> str | None:
    """The core a system of the merged config runs on; None for one that isn't on RetroArch, whose `core` is ignored."""
    return spec.get("core") if spec.get("emulator") == "retroarch" else None


def _named(values: dict[str, Any], kind: str) -> Iterator[tuple[str, dict[str, Any], str, Any]]:
    """Each option under `kind` (cores or systems) of the merged config: the core or system, its entry, the name, the value."""
    for key, spec in (values.get(kind) or {}).items():
        for name, value in (spec.get("options") or {}).items():
            yield key, spec, name, value


def names_any(values: dict[str, Any]) -> bool:
    """Whether the merged config names a core option at all."""
    return any(True for kind in ("cores", "systems") for _each in _named(values, kind))


def unused_options(values: dict[str, Any], apps: Apps) -> dict[tuple[str, ...], str]:
    """The path of each system's option that does nothing, and why: another core than the system's has it, or the system
    isn't on RetroArch. The config is a checked one, so some core has each."""
    unused = {}
    for system, spec, name, _value in _named(values, "systems"):
        core = running_core(spec)
        if name not in options_of(core, apps):
            runs = f"runs on {core}" if core else f"runs in {spec.get('emulator')}, not RetroArch"
            unused[("systems", system, "options", name)] = f"it is an option of {owner(name, apps)}, and the system {runs}"
    return unused


def settle(values: dict[str, Any], apps: Apps) -> None:
    """Each option in use in a checked config, put in its core's own word for the value. An unused one stays as YAML read it."""
    for kind in ("cores", "systems"):
        for key, spec, name, value in list(_named(values, kind)):
            option = options_of(key if kind == "cores" else running_core(spec), apps).get(name)
            if option is not None:
                spec["options"][name] = option.choice(value)


def _choices(option: CoreOption) -> str:
    listed = [
        option.typed(name) + (f" ({label})" if label is not None and label.casefold() != name.casefold() else "")
        for name, label in option.values
    ]
    if option.open:
        listed.append("any text: the core makes its list when it runs")
    return ", ".join(listed)


def listing(core: str, options: dict[str, CoreOption]) -> str:
    """The text of `reap config options <core>`: each option's name, the menu's name for it, its choices as you'd type them,
    each with the menu's word where that is another, and its default, where the source gives one."""
    count = f"{len(options)} option{'' if len(options) == 1 else 's'}"
    lines = [f"{core}: {count}, set under cores.{core}.options, or systems.<system>.options for one system that runs on it"]
    for name, option in sorted(options.items()):
        default = "made when the core runs, as its choices are" if option.default is None else option.typed(option.default)
        lines += ["", name, f"  menu     {option.label}", f"  choices  {_choices(option)}", f"  default  {default}"]
    return "\n".join(lines)

"""A shader preset file on a device, by what RetroArch would load from it (docs/topics/writing.md#retroarchs-shader-
presets): `Loaded`, from a look's presets with its numbers laid over (`loaded_look`) or from a file's text
(`loaded_text`), the text reap writes for a look (`look_text`), and what differs between two (`differences`). Two
files are the same preset when what they load is equal, however each is written: a `#reference` line or the passes
listed, a path absolute or relative, a number as `1` or `1.000000`. A look of one pack preset is that preset
(`loaded_pack`, `preset_text`); a look of several is their passes as one chain, and `chain_problems` says what
RetroArch would refuse or drop of one.

Read from RetroArch's source at v1.22.2: `gfx/video_shader_parse.c` (`video_shader_parse_pass`,
`video_shader_parse_textures`, `video_shader_load_preset_into_shader`, `video_shader_write_referenced_preset`,
`video_shader_write_root_preset`, `video_shader_combine_shaders`), `gfx/drivers_shader/shader_vulkan.cpp`
(`vulkan_filter_chain_create_from_preset`, `vulkan_filter_chain::init_alias`) and
`libretro-common/file/config_file.c` (`config_file_parse_line`, `config_get_bool`, `config_get_int`,
`config_set_float`)."""

from __future__ import annotations

import math
import posixpath
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from reap.appdata.shaders import (
    PASS_LINES, PRESET_EXT, TEXTURE_LINES, ResolvedPreset, ShaderFacts, ShaderParameter, ShaderPass, ShaderTexture,
    UnusablePreset, float32, number, resolve_preset,
)

MAX_PASSES = MAX_TEXTURES = 64  # GFX_MAX_SHADERS, GFX_MAX_TEXTURES: RetroArch reads no more
MAX_PARAMETERS = 1024  # GFX_MAX_PARAMETERS: a chain that declares more doesn't load
_SPACE = " \t\n\v\f\r"
_WRAPS = ("clamp_to_border", "clamp_to_edge", "repeat", "mirrored_repeat")  # the first is what any other word falls back to
_SCALES = ("source", "viewport", "absolute")
_WHOLE = re.compile(rf"[{_SPACE}]*([-+]?)(0[xX][0-9a-fA-F]+|0[0-7]*|[1-9][0-9]*)")


def _printable(text: str, start: int) -> int:
    """Where the run of printable ASCII characters starting at `start` ends: C's isgraph."""
    end = start
    while end < len(text) and "!" <= text[end] <= "~":
        end += 1
    return end


def _value(text: str) -> str:
    """A line's value (config_file_extract_value): what is between a quote and the next, or the end of the line where
    there is no next; without a quote, the first run of printable characters."""
    text = text.lstrip(_SPACE)
    if text.startswith('"'):
        end = text.find('"', 1)
        return text[1:] if end < 0 else text[1:end]
    return text[: _printable(text, 0)]


def parse_lines(text: str) -> tuple[list[str], dict[str, str]]:
    """A preset's or a values file's lines as RetroArch reads them (config_file_parse_line): the files its `#reference`
    lines name, in order, and each key's value. A line that starts with `#` is otherwise a comment; a `#` later in a
    line ends it, unless it is inside the line's first quotes; a line with no `=` after its key is ignored; of two
    lines with one key, the first stands. An `#include` line, which appends another file, is a ValueError: no file of
    the pack has one, and nothing here follows it."""
    references: list[str] = []
    entries: dict[str, str] = {}
    for line in text.split("\n"):
        comment = line.find("#")
        if comment == 0:
            if line.startswith("#reference "):
                if line[len("#reference "):]:  # RetroArch passes over one that names nothing at all
                    references.append(_value(line[len("#reference "):]))
            elif line.startswith("#include "):
                raise ValueError("it has an #include line, which the reader doesn't follow")
            continue
        if comment > 0:
            opening = line.find('"')
            closing = line.find('"', opening + 1) if 0 <= opening < comment else -1
            if closing < comment:
                line = line[:comment]
        line = line.lstrip(_SPACE)
        end = _printable(line, 0)
        rest = line[end:].lstrip(_SPACE)
        if rest.startswith("="):
            entries.setdefault(line[:end], _value(rest[1:]))
    return references, entries


class Unfollowed(ValueError):
    """A preset file reap can't say what RetroArch would load from. Its text is why."""


@dataclass(frozen=True)
class LoadedPass:
    """One pass as RetroArch holds it once the preset is parsed: its shader file, a path under the pack, and each of
    its lines read, a missing one as RetroArch's default. `filter` is None where the preset leaves it to the driver;
    `scale` is None where no scale type is given, else each axis's type and its number."""

    shader: str
    filter: bool | None = None
    wrap: str = _WRAPS[0]
    frame_count_mod: int = 0
    srgb_buffer: bool = False
    float_buffer: bool = False
    mipmap: bool = False
    alias: str = ""
    scale: tuple[tuple[str, int | float], tuple[str, int | float]] | None = None


@dataclass(frozen=True)
class LoadedTexture:
    """A texture as RetroArch holds it: its file, a path under the pack, and its three lines read."""

    path: str
    filter: bool | None = None
    mipmap: bool = False
    wrap: str = _WRAPS[0]


@dataclass(frozen=True)
class Loaded:
    """What RetroArch would load from a preset: its passes, its textures by id, and the value of every parameter the
    passes declare, each a 32-bit float. `preset` is the pack preset a `#reference` file names, for a message; two
    Loaded are equal without it."""

    passes: tuple[LoadedPass, ...]
    textures: dict[str, LoadedTexture]
    values: dict[str, float]
    preset: str | None = field(default=None, compare=False)


def _bool(text: str | None) -> bool | None:
    """config_get_bool: `true` or `1`, `false` or `0`; anything else, or no line, leaves the value as it was."""
    if text in ("true", "1"):
        return True
    if text in ("false", "0"):
        return False
    return None


def _whole(text: str | None) -> int:
    """strtol(text, NULL, 0): the whole number the text starts with, in decimal, octal or hex; 0 with none."""
    found = _WHOLE.match(text or "")
    if found is None:
        return 0
    sign, digits = found.groups()
    value = int(digits, 16) if digits[:2] in ("0x", "0X") else int(digits, 8) if len(digits) > 1 and digits[0] == "0" else int(digits)
    return -value if sign == "-" else value


def _wrap(text: str | None) -> str:
    return text if text in _WRAPS else _WRAPS[0]


def _scale(lines: Mapping[str, str]) -> tuple[tuple[str, int | float], tuple[str, int | float]] | None:
    """A pass's scale as video_shader_parse_pass reads it: `scale_type` stands for both axes; with no type at all the
    pass has no scale; a type that isn't given is `source`; an absolute axis takes a whole number, any other a float, 1
    by default, from `scale` before `scale_x` or `scale_y`."""
    both = lines.get("scale_type", "")
    types = (both, both) if both else (lines.get("scale_type_x", ""), lines.get("scale_type_y", ""))
    if not any(types):
        return None
    axes = []
    for kind, own in zip(types, ("scale_x", "scale_y")):
        kind = kind or "source"
        if kind not in _SCALES:
            raise Unfollowed(f"a pass has the scale type {kind}, which RetroArch refuses")
        given = lines.get("scale", lines.get(own))
        if kind == "absolute":
            axes.append((kind, _whole(given)))
        else:
            axes.append((kind, number(given) if given is not None else 1.0))
    return axes[0], axes[1]


def _pass(shader: str, lines: Mapping[str, str]) -> LoadedPass:
    return LoadedPass(
        shader,
        filter=_bool(lines.get("filter_linear")),
        wrap=_wrap(lines.get("wrap_mode")),
        frame_count_mod=_whole(lines.get("frame_count_mod")) if lines.get("frame_count_mod") else 0,
        srgb_buffer=bool(_bool(lines.get("srgb_framebuffer"))),
        float_buffer=bool(_bool(lines.get("float_framebuffer"))),
        mipmap=bool(_bool(lines.get("mipmap_input"))),
        alias=lines.get("alias", ""),
        scale=_scale(lines),
    )


def _texture(path: str, lines: Mapping[str, str]) -> LoadedTexture:
    return LoadedTexture(path, _bool(lines.get("linear")), bool(_bool(lines.get("mipmap"))), _wrap(lines.get("wrap_mode")))


def number_line(value: float) -> str:
    """A number as RetroArch writes it into a preset (config_set_float): `%f`, six places."""
    return f"{float32(value):f}"


def _held(value: float) -> float:
    """A look's number as it is once written and read back: what six places keep of it."""
    return number(number_line(value))


def number_text(value: float) -> str:
    """A number as a message shows it: the shortest decimal, and a whole one without its point."""
    value = float32(value)
    if not math.isfinite(value):  # a file on a device can hold `nan` or a number too large for a float
        return repr(value)
    return str(int(value)) if value == int(value) and abs(value) < 1e15 else repr(value)


def _from_pack(resolved: ResolvedPreset, preset: str | None) -> Loaded:
    return Loaded(
        tuple(_pass(each.shader, each.lines) for each in resolved.passes),
        {name: _texture(each.path, each.lines) for name, each in resolved.textures.items()},
        dict(resolved.values),
        preset,
    )


def loaded_pack(facts: ShaderFacts, preset: str, parameters: Mapping[str, float] | None = None) -> Loaded:
    """What a look loads: the pack preset alone (`resolve_preset`), with the look's `parameters` laid over, each as the
    file reap writes would give it back. An id the preset's passes don't declare is passed over, as RetroArch passes it
    over. A KeyError for a preset the facts don't hold, UnusablePreset for one reap can't use."""
    loaded = _from_pack(resolve_preset(facts, preset), preset)
    for name, value in (parameters or {}).items():
        if name in loaded.values:
            loaded.values[name] = _held(value)
    return loaded


def preset_text(facts: ShaderFacts, root: str, preset: str, parameters: Mapping[str, float] | None = None) -> str:
    """The file reap writes for a look of one pack preset, the form RetroArch itself saves: a `#reference` to the
    preset, by its absolute path under `root`, the pack's folder on the device; then a line for each of the look's
    `parameters` whose value isn't what the preset gives alone, sorted by id."""
    own = resolve_preset(facts, preset).values
    lines = [f'#reference "{root}/{preset}{PRESET_EXT}"']
    lines += [
        f'{name} = "{number_line(value)}"' for name, value in sorted((parameters or {}).items())
        if name in own and _held(value) != own[name]
    ]
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class _Chain:
    """Several presets as the one chain RetroArch's Append makes of them (video_shader_combine_shaders): the passes of
    each in turn; the first texture of each id; each parameter's `defaults`, its first declaration's; and its `values`,
    the last preset's that declares the id, which is that preset's own line or else its shader's default."""

    passes: tuple[ShaderPass, ...]
    textures: dict[str, ShaderTexture]
    defaults: dict[str, float]
    values: dict[str, float]


def _chain(facts: ShaderFacts, presets: Sequence[str]) -> _Chain:
    passes: list[ShaderPass] = []
    textures: dict[str, ShaderTexture] = {}
    defaults: dict[str, float] = {}
    values: dict[str, float] = {}
    for preset in presets:
        resolved = resolve_preset(facts, preset)
        passes += resolved.passes
        for name, texture in resolved.textures.items():
            textures.setdefault(name, texture)
        for name, parameter in resolved.parameters.items():
            defaults.setdefault(name, parameter.default)
        values.update(resolved.values)
    return _Chain(tuple(passes), textures, defaults, values)


def _settled(chain: _Chain, parameters: Mapping[str, float]) -> dict[str, float]:
    """Each parameter's value as the file reap writes for the chain gives it back: the look's own number, else the
    chain's; the shader's default where it is that, which needs no line; else what six places keep of it."""
    values = {}
    for name, default in chain.defaults.items():
        value = parameters[name] if name in parameters else chain.values[name]
        values[name] = default if float32(value) == default else _held(value)
    return values


def loaded_look(facts: ShaderFacts, presets: Sequence[str], parameters: Mapping[str, float] | None = None) -> Loaded:
    """What a look loads. Of one preset: that preset (`loaded_pack`). Of several: their passes as one chain, each
    pass and each texture as its own preset states it, each parameter at the last preset's value that declares it,
    and the look's `parameters` over those. A KeyError for a preset the facts don't hold, UnusablePreset for one reap
    can't use."""
    if len(presets) == 1:
        return loaded_pack(facts, presets[0], parameters)
    chain = _chain(facts, presets)
    return Loaded(
        tuple(_pass(each.shader, each.lines) for each in chain.passes),
        {name: _texture(each.path, each.lines) for name, each in chain.textures.items()},
        _settled(chain, parameters or {}),
    )


def look_text(facts: ShaderFacts, root: str, presets: Sequence[str], parameters: Mapping[str, float] | None = None) -> str:
    """The file reap writes for a look. Of one preset: the `#reference` form (`preset_text`). Of several: a preset
    that lists every pass, numbered through, each with the lines its own preset gave it and its file's absolute path
    under `root`; the textures, each with its lines; and a line for each parameter whose value isn't its shader's
    default, sorted by id. It differs from what RetroArch's Append would save in two things: a texture keeps its
    filter, wrap and mipmap lines, and there is no `feedback_pass`, which no Vulkan code reads."""
    if len(presets) == 1:
        return preset_text(facts, root, presets[0], parameters)
    chain = _chain(facts, presets)
    lines = [f'shaders = "{len(chain.passes)}"']
    for index, each in enumerate(chain.passes):
        lines.append(f'shader{index} = "{root}/{each.shader}"')
        lines += [f'{name}{index} = "{each.lines[name]}"' for name in PASS_LINES if name in each.lines]
    if chain.textures:
        lines.append(f'textures = "{";".join(chain.textures)}"')
        for name, texture in chain.textures.items():
            lines.append(f'{name} = "{root}/{texture.path}"')
            lines += [f'{name}_{line} = "{texture.lines[line]}"' for line in TEXTURE_LINES if line in texture.lines]
    values = _settled(chain, parameters or {})
    lines += [f'{name} = "{number_line(values[name])}"' for name in sorted(values) if values[name] != chain.defaults[name]]
    return "\n".join(lines) + "\n"


_DECLARED = ("text", "default", "min", "max", "step")


def chain_problems(facts: ShaderFacts, presets: Sequence[str]) -> list[str]:
    """What RetroArch's Vulkan driver would refuse, or silently drop, of `presets` loaded as one chain, each a
    sentence; none for a look it loads whole. Walked as the driver walks it (vulkan_filter_chain_create_from_preset,
    init_alias): passes and textures past the 64 it reads; two textures with one id that aren't the same file read the
    same way, of which Append keeps the first; a parameter declared when 1,024 are held already, or declared a second
    time with another text, default, lowest, highest or step; and a name two things go by, a pass's being its preset's
    `alias` or else its shader's `#pragma name`, with `Feedback` after it for its last frame, and a texture's its id.
    One thing is the file's and not the driver's: a texture's id that is a parameter's too, since a preset file gives
    both on one line and RetroArch reads the parameter from the path. One pack preset is a chain too. A KeyError or
    UnusablePreset as `resolve_preset` gives it."""
    problems: list[str] = []
    passes: list[ShaderPass] = []
    textures: dict[str, tuple[str, LoadedTexture]] = {}
    for preset in presets:
        resolved = resolve_preset(facts, preset)
        passes += resolved.passes
        for name, each in resolved.textures.items():
            texture = _texture(each.path, each.lines)
            first, kept = textures.setdefault(name, (preset, texture))
            if kept != texture:
                how = f"{kept.path} and {texture.path}" if kept.path != texture.path else f"{kept.path}, read two ways"
                problems.append(f"{first} and {preset} both have a texture `{name}` ({how}), and RetroArch keeps the first")
    if len(passes) > MAX_PASSES:
        problems.append(f"{len(passes)} passes in all, and RetroArch reads the first {MAX_PASSES}")
    if len(textures) > MAX_TEXTURES:
        problems.append(f"{len(textures)} textures in all, and RetroArch reads the first {MAX_TEXTURES}")

    held: dict[str, tuple[str, ShaderParameter]] = {}
    over, differing = False, set()
    for each in passes:
        for name, parameter in facts.declared(each.shader).items():
            if len(held) >= MAX_PARAMETERS and not over:  # tested before RetroArch looks whether it knows the id
                over = True
                problems.append(f"more than {MAX_PARAMETERS:,} parameters, and RetroArch loads no chain with that many")
            shader, first = held.setdefault(name, (each.shader, parameter))
            if first != parameter and name not in differing:
                differing.add(name)
                parts = [f"{part} {getattr(first, part)!r} and {getattr(parameter, part)!r}" for part in _DECLARED if getattr(first, part) != getattr(parameter, part)]
                problems.append(f"{shader} and {each.shader} declare `{name}` differently ({'; '.join(parts)}), and RetroArch loads no chain in which two passes do")

    names: dict[str, str] = {}

    def goes_by(key: str, owner: str) -> bool:
        other = names.setdefault(key, owner)
        if other is not owner:
            problems.append(f"{other} and {owner} both go by `{key}`, and RetroArch loads no chain in which two things share a name")
        return other is owner

    for index, each in enumerate(passes):
        name = each.lines.get("alias") or facts.shaders[each.shader].name
        if name:
            owner = f"pass {index} ({each.shader})"
            if goes_by(name, owner):  # two passes of one name are said once, not for their last frames too
                goes_by(f"{name}Feedback", owner)
    for name, (preset, _texture_read) in textures.items():
        goes_by(name, f"the texture `{name}`")
        if name in held:  # RetroArch reads the parameter from the texture's line: the number its path starts with, 0
            problems.append(f"`{name}` is a texture of {preset} and a parameter of {held[name][0]}, and a preset file has one line for the two")
    return problems


def _in_pack(at: str, written: str, root: str) -> str:
    """The path under the pack that `written` names in the file at the device path `at`: absolute, or taken from the
    file's folder, as RetroArch takes it. Unfollowed for one outside the pack's folder, `root`, or one RetroArch fills
    in from where it is installed (`:`) or from its home (`~`)."""
    written = written.replace("\\", "/")
    if written.startswith((":", "~")):
        raise Unfollowed(f"the path {written} starts with a folder RetroArch fills in")
    path = posixpath.normpath(written if written.startswith("/") else posixpath.join(posixpath.dirname(at), written))
    if not path.startswith(root.rstrip("/") + "/"):
        raise Unfollowed(f"it names {path}, which isn't in the app's shader pack")
    return path[len(root.rstrip("/")) + 1 :]


def _referencing(facts: ShaderFacts, references: list[str], entries: dict[str, str], at: str, root: str) -> Loaded:
    if len(references) > 1:
        raise Unfollowed("it has more than one #reference line")
    if "shaders" in entries:
        raise Unfollowed("it has a #reference line and lists passes too")
    path = _in_pack(at, references[0], root)
    name = path[: -len(PRESET_EXT)] if path.endswith(PRESET_EXT) else None
    if name is None or name not in facts.presets:
        raise Unfollowed(f"it references {path}, which the pack doesn't hold")
    try:
        loaded = _from_pack(resolve_preset(facts, name), name)
    except UnusablePreset as exc:
        raise Unfollowed(f"it references {name}, which reap can't use: {exc}") from None
    for key, text in entries.items():
        if key in loaded.values:
            loaded.values[key] = number(text)
        if key in loaded.textures:
            texture = loaded.textures[key]
            loaded.textures[key] = LoadedTexture(_in_pack(at, text, root), texture.filter, texture.mipmap, texture.wrap)
    return loaded


def _listing(facts: ShaderFacts, entries: dict[str, str], at: str, root: str) -> Loaded:
    count = _whole(entries.get("shaders"))
    if not 1 <= count <= MAX_PASSES:
        raise Unfollowed("it has neither a #reference line nor passes")
    passes = []
    for index in range(count):
        written = entries.get(f"shader{index}")
        if not written:
            raise Unfollowed(f"it lists {count} passes and has no shader{index} line")
        shader = _in_pack(at, written, root)
        if shader not in facts.shaders:
            raise Unfollowed(f"a pass names {shader}, which the pack doesn't hold")
        passes.append(_pass(shader, {name: entries[f"{name}{index}"] for name in PASS_LINES if f"{name}{index}" in entries}))
    textures = {}
    for name in [part for part in entries.get("textures", "").split(";") if part][:MAX_TEXTURES]:
        if not entries.get(name):
            raise Unfollowed(f"it names the texture {name} and has no path for it")
        lines = {line: entries[f"{name}_{line}"] for line in TEXTURE_LINES if f"{name}_{line}" in entries}
        textures[name] = _texture(_in_pack(at, entries[name], root), lines)
    values: dict[str, float] = {}
    for each in passes:  # the first declaration of an id stands, as in resolve_preset
        for name, parameter in facts.declared(each.shader).items():
            values.setdefault(name, parameter.default)
    for name in values:
        if name in entries:
            values[name] = number(entries[name])
    return Loaded(tuple(passes), textures, values)


def loaded_text(facts: ShaderFacts, text: str, at: str, root: str) -> Loaded:
    """What RetroArch would load from a preset file with this `text` at the device path `at`, the app's shader pack
    being in the folder `root` on the device. A file of one `#reference` to a pack preset loads that preset with the
    file's own lines laid over; a file that lists its passes loads them, each parameter at its shader's default unless
    the file has a line for it. Unfollowed, with why, for anything else: reap never guesses what such a file gives."""
    try:
        references, entries = parse_lines(text)
    except ValueError as exc:
        raise Unfollowed(str(exc)) from None
    if references:
        return _referencing(facts, references, entries, at, root)
    return _listing(facts, entries, at, root)


def differences(device: Loaded, wanted: Loaded) -> list[tuple[str, float, float]]:
    """Each parameter whose value isn't the same in the two, sorted by id, with the device's value and the wanted
    one. An id only one of them has isn't listed: two that load the same passes have the same ids."""
    return [
        (name, device.values[name], wanted.values[name])
        for name in sorted(device.values.keys() & wanted.values.keys()) if device.values[name] != wanted.values[name]
    ]

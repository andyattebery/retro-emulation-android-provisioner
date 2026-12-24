"""An app's shader facts, reap/data/shaders/<app>.json: every preset of the shader pack in its APK, the values files
presets reference, and the parameters each pass file declares, written and refused the way the stored scan is; and
resolve_preset, a preset as RetroArch loads it (docs/topics/scanning.md#the-shader-pack)."""

from __future__ import annotations

import json
import math
import re
import struct
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from reap.appdata.common import _json, _lines, _record, _text_field, _write_atomic
from reap.errors import ConfigError

# An app's shader facts, in data/shaders/<app>.json, read from its APK by reap-scan shaders.
SHADERS_FORMAT = 1
PRESET_EXT = ".slangp"
# The lines RetroArch reads for one pass, each written with the pass's number (gfx/video_shader_parse.c,
# video_shader_parse_pass), and for one texture, each written after its id and an underscore (video_shader_parse_textures).
PASS_LINES = (
    "filter_linear", "wrap_mode", "frame_count_mod", "srgb_framebuffer", "float_framebuffer", "mipmap_input", "alias",
    "scale_type", "scale_type_x", "scale_type_y", "scale", "scale_x", "scale_y",
)
TEXTURE_LINES = ("linear", "mipmap", "wrap_mode")
MAX_REFERENCE_DEPTH = 16  # SHADER_MAX_REFERENCE_DEPTH
WILDCARD = "$"

_HOW = "run `reap-scan shaders accept`"


def _texts(name: str, value: Any) -> None:
    if not isinstance(value, tuple) or any(not isinstance(item, str) or not item for item in value):
        raise ValueError(f"{name} is a list of paths, not {value!r}")


def _lines_of(name: str, value: Any, allowed: tuple[str, ...] | None) -> None:
    """`value` is a map of text to text, its keys among `allowed` when that is given. One plain loop: the loader runs it
    for each of some ten thousand passes."""
    if type(value) is not dict:
        raise ValueError(f"{name} is a map of text to text, not {value!r}")
    for key, text in value.items():
        if type(key) is not str or not key or type(text) is not str:
            raise ValueError(f"{name} is a map of text to text, not {value!r}")
        if allowed is not None and key not in allowed:
            raise ValueError(f"{name}: unknown line {key}; it holds {', '.join(allowed)}")


@dataclass(frozen=True)
class ShaderBuild:
    """The APK the facts were read from."""

    package: str
    version_code: int
    version_name: str
    sha256: str

    def __post_init__(self) -> None:
        _text_field("build.package", self.package)
        if not isinstance(self.version_code, int) or isinstance(self.version_code, bool) or self.version_code < 1:
            raise ValueError(f"build.version_code is a whole number above 0, not {self.version_code!r}")
        if not isinstance(self.version_name, str):
            raise ValueError(f"build.version_name is text, not {self.version_name!r}")
        if not isinstance(self.sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", self.sha256):
            raise ValueError(f"build.sha256 is 64 hex digits, not {self.sha256!r}")


@dataclass(frozen=True)
class ShaderParameter:
    """One `#pragma parameter` line as RetroArch holds it: its text, and its default, lowest, highest and step, each a
    32-bit float written as float32 gives it. RetroArch fails a chain in which two passes declare one id with any of the
    five different (gfx/drivers_shader/shader_vulkan.cpp), so all five are kept."""

    text: str
    default: float
    min: float
    max: float
    step: float

    def __post_init__(self) -> None:
        _text_field("text", self.text)
        for name, value in (("default", self.default), ("min", self.min), ("max", self.max), ("step", self.step)):
            if type(value) is not float or not math.isfinite(value):
                raise ValueError(f"{name} is a finite number with a decimal point, not {value!r}")


@dataclass(frozen=True)
class ShaderFile:
    """A file a pass names: `reads`, the files that hold its `#pragma parameter` lines, itself and its includes, in the
    order first read; and `name`, where it or an include has `#pragma name`."""

    reads: tuple[str, ...] = ()
    name: str | None = None

    def __post_init__(self) -> None:
        _texts("reads", self.reads)
        if self.name is not None:
            _text_field("name", self.name)


@dataclass(frozen=True)
class ShaderPass:
    """One pass of a preset: its shader file, a path under the root, and each line the preset gives the pass, as
    written, by its name without the pass's number."""

    shader: str
    lines: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text_field("shader", self.shader)
        _lines_of("a pass", self.lines, PASS_LINES)


@dataclass(frozen=True)
class ShaderTexture:
    """A texture a preset names: its file, a path under the root, and its lines as written."""

    path: str
    lines: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _text_field("path", self.path)
        _lines_of("a texture", self.lines, TEXTURE_LINES)


@dataclass(frozen=True)
class ShaderPreset:
    """A preset of the pack. It lists its `passes`, with its `textures` (in the order its `textures` line gives) and its
    `feedback_pass` line, or it holds `reference`, the files its `#reference` lines name, in the order written. `values`
    is every other line of the file: the parameter values it sets, a texture's path it replaces, and any line RetroArch
    never reads. `unusable` is why reap can't use it, worked out on the preset as resolved."""

    passes: tuple[ShaderPass, ...] = ()
    textures: dict[str, ShaderTexture] = field(default_factory=dict)
    feedback_pass: str | None = None
    reference: tuple[str, ...] = ()
    values: dict[str, str] = field(default_factory=dict)
    unusable: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.passes, tuple) or any(not isinstance(each, ShaderPass) for each in self.passes):
            raise ValueError(f"passes is a list of passes, not {self.passes!r}")
        _texts("reference", self.reference)
        if bool(self.passes) == bool(self.reference):
            raise ValueError("a preset lists its passes or references another, one of the two")
        if not isinstance(self.textures, dict) or any(not isinstance(key, str) or not key or not isinstance(each, ShaderTexture) for key, each in self.textures.items()):
            raise ValueError(f"textures is a map of ids to textures, not {self.textures!r}")
        if self.reference and (self.textures or self.feedback_pass is not None):
            raise ValueError("only a preset that lists its passes has textures or feedback_pass")
        if self.feedback_pass is not None and not isinstance(self.feedback_pass, str):
            raise ValueError(f"feedback_pass is text, not {self.feedback_pass!r}")
        _lines_of("values", self.values, None)
        if self.unusable is not None:
            _text_field("unusable", self.unusable)


@dataclass(frozen=True)
class ShaderValues:
    """A file a `#reference` names that isn't a preset: its own references and the lines it holds."""

    reference: tuple[str, ...] = ()
    values: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _texts("reference", self.reference)
        _lines_of("values", self.values, None)


@dataclass(frozen=True)
class ShaderFacts:
    """An app's shader facts. `presets` is by a preset's path under `root` without its extension; `values`, `shaders` and
    `parameters` are by a file's path under `root`. `parameters` holds each `#pragma parameter` line once, under the
    file that itself holds it; `declared` gives a pass file's. `reap-scan shaders accept` writes them."""

    app: str
    build: ShaderBuild
    root: str
    presets: dict[str, ShaderPreset] = field(default_factory=dict)
    values: dict[str, ShaderValues] = field(default_factory=dict)
    shaders: dict[str, ShaderFile] = field(default_factory=dict)
    parameters: dict[str, dict[str, ShaderParameter]] = field(default_factory=dict)
    _declared: dict[str, dict[str, ShaderParameter]] = field(default_factory=dict, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        _text_field("app", self.app)
        _text_field("root", self.root)
        if not isinstance(self.build, ShaderBuild):
            raise ValueError(f"build is the APK's identity, not {self.build!r}")
        for name, kind in (("presets", ShaderPreset), ("values", ShaderValues), ("shaders", ShaderFile)):
            block = getattr(self, name)
            if not isinstance(block, dict) or any(not isinstance(key, str) or not key or not isinstance(each, kind) for key, each in block.items()):
                raise ValueError(f"{name} is a map of paths, not {block!r}")
        if not isinstance(self.parameters, dict):
            raise ValueError(f"parameters is a map of paths, not {self.parameters!r}")
        for file, declared in self.parameters.items():
            if not isinstance(declared, dict) or not declared or any(not isinstance(key, str) or not key or not isinstance(each, ShaderParameter) for key, each in declared.items()):
                raise ValueError(f"parameters.{file} is a map of ids to declarations, with one at least, not {declared!r}")
        for file, shader in self.shaders.items():
            missing = [read for read in shader.reads if read not in self.parameters]
            if missing:
                raise ValueError(f"shaders.{file} reads {missing[0]}, which parameters doesn't hold")

    def declared(self, shader: str) -> dict[str, ShaderParameter]:
        """Each parameter the pass file `shader` declares, itself and through its includes, in the order its files are
        read. The first declaration of an id stands; the reader refuses a pass file whose files declare one two ways.
        Worked out once for each pass file: don't change what it returns."""
        if shader not in self._declared:
            merged: dict[str, ShaderParameter] = {}
            for file in self.shaders[shader].reads:
                for name, parameter in self.parameters[file].items():
                    merged.setdefault(name, parameter)
            self._declared[shader] = merged
        return self._declared[shader]


def float32(value: float) -> float:
    """`value` as a C float holds it, as the shortest decimal that reads back to the same float: 0.05, not
    0.05000000074505806. An infinity stays one, and so does a value too large for a float."""
    try:
        held = struct.unpack("f", struct.pack("f", value))[0]
    except OverflowError:
        return math.copysign(math.inf, value)
    if not math.isfinite(held):
        return held
    for digits in range(1, 10):
        short = float(f"{held:.{digits}g}")
        if struct.unpack("f", struct.pack("f", short))[0] == held:
            return short
    return held


def shader_path(written_in: str, written: str) -> str | None:
    """The path under the root that `written` names in the file `written_in`: RetroArch takes a path from the folder of
    the file it is written in, and reads a backslash as a slash (gfx/video_shader_parse.c,
    fill_pathname_expanded_and_absolute). None when it isn't under the root: absolute, or climbing out. A wildcard is
    left as written."""
    written = written.replace("\\", "/")
    if written.startswith(("/", ":", "~")):
        return None
    parts = written_in.split("/")[:-1]
    for part in written.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(part)
    return "/".join(parts) or None


_NUMBER = re.compile(
    r"[ \t\n\v\f\r]*([-+]?)(?:(0[xX](?:[0-9a-fA-F]+\.?[0-9a-fA-F]*|\.[0-9a-fA-F]+)(?:[pP][-+]?\d+)?)|(inf(?:inity)?|nan)|((?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?))",
    re.IGNORECASE,
)


def _number(text: str) -> float:
    """A value's text as RetroArch reads it into a parameter, `(float)strtod(text, NULL)`: the number the text starts
    with, in decimal or in hex, or an infinity or a NaN, and 0 when it starts with none (libretro-common/file/
    config_file.c, config_get_float)."""
    found = _NUMBER.match(text)
    if found is None:
        return 0.0
    sign, hexadecimal, named, decimal = found.groups()
    value = float.fromhex(hexadecimal) if hexadecimal else float(named or decimal)
    return float32(-value if sign == "-" else value)


def _pass_json(each: ShaderPass) -> dict[str, str]:
    return {"shader": each.shader, **{name: each.lines[name] for name in PASS_LINES if name in each.lines}}


def _texture_json(each: ShaderTexture) -> dict[str, str]:
    return {"path": each.path, **{name: each.lines[name] for name in TEXTURE_LINES if name in each.lines}}


def _preset_json(preset: ShaderPreset) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if preset.passes:
        data["passes"] = [_pass_json(each) for each in preset.passes]
    if preset.textures:
        data["textures"] = {name: _texture_json(each) for name, each in preset.textures.items()}
    if preset.feedback_pass is not None:
        data["feedback_pass"] = preset.feedback_pass
    data.update(_values_json(preset))
    if preset.unusable is not None:
        data["unusable"] = preset.unusable
    return data


def _values_json(file: ShaderPreset | ShaderValues) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if file.reference:
        data["reference"] = list(file.reference)
    if file.values:
        data["values"] = dict(sorted(file.values.items()))
    return data


def _shader_json(shader: ShaderFile) -> dict[str, Any]:
    return {**({"name": shader.name} if shader.name is not None else {}), "reads": list(shader.reads)}


def _parameters_json(declared: dict[str, ShaderParameter]) -> dict[str, Any]:
    return {name: {"text": each.text, "default": each.default, "min": each.min, "max": each.max, "step": each.step} for name, each in declared.items()}


def _block(name: str, entries: dict[str, Any], last: bool = False) -> list[str]:
    """One block of the file: one entry to a line, sorted by path."""
    end = "" if last else ","
    if not entries:
        return [f'  "{name}": {{}}{end}']
    return [f'  "{name}": {{', *_lines([f"{_json(key)}: {_json(value)}" for key, value in sorted(entries.items())]), f"  }}{end}"]


def dump_shaders(facts: ShaderFacts) -> str:
    """The facts as data/shaders/<app>.json holds them: one preset, one values file, one pass file and one declaring file
    to a line, each block sorted by path, so that a diff shows exactly what a release changed."""
    build = {"package": facts.build.package, "version_code": facts.build.version_code, "version_name": facts.build.version_name, "sha256": facts.build.sha256}
    lines = [
        "{",
        f'  "format": {SHADERS_FORMAT},',
        f'  "app": {_json(facts.app)},',
        f'  "build": {_json(build)},',
        f'  "root": {_json(facts.root)},',
        *_block("presets", {name: _preset_json(each) for name, each in facts.presets.items()}),
        *_block("values", {name: _values_json(each) for name, each in facts.values.items()}),
        *_block("shaders", {name: _shader_json(each) for name, each in facts.shaders.items()}),
        *_block("parameters", {name: _parameters_json(each) for name, each in facts.parameters.items()}, last=True),
        "}",
    ]
    return "\n".join(lines) + "\n"


def save_shaders(shaders_dir: Path, facts: ShaderFacts) -> None:
    _write_atomic(Path(shaders_dir) / f"{facts.app}.json", dump_shaders(facts))


def _map(data: Any, path: str) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a map, not {data!r}")
    return data


def _list(data: Any, path: str) -> list[Any]:
    if not isinstance(data, list):
        raise ValueError(f"{path}: expected a list, not {data!r}")
    return data


def _named(path: str, build: Callable[[], Any]) -> Any:
    try:
        return build()
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from None


def _pass_from(data: Any, path: str) -> ShaderPass:
    """A pass as the file holds it, `shader` beside its lines. ShaderPass checks both, so nothing is checked twice."""
    try:
        lines = dict(_map(data, path))
        return ShaderPass(lines.pop("shader", None), lines)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from None


def _texture_from(data: Any, path: str) -> ShaderTexture:
    try:
        lines = dict(_map(data, path))
        return ShaderTexture(lines.pop("path", None), lines)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from None


def _preset_from(data: Any, path: str) -> ShaderPreset:
    _record(data, path, (), ("passes", "textures", "feedback_pass", "reference", "values", "unusable"))
    passes = tuple(_pass_from(each, f"{path}.passes[{index}]") for index, each in enumerate(_list(data.get("passes", []), f"{path}.passes")))
    textures = {name: _texture_from(each, f"{path}.textures.{name}") for name, each in _map(data.get("textures", {}), f"{path}.textures").items()}
    reference = tuple(_list(data.get("reference", []), f"{path}.reference"))
    values = _map(data.get("values", {}), f"{path}.values")
    return _named(path, lambda: ShaderPreset(passes, textures, data.get("feedback_pass"), reference, values, data.get("unusable")))


def _values_from(data: Any, path: str) -> ShaderValues:
    _record(data, path, (), ("reference", "values"))
    return _named(path, lambda: ShaderValues(tuple(_list(data.get("reference", []), f"{path}.reference")), _map(data.get("values", {}), f"{path}.values")))


def _shader_from(data: Any, path: str) -> ShaderFile:
    _record(data, path, ("reads",), ("name",))
    return _named(path, lambda: ShaderFile(tuple(_list(data["reads"], f"{path}.reads")), data.get("name")))


def _parameters_from(data: Any, path: str) -> dict[str, ShaderParameter]:
    declared = {}
    for name, each in _map(data, path).items():
        try:
            declared[name] = ShaderParameter(**_map(each, "a declaration"))
        except TypeError:
            raise ValueError(f"{path}.{name}: it holds text, default, min, max and step, not {', '.join(each)}") from None
        except ValueError as exc:
            raise ValueError(f"{path}.{name}: {exc}") from None
    return declared


def load_shaders(shaders_dir: Path, app: str) -> ShaderFacts | None:
    """The facts in <shaders_dir>/<app>.json, or None when there's no such file. A file in another format, for another
    app, or not exactly what dump_shaders writes for its facts is refused, as load_stored refuses a stored scan."""
    path = Path(shaders_dir) / f"{app}.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        _map(data, "the file")
        if data.get("format") != SHADERS_FORMAT:
            raise ValueError(f"format {data.get('format')!r} isn't {SHADERS_FORMAT}; {_HOW}")
        _record(data, "", ("format", "app", "build", "root", "presets", "values", "shaders", "parameters"))
        build = ShaderBuild(**_record(data["build"], "build", ("package", "version_code", "version_name", "sha256")))
        facts = ShaderFacts(
            data["app"],
            build,
            data["root"],
            {name: _preset_from(each, f"presets.{name}") for name, each in _map(data["presets"], "presets").items()},
            {name: _values_from(each, f"values.{name}") for name, each in _map(data["values"], "values").items()},
            {name: _shader_from(each, f"shaders.{name}") for name, each in _map(data["shaders"], "shaders").items()},
            {name: _parameters_from(each, f"parameters.{name}") for name, each in _map(data["parameters"], "parameters").items()},
        )
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if facts.app != app:
        raise ConfigError(f"{path}: it holds {facts.app}'s facts, not {app}'s")
    if dump_shaders(facts) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; {_HOW}")
    return facts


class UnusablePreset(ValueError):
    """A preset reap can't use. Its text is the reason, as `unusable` stores it."""


class OddPreset(UnusablePreset):
    """A chain RetroArch refuses in a way no preset of the pack shows: references more than 16 deep, first references
    that end at a file with no passes, a later reference that lists passes. The reader reports one as a scanner
    problem, so no stored file holds its reason."""


@dataclass(frozen=True)
class ResolvedPreset:
    """A preset as RetroArch loads it by itself: the root's passes and textures, each parameter the passes declare, in
    pass order, and each one's value once every file of the chain has been laid over its default."""

    passes: tuple[ShaderPass, ...]
    textures: dict[str, ShaderTexture]
    parameters: dict[str, ShaderParameter]
    values: dict[str, float]


def _no_pass(path: str) -> UnusablePreset:
    return UnusablePreset(f"a pass names a file the pack doesn't hold: {path}")


def _no_reference(path: str) -> UnusablePreset:
    return UnusablePreset(f"it references a file the pack doesn't hold: {path}")


def _no_texture(path: str) -> UnusablePreset:
    return UnusablePreset(f"a texture names a file the pack doesn't hold: {path}")


def _wildcard(path: str) -> UnusablePreset:
    return UnusablePreset(f"a path holds a wildcard RetroArch fills in as it runs: {path}")


def _referenced(facts: ShaderFacts, path: str) -> ShaderPreset | ShaderValues:
    """The preset or the values file a reference names, by its path under the root."""
    if WILDCARD in path:
        raise _wildcard(path)
    file = facts.presets.get(path[: -len(PRESET_EXT)]) if path.endswith(PRESET_EXT) else facts.values.get(path)
    if file is None:
        raise _no_reference(path)
    return file


def _root(facts: ShaderFacts, path: str, file: ShaderPreset | ShaderValues) -> tuple[str, ShaderPreset | ShaderValues]:
    """The file a chain of first references ends at, with its path (video_shader_get_root_preset_config)."""
    depth = 1
    while file.reference:
        if depth > MAX_REFERENCE_DEPTH:
            raise OddPreset(f"its references run more than {MAX_REFERENCE_DEPTH} deep: {path}")
        path = file.reference[0]
        file = _referenced(facts, path)
        depth += 1
    return path, file


def _lists_passes(file: ShaderPreset | ShaderValues) -> bool:
    return isinstance(file, ShaderPreset) and bool(file.passes)


def resolve_preset(facts: ShaderFacts, preset: str, holds: Callable[[str], bool] | None = None) -> ResolvedPreset:
    """`preset` as RetroArch loads it by itself (gfx/video_shader_parse.c, video_shader_load_preset_into_shader). Its
    first references lead to the root, which lists the passes and the textures; each parameter the passes declare starts
    at its default and takes the root's value; then every file of the chain is laid over, each file's references first,
    in the order written, and the file itself after them, so the preset's own lines come last. A line whose id no pass
    declares is never read, and a line for one of the root's texture ids replaces that texture's path.

    A KeyError for a preset the facts don't hold; UnusablePreset, with the reason, for one reap can't use. Without
    `holds`, that is the stored reason. With it, as the reader calls this to work the reason out, the stored one is
    ignored and each texture's path, as the chain leaves it, is asked of `holds`, whether the pack holds that file.

    Two of the reasons are reap's, stricter than RetroArch, which loads such a preset: a wildcard in a path, which
    RetroArch fills in from what is running, so that loading gives no one thing; and a file the pack doesn't hold that
    is referenced below the preset's own lines, which RetroArch passes over with a warning
    (video_shader_gather_reference_path_list)."""
    start = facts.presets[preset]
    if holds is None and start.unusable is not None:
        raise UnusablePreset(start.unusable)
    path = preset + PRESET_EXT
    root_path, root = _root(facts, path, start)
    if not _lists_passes(root):
        raise OddPreset(f"its first references lead to a file that lists no passes: {root_path}")
    for each in root.passes:
        if WILDCARD in each.shader:
            raise _wildcard(each.shader)
        if each.shader not in facts.shaders:
            raise _no_pass(each.shader)
    textures = dict(root.textures)
    parameters: dict[str, ShaderParameter] = {}
    for each in root.passes:
        declared = facts.declared(each.shader)
        new = declared.keys() - parameters.keys()  # most passes of a large preset declare what an earlier one did
        if new:
            parameters.update((name, parameter) for name, parameter in declared.items() if name in new)
    values = {name: parameter.default for name, parameter in parameters.items()}

    def lay(file_path: str, file: ShaderPreset | ShaderValues) -> None:
        for name, text in file.values.items():
            if name in values:
                values[name] = _number(text)
            if name in textures:
                target = shader_path(file_path, text)
                if target is None:
                    raise _no_texture(text)
                textures[name] = replace(textures[name], path=target)

    def gather(file_path: str, file: ShaderPreset | ShaderValues, depth: int) -> None:
        if depth > MAX_REFERENCE_DEPTH:  # video_shader_gather_reference_path_list stops here without a word
            return
        for reference in file.reference:
            gather(reference, _referenced(facts, reference), depth + 1)
        lay(file_path, file)

    lay(root_path, root)
    if start is not root:
        for reference in start.reference[1:]:
            later_path, later = _root(facts, reference, _referenced(facts, reference))
            if _lists_passes(later):
                raise OddPreset(f"a reference after the first leads to a preset that lists passes: {later_path}")
        gather(path, start, 0)
    for each in textures.values():  # RetroArch opens a texture once the chain is laid over, so only the last path counts
        if WILDCARD in each.path:
            raise _wildcard(each.path)
        if holds is not None and not holds(each.path):
            raise _no_texture(each.path)
    return ResolvedPreset(root.passes, textures, parameters, values)

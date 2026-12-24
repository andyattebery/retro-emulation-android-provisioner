"""The shader pack inside an app's APK, read into its shader facts (docs/topics/scanning.md#the-shader-pack): the APK
the pack's rules give, a preset's lines as RetroArch's parser reads them, a pass file's declarations with its includes,
and the report against the stored facts.

RetroArch was read at v1.22.2 (69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576). A shape its own loader refuses, and that no
file of the pack has, is a scanner problem naming the file, never a guess."""

from __future__ import annotations

import contextlib
import json
import os
import re
import struct
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from reap.apk.inspect import file_sha256, inspect_apk
from reap.appdata import (
    PASS_LINES,
    PRESET_EXT,
    TEXTURE_LINES,
    WILDCARD,
    OddPreset,
    ShaderBuild,
    ShaderFacts,
    ShaderFile,
    ShaderParameter,
    ShaderPass,
    ShaderPreset,
    ShaderTexture,
    ShaderValues,
    UnusablePreset,
    float32,
    resolve_preset,
    shader_path,
)
from reap.errors import NetError, ReapError, ScanError
from reap.net import Http
from reap.pack.fetch import fetch_pack
from reap.pack.resolve import Resolver
from reap.scan.compare import Report, _count
from reap.state import write_json_atomic

APP = "retroarch"
ROOT = "assets/shaders/shaders_slang"
# What the pack's rules are asked for: reap's RetroArch is the 64-bit ARM build, com.retroarch.aarch64.
ABIS = ("arm64-v8a",)
MAX_PASSES = MAX_TEXTURES = 64  # GFX_MAX_SHADERS, GFX_MAX_TEXTURES: RetroArch reads no more
_MAX_INCLUDES = 32  # how deep includes may nest here; RetroArch has no limit, and the pack's go 5 deep

_SPACE = " \t\n\v\f\r"


def _printable(text: str, start: int) -> int:
    """Where the run of printable ASCII characters starting at `start` ends: C's isgraph."""
    end = start
    while end < len(text) and "!" <= text[end] <= "~":
        end += 1
    return end


def _value(text: str) -> str:
    """A line's value (libretro-common/file/config_file.c, config_file_extract_value): what is between a quote and the
    next, or the end of the line where there is no next; without a quote, the first run of printable characters."""
    text = text.lstrip(_SPACE)
    if text.startswith('"'):
        end = text.find('"', 1)
        return text[1:] if end < 0 else text[1:end]
    return text[: _printable(text, 0)]


def parse_lines(text: str) -> tuple[list[str], dict[str, str]]:
    """A preset's or a values file's lines as RetroArch reads them (config_file.c, config_file_parse_line): the files
    its `#reference` lines name, in order, and each key's value. A line that starts with `#` is otherwise a comment; a
    `#` later in a line ends it, unless it is inside the line's first quotes; a line with no `=` after its key is
    ignored; of two lines with one key, the first stands. An `#include` line, which appends another file, is a
    ScanError: no file of the pack has one."""
    references: list[str] = []
    entries: dict[str, str] = {}
    for line in text.split("\n"):
        comment = line.find("#")
        if comment == 0:
            if line.startswith("#reference "):
                if line[len("#reference "):]:  # RetroArch passes over one that names nothing at all
                    references.append(_value(line[len("#reference "):]))
            elif line.startswith("#include "):
                raise ScanError("it has an #include line, which the reader doesn't follow")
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


class Files:
    """The pack's files, by their path under the root."""

    def __init__(self, names: Iterable[str], read: Callable[[str], bytes]):
        self._names = frozenset(names)
        self._read = read
        self._lines: dict[str, list[bytes]] = {}

    def holds(self, path: str) -> bool:
        return path in self._names

    def _bytes(self, path: str) -> bytes:
        # What zipfile raises on a corrupt member is an open set (reap.apk.inspect says which), so all of it is caught.
        try:
            return self._read(path)
        except Exception as exc:
            raise ScanError(f"{path}: can't be read from the APK ({exc})") from exc

    def text(self, path: str) -> str:
        try:
            return self._bytes(path).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ScanError(f"{path}: not UTF-8 ({exc})") from exc

    def lines(self, path: str) -> list[bytes]:
        """A shader file's lines as RetroArch splits them, each \\r dropped (glslang_read_shader_file)."""
        if path not in self._lines:
            self._lines[path] = self._bytes(path).replace(b"\r", b"").split(b"\n")
        return self._lines[path]


# sscanf's "#pragma parameter %63s \"%63[^\"]\" %f %f %f %f" (glslang_util_cxx.cpp, glslang_parse_meta): an id of up to
# 63 bytes, a text of 1 to 63 between quotes, then three or four numbers. sscanf never gives back what it has read, so
# each count is possessive and each number atomic: "0.5 10" is two numbers, never 0.5, 1 and 0.
_FLOAT = rf"[{_SPACE}]*+((?>[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?))"
_PARAMETER = re.compile(rf'#pragma parameter[{_SPACE}]*(\S{{1,63}}+)[{_SPACE}]*"([^"]{{1,63}}+)"{_FLOAT}{_FLOAT}{_FLOAT}(?:{_FLOAT})?')


# The framebuffer formats RetroArch knows (gfx/drivers_shader/glslang_util.c, glslang_find_format).
_FORMATS = frozenset(
    f"{channels}_{kind}"
    for channels, kinds in (
        ("R8", "UNORM UINT SINT"), ("R8G8", "UNORM UINT SINT"), ("R8G8B8A8", "UNORM UINT SINT SRGB"),
        ("A2B10G10R10", "UNORM_PACK32 UINT_PACK32"),
        ("R16", "UINT SINT SFLOAT"), ("R16G16", "UINT SINT SFLOAT"), ("R16G16B16A16", "UINT SINT SFLOAT"),
        ("R32", "UINT SINT SFLOAT"), ("R32G32", "UINT SINT SFLOAT"), ("R32G32B32A32", "UINT SINT SFLOAT"),
    )
    for kind in kinds.split()
)


def _held(value: float) -> float:
    """`value` as a C float holds it, for arithmetic."""
    return struct.unpack("f", struct.pack("f", value))[0]


def _parameter(line: str) -> tuple[str, ShaderParameter] | None:
    """One `#pragma parameter` line, or None for one the reader can't read as sscanf would: RetroArch refuses a line with
    fewer than three numbers or a text over 63 bytes, and reads a number in hex or an infinity, which the reader doesn't.
    A line with no step gets a tenth of its range, worked out in 32-bit floats as RetroArch does."""
    found = _PARAMETER.match(line)
    if found is None:
        return None
    name, text, default, lowest, highest, step = found.groups()
    if len(name.encode()) > 63 or len(text.encode()) > 63:  # sscanf counts bytes
        return None
    try:
        low, high = _held(float(lowest)), _held(float(highest))
        stride = float32(float(step)) if step is not None else float32(_held(0.1) * _held(high - low))
        return name, ShaderParameter(text, float32(float(default)), float32(low), float32(high), stride)
    except (OverflowError, ValueError):  # a number no float holds
        return None


def _flat(files: Files, path: str, top: bool, depth: int = 0) -> list[tuple[str, bytes]]:
    """A shader file's lines with each include's in its place, as RetroArch hands them to its parser
    (gfx/drivers_shader/glslang_util.c, glslang_read_shader_file), each with the file it is from. Nothing follows
    #if: a line under one counts."""
    if depth > _MAX_INCLUDES:
        raise ScanError(f"{path}: its includes nest more than {_MAX_INCLUDES} deep")
    lines = files.lines(path)
    if top and path.endswith(".slang") and not lines[0].startswith(b"#version "):
        raise ScanError(f"{path}: its first line isn't #version, so RetroArch refuses it")
    flat: list[tuple[str, bytes]] = []
    for number, line in enumerate(lines[1 if top else 0:], 2 if top else 1):
        optional = line.startswith(b"#pragma include_optional ")
        if not optional and not line.startswith(b"#include "):
            flat.append((path, line))
            continue
        opening = line.find(b'"')
        closing = line.find(b'"', opening + 1) if opening >= 0 else -1
        if closing <= opening + 1:
            raise ScanError(f"{path}:{number}: an include that names no file")
        try:
            written = line[opening + 1:closing].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ScanError(f"{path}:{number}: an include that isn't UTF-8 ({exc})") from exc
        # RetroArch joins an include to its file's folder and leaves a backslash alone, which no folder's name holds.
        included = None if "\\" in written else shader_path(path, written)
        # RetroArch fails to read an empty file as it fails to open a missing one.
        if included is not None and files.holds(included) and files.lines(included) != [b""]:
            flat += _flat(files, included, False, depth + 1)
        elif not optional:
            raise ScanError(f"{path}:{number}: it includes {written}, which the pack doesn't hold or holds empty, so RetroArch refuses it")
    return flat


def declarations(files: Files, shader: str) -> tuple[str | None, list[str], dict[str, dict[str, ShaderParameter]]]:
    """What RetroArch reads from the pass file `shader` and its includes (glslang_util_cxx.cpp, glslang_parse_meta):
    its `#pragma name`, the files that hold its `#pragma parameter` lines, in the order first read, and each such
    file's own declarations. A file RetroArch would refuse is a ScanError: a second name, a parameter line it can't
    read, an id declared two ways, a second `#pragma format` or one that names no format."""
    name: str | None = None
    formats = 0
    declared: dict[str, dict[str, ShaderParameter]] = {}
    seen: dict[str, tuple[ShaderParameter, str]] = {}
    for file, raw in _flat(files, shader, True):
        if not raw.startswith(b"#pragma"):
            continue
        try:
            line = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ScanError(f"{file}: a #pragma line that isn't UTF-8 ({exc})") from exc
        if line.startswith("#pragma name "):
            if name:
                raise ScanError(f"{shader}: it is named twice ({file}), so RetroArch refuses it")
            name = line[len("#pragma name "):].lstrip(" ") or None
        elif line.startswith("#pragma parameter "):
            read = _parameter(line)
            if read is None:
                raise ScanError(f"{file}: the reader can't read the line {line!r} as RetroArch does; if RetroArch can't either, it refuses {shader}")
            each, parameter = read
            if each in seen and seen[each][0] != parameter:
                raise ScanError(f"{shader}: {each} is declared two ways, in {seen[each][1]} and in {file}, so RetroArch refuses it")
            seen.setdefault(each, (parameter, file))
            declared.setdefault(file, {}).setdefault(each, parameter)
        elif line.startswith("#pragma format "):
            formats += 1
            if formats > 1 or line[len("#pragma format "):].lstrip(" ") not in _FORMATS:
                raise ScanError(f"{shader}: a second #pragma format, or one RetroArch doesn't know ({file}: {line!r}), so RetroArch refuses it")
    return name, list(declared), declared


def _under(written_in: str, written: str) -> str:
    path = shader_path(written_in, written)
    if path is None:
        raise ScanError(f"{written_in}: the path {written} isn't in the pack")
    return path


def _preset(files: Files, path: str) -> ShaderPreset:
    """One preset's file. Its shape is one the pack has, or a ScanError says which line isn't."""
    references, entries = parse_lines(files.text(path))
    if references and "shaders" in entries:
        raise ScanError(f"{path}: it has #reference lines and lists passes; the reader knows a preset with one or the other")
    if references:
        return ShaderPreset(reference=tuple(_under(path, each) for each in references), values=entries)
    if "shaders" not in entries:
        raise ScanError(f"{path}: it has no #reference line and no shaders line")
    if not re.fullmatch(r"\d+", entries["shaders"]) or not 1 <= int(entries["shaders"]) <= MAX_PASSES:
        raise ScanError(f"{path}: shaders is {entries['shaders']!r}, not a whole number from 1 to {MAX_PASSES}")
    used = {"shaders", "textures", "feedback_pass", "parameters"}  # RetroArch no longer reads `parameters`, a list of ids
    passes = []
    for number in range(int(entries["shaders"])):
        if not entries.get(f"shader{number}"):
            raise ScanError(f"{path}: pass {number} has no shader{number} line")
        lines = {name: entries[f"{name}{number}"] for name in PASS_LINES if f"{name}{number}" in entries}
        used |= {f"shader{number}", *(f"{name}{number}" for name in lines)}
        passes.append(ShaderPass(_under(path, entries[f"shader{number}"]), lines))
    textures: dict[str, ShaderTexture] = {}
    for each in [part for part in entries.get("textures", "").split(";") if part]:
        if each in textures or not entries.get(each):
            raise ScanError(f"{path}: the texture {each} is listed twice, or has no path")
        lines = {name: entries[f"{each}_{name}"] for name in TEXTURE_LINES if f"{each}_{name}" in entries}
        used |= {each, *(f"{each}_{name}" for name in lines)}
        textures[each] = ShaderTexture(_under(path, entries[each]), lines)
    if len(textures) > MAX_TEXTURES:
        raise ScanError(f"{path}: {len(textures)} textures, and RetroArch reads {MAX_TEXTURES}")
    values = {key: value for key, value in entries.items() if key not in used}
    return ShaderPreset(tuple(passes), textures, entries.get("feedback_pass"), values=values)


def _values_file(files: Files, path: str) -> ShaderValues:
    references, entries = parse_lines(files.text(path))
    if "shaders" in entries:
        raise ScanError(f"{path}: a file referenced for its values lists passes")
    return ShaderValues(tuple(_under(path, each) for each in references), entries)


def _named(path: str, read: Callable[[], Any]) -> Any:
    """What `read` gives, a ScanError of its own naming `path` first where it doesn't already."""
    try:
        return read()
    except ScanError as exc:
        raise exc if str(exc).startswith(path) else ScanError(f"{path}: {exc}") from None
    except ValueError as exc:  # outside the schema: the reader's bug, or a line it mistook
        raise ScanError(f"{path}: {exc}") from exc


def read_files(app: str, build: ShaderBuild, files: Files, names: Iterable[str]) -> ShaderFacts:
    """The facts of a pack whose files are `names`: every preset; each file a `#reference` names that the pack holds
    and that isn't a preset, with those it references; each file a pass names that the pack holds; and for each preset
    why reap can't use it, worked out by resolve_preset."""
    presets = {path[: -len(PRESET_EXT)]: _named(path, lambda path=path: _preset(files, path)) for path in sorted(names) if path.endswith(PRESET_EXT)}
    values: dict[str, ShaderValues] = {}
    waiting = [each for preset in presets.values() for each in preset.reference]
    while waiting:
        path = waiting.pop()
        if WILDCARD in path or path.endswith(PRESET_EXT) or path in values or not files.holds(path):
            continue  # a path with a wildcard names no one file, though the pack holds files named so
        values[path] = _named(path, lambda path=path: _values_file(files, path))
        waiting += values[path].reference
    shaders: dict[str, ShaderFile] = {}
    parameters: dict[str, dict[str, ShaderParameter]] = {}
    for shader in sorted({each.shader for preset in presets.values() for each in preset.passes}):
        if not files.holds(shader):
            continue
        name, reads, declared = declarations(files, shader)
        shaders[shader] = ShaderFile(tuple(reads), name)
        for file in reads:
            parameters.setdefault(file, declared[file])
    facts = ShaderFacts(app, build, ROOT, presets, values, shaders, parameters)
    for name in presets:
        try:
            resolve_preset(facts, name, holds=files.holds)
        except OddPreset as exc:
            raise ScanError(f"{name}{PRESET_EXT}: {exc}, which RetroArch refuses and the reader has no reason for") from None
        except UnusablePreset as exc:
            presets[name] = replace(presets[name], unusable=str(exc))
    return facts


def read_pack(apk: Path, app: str = APP) -> ShaderFacts:
    """The shader facts of the pack inside `apk`, under ROOT. An ApkError for a file that isn't an APK, a ScanError for
    one with no pack in it or with a shape the reader doesn't know."""
    apk = Path(apk)
    info = inspect_apk(apk)
    try:
        build = ShaderBuild(info.package, info.version_code, info.version_name, info.sha256)
    except ValueError as exc:
        raise ScanError(f"{apk.name}: {exc}") from exc
    prefix = ROOT + "/"
    with zipfile.ZipFile(apk) as archive:
        names = [name[len(prefix):] for name in archive.namelist() if name.startswith(prefix) and not name.endswith("/")]
        if not names:
            raise ScanError(f"{apk.name}: it holds no file under {ROOT}")
        return read_files(app, build, Files(names, lambda path: archive.read(prefix + path)), names)


def _download(http: Http, apks_dir: Path, url: str) -> Path:
    """<apks_dir>/<sha256>.apk for `url`, downloaded unless index.json has the URL and its file is there."""
    index_path = apks_dir / "index.json"
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        index = {}
    index = index if isinstance(index, dict) else {}
    known = index.get(url)
    if isinstance(known, str) and re.fullmatch(r"[0-9a-f]{64}", known) and (apks_dir / f"{known}.apk").is_file():
        return apks_dir / f"{known}.apk"
    part = apks_dir / "download.part"
    try:
        response = http.download(url, part)
        if response.status != 200:
            raise NetError(f"{url}: HTTP {response.status} instead of a file")
        # urllib reports a body cut short as a 200, so check it against Content-Length.
        expected, size = response.headers.get("content-length", ""), part.stat().st_size
        if expected.isdigit() and size != int(expected):
            raise NetError(f"{url}: download stopped after {size} of {expected} bytes")
        digest = file_sha256(part)
        final = apks_dir / f"{digest}.apk"
        os.replace(part, final)
        write_json_atomic(index_path, {**index, url: digest})
    except OSError as exc:
        raise ScanError(f"{url}: {apks_dir} can't be read or written ({exc})") from exc
    finally:
        with contextlib.suppress(OSError):
            part.unlink(missing_ok=True)
    return final


def pack_apk(http: Http, apks_dir: Path, pack_dir: Path, pack_id: str) -> Path:
    """The APK reap would install for the pack's entry `pack_id`: resolved by the pack's rules, as the apps step
    resolves it, and kept under `apks_dir`, reap-scan's own. A URL it already holds isn't asked for again: RetroArch's
    names its version. `pack_dir` caches the pack as `reap pack` does."""
    try:
        pack = fetch_pack(http, pack_dir, "latest")
        entry = pack.by_id(pack_id)
        if entry is None:
            raise ScanError(f"pack {pack.tag} has no entry {pack_id}")
        if entry.problem:
            raise ScanError(f"{pack_id}: {entry.problem}")
        return _download(http, Path(apks_dir), Resolver(http).resolve(entry, ABIS).url)
    except ScanError:
        raise
    except ReapError as exc:
        raise ScanError(str(exc)) from exc


@dataclass(frozen=True)
class Use:
    """What a built-in name uses of the pack: a preset, and the parameter ids the name sets. `label` says whose it is in
    a Broken line, such as `shaders.crt`."""

    label: str
    preset: str
    parameters: tuple[str, ...] = ()


def summary(facts: ShaderFacts) -> str:
    unusable = sum(1 for preset in facts.presets.values() if preset.unusable is not None)
    parameters = sum(len(declared) for declared in facts.parameters.values())
    return (
        f"{_count(len(facts.presets), 'preset')} ({unusable} unusable), {_count(len(facts.values), 'values file')}, "
        f"{_count(len(facts.shaders), 'shader file')}, {_count(parameters, 'parameter')}"
    )


@dataclass
class ShaderReport(Report):
    """The shader facts' report: `release` is the APK's versionName and `commit` its versionCode, as text; `against` is
    the stored facts' versionCode."""

    holds: str = ""

    def _header(self) -> str:
        build = f" (build {self.commit})" if self.commit else ""
        return f"{self.app} shaders {self.release}{build} against {self._against()}"

    def _against(self) -> str:
        return f"the stored facts (build {self.against})" if self.against else "no stored facts"

    def _nothing_stored(self) -> str:
        return f"No stored facts yet: {self.holds}. Accept to store them."


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _differing(before: Any, after: Any, fields: tuple[str, ...]) -> list[str]:
    """The fields that differ, `values` with the keys that do."""
    parts = []
    for name in fields:
        old, new = getattr(before, name), getattr(after, name)
        if old == new:
            continue
        if name == "values":
            keys = sorted(key for key in old.keys() | new.keys() if old.get(key) != new.get(key))
            parts.append(f"values ({', '.join(keys)})")
        elif name in ("unusable", "name", "feedback_pass"):
            parts.append(f"{name} {_json(old)} -> {_json(new)}")
        else:
            parts.append(name)
    return parts


def _compare(report: ShaderReport, word: str, stored: dict[str, Any], new: dict[str, Any], fields: tuple[str, ...]) -> None:
    for path in sorted(new.keys() - stored.keys()):
        reason = getattr(new[path], "unusable", None)
        report.new.append(f"{word} {path}" + (f" (unusable: {reason})" if reason else ""))
    report.gone += [f"{word} {path}" for path in sorted(stored.keys() - new.keys())]
    for path in sorted(new.keys() & stored.keys()):
        parts = _differing(stored[path], new[path], fields)
        if parts:
            report.changed.append(f"{word} {path}: {'; '.join(parts)}")


def compare_shaders(stored: ShaderFacts | None, new: ShaderFacts, uses: Iterable[Use] = ()) -> ShaderReport:
    """The pack just read against the stored facts: a preset, a values file, a pass file or a declaration is New, Gone
    or Changed. Broken is what `uses` names and the pack just read doesn't give: a preset that is gone or unusable, a
    parameter its passes don't declare."""
    report = ShaderReport(new.app, new.build.version_name, str(new.build.version_code), str(stored.build.version_code) if stored else None, holds=summary(new))
    for use in uses:
        preset = new.presets.get(use.preset)
        if preset is None:
            report.broken.append(f"{use.label}: preset {use.preset} is gone")
        elif preset.unusable is not None:
            report.broken.append(f"{use.label}: preset {use.preset} is unusable: {preset.unusable}")
        else:
            declared = resolve_preset(new, use.preset).parameters
            report.broken += [f"{use.label}: {use.preset} doesn't declare {each}" for each in use.parameters if each not in declared]
    if stored is None:
        return report
    if stored.build != new.build:
        old, now = stored.build, new.build
        if (old.package, old.version_code, old.version_name) == (now.package, now.version_code, now.version_name):
            report.changed.append(f"build: sha256 {old.sha256[:12]} -> {now.sha256[:12]}")
        else:
            report.changed.append(f"build: {old.package} {old.version_name} ({old.version_code}) -> {now.package} {now.version_name} ({now.version_code})")
    _compare(report, "preset", stored.presets, new.presets, ("passes", "textures", "feedback_pass", "reference", "values", "unusable"))
    _compare(report, "values", stored.values, new.values, ("reference", "values"))
    _compare(report, "shader", stored.shaders, new.shaders, ("name", "reads"))
    for file in sorted(stored.parameters.keys() | new.parameters.keys()):
        old, now = stored.parameters.get(file, {}), new.parameters.get(file, {})
        report.new += [f"parameter {each} in {file}" for each in now if each not in old]
        report.gone += [f"parameter {each} in {file}" for each in old if each not in now]
        for each in now:
            if each in old and old[each] != now[each]:
                parts = [f"{name} {_json(getattr(old[each], name))} -> {_json(getattr(now[each], name))}" for name in ("text", "default", "min", "max", "step") if getattr(old[each], name) != getattr(now[each], name)]
                report.changed.append(f"parameter {each} in {file}: {', '.join(parts)}")
    return report

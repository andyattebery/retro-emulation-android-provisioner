"""Each core's stored facts, reap/data/cores/<core>.scan.json: its library_name and the frame it draws each system at,
written and refused the way the stored scan is."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from reap.appdata.common import _json, _lines, _record, _text_field, _write_atomic
from reap.appdata.native import Native, native_from, native_json
from reap.errors import ConfigError

# A core's stored facts, in data/cores/<core>.scan.json, read from its source by reap-scan cores.
CORE_FORMAT = 1


@dataclass(frozen=True)
class CoreSource:
    """Where a core's facts were read: its repository, the branch the libretro buildbot builds it from (cores have no
    releases), and the branch's head when it was read."""

    repository: str
    branch: str
    commit: str

    def __post_init__(self) -> None:
        for name in ("repository", "branch", "commit"):
            _text_field(f"source.{name}", getattr(self, name))


@dataclass(frozen=True)
class StoredCore:
    """A core's stored facts: its library_name, which RetroArch names the core's config, remap and options folders
    after, read from retro_get_system_info, and `native`, the frame it draws each of reap's systems at, None for a system
    with no one size; a system with no entry wasn't read. `options` is reserved for the core's options, which aren't read
    yet, so it is None. `reap-scan cores accept` writes it, and Apps.core gives it to the settings step."""

    core: str
    source: CoreSource
    library_name: str
    native: dict[str, Native | None] = field(default_factory=dict)
    options: None = None

    def __post_init__(self) -> None:
        _text_field("core", self.core)
        _text_field("library_name", self.library_name)
        for system, native in self.native.items():
            if not isinstance(system, str) or not system:
                raise ValueError(f"native: a system id is non-empty text, not {system!r}")
            if native is not None and not isinstance(native, Native):
                raise ValueError(f"native.{system} is a size and an aspect, or null, not {native!r}")
        if self.options is not None:
            raise ValueError(f"options is null until core options are read, not {self.options!r}")


def dump_core(s: StoredCore) -> str:
    """The facts as data/cores/<core>.scan.json holds them: format, core, source, library_name, native (one system per line),
    options."""
    source = {"repository": s.source.repository, "branch": s.source.branch, "commit": s.source.commit}
    systems = [f"{_json(system)}: {_json(native_json(native))}" for system, native in sorted(s.native.items())]
    native = ['  "native": {', *_lines(systems), "  },"] if systems else ['  "native": {},']
    lines = [
        "{",
        f'  "format": {CORE_FORMAT},',
        f'  "core": {_json(s.core)},',
        f'  "source": {_json(source)},',
        f'  "library_name": {_json(s.library_name)},',
        *native,
        f'  "options": {_json(s.options)}',
        "}",
    ]
    return "\n".join(lines) + "\n"


def save_core(cores_dir: Path, s: StoredCore) -> None:
    _write_atomic(Path(cores_dir) / f"{s.core}.scan.json", dump_core(s))


def load_core(cores_dir: Path, core: str) -> StoredCore | None:
    """The facts in <cores_dir>/<core>.scan.json, or None when there's no such file. A file in another format, for
    another core, or not exactly what dump_core writes for its facts is refused, as load_stored refuses a stored scan."""
    path = Path(cores_dir) / f"{core}.scan.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        if not isinstance(data, dict):
            raise ValueError(f"expected a map, not {data!r}")
        if data.get("format") != CORE_FORMAT:
            raise ValueError(f"format {data.get('format')!r} isn't {CORE_FORMAT}; accept the core again")
        _record(data, "", ("format", "core", "source", "library_name", "native", "options"))
        source = CoreSource(**_record(data["source"], "source", ("repository", "branch", "commit")))
        if not isinstance(data["native"], dict):
            raise ValueError(f"native: expected a map, not {data['native']!r}")
        native = {system: native_from(value, f"native.{system}") for system, value in data["native"].items()}
        stored = StoredCore(data["core"], source, data["library_name"], native, data["options"])
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if stored.core != core:
        raise ConfigError(f"{path}: it holds {stored.core}'s facts, not {core}'s")
    if dump_core(stored) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept the core again")
    return stored

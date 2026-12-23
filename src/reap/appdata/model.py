"""Each model's stored facts, reap/data/models/<profile>.json (docs/topics/scanning.md#the-facts): its controller's and
its screens', either of them null until it has been read."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reap.appdata.common import _json, _record, _text_field, _write_atomic
from reap.appdata.controller import Controller, controller_from, controller_lines
from reap.appdata.screen import ScreenFacts, screen_from, screen_lines
from reap.errors import ConfigError

MODEL_FORMAT = 1


@dataclass(frozen=True)
class StoredModel:
    """One models file: the built-in model profile the facts belong to, and its two blocks. load_builtin attaches each
    block that isn't None to that profile."""

    profile: str
    controller: Controller | None
    screen: ScreenFacts | None

    def __post_init__(self) -> None:
        _text_field("profile", self.profile)
        if self.controller is None and self.screen is None:
            raise ValueError("holds neither controller nor screen facts")

    def probed_on(self) -> list[str]:
        """The model string of the device each block was read from."""
        return [block.probed.model for block in (self.controller, self.screen) if block is not None]


def model_from(data: Any) -> StoredModel:
    """A models file's facts from its JSON. A ValueError names the field that's wrong, by its path in the file."""
    if isinstance(data, dict) and data.get("format", MODEL_FORMAT) != MODEL_FORMAT:
        raise ValueError(f"format {data['format']!r} isn't {MODEL_FORMAT}; accept it again")
    _record(data, "", ("format", "profile", "controller", "screen"))
    blocks: dict[str, Any] = {}
    for name, read in (("controller", lambda block: controller_from(block, profile=data["profile"])), ("screen", screen_from)):
        try:
            blocks[name] = None if data[name] is None else read(data[name])
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from None
    return StoredModel(data["profile"], **blocks)


def dump_model(model: StoredModel) -> str:
    """The facts as data/models/<profile>.json holds them, in a fixed order with one slot and one screen per line, so
    that a diff shows exactly what changed."""
    lines = ["{", f'  "format": {MODEL_FORMAT},', f'  "profile": {_json(model.profile)},']
    for name, block, end in (
        ("controller", model.controller and controller_lines(model.controller), ","),
        ("screen", model.screen and screen_lines(model.screen), ""),
    ):
        first, *rest = block or ["null"]
        lines += [f"  {_json(name)}: {first}", *(f"  {line}" for line in rest)]
        lines[-1] += end
    return "\n".join([*lines, "}"]) + "\n"


def save_model(models_dir: Path, model: StoredModel) -> None:
    _write_atomic(Path(models_dir) / f"{model.profile}.json", dump_model(model))


def load_model(models_dir: Path, profile: str) -> StoredModel | None:
    """The facts in <models_dir>/<profile>.json, or None when there's no such file. The profile they belong to is the
    one the file names, so a probe session's facts.json reads as load_model(folder, "facts"). A file that isn't exactly
    what dump_model writes for its facts is refused, as load_stored refuses a hand-edited stored scan."""
    path = Path(models_dir) / f"{profile}.json"
    if not path.exists():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, ValueError) as exc:
        raise ConfigError(f"{path}: not readable JSON ({exc})") from exc
    try:
        model = model_from(data)
    except ValueError as exc:
        raise ConfigError(f"{path}: {exc}") from exc
    if dump_model(model) != text:
        raise ConfigError(f"{path}: not exactly what accept writes, so it was edited by hand; accept it again")
    return model

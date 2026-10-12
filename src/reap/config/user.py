"""Reads the user's config.yaml (docs/topics/configuration.md)."""

from __future__ import annotations

from pathlib import Path

import yaml

from reap.config.validate import validate_layer
from reap.errors import ConfigError


class _Loader(yaml.SafeLoader):
    """YAML 1.1 reads `00123456` as an octal number; this keeps it as written, so such a serial still matches."""


def _int_or_text(loader: _Loader, node: yaml.ScalarNode) -> int | str:
    text = loader.construct_scalar(node)
    if len(text) > 1 and text[0] == "0" and text[1].isdigit():
        return text
    return loader.construct_yaml_int(node)


_Loader.add_constructor("tag:yaml.org,2002:int", _int_or_text)


def load_user(path: Path, system_ids: set[str]) -> dict:
    if not path.exists():
        return {}
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: not valid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: the top level must be a map of settings")
    validate_layer(data, str(path), user=True, system_ids=system_ids)
    return data

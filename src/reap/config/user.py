"""Reads the user's config.yaml (docs/topics/configuration.md)."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import yaml

from reap.appdata import Apps, Setting
from reap.config.validate import validate_layer
from reap.errors import ConfigError


class _Loader(yaml.SafeLoader):
    """Two changes to plain YAML loading.

    - YAML 1.1 reads `00123456` as an octal number; this keeps it as written, so such a serial still matches.
    - A key written twice in one map is an error. Plain loading keeps the last one and silently drops the rest.
    """

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        seen = set()
        for key_node, _value_node in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = self.construct_object(key_node, deep=deep)
            try:
                if key in seen:
                    raise yaml.constructor.ConstructorError(
                        None, None, f"`{key}` appears twice in the same map", key_node.start_mark
                    )
                seen.add(key)
            except TypeError:
                continue  # an unhashable key; the base class reports it
        return super().construct_mapping(node, deep=deep)


def _int_or_text(loader: _Loader, node: yaml.ScalarNode) -> int | str:
    text = loader.construct_scalar(node)
    if len(text) > 1 and text[0] == "0" and text[1].isdigit():
        return text
    return loader.construct_yaml_int(node)


_Loader.add_constructor("tag:yaml.org,2002:int", _int_or_text)


def load_user(
    path: Path,
    system_ids: set[str],
    *,
    system_sets: Iterable[str] | None = None,
    settings: dict[str, Setting] | None = None,
    apps: Apps | None = None,
) -> dict:
    """Your config.yaml, checked against the names of the system sets (None means any name), and `settings` and `apps`
    (None means the shipped ones); {} when there is none."""
    if not path.exists():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ConfigError(f"{path}: not UTF-8 text; save it as UTF-8") from exc
    except OSError as exc:
        raise ConfigError(f"{path}: can't read it: {exc.strerror or exc}") from exc
    try:
        data = yaml.load(text, Loader=_Loader)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: not valid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: the top level must be a map of settings")
    validate_layer(data, str(path), user=True, system_ids=system_ids, system_sets=system_sets, settings=settings, apps=apps)
    return data

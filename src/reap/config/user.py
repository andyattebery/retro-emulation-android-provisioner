"""Reads the user's config.yaml (docs/topics/configuration.md)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

import yaml

from reap.appdata import Apps, Setting
from reap.config.validate import validate_layer
from reap.errors import ConfigError


_TWICE = "a key appears twice in the same map"
_LINES = "a value goes on over more than one line; quote it, or mend the indent of the line after"


def over_lines(node: yaml.Node) -> bool:
    """Whether a value without quotes goes on over more than one line: YAML joins them, so a line indented too far, a password's say, becomes
    the end of the value above it."""
    return isinstance(node, yaml.ScalarNode) and node.style is None and node.start_mark.line != node.end_mark.line


class _Loader(yaml.SafeLoader):
    """Four changes to plain YAML loading.

    - YAML 1.1 reads `00123456` as an octal number; this keeps it as written, so such a serial still matches.
    - A key written twice in one map is an error. Plain loading keeps the last one and silently drops the rest.
    - A value without quotes that goes on over more than one line is an error: YAML joins the lines.
    - A value YAML can't make what it looks like (`2026-02-30`, or a tag's own) is an error of YAML's with its place, like any other.
    """

    def construct_object(self, node: yaml.Node, deep: bool = False) -> Any:
        if over_lines(node):
            raise yaml.constructor.ConstructorError(None, None, _LINES, node.start_mark)
        try:
            return super().construct_object(node, deep=deep)
        except (ValueError, TypeError, AttributeError, LookupError, OverflowError):
            raise yaml.constructor.ConstructorError(None, None, None, node.start_mark) from None

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        seen = set()
        for key_node, _value_node in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = self.construct_object(key_node, deep=deep)
            try:
                if key in seen:
                    raise yaml.constructor.ConstructorError(
                        None, None, _TWICE, key_node.start_mark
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


def read_text(path: Path) -> str:
    """A file of yours. A ConfigError says what is wrong with it."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ConfigError(f"{path}: not UTF-8 text; save it as UTF-8") from None
    except OSError as exc:
        raise ConfigError(f"{path}: can't read it: {exc.strerror or exc}") from exc


def yaml_place(exc: yaml.YAMLError, text: str) -> str:
    """Where in `text` YAML stopped, and never what is there: a password may be on the line, and YAML's own message quotes it."""
    mark = getattr(exc, "problem_mark", None) or getattr(exc, "context_mark", None)
    if mark is not None:
        return f"line {mark.line + 1}, column {mark.column + 1}"
    before = text[: getattr(exc, "position", 0)]  # a character YAML takes nowhere: it gives only how far in that is
    return f"line {before.count(chr(10)) + 1}, column {len(before) - before.rfind(chr(10))}"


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
    text = read_text(path)
    try:
        data = yaml.load(text, Loader=_Loader)
    except yaml.YAMLError as exc:
        problem = getattr(exc, "problem", None)
        what = f"{problem}: " if problem in (_TWICE, _LINES) else ""  # reap's own words; YAML's quote the file
        raise ConfigError(f"{path}: not valid YAML: {what}{yaml_place(exc, text)}") from None
    except RecursionError:
        raise ConfigError(f"{path}: not valid YAML: nested too deeply") from None
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: the top level must be a map of settings")
    validate_layer(data, str(path), user=True, system_ids=system_ids, system_sets=system_sets, settings=settings, apps=apps)
    return data

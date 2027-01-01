"""A frontend's themes (docs/topics/scanning.md#themes): what its stored scan says of them, what one theme declares in its
`capabilities.xml`, and the form of a config's `apps.<app>.theme`.

One reader serves both the scanner, for the themes in the frontend's source, and the settings step, for one on a device. It
takes the file as the frontend's own parser does, which is more forgiving than Python's."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fnmatch import fnmatchcase
from typing import Any

from reap.appdata.common import _QUOTE_IT, _built, _json, _lines, _record, _text_field

THEME_CHOICES = ("variant", "color_scheme", "font_size", "aspect_ratio", "transitions")  # of a theme, each by its name in a config
AUTOMATIC = "automatic"  # the frontend's word for working a choice out itself
_WORDS = ("own_transitions", "view_changes", "font_sizes", "aspect_ratios")
_EVERY_VARIANT = "all"  # the name a theme's files give every variant at once, so no variant has it

_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_DECLARATION = re.compile(r"\s*<\?xml.*?\?>", re.DOTALL)
_BARE_AMPERSAND = re.compile(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9A-Fa-f]+);)")


class UnreadableTheme(ValueError):
    """A theme's `capabilities.xml` that says nothing reap can go by, with why."""


@dataclass(frozen=True)
class ThemeChoice:
    """A variant or a transition profile: its name, and whether a person may choose it. The frontend goes to one that isn't
    `selectable` by itself, as for a game with no media."""

    name: str
    selectable: bool = True

    def __post_init__(self) -> None:
        _text_field("name", self.name)
        if not isinstance(self.selectable, bool):
            raise ValueError(f"selectable is true or false, not {self.selectable!r}")


def _names(field: str, names: Any) -> tuple[str, ...]:
    got = tuple(names)
    if not all(isinstance(name, str) and name for name in got) or len(set(got)) != len(got):
        raise ValueError(f"{field} is a list of names, none twice, not {list(got)!r}")
    return got


@dataclass(frozen=True)
class ThemeWords:
    """The names a frontend knows in a theme's `capabilities.xml`, whatever theme it is: the transitions that are its own, the
    `view_changes` a transition profile animates, and the font sizes and aspect ratios. It passes over any other there."""

    own_transitions: tuple[str, ...]
    view_changes: tuple[str, ...]
    font_sizes: tuple[str, ...]
    aspect_ratios: tuple[str, ...]

    def __post_init__(self) -> None:
        for field in _WORDS:
            names = _names(field, getattr(self, field))
            if not names:
                raise ValueError(f"{field} lists at least one name")
            object.__setattr__(self, field, names)


@dataclass(frozen=True)
class Theme:
    """What one theme declares. `suppressed_transitions` are those of the frontend's own it switches off."""

    variants: tuple[ThemeChoice, ...] = ()
    color_schemes: tuple[str, ...] = ()
    font_sizes: tuple[str, ...] = ()
    aspect_ratios: tuple[str, ...] = ()
    transitions: tuple[ThemeChoice, ...] = ()
    suppressed_transitions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for field in ("color_schemes", "font_sizes", "aspect_ratios", "suppressed_transitions"):
            object.__setattr__(self, field, _names(field, getattr(self, field)))
        for field in ("variants", "transitions"):
            object.__setattr__(self, field, tuple(getattr(self, field)))
            _names(field, (each.name for each in getattr(self, field)))

    def takes(self, choice: str, words: ThemeWords) -> tuple[str, ...]:
        """The names a person may give one of THEME_CHOICES."""
        if choice == "transitions":
            own = tuple(name for name in words.own_transitions if name not in self.suppressed_transitions)
            return (AUTOMATIC, *(each.name for each in self.transitions if each.selectable), *own)
        if choice == "variant":
            return tuple(each.name for each in self.variants if each.selectable)
        if choice == "aspect_ratio":  # the frontend has nothing to work out for a theme that declares none
            return (AUTOMATIC, *self.aspect_ratios) if self.aspect_ratios else ()
        return {"color_scheme": self.color_schemes, "font_size": self.font_sizes}[choice]

    def holds_back(self, choice: str, name: str) -> bool:
        """Whether the theme has `name` for `choice` and marks it as not selectable."""
        listed = {"variant": self.variants, "transitions": self.transitions}.get(choice, ())
        return any(each.name == name and not each.selectable for each in listed)


@dataclass(frozen=True)
class Themes:
    """What a frontend's source says of its themes: the one it `fallback`s to, and saves, when the one it is set to isn't there;
    the folder names `passed_over` as no theme, `*` standing for any text; the `words` it knows in a theme's file; the address of
    its theme `list_`; and each theme in the source, by its folder's name."""

    fallback: str
    passed_over: tuple[str, ...]
    words: ThemeWords
    list_: str
    bundled: dict[str, Theme]

    def __post_init__(self) -> None:
        _text_field("fallback", self.fallback)
        _text_field("list", self.list_)
        object.__setattr__(self, "passed_over", _names("passed_over", self.passed_over))
        if self.fallback not in self.bundled:
            raise ValueError(f"fallback {self.fallback} isn't one of the themes in bundled")

    def passes_over(self, name: str) -> bool:
        """Whether the frontend takes a folder of this name for no theme, in any case."""
        return any(fnmatchcase(name.casefold(), pattern.casefold()) for pattern in self.passed_over)


# --- the JSON forms ------------------------------------------------------------------------------------

_THEME_FIELDS = ("variants", "color_schemes", "font_sizes", "aspect_ratios", "transitions", "suppressed_transitions")
_THEMES_FIELDS = ("fallback", "passed_over", *_WORDS, "list", "bundled")


def theme_json(theme: Theme) -> dict[str, Any]:
    def form(field: str) -> list[Any]:
        value = getattr(theme, field)
        return [{"name": each.name, "selectable": each.selectable} for each in value] if field in ("variants", "transitions") else list(value)

    return {field: form(field) for field in _THEME_FIELDS}


def themes_json(themes: Themes) -> dict[str, Any]:
    """Every field but `bundled`, whose themes the stored scan lists one per line."""
    words = {field: list(getattr(themes.words, field)) for field in _WORDS}
    return {"fallback": themes.fallback, "passed_over": list(themes.passed_over), **words, "list": themes.list_}


def dump_themes(themes: Themes) -> list[str]:
    """The stored scan's lines for its `themes`: a field per line, and each theme in the source on its own."""
    fields = [f"    {_json(name)}: {_json(value)}," for name, value in themes_json(themes).items()]
    bundled = [f"{_json(name)}: {_json(theme_json(theme))}" for name, theme in sorted(themes.bundled.items())]
    return ['  "themes": {', *fields, '    "bundled": {', *_lines(bundled, "      "), "    }", "  },"]


def _theme_from(data: Any, path: str) -> Theme:
    _record(data, path, _THEME_FIELDS)
    choices = {
        field: tuple(ThemeChoice(**_record(each, f"{path}.{field}", ("name", "selectable"))) for each in data[field]) for field in ("variants", "transitions")
    }
    return _built(path, Theme, **{**data, **choices})


def themes_from(data: Any) -> Themes:
    _record(data, "themes", _THEMES_FIELDS)
    bundled = {name: _theme_from(theme, f"themes.bundled.{name}") for name, theme in data["bundled"].items()}
    words = _built("themes", ThemeWords, *(data[field] for field in _WORDS))
    return _built("themes", Themes, data["fallback"], data["passed_over"], words, data["list"], bundled)


# --- capabilities.xml ----------------------------------------------------------------------------------


def _selectable(entry: ET.Element, unsaid: bool) -> bool:
    """As the frontend reads `<selectable>`: by its first character, and `unsaid` where the entry has none."""
    said = entry.findtext("selectable")
    return unsaid if said is None else said[:1] not in tuple("0fFnN")


def _once(names: list[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(name for name in names if name))


def _choices(entries: list[ET.Element], but: tuple[str, ...], unsaid: bool) -> tuple[ThemeChoice, ...]:
    """Each named entry once, the first of a name, but for the names in `but`. `unsaid` is whether one that doesn't say may be chosen."""
    got: dict[str, ThemeChoice] = {}
    for entry in entries:
        name = entry.get("name") or ""
        if name and name not in but:
            got.setdefault(name, ThemeChoice(name, _selectable(entry, unsaid)))
    return tuple(got.values())


def read_capabilities(text: str, words: ThemeWords) -> Theme:
    """What a theme declares, from its `capabilities.xml`, without what the frontend passes over there: an entry with no name, a
    second one of a name, a variant called `all`, a font size or an aspect ratio it doesn't know, and a transition profile that has
    the name of one of its own or animates none of its view changes. A file with nothing in it is a theme with no choices.
    UnreadableTheme for one the frontend could read nothing from."""
    plain = _BARE_AMPERSAND.sub("&amp;", _COMMENT.sub("", text)).strip()  # a `--` in a comment and a bare `&` are fine to the frontend
    if not _DECLARATION.sub("", plain).strip():
        return Theme()
    try:
        root = ET.fromstring(plain)
    except (ET.ParseError, ValueError) as exc:
        raise UnreadableTheme(f"not well-formed XML ({exc})") from exc
    if root.tag != "themeCapabilities":
        raise UnreadableTheme(f"its root is {root.tag}, not themeCapabilities")

    def texts(tag: str, known: tuple[str, ...]) -> tuple[str, ...]:
        return _once([entry.text for entry in root.findall(tag) if entry.text in known])

    changing = [entry for entry in root.findall("transitions") if any(entry.findtext(change) for change in words.view_changes)]
    suppressed = [entry.text or "" for entry in root.findall("suppressTransitionProfiles/entry")]
    return Theme(
        variants=_choices(root.findall("variant"), (_EVERY_VARIANT,), unsaid=False),
        color_schemes=_once([entry.get("name") or "" for entry in root.findall("colorScheme")]),
        font_sizes=texts("fontSize", words.font_sizes),
        aspect_ratios=texts("aspectRatio", words.aspect_ratios),
        transitions=_choices(changing, words.own_transitions, unsaid=True),
        suppressed_transitions=tuple(name for name in words.own_transitions if name in suppressed),
    )


# --- a config's `theme` block --------------------------------------------------------------------------


def theme_line(themes: Themes, key: str, value: Any) -> str | None:
    """What is wrong with one line of a config's `apps.<app>.theme` by its form, or None: each is text, and the theme's name is a
    folder's that the frontend takes for a theme. Whether the theme has a choice is for the theme on the device to say."""
    if not isinstance(value, str) or not value:
        return f"expected text, not {value!r}{_QUOTE_IT if isinstance(value, (bool, int, float)) else ''}"
    if key != "name":
        return None
    if "/" in value or value in (".", "..") or value != value.strip() or not value.isprintable():
        return f"expected the name of the theme's folder, such as {themes.fallback}, not a path"
    return "a folder of this name is passed over, so no theme can have it" if themes.passes_over(value) else None

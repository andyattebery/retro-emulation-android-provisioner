"""ARMSX2's own settings, for its scanner (reap.scan.apps.armsx2): the ones it keeps as one JSON text in its private
preferences, under `config.global`, and what its Renderer tab shows of them.

- config/Settings.kt: the settings classes, each property with its type and default, and `toJson`, which names each
  property as it is saved. `toGlobalJson` leaves out the names only a game has, and config/ConfigStore.kt saves its text;
- ui/settings/RendererTab.kt and RendererBackendSection.kt: the tab's rows. A row names its setting (`field = "fxaa"`)
  and changes it. The rest is what the app shows: the label, the values, and the sections it is in;
- ui/settingshub/SettingsScreen.kt: the settings' title and the tab's; i18n/I18n.kt: every label in English;
- bugreport/Scrubber.kt: the settings the app leaves out of its bug reports, where a new secret would be.

A setting on another tab has its type and default and nothing more, since only this tab is read. A property saved or a row
shown in a way these can't follow is a ScanError naming the file, and the line where there is one. So is a setting the tab
so much as mentions with no row for it, and a row that may not be there, but for other settings. LEFT names what is passed
over, with the reason."""

from __future__ import annotations

import re
import struct
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass

from reap.appdata import Key, key_item
from reap.errors import ScanError
from reap.scan.apps import android, kotlin
from reap.scan.apps.kotlin import Row

PKG = "platforms/android/app/src/main/java/com/armsx2/"
SETTINGS = PKG + "config/Settings.kt"
STORE = PKG + "config/ConfigStore.kt"
TAB = PKG + "ui/settings/RendererTab.kt"
BACKEND = PKG + "ui/settings/RendererBackendSection.kt"
HUB = PKG + "ui/settingshub/SettingsScreen.kt"
ENGLISH = PKG + "i18n/I18n.kt"
SCRUBBER = PKG + "bugreport/Scrubber.kt"
FILES = (SETTINGS, STORE, TAB, BACKEND, HUB, ENGLISH, SCRUBBER)
SAVED_AS = "config.global"  # the preferences key

# What this doesn't read, each with why: a setting of more than one value, by the name it is saved under; a row of the
# tab, by the name of its label, which still gives its setting the label; a part of the tab kept in another file, by its
# function.
LEFT = {
    "dev9EthHosts": "a list of network hosts",
    "shaderChainParams": "each shader preset's parameters",
    "renderer.upscale.customScale": "the slider of the choice Custom, for the setting of the row above it",
    "renderer.gsBackThread.label": "its choices come from a function of another tab",
    "renderer.portraitPosition.label": "a switch, shown as two choices",
    "renderer.landscapePosition.label": "a switch, shown as two choices",
    "renderer.upscaler.label": "its values are constants, in an order of their own",
    "renderer.trilinear.label": "its values start at -1",
    "renderer.anisotropic.label": "its values are numbers, in a list beside the labels",
    "renderer.overlayArt.label": "its choices are the overlays you have",
    "DriverManagerSection": "the Vulkan driver: those installed, and getting or removing one",
    "AngleDriverSection": "the OpenGL driver, the device's own or ANGLE",
    "ShaderChainSection": "the shader chain: its switch, preset, parameters and scale",
    "ShaderManagerSection": "getting shader packs, which sets nothing",
}
ROWS = frozenset({"ToggleRow", "IntSliderRow", "SegmentedRow", "SegmentedGridRow"})  # the app's widgets for a setting
# What the tab gives them by name.
ARGUMENTS = frozenset({
    "columns", "description", "field", "label", "max", "min", "onChange", "onReset", "options", "selectedIndex", "value",
    "valueFormatter",
})
# What else the tab calls by a name with a capital, or gives its settings to: what it draws with, classes, and two helpers.
# None shows a setting. A name that isn't here stops the scan, since what it draws might, or might be a title for the rows
# after it.
PLAIN = frozenset({
    "Action", "Box", "Column", "ControllerAutoScroll", "File", "OpenDocument", "OpenDocumentTree", "OutlinedButton",
    "Ps2Collected", "Ps2OverlayGetItems", "RoundedCornerShape", "Row", "SettingsDivider", "Spacer", "Text",
    "importTexturePack", "importTexturePackZip",
})
GIVEN = {"s", "state", "settings"}  # what the tab's functions call the settings
KINDS = {"Boolean": "bool", "Int": "int", "Float": "float", "String": "string"}
NO_DEFAULT = frozenset({"customAspectRatio"})  # its default is a sum the source works out, 16f / 9f, so the scan has none
SECRETS = frozenset({"localLinkRoomCode"})  # the code devices share to play together
NOT_SECRET = frozenset({"micDevice1", "micDevice2"})  # a microphone's name, which the bug reports leave out too
_SECRET_LIKE = re.compile(r"(?i:token|pass|secret|login|auth|credential|cookie|api_?key|stream_?key)|[Uu]ser")

_SAVED = re.compile(r"\bMainActivityRuntime\.prefs\.edit \{ putString\(KEY_GLOBAL, \w+\.toGlobalJson\(\)\.toString\(\)\) \}")
_CLASS = re.compile(r"^data class (\w+)\(", re.MULTILINE)
_PROPERTY = re.compile(r"val (\w+): (.+?)\s*=\s*(.+)", re.DOTALL)
_ENGLISH = re.compile(r"^val EN: Map<String, String> = BASE_EN \+ LSFG_EN$", re.MULTILINE)  # the second is frame generation's
_TABS = r"(?:\s*SettingsSection\([^()]*\),?)*"  # one flat list of tabs: a group in it would be a title above them
_TO_JSON = "fun toJson(): JSONObject = JSONObject().apply {"
_LESS = re.compile(r'\bfun toGlobalJson\(\): JSONObject = toJson\(\)\.apply \{ ((?:remove\("\w+"\)(?:; )?)+) \}(?!\s*[.?])')
_HELD = re.compile(r"(\w+(?:\.\w+)+)(?:\.toDouble\(\))?")
_ENTRY = re.compile(r'"([\w.]+)" to\s+(.+)', re.DOTALL)
_NAMED = re.compile(r'str\("([\w.]+)"\)')
_PRESETS = re.compile(r'(\w+)\.map \{ it\.label \}(?: \+ str\("[\w.]+"\))?')  # and a choice with no value of its own
_PRESET = re.compile(r'\w+\((-?\d+(?:\.\d+)?f), ("[^"]*")\)')
_IF = re.compile(r"\b(?:if|for|while) ?\(")
_ELSE = re.compile(r"\s*\belse\s+")
_SPACE = re.compile(r"\s*")
_RETURN = re.compile(r"(?:^|[{};)]|\?:|->|\belse)[ \t]*(return)\b(?:@(\w+))?", re.MULTILINE)  # and what it leaves by name
_INNER = re.compile(r"\bfun \w+\(")  # a function declared inside another, which a return in it leaves
_BODY = re.compile(r"(?:: [^={\n]+)?\s*\{")


@dataclass(frozen=True)
class Setting:
    """A setting as it is saved: its type and default, the property that holds it with the object that holds that
    (`graphics`, `fxaa`), and where it is saved."""

    type: str
    default: str | None
    holder: str
    name: str
    at: str


def keys(read: Callable[[str], str], file: str, where: dict[str, str]) -> list[Key]:
    """The keys of `config.global` in the preferences file `file`, those the Renderer tab shows with their labels, their
    values and where in the app they are."""
    texts = {path: kotlin.code(read(path), path) for path in FILES}
    if f'const val KEY_GLOBAL = "{SAVED_AS}"' not in texts[STORE] or not _SAVED.search(texts[STORE]):
        raise ScanError(f"{STORE}: the settings aren't saved as toGlobalJson gives them, under {SAVED_AS}")
    settings = _settings(texts[SETTINGS])
    if missing := SECRETS - set(settings):
        raise ScanError(f"{SETTINGS}: no longer saves {', '.join(sorted(missing))}, which the scanner keeps secret")
    withheld = kotlin.items(kotlin.declared(texts[SCRUBBER], "DROPPED_SETTINGS", SCRUBBER), SCRUBBER, "setOf")
    if withheld is None:
        raise ScanError(f"{SCRUBBER}: what the bug reports leave out isn't a list this scanner reads")
    if unknown := {*withheld} - {f'"{name}"' for name in SECRETS | NOT_SECRET}:
        line = kotlin.line(texts[SCRUBBER], texts[SCRUBBER].index("val DROPPED_SETTINGS"))
        raise ScanError(f"{SCRUBBER}:{line}: the bug reports leave out {', '.join(sorted(unknown))}, and the scanner doesn't say whether it is a secret")
    rows = _Tab(texts, settings).rows()
    found = []
    for name, setting in settings.items():
        if setting.type != "bool" and name not in SECRETS and _SECRET_LIKE.search(name):
            raise ScanError(f"{setting.at}: {name} is named like a secret, and the scanner doesn't say whether it is one")
        key, row = Key(file, (SAVED_AS, name), setting.type, setting.default, secret=name in SECRETS), rows.get(name)
        where[key_item(file, key.key)] = f"{setting.at}, {row.at}" if row else setting.at
        found.append(row.describe(key) if row else key)
    return found


# --- the settings ---------------------------------------------------------------------------------------


def _settings(text: str) -> dict[str, Setting]:
    """Each setting `config.global` holds, by the name it is saved under."""
    classes = {}
    for match in _CLASS.finditer(text):
        properties = (_PROPERTY.fullmatch(part) for part in kotlin.split(text[match.end() : kotlin.close(text, match.end() - 1, SETTINGS) - 1], SETTINGS))
        classes[match[1]] = {found[1]: (found[2], found[3]) for found in properties if found}
    constants = android.constant_values(text)
    less = _LESS.search(text)
    if less is None:
        raise ScanError(f"{SETTINGS}: toGlobalJson isn't toJson with names taken out")
    left = {*re.findall(r'"(\w+)"', less[1]), *LEFT}
    settings: dict[str, Setting] = {}
    for name, value, at in _saved(text):
        if name in settings:
            raise ScanError(f"{at}: {name} is saved twice")
        if name in left:
            continue
        held = _HELD.fullmatch(value)
        kind, default = "Settings", "Settings()"
        steps = held[1].split(".") if held else [""]
        for step in steps:  # a group given a value of its own wouldn't have its class's defaults
            kind, default = classes.get(kind, {}).get(step, ("", "")) if default == f"{kind}()" else ("", "")
        if kind not in KINDS or (kind == "Float") != value.endswith(".toDouble()"):  # what _default says of a Float needs it
            raise ScanError(f"{at}: {name} is saved from {value}, which this scanner doesn't read")
        given = _default(kind, default, constants)
        if given is None and name not in NO_DEFAULT:
            raise ScanError(f"{at}: {name}'s default is given in a way this scanner doesn't read: {default}")
        settings[name] = Setting(KINDS[kind], given, steps[-2], steps[-1], at)
    return settings


def _saved(text: str) -> Iterator[tuple[str, str, str]]:
    """Each name `toJson` saves, with what it saves there and where. It does nothing else, so a statement that isn't a
    `put` of a name is a scanner problem."""
    start = text.find(_TO_JSON)
    if start < 0:
        raise ScanError(f"{SETTINGS}: no {_TO_JSON}")
    at = start + len(_TO_JSON)
    end = kotlin.close(text, at - 1, SETTINGS) - 1
    if re.compile(r"\s*[.?]").match(text, end + 1):
        raise ScanError(f"{SETTINGS}:{kotlin.line(text, end)}: toJson goes on after its braces, in a way this scanner doesn't read")
    while at < end:
        if text[at].isspace():
            at += 1
            continue
        where = f"{SETTINGS}:{kotlin.line(text, at)}"
        puts = kotlin.calls(text, "put", SETTINGS, at, at + len("put("))
        name = kotlin.string(puts[0].argument("name", 0)) if puts else None
        if name is None:
            raise ScanError(f"{where}: toJson saves something this scanner doesn't read")
        yield name, puts[0].argument("value", 1), where
        at = puts[0].end


def _default(kind: str, given: str, constants: dict[str, str]) -> str | None:
    """A property's default as the JSON would hold it, or None where the source works it out. JSON holds a Float as the
    double it widens to, and a whole one without a point: 59.94f as 59.939998626708984, and 1.0f as 1."""
    constant = constants.get(given.removeprefix("Settings.")) if given.startswith("Settings.") else None
    if kind == "String":
        return kotlin.string(given) if constant is None else constant  # which has no quotes around it
    given = constant or given
    if kind != "Float":
        return given if re.fullmatch(r"true|false" if kind == "Boolean" else r"-?\d+", given) else None
    if not re.fullmatch(r"-?\d+(?:\.\d+)?f", given):
        return None
    number = struct.unpack("<f", struct.pack("<f", float(given[:-1])))[0]
    return str(int(number)) if number.is_integer() else repr(number)


# --- the Renderer tab -----------------------------------------------------------------------------------


class _Tab:
    """The Renderer tab, for what it shows of each setting. It is walked from `RendererTab` through each function of its two
    files it calls, so a row in one of them is under the titles its function is called under."""

    def __init__(self, texts: dict[str, str], settings: dict[str, Setting]) -> None:
        self.texts = texts
        self.settings, self.held = settings, {f"{setting.holder}.{setting.name}" for setting in settings.values()}
        entries = [_ENTRY.fullmatch(entry) for entry in kotlin.items(kotlin.declared(texts[ENGLISH], "BASE_EN", ENGLISH), ENGLISH, "mapOf") or [""]]
        if None in entries or not _ENGLISH.search(texts[ENGLISH]):
            raise ScanError(f"{ENGLISH}: the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another")
        self.english, self.given = {entry[1]: kotlin.string(entry[2]) for entry in entries}, Counter(entry[1] for entry in entries)
        self.functions = {path: kotlin.functions(texts[path], path) for path in (TAB, BACKEND)}
        self.found: dict[str, Row] = {}
        self.left: list[tuple[str, int, int]] = []  # the parts left with a reason

    def rows(self) -> dict[str, Row]:
        """The row of each setting the tab shows, by the name the setting is saved under."""
        tab = self._one(r"\bSettingsCategory\.(\w+) -> RendererTab\(", "the Renderer tab")
        title = self._one(r'\btitle = scopeGame\?\.title \?: (str\("[\w.]+"\))', "the settings' title")
        listed = rf'{_TABS}?\s*SettingsSection\(SettingsCategory\.{tab}, ("[\w.]+"), "[^"]*"\),?{_TABS}\s*'
        chip = self._one(rf"\bfun settingsSections\(\) = listOf\({listed}\)", "the Renderer tab's title, in one list of tabs,")
        self._walk("RendererTab", TAB, (self._label(title, HUB), self._label(f"str({chip})", HUB)))
        rowless = {setting.name: name for name, setting in self.settings.items() if name not in self.found}
        for path in (TAB, BACKEND):
            for index, mentioned in self._mentioned(path):
                if mentioned in rowless and not any(path == of and start <= index < end for of, start, end in self.left):
                    raise ScanError(f"{path}:{kotlin.line(self.texts[path], index)}: the tab mentions {mentioned}, and this scanner finds no row for {rowless[mentioned]}")
        return self.found

    def _mentioned(self, path: str) -> Iterator[tuple[int, str]]:
        """Each property the file reads (`.fxaa`) or changes (`copy(fxaa = it)`), with where."""
        yield from ((found.start(), found[1]) for found in re.finditer(r"\.(\w+)", self.texts[path]))
        yield from ((call.start, name) for call in kotlin.calls(self.texts[path], "copy", path) for name in call.named)

    def _one(self, pattern: str, what: str) -> str:
        found = re.findall(pattern, self.texts[HUB])
        if len(found) != 1:
            raise ScanError(f"{HUB}: {what} is there {len(found)} times, not once")
        return found[0]

    def _walk(self, function: str, caller: str, above: tuple[str, ...]) -> None:
        """Go through a function that the file `caller` calls: its own, or the other file's."""
        path = next((of for of in (caller, TAB, BACKEND) if function in self.functions[of]), None)
        if path is None:
            raise ScanError(f"{TAB}: no {function}")
        text, (start, end) = self.texts[path], self.functions[path][function]
        calls, asked = kotlin.calls(text, r"\w+", path, start, end), self._asked(path, start, end)
        sections: list[tuple[int, int, str]] = []
        for call in calls:
            if not call.name[0].isupper() and not GIVEN & {*call.positional, *call.named.values()}:
                continue
            at = f"{path}:{kotlin.line(text, call.start)}"
            titles = above + tuple(title for first, last, title in sections if first < call.start < last)
            rows = len(self.found)
            if call.name == "CollapsibleSection" and call.block:
                self._given(call, frozenset({"title", "initiallyExpanded"}), 1, "a section", at)
                sections.append((*call.block, self._label(call.argument("title", 0), at)))
            elif any(call.name in of for of in self.functions.values()):
                self._walk(call.name, path, titles)
            elif call.name in ROWS:
                self._row(call, path, titles, at)
            elif call.name in LEFT:
                self.left.append((path, call.start, call.end))
            elif call.name not in PLAIN:
                raise ScanError(f"{at}: the Renderer tab shows {call.name}, which this scanner doesn't read")
            if len(self.found) > rows and (doubt := self._doubt(call, calls, asked, path, function)):
                raise ScanError(f"{at}: {call.name} may not be there: {doubt}")

    def _asked(self, path: str, start: int, end: int) -> dict[int, str]:
        """What has to be so for what stands in each `if` or loop of a function, or in an `else`: the condition, by where the
        braces open or, where there are none, where the one thing in it starts."""
        text = self.texts[path]
        asked = {found.end(): "an else" for found in _ELSE.finditer(text, start, end)}  # of an `if` without braces
        for found in _IF.finditer(text, start, end):
            closed = kotlin.close(text, found.end() - 1, path)
            both = asked.get(found.start()), " ".join(text[found.end() : closed - 1].split())  # an `else if` rests on two
            then = _SPACE.match(text, closed).end()
            asked[then] = " && ".join(filter(None, both))
            if text[then] == "{" and (other := _ELSE.match(text, kotlin.close(text, then, path))):
                asked[other.end()] = asked[then]
        return asked

    def _doubt(self, call: kotlin.Call, calls: list[kotlin.Call], asked: dict[int, str], path: str, function: str) -> str | None:
        """Why a row, or a part of the tab with one, may not be there. It may stand in its function, in a section, in the parts
        the tab is drawn with (PLAIN) and in an `if` about a setting, and in nothing else; and nothing before it may leave any
        of them. What shows while another setting is on counts as shown. What only a game's own settings show, or a debug
        build, may never be there."""
        text, (start, _end) = self.texts[path], self.functions[path][function]
        blocks = {part.block[0]: part for part in calls if part.block and part.name in {"CollapsibleSection", *PLAIN}}
        opened = kotlin.around(text, call.start, path, start + 1)
        parts = [blocks[index] for index in opened if index in blocks]
        for index in [index for index in opened if index not in blocks] + [part.start for part in (*parts, call)]:
            if index in asked and not self._about_settings(asked[index], path, frozenset()):
                return f"it rests on {asked[index]}"
            if index not in asked and text[index] in "([{":
                return f"it is in the {text[index]} of line {kotlin.line(text, index)}, which this scanner doesn't read"
        inner = [(found.start(), kotlin.close(text, body.end() - 1, path)) for found in _INNER.finditer(text, start, call.start)
                 if (body := _BODY.match(text, kotlin.close(text, found.end() - 1, path)))]
        for found in _RETURN.finditer(text, start, call.start):
            index, left = found.start(1), found[2] or function
            whole = left == function and not any(first < index < last for first, last in inner)
            if whole or any(left == part.name and part.block[0] < index for part in parts):
                return f"the return of line {kotlin.line(text, index)} may come before it"
        return None

    def _about_settings(self, condition: str, path: str, seen: frozenset[str]) -> bool:
        """Whether each part of a condition names a setting (`graphics.fxaa`), itself or through a `val`."""
        if condition.startswith("remember("):  # a `val`, whose keys only say when to work it out again
            condition = condition[kotlin.close(condition, len("remember"), path) :]
        return all(
            self.held & {*re.findall(r"(?=\b(\w+\.\w+))", part)}
            or any(self._about_settings(kotlin.declared(self.texts[path], name, path), path, seen | {name}) for name in {*re.findall(r"(?<![\w.])[a-z]\w*", part)} - seen)
            for part in re.split(r"&&|\|\||\band\b|\bor\b", condition)
        )

    def _row(self, call: kotlin.Call, path: str, titles: tuple[str, ...], at: str) -> None:
        """Read one row. The setting it names has to be the one it changes: the name is for the app's own marks, and what a
        row changes is what counts."""
        name = kotlin.string(call.named.get("field", "")) or ""
        setting = self.settings.get(name)
        written = self.texts[path][call.start : call.end]
        change = rf"\b{setting.holder}\.copy\({setting.name} = " if setting else ""
        if setting is None or not re.search(change, written):
            raise ScanError(f"{at}: a row whose setting isn't the one it names, {name or 'none'}")
        self._given(call, ARGUMENTS, 2, f"{name}'s row", at)  # a switch has two by their place
        label = call.argument("label", 0)
        named = _NAMED.fullmatch(label)
        left = named is not None and named[1] in LEFT
        if call.name == "ToggleRow" and not left:  # `!it` would turn its label around
            shown = re.fullmatch(rf"\w+\.{setting.holder}\.{setting.name}", call.argument("value", 1))
            if not shown or not re.search(change + r"it\)", written):
                raise ScanError(f"{at}: a switch that shows or saves something other than {name} itself")
        if name in self.found:
            if left:
                return
            raise ScanError(f"{at}: a second row for {name}, after {self.found[name].at}")
        values = self._values(call, path, setting, written, at) if call.name.startswith("Segmented") and not left else None
        self.found[name] = Row(self._label(label, at), titles, values, at)

    def _given(self, call: kotlin.Call, known: frozenset[str], places: int, what: str, at: str) -> None:
        """Refuse an argument that isn't known: it might hide a value, or all that is in the call."""
        if more := {*call.named} - known | {*filter(None, call.positional[places:])}:
            raise ScanError(f"{at}: {what} is given {', '.join(sorted(more))}, which this scanner doesn't read")

    def _label(self, expression: str, at: str) -> str:
        """What the app shows for `str("…")` in English."""
        named = _NAMED.fullmatch(expression)
        if named and self.given[named[1]] > 1:
            line = kotlin.line(self.texts[ENGLISH], self.texts[ENGLISH].index(f'"{named[1]}" to'))
            raise ScanError(f"{ENGLISH}:{line}: {named[1]} has more than one text")
        label = self.english.get(named[1]) if named else None
        if label is None:
            raise ScanError(f"{at}: a label this scanner doesn't read: {expression or 'none'}")
        return label

    def _option(self, expression: str, at: str) -> str:
        """A choice's label, which may be a text of its own (`"4:3"`), but not the name of one of the app's."""
        text = kotlin.string(expression)
        return self._label(expression, at) if text is None or text in self.english else text

    def _values(self, call: kotlin.Call, path: str, setting: Setting, written: str, at: str) -> tuple[tuple[str, str], ...]:
        """A choice's values, as they are saved, each with its label. The row shows labels, and saves the place of the one
        picked, or what is at that place in a list beside them, or the number a preset holds with its label."""
        text, held = self.texts[path], rf"\w+\.{setting.holder}\.{setting.name}"
        options, selected = call.argument("options", 1), call.argument("selectedIndex", 2)
        changes = [copy.named[setting.name] for copy in kotlin.calls(text, "copy", path, call.start, call.end) if setting.name in copy.named]
        saves = changes[0] if len(changes) == 1 else ""
        if saves.isidentifier():  # or what the row gave that name first
            saves = kotlin.declared(written, saves, path) or saves
        shown = kotlin.items(options, path)
        if shown:
            labels = [self._option(option, at) for option in shown]
            if saves == "it" and re.fullmatch(rf"{held}\.coerceIn\(0, {len(labels) - 1}\)", selected):
                return tuple((str(place), label) for place, label in enumerate(labels))
            beside = re.fullmatch(rf"(\w+)\.indexOf\({held}\)\.coerceAtLeast\(0\)", selected)
            if beside and re.fullmatch(rf"{beside[1]}\[\w+\]", saves):
                saved = [kotlin.string(item) for item in kotlin.items(kotlin.declared(text, beside[1], path), path) or []]
                if len(saved) == len(labels) and None not in saved:
                    return tuple(zip(saved, labels))
        presets = _PRESETS.fullmatch(options)
        if presets and re.fullmatch(rf"{presets[1]}\[\w+\]\.value", saves):
            given = [_PRESET.fullmatch(item) for item in kotlin.items(kotlin.declared(text, presets[1], path), path) or []]
            if given and None not in given:
                return tuple((_default("Float", preset[1], {}), self._option(preset[2], at)) for preset in given)
        raise ScanError(f"{at}: the values of {setting.name} are given in a way this scanner doesn't read")

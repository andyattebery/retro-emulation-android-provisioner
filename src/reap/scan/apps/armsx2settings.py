"""ARMSX2's own settings, for its scanner (reap.scan.apps.armsx2): the ones it keeps as one JSON text in its private
preferences, under `config.global`, and what its Renderer tab shows of them.

- config/Settings.kt: the settings classes, each property with its type and default, and `toJson`, which names each
  property as it is saved. `toGlobalJson` leaves out the names only a game has, and config/ConfigStore.kt saves its text;
- ui/settings/RendererTab.kt and RendererBackendSection.kt: the tab's rows. A row names its setting (`field = "fxaa"`)
  and changes it. The rest is what the app shows: the label, the values, and the sections it is in;
- ui/settingshub/SettingsScreen.kt: the settings' title and the tab's; i18n/I18n.kt: every label in English.

A setting on another tab has its type and default and nothing more, since only this tab is read. A property saved or a row
shown in a way these can't follow is a ScanError naming the file and the line. So is a setting the tab so much as mentions
with no row for it. LEFT names what is passed over, with the reason."""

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
FILES = (SETTINGS, STORE, TAB, BACKEND, HUB, ENGLISH)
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
SECRETS = frozenset({"localLinkRoomCode"})  # the code devices share to play together; the app's bug reports leave it out
_SECRET_LIKE = re.compile(r"(?i:token|pass|secret|login|auth|credential|cookie|api_?key|stream_?key)|[Uu]ser")

_SAVED = re.compile(r"\bputString\(KEY_GLOBAL, \w+\.toGlobalJson\(\)\.toString\(\)\)")
_CLASS = re.compile(r"^data class (\w+)\(", re.MULTILINE)
_PROPERTY = re.compile(r"val (\w+): (.+?)\s*=\s*(.+)", re.DOTALL)
_ENGLISH = re.compile(r"^val EN: Map<String, String> = BASE_EN \+ LSFG_EN$", re.MULTILINE)  # the second is frame generation's
_TABS = r"(?:\s*SettingsSection\([^()]*\),?)*"  # one flat list of tabs: a group in it would be a title above them
_TO_JSON = "fun toJson(): JSONObject = JSONObject().apply {"
_LESS = re.compile(r'\bfun toGlobalJson\(\): JSONObject = toJson\(\)\.apply \{ ((?:remove\("\w+"\)(?:; )?)+) \}')
_HELD = re.compile(r"(\w+(?:\.\w+)+)(?:\.toDouble\(\))?")
_ENTRY = re.compile(r'^    "([\w.]+)" to "([^"\\$]*)",?[ ]*$', re.MULTILINE)
_GIVEN = re.compile(r'"([\w.]+)" to\b')
_NAMED = re.compile(r'str\("([\w.]+)"\)')
_MENTIONED = re.compile(r"(?<=\.)(?=(\w+)\.(\w+)\b)")  # `graphics.fxaa` in `s.graphics.fxaa`
_PRESETS = re.compile(r'(\w+)\.map \{ it\.label \}(?: \+ str\("[\w.]+"\))?')  # and a choice with no value of its own
_PRESET = re.compile(r'\w+\((-?\d+(?:\.\d+)?f), "([^"\\$]*)"\)')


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
    rows = _Tab(texts, settings).rows()
    found = []
    for name, setting in settings.items():
        if setting.type == "string" and name not in SECRETS and _SECRET_LIKE.search(name):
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
        self.settings = settings
        english = kotlin.declared(texts[ENGLISH], "BASE_EN", ENGLISH)
        self.english, self.given = dict(_ENTRY.findall(english)), Counter(_GIVEN.findall(english))
        if not _ENGLISH.search(texts[ENGLISH]):
            raise ScanError(f"{ENGLISH}: the English texts aren't BASE_EN and LSFG_EN, so a label may be another")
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
        held = {(setting.holder, setting.name): name for name, setting in self.settings.items()}
        for path in (TAB, BACKEND):  # a setting these files so much as mention has a row, since each shows its value
            for found in _MENTIONED.finditer(self.texts[path]):
                name = held.get((found[1], found[2]))
                if name and name not in self.found and not any(path == of and start <= found.start() < end for of, start, end in self.left):
                    raise ScanError(f"{path}:{kotlin.line(self.texts[path], found.start())}: {name} is a setting this scanner finds no row for")
        return self.found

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
        sections: list[tuple[int, int, str]] = []
        for call in kotlin.calls(text, r"\w+", path, start, end):
            if not call.name[0].isupper() and not GIVEN & {*call.positional, *call.named.values()}:
                continue
            at = f"{path}:{kotlin.line(text, call.start)}"
            titles = above + tuple(title for first, last, title in sections if first < call.start < last)
            if call.name == "CollapsibleSection" and call.block:
                sections.append((*call.block, self._label(call.argument("title", 0), at)))
            elif any(call.name in of for of in self.functions.values()):
                self._walk(call.name, path, titles)
            elif call.name in ROWS:
                self._row(call, path, titles, at)
            elif call.name in LEFT:
                self.left.append((path, call.start, call.end))
            elif call.name not in PLAIN:
                raise ScanError(f"{at}: the Renderer tab shows {call.name}, which this scanner doesn't read")

    def _row(self, call: kotlin.Call, path: str, titles: tuple[str, ...], at: str) -> None:
        """Read one row. The setting it names has to be the one it changes: the name is for the app's own marks, and what a
        row changes is what counts."""
        name = kotlin.string(call.named.get("field", "")) or ""
        setting = self.settings.get(name)
        written = self.texts[path][call.start : call.end]
        change = rf"\b{setting.holder}\.copy\({setting.name} = " if setting else ""
        if setting is None or not re.search(change, written):
            raise ScanError(f"{at}: a row whose setting isn't the one it names, {name or 'none'}")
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

    def _label(self, expression: str, at: str) -> str:
        """What the app shows for `str("…")` in English, or for a text."""
        named = _NAMED.fullmatch(expression)
        if named and self.given[named[1]] > 1:
            raise ScanError(f"{ENGLISH}: {named[1]} has more than one text")
        label = self.english.get(named[1]) if named else kotlin.string(expression)
        if label is None:
            raise ScanError(f"{at}: a label this scanner doesn't read: {expression or 'none'}")
        return label

    def _values(self, call: kotlin.Call, path: str, setting: Setting, written: str, at: str) -> tuple[tuple[str, str], ...]:
        """A choice's values, as they are saved, each with its label. The row shows labels, and saves the place of the one
        picked, or what is at that place in a list beside them, or the number a preset holds with its label."""
        text, held = self.texts[path], rf"\w+\.{setting.holder}\.{setting.name}"
        options, selected = call.argument("options", 1), call.argument("selectedIndex", 2)
        picked = re.search(rf"\.copy\({setting.name} = (\w+)\)", written)
        saves = (kotlin.declared(written, picked[1], path) or picked[1]) if picked else ""  # a name the row gives it first
        shown = kotlin.items(options, path)
        if shown:
            labels = [self._label(option, at) for option in shown]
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
                return tuple((_default("Float", preset[1], {}), preset[2]) for preset in given)
        raise ScanError(f"{at}: the values of {setting.name} are given in a way this scanner doesn't read")

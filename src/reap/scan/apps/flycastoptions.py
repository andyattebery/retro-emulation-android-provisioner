"""Reading Flycast's options from core/cfg/option.cpp and option.h, as an Android arm64 build takes them.

Every option is one `Option<T, per game>(name, default, section)`, alone, in an array, or in a class of its own in
option.h (the volume, the renderer). option.cpp is read whole, and option.h for its option classes and its extern
lines. A statement of another shape, a type, a default or an #if this reader doesn't know is a scanner problem, and so
is an #include among the options, and an option option.h declares and option.cpp doesn't define.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import NamedTuple

from reap.errors import ScanError
from reap.scan.apps.cpp import compiled_lines, find, strip_comment

Reader = Callable[[str], str]

OPTION_CPP = "core/cfg/option.cpp"
OPTION_H = "core/cfg/option.h"
TYPES_H = "core/types.h"
MAPLE_H = "core/hw/maple/maple_cfg.h"
GDB_H = "core/debug/gdb_server.h"
FILES = (OPTION_CPP, OPTION_H, TYPES_H, MAPLE_H, GDB_H)

# What an Android arm64 build defines, and every other name the two option files' #ifs may ask for.
DEFINED = frozenset({"__ANDROID__", "USE_OPENGL"})
KNOWN = DEFINED | {"LIBRETRO", "_WIN32", "__APPLE__", "TARGET_UWP", "VIDEO_ROUTING", "USE_OMX", "USE_LUA", "USE_DX9", "USE_DX11"}
CPU = "CPU_ARM64"
CPUS = frozenset({"CPU_X86", "CPU_X64", "CPU_ARM", "CPU_ARM64"})

STRING, LIST = "std::string", "std::vector<std::string>"
KINDS = {"bool": "bool", "int": "int", "int64_t": "int", "float": "float", STRING: "string", LIST: "string"}  # each C++ type, as the stored scan names it
ENUMS = {"RenderType": TYPES_H, "MapleDeviceType": MAPLE_H}
RENDERERS = frozenset({"OpenGL", "OpenGL_OIT", "Vulkan", "Vulkan_OIT"})  # Android's; the DirectX ones aren't built

_TOKEN = re.compile(r"defined\s*\(\s*(\w+)\s*\)|HOST_CPU\s*==\s*(\w+)|(\w+)")
_CONSTRUCTOR = re.compile(r'Option\(const std::string& name, T defaultValue = T\(\), const std::string& section = "(\w+)"\)')
_CLASS = re.compile(r"\bclass (\w+) : public Option<(\w+)>")
_EXTERN = re.compile(r"^extern\b.*?(\w+)\s*;$", re.MULTILINE)
_NAMESPACE = "namespace config {"
_ARRAY = re.compile(r"^std::array<.*>\s*(\w+)\s*\{(.*)\}$", re.DOTALL)
_ELEMENT = re.compile(r"Option<([\w:<>, ]+?)>\(")
_DECLARED = re.compile(r"^(?:Option<(.+?)>|(OptionString))\s+(\w+)\s*\((.*)\)$", re.DOTALL)
_MEMBER = re.compile(r"^(\w+Option)\s+(\w+)$")
_STRING_LITERAL = re.compile(r'^"([^"\\]*)"$')
_WHOLE = re.compile(r"^-?\d+$")
_MEBIBYTES = re.compile(r"^(\d+)_MB$")
_REAL = r"(\d+\.\d*)f?"
_RATIO = re.compile(rf"^{_REAL}(?:\s*/\s*{_REAL})?$")
_CALL = re.compile(r"^\w+\(\)$")
_ENUMERATOR = re.compile(r"^(\w+)(?:\s*=\s*(\d+))?\s*,?$")


class Option(NamedTuple):
    """One option: its section and name in emu.cfg, its C++ type, its default as emu.cfg would hold it (None when a
    function gives it), an enum's values with their labels, and the file and line that declare it."""

    section: str
    name: str
    type: str
    default: str | None
    values: tuple[tuple[str, str], ...] | None
    at: str


def _condition_in(file: str, defined: frozenset[str], known: frozenset[str]) -> Callable[[str, int], bool]:
    """Whether an Android arm64 build takes a #if in `file`. A name the scanner doesn't know is a scanner problem, so
    a new platform can't silently keep or drop a key."""

    def condition(expression: str, number: int) -> bool:
        def value(match: re.Match[str]) -> str:
            inside, cpu, bare = match.groups()
            name, names, holds = (cpu, CPUS, {CPU}) if cpu else (inside or bare, known, defined)
            if name not in names:
                raise ScanError(f"{file}:{number}: #if names {name}, which this scanner doesn't know")
            return str(name in holds)

        text = _TOKEN.sub(value, expression).replace("!", " not ").replace("&&", " and ").replace("||", " or ")
        tokens = text.replace("(", " ( ").replace(")", " ) ").split()
        if not tokens or any(token not in ("True", "False", "not", "and", "or", "(", ")") for token in tokens):
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}")
        try:
            return bool(eval(" ".join(tokens), {"__builtins__": {}}))  # only True, False, not, and, or and parentheses remain
        except SyntaxError as exc:
            raise ScanError(f"{file}:{number}: can't read #if {expression.strip()}") from exc

    return condition


def compiled(lines: list[str], file: str, defined: frozenset[str], known: frozenset[str]) -> list[str]:
    """A file's lines without their comments, each where the source has it, blank where a build that defines `defined`
    leaves it out."""
    out = [""] * len(lines)
    for number, line in compiled_lines(lines, 0, len(lines) - 1, _condition_in(file, defined, known), file):
        out[number - 1] = strip_comment(line).strip()
    return out


def _text(lines: list[str], file: str) -> str:
    """An option file's compiled text, so that a position's line is the newlines before it, plus one. A directive is
    blank; one among the options, such as an #include, could bring in more of them, so it's a scanner problem."""
    text = compiled(lines, file, DEFINED, KNOWN)
    inside = False
    for index, line in enumerate(text):
        if line.startswith("#"):
            if inside:
                raise ScanError(f"{file}:{index + 1}: {line} is among the options, and this scanner doesn't follow it")
            text[index] = ""
        inside = inside or line == _NAMESPACE
    return "\n".join(text)


def _line(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def _statements(text: str, start: int, end: int) -> list[tuple[int, str]]:
    """The statements between two positions, each with where it starts: text up to a `;` outside every parenthesis,
    brace and string."""
    out: list[tuple[int, str]] = []
    begin, depth, quoted = start, 0, False
    for position in range(start, end):
        char = text[position]
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "({":
            depth += 1
        elif not quoted and char in ")}":
            depth -= 1
        elif not quoted and char == ";" and depth == 0:
            out.append((begin, text[begin:position]))
            begin = position + 1
    if text[begin:end].strip():
        raise ScanError(f"{OPTION_CPP}:{_line(text, begin + _indent(text[begin:end]))}: a statement never ends")
    return [(at + _indent(statement), statement.strip()) for at, statement in out]


def _indent(text: str) -> int:
    return len(text) - len(text.lstrip())


def _arguments(text: str, where: str) -> list[str]:
    """A C++ argument list split at its commas outside strings and parentheses."""
    arguments, current, depth, quoted = [], "", 0, False
    for char in text:
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "()":
            depth += 1 if char == "(" else -1
        elif not quoted and char == "," and depth == 0:
            arguments.append(current.strip())
            current = ""
            continue
        current += char
    if quoted or depth:
        raise ScanError(f"{where}: can't read this option's arguments")
    return [*arguments, current.strip()]


def _call_end(text: str, start: int, where: str) -> int:
    """The index of the `)` that closes the call whose arguments start at `start`."""
    depth, quoted = 1, False
    for index in range(start, len(text)):
        char = text[index]
        if char == '"':
            quoted = not quoted
        elif not quoted and char in "()":
            depth += 1 if char == "(" else -1
            if depth == 0:
                return index
    raise ScanError(f"{where}: a call never closes")


def _enum(lines: list[str], name: str, file: str) -> dict[str, int]:
    """A C++ enum's enumerators and their numbers, a number left out counting on from the one before."""
    start = next((i for i, line in enumerate(lines) if re.match(rf"^enum (?:class )?{name}\b", line)), None)
    if start is None:
        raise ScanError(f"{file}: no enum {name}")
    values: dict[str, int] = {}
    following = 0
    for index in range(start + 1, len(lines)):
        text = strip_comment(lines[index]).strip()
        if text in ("", "{"):
            continue
        if text.startswith("}"):
            return values
        match = _ENUMERATOR.match(text)
        if match is None:
            raise ScanError(f"{file}:{index + 1}: can't read this line of enum {name}")
        following = int(match.group(2)) if match.group(2) is not None else following
        values[match.group(1)] = following
        following += 1
    raise ScanError(f"{file}: enum {name} never ends")


def read_options(read: Reader) -> dict[str, Option]:
    """Every option the build has, by its C++ name; an array's are `Name[0]` on."""
    lines = {path: read(path).splitlines() for path in FILES}
    header, source = _text(lines[OPTION_H], OPTION_H), _text(lines[OPTION_CPP], OPTION_CPP)
    section = _CONSTRUCTOR.search(header)
    if section is None:
        raise ScanError(f"{OPTION_H}: the Option constructor no longer reads (name, default, section = \"...\")")
    find(lines[OPTION_H], "using OptionString = Option<std::string>;", OPTION_H, "the string option")
    find(lines[OPTION_H], "saveInt(section, name, (int)value);", OPTION_H, "how an enum is written")
    find(lines[TYPES_H], 'operator""_MB', TYPES_H, "the size suffix")
    port = next((m.group(1) for line in lines[GDB_H] if (m := re.search(r"\bDEFAULT_PORT = (\d+);", line))), None)
    if port is None:
        raise ScanError(f"{GDB_H}: no DEFAULT_PORT")
    constants = {"debugger::DEFAULT_PORT": port}
    enums = {name: _enum(lines[file], name, file) for name, file in ENUMS.items()}
    unknown = [label for label in enums["RenderType"] if label not in RENDERERS and not label.startswith("DirectX")]
    if unknown:
        raise ScanError(f"{TYPES_H}: RenderType has {', '.join(unknown)}, and the scanner doesn't say whether Android builds it")

    def option(cpp_type: str, arguments: str, number: int, file: str) -> Option:
        at = f"{file}:{number}"
        base, _comma, per_game = cpp_type.partition(",")
        base = base.strip()
        if per_game.strip() not in ("", "false"):
            raise ScanError(f"{at}: an Option's second argument is {per_game.strip()}, not false")
        args = _arguments(arguments, at)
        literals = [_STRING_LITERAL.match(args[0]), _STRING_LITERAL.match(args[2]) if len(args) == 3 else None]
        if literals[0] is None or len(args) > 3 or (len(args) == 3 and literals[1] is None):
            raise ScanError(f"{at}: can't read this option's arguments")
        default = _default(base, args[1] if len(args) > 1 else None, constants, enums, at)
        return Option(literals[1].group(1) if literals[1] else section.group(1), literals[0].group(1), base, default, _values(enums.get(base)), at)

    classes: dict[str, Option] = {}
    for match in _CLASS.finditer(header):
        name, cpp_type = match.groups()
        head = f"{name}() : Option<{cpp_type}>("
        at = header.find(head)
        if at < 0:
            raise ScanError(f"{OPTION_H}: {name} no longer names its key in its constructor")
        begin, number = at + len(head), _line(header, at)
        classes[name] = option(cpp_type, header[begin : _call_end(header, begin, f"{OPTION_H}:{number}")], number, OPTION_H)

    options: dict[str, Option] = {}
    opening, closing = source.find(_NAMESPACE), source.rfind("}")
    if opening < 0 or source[closing + 1 :].strip():
        raise ScanError(f"{OPTION_CPP}: the options are no longer all in namespace config")
    for at, statement in _statements(source, opening + len(_NAMESPACE), closing):
        number = _line(source, at)
        if match := _MEMBER.match(statement):
            if match.group(1) not in classes:
                raise ScanError(f"{OPTION_CPP}:{number}: {match.group(1)} isn't an option class of {OPTION_H}")
            options[match.group(2)] = classes[match.group(1)]
        elif match := _ARRAY.match(statement):
            options.update(_elements(match.group(1), match.group(2), number + _line(statement, match.start(2)) - 1, option))
        elif match := _DECLARED.match(statement):
            options[match.group(3)] = option(match.group(1) or STRING, match.group(4), number, OPTION_CPP)
        else:
            raise ScanError(f"{OPTION_CPP}:{number}: can't read this statement: {statement.splitlines()[0]}")
    declared = set(_EXTERN.findall(header))
    defined = {name.partition("[")[0] for name in options}
    if declared != defined:
        raise ScanError(f"{OPTION_H} declares and {OPTION_CPP} defines different options: {', '.join(sorted(declared ^ defined))}")
    return options


def _elements(name: str, body: str, number: int, option: Callable[[str, str, int, str], Option]) -> dict[str, Option]:
    """The options of an array, `name[0]` on: every Option<T>(...) in its body, with only braces and commas between."""
    found: dict[str, Option] = {}
    position = 0
    rest = ""
    while match := _ELEMENT.search(body, position):
        rest += body[position : match.start()]
        end = _call_end(body, match.end(), f"{OPTION_CPP}:{number}")
        found[f"{name}[{len(found)}]"] = option(match.group(1), body[match.end() : end], number + _line(body, match.start()) - 1, OPTION_CPP)
        position = end + 1
    if (rest + body[position:]).strip("{}, \n") or not found:
        raise ScanError(f"{OPTION_CPP}:{number}: can't read the options of {name}")
    return found


def _default(cpp_type: str, expression: str | None, constants: dict[str, str], enums: dict[str, dict[str, int]], at: str) -> str | None:
    """A default as emu.cfg would hold it: yes or no, a whole number, a number of up to 7 digits, or the text; None
    when a function gives it. An option given none starts at its type's zero."""
    if cpp_type in enums:
        name = expression.rpartition("::")[2] if expression else None
        if name is not None and name not in enums[cpp_type]:
            raise ScanError(f"{at}: {expression} isn't a {cpp_type}")
        return str(enums[cpp_type][name]) if name is not None else "0"
    if cpp_type not in KINDS:
        raise ScanError(f"{at}: an option of type {cpp_type}, which this scanner doesn't know")
    if expression is None:
        return {"bool": "no", STRING: "", LIST: ""}.get(cpp_type, "0")
    if cpp_type == "bool" and expression in ("true", "false"):
        return "yes" if expression == "true" else "no"
    if cpp_type == STRING and (literal := _STRING_LITERAL.match(expression)):
        return literal.group(1)
    if cpp_type == "float" and (ratio := _RATIO.match(expression)):
        return f"{float(ratio.group(1)) / float(ratio.group(2) or 1):.7g}"
    if cpp_type in ("int", "int64_t"):
        if _WHOLE.match(expression):
            return expression
        if size := _MEBIBYTES.match(expression):
            return str(int(size.group(1)) * 1024 * 1024)
        if expression in constants:
            return constants[expression]
        if _CALL.match(expression):
            return None
    raise ScanError(f"{at}: can't read the default {expression}")


def _values(enum: dict[str, int] | None) -> tuple[tuple[str, str], ...] | None:
    """An enum's values as Flycast on Android has them: no Direct3D renderer, and no count of the devices."""
    if enum is None:
        return None
    kept = [(value, label) for label, value in enum.items() if not label.startswith("DirectX") and not label.endswith("_Count")]
    return tuple((str(value), label) for value, label in sorted(kept))

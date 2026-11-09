"""A libretro core's facts: its library_name, read from the core's source at the head of the branch the libretro
buildbot builds it from (docs/topics/scanning.md#cores).

RetroArch names a core's config, remap and options folders after the library_name the core sets in
retro_get_system_info, and only the core's source says what it is. One reader serves every core, driven by the core's
Spec: the file that holds retro_get_system_info, and where the name's value lives when the assignment doesn't spell it
out: a macro read from another file, or a value the build passes with -D. The Specs were seeded from the earlier
project's facts and checked against each repository. A file or a macro that has moved is a ScanError naming it, fixed
in the Spec (docs/topics/scanning.md#building-or-fixing-a-scanner).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from reap.appdata import StoredCore
from reap.errors import ScanError
from reap.scan.apps.cpp import find, strip_comment
from reap.scan.compare import Report
from reap.scan.gitcache import GitCache
from reap.scan.release import Release
from reap.scan.tree import Tree

FUNCTION = "retro_get_system_info"
_ASSIGNMENT = re.compile(r"library_name\s*=\s*(.+?)\s*;")
_TOKEN = re.compile(r'\s*(?:"([^"\\]*)"|([A-Za-z_]\w*))')  # a literal with no escape in it, or an identifier


@dataclass(frozen=True)
class Spec:
    """Where a core's library_name is read. `file` holds retro_get_system_info. `macro` is (file, regex), the regex
    with one group and searched with re.MULTILINE: it gives the name's value when the assignment's right-hand side is
    an identifier or a call, and beats a same-file #define, which a subset build may redefine (FBNeo's APP_TITLE).
    `defines` holds a value the build passes with -D (VICE's CORE_NAME); its source is the build recipe, as the
    branch's is."""

    repository: str
    branch: str
    file: str
    macro: tuple[str, str] | None = None
    defines: dict[str, str] = field(default_factory=dict)


# reap's 24 cores (defaults.yaml's). The branch is the one libretro-super's Android recipe builds; a5200 and picodrive
# aren't in that recipe, so theirs is the default branch, which their own CI builds for Android.
SPECS: dict[str, Spec] = {
    "a5200": Spec("https://github.com/libretro/a5200.git", "master", "libretro/libretro.c"),
    "bluemsx": Spec("https://github.com/libretro/blueMSX-libretro.git", "master", "libretro.c"),
    "fbneo": Spec(
        "https://github.com/libretro/FBNeo.git", "master", "src/burner/libretro/libretro.cpp",
        # libretro.cpp redefines APP_TITLE for a subset build; title.h's #ifdef FBNEO_DEBUG branch is the [DEBUG] one
        macro=("src/burner/title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"'),
    ),
    "gambatte": Spec("https://github.com/libretro/gambatte-libretro.git", "master", "libgambatte/libretro/libretro.cpp"),
    "genesis_plus_gx": Spec("https://github.com/libretro/Genesis-Plus-GX.git", "master", "libretro/libretro.c"),
    "handy": Spec("https://github.com/libretro/libretro-handy.git", "master", "libretro/libretro.cpp"),
    "mame2003_plus": Spec("https://github.com/libretro/mame2003-plus-libretro.git", "master", "src/mame2003/mame2003.c"),
    "mednafen_ngp": Spec("https://github.com/libretro/beetle-ngp-libretro.git", "master", "libretro.c"),
    "mednafen_pce_fast": Spec("https://github.com/libretro/beetle-pce-fast-libretro.git", "master", "libretro.c"),
    "mednafen_supergrafx": Spec("https://github.com/libretro/beetle-supergrafx-libretro.git", "master", "libretro.cpp"),
    "mednafen_vb": Spec("https://github.com/libretro/beetle-vb-libretro.git", "master", "libretro.cpp"),
    "mesen": Spec("https://github.com/libretro/Mesen.git", "master", "Libretro/libretro.cpp"),
    "mesen-s": Spec("https://github.com/libretro/Mesen-S.git", "master", "Libretro/libretro.cpp"),
    "mgba": Spec(
        "https://github.com/libretro/mgba.git", "master", "src/platform/libretro/libretro.c",
        macro=("CMakeLists.txt", r"^project\((\w+)"),  # projectName is CMake's PROJECT_NAME
    ),
    "mupen64plus_next": Spec("https://github.com/libretro/mupen64plus-libretro-nx.git", "develop", "libretro/libretro.c"),
    "neocd": Spec("https://github.com/libretro/neocd_libretro.git", "master", "src/libretro.cpp"),
    "picodrive": Spec("https://github.com/libretro/picodrive.git", "master", "platform/libretro/libretro.c"),
    "pokemini": Spec("https://github.com/libretro/PokeMini.git", "master", "libretro/libretro.c"),
    "prosystem": Spec("https://github.com/libretro/prosystem-libretro.git", "master", "core/libretro.c"),
    "snes9x": Spec("https://github.com/libretro/snes9x.git", "master", "libretro/libretro.cpp"),
    "stella": Spec(
        "https://github.com/stella-emu/stella.git", "master", "src/os/libretro/libretro.cxx",
        macro=("src/os/libretro/StellaLIBRETRO.hxx", r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"'),  # stella.getCoreName()
    ),
    "vice_x64sc": Spec(
        "https://github.com/libretro/vice-libretro.git", "master", "libretro/libretro-core.c",
        # "VICE " CORE_NAME: the Makefile passes -DCORE_NAME=\"$(EMUTYPE)\", and the Android recipe EMUTYPE=x64sc
        defines={"CORE_NAME": "x64sc"},
    ),
    "virtualjaguar": Spec("https://github.com/libretro/virtualjaguar-libretro.git", "master", "libretro.c"),
    "yabasanshiro": Spec("https://github.com/libretro/yabause.git", "yabasanshiro", "yabause/src/libretro/libretro.c"),
}


def newest(cache: GitCache, spec: Spec) -> Release:
    """The head of the branch the buildbot builds the core from: cores come from its nightlies and have no releases."""
    return Release(spec.branch, f"refs/heads/{spec.branch}", cache.branch(spec.repository, spec.branch))


def library_name(tree: Tree, spec: Spec) -> tuple[str, str]:
    """The core's library_name and the path:line of its assignment, the first `library_name = …;` from the line
    holding retro_get_system_info on, comments aside. Its right-hand side is literals and identifiers, concatenated as
    C joins adjacent literals: an identifier is the Spec's macro's value when it has one, else a same-file
    `#define <identifier> "…"`, else the Spec's defines'. Any other right-hand side, a call such as
    stella.getCoreName(), is the macro's value. What none of those gives is a ScanError naming the line and its text."""
    text = tree.read(spec.file)
    lines = text.splitlines()
    start = find(lines, FUNCTION, spec.file, "the core's source")
    for number in range(start, len(lines) + 1):
        assignment = _ASSIGNMENT.search(strip_comment(lines[number - 1]))
        if assignment:
            break
    else:
        raise ScanError(f"{spec.file}: no library_name assignment after {FUNCTION} (line {start})")
    where, rhs = f"{spec.file}:{number}", assignment.group(1)
    tokens = _tokens(rhs)
    if tokens is None:
        name = _macro(tree, spec, where) if spec.macro else None
    else:
        parts = [literal if literal is not None else _identifier(tree, text, spec, identifier, where) for literal, identifier in tokens]
        name = None if None in parts else "".join(parts)
    if name is None:
        raise ScanError(f"{where}: library_name is {rhs!r}, which this scanner can't read")
    if not name:
        raise ScanError(f"{where}: library_name is empty")
    return name, where


def _tokens(rhs: str) -> list[tuple[str | None, str | None]] | None:
    """The right-hand side as (literal, identifier) pairs, one of each pair set; None when it isn't only those."""
    tokens, at = [], 0
    while at < len(rhs):
        token = _TOKEN.match(rhs, at)
        if token is None:
            return None
        tokens.append(token.groups())
        at = token.end()
    return tokens


def _identifier(tree: Tree, text: str, spec: Spec, identifier: str, where: str) -> str | None:
    if spec.macro is not None:
        return _macro(tree, spec, where)
    define = re.search(rf'#define {re.escape(identifier)}\s+"([^"]*)"', text)
    if define:
        return define.group(1)
    return spec.defines.get(identifier)


def _macro(tree: Tree, spec: Spec, where: str) -> str:
    file, pattern = spec.macro
    found = re.search(pattern, tree.read(file), re.MULTILINE)
    if found is None:
        raise ScanError(f"{file}: the Spec's macro {pattern!r} matches nothing; it reads {where}'s library_name")
    return found.group(1)


def _json(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


@dataclass
class CoreReport(Report):
    """A core's report: against the stored facts' commit, since a branch's name stays while its head moves."""

    name: str = ""

    def _against(self) -> str:
        return f"the stored facts ({self.against[:7]})" if self.against else "no stored facts"

    def _nothing_stored(self) -> str:
        return f"No stored facts yet: library_name {_json(self.name)}. Accept to store it."


def compare(core: str, release: Release, stored: StoredCore | None, name: str, where: str) -> CoreReport:
    """The name read at the branch's head against the stored one. A different name is Changed, never Broken: reap
    writes the stored name until the new one is accepted."""
    report = CoreReport(core, release.name, release.commit, stored.source.commit if stored else None, name=name)
    if stored is not None and stored.library_name != name:
        report.changed.append(f"library_name: {_json(stored.library_name)} -> {_json(name)} ({where})")
    return report

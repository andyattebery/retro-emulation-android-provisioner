"""Where the core scanner reads each of reap's 24 cores: Spec, and SPECS, one for each (docs/topics/scanning.md#cores).
reap.scan.cores holds the reader, and reap.scan.apps.native the reader of the frames."""

from __future__ import annotations

from dataclasses import dataclass, field

from reap.scan.apps.native import Frame, PerGame


@dataclass(frozen=True)
class Spec:
    """Where a core's facts are read. `file` holds retro_get_system_info. `macro` is (file, regex), the regex
    with one group and searched with re.MULTILINE: it gives the name's value when the assignment's right-hand side is
    one identifier or a call, and beats a same-file #define, which a subset build may redefine (FBNeo's APP_TITLE).
    `defines` holds a value the build passes with -D (VICE's CORE_NAME), and beats a same-file #define, such as an
    #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is. `native` holds, for
    each of reap's systems the core may run, how the frame it draws while a game runs is read."""

    repository: str
    branch: str
    file: str
    macro: tuple[str, str] | None = None
    defines: dict[str, str] = field(default_factory=dict)
    native: dict[str, Frame | PerGame] = field(default_factory=dict)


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

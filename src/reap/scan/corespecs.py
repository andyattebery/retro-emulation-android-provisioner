"""Where the core scanner reads each of reap's 24 cores: Spec, and SPECS, one for each (docs/topics/scanning.md#cores).
reap.scan.cores holds the reader, reap.scan.apps.native the reader of the frames, and reap.scan.coreoptions the reader of the
options."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from reap.scan.apps.native import Frame, PerGame, Pin, Read, Stated
from reap.scan.coreoptions import Calls, Family, Open, Options, Set, Structs, Table, Texts, Unset


@dataclass(frozen=True)
class Spec:
    """Where a core's facts are read. `file` holds retro_get_system_info. `macro` is (file, regex), the regex
    with one group and searched with re.MULTILINE: it gives the name's value when the assignment's right-hand side is
    one identifier or a call, and beats a same-file #define, which a subset build may redefine (FBNeo's APP_TITLE).
    `defines` holds a value the build passes with -D (VICE's CORE_NAME), and beats a same-file #define, such as an
    #ifndef fallback the build's value overrides; its source is the build recipe, as the branch's is. `native` holds, for
    each of reap's systems the core may run, how the frame it draws while a game runs is read. `options` says where the core's
    own options are read, None for a core whose options no reader reads yet. `build` is the buildbot's name for the build
    they're checked against, the first of the core's builds in defaults.yaml, where it isn't the core's own key, and
    `names_commit` whether that build's version holds the start of the commit it was built from."""

    repository: str
    branch: str
    file: str
    macro: tuple[str, str] | None = None
    defines: dict[str, str] = field(default_factory=dict)
    native: dict[str, Frame | PerGame] = field(default_factory=dict)
    options: Options | None = None
    build: str | None = None
    names_commit: bool = True


def _default(file: str, key: str, value: str, table: str = "") -> Pin:
    """The pin of a core option's default: the text after the option's list of values, which ends at the first line that
    is a `},` alone. `value` is a regex. The search can't run on into another option's list. `table` names the array to
    look in, where a file lists its options twice."""
    start = rf"{table}\[\] = \{{(?:(?!^\}};)[\s\S])*" if table else ""
    return file, rf'{start}"{re.escape(key)}",(?:(?!^\s*\}},$)[\s\S])*^\s*\}},\s*"{value}"'


def _within(file: str, function: str, line: str) -> Pin:
    """The pin of a line in one function, for a line the file has in others too. `function` and `line` are regexes: `function`
    from the start of its definition, `line` from after its indent. The function ends at the first line that is a `}` with no
    indent. A line it has twice is reported as matching nothing: of the two, the one that counts could change unseen."""
    body = r"(?:(?!^\}$)[\s\S])*"  # on through the function, and never past its end
    return file, rf"^{function}(?>{body}?^\s*{line})(?!{body}^\s*{line})"  # the first such line, which (?>…) keeps to, with no second after it


# What the numbers rest on: the lines a running game goes through, from what sets a size to the call that hands the frame to
# RetroArch, or to the line that reports the aspect, and the default of each option that changes it. A size never rests on
# what a core only reports before its first frame, but for the Jaguar's. Where a file has a line twice, its pattern takes in
# lines above or below it too, so that it meets one place.

_A5200 = "libretro/libretro.c"
_A5200_OUT = ((_A5200, r"^\s*video_cb\(dst, A5200_VIDEO_WIDTH, A5200_VIDEO_HEIGHT, pitch\);"),)

_BLUEMSX_OPTIONS = ("libretro_core_options.h", "option_defs_us_v2")  # of its two lists, the one RetroArch takes
_BLUEMSX_OUT = (
    ("libretro.c", r"^\s*video_cb\(image_buffer, image_buffer_current_width, image_buffer_height,"),
    ("libretro.c", r'^\s*bool newval = \(!strcmp\(var\.value, "disabled"\)\);'),
    _default(_BLUEMSX_OPTIONS[0], "bluemsx_overscan", "disabled", table=_BLUEMSX_OPTIONS[1]),
    _default(_BLUEMSX_OPTIONS[0], "bluemsx_msxtype", "Auto", table=_BLUEMSX_OPTIONS[1]),
)

_GAMBATTE = "libgambatte/libretro/libretro.cpp"
_GAMBATTE_OUT = ((_GAMBATTE, r"^#define VIDEO_WIDTH \(GB_SCREEN_WIDTH \* NUM_GAMEBOYS\)$"), _within(_GAMBATTE, r"void retro_run\(\)", r"video_cb\(video_buf, VIDEO_WIDTH, VIDEO_HEIGHT,"))
_GAMBATTE_GAME_BOY = Frame(
    Read(_GAMBATTE, r"^#define GB_SCREEN_WIDTH (\d+)$", _GAMBATTE_OUT),
    Read(_GAMBATTE, r"^#define VIDEO_HEIGHT (\d+)$", _GAMBATTE_OUT),
    Stated(160 / 144, (
        (_GAMBATTE, r"^\s*info->geometry\.aspect_ratio = \(float\)GB_SCREEN_WIDTH / \(float\)VIDEO_HEIGHT;"),
        (_GAMBATTE, r"^#define GB_SCREEN_WIDTH 160$"),
        (_GAMBATTE, r"^#define VIDEO_HEIGHT 144$"),
    )),
)

# Genesis Plus GX: an analogue console's pixels are as wide as the TV's sample rate over the VDP's dot clock makes them.
_GX = "libretro/libretro.c"
_GX_OPTIONS = "libretro/libretro_core_options.h"
_GX_OVERSCAN = _default(_GX_OPTIONS, "genesis_plus_gx_overscan", "disabled")
_GX_OUT = (
    (_GX, r"^\s*vwidth  = bitmap\.viewport\.w \+ \(bitmap\.viewport\.x \* 2\);"),
    (_GX, r"^\s*vheight = bitmap\.viewport\.h \+ \(bitmap\.viewport\.y \* 2\);"),
    (_GX, r"^\s*video_cb\(bitmap\.data \+ bmdoffset, vwidth - vwoffset, vheight, 720 \* 2\);"),
    _GX_OVERSCAN,
    _default(_GX_OPTIONS, "genesis_plus_gx_blargg_ntsc_filter", "disabled"),
)
_GX_AUTO_ASPECT = (  # what the aspect option's `auto` does, the Game Gear's own rule and else the formula under it, and what reports it
    (_GX, r"^\s*if \(config\.aspect_ratio == 0\)\s*\{\s*if \(\(system_hw == SYSTEM_GG \|\| system_hw == SYSTEM_GGMS\) && config\.overscan == 0 && config\.gg_extra == 0\)\s*"
          r"return \(6\.0 / 5\.0\) \* \(\(double\)vwidth / \(double\)vheight\);\s*\}\s*is_h40  = bitmap\.viewport\.w == 320;"),
    (_GX, r"^\s*vaspect_ratio = calculate_display_aspect_ratio\(\);"),
    (_GX, r"^\s*info->geometry\.aspect_ratio  = vaspect_ratio;"),
    _default(_GX_OPTIONS, "genesis_plus_gx_aspect_ratio", "auto"),
)
_GX_ASPECT = (
    *_GX_AUTO_ASPECT,
    (_GX, r"^\s*dotrate = system_clock / \(is_h40 \? 8\.0 : 10\.0\);"),
    (_GX, r"^\s*videosamplerate = vdp_pal \? 14750000\.0 : 135000000\.0 / 11\.0;"),
    (_GX, r"^\s*return \(videosamplerate / dotrate\) \* \(\(double\)\(vwidth - vwoffset\) / \(\(double\)vheight \* 2\.0\)\);"),
    ("core/system.h", r"^#define MCLOCK_NTSC 53693175$"),
    _default(_GX_OPTIONS, "genesis_plus_gx_region_detect", "auto"),
    _default(_GX_OPTIONS, "genesis_plus_gx_vdp_mode", "auto"),
)


def _gx_viewport(line: str) -> tuple[Pin, ...]:
    """A line of the functions that draw a Genesis's frame and a Sega CD's: every console's has it in the same words."""
    return tuple(_within("core/system.c", rf"void system_frame_{console}\(int do_skip\)", rf"bitmap\.viewport\.{line}") for console in ("gen", "scd"))


_GX_16_BIT = Frame(  # the 320-wide mode; the 256-wide one has the same height and aspect
    Stated(320, (
        *_gx_viewport(r"w = 256 \+ \(\(reg\[12\] & 0x01\) << 6\);"), *_GX_OUT,
        # where the game sets the mode in the vertical blank
        ("core/vdp_ctrl.c", r"^\s*max_sprite_pixels = 320;"),
        ("core/vdp_ctrl.c", r"^\s*if \(v_counter >= bitmap\.viewport\.h\)\s*\{\s*bitmap\.viewport\.w = max_sprite_pixels;"),
    )),
    Stated(224, (*_gx_viewport(r"h = 224;"), *_GX_OUT, _default(_GX_OPTIONS, "genesis_plus_gx_render", "single field"))),
    Stated((135000000 / 11) / (53693175 / 8) * 320 / (224 * 2), _GX_ASPECT),
)
_GX_AT_RESET = (
    ("core/vdp_ctrl.c", r"^\s*bitmap\.viewport\.w\s+= 256;\s*bitmap\.viewport\.h\s+= 192;"),
    _default(_GX_OPTIONS, "genesis_plus_gx_system_hw", "auto"),  # with a console set, every 8-bit game is drawn as that one would draw it
)
_GX_8_BIT = Frame(  # a Master System game in its 224-line mode is 256x224, so 1.306
    Stated(256, (*_GX_AT_RESET, *_GX_OUT, _default(_GX_OPTIONS, "genesis_plus_gx_left_border", "disabled"))),
    Stated(192, (*_GX_AT_RESET, *_GX_OUT)),
    Stated((135000000 / 11) / (53693175 / 10) * 256 / (192 * 2), _GX_ASPECT),
)
_GX_GG_EXTRA = _default(_GX_OPTIONS, "genesis_plus_gx_gg_extra", "disabled")
_GX_GAME_GEAR = Frame(  # a cartridge in the console's Master System mode is 256x192, so 1.6
    Stated(256 - 2 * 48, (*_GX_AT_RESET, (_GX, r"^\s*bitmap\.viewport\.x = \(config\.overscan & 2\) \? 14 : -48;"), *_GX_OUT, _GX_GG_EXTRA)),
    Stated(192 - 2 * 24, (*_GX_AT_RESET, ("core/vdp_ctrl.c", r"^\s*bitmap\.viewport\.y = \(config\.overscan & 1\) \? \(24 \* \(vdp_pal \+ 1\)\) : -24;"), *_GX_OUT, _GX_GG_EXTRA)),
    Stated((6 / 5) * (160 / 144), (*_GX_AUTO_ASPECT, _GX_OVERSCAN, _GX_GG_EXTRA)),
)

_HANDY = "libretro/libretro.cpp"
_HANDY_OUT = (
    (_HANDY, r"case MIKIE_NO_ROTATE:\s*lynx_width_next  = RETRO_LYNX_WIDTH;\s*lynx_height_next = RETRO_LYNX_HEIGHT;"),
    (_HANDY, r"^\s*lynx_rotate\(\);\s*lynx_width  = lynx_width_next;\s*lynx_height = lynx_height_next;"),
    (_HANDY, r"^\s*video_cb\(framebuffer, lynx_width, lynx_height,"),
    _default("libretro/libretro_core_options.h", "handy_rot", "Auto"),
)

_NEO_GEO_POCKET_OUT = (
    ("libretro.c", r"^\s*width  = spec\.DisplayRect\.w;\s*height = spec\.DisplayRect\.h;"),
    ("libretro.c", r"^\s*video_cb\(surf->pixels, width, height,"),
)
_NEO_GEO_POCKET = Frame(
    Read("libretro.c", r"^\s*spec\.DisplayRect\.w\s+= (\d+);", _NEO_GEO_POCKET_OUT),
    Read("libretro.c", r"^\s*spec\.DisplayRect\.h\s+= (\d+);", _NEO_GEO_POCKET_OUT),
    Read("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \(([\d.]+) / ([\d.]+)\)$", (
        ("libretro.c", r"^\s*info->geometry\.aspect_ratio = MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO;"),
    )),
)

# The two PC Engine cores draw lines 3 to 242 at their options' defaults, and a width by the clock the game sets.
_PCE_OPTIONS = "libretro_core_options.h"
_PCE_WIDTHS = r"^static int defined_width\[3\] = \{256, 352, 512\};"
_PCE_WIDTH = r"\} while ?\(frame_counter != VBlankFL\);\s*DisplayRect->w = defined_width\[vce\.dot_clock\];"
_PCE_HEIGHT = r'DisplayRect->h = MDFN_GetSettingUI\("pce_fast\.slend"\) - DisplayRect->y \+ 1;'
_PCE_FAST = "mednafen/pce_fast/vdc.c"
_PCE_FAST_OUT = ("libretro.c", r"^\s*video_cb\(surf->pixels \+ surf->pitch \* spec\.DisplayRect\.y,\s*video_width, video_height,")
_PC_ENGINE = Frame(  # the 256-wide mode; the 352- and 512-wide ones have the same height and aspect
    Stated(256, ((_PCE_FAST, _PCE_WIDTHS), (_PCE_FAST, _PCE_WIDTH), _PCE_FAST_OUT)),
    Stated(242 - 3 + 1, ((_PCE_FAST, _PCE_HEIGHT), _default(_PCE_OPTIONS, "pce_fast_initial_scanline", "3"), _default(_PCE_OPTIONS, "pce_fast_last_scanline", "242"), _PCE_FAST_OUT)),
    Stated((6 / 5) * (243 / 240), (
        ("libretro.c", r"^\s*system_av_info\.geometry\.aspect_ratio = MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \* \(\(float\) MEDNAFEN_CORE_GEOMETRY_BASE_H / height\);"),
        ("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_ASPECT_RATIO \(6\.0 / 5\.0\)$"),
        ("libretro.c", r"^#define MEDNAFEN_CORE_GEOMETRY_BASE_H 243$"),
    )),
)
_SUPERGRAFX = "mednafen/pce_fast/vdc.cpp"
_SUPERGRAFX_OUT = ("libretro.cpp", r"^\s*video_cb\(surf->pixels16 \+ surf->pitchinpix \* spec\.DisplayRect\.y, width, height,")
_SUPERGRAFX_HEIGHT = Stated(242 - 3 + 1, (
    (_SUPERGRAFX, _PCE_HEIGHT), _default(_PCE_OPTIONS, "sgx_initial_scanline", "3"), _default(_PCE_OPTIONS, "sgx_last_scanline", "242"), _SUPERGRAFX_OUT,
))
_SUPERGRAFX_ASPECT = (
    ("libretro.cpp", r"exact_par_per_freq\[\] = \{ 8\.0f / 7\.0f, 6\.0f / 7\.0f, 4\.0f / 7\.0f \};"),
    ("libretro.cpp", r"^\s*par = exact_par_per_freq\[vce\.dot_clock\];"),
    ("libretro.cpp", r"^\s*return \(float\)width \* par / \(float\)height;"),
    ("libretro.cpp", r"^\s*system_av_info\.geometry\.aspect_ratio = get_aspect_ratio\(width, height\);"),
    _default(_PCE_OPTIONS, "sgx_aspect_ratio", "auto"),
)
_SUPERGRAFX_PC_ENGINE = Frame(  # the 256-wide mode, as in the PC Engine's own core; the 352-wide one is 1.257
    Stated(256, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _SUPERGRAFX_OUT)),
    _SUPERGRAFX_HEIGHT,
    Stated(256 * (8 / 7) / 240, _SUPERGRAFX_ASPECT),
)

_VIRTUAL_BOY_OUT = (  # vb_vr is on by default, and draws the eyes side by side only on a headset or a stereo display
    ("mednafen/vb/vip.c", r"default:\s*espec->DisplayRect\.w = 384;\s*espec->DisplayRect\.h = 224;"),
    ("libretro.cpp", r"^#if defined\(WANT_32BPP\)\s*const uint32_t \*pix = surf\.pixels;\s*video_cb\(pix, width, height,"),  # the Android build's
    ("libretro.cpp", r'^\s*VB3DMode\s+= stereo_screen \? VB3DMODE_SIDEBYSIDE : MDFN_GetSettingUI\("vb\.3dmode"\);'),
    ("libretro_vr.cpp", r"^\s*set_stereo_map\(vr_option != VB_VR_OFF && \(status & both\) == both\);"),
    _default("libretro_core_options.h", "vb_3dmode", "anaglyph"),
)

_MESEN_OPTIONS = "Libretro/libretro_core_options.h"
_MESEN_OUT = (  # with the filter on, the frame is another size, and a turned screen swaps the two
    ("Core/VideoRenderer.cpp", r"^\s*_sendFrame\(frameBuffer, width, height,"),
    _default(_MESEN_OPTIONS, "mesen_ntsc_filter", "Disabled"),
    _default(_MESEN_OPTIONS, "mesen_screenrotation", "None"),
)
_MESEN_ACROSS = tuple(_default(_MESEN_OPTIONS, f"mesen_overscan_{side}", "None") for side in ("left", "right"))
_MESEN_DOWN = tuple(_default(_MESEN_OPTIONS, f"mesen_overscan_{side}", "None") for side in ("up", "down"))
_MESEN = Frame(
    Stated(256, (("Core/EmulationSettings.h", r"^\s*return 256 - Left - Right;"), *_MESEN_ACROSS, *_MESEN_OUT)),
    Stated(240, (("Core/EmulationSettings.h", r"^\s*return 240 - Top - Bottom;"), *_MESEN_DOWN, *_MESEN_OUT)),
    Stated(128 / 105, (
        ("Core/EmulationSettings.cpp", r"\(model == NesModel::PAL \|\| model == NesModel::Dendy\) \? \(9440000\.0 / 6384411\.0\) : \(128\.0 / 105\.0\);"),
        ("Core/VideoRenderer.h", r"^\s*ratio \*= \(float\)_console->GetSettings\(\)->GetOverscanDimensions\(\)\.GetScreenWidth\(\) / _console->GetSettings\(\)->GetOverscanDimensions\(\)\.GetScreenHeight\(\) / 256 \* 240;"),
        ("Core/VideoRenderer.h", r"^\s*info\.geometry\.aspect_ratio = ratio;"),
        _default(_MESEN_OPTIONS, "mesen_aspect_ratio", "Auto"),
        _default(_MESEN_OPTIONS, "mesen_region", "Auto"),
        _default(_MESEN_OPTIONS, "mesen_screenrotation", "None"),
        *_MESEN_ACROSS, *_MESEN_DOWN,
    )),
)

# Mesen-S lists each option's values in one string, the default first.
_MESEN_S = "Libretro/libretro.cpp"
_MESEN_S_RENDERER = "Libretro/LibretroRenderer.h"
_MESEN_S_OUT = ((_MESEN_S_RENDERER, r"^\s*_sendFrame\(frameBuffer, width, height,"), (_MESEN_S, r'\{ MesenNtscFilter, "NTSC filter; Disabled\|'))
_MESEN_S_OVERSCAN = ((_MESEN_S, r'\{ MesenOverscanVertical, "Vertical Overscan; None\|'), (_MESEN_S, r'\{ MesenOverscanHorizontal, "Horizontal Overscan; None\|'))
_MESEN_S_ASPECT = (
    (_MESEN_S_RENDERER, r"^\s*int width = \(256 - overscan\.Left - overscan\.Right\);\s*int height = \(239 - overscan\.Top - overscan\.Bottom\);"),
    (_MESEN_S_RENDERER, r"^\s*bool usePar = .*aspect == VideoAspectRatio::Auto;\s*if\(usePar\) \{\s*info\.geometry\.aspect_ratio = \(float\)\(width \* aspectRatio / height\);"),
    ("Core/EmuSettings.cpp", r"case VideoAspectRatio::Auto: return region == ConsoleRegion::Pal \? \(11\.0 / 8\.0\) : \(8\.0 / 7\.0\);"),
    (_MESEN_S, r'\{ MesenAspectRatio, "Aspect Ratio; Auto\|'),
    (_MESEN_S, r'\{ MesenRegion, "Region; Auto\|'),
)
_MESEN_S_SNES = Frame(  # a game in a hi-res mode draws twice both, at the same aspect
    Stated(256, (("Core/Ppu.cpp", r"^\s*uint16_t width = _useHighResOutput \? 512 : 256;"), *_MESEN_S_OUT, *_MESEN_S_OVERSCAN)),
    Stated(239, (("Core/Ppu.cpp", r"^\s*uint16_t height = _useHighResOutput \? 478 : 239;"), *_MESEN_S_OUT, *_MESEN_S_OVERSCAN)),
    Stated(256 * (8 / 7) / 239, (*_MESEN_S_ASPECT, *_MESEN_S_OVERSCAN)),
)
_MESEN_S_MODEL = (_MESEN_S, r'\{ MesenGbModel, "Game Boy Model; Auto\|')
_MESEN_S_AS_SUPER_GAME_BOY = (  # what makes a game without colour a Super Game Boy one
    _MESEN_S_MODEL,
    ("Core/Gameboy.cpp", r"model = GameboyModel::GameboyColor;\s*\} else \{\s*model = GameboyModel::SuperGameboy;"),
)
_MESEN_S_SUPER_GAME_BOY = Frame(*(  # the SNES's frame, with the Super Game Boy's BIOS in place; without it, a Game Boy's 160x144
    Stated(number.value, (*number.rests_on, *_MESEN_S_AS_SUPER_GAME_BOY)) for number in (_MESEN_S_SNES.width, _MESEN_S_SNES.height, _MESEN_S_SNES.aspect)
))
_MESEN_S_SIDES = ("Core/EmuSettings.cpp", r"if\(CheckFlag\(EmulationFlags::GameboyMode\)\) \{\s*overscan\.Left = 0;\s*overscan\.Right = 256 - 160;\s*overscan\.Top = 0;\s*overscan\.Bottom = 239 - 144;")
_MESEN_S_CUT = (  # a Game Boy's picture, drawn at the corner of a 256x239 one and cut out of it
    _MESEN_S_SIDES,
    ("Core/GbPpu.cpp", r"UpdateFrameSync\(_currentBuffer, 256, 239, _state\.FrameCount, false\);"),
    ("Core/BaseVideoFilter.cpp", r"^\s*frameInfo\.Width -= overscan\.Left \* overscanMultiplier \+ overscan\.Right \* overscanMultiplier;\s*frameInfo\.Height -= overscan\.Top \* overscanMultiplier \+ overscan\.Bottom \* overscanMultiplier;"),
    *_MESEN_S_OUT, _MESEN_S_MODEL,
)
_MESEN_S_GAME_BOY = Frame(  # where the Super Game Boy's BIOS is there, a game without colour gets that system's frame
    Stated(256 - (256 - 160), _MESEN_S_CUT),
    Stated(239 - (239 - 144), _MESEN_S_CUT),
    Stated(160 * (8 / 7) / 144, (*_MESEN_S_ASPECT, _MESEN_S_SIDES, _MESEN_S_MODEL)),
)

_MGBA = "src/platform/libretro/libretro.c"
_MGBA_OPTIONS = "src/platform/libretro/libretro_core_options.h"
_MGBA_OUT = (_MGBA, r"^\s*videoCallback\(outputBuffer, width, height,")
_MGBA_ADVANCE = (("src/gba/core.c", r"^\s*\*width = GBA_VIDEO_HORIZONTAL_PIXELS \* scale;\s*\*height = GBA_VIDEO_VERTICAL_PIXELS \* scale;"), _MGBA_OUT)
_MGBA_BORDER = (  # which of the two sizes a Game Boy game gets
    ("src/gb/core.c", r"if \(gb && \(!\(gb->model & GB_MODEL_SGB\) \|\| !gb->video\.sgbBorders\)\) \{\s*\*width = GB_VIDEO_HORIZONTAL_PIXELS;\s*\*height = GB_VIDEO_VERTICAL_PIXELS;\s*"
                      r"\} else \{\s*\*width = SGB_VIDEO_HORIZONTAL_PIXELS;\s*\*height = SGB_VIDEO_VERTICAL_PIXELS;"),
    _MGBA_OUT,
)
_MGBA_ASPECT = (_MGBA, r"^\s*info->geometry\.aspect_ratio = width / \(double\) height;")
_GBA_VIDEO = "include/mgba/gba/interface.h"
_GB_VIDEO = "include/mgba/internal/gb/video.h"
_MGBA_MODEL = _default(_MGBA_OPTIONS, "mgba_gb_model", "Autodetect")
_MGBA_GAME_BOY = Frame(  # a game without colour that has Super Game Boy features gets a border, so that system's frame
    Read(_GB_VIDEO, r"^\s*GB_VIDEO_HORIZONTAL_PIXELS = (\d+),", _MGBA_BORDER),
    Read(_GB_VIDEO, r"^\s*GB_VIDEO_VERTICAL_PIXELS = (\d+),", _MGBA_BORDER),
    Stated(160 / 144, (
        _MGBA_ASPECT, (_GB_VIDEO, r"^\s*GB_VIDEO_HORIZONTAL_PIXELS = 160,"), (_GB_VIDEO, r"^\s*GB_VIDEO_VERTICAL_PIXELS = 144,"), _MGBA_MODEL,
    )),
)

_N64_OPTIONS = "libretro/libretro_core_options.h"
_N64_OUT = (
    ("libretro/libretro.c", r'^\s*sscanf\(var\.value, "%dx%d", &retro_screen_width, &retro_screen_height\);'),
    ("libretro/libretro.c", r"^\s*video_cb\(RETRO_HW_FRAME_BUFFER_VALID, retro_screen_width, retro_screen_height, 0\);"),
    _default(_N64_OPTIONS, "-aspect", "4:3"),  # another aspect takes its size from another option
    _default(_N64_OPTIONS, "-rdp-plugin", "gliden64"),  # ParaLLEl-RDP sizes its own frames
)

_NEOCD_OPTIONS = "src/libretro_variables.cpp"
_NEOCD_WIDTH = (("src/video.h", r"FRAMEBUFFER_WIDTH = 320;"), (_NEOCD_OPTIONS, r'CATEGORY_VIDEO, "8", VALUES_OVERSCAN_H\);'))
_NEOCD_OUT = (("src/libretro.cpp", r"^\s*Video::FRAMEBUFFER_WIDTH - \(globals\.overscanH \* 2\),\s*Video::FRAMEBUFFER_HEIGHT,"),)

_PICO = "platform/libretro/libretro.c"
_PICO_OPTIONS = "platform/libretro/libretro_core_options.h"
_PICO_OUT = (
    (_PICO, r"^\s*PicoIn\.opt &= ~\(POPT_ALT_RENDERER\|POPT_EN_SOFTSCALE\);"),  # softscaled, every mode is 320 wide
    (_PICO, r"^\s*vout_width = col_count;"),
    (_PICO, r"^\s*vout_height = line_count;"),
    (_PICO, r"^\s*video_cb\(\(short \*\)buff, vout_width, vout_height,"),
)
_PICO_ASPECT = (  # square pixels, the aspect option's default
    (_PICO, r"^\s*common_width = vout_width;\s*if \(vout_aspect != 0\)\s*common_width = vout_aspect \* tv_height;"),
    (_PICO, r"^\s*info->geometry\.aspect_ratio = common_width / vout_height;"),
    (_PICO, r"^static const float VOUT_PAR = 0\.0;"),
    _default(_PICO_OPTIONS, "picodrive_aspect", "PAR"),
)
_PICO_16_BIT = Frame(  # a Genesis or Sega CD game in the 256-wide mode is 1.143; a 32X one is always 320 wide
    Read("pico/draw.c", r"^\s*int loffs = \d+, lines = \d+, coffs = \d+, columns = (\d+);", _PICO_OUT),
    Read("pico/draw.c", r"^\s*int loffs = \d+, lines = (\d+), coffs = \d+, columns = \d+;", _PICO_OUT),
    Stated(320 / 224, (*_PICO_ASPECT, ("pico/draw.c", r"^\s*int loffs = 8, lines = 224, coffs = 0, columns = 320;"))),
)
_PICO_8_BIT = _default(_PICO_OPTIONS, "picodrive_smstype", "Auto")  # with it set, one console's frame for both's games

_POKEMINI = "libretro/libretro.c"
_POKEMINI_OUT = (
    (_POKEMINI, r"^\s*video_cb\(video_buffer, video_width, video_height,"),
    (_POKEMINI, r"^\s*video_scale = 4;"),
    ("libretro/libretro_core_options.h", r'"pokemini_video_scale",[\s\S]*?#else\s*"4x"\s*#endif'),
)
_POKEMINI_WIDTH, _POKEMINI_HEIGHT = (_POKEMINI, r"^#define PM_SCEEN_WIDTH\s+96$"), (_POKEMINI, r"^#define PM_SCEEN_HEIGHT\s+64$")

_PROSYSTEM = "core/libretro.c"
_PROSYSTEM_OUT = (("core/Region.c", r"^static const rect REGION_VISIBLE_AREA_NTSC = \{0, 26, 319, 248\};"), (_PROSYSTEM, r"^\s*video_cb\(videoBuffer, videoWidth, videoHeight,"))

_SNES9X = "libretro/libretro.cpp"
_SNES9X_OPTIONS = "libretro/libretro_core_options.h"
_SNES9X_OUT = (
    (_SNES9X, r"^\s*else\s*\{\s*video_cb\(GFX\.Screen \+ \(\(int\)\(GFX\.Pitch >> 1\) \* overscan_offset\), width, height, GFX\.Pitch\);"),
    _default(_SNES9X_OPTIONS, "snes9x_mode7_hires", "disabled"),
)
_SNES9X_LINES = (  # set at reset, and again when the game writes the register that could ask for 239
    _within("ppu.cpp", r"void S9xSoftResetPPU \(void\)", r"PPU\.ScreenHeight = SNES_HEIGHT;"),
    ("ppu.cpp", r"^\s*else\s*\{\s*PPU\.ScreenHeight = SNES_HEIGHT;"),
)

_STELLA = "src/os/libretro/libretro.cxx"
_STELLA_HEADER = "src/os/libretro/StellaLIBRETRO.hxx"
_STELLA_ACROSS = _default(_STELLA, "stella_crop_hoverscan", "disabled")
_STELLA_LINES = (  # an NTSC game's lines, with nothing cropped
    ("src/emucore/tia/frame-manager/FrameManager.hxx", r"^\s*baseHeightNTSC = 228,"),
    ("src/os/libretro/StellaLIBRETRO.cxx", r'^\s*settings\.setValue\("tia\.vsizeadjust", 0\);'),
    _default(_STELLA, "stella_crop_voverscan", "0"),
    _default(_STELLA, "stella_console", "auto"),
)

_VICE = "libretro/libretro-core.c"
_VICE_CANVAS = "vice/src/video/video-canvas.c"
_VICE_TIMING = "vice/src/viciisc/vicii-timing.h"
_VICE_MODEL = _default(_VICE, "vice_c64_model", "C64 PAL auto")
_VICE_OUT = (
    (_VICE, r"^\s*video_cb\(retro_bmp \+ retro_bmp_offset, retrow_crop, retroh_crop,"),
    ("vice/src/viciisc/vicii-resources.c", r'\{ "VICIIBorderMode", VICII_NORMAL_BORDERS,'),
    _VICE_MODEL,
    _default(_VICE, "vice_crop", "disabled"),
)

_JAGUAR = "libretro.c"
_JAGUAR_OPTIONS = "libretro_core_options.h"
_JAGUAR_SCALE = _default(_JAGUAR_OPTIONS, "virtualjaguar_internal_resolution", "1x")

# What each core's Android arm64 build defines of the names its options file asks about. A build is its jni/Android.mk (mGBA's
# is its CMakeLists.txt), the makefiles that includes, and the variables its .gitlab-ci.yml passes.
# Where a makefile's variable decides, the line is the last of its file that sets it (`_last`), so that a later one there shows.
_SAMPLES = "libretro-common's example cores, which no core's build compiles"


def _last(variable: str) -> str:
    """The end of a pattern for a line that sets a makefile's variable, that no line further down sets again."""
    return rf"(?![\s\S]*^\s*{variable}\s*[:?+]?=)"


def _unset(files: tuple[str, ...], *names: str) -> dict[str, Set | Unset]:
    """The names a build doesn't define, each held to the same build files."""
    return {name: Unset(files) for name in names}


_GAMBATTE_JNI = "libgambatte/libretro/jni/Android.mk"
_GAMBATTE_SET = Options(
    "libgambatte/libretro/libretro_core_options.h",
    flags={
        "HAVE_NETWORK": Set(((_GAMBATTE_JNI, r"^HAVE_NETWORK := 1$" + _last("HAVE_NETWORK")), (_GAMBATTE_JNI, r"^ifeq \(\$\(HAVE_NETWORK\),1\)\n\s*COREFLAGS \+= -DHAVE_NETWORK$"))),
        **_unset((_GAMBATTE_JNI, "libgambatte/libretro/jni/Application.mk", "Makefile.common"), "PS2", "PSP", "VITA", "_3DS", "DINGUX"),
    },
)


def _gx_flag(define: str) -> Set:
    return Set((("libretro/jni/Android.mk", rf"^COREFLAGS := .* -D{define}(?= )(?![\s\S]*-U{define.partition('=')[0]}\b)"),))


_GX_SET = Options(  # the file defines HAVE_OVERCLOCK and HAVE_EQ itself, from the first two
    _GX_OPTIONS,
    flags={
        "M68K_OVERCLOCK_SHIFT": Set(_gx_flag("M68K_OVERCLOCK_SHIFT=20").rests_on, "20"), "Z80_OVERCLOCK_SHIFT": Set(_gx_flag("Z80_OVERCLOCK_SHIFT=20").rests_on, "20"),
        **{name: _gx_flag(name) for name in ("HAVE_YM3438_CORE", "HAVE_OPLL_CORE", "USE_PER_SOUND_CHANNELS_CONFIG")},
    },
)

_VB_JNI = "jni/Android.mk"
_VB_CI = (  # the arm64 job sets neither HAVE_VR nor HAVE_GLES, as other jobs do, and nor does what it extends
    (".gitlab-ci.yml", r"^android-arm64-v8a:\n  extends:\n    - \.libretro-android-jni-arm64-v8a\n    - \.core-defs\n(?!  )"),
    (".gitlab-ci.yml", r"^\.core-defs:\n  variables:\n    JNI_PATH: \.\n    CORENAME: mednafen_vb\n(?!  )"),
)
_VB_SET = Options(
    "libretro_core_options.h",
    headers=("libretro_vr.h",),  # which works out VB_VR_ENABLED. The options file doesn't include it; libretro.cpp includes it first
    flags={
        "HAVE_VR": Set(((_VB_JNI, r"^HAVE_VR\s+\?= 1$" + _last("HAVE_VR")), *_VB_CI, (_VB_JNI, r"^ifeq \(\$\(HAVE_VR\),1\)\n\s*COREFLAGS \+= -DHAVE_VR$"))),
        "HAVE_OPENGLES2": Set(((_VB_JNI, r"^HAVE_GLES\s+\?= 1$" + _last("HAVE_GLES")), *_VB_CI, (_VB_JNI, r"^ifeq \(\$\(HAVE_GLES\),1\)\n\s*COREFLAGS \+= -DHAVE_OPENGLES2$"))),
        "WANT_32BPP": Set(((_VB_JNI, r"^NEED_BPP\s+:= 32$" + _last("NEED_BPP")), ("Makefile.common", r"^ifeq \(\$\(NEED_BPP\), 32\)\nFLAGS \+= -DWANT_32BPP$"))),
        "HAVE_OPENGL": Unset((_VB_JNI, "jni/Application.mk"), (
            *_VB_CI, ("libretro.cpp", r'\A(?:(?!#include "libretro_core_options\.h")[\s\S])*?^#include "libretro_vr\.h"$'),  # the header before the options
        )),
    },
)

_MGBA_CMAKE = "CMakeLists.txt"
_MGBA_COLORS = ((  # set, changed for the PS2 alone, and passed on
    _MGBA_CMAKE, r'^\s*set\(LIBRETRO_COLOR_DEFINES "COLOR_16_BIT;COLOR_5_6_5"\)\n\s*if\(PS2\)\n(?:(?!\s*endif).*\n)*\s*endif\(\)\n'
                 r"(?:(?!.*LIBRETRO_COLOR_DEFINES).*\n)*.*COMPILE_DEFINITIONS .*\$\{LIBRETRO_COLOR_DEFINES\}",
),)
_MGBA_SET = Options(
    _MGBA_OPTIONS,
    flags={name: Set(_MGBA_COLORS) for name in ("COLOR_16_BIT", "COLOR_5_6_5")},
    filled={"mgba_gb_colors": Table("src/gb/overrides.c", "_colorPresets", (
        (_MGBA, r'if \(strcmp\(option_defs_us\[colorOpt\]\.key, "mgba_gb_colors"\) == 0\) \{\s*break;'),
        (_MGBA, r"^\s*option_defs_us\[colorOpt\]\.values\[i\]\.value = presets\[i\]\.name;"),
        ("src/gb/overrides.c", r"^\s*\*presets = _colorPresets;"),
    ))},
)

# Mupen64Plus-Next has two Android builds, and reap installs the first in defaults.yaml: OpenGL ES 3's.
_N64_JNI = "libretro/jni/Android.mk"
_N64_MAKE = "Makefile.common"
_N64_GLES3 = (
    (".gitlab-ci.yml", r"^\.core-defs-gles3:\n\s*extends: \.core-defs\n\s*variables:\n\s*CORENAME: mupen64plus_next_gles3\n\s*GLES3: 1$"),
    (".gitlab-ci.yml", r"^android-arm64-v8a-gles3:\n\s*extends:\n\s*- \.libretro-android-jni-arm64-v8a\n\s*- \.core-defs-gles3$"),
    (_N64_JNI, r"^ifeq \(\$\(GLES3\),1\)\n\s*GLLIB := -lGLESv3\nelse\n\s*GLES  := 1$"),
)
_N64_ARM64 = r"^else ifeq \(\$\(TARGET_ARCH_ABI\),arm64-v8a\)\n(?:(?!else|endif).*\n)*?"  # on through the arm64 build's own lines


def _n64_part(variable: str, passed_on: str) -> Set:
    """A part of the core that jni/Android.mk turns on for arm64, and the line of Makefile.common that defines its name for C,
    since libretro.c includes the options file."""
    return Set(((_N64_JNI, rf"{_N64_ARM64}\s*{variable} = 1$" + _last(variable)), (_N64_MAKE, passed_on)))


_N64_SET = Options(
    _N64_OPTIONS,
    headers=("custom/mupen64plus-next_common.h",),  # CORE_NAME, the start of every key
    flags={
        "HAVE_OPENGLES": Set((*_N64_GLES3, (_N64_MAKE, r"^\s*GLFLAGS \+= -DEGL -DHAVE_OPENGLES -DHAVE_OPENGLES3 -DGLES3$"))),
        "HAVE_OPENGLES2": Unset((_N64_JNI, ".gitlab-ci.yml"), (*_N64_GLES3, (_N64_MAKE, r"^else ifeq \(\$\(GLES\),1\)\n\s*GLFLAGS \+= -DEGL -DHAVE_OPENGLES -DHAVE_OPENGLES2 -DGLES2$"))),
        "HAVE_THR_AL": _n64_part("HAVE_THR_AL", r"^ifeq \(\$\(HAVE_THR_AL\), 1\)\nCFLAGS\s*\+= -DHAVE_THR_AL$"),
        "HAVE_PARALLEL_RDP": _n64_part("HAVE_PARALLEL_RDP", r"^ifeq \(\$\(HAVE_PARALLEL_RDP\),1\)\n(?:(?!endif).*\n)*?\s*CFLAGS\s*\+= .*-DHAVE_PARALLEL_RDP$"),
        "HAVE_PARALLEL_RSP": _n64_part("HAVE_PARALLEL_RSP", r"^\s*CFLAGS \+= -DHAVE_PARALLEL_RSP "),
        "HAVE_LLE": Set(((_N64_JNI, rf"{_N64_ARM64}\s*LLE = 1$" + _last("LLE")), (_N64_JNI, r"^ifeq \(\$\(LLE\), 1\)\n\s*COREFLAGS \+= -DHAVE_LLE$"))),
        "DYNAREC": Set((
            (_N64_JNI, rf"{_N64_ARM64}\s*WITH_DYNAREC := aarch64$(?!(?:.*\n)*?endif\n[\s\S]*^\s*WITH_DYNAREC\s*[:?]?=)"),  # nor set again below the block
            (_N64_MAKE, r"^ifeq \(\$\(WITH_DYNAREC\), aarch64\)\n\s*DYNAREC_USED = 1$"),
            (_N64_MAKE, r"^ifeq \(\$\(DYNAREC_USED\),0\)\nelse\n\s*DYNAFLAGS \+= -DDYNAREC "),
        )),
        **_unset((_N64_JNI, "libretro/jni/Application.mk", _N64_MAKE, ".gitlab-ci.yml"), "VC", "HAVE_LIBNX", "CORE_NAME"),
    },
    passed={"libretro-common/samples/": _SAMPLES},
    by_name={f"mupen64plus-{name}": (("libretro/libretro.c", rf'^\s*var\.key = CORE_NAME "-{name}";'),) for name in ("EnableN64DepthCompare", "EnableShadersStorage")},
)

_PICO_JNI = "jni/Android.mk"
_PICO_SET = Options(_PICO_OPTIONS, flags={"DRC_SH2": Unset((_PICO_JNI, "jni/Application.mk"), (
    (_PICO_JNI, r"^use_sh2drc\s*:= 0$"),
    (_PICO_JNI, r"^ifeq \(\$\(TARGET_ARCH\),arm\)\n(?:(?!endif).*\n)*?\s*use_sh2drc\s*:= 1$" + _last("use_sh2drc")),  # the 32-bit build's
    ("platform/common/common.mak", r'^ifeq "\$\(use_sh2drc\)" "1"\nDEFINES \+= DRC_SH2$'),
))})

_VICE_BUILD = ("jni/Android.mk", "jni/Application.mk", "Makefile.common", "Makefile.x64sc")
_VICE_SET = Options(
    _VICE,
    headers=("retrodep/archdep.h", "libretro/libretro-core.h"),
    flags={
        "__X64SC__": Set((
            ("jni/Android.mk", r"^EMUTYPE\s+\?= x64$" + _last("EMUTYPE")),
            (".gitlab-ci.yml", r"^\s*- CORENAME: vice_x64sc\n\s*EMUTYPE: x64sc$"),
            ("Makefile.common", r"^else ifeq \(\$\(EMUTYPE\), x64sc\)\n\s*include \$\(CORE_DIR\)/Makefile\.x64sc$"),
            ("Makefile.x64sc", r"^COMMONFLAGS \+= -D__X64SC__$"),
        )),
        **_unset(
            _VICE_BUILD, "__X64__", "__X128__", "__X64DTV__", "__XSCPU64__", "__XPLUS4__", "__XVIC__", "__XPET__", "__XCBM2__", "__XCBM5x0__",
            "__WIN32__", "PSP", "VITA", "__SWITCH__", "DINGUX",
        ),
        "HAVE_RESID33": Unset(  # Makefile.x64sc passes it on, from a variable nothing in the repository sets
            ("jni/Android.mk", "jni/Application.mk", "Makefile.common", ".gitlab-ci.yml"), ((
                "Makefile.x64sc", r"\A(?![\s\S]*^\s*HAVE_RESID33\s*[:?]?=)[\s\S]*?^ifeq \(\$\(HAVE_RESID33\), 1\)\nCOMMONFLAGS \+= -DHAVE_RESID33$",
            ),),
        ),
    },
    filled={
        "vice_cartridge": Open((
            (_VICE, r'^\s*else if \(!strcmp\(option_defs_us\[i\]\.key, "vice_cartridge"\)\)\s*\{\s*j = 0;\s*option_defs_us\[i\]\.values\[j\]\.value = "none";\s*'
                    r'option_defs_us\[i\]\.values\[j\]\.label = "disabled";'),
            (_VICE, r"^\s*vice_carts\[j\]\.value = strdup\(cart_value\);"),  # then each cartridge file on the device
        ), always=(("none", "disabled"),)),
        "vice_mapper_*": Open((  # from retro_keys, less some of its rows for some of the options
            (_VICE, r'^\s*if \(strstr\(option_defs_us\[i\]\.key, "vice_mapper_"\)\)$'),
            (_VICE, r"^\s*option_defs_us\[i\]\.values\[j\]\.value = retro_keys\[j \+ hotkeys_skipped \+ 1\]\.value;"),
        )),
    },
    passed={"libretro-common/samples/": _SAMPLES},
)

_JAGUAR_SET = Options(
    _JAGUAR_OPTIONS,
    filled={"virtualjaguar_netlink_host": Open((  # the players it finds on the network join the ones listed
        (_JAGUAR, r"^\s*option_defs_us\[idx\]\.values\[n\]\.value = netlink_peer_value\[i\];"),
        # the two calls that send the list again, this one's and the one with help amended, and no third
        (_JAGUAR, r"^\s*return environ_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &options_us\);(?:(?!RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2,)[\s\S])*"
                  r"^\s*return environ_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &explain_opts\);(?![\s\S]*RETRO_ENVIRONMENT_SET_(?:CORE_OPTIONS(?:_V2)?(?:_INTL)?|VARIABLES)\b)"),
    ))},
    passed={
        _JAGUAR: "it sends the options file's own list again, with a network player's address added or a help text amended",
        "app/": "a desktop frontend that runs the core, which the core's build doesn't compile",
        "test/": "the core's tests, which its build doesn't compile",
    },
)

_SATURN_JNI = "yabause/src/libretro/jni/Android.mk"
_SATURN_MAKE = "yabause/src/libretro/Makefile.common"
_SATURN_SET = Options(
    "yabause/src/libretro/libretro.c",
    flags={
        "DYNAREC_DEVMIYAX": Set((
            (_SATURN_JNI, r"^else ifeq \(\$\(TARGET_ARCH_ABI\),arm64-v8a\)\n\s*DYNAREC_DEVMIYAX = 1$" + _last("DYNAREC_DEVMIYAX")),
            (_SATURN_MAKE, r"^ifeq \(\$\(DYNAREC_DEVMIYAX\), 1\)\n\s*FLAGS \+= -DDYNAREC_DEVMIYAX=1$"),
        )),
        **_unset((_SATURN_JNI, "yabause/src/libretro/jni/Application.mk", _SATURN_MAKE), "__APPLE__"),
    },
    passed={"yabause/src/libretro/libretro-common/samples/": _SAMPLES},
)

# The three cores that put their list together as they run (reap.scan.assembled).
_FBNEO = "src/burner/libretro/"
_FBNEO_FILE = f"{_FBNEO}retro_common.cpp"
_FBNEO_JNI = f"{_FBNEO}jni/Android.mk"
_FBNEO_MAKE = f"{_FBNEO}Makefile.all"
_FBNEO_BUILD = (f"{_FBNEO}jni/Application.mk", f"{_FBNEO}Makefile.common", ".gitlab-ci.yml")


def _only(file: str, sets: str, lines: tuple[str, ...]) -> Pin:
    """The pin of lines that are all of a file's that match `sets`, in order. Each is a regex of a whole line."""
    return file, r"\A" + "".join(rf"(?:(?!{sets})[\s\S])*?^{line}$" for line in lines) + rf"(?![\s\S]*(?:{sets}))"


def _passed_on(file: str, variable: str, line: str) -> Pin:
    """The pin of a build file that defines a name, by the regex `line` that ends in it, only where a variable is 1, and never sets
    the variable."""
    passes = rf"^[^#\n]*{line.rpartition(' ')[2]}(?!\w)"
    return file, (
        rf"\A(?![\s\S]*^\s*{variable}\s*[:?+]?=)(?:(?!{passes})[\s\S])*?^ifeq \(\$\({variable}\), 1\)\n(?:(?!endif|else).*\n)*?\s*{line}(?!\w)(?![\s\S]*{passes})"
    )


def _fbneo_family(one_for: str, options: str, *built: Pin) -> Family:
    """A family of keys: the lines that build them, and the one that puts each in the list, from the array `options`."""
    return Family(one_for, (*built, (_FBNEO_FILE, rf"^\t\toption_defs_us\[idx_var\]\.key\s+= {options}_core_options\[\w+\]\.option_name\.c_str\(\);")))


_FBNEO_KEYS = _only(f"{_FBNEO}libretro.cpp", r"[.>]option_name\s*=(?!=)", (  # a switch's, a second switch's of the same name, and a cheat's
    r'\s*dip_option->option_name = SSTR\( "fbneo-dipswitch-" << drvname << "-" << option_name\.c_str\(\) \);',
    r'\s*dip_option->option_name = SSTR\( "fbneo-dipswitch-" << drvname << "-" << option_name\.c_str\(\) << "_" << dup_nbr \);',
    r'\s*cheat_option->option_name = SSTR\( "fbneo-cheat-" << num << "-" << drvname << "-" << option_name\.c_str\(\) \);',
))
_FBNEO_SET = Options(
    _FBNEO_FILE,
    headers=("src/burn/burn.h", f"{_FBNEO}retro_string.h", f"{_FBNEO}retro_common.h"),
    flags={
        "SUPPORT_SPLIT_DRIVER": Unset((_FBNEO_JNI, _FBNEO_MAKE, *_FBNEO_BUILD)),  # a core of one maker's games alone has it
        "FBNEO_DEBUG": Unset((_FBNEO_JNI, _FBNEO_MAKE, *_FBNEO_BUILD)),
        "ENABLE_RECOMPILER_FRAMEWORK": Unset(  # the desktop Makefile sets it
            (_FBNEO_JNI, *_FBNEO_BUILD), (_passed_on(_FBNEO_MAKE, "ENABLE_RECOMPILER_FRAMEWORK", r"FBNEO_DEFINES \+= -DENABLE_RECOMPILER_FRAMEWORK"),),
        ),
        "USE_CYCLONE": Unset(_FBNEO_BUILD, (
            _only(_FBNEO_JNI, r"^[ \t]*USE_CYCLONE\s*[:?+]?=", (  # off, but for the 32-bit build
                r"USE_CYCLONE\s*:= 0", r"ifeq \(\$\(TARGET_ARCH_ABI\),armeabi-v7a\)\n(?:(?!endif|else).*\n)*?\s*USE_CYCLONE\s*:= 1",
            )),
            _passed_on(_FBNEO_MAKE, "USE_CYCLONE", r"FBNEO_DEFINES\s*\+= -DUSE_CYCLONE"),
        )),
    },
    passed={f"{_FBNEO}libretro-common/samples/": _SAMPLES},
    assembled=Structs(
        "set_environment",
        r"vars_systems \. push_back \( & (?P<struct>\w+) \)",
        lists=("vars_systems", "option_defs_us", "options_us"),
        known=(
            (_FBNEO_FILE, r"^\tstd::vector<const retro_core_option_v2_definition\*> vars_systems;\n\tstruct retro_core_option_v2_definition \*option_defs_us;$"),
            (_FBNEO_FILE, r"^\tint nbr_vars     = vars_systems\.size\(\);$"),
            (_FBNEO_FILE, r"^\toption_defs_us = \(struct retro_core_option_v2_definition\*\)calloc\(.*\);$"),
            (_FBNEO_FILE, r"^\tfor \(int i = 0; i < nbr_vars; i\+\+, idx_var\+\+\)\n\t\{\n\t\toption_defs_us\[idx_var\] = \*vars_systems\[i\];\n\t\}$"),
            (_FBNEO_FILE, r"^\toption_defs_us\[idx_var\] = var_empty;$"),
            (_FBNEO_FILE, r"^\tstruct retro_core_options_v2 options_us = \{\n\t\toption_cats_us,\n\t\toption_defs_us\n\t\};$"),
            (_FBNEO_FILE, r"^\t\tenviron_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &options_us\);$"),
        ),
        texts=Texts(f"{_FBNEO}retro_string.cpp", "multi_language_strings", "pSelLangStr", (
            (f"{_FBNEO}retro_string.cpp", r"^\t\tdefault:\n\t\t\tnLangcode = 0; break;$"),
            (f"{_FBNEO}retro_string.cpp", r"^\t\tpSelLangStr\[i\] = multi_language_strings\[nLangcode\]\[i\];$(?![\s\S]*pSelLangStr\[)"),
        )),
    ),
    families={
        "fbneo-dipswitch-*": _fbneo_family(
            "each DIP switch of the game", "dipswitch",
            _FBNEO_KEYS,
        ),
        "fbneo-cheat-*": _fbneo_family(
            "each cheat of the game", "cheat",
            _FBNEO_KEYS,
        ),
        "fbneo-ips-*": _fbneo_family(
            "each IPS patch found for the game", "ips", _only(f"{_FBNEO}ips_manager.cpp", r"printf\w*\(szKey|[.>]option_name\s*=(?!=)", (
                r'\s*\w*printf\w*\(szKey, (?:[^",]*, )?"fbneo-ips-%s-%d", pszDrvName, nRet\);', r"\s*ips_option->option_name\s*= szKey;",
            )),
        ),
        "fbneo-romdata-*": _fbneo_family(
            "each RomData file found for the game", "romdata", _only(f"{_FBNEO}romdata.cpp", r"printf\w*\(szKey|[.>]option_name\s*=(?!=)", (
                r'\s*\w*printf\w*\(szKey, (?:[^",]*, )?"fbneo-romdata-%s-%d", pszDrvName, nRet\);', r"\s*romdata_option->option_name\s*= szKey;",
            )),
        ),
        "fbneo-pgm2-ic-p*": Family("each memory card slot of a PGM2 game", (
            (f"{_FBNEO}retro_pgm2_cards.cpp", r'^\s*snprintf\(key, sizeof\(key\), "fbneo-pgm2-ic-p%d", slot \+ 1\);\n\s*s_opt_key_str\[slot\]\.assign\(key\);$'),
            _only(f"{_FBNEO}retro_pgm2_cards.cpp", r"(?<!var)[.>]key\s*=(?!=)", (r"\tdef\.key = s_opt_key_str\[slot\]\.c_str\(\);",)),
            (f"{_FBNEO}retro_pgm2_cards.cpp", r"^void retro_pgm2_cards_push_options\(.*& vars_systems\)\n\{\n[^{}]*\n\n"  # which adds the slots' and no other
                                              r"\tfor \(int s = 0; s < s_pgm2_card_option_slots && s < 4; s\+\+\)\n\t\tvars_systems\.push_back\(&s_opt_def\[s\]\);\n\}(?![\s\S]*vars_systems)"),
            (_FBNEO_FILE, r"^\tretro_pgm2_cards_push_options\(vars_systems\);$"),
        )),
    },
)

_MAME = "src/mame2003/core_options.c"
_MAME_HEADER = "src/mame2003/mame2003.h"
_MAME_SET = Options(
    _MAME,
    headers=(_MAME_HEADER,),  # APPNAME, the start of every key, and the order of the list
    flags={
        **{f"HAS_{name}": Unset(("jni/Android.mk", "jni/Application.mk", ".gitlab-ci.yml"), (
            _passed_on("Makefile.common", f"USE_{name}", rf"CPUDEFS \+= -DHAS_{name}"),  # from a variable the desktop Makefile alone sets
            ("jni/Android.mk", rf"\A(?![\s\S]*USE_{name})[\s\S]*?^include \$\(ROOT_DIR\)/Makefile\.common$"),
        )) for name in ("CYCLONE", "DRZ80")},
        **_unset(("jni/Android.mk", "jni/Application.mk", "Makefile.common", ".gitlab-ci.yml"), "__IOS__"),
    },
    passed={"src/libretro-common/samples/": _SAMPLES},
    assembled=Structs(
        "init_core_options",
        r"default_options \[ (?P<slot>\w+) \] = (?P<struct>\w+)",
        lists=("default_options", "effective_defaults", "options_us", "core_options_us"),
        slots=(_MAME_HEADER, "CORE_OPTIONS"),
        known=(
            (_MAME, r"^static struct retro_core_option_v2_definition  default_options\[OPT_end \+ 1\];.*\nstatic struct retro_core_option_v2_definition  effective_defaults\[OPT_end \+ 1\];$"),
            (_MAME, r"^struct retro_core_options_v2 options_us = \{\n   option_cats_us,\n   effective_defaults\n\};$"),
            # the options a game doesn't have are passed over, the rest sent as they are
            (_MAME, r"^    effective_defaults\[effective_options_count\] = default_options\[option_index\];\n    effective_options_count\+\+;$"),
            (_MAME, r"^  determine_core_options_version\( &options_us \);$"),
            (_MAME, r"^static void   determine_core_options_version\(struct retro_core_options_v2 \*core_options_us\);$"),
            (_MAME, r"^static void determine_core_options_version\(struct retro_core_options_v2 \*core_options_us\)$"),
            (_MAME, r"^      environ_cb\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2,\n            core_options_us\);$"),
            (_MAME, r"^            \*option_defs_us            = core_options_us->definitions;$"),  # for a RetroArch that takes no v2 list
        ),
    ),
    families={"mame2003-plus_*cpu_clock_scale*": Family("each CPU of the game, by the game's name", (
        (_MAME_HEADER, r'^#define APPNAME\s+"mame2003-plus"$'),
        (_MAME, r"^    default_options\[OPT_CPU_CLOCK_SCALE \+ cpu\]\.key  = cpu_clock_scale_keys\[cpu\];$"),
        (_MAME, r'^    if\(cpu == 0\)\n      s\w*printf\(cpu_clock_scale_keys\[cpu\], (?:[^",]*, )?APPNAME"_%\.16s_cpu_clock_scale", game_driver->name\);\n'
                r'    else\n      s\w*printf\(cpu_clock_scale_keys\[cpu\], (?:[^",]*, )?APPNAME"_%\.16s_cpu_clock_scale_%d", game_driver->name, cpu \+ 1\);\n  \}$(?![\s\S]*\(cpu_clock_scale_keys)'),
    ))},
)

_NEOCD_FILL = (  # what each of the call's texts is, and that a choice is its own label
    r"^static void fillBasicOption\(retro_core_option_v2_definition& option,\s*const char\* key,\s*const char\* desc,\s*const char\* categoryKey,"
    r"\s*const char\* defaultValue,\s*const char\* const\* values\)\n\{\n"
    r"    option = retro_core_option_v2_definition\{\};\n    option\.key = key;\n    option\.desc = desc;\n    option\.desc_categorized = desc;\n    option\.category_key = categoryKey;\n\n"
    r"    const size_t maxValues = RETRO_NUM_CORE_OPTION_VALUES_MAX - 1;\n    size_t count = 0;\n\n    while \(count < maxValues && values\[count\]\)\n    \{\n"
    r"        option\.values\[count\]\.value = values\[count\];\n        option\.values\[count\]\.label = values\[count\];\n        \+\+count;\n    \}\n\n"
    r"    option\.values\[count\]\.value = NULL;\n    option\.values\[count\]\.label = NULL;\n    option\.default_value = defaultValue;\n\}$"
)
_NEOCD_SET = Options(
    _NEOCD_OPTIONS,
    filled={"neocd_bios": Open((  # each BIOS file on the device, the first of them the default
        (_NEOCD_OPTIONS, r"^        const char\* desc = globals\.biosList\[i\]\.description\.c_str\(\);\n        option\.values\[i\]\.value = desc;$"),
        (_NEOCD_OPTIONS, r"^    option\.default_value = count \? option\.values\[0\]\.value : NULL;$"),
    ), makes_default=True)},
    assembled=Calls(
        "buildCoreOptionsV2", "fillBasicOption", "option",
        r"coreOptionDefinitions \. emplace_back \( option \)",
        lists=("coreOptionDefinitions", "coreOptionsV2"),
        known=(
            (_NEOCD_OPTIONS, r"^static std::vector<retro_core_option_v2_definition> coreOptionDefinitions;$"),
            (_NEOCD_OPTIONS, r"^static retro_core_options_v2 coreOptionsV2 = \{ coreOptionCategories, nullptr \};$"),
            (_NEOCD_OPTIONS, _NEOCD_FILL),
            (_NEOCD_OPTIONS, r"^    coreOptionDefinitions\.clear\(\);\n    coreOptionDefinitions\.reserve\(\d+\);\n\n    retro_core_option_v2_definition option;$"),
            (_NEOCD_OPTIONS, r"^    coreOptionDefinitions\.emplace_back\(retro_core_option_v2_definition\{\}\);\n    coreOptionsV2\.definitions = coreOptionDefinitions\.data\(\);$"),
            (_NEOCD_OPTIONS, r"^        buildCoreOptionsV2\(\);\n        setOptions = libretro\.environment\(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, &coreOptionsV2\);$"),
        ),
    ),
)

# reap's 24 cores (defaults.yaml's). The branch is the one libretro-super's Android recipe builds; a5200 and picodrive
# aren't in that recipe, so theirs is the default branch, which their own CI builds for Android.
SPECS: dict[str, Spec] = {
    "a5200": Spec(
        "https://github.com/libretro/a5200.git", "master", _A5200,
        native={"atari_5200": Frame(
            Read(_A5200, r"^#define A5200_VIDEO_WIDTH (\d+)$", _A5200_OUT),
            Read(_A5200, r"^#define A5200_VIDEO_HEIGHT (\d+)$", _A5200_OUT),
            Read(_A5200, r"^\s*info->geometry\.aspect_ratio = ([\d.]+)f / ([\d.]+)f;"),
        )},
        options=Options("libretro/libretro_core_options.h"),
    ),
    "bluemsx": Spec(
        "https://github.com/libretro/blueMSX-libretro.git", "master", "libretro.c",
        native=dict.fromkeys(("cbs_colecovision", "sega_sg_1000"), Frame(
            Stated(272, (("libretro.c", r"^\s*image_buffer_base_width\s+=\s+272;"), *_BLUEMSX_OUT)),
            Stated(240, (("Src/VideoChips/VDP.c", r"^\s*frameBufferSetLineCount\(frameBuffer, 240\);"), *_BLUEMSX_OUT)),
            Stated(272 / 240, (  # it reports 0, for which RetroArch takes the width it reports over the height
                ("libretro.c", r"^\s*info->geometry\.aspect_ratio = 0;"),
                ("libretro.c", r"^\s*width  = use_overscan \? 272 : \(272 - 16\);\s*height = use_overscan \? 240 : "),
                *_BLUEMSX_OUT[1:],
            )),
        )),
        options=Options(_BLUEMSX_OPTIONS[0]),
    ),
    "fbneo": Spec(
        "https://github.com/libretro/FBNeo.git", "master", "src/burner/libretro/libretro.cpp",
        # libretro.cpp redefines APP_TITLE for a subset build; title.h's #ifdef FBNEO_DEBUG branch is the [DEBUG] one
        macro=("src/burner/title.h", r'#else\s*\n\s*#define APP_TITLE\s+"([^"]+)"'),
        native=dict.fromkeys(
            ("arcade_finalburnneo", "arcade_mame2003plus", "snk_neo_geo"),
            PerGame((("src/burner/libretro/libretro.cpp", r"^\s*BurnDrvGetFullSize\(&nGameWidth, &nGameHeight\);\s*SetRotation\(\);"),)),
        ),
        options=_FBNEO_SET,
    ),
    "gambatte": Spec(
        "https://github.com/libretro/gambatte-libretro.git", "master", _GAMBATTE,
        native={"nintendo_game_boy": _GAMBATTE_GAME_BOY, "nintendo_game_boy_color": _GAMBATTE_GAME_BOY},
        options=_GAMBATTE_SET,
    ),
    "genesis_plus_gx": Spec(
        "https://github.com/libretro/Genesis-Plus-GX.git", "master", _GX,
        native={
            "sega_cd": _GX_16_BIT, "sega_game_gear": _GX_GAME_GEAR, "sega_genesis": _GX_16_BIT,
            "sega_master_system": _GX_8_BIT, "sega_sg_1000": _GX_8_BIT,
        },
        options=_GX_SET,
    ),
    "handy": Spec(
        "https://github.com/libretro/libretro-handy.git", "master", _HANDY,
        native={"atari_lynx": Frame(  # a cartridge that asks to be turned is drawn 102 wide and 160 high
            Read(_HANDY, r"^#define RETRO_LYNX_WIDTH\s+(\d+)$", _HANDY_OUT),
            Read(_HANDY, r"^#define RETRO_LYNX_HEIGHT\s+(\d+)$", _HANDY_OUT),
            Stated(160 / 102, (
                (_HANDY, r"^\s*info->geometry\.aspect_ratio = \(float\)lynx_width / \(float\)lynx_height;"),
                (_HANDY, r"^#define RETRO_LYNX_WIDTH\s+160$"),
                (_HANDY, r"^#define RETRO_LYNX_HEIGHT\s+102$"),
            )),
        )},
        options=Options(
            "libretro/libretro_core_options.h",
            flags={"FRONTEND_SUPPORTS_XRGB8888": Unset(  # Makefile, the desktop build, sets it, and Makefile.common puts it in FLAGS
                ("jni/Android.mk", "jni/Application.mk"), (("jni/Android.mk", r"^COREFLAGS := -DANDROID (?!.*\$\(FLAGS\)).* \$\(INCFLAGS\)$(?![\s\S]*\$\(FLAGS\))"),),
            )},
        ),
    ),
    "mame2003_plus": Spec(
        "https://github.com/libretro/mame2003-plus-libretro.git", "master", "src/mame2003/mame2003.c",
        native={"arcade_mame2003plus": PerGame((("src/mame2003/video.c", r"^\s*vis_width = visible_area\.max_x - visible_area\.min_x \+ 1;"),))},
        options=_MAME_SET,
    ),
    "mednafen_ngp": Spec(
        "https://github.com/libretro/beetle-ngp-libretro.git", "master", "libretro.c",
        native={"snk_neo_geo_pocket": _NEO_GEO_POCKET, "snk_neo_geo_pocket_color": _NEO_GEO_POCKET},
        options=Options("libretro_core_options.h"),
    ),
    "mednafen_pce_fast": Spec(
        "https://github.com/libretro/beetle-pce-fast-libretro.git", "master", "libretro.c",
        native={"nec_turbografx_16": _PC_ENGINE, "nec_turbografx_cd": _PC_ENGINE},
        options=Options(_PCE_OPTIONS),
    ),
    "mednafen_supergrafx": Spec(
        "https://github.com/libretro/beetle-supergrafx-libretro.git", "master", "libretro.cpp",
        native={
            "nec_supergrafx": Frame(  # the 352-wide mode, which Daimakaimura's 320 columns take; the others are 1.219
                Stated(352, ((_SUPERGRAFX, _PCE_WIDTHS), (_SUPERGRAFX, _PCE_WIDTH), _default(_PCE_OPTIONS, "sgx_hoverscan", "352"), _SUPERGRAFX_OUT)),
                _SUPERGRAFX_HEIGHT,
                Stated(352 * (6 / 7) / 240, _SUPERGRAFX_ASPECT),
            ),
            "nec_turbografx_16": _SUPERGRAFX_PC_ENGINE, "nec_turbografx_cd": _SUPERGRAFX_PC_ENGINE,
        },
        options=Options(_PCE_OPTIONS),
    ),
    "mednafen_vb": Spec(
        "https://github.com/libretro/beetle-vb-libretro.git", "master", "libretro.cpp",
        native={"nintendo_virtual_boy": Frame(  # both eyes in one picture, the left in red and the right in black; the other 3D modes draw other sizes
            Stated(384, _VIRTUAL_BOY_OUT),
            Stated(224, _VIRTUAL_BOY_OUT),
            Stated(384 / 224, (("libretro.cpp", r"^\s*info\.geometry\.aspect_ratio = \(float\) width / \(float\) height;"), *_VIRTUAL_BOY_OUT)),
        )},
        options=_VB_SET,
    ),
    "mesen": Spec(
        "https://github.com/libretro/Mesen.git", "master", "Libretro/libretro.cpp",
        native={"nintendo_famicom_disk_system": _MESEN, "nintendo_nes": _MESEN},
        options=Options(_MESEN_OPTIONS),
        names_commit=False,
    ),
    "mesen-s": Spec(
        "https://github.com/libretro/Mesen-S.git", "master", _MESEN_S,
        native={
            "nintendo_game_boy": _MESEN_S_GAME_BOY, "nintendo_game_boy_color": _MESEN_S_GAME_BOY, "nintendo_snes": _MESEN_S_SNES,
            "nintendo_super_game_boy": _MESEN_S_SUPER_GAME_BOY,
        },
        options=Options(_MESEN_S),
        names_commit=False,
    ),
    "mgba": Spec(
        "https://github.com/libretro/mgba.git", "master", _MGBA,
        macro=("CMakeLists.txt", r"^project\((\w+)"),  # projectName is CMake's PROJECT_NAME
        native={
            "nintendo_game_boy": _MGBA_GAME_BOY, "nintendo_game_boy_color": _MGBA_GAME_BOY,
            "nintendo_game_boy_advance": Frame(
                Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = (\d+),", _MGBA_ADVANCE),
                Read(_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = (\d+),", _MGBA_ADVANCE),
                Stated(240 / 160, (_MGBA_ASPECT, (_GBA_VIDEO, r"^\s*GBA_VIDEO_HORIZONTAL_PIXELS = 240,"), (_GBA_VIDEO, r"^\s*GBA_VIDEO_VERTICAL_PIXELS = 160,"))),
            ),
            "nintendo_super_game_boy": Frame(  # with its border, an option that's on by default; a game that has colour too is 160x144
                Read(_GB_VIDEO, r"^\s*SGB_VIDEO_HORIZONTAL_PIXELS = (\d+),", _MGBA_BORDER),
                Read(_GB_VIDEO, r"^\s*SGB_VIDEO_VERTICAL_PIXELS = (\d+),", _MGBA_BORDER),
                Stated(256 / 224, (
                    _MGBA_ASPECT, (_GB_VIDEO, r"^\s*SGB_VIDEO_HORIZONTAL_PIXELS = 256,"), (_GB_VIDEO, r"^\s*SGB_VIDEO_VERTICAL_PIXELS = 224,"), _MGBA_MODEL,
                    _default(_MGBA_OPTIONS, "mgba_sgb_borders", "ON"),
                    ("src/gb/gb.c", r"cart->sgb == 0x03 && cart->oldLicensee == 0x33\) \{\s*gb->model = GB_MODEL_SGB;"),
                )),
            ),
        },
        options=_MGBA_SET,
    ),
    "mupen64plus_next": Spec(
        "https://github.com/libretro/mupen64plus-libretro-nx.git", "develop", "libretro/libretro.c",
        native={"nintendo_64": Frame(  # the size the core renders at, an option, not the console's 240 lines
            Read(*_default(_N64_OPTIONS, "-43screensize", r"(\d+)x\d+"), _N64_OUT),
            Read(*_default(_N64_OPTIONS, "-43screensize", r"\d+x(\d+)"), _N64_OUT),
            Stated(4 / 3, (
                ("libretro/libretro.c", r'^\s*retro_screen_aspect = 4\.0 / 3\.0;\s*screen_size_key = CORE_NAME "-43screensize";'),
                ("libretro/libretro.c", r"^\s*info->geometry\.aspect_ratio = retro_screen_aspect;"),
                _default(_N64_OPTIONS, "-aspect", "4:3"),
            )),
        )},
        options=_N64_SET,
        build="mupen64plus_next_gles3",
    ),
    "neocd": Spec(
        "https://github.com/libretro/neocd_libretro.git", "master", "src/libretro.cpp",
        native={"snk_neo_geo_cd": Frame(
            Stated(320 - 2 * 8, (*_NEOCD_OUT, *_NEOCD_WIDTH)),
            Read("src/video.h", r"FRAMEBUFFER_HEIGHT = (\d+);", _NEOCD_OUT),
            Stated((320 - 2 * 8) / 224, (  # square pixels, the aspect option's default
                ("src/libretro.cpp", r"^\s*const auto effectiveWidth = Video::FRAMEBUFFER_WIDTH - \(globals\.overscanH \* 2\);"),
                ("src/libretro.cpp", r"^\s*info->geometry\.aspect_ratio = effectiveWidth / static_cast<float>\(Video::FRAMEBUFFER_HEIGHT\);"),
                (_NEOCD_OPTIONS, r"CATEGORY_VIDEO, VALUE_1_1_PAR, VALUES_ASPECT_RATIO\);"),
                *_NEOCD_WIDTH, ("src/video.h", r"FRAMEBUFFER_HEIGHT = 224;"),
            )),
        )},
        options=_NEOCD_SET,
    ),
    "picodrive": Spec(
        "https://github.com/libretro/picodrive.git", "master", _PICO,
        native={
            "sega_32x": _PICO_16_BIT, "sega_cd": _PICO_16_BIT, "sega_genesis": _PICO_16_BIT,
            "sega_game_gear": Frame(  # a cartridge in the console's Master System mode is 256x192, so 1.333
                Read("pico/mode4.c", r"^\s*loffs = 48;\s*lines = \d+;\s*columns = (\d+);", _PICO_OUT),
                Read("pico/mode4.c", r"^\s*loffs = 48;\s*lines = (\d+);\s*columns = \d+;", _PICO_OUT),
                Stated(160 / 144, (*_PICO_ASPECT, _PICO_8_BIT, ("pico/mode4.c", r"^\s*lines = 144;\s*columns = 160;"), (_PICO, r"\|POPT_EN_GG_LCD$"))),
            ),
            "sega_master_system": Frame(  # a game that shows its left column. The console starts with it blank, which is 248 wide, so
                # 1.292. The 224-line mode is 256x224, so 1.143
                Read("pico/mode4.c", r"^\s*int lines = \d+, columns = (\d+), loffs, coffs;", _PICO_OUT),
                Read("pico/mode4.c", r"^\s*int lines = (\d+), columns = \d+, loffs, coffs;", _PICO_OUT),
                Stated(256 / 192, (*_PICO_ASPECT, _PICO_8_BIT, ("pico/mode4.c", r"^\s*int lines = 192, columns = 256, loffs, coffs;"))),
            ),
        },
        options=_PICO_SET,
    ),
    "pokemini": Spec(
        "https://github.com/libretro/PokeMini.git", "master", _POKEMINI,
        native={"nintendo_pokemon_mini": Frame(  # four times the console's 96x64
            Stated(96 * 4, ((_POKEMINI, r"^\s*video_width = PM_SCEEN_WIDTH \* video_scale;"), _POKEMINI_WIDTH, *_POKEMINI_OUT)),
            Stated(64 * 4, ((_POKEMINI, r"^\s*video_height = PM_SCEEN_HEIGHT \* video_scale;"), _POKEMINI_HEIGHT, *_POKEMINI_OUT)),
            Stated(96 / 64, ((_POKEMINI, r"^\s*info->geometry\.aspect_ratio = \(float\)video_width / \(float\)video_height;"), _POKEMINI_WIDTH, _POKEMINI_HEIGHT)),
        )},
        options=Options("libretro/libretro_core_options.h", flags=_unset(("jni/Android.mk", "jni/Application.mk", "build/Makefile.common"), "_3DS")),
        names_commit=False,
    ),
    "prosystem": Spec(
        "https://github.com/libretro/prosystem-libretro.git", "master", _PROSYSTEM,
        native={"atari_7800": Frame(  # an NTSC game; a PAL one is 272 high
            Stated(319 - 0 + 1, ((_PROSYSTEM, r"^\s*videoWidth  = Rect_GetLength\(&maria_visibleArea\);"), *_PROSYSTEM_OUT)),
            Stated(248 - 26 + 1, ((_PROSYSTEM, r"^\s*videoHeight = Rect_GetHeight\(&maria_visibleArea\);"), *_PROSYSTEM_OUT)),
            Read(_PROSYSTEM, r"^\s*info->geometry\.aspect_ratio = ([\d.]+) / ([\d.]+);"),
        )},
        options=Options("core/libretro_core_options.h"),
    ),
    "snes9x": Spec(
        "https://github.com/libretro/snes9x.git", "master", _SNES9X,
        native={"nintendo_snes": Frame(  # a game in a hi-res mode draws 512 wide, and 448 high where it interlaces, at the same aspect
            Stated(256, (("snes9x.h", r"^#define SNES_WIDTH\s+256$"), ("gfx.cpp", r"^\s*IPPU\.RenderedScreenWidth = SNES_WIDTH \* width_factor;"), *_SNES9X_OUT, _default(_SNES9X_OPTIONS, "snes9x_blargg", "disabled"))),
            Stated(224, (
                ("snes9x.h", r"^#define SNES_HEIGHT\s+224$"), *_SNES9X_LINES, ("gfx.cpp", r"^\s*IPPU\.RenderedScreenHeight = PPU\.ScreenHeight;"),
                *_SNES9X_OUT, _default(_SNES9X_OPTIONS, "snes9x_overscan", "enabled"),
            )),
            Stated(4 / 3, (
                (_SNES9X, r"^#define SNES_4_3 4\.0f / 3\.0f$"),
                (_SNES9X, r"^\s*if \(aspect_ratio_mode == ASPECT_RATIO_4_3\)\s*\{\s*return SNES_4_3;"),
                (_SNES9X, r"^\s*info->geometry\.aspect_ratio = get_aspect_ratio\(width, height\);"),
                _default(_SNES9X_OPTIONS, "snes9x_aspect", "4:3"),
            )),
        )},
        options=Options(_SNES9X_OPTIONS),
    ),
    "stella": Spec(
        "https://github.com/stella-emu/stella.git", "master", _STELLA,
        macro=(_STELLA_HEADER, r'getCoreName\(\)\s*\{\s*return\s*"([^"]+)"'),  # stella.getCoreName()
        native={"atari_2600": Frame(  # an NTSC game. The frame is 160 wide; the base width the core reports is 320
            Stated(160, (
                ("src/emucore/tia/TIAConstants.hxx", r"^\s*H_PIXEL = 160,"),
                ("src/emucore/tia/TIA.hxx", r"width\(\) const \{ return TIAConstants::H_PIXEL; \}"),
                (_STELLA_HEADER, r"return getVideoZoom\(\) == 1 \? myOSystem->console\(\)\.tia\(\)\.width\(\) : getVideoWidthMax\(\);"),
                (_STELLA, r"^\s*stella\.getVideoWidth\(\) - crop_left,"),
                _default(_STELLA, "stella_filter", "disabled"),  # with a TV effect on, the frame is another width
                _STELLA_ACROSS,
            )),
            Stated(228, ((_STELLA, r"^\s*stella\.getVideoHeight\(\) - crop_top \* 2,"), *_STELLA_LINES)),
            Stated((6.1363635 / 3.579545454) / 2 * (160 * 2) / 228, (
                (_STELLA, r"^\s*info->geometry\.aspect_ratio = stella\.getVideoAspectPar\(.*\) \*\s*\(float\)\(160 - crop_width\) \* 2 / \(float\)\(stella\.getVideoHeight\(\) - \(crop_top \* 2\)\);"),
                ("src/os/libretro/StellaLIBRETRO.cxx", r"^\s*par = \(6\.1363635F / 3\.579545454F\) / 2\.0;"),
                _default(_STELLA, "stella_ntsc_aspect", "par"),
                _STELLA_ACROSS, *_STELLA_LINES,
            )),
        )},
        options=Options(_STELLA),
    ),
    "vice_x64sc": Spec(
        "https://github.com/libretro/vice-libretro.git", "master", _VICE,
        # "VICE " CORE_NAME: the Makefile passes -DCORE_NAME=\"$(EMUTYPE)\", and the Android recipe EMUTYPE=x64sc
        defines={"CORE_NAME": "x64sc"},
        native={"commodore_64": Frame(  # a PAL C64 with its normal borders. By default a game whose path says (USA), (Japan) or
            # NTSC runs on an NTSC one, which is 384x247, so 1.166
            Stated(320 + 2 * 32, (
                (_VICE_CANVAS, r"MIN\(canvas->draw_buffer->canvas_width,\s*geometry->screen_size\.width - viewport->first_x\)"),
                (_VICE_TIMING, r"^#define VICII_SCREEN_PAL_NORMAL_LEFTBORDERWIDTH\s+0x20$"),
                (_VICE_TIMING, r"^#define VICII_SCREEN_PAL_NORMAL_RIGHTBORDERWIDTH\s+0x20$"),
                *_VICE_OUT,
            )),
            Stated(287 - 16 + 1, (
                (_VICE_CANVAS, r"MIN\(canvas->draw_buffer->canvas_height,\s*viewport->last_line - viewport->first_line \+ 1\)"),
                (_VICE_TIMING, r"^#define VICII_PAL_NORMAL_FIRST_DISPLAYED_LINE\s+0x10\b"),
                (_VICE_TIMING, r"^#define VICII_PAL_NORMAL_LAST_DISPLAYED_LINE\s+0x11f\b"),
                *_VICE_OUT,
            )),
            Stated(384 / 272 * 0.93650794, (
                (_VICE, r"^\s*ar = \(\(float\)width / \(float\)height\) \* par;\n#elif defined\(__XVIC__\)$"),  # x64sc's branch
                (_VICE, r"case RETRO_REGION_PAL:\s*par = 0\.93650794f;"),
                (_VICE, r"^\s*info->geometry\.aspect_ratio = retro_get_aspect_ratio\(retrow, retroh, false\);"),  # update_geometry's is sent only once a crop is picked
                _default(_VICE, "vice_aspect_ratio", "auto"), _VICE_MODEL,
            )),
        )},
        options=_VICE_SET,
    ),
    "virtualjaguar": Spec(
        "https://github.com/libretro/virtualjaguar-libretro.git", "master", _JAGUAR,
        native={"atari_jaguar": Frame(  # the exception to PerGame: each game sets its own size, none of them 320 wide, and this is what
            # the core starts at, or twice this in the few games it doubles by default
            Stated(320, ((_JAGUAR, r"^\s*game_width\s+= 320 \* shadowHiresN;"), _JAGUAR_SCALE)),
            Stated(240, ((_JAGUAR, r"^\s*game_height\s+= 240 \* shadowHiresN;"), _JAGUAR_SCALE)),
            Stated(4 / 3, (
                (_JAGUAR, r"info->geometry\.aspect_ratio = widescreen_enabled \? \(16\.0 / 9\.0\)\s*: \(4\.0 / 3\.0\);"),
                _default(_JAGUAR_OPTIONS, "virtualjaguar_widescreen", "disabled"),
            )),
        )},
        options=_JAGUAR_SET,
    ),
    "yabasanshiro": Spec(
        "https://github.com/libretro/yabause.git", "yabasanshiro", "yabause/src/libretro/libretro.c",
        native={"sega_saturn": PerGame((  # but for its 720p, 1080p and 4k options, which are one size for every game
            ("yabause/src/libretro/libretro.c", r"^\s*VIDCore->GetNativeResolution\(&game_width, &game_height, &game_interlace\);"),
            ("yabause/src/libretro/libretro.c", r'"Resolution Mode \(restart\); original\|'),
        ))},
        options=_SATURN_SET,
    ),
}
